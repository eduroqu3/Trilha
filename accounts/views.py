import hashlib
import logging
import secrets
import time
from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.views import PasswordResetConfirmView, PasswordResetView
from django.core import signing
from django.core.mail import EmailMultiAlternatives
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.http import Http404, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import ActivationForm, AdminEmailChangeForm, ClassroomForm, CoordinatorRatingForm, InviteForm, LoginForm, ProfileForm, RegistrationForm, SchoolDeleteForm, SchoolForm, SubjectForm, TeacherEvaluationForm, TeachingAssignmentForm
from .models import AnonymousAnswer, AnonymousAnswerSheet, AnonymousComment, Announcement, Classroom, CoordinatorEvaluationControl, CoordinatorRating, Enrollment, EvaluationParticipation, EvaluationPeriod, EvaluationQuestion, Invitation, School, Subject, TeacherEvaluation, TeachingAssignment
from .evaluation_metrics import (
    coordinator_metrics,
    ensure_default_questions,
    evaluation_metrics,
    school_dashboard_counts,
    school_general_metrics,
)
from .email_notifications import send_once_async
from .communication_views import student_announcements
from .cycle_config import period_status
from .utils import create_invitation, is_ajax, log_event, send_invitation_email

User = get_user_model()
auth_timing_logger = logging.getLogger("accounts.auth_timing")
email_logger = logging.getLogger("accounts.email")


def login_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")
    next_url = request.POST.get("next") or request.GET.get("next") or ""
    started_at = time.perf_counter()
    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST":
        validation_started_at = time.perf_counter()
        is_valid = form.is_valid()
        validation_ms = (time.perf_counter() - validation_started_at) * 1000
        if is_valid:
            user = form.get_user()
            if not user.can_authenticate():
                audit_started_at = time.perf_counter()
                log_event("login", actor=user, object_type="user", object_id=user.pk, result="blocked")
                audit_ms = (time.perf_counter() - audit_started_at) * 1000
                if user.status == User.Status.PENDING:
                    form.add_error(None, "Seu cadastro está aguardando aprovação da administração da TRILHA.")
                elif user.role == User.Role.COORDINATOR and user.school_id and user.school.approval_status == School.ApprovalStatus.APPROVED and not user.email_verified:
                    form.add_error(None, "A escola foi aprovada. Enviamos um email para confirmar seu endereço; abra o link para liberar o primeiro acesso.")
                else:
                    form.add_error(None, "Esta conta ainda não está ativa ou foi desativada.")
                outcome = "blocked"
            else:
                login_started_at = time.perf_counter()
                login(request, user)
                login_ms = (time.perf_counter() - login_started_at) * 1000
                audit_started_at = time.perf_counter()
                log_event("login", actor=user, object_type="user", object_id=user.pk)
                audit_ms = (time.perf_counter() - audit_started_at) * 1000
                total_ms = (time.perf_counter() - started_at) * 1000
                auth_timing_logger.info(
                    "login_timing outcome=success validation_ms=%.1f login_ms=%.1f audit_ms=%.1f total_ms=%.1f",
                    validation_ms,
                    login_ms,
                    audit_ms,
                    total_ms,
                )
                messages.success(request, f"Bem-vindo de volta, {user.first_name or user.email}.")
                if user.must_change_password:
                    destination = "accounts:password_change"
                elif next_url and url_has_allowed_host_and_scheme(
                    next_url,
                    allowed_hosts={request.get_host()},
                    require_https=request.is_secure(),
                ):
                    destination = next_url
                else:
                    destination = "accounts:dashboard"
                return redirect(destination)
        else:
            outcome = "invalid"
            audit_ms = 0.0
        total_ms = (time.perf_counter() - started_at) * 1000
        auth_timing_logger.info(
            "login_timing outcome=%s validation_ms=%.1f audit_ms=%.1f total_ms=%.1f",
            outcome,
            validation_ms,
            audit_ms,
            total_ms,
        )
    return render(request, "accounts/login.html", {"form": form, "next": next_url})


def logout_view(request):
    actor = request.user if request.user.is_authenticated else None
    if request.method == "POST":
        log_event("logout", actor=actor, object_type="session")
        logout(request)
        messages.success(request, "Você saiu da sua conta com segurança.")
        return redirect("accounts:login")
    return render(request, "accounts/logout.html")


