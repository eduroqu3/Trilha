from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.core import signing
from django.db import transaction
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from .evaluation_metrics import coordinator_metrics, school_general_metrics
from .email_notifications import send_once, send_once_async
from .forms import SchoolDeleteForm, SchoolReviewForm
from .models import EvaluationPeriod, School, Subject, TeacherEvaluation
from .utils import log_event

User = get_user_model()

DEMO_ADMIN_KEY = "trilha_demo_admin_id"
DEMO_USER_KEY = "trilha_demo_user_id"
DEMO_SELECTION_KEY = "trilha_demo_account_selection"
DEMO_ROLE_GROUPS = (
    (User.Role.COORDINATOR, "Coordenação"),
    (User.Role.TEACHER, "Professores"),
    (User.Role.STUDENT, "Alunos"),
)


def _is_admin_account(user):
    return bool(user and (user.is_superuser or user.role == User.Role.ADMIN))


def _require_admin(request):
    """Devolve o administrador da sessão.

    Durante a demonstração o usuário logado é outra pessoa, então o administrador
    que abriu o modo demonstrativo continua sendo reconhecido e mantém acesso às
    telas de administração para trocar de conta sem passar pelo login.
    """
    admin_id = request.session.get(DEMO_ADMIN_KEY)
    if admin_id:
        admin = User.objects.filter(pk=admin_id).first()
        if _is_admin_account(admin) and admin.can_authenticate():
            return admin
        request.session.pop(DEMO_ADMIN_KEY, None)
        request.session.pop(DEMO_USER_KEY, None)

    user = request.user
    if not _is_admin_account(user) or not user.can_authenticate():
        raise Http404
    return user


def _demo_state(request):
    return {
        "demo_active": bool(request.session.get(DEMO_ADMIN_KEY)),
        "demo_user_id": request.session.get(DEMO_USER_KEY),
    }


def _approved_schools():
    return School.objects.filter(
        approval_status=School.ApprovalStatus.APPROVED,
        deleted_at__isnull=True,
    )


@login_required
def admin_dashboard_view(request):
    _require_admin(request)
    active_schools = _approved_schools().filter(is_active=True)
    recent_schools = _approved_schools().select_related("created_by").order_by("-created_at")[:5]
    return render(request, "accounts/admin_dashboard.html", {
        "approved_count": active_schools.count(),
        "inactive_count": _approved_schools().filter(is_active=False).count(),
        "people_count": User.objects.filter(
            school__in=active_schools, status=User.Status.ACTIVE, is_active=True
        ).count(),
        "cycle_count": EvaluationPeriod.objects.filter(school__in=active_schools).count(),
        "recent_schools": recent_schools,
        **_demo_state(request),
    })


def _schools_queryset():
    return School.objects.select_related("created_by", "approved_by").annotate(
        teacher_count=Count("users", filter=Q(users__role=User.Role.TEACHER), distinct=True),
        student_count=Count("users", filter=Q(users__role=User.Role.STUDENT), distinct=True),
        coordinator_count=Count("users", filter=Q(users__role=User.Role.COORDINATOR), distinct=True),
        classroom_count=Count("classrooms", filter=Q(classrooms__is_active=True), distinct=True),
        cycle_count=Count("evaluation_periods", distinct=True),
    ).order_by("name")


@login_required
def admin_schools_view(request):
    _require_admin(request)
    schools = list(_approved_schools().select_related("created_by").annotate(
        coordinator_count=Count("users", filter=Q(users__role=User.Role.COORDINATOR), distinct=True),
        people_count=Count("users", filter=Q(users__is_active=True), distinct=True),
    ))
    return render(request, "accounts/admin_schools.html", {
        "schools": schools,
        "pending_count": School.objects.filter(
            approval_status=School.ApprovalStatus.PENDING, deleted_at__isnull=True
        ).count(),
        **_demo_state(request),
    })


@login_required
def admin_school_detail_view(request, school_id):
    _require_admin(request)
    school = get_object_or_404(_schools_queryset(), pk=school_id)
    coordinators = list(
        User.objects.filter(school=school, role=User.Role.COORDINATOR)
        .order_by("first_name", "last_name", "email")
    )
    today = timezone.localdate()
    return render(request, "accounts/admin_school_detail.html", {
        "school": school,
        "coordinators": coordinators,
        "subject_count": Subject.objects.filter(school=school, is_active=True).count(),
        "coordinator_result": coordinator_metrics(school, today),
        "general_result": school_general_metrics(
            TeacherEvaluation.objects.filter(
                teaching_assignment__classroom__school=school
            ).select_related("period"),
            today,
        ),
        "delete_form": SchoolDeleteForm(),
        **_demo_state(request),
    })


