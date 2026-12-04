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
from .models import EvaluationPeriod, School, TeacherEvaluation
from .utils import log_event

User = get_user_model()

DEMO_ADMIN_KEY = "trilha_demo_admin_id"
DEMO_USER_KEY = "trilha_demo_user_id"


def _require_admin(request):
    user = request.user
    if not (user.is_superuser or user.role == User.Role.ADMIN) or not user.can_authenticate():
        raise Http404
    return user


@login_required
def admin_dashboard_view(request):
    _require_admin(request)
    pending_schools = School.objects.filter(
        approval_status=School.ApprovalStatus.PENDING
    ).select_related("created_by").annotate(
        teacher_count=Count("users", filter=Q(users__role=User.Role.TEACHER), distinct=True),
    ).order_by("created_at")
    approved_schools = School.objects.filter(
        approval_status=School.ApprovalStatus.APPROVED, is_active=True
    )
    recent_audit = School.objects.filter(approval_status=School.ApprovalStatus.APPROVED).order_by("-created_at")[:5]
    return render(request, "accounts/admin_dashboard.html", {
        "pending_schools": pending_schools,
        "pending_count": pending_schools.count(),
        "approved_count": approved_schools.count(),
        "people_count": User.objects.filter(
            school__in=approved_schools, status=User.Status.ACTIVE, is_active=True
        ).count(),
        "cycle_count": EvaluationPeriod.objects.filter(school__in=approved_schools).count(),
        "recent_schools": recent_audit,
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
    status = request.GET.get("situacao", "")
    query = request.GET.get("q", "").strip()
    schools = _schools_queryset()
    if status in {choice for choice, _ in School.ApprovalStatus.choices}:
        schools = schools.filter(approval_status=status)
    elif status == "inactive":
        schools = schools.filter(is_active=False)
    elif status == "active":
        schools = schools.filter(is_active=True)
    if query:
        schools = schools.filter(
            Q(name__icontains=query)
            | Q(created_by__email__icontains=query)
            | Q(created_by__first_name__icontains=query)
            | Q(created_by__last_name__icontains=query)
        )
    schools = list(schools[:200])
    return render(request, "accounts/admin_schools.html", {
        "schools": schools,
        "status": status,
        "query": query,
        "status_choices": School.ApprovalStatus.choices,
        "pending_count": School.objects.filter(approval_status=School.ApprovalStatus.PENDING).count(),
        "delete_form": SchoolDeleteForm(),
        "review_form": SchoolReviewForm(),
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
    return redirect("accounts:admin_schools")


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
    return redirect("accounts:admin_schools")


@login_required
def admin_school_toggle_view(request, school_id):
    if request.method != "POST":
        raise Http404
    admin = _require_admin(request)
    school = get_object_or_404(School, pk=school_id)
    if school.approval_status != School.ApprovalStatus.APPROVED:
        messages.error(request, "Aprove a escola antes de ativar ou desativar o acesso.")
        return redirect("accounts:admin_schools")
    school.is_active = not school.is_active
    school.save(update_fields=["is_active"])
    log_event(
        "school_status_changed", actor=admin, object_type="school", object_id=school.pk,
        result="active" if school.is_active else "inactive",
    )
    messages.success(request, f"{school.name} foi {'ativada' if school.is_active else 'desativada'}.")
    return redirect("accounts:admin_schools")


@login_required
def admin_school_delete_view(request, school_id):
    if request.method != "POST":
        raise Http404
    admin = _require_admin(request)
    school = get_object_or_404(School, pk=school_id)
    form = SchoolDeleteForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Confirme a exclusão marcando a caixa de ciência.")
        return redirect("accounts:admin_schools")
    if form.cleaned_data["confirm_name"].strip() != school.name:
        messages.error(request, "O nome digitado não confere com o nome da escola.")
        return redirect("accounts:admin_schools")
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
            approval_status=School.ApprovalStatus.APPROVED, is_active=True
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
    return render(request, "accounts/admin_school_metrics.html", {"schools": schools})


@login_required
def admin_demo_view(request):
    _require_admin(request)
    demo_users = User.objects.filter(
        status=User.Status.ACTIVE, is_active=True, email_verified=True
    ).exclude(role=User.Role.ADMIN).order_by("role", "first_name", "last_name")
    schools = list(
        School.objects.filter(
            approval_status=School.ApprovalStatus.APPROVED, is_active=True
        )
        .annotate(user_count=Count("users", filter=Q(users__in=demo_users), distinct=True))
        .prefetch_related(Prefetch("users", queryset=demo_users, to_attr="demo_users"))
        .order_by("name")[:100]
    )
    return render(request, "accounts/admin_demo.html", {
        "schools": schools,
        "role_choices": [
            (User.Role.COORDINATOR, "Coordenação"),
            (User.Role.TEACHER, "Professores"),
            (User.Role.STUDENT, "Alunos"),
        ],
    })


@login_required
def admin_demo_login_view(request, user_id):
    if request.method != "POST":
        raise Http404
    admin = _require_admin(request)
    target = get_object_or_404(
        User.objects.select_related("school"),
        pk=user_id,
        status=User.Status.ACTIVE,
        is_active=True,
        email_verified=True,
    )
    if target.role == User.Role.ADMIN or target.is_superuser:
        raise Http404
    if not target.can_authenticate():
        messages.error(request, "Esta conta não está disponível para demonstração.")
        return redirect("accounts:admin_demo")
    login(request, target)
    request.session[DEMO_ADMIN_KEY] = admin.pk
    request.session[DEMO_USER_KEY] = target.pk
    log_event("demo_session_started", actor=admin, object_type="user", object_id=target.pk)
    messages.info(request, "Modo demonstrativo ativo. As ações de escrita estão bloqueadas.")
    return redirect("accounts:dashboard")


@login_required
def demo_exit_view(request):
    if request.method != "POST":
        raise Http404
    admin_id = request.session.get(DEMO_ADMIN_KEY)
    admin = User.objects.filter(pk=admin_id).first() if admin_id else None
    if admin and admin.can_authenticate() and (admin.is_superuser or admin.role == User.Role.ADMIN):
        login(request, admin)
        request.session.pop(DEMO_ADMIN_KEY, None)
        request.session.pop(DEMO_USER_KEY, None)
        messages.success(request, "Modo demonstrativo encerrado.")
        return redirect("accounts:admin_demo")
    logout(request)
    messages.info(request, "A sessão demonstrativa foi encerrada. Entre novamente como administração.")
    return redirect("accounts:login")