def register_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            user = form.save()
            log_event("account_created", actor=user, object_type="user", object_id=user.pk)
            school = user.school
        for admin in User.objects.filter(role=User.Role.ADMIN, is_active=True).select_related("school"):
            send_once_async(
                user=admin,
                kind="admin_school_registration",
                target_type="school",
                target_id=school.pk,
                subject="Novo cadastro de escola para revisar",
                route_name="accounts:admin_registrations",
                heading="Novo cadastro de escola",
                detail=(
                    f"{user.get_full_name() or user.email} cadastrou a escola {school.name}. "
                    "Revise os dados e aprove ou recuse o acesso."
                ),
                cta_label="Revisar cadastro",
                eyebrow="NOVO CADASTRO",
                footer="Este aviso é enviado aos administradores da TRILHA quando uma escola se cadastra.",
                require_verified=False,
                require_school=False,
                email_type="school-registration-admin",
            )
        return render(request, "accounts/registration_pending.html", {
            "school": school,
            "email": user.email,
            "first_name": user.first_name,
        })
    return render(request, "accounts/register.html", {"form": form})


@login_required
def dashboard_view(request):
    if request.user.role == User.Role.ADMIN or (request.user.is_superuser and not request.user.school_id):
        return redirect("accounts:admin_dashboard")
    context = {"profile": request.user}
    if request.user.role in {User.Role.TEACHER, User.Role.STUDENT} and request.user.school_id:
        context["coordinator_metrics"] = coordinator_metrics(request.user.school, timezone.localdate())
    if request.user.role == User.Role.COORDINATOR and request.user.school_id:
        school = request.user.school
        today = timezone.localdate()
        context["classrooms"] = Classroom.objects.filter(school=school, is_active=True).prefetch_related("enrollments")
        periods = list(
            EvaluationPeriod.objects.filter(school=school)
            .annotate(
                evaluation_count=Count("teacher_evaluations", distinct=True),
                answers_count=Count("teacher_evaluations__answer_sheets", distinct=True),
            )
            .order_by("-starts_on", "-pk")[:4]
        )
        for period in periods:
            status = period_status(period, today)
            period.status_key, period.status_label = status["key"], status["label"]
        context["evaluation_periods"] = periods
        (
            context["periods_count"],
            context["people_count"],
            context["pending_comments"],
        ) = school_dashboard_counts(school)
        context["coordinator_metrics"] = coordinator_metrics(request.user.school, timezone.localdate())
        context["school_general_metrics"] = school_general_metrics(
            TeacherEvaluation.objects.filter(teaching_assignment__classroom__school=school)
            .select_related("period"),
            today,
        )
    elif request.user.role == User.Role.TEACHER:
        context["teaching_assignments"] = TeachingAssignment.objects.filter(
            teacher=request.user, classroom__is_active=True
        ).select_related("classroom", "subject").prefetch_related("classroom__enrollments")
        teacher_evaluations = list(TeacherEvaluation.objects.filter(
            teaching_assignment__teacher=request.user
        ).select_related("period", "teaching_assignment__classroom", "teaching_assignment__subject").order_by("-period__starts_on"))
        context["teacher_evaluations"] = teacher_evaluations
        context["teacher_evaluations_count"] = len(teacher_evaluations)
        context["school_general_metrics"] = school_general_metrics(
            TeacherEvaluation.objects.filter(teaching_assignment__classroom__school=request.user.school)
            .select_related("period"),
            timezone.localdate(),
        )
    elif request.user.role == User.Role.STUDENT:
        enrollments = list(Enrollment.objects.filter(student=request.user).select_related("classroom"))
        context["enrollments"] = enrollments
        today = timezone.localdate()
        classroom_ids = [enrollment.classroom_id for enrollment in enrollments]
        context["open_evaluations"] = TeacherEvaluation.objects.filter(
            teaching_assignment__classroom_id__in=classroom_ids,
            period__school=request.user.school,
            period__starts_on__lte=today, period__ends_on__gte=today,
        ).exclude(participations__student=request.user).select_related(
            "period", "teaching_assignment__teacher", "teaching_assignment__classroom", "teaching_assignment__subject"
        ).distinct()
        control = CoordinatorEvaluationControl.objects.filter(student=request.user, school=request.user.school).only("next_available_at").first()
        context["coordinator_next_available"] = control.next_available_at if control else None
        context["coordinator_rating_available"] = not control or control.next_available_at <= timezone.now()
        context["school_general_metrics"] = school_general_metrics(
            TeacherEvaluation.objects.filter(teaching_assignment__classroom__school=request.user.school).select_related("period")
            , today
        )
        context["announcements"] = student_announcements(request.user).select_related("author")[:6]
        context["announcements_count"] = student_announcements(request.user).count()
    return render(request, "accounts/dashboard.html", context)