@login_required
def admin_school_demo_view(request, school_id):
    admin = _require_admin(request)
    if request.session.get(DEMO_ADMIN_KEY) and request.user.pk != admin.pk:
        login(request, admin)
        request.session[DEMO_ADMIN_KEY] = admin.pk
        request.session.pop(DEMO_USER_KEY, None)
        request.session[DEMO_SELECTION_KEY] = True
    school = get_object_or_404(School.objects.select_related("created_by"), pk=school_id)
    members = list(User.objects.filter(school=school).order_by("first_name", "last_name", "email"))
    groups = [
        {"role": role, "label": label, "members": [person for person in members if person.role == role]}
        for role, label in DEMO_ROLE_GROUPS
    ]
    return render(request, "accounts/admin_school_demo.html", {
        "school": school,
        "creator": school.created_by,
        "groups": groups,
        "member_count": school.users.count(),
        "demo_account_selection": request.session.get(DEMO_SELECTION_KEY, False),
        **_demo_state(request),
    })


@login_required
def admin_demo_accounts_view(request):
    admin = _require_admin(request)
    if request.session.get(DEMO_ADMIN_KEY) and request.user.pk != admin.pk:
        login(request, admin)
        request.session[DEMO_ADMIN_KEY] = admin.pk
        request.session.pop(DEMO_USER_KEY, None)
        request.session[DEMO_SELECTION_KEY] = True

    schools = list(School.objects.filter(deleted_at__isnull=True).order_by("name"))
    members = list(
        User.objects.filter(
            school__deleted_at__isnull=True,
            role__in=[role for role, _label in DEMO_ROLE_GROUPS],
        )
        .select_related("school")
        .order_by("school__name", "role", "first_name", "last_name", "email")
    )
    groups = [
        {"role": role, "label": label, "members": [person for person in members if person.role == role]}
        for role, label in DEMO_ROLE_GROUPS
    ]
    return render(request, "accounts/admin_demo_accounts.html", {
        "groups": groups,
        "school_count": len(schools),
        "member_count": len(members),
        "demo_account_selection": request.session.get(DEMO_SELECTION_KEY, False),
        **_demo_state(request),
    })


@login_required
def admin_registrations_view(request):
    _require_admin(request)
    pending_schools = list(
        School.objects.filter(
            approval_status=School.ApprovalStatus.PENDING, deleted_at__isnull=True
        ).select_related("created_by").annotate(
            coordinator_count=Count("users", filter=Q(users__role=User.Role.COORDINATOR), distinct=True),
        ).order_by("created_at")
    )
    decided_schools = list(
        School.objects.filter(
            approval_status__in=[School.ApprovalStatus.APPROVED, School.ApprovalStatus.REJECTED],
            deleted_at__isnull=True,
        ).select_related("created_by", "approved_by").order_by("-approved_at", "-created_at")[:12]
    )
    return render(request, "accounts/admin_registrations.html", {
        "pending_schools": pending_schools,
        "pending_count": len(pending_schools),
        "decided_schools": decided_schools,
        **_demo_state(request),
    })


@login_required
def admin_school_approve_view(request, school_id):
    if request.method != "POST":
        raise Http404
    admin = _require_admin(request)
    school = get_object_or_404(School, pk=school_id)
    form = SchoolReviewForm(request.POST)
    was_approved = school.approval_status == School.ApprovalStatus.APPROVED
    note = form.cleaned_data["review_note"] if form.is_valid() and "review_note" in request.POST else (school.review_note if was_approved else "")
    with transaction.atomic():
        school.approval_status = School.ApprovalStatus.APPROVED
        school.is_active = True
        if not was_approved:
            school.approved_at = timezone.now()
        if not was_approved:
            school.approved_by = admin
        school.review_note = note
        school.deleted_at = None
        school.deleted_by = None
        update_fields = ["approval_status", "is_active", "review_note", "deleted_at", "deleted_by"]
        if not was_approved:
            update_fields.extend(["approved_at", "approved_by"])
        school.save(update_fields=update_fields)
        creator = User.objects.select_for_update().filter(pk=school.created_by_id, school=school, role=User.Role.COORDINATOR).first()
        if creator and creator.status in {User.Status.PENDING, User.Status.DISABLED}:
            creator.status = User.Status.ACTIVE
            creator.is_active = True
            creator.email_verified = False
            creator.save(update_fields=["status", "is_active", "email_verified"])
        log_event("school_approval_email_resent" if was_approved else "school_approved", actor=admin, object_type="school", object_id=school.pk)
    delivered = False
    if creator and not creator.email_verified:
        token = signing.dumps([creator.pk, creator.email], salt="trilha.school-email-confirmation")
        path = reverse("accounts:confirm_school_email", args=[token])
        base = getattr(settings, "PUBLIC_BASE_URL", "").rstrip("/")
        link = f"{base}{path}" if base else request.build_absolute_uri(path)
        delivered = send_once(
            user=creator,
            kind="school_approved",
            target_type="school",
            target_id=school.pk,
            subject="Escola aprovada: confirme seu email na TRILHA",
            heading="Confirme seu email",
            detail=(
                f"A escola {school.name} foi aprovada. Confirme que este endereço pertence a você "
                "para liberar o primeiro acesso à TRILHA. O link expira em 3 dias."
            ),
            link=link,
            cta_label="Confirmar meu email",
            eyebrow="ESCOLA APROVADA",
            footer=(
                "Se você não solicitou este cadastro, ignore esta mensagem. "
                "Nenhuma senha será pedida por email."
            ),
            require_verified=False,
            require_school=False,
            force=was_approved,
            email_type="school-approval-confirmation",
        )
        log_event("school_approval_email_sent", actor=admin, object_type="user", object_id=creator.pk, result="success" if delivered else "failed")
    if delivered:
        messages.success(request, f"A escola {school.name} foi aprovada. Enviamos à coordenação criadora o link para confirmar o email.")
    elif creator and not creator.email_verified:
        messages.error(request, f"A escola {school.name} está aprovada, mas não foi possível enviar o email. Use Reenviar confirmação no detalhe da escola; o acesso continuará bloqueado até a confirmação.")
    else:
        messages.success(request, f"A escola {school.name} foi aprovada.")
    return redirect("accounts:admin_registrations")


