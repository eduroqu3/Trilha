from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Prefetch, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .evaluation_metrics import coordinator_metrics, school_general_metrics
from .forms import SchoolDeleteForm, SchoolReviewForm
from .models import EvaluationPeriod, School, Subject, TeacherEvaluation
from .utils import log_event

User = get_user_model()

DEMO_ADMIN_KEY = "trilha_demo_admin_id"
DEMO_USER_KEY = "trilha_demo_user_id"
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
    pending_count = School.objects.filter(
        approval_status=School.ApprovalStatus.PENDING, deleted_at__isnull=True
    ).count()
    recent_schools = _approved_schools().select_related("created_by").order_by("-created_at")[:5]
    return render(request, "accounts/admin_dashboard.html", {
        "pending_count": pending_count,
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
    schools = list(
        _approved_schools().annotate(
            coordinator_count=Count("users", filter=Q(users__role=User.Role.COORDINATOR), distinct=True),
            people_count=Count("users", filter=Q(users__is_active=True), distinct=True),
        ).prefetch_related(
            Prefetch(
                "users",
                queryset=User.objects.filter(role=User.Role.COORDINATOR).order_by("first_name", "last_name"),
                to_attr="coordinator_users",
            ),
        )
    )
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
    today = timezone.localdate()
    coordinators = list(
        User.objects.filter(school=school, role=User.Role.COORDINATOR).order_by("first_name", "last_name")
    )
    recent_cycles = list(EvaluationPeriod.objects.filter(school=school).order_by("-starts_on", "-pk")[:3])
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
        "recent_cycles": recent_cycles,
        "delete_form": SchoolDeleteForm(),
        **_demo_state(request),
    })


@login_required
def admin_school_demo_view(request, school_id):
    _require_admin(request)
    school = get_object_or_404(School.objects.select_related("created_by"), pk=school_id)
    members = list(
        User.objects.filter(school=school).order_by("first_name", "last_name", "email")
    )
    groups = [
        {"role": role, "label": label, "members": [person for person in members if person.role == role]}
        for role, label in DEMO_ROLE_GROUPS
    ]
    return render(request, "accounts/admin_school_demo.html", {
        "school": school,
        "groups": groups,
        "member_count": len(members),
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
    note = form.cleaned_data["review_note"] if form.is_valid() else ""
    with transaction.atomic():
        school.approval_status = School.ApprovalStatus.APPROVED
        school.is_active = True
        school.approved_at = timezone.now()
        school.approved_by = admin
        school.review_note = note
        school.deleted_at = None
        school.deleted_by = None
        school.save(update_fields=["approval_status", "is_active", "approved_at", "approved_by", "review_note", "deleted_at", "deleted_by"])
        User.objects.filter(
            school=school, role=User.Role.COORDINATOR, status=User.Status.PENDING
        ).update(status=User.Status.ACTIVE, is_active=True, email_verified=True)
        log_event("school_approved", actor=admin, object_type="school", object_id=school.pk)
    messages.success(request, f"A escola {school.name} foi aprovada e já pode acessar a TRILHA.")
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
        User.objects.filter(
            school=school, role=User.Role.COORDINATOR, status=User.Status.PENDING
        ).update(status=User.Status.DISABLED, is_active=False)
        log_event("school_rejected", actor=admin, object_type="school", object_id=school.pk)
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
        User.objects.filter(school=school).update(status=User.Status.DISABLED, is_active=False)
        log_event("school_deleted_by_admin", actor=admin, object_type="school", object_id=school.pk)
    messages.success(request, f"{school.name} foi removida da operação. O histórico permanece preservado no banco.")
    return redirect("accounts:admin_schools")


@login_required
def admin_school_metrics_view(request):
    _require_admin(request)
    today = timezone.localdate()
    schools = list(
        _schools_queryset().filter(
            approval_status=School.ApprovalStatus.APPROVED, is_active=True, deleted_at__isnull=True
        ).prefetch_related(
            Prefetch(
                "users",
                queryset=User.objects.filter(role=User.Role.COORDINATOR).order_by("first_name", "last_name"),
                to_attr="coordinator_users",
            ),
            Prefetch(
                "evaluation_periods",
                queryset=EvaluationPeriod.objects.order_by("-starts_on", "-pk"),
                to_attr="recent_cycles",
            ),
        )[:100]
    )
    for school in schools:
        school.coordinator_result = coordinator_metrics(school, today)
        school.general_result = school_general_metrics(
            TeacherEvaluation.objects.filter(teaching_assignment__classroom__school=school).select_related("period"),
            today,
        )
        school.last_cycle = school.recent_cycles[0] if school.recent_cycles else None
    return render(request, "accounts/admin_school_metrics.html", {
        "schools": schools,
        **_demo_state(request),
    })


@login_required
def admin_demo_view(request):
    _require_admin(request)
    demo_users = User.objects.filter(
        status=User.Status.ACTIVE, is_active=True, email_verified=True
    ).exclude(role=User.Role.ADMIN).exclude(is_superuser=True).select_related("school").order_by(
        "first_name", "last_name"
    )
    members = list(demo_users)
    groups = [
        {"role": role, "label": label, "members": [person for person in members if person.role == role]}
        for role, label in DEMO_ROLE_GROUPS
    ]
    return render(request, "accounts/admin_demo.html", {
        "groups": groups,
        "member_count": len(members),
        **_demo_state(request),
    })


@login_required
def admin_demo_login_view(request, user_id):
    if request.method != "POST":
        raise Http404
    admin = _require_admin(request)
    target = get_object_or_404(User.objects.select_related("school"), pk=user_id)
    if _is_admin_account(target):
        raise Http404
    if not target.can_authenticate():
        messages.error(
            request,
            f"{target.get_full_name() or target.email} ainda não tem acesso ativo. Aprove o cadastro da escola antes de entrar nesta conta.",
        )
        return redirect("accounts:admin_demo")

    login(request, target)
    request.session[DEMO_ADMIN_KEY] = admin.pk
    request.session[DEMO_USER_KEY] = target.pk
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
        messages.success(request, "Modo demonstrativo encerrado. Você voltou a ser administração.")
        return redirect("accounts:admin_dashboard")
    logout(request)
    messages.info(request, "A sessão demonstrativa foi encerrada. Entre novamente como administração.")
    return redirect("accounts:login")