@login_required
def profile_view(request):
    can_edit_email = (
        request.user.is_superuser
        or request.user.role == User.Role.ADMIN
        or (
            request.user.role == User.Role.COORDINATOR
            and request.user.school_id
            and request.user.school.is_owned_by(request.user)
        )
    )
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        if can_edit_email:
            request.user.refresh_from_db()
            update_session_auth_hash(request, request.user)
        log_event("profile_updated", actor=request.user, object_type="user", object_id=request.user.pk)
        messages.success(request, "Seu perfil foi atualizado.")
        return redirect("accounts:profile")
    return render(request, "accounts/profile.html", {"form": form, "can_edit_email": can_edit_email})


@login_required
def admin_email_change_view(request):
    is_creator = (
        request.user.role == User.Role.COORDINATOR
        and request.user.school_id
        and request.user.school.is_owned_by(request.user)
    )
    if not (request.user.is_superuser or request.user.role == User.Role.ADMIN or is_creator):
        raise Http404
    form = AdminEmailChangeForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        request.user.email = form.cleaned_data["email"]
        request.user.save(update_fields=["email"])
        update_session_auth_hash(request, request.user)
        log_event("admin_email_changed", actor=request.user, object_type="user", object_id=request.user.pk)
        send_once_async(
            user=request.user,
            kind="email_changed",
            target_type="user",
            target_id=request.user.pk,
            subject="Seu email de acesso foi atualizado na TRILHA",
            heading="Este é o seu novo email de acesso.",
            detail=(
                "A partir de agora, entre na TRILHA com este endereço. "
                "Se você não pediu a troca, fale com a administração da TRILHA."
            ),
            route_name="accounts:profile",
            cta_label="Abrir meu perfil",
            eyebrow="SEGURANÇA DA CONTA",
            footer="Este é um aviso automático de segurança. Nenhuma senha é enviada por email.",
            force=True,
            require_school=False,
            email_type="security",
        )
        messages.success(request, "Seu email de acesso foi atualizado.")
        return redirect("accounts:profile")
    return render(request, "accounts/email_change.html", {"form": form})


def confirm_school_email_view(request, token):
    try:
        user_id, email = signing.loads(token, salt="trilha.school-email-confirmation", max_age=3 * 24 * 60 * 60)
    except (signing.BadSignature, signing.SignatureExpired, TypeError, ValueError):
        return render(request, "accounts/email_confirmation_result.html", {"confirmed": False}, status=410)
    user = User.objects.filter(pk=user_id, email__iexact=email, role=User.Role.COORDINATOR).select_related("school").first()
    if not user or user.email_verified or user.status != User.Status.ACTIVE or not user.school_id or user.school.approval_status != School.ApprovalStatus.APPROVED:
        return render(request, "accounts/email_confirmation_result.html", {"confirmed": False}, status=410)
    if request.method == "POST":
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=user.pk)
            if user.email == email and not user.email_verified and user.status == User.Status.ACTIVE and user.school.is_active:
                user.email_verified = True
                user.save(update_fields=["email_verified"])
                log_event("school_creator_email_verified", actor=user, object_type="user", object_id=user.pk)
                return render(request, "accounts/email_confirmation_result.html", {"confirmed": True})
        return render(request, "accounts/email_confirmation_result.html", {"confirmed": False}, status=410)
    return render(request, "accounts/email_confirmation.html", {"user": user, "token": token})