@login_required
def admin_school_reject_view(request, school_id):
    if request.method != "POST":
        raise Http404
    admin = _require_admin(request)
    school = get_object_or_404(School, pk=school_id)
    form = SchoolReviewForm(request.POST)
    note = form.cleaned_data["review_note"] if form.is_valid() else ""
    with transaction.atomic():
        school.approval_status = School.ApprovalStatus.REJECTED
        school.is_active = False
        school.review_note = note
        school.save(update_fields=["approval_status", "is_active", "review_note"])
        creators = list(
            User.objects.filter(school=school, role=User.Role.COORDINATOR)
            .select_related("school")
        )
        User.objects.filter(
            school=school, role=User.Role.COORDINATOR, status=User.Status.PENDING
        ).update(status=User.Status.DISABLED, is_active=False)
        log_event("school_rejected", actor=admin, object_type="school", object_id=school.pk)
    for creator in creators:
        detail = f"O cadastro da escola {school.name} não foi aprovado nesta análise."
        if note:
            detail += f" Observação da administração: {note}"
        send_once_async(
            user=creator,
            kind="school_rejected",
            target_type="school",
            target_id=school.pk,
            subject="Cadastro de escola não aprovado na TRILHA",
            heading="Cadastro não aprovado",
            detail=detail,
            route_name="home",
            cta_label="Conhecer a TRILHA",
            eyebrow="CADASTRO RECUSADO",
            footer=(
                "Este é um aviso automático sobre a análise do cadastro. "
                "Se precisar de mais informações, responda à administração da TRILHA."
            ),
            allow_inactive=True,
            email_type="school-rejection",
        )
    messages.success(request, f"O cadastro de {school.name} foi recusado. A observação fica registrada.")
    return redirect("accounts:admin_registrations")


@login_required
def admin_school_toggle_view(request, school_id):
    if request.method != "POST":
        raise Http404
    admin = _require_admin(request)
    school = get_object_or_404(School, pk=school_id)
    if school.approval_status != School.ApprovalStatus.APPROVED:
        messages.error(request, "Aprove a escola antes de ativar ou desativar o acesso.")
        return redirect("accounts:admin_registrations")
    school.is_active = not school.is_active
    school.save(update_fields=["is_active"])
    log_event(
        "school_status_changed", actor=admin, object_type="school", object_id=school.pk,
        result="active" if school.is_active else "inactive",
    )
    for coordinator in User.objects.filter(school=school, role=User.Role.COORDINATOR, status=User.Status.ACTIVE):
        if school.is_active:
            send_once_async(
                user=coordinator,
                kind="school_reactivated",
                target_type="school",
                target_id=f"{school.pk}:{timezone.now().date().isoformat()}",
                subject=f"O acesso da escola {school.name} foi reativado na TRILHA",
                heading="A escola voltou a operar na TRILHA.",
                detail=(
                    "A administração reativou o acesso da escola. Ciclos, resultados, "
                    "devolutivas e avisos voltaram a funcionar para todos os perfis."
                ),
                route_name="accounts:dashboard",
                cta_label="Abrir o painel",
                eyebrow="ESCOLA REATIVADA",
                footer="Você recebeu este aviso porque coordena esta escola na TRILHA.",
                email_type="school-status",
            )
        else:
            send_once_async(
                user=coordinator,
                kind="school_deactivated",
                target_type="school",
                target_id=f"{school.pk}:{timezone.now().date().isoformat()}",
                subject=f"O acesso da escola {school.name} foi desativado na TRILHA",
                heading="O acesso da escola está pausado.",
                detail=(
                    "A administração desativou temporariamente o acesso da escola. "
                    "Enquanto isso, a área interna fica indisponível para todos os perfis, "
                    "e o histórico permanece preservado."
                ),
                route_name="home",
                cta_label="Conhecer a TRILHA",
                eyebrow="ESCOLA DESATIVADA",
                footer="Se você precisa de mais informações, responda à administração da TRILHA.",
                require_school=False,
                email_type="school-status",
            )
    messages.success(request, f"{school.name} foi {'ativada' if school.is_active else 'desativada'}.")
    return redirect("accounts:admin_school_detail", school_id=school.pk)


@login_required
def admin_school_delete_view(request, school_id):
    if request.method != "POST":
        raise Http404
    admin = _require_admin(request)
    school = get_object_or_404(School, pk=school_id)
    form = SchoolDeleteForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Confirme a exclusão marcando a caixa de ciência.")
        return redirect("accounts:admin_school_detail", school_id=school.pk)
    if form.cleaned_data["confirm_name"].strip() != school.name:
        messages.error(request, "O nome digitado não confere com o nome da escola.")
        return redirect("accounts:admin_school_detail", school_id=school.pk)
    with transaction.atomic():
        school.is_active = False
        school.deleted_at = timezone.now()
        school.deleted_by = admin
        school.save(update_fields=["is_active", "deleted_at", "deleted_by"])
        coordinators = list(User.objects.filter(school=school, role=User.Role.COORDINATOR).select_related("school"))
        User.objects.filter(school=school).update(status=User.Status.DISABLED, is_active=False)
        log_event("school_deleted_by_admin", actor=admin, object_type="school", object_id=school.pk)
    for coordinator in coordinators:
        send_once_async(
            user=coordinator,
            kind="school_removed",
            target_type="school",
            target_id=school.pk,
            subject=f"A escola {school.name} foi removida da TRILHA",
            heading="A escola foi removida da operação.",
            detail=(
                "A administração removeu esta escola da TRILHA e desativou os acessos. "
                "O histórico de ciclos e respostas permanece preservado no banco, "
                "sem exibição na área interna."
            ),
            route_name="home",
            cta_label="Conhecer a TRILHA",
            eyebrow="ESCOLA REMOVIDA",
            footer="Este é um aviso automático sobre a operação da TRILHA.",
            allow_inactive=True,
            require_school=False,
            email_type="school-status",
        )
    messages.success(request, f"{school.name} foi removida da operação. O histórico permanece preservado no banco.")
    return redirect("accounts:admin_schools")


@login_required
def admin_demo_login_view(request, school_id, user_id):
    if request.method != "POST":
        raise Http404
    admin = _require_admin(request)
    school = get_object_or_404(School, pk=school_id)
    target = get_object_or_404(User.objects.select_related("school"), pk=user_id, school=school)
    if _is_admin_account(target):
        raise Http404
    if not target.can_authenticate():
        messages.error(
            request,
            f"{target.get_full_name() or target.email} ainda não tem acesso ativo. Aprove o cadastro da escola antes de entrar nesta conta.",
        )
        return redirect("accounts:admin_school_demo", school_id=school.pk)

    login(request, target)
    request.session[DEMO_ADMIN_KEY] = admin.pk
    request.session[DEMO_USER_KEY] = target.pk
    request.session.pop(DEMO_SELECTION_KEY, None)
    log_event("demo_session_started", actor=admin, object_type="user", object_id=target.pk)
    messages.info(
        request,
        f"Você entrou como {target.get_full_name() or target.email}. Todas as ações desta conta estão liberadas.",
    )
    return redirect("accounts:dashboard")


@login_required
def demo_exit_view(request):
    if request.method != "POST":
        raise Http404
    admin_id = request.session.get(DEMO_ADMIN_KEY)
    admin = User.objects.filter(pk=admin_id).first() if admin_id else None
    if _is_admin_account(admin) and admin.can_authenticate():
        login(request, admin)
        request.session.pop(DEMO_ADMIN_KEY, None)
        request.session.pop(DEMO_USER_KEY, None)
        request.session.pop(DEMO_SELECTION_KEY, None)
        messages.success(request, "Modo demonstrativo encerrado. Você voltou a ser administração.")
        return redirect("accounts:admin_dashboard")
    logout(request)
    messages.info(request, "A sessão demonstrativa foi encerrada. Entre novamente como administração.")
    return redirect("accounts:login")