@login_required
def password_change_view(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        if request.user.must_change_password:
            request.user.must_change_password = False
            request.user.save(update_fields=["must_change_password"])
        update_session_auth_hash(request, request.user)
        log_event("password_changed", actor=request.user, object_type="user", object_id=request.user.pk)
        send_once_async(
            user=request.user,
            kind="password_changed",
            target_type="user",
            target_id=request.user.pk,
            subject="Sua senha foi alterada na TRILHA",
            heading="Sua senha foi alterada.",
            detail=(
                "A troca foi registrada agora há pouco. Se não foi você quem alterou, "
                "use “Esqueci minha senha” para recuperar o acesso e avise a coordenação da escola."
            ),
            route_name="accounts:profile",
            cta_label="Revisar meu perfil",
            eyebrow="SEGURANÇA DA CONTA",
            footer="Este é um aviso automático de segurança. Nenhuma senha é enviada por email.",
            force=True,
            email_type="security",
        )
        messages.success(request, "Sua senha foi alterada com segurança.")
        return redirect("accounts:profile")
    return render(request, "accounts/password_change.html", {"form": form})


@login_required
def school_view(request):
    if request.user.role != User.Role.COORDINATOR or not request.user.school_id:
        raise Http404
    school = get_object_or_404(School, pk=request.user.school_id, is_active=True)
    is_owner = school.is_owned_by(request.user)
    if not is_owner:
        return render(request, "accounts/school.html", {"school": school, "read_only": True})
    form = SchoolForm(request.POST or None, instance=school)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_event("school_updated", actor=request.user, object_type="school", object_id=school.pk)
        messages.success(request, "Os dados da escola foram atualizados.")
        return redirect("accounts:school")
    return render(request, "accounts/school.html", {"form": form, "school": school, "read_only": False})


@login_required
def school_delete_view(request):
    school = get_object_or_404(School, pk=request.user.school_id, is_active=True)
    if not school.is_owned_by(request.user):
        raise Http404
    form = SchoolDeleteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if form.cleaned_data["confirm_name"].strip() != school.name:
            form.add_error("confirm_name", "Digite o nome exatamente como aparece no aviso.")
        else:
            with transaction.atomic():
                school.deleted_at = timezone.now()
                school.deleted_by = request.user
                school.is_active = False
                school.save(update_fields=["deleted_at", "deleted_by", "is_active"])
                log_event("school_deleted", actor=request.user, object_type="school", object_id=school.pk)
                User.objects.filter(school=school).update(status=User.Status.DISABLED, is_active=False)
            logout(request)
            return render(request, "accounts/school_deleted.html", {"school_name": school.name})
    return render(request, "accounts/school_delete.html", {"form": form, "school": school})


@login_required
def invite_view(request):
    if request.user.role not in {User.Role.COORDINATOR, User.Role.TEACHER} or not request.user.school_id or not request.user.school.is_active:
        raise Http404
    form = InviteForm(request.POST or None, requesting_user=request.user)
    if request.method == "POST" and form.is_valid():
        if form.existing_student:
            enrollment, created = Enrollment.objects.get_or_create(
                student=form.existing_student,
                classroom=form.cleaned_data["classroom"],
                defaults={"created_by": request.user},
            )
            log_event("student_enrolled", actor=request.user, object_type="enrollment", object_id=enrollment.pk)
            if created:
                send_once_async(
                    user=form.existing_student,
                    kind="student_enrolled",
                    target_type="enrollment",
                    target_id=enrollment.pk,
                    subject="Você foi incluído em uma turma na TRILHA",
                    heading="Uma nova turma no seu caminho.",
                    detail=(
                        f"Seu acesso foi vinculado à turma {enrollment.classroom.name} por "
                        f"{request.user.get_full_name() or 'sua escola'}. As avaliações abertas para essa "
                        "turma já aparecem no seu painel."
                    ),
                    route_name="accounts:dashboard",
                    cta_label="Abrir meu painel",
                    eyebrow="NOVA TURMA",
                    footer="Você recebeu este aviso porque sua escola vinculou seu acesso a uma turma.",
                )
            messages.success(request, "Aluno incluído na turma." if created else "Esse aluno já está vinculado à turma.")
            return redirect("accounts:dashboard")
        invitation, raw_token = create_invitation(email=form.cleaned_data["email"], school=request.user.school, role=form.cleaned_data["role"], invited_by=request.user, classroom=form.cleaned_data["classroom"])
        try:
            send_invitation_email(request, invitation, raw_token)
        except Exception:
            email_logger.exception("invitation_delivery status=failed")
            log_event("invitation_sent", actor=request.user, object_type="invitation", object_id=invitation.pk, result="failed")
            form.add_error(None, "Não foi possível enviar o convite agora. Tente novamente.")
        else:
            log_event("invitation_sent", actor=request.user, object_type="invitation", object_id=invitation.pk)
            messages.success(request, "Convite enviado. O link expira em 3 dias.")
            return redirect("accounts:dashboard")
    return render(request, "accounts/invite.html", {"form": form, "profile": request.user})


def activate_view(request, token):
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    invitation = get_object_or_404(Invitation.objects.select_related("school", "classroom"), token_hash=token_hash)
    if not invitation.is_valid:
        return render(request, "accounts/activation_expired.html", status=410)
    user = User.objects.filter(email__iexact=invitation.email).first()
    if not user:
        user = User(email=invitation.email, first_name="", school=invitation.school, role=invitation.role)
    form = ActivationForm(user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            invitation = Invitation.objects.select_for_update(of=("self",)).select_related("school", "classroom", "invited_by").get(pk=invitation.pk)
            if not invitation.is_valid:
                return render(request, "accounts/activation_expired.html", status=410)
            if invitation.classroom_id and (
                invitation.role != User.Role.STUDENT
                or invitation.classroom.school_id != invitation.school_id
                or (invitation.invited_by_id and invitation.invited_by.role == User.Role.TEACHER and not TeachingAssignment.objects.filter(teacher=invitation.invited_by, classroom_id=invitation.classroom_id).exists())
            ):
                return render(request, "accounts/activation_expired.html", status=410)
            user.set_password(form.cleaned_data["new_password1"])
            user.status = User.Status.ACTIVE
            user.email_verified = True
            user.is_active = True
            user.school = invitation.school
            user.role = invitation.role
            user.save()
            if invitation.role == User.Role.STUDENT and invitation.classroom_id:
                Enrollment.objects.get_or_create(
                    student=user,
                    classroom=invitation.classroom,
                    defaults={"created_by": invitation.invited_by},
                )
            invitation.accepted_at = timezone.now()
            invitation.save(update_fields=["accepted_at"])
            log_event("invitation_accepted", actor=user, object_type="invitation", object_id=invitation.pk)
            inviter = invitation.invited_by
        if inviter and inviter.pk != user.pk:
            send_once_async(
                user=inviter,
                kind="invitation_accepted",
                target_type="invitation",
                target_id=invitation.pk,
                subject="Seu convite da TRILHA foi aceito",
                heading="O convite foi aceito.",
                detail=(
                    f"{user.get_full_name() or user.email} ativou o acesso à TRILHA"
                    + (f" e já faz parte da turma {invitation.classroom.name}." if invitation.classroom_id else ".")
                ),
                route_name="accounts:dashboard",
                cta_label="Abrir meu painel",
                eyebrow="CONVITE ACEITO",
                footer="Você recebeu este aviso porque convidou esta pessoa para a TRILHA.",
            )
        login(request, user)
        return redirect("accounts:dashboard")
    return render(request, "accounts/activate.html", {"form": form, "email": invitation.email})


def _coordinator_school(request):
    if request.user.role != User.Role.COORDINATOR or not request.user.school_id or not request.user.school.is_active:
        raise Http404
    return request.user.school


def structure_context(
    school,
    classroom_form=None,
    subject_form=None,
    assignment_form=None,
    *,
    open_modal="",
    editing_classroom=None,
    editing_subject=None,
    editing_assignment=None,
    include_inactive=False,
):
    all_classrooms = list(Classroom.objects.filter(school=school).prefetch_related("enrollments"))
    all_subjects = list(Subject.objects.filter(school=school))
    active_classrooms = [item for item in all_classrooms if item.is_active]
    active_subjects = [item for item in all_subjects if item.is_active]
    classrooms = all_classrooms if include_inactive else active_classrooms
    subjects = all_subjects if include_inactive else active_subjects
    teachers = list(
        User.objects.filter(school=school, role=User.Role.TEACHER, status=User.Status.ACTIVE)
        .order_by("last_name", "first_name")
    )
    if assignment_form is None:
        assignment_form = TeachingAssignmentForm(
            school=school,
            teachers=teachers,
            classrooms=active_classrooms,
            subjects=active_subjects,
        )
    return {
        "school": school,
        "classrooms": classrooms,
        "subjects": subjects,
        "assignments": TeachingAssignment.objects.filter(classroom__school=school)
        .select_related("teacher", "classroom", "subject")
        .annotate(evaluation_count=Count("evaluations")),
        "teachers": teachers,
        "classroom_form": classroom_form or ClassroomForm(school=school),
        "subject_form": subject_form or SubjectForm(school=school),
        "assignment_form": assignment_form,
        "open_modal": open_modal,
        "editing_classroom": editing_classroom,
        "editing_subject": editing_subject,
        "editing_assignment": editing_assignment,
        "include_inactive": include_inactive,
        "inactive_classrooms": sum(1 for item in all_classrooms if not item.is_active),
        "inactive_subjects": sum(1 for item in all_subjects if not item.is_active),
    }


@login_required
def school_management_view(request):
    school = _coordinator_school(request)
    return render(request, "accounts/structure.html", structure_context(school))


@login_required
def structure_view(request):
    school = _coordinator_school(request)
    include_inactive = request.GET.get("inativos") == "1"
    open_modal = request.GET.get("nova", "")
    context = structure_context(school, open_modal=open_modal, include_inactive=include_inactive)
    classroom_id = request.GET.get("editar-turma", "")
    subject_id = request.GET.get("editar-disciplina", "")
    assignment_id = request.GET.get("editar-vinculo", "")
    if classroom_id.isdigit():
        classroom = get_object_or_404(Classroom, pk=int(classroom_id), school=school)
        context.update({
            "open_modal": "turma-editar",
            "editing_classroom": classroom,
            "classroom_form": ClassroomForm(instance=classroom, school=school),
        })
    elif subject_id.isdigit():
        subject = get_object_or_404(Subject, pk=int(subject_id), school=school)
        context.update({
            "open_modal": "disciplina-editar",
            "editing_subject": subject,
            "subject_form": SubjectForm(instance=subject, school=school),
        })
    elif assignment_id.isdigit():
        assignment = get_object_or_404(TeachingAssignment, pk=int(assignment_id), classroom__school=school)
        context.update({
            "open_modal": "vinculo-editar",
            "editing_assignment": assignment,
            "assignment_form": TeachingAssignmentForm(
                instance=assignment,
                school=school,
                teachers=context["teachers"],
                classrooms=[item for item in context["classrooms"] if item.is_active],
                subjects=[item for item in context["subjects"] if item.is_active],
            ),
        })
    return render(request, "accounts/structure.html", context)


def _structure_toggle_payload(school, kind, active, message, request):
    """Resposta da ativação de turma ou disciplina, com os contadores da tela."""
    model = Classroom if kind == "turma" else Subject
    include_inactive = request.POST.get("inativos") == "1"
    counts = {
        row["is_active"]: row["total"]
        for row in model.objects.filter(school=school)
        .values("is_active")
        .annotate(total=Count("pk"))
    }
    active_count = counts.get(True, 0)
    inactive_count = counts.get(False, 0)
    return {
        "ok": True,
        "message": message,
        "active": active,
        "count": active_count + inactive_count if include_inactive else active_count,
        "inactive_count": inactive_count,
        "include_inactive": include_inactive,
    }


@login_required
def create_classroom_view(request):
    school = _coordinator_school(request)
    form = ClassroomForm(request.POST or None, school=school)
    if request.method == "POST" and form.is_valid():
        try:
            Classroom.objects.create(school=school, **form.cleaned_data)
        except IntegrityError:
            form.add_error(None, "Já existe uma turma com esse nome nesse ano letivo.")
        else:
            log_event("classroom_created", actor=request.user, object_type="classroom")
            messages.success(request, "Turma criada.")
            return redirect("accounts:structure")
    return render(request, "accounts/structure.html", structure_context(school, classroom_form=form, open_modal="turma"))


@login_required
def edit_classroom_view(request, classroom_id):
    school = _coordinator_school(request)
    classroom = get_object_or_404(Classroom, pk=classroom_id, school=school)
    form = ClassroomForm(request.POST or None, instance=classroom, school=school)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_event("classroom_updated", actor=request.user, object_type="classroom", object_id=classroom.pk)
        messages.success(request, "Turma atualizada.")
        return redirect("accounts:structure")
    return render(request, "accounts/structure.html", structure_context(
        school, classroom_form=form, open_modal="turma-editar", editing_classroom=classroom
    ))


@login_required
def toggle_classroom_view(request, classroom_id):
    if request.method != "POST":
        raise Http404
    school = _coordinator_school(request)
    classroom = get_object_or_404(Classroom, pk=classroom_id, school=school)
    classroom.is_active = not classroom.is_active
    classroom.save(update_fields=["is_active"])
    log_event("classroom_status_changed", actor=request.user, object_type="classroom", object_id=classroom.pk, result="active" if classroom.is_active else "inactive")
    message = "Turma reativada." if classroom.is_active else "Turma desativada. O histórico de avaliações é preservado."
    messages.success(request, message)
    if is_ajax(request):
        return JsonResponse(_structure_toggle_payload(school, "turma", classroom.is_active, message, request))
    return redirect("accounts:structure")


@login_required
def create_subject_view(request):
    school = _coordinator_school(request)
    form = SubjectForm(request.POST or None, school=school)
    if request.method == "POST" and form.is_valid():
        try:
            Subject.objects.create(school=school, **form.cleaned_data)
        except IntegrityError:
            form.add_error(None, "Essa disciplina já está cadastrada.")
        else:
            log_event("subject_created", actor=request.user, object_type="subject")
            messages.success(request, "Disciplina criada.")
            return redirect("accounts:structure")
    return render(request, "accounts/structure.html", structure_context(school, subject_form=form, open_modal="disciplina"))


@login_required
def edit_subject_view(request, subject_id):
    school = _coordinator_school(request)
    subject = get_object_or_404(Subject, pk=subject_id, school=school)
    form = SubjectForm(request.POST or None, instance=subject, school=school)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_event("subject_updated", actor=request.user, object_type="subject", object_id=subject.pk)
        messages.success(request, "Disciplina atualizada.")
        return redirect("accounts:structure")
    return render(request, "accounts/structure.html", structure_context(
        school, subject_form=form, open_modal="disciplina-editar", editing_subject=subject
    ))


@login_required
def toggle_subject_view(request, subject_id):
    if request.method != "POST":
        raise Http404
    school = _coordinator_school(request)
    subject = get_object_or_404(Subject, pk=subject_id, school=school)
    subject.is_active = not subject.is_active
    subject.save(update_fields=["is_active"])
    log_event("subject_status_changed", actor=request.user, object_type="subject", object_id=subject.pk, result="active" if subject.is_active else "inactive")
    message = "Disciplina reativada." if subject.is_active else "Disciplina desativada. O histórico de avaliações é preservado."
    messages.success(request, message)
    if is_ajax(request):
        return JsonResponse(_structure_toggle_payload(school, "disciplina", subject.is_active, message, request))
    return redirect("accounts:structure")


@login_required
def create_teaching_assignment_view(request):
    school = _coordinator_school(request)
    form = TeachingAssignmentForm(request.POST or None, school=school)
    if request.method == "POST" and form.is_valid():
        assignment = form.save(commit=False)
        assignment.created_by = request.user
        try:
            assignment.save()
        except IntegrityError:
            form.add_error(None, "Esse professor já está vinculado a essa disciplina e turma.")
        else:
            log_event("teaching_assignment_created", actor=request.user, object_type="teaching_assignment")
            messages.success(request, "Vínculo de ensino criado.")
            return redirect("accounts:structure")
    return render(request, "accounts/structure.html", structure_context(school, assignment_form=form, open_modal="vinculo"))


@login_required
def edit_teaching_assignment_view(request, assignment_id):
    school = _coordinator_school(request)
    assignment = get_object_or_404(
        TeachingAssignment.objects.select_related("teacher", "classroom", "subject"),
        pk=assignment_id,
        classroom__school=school,
    )
    if assignment.evaluations.exists():
        messages.warning(request, "Este vínculo já possui avaliações e não pode ser alterado. Desative a turma ou crie um novo vínculo.")
        return redirect("accounts:structure")
    form = TeachingAssignmentForm(request.POST or None, instance=assignment, school=school)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_event("teaching_assignment_updated", actor=request.user, object_type="teaching_assignment", object_id=assignment.pk)
        messages.success(request, "Vínculo de ensino atualizado.")
        return redirect("accounts:structure")
    return render(request, "accounts/structure.html", structure_context(
        school, assignment_form=form, open_modal="vinculo-editar", editing_assignment=assignment
    ))


@login_required
def delete_teaching_assignment_view(request, assignment_id):
    if request.method != "POST":
        raise Http404
    school = _coordinator_school(request)
    assignment = get_object_or_404(TeachingAssignment, pk=assignment_id, classroom__school=school)
    if assignment.evaluations.exists():
        messages.error(request, "Não é possível excluir um vínculo que já possui avaliações. O histórico de resultados é preservado.")
        return redirect("accounts:structure")
    assignment.delete()
    log_event("teaching_assignment_deleted", actor=request.user, object_type="teaching_assignment", object_id=assignment_id)
    message = "Vínculo de ensino excluído."
    messages.success(request, message)
    if is_ajax(request):
        return JsonResponse({
            "ok": True,
            "message": message,
            "count": TeachingAssignment.objects.filter(classroom__school=school).count(),
        })
    return redirect("accounts:structure")


@login_required
def temporary_credential_view(request, user_id):
    school = _coordinator_school(request)
    target = get_object_or_404(User, pk=user_id, school=school, role__in=[User.Role.TEACHER, User.Role.STUDENT], status=User.Status.ACTIVE, email_verified=True, is_active=True)
    if target.pk == request.user.pk:
        raise Http404
    temporary_password = None
    if request.method == "POST":
        temporary_password = secrets.token_urlsafe(18)
        with transaction.atomic():
            target = User.objects.select_for_update().get(pk=target.pk)
            target.set_password(temporary_password)
            target.must_change_password = True
            target.save(update_fields=["password", "must_change_password"])
            log_event("temporary_credential_issued", actor=request.user, object_type="user", object_id=target.pk)
            send_once_async(
                user=target,
                kind="temporary_credential",
                target_type="user",
                target_id=f"{target.pk}:{timezone.now().isoformat()}",
                subject="Uma nova credencial provisória foi gerada na TRILHA",
                heading="Sua coordenação gerou um novo acesso provisório.",
                detail=(
                    "Peça a credencial provisória a quem gerou o acesso e troque a senha "
                    "no primeiro login. Por segurança, a senha provisória nunca é enviada por email."
                ),
                route_name="accounts:password_change",
                cta_label="Trocar minha senha",
                eyebrow="ACESSO PROVISÓRIO",
                footer="Você recebeu este aviso porque a coordenação da sua escola redefiniu seu acesso.",
                email_type="security",
            )
        messages.success(request, "Credencial provisória gerada. Ela aparece uma única vez nesta tela.")
    return render(request, "accounts/temporary_credential.html", {"target": target, "temporary_password": temporary_password})


@login_required
def teacher_classes_view(request):
    user = request.user
    if user.role != User.Role.TEACHER or not user.school_id:
        raise Http404
    assignments = list(
        TeachingAssignment.objects.filter(teacher=user, classroom__is_active=True)
        .select_related("classroom", "subject")
        .order_by("classroom__name", "subject__name")
    )
    classroom_ids = {assignment.classroom_id for assignment in assignments}
    enrollments = (
        Enrollment.objects.filter(classroom_id__in=classroom_ids)
        .select_related("student", "classroom")
        .order_by("classroom__name", "student__first_name", "student__last_name")
    )
    students = []
    for enrollment in enrollments:
        student = enrollment.student
        if not student.is_active or student.status != User.Status.ACTIVE:
            status_key, status_label = "inactive", "Acesso inativo"
        elif not student.email_verified:
            status_key, status_label = "pending", "Convite pendente"
        else:
            status_key, status_label = "active", "Ativo"
        students.append({
            "student": student,
            "classroom": enrollment.classroom,
            "status_key": status_key,
            "status_label": status_label,
        })
    now = timezone.now()
    invitations = list(
        Invitation.objects.filter(school=user.school, classroom_id__in=classroom_ids)
        .select_related("classroom", "invited_by")
        .order_by("-created_at")[:60]
    )
    for invitation in invitations:
        if invitation.accepted_at:
            invitation.status_key, invitation.status_label = "accepted", "Aceito"
        elif invitation.expires_at < now:
            invitation.status_key, invitation.status_label = "expired", "Expirado"
        else:
            invitation.status_key, invitation.status_label = "pending", "Aguardando aceite"
    pending_invitations = [
        invitation for invitation in invitations if invitation.status_key == "pending"
    ]
    students_by_classroom = {}
    for row in students:
        students_by_classroom.setdefault(row["classroom"].pk, []).append(row)
    classes = []
    for assignment in assignments:
        if classes and classes[-1]["classroom"].pk == assignment.classroom_id:
            classes[-1]["subjects"].append(assignment.subject)
        else:
            classes.append({
                "classroom": assignment.classroom,
                "subjects": [assignment.subject],
                "students": students_by_classroom.get(assignment.classroom_id, []),
            })
    return render(request, "accounts/teacher_classes.html", {
        "classes": classes,
        "students": students,
        "student_count": len(students),
        "invitations": invitations,
        "pending_invitations": pending_invitations,
        "coordinator_metrics": coordinator_metrics(user.school, timezone.localdate()),
        "school_metrics": school_general_metrics(
            TeacherEvaluation.objects.filter(teaching_assignment__classroom__school=user.school).select_related("period")
        ),
    })


class SafePasswordResetView(PasswordResetView):
    template_name = "registration/password_reset_form.html"
    email_template_name = "registration/password_reset_email.txt"
    html_email_template_name = "registration/password_reset_email.html"
    subject_template_name = "registration/password_reset_subject.txt"
    success_url = reverse_lazy("accounts:password_reset_done")

    def form_valid(self, form):
        from .utils import public_url

        try:
            reset_base_url = public_url(self.request, "")
            form.save(
                domain_override=reset_base_url.split("//", 1)[-1].rstrip("/"),
                use_https=reset_base_url.startswith("https://"),
                token_generator=self.token_generator,
                from_email=self.from_email,
                email_template_name=self.email_template_name,
                subject_template_name=self.subject_template_name,
                html_email_template_name=self.html_email_template_name,
                request=self.request,
                extra_email_context=self.extra_email_context,
            )
        except Exception:
            log_event("password_reset_requested", object_type="user", result="failed")
        else:
            log_event("password_reset_requested", object_type="user", result="success")
        return HttpResponseRedirect(self.get_success_url())


class SafePasswordResetConfirmView(PasswordResetConfirmView):
    template_name = "registration/password_reset_confirm.html"
    success_url = reverse_lazy("accounts:password_reset_complete")
