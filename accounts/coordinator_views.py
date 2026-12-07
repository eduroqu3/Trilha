from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from .cycle_config import (
    WIZARD_STEPS,
    WIZARD_STEP_KEYS,
    active_catalog_questions,
    add_assignments,
    catalog_questions,
    default_selection,
    eligible_assignments,
    group_assignments,
    next_step,
    participant_groups,
    participants_are_locked,
    participants_summary,
    period_status,
    period_evaluations,
    questionnaire_is_locked,
    questionnaire_validation,
    questions_for_period,
    remove_evaluation,
    save_selection,
    selection_has_responses,
    selection_queryset,
    step_state,
)
from .evaluation_metrics import MINIMUM_DISCLOSURE_COUNT
from .forms import CycleDataForm, CycleQuestionnaireForm, UserEditForm
from .email_notifications import send_once
from .results_panel import RESULTS_TABS, build_coordination_panel
from .models import (
    AnonymousComment,
    Classroom,
    EvaluationPeriod,
    EvaluationQuestion,
    Invitation,
    Subject,
    TeacherEvaluation,
    TeachingAssignment,
)
from .utils import log_event

User = get_user_model()

MINIMUM_DISCLOSURE_COUNT = MINIMUM_DISCLOSURE_COUNT
MODERATION_PAGE_SIZE = 8

def _coordinator_school(request):
    user = request.user
    if user.role != User.Role.COORDINATOR or not user.school_id or not user.school.is_active:
        raise Http404
    return user.school


def _school_people(school):
    return User.objects.filter(school=school).order_by("role", "last_name", "first_name")


def _period_status(period, today):
    return period_status(period, today)


@login_required
def users_view(request):
    school = _coordinator_school(request)
    people = list(_school_people(school))
    context = {
        "school": school,
        "coordinators": [person for person in people if person.role == User.Role.COORDINATOR],
        "teachers": [person for person in people if person.role == User.Role.TEACHER],
        "students": [person for person in people if person.role == User.Role.STUDENT],
        "people_count": len(people),
        "pending_invitations": Invitation.objects.filter(
            school=school, accepted_at__isnull=True
        ).select_related("invited_by", "classroom").order_by("-created_at"),
        "open_modal": "",
    }
    edit_id = request.GET.get("editar", "")
    if edit_id.isdigit():
        person = get_object_or_404(User, pk=int(edit_id), school=school)
        context.update({
            "open_modal": "usuario-editar",
            "editing_user": person,
            "user_form": UserEditForm(instance=person),
        })
    return render(request, "accounts/users.html", context)


@login_required
def user_edit_view(request, user_id):
    school = _coordinator_school(request)
    person = get_object_or_404(User, pk=user_id, school=school)
    form = UserEditForm(request.POST or None, instance=person)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_event("user_updated", actor=request.user, object_type="user", object_id=person.pk)
        messages.success(request, "Dados da pessoa atualizados.")
        return redirect("accounts:users")
    people = list(_school_people(school))
    return render(request, "accounts/users.html", {
        "school": school,
        "coordinators": [item for item in people if item.role == User.Role.COORDINATOR],
        "teachers": [item for item in people if item.role == User.Role.TEACHER],
        "students": [item for item in people if item.role == User.Role.STUDENT],
        "people_count": len(people),
        "pending_invitations": Invitation.objects.filter(
            school=school, accepted_at__isnull=True
        ).select_related("invited_by", "classroom").order_by("-created_at"),
        "open_modal": "usuario-editar",
        "editing_user": person,
        "user_form": form,
    })


@login_required
def user_toggle_status_view(request, user_id):
    if request.method != "POST":
        raise Http404
    school = _coordinator_school(request)
    person = get_object_or_404(User, pk=user_id, school=school)
    if person.pk == request.user.pk:
        messages.error(request, "Você não pode desativar o próprio acesso.")
        return redirect("accounts:users")
    if person.role == User.Role.COORDINATOR:
        active_coordinators = User.objects.filter(
            school=school, role=User.Role.COORDINATOR, status=User.Status.ACTIVE, is_active=True
        ).exclude(pk=person.pk)
        if person.status == User.Status.ACTIVE and not active_coordinators.exists():
            messages.error(request, "A escola precisa manter ao menos uma coordenação ativa.")
            return redirect("accounts:users")
    if person.status == User.Status.ACTIVE:
        person.status = User.Status.DISABLED
        person.is_active = False
        result = "inactive"
        message = "Acesso desativado. O histórico e as métricas da pessoa são preservados."
    else:
        person.status = User.Status.ACTIVE
        person.is_active = True
        person.email_verified = True
        result = "active"
        message = "Acesso reativado."
    person.save(update_fields=["status", "is_active", "email_verified"])
    log_event("user_status_changed", actor=request.user, object_type="user", object_id=person.pk, result=result)
    if result == "inactive":
        send_once(
            user=person,
            kind="access_disabled",
            target_type="user",
            target_id=f"{person.pk}:{timezone.now().date().isoformat()}",
            subject="Seu acesso à TRILHA foi desativado",
            heading="Seu acesso foi desativado.",
            detail=(
                f"A coordenação de {school.name} desativou seu acesso à área interna. "
                "O histórico da sua participação continua preservado."
            ),
            route_name="home",
            cta_label="Conhecer a TRILHA",
            eyebrow="ACESSO DESATIVADO",
            footer="Se você acredita que isto foi um engano, fale com a coordenação da sua escola.",
            allow_inactive=True,
            require_school=False,
            email_type="security",
        )
    else:
        send_once(
            user=person,
            kind="access_reactivated",
            target_type="user",
            target_id=f"{person.pk}:{timezone.now().date().isoformat()}",
            subject="Seu acesso à TRILHA foi reativado",
            heading="Seu acesso voltou.",
            detail=(
                f"A coordenação de {school.name} reativou seu acesso. "
                "Entre com sua senha atual; se ela não funcionar, peça uma credencial provisória."
            ),
            route_name="accounts:login",
            cta_label="Entrar na TRILHA",
            eyebrow="ACESSO REATIVADO",
            footer="Você recebeu este aviso porque seu acesso foi reativado na TRILHA.",
            email_type="security",
        )
    messages.success(request, message)
    return redirect("accounts:users")


@login_required
def invitation_cancel_view(request, invitation_id):
    if request.method != "POST":
        raise Http404
    school = _coordinator_school(request)
    invitation = get_object_or_404(Invitation, pk=invitation_id, school=school, accepted_at__isnull=True)
    invitation.delete()
    log_event("invitation_cancelled", actor=request.user, object_type="invitation", object_id=invitation_id)
    messages.success(request, "Convite cancelado.")
    return redirect("accounts:users")


@login_required
def cycles_view(request):
    school = _coordinator_school(request)
    today = timezone.localdate()
    periods = (
        EvaluationPeriod.objects.filter(school=school)
        .annotate(
            evaluation_count=Count("teacher_evaluations", distinct=True),
            answers_count=Count("teacher_evaluations__answer_sheets", distinct=True),
            question_count=Count("question_selection", distinct=True),
        )
        .order_by("-starts_on", "-pk")
    )
    for period in periods:
        period.status = _period_status(period, today)
    return render(request, "accounts/cycles.html", {
        "school": school,
        "periods": periods,
        "today": today,
        "published_count": sum(1 for period in periods if period.is_published),
        "draft_count": sum(1 for period in periods if not period.is_published),
    })


def _wizard_url(period, step):
    return reverse("accounts:cycle_wizard", args=[period.pk, step])


def _wizard_context(request, period, step, form=None):
    validation = questionnaire_validation(period)
    evaluations = list(period_evaluations(period).annotate(sheet_count=Count("answer_sheets")))
    selected_ids = {evaluation.teaching_assignment_id for evaluation in evaluations}
    eligible = list(eligible_assignments(period.school))
    selection = list(selection_queryset(period))
    selected_questions = {item.question_id: item for item in selection}
    catalog_rows = [
        {
            "question": question,
            "selected": question.pk in selected_questions,
            "position": selected_questions[question.pk].position if question.pk in selected_questions else "",
        }
        for question in catalog_questions()
    ]
    catalog_rows.sort(key=lambda row: (
        0 if row["selected"] else 1,
        row["position"] if row["selected"] else 0,
        row["question"].position,
        row["question"].pk,
    ))
    selected_rank = 0
    for index, row in enumerate(catalog_rows, start=1):
        if row["selected"]:
            selected_rank += 1
            row["rank"] = selected_rank
            row["order"] = selected_rank
        else:
            row["rank"] = ""
            row["order"] = len(catalog_rows) + index
    context = {
        "period": period,
        "step": step,
        "steps": WIZARD_STEPS,
        "step_state": step_state(period, step),
        "validation": validation,
        "evaluations": evaluations,
        "participants": participants_summary(period),
        "participant_count": len(evaluations),
        "selected_assignment_ids": selected_ids,
        "eligible_assignments": eligible,
        "eligible_count": len(eligible),
        "new_assignments": [assignment for assignment in eligible if assignment.pk not in selected_ids],
        "selection": selection,
        "catalog_rows": catalog_rows,
        "catalog": catalog_questions(),
        "active_catalog": active_catalog_questions(),
        "questionnaire_locked": questionnaire_is_locked(period),
        "participants_locked": participants_are_locked(period),
        "is_draft": not period.is_published,
        "has_responses": selection_has_responses(period),
        "period_status": _period_status(period, timezone.localdate()),
        "teacher_groups": participant_groups(period.school, "professor", eligible),
        "subject_groups": participant_groups(period.school, "disciplina", eligible),
        "classroom_groups": participant_groups(period.school, "turma", eligible),
    }
    if form is not None:
        context["form"] = form
    elif step == "dados":
        context["form"] = CycleDataForm(instance=period)
    elif step == "questionario":
        context["form"] = CycleQuestionnaireForm(initial={
            "questions": [selection.question_id for selection in context["selection"]]
        })
    return context


@login_required
def cycle_wizard_view(request, period_id=None, step="dados"):
    school = _coordinator_school(request)
    if step not in WIZARD_STEP_KEYS:
        raise Http404
    period = None
    if period_id is not None:
        period = get_object_or_404(
            EvaluationPeriod.objects.select_related("school"), pk=period_id, school=school
        )
    elif step != "dados":
        raise Http404

    if period is None:
        form = CycleDataForm(request.POST or None)
        if request.method == "POST" and form.is_valid():
            with transaction.atomic():
                period = form.save(commit=False)
                period.school = school
                period.created_by = request.user
                period.is_published = False
                period.save()
                default_selection(period)
                log_event("evaluation_period_created", actor=request.user, object_type="evaluation_period", object_id=period.pk)
            messages.success(request, "Ciclo salvo como rascunho. Agora modele o questionário e defina os participantes.")
            return redirect(_wizard_url(period, "questionario"))
        return render(request, "accounts/cycle_wizard.html", {
            "period": None,
            "step": "dados",
            "steps": WIZARD_STEPS,
            "step_state": [
                {
                    "key": key,
                    "label": label,
                    "complete": False,
                    "detail": "Aguardando o cadastro do ciclo." if key == "dados" else "Disponível após salvar os dados.",
                    "current": key == "dados",
                }
                for key, label in WIZARD_STEPS
            ],
            "form": form,
            "is_new": True,
            "period_status": {"key": "draft", "label": "Rascunho"},
            "validation": {"valid": False, "errors": [], "count": 0},
        })

    if step == "dados":
        form = CycleDataForm(request.POST or None, instance=period)
        if request.method == "POST" and form.is_valid():
            form.save()
            log_event("evaluation_period_updated", actor=request.user, object_type="evaluation_period", object_id=period.pk)
            messages.success(request, "Dados e período do ciclo atualizados.")
            return redirect(_wizard_url(period, "questionario"))
        return render(request, "accounts/cycle_wizard.html", _wizard_context(request, period, step, form))

    if step == "questionario":
        if request.method == "POST" and questionnaire_is_locked(period):
            messages.error(request, "O questionário deste ciclo já foi aplicado. Para preservar o histórico, ele não pode mais ser alterado.")
            return redirect(_wizard_url(period, "questionario"))
        form = CycleQuestionnaireForm(request.POST or None)
        if request.method == "POST" and form.is_valid():
            order = {}
            for question in form.cleaned_data["questions"]:
                raw = request.POST.get(f"ordem_{question.pk}", "").strip()
                if raw.isdigit():
                    order[question.pk] = int(raw)
            save_selection(period, [question.pk for question in form.cleaned_data["questions"]], order)
            log_event("evaluation_period_questionnaire_updated", actor=request.user, object_type="evaluation_period", object_id=period.pk)
            messages.success(request, "Questionário do ciclo salvo.")
            return redirect(_wizard_url(period, next_step(step)))
        return render(request, "accounts/cycle_wizard.html", _wizard_context(request, period, step, form))

    if step == "vinculos":
        if request.method == "POST":
            action = request.POST.get("action", "")
            if action == "continue":
                return redirect(_wizard_url(period, "revisao"))
            if participants_are_locked(period):
                messages.error(request, "Este ciclo já está em andamento ou possui respostas. Os participantes permanecem preservados.")
                return redirect(_wizard_url(period, "vinculos"))
            try:
                if action == "add_manual":
                    created = add_assignments(period, [int(value) for value in request.POST.getlist("assignments") if value.isdigit()])
                elif action == "add_school":
                    created = add_assignments(period, list(eligible_assignments(school).values_list("pk", flat=True)))
                elif action == "add_group":
                    mode = request.POST.get("mode", "")
                    ids = [int(value) for value in request.POST.getlist("group_ids") if value.isdigit()]
                    created = add_assignments(period, [assignment.pk for assignment in group_assignments(school, mode, ids)])
                elif action == "remove":
                    evaluation_id = request.POST.get("evaluation_id", "")
                    if not evaluation_id.isdigit():
                        raise ValueError("Vínculo inválido.")
                    remove_evaluation(period, int(evaluation_id))
                    created = 0
                else:
                    raise ValueError("Ação desconhecida.")
            except ValueError as error:
                messages.error(request, str(error))
                return redirect(_wizard_url(period, "vinculos"))
            if action == "remove":
                messages.success(request, "Vínculo removido do ciclo.")
            else:
                messages.success(
                    request,
                    f"{created} vínculo(s) incluído(s)." if created else "Os vínculos escolhidos já participavam do ciclo.",
                )
            log_event("evaluation_period_participants_updated", actor=request.user, object_type="evaluation_period", object_id=period.pk)
            return redirect(_wizard_url(period, next_step(step) if request.POST.get("continue") else step))
        return render(request, "accounts/cycle_wizard.html", _wizard_context(request, period, step))

    # revisão final
    validation = questionnaire_validation(period)
    evaluation_count = period.teacher_evaluations.count()
    if request.method == "POST":
        action = request.POST.get("action", "activate")
        if action == "activate":
            errors = list(validation["errors"])
            if not evaluation_count:
                errors.append("Inclua ao menos um vínculo participante antes de ativar o ciclo.")
            if errors:
                for error in errors:
                    messages.error(request, error)
                return redirect(_wizard_url(period, "revisao"))
            period.is_published = True
            period.save(update_fields=["is_published"])
            log_event("evaluation_period_activated", actor=request.user, object_type="evaluation_period", object_id=period.pk)
            teacher_ids = set(
                period.teacher_evaluations.values_list("teaching_assignment__teacher_id", flat=True)
            )
            for teacher in User.objects.filter(pk__in=teacher_ids, school=school):
                send_once(
                    user=teacher,
                    kind="cycle_activated",
                    target_type="evaluation_period",
                    target_id=period.pk,
                    subject=f"Ciclo aberto na TRILHA: {period.name}",
                    heading="Um ciclo de escuta foi aberto.",
                    detail=(
                        f"O ciclo “{period.name}” está aberto de "
                        f"{period.starts_on.strftime('%d/%m/%Y')} a {period.ends_on.strftime('%d/%m/%Y')}. "
                        "Acompanhe a participação e os resultados liberados na sua área."
                    ),
                    route_name="accounts:teacher_results",
                    cta_label="Ver meus resultados",
                    eyebrow="CICLO ABERTO",
                    footer="Você recebeu este aviso porque leciona em turmas participantes deste ciclo.",
                )
            messages.success(request, "Ciclo ativado. Ele já aparece para os alunos das turmas participantes.")
            return redirect("accounts:cycle_detail", period_id=period.pk)
        if action == "draft":
            if period.teacher_evaluations.filter(answer_sheets__isnull=False).exists():
                messages.error(request, "Um ciclo com respostas não pode voltar a rascunho.")
            else:
                period.is_published = False
                period.save(update_fields=["is_published"])
                messages.info(request, "Ciclo voltou a ser rascunho e não aparece para os alunos.")
            return redirect(_wizard_url(period, "revisao"))
    return render(request, "accounts/cycle_wizard.html", _wizard_context(request, period, step))


@login_required
def cycle_detail_view(request, period_id):
    school = _coordinator_school(request)
    period = get_object_or_404(EvaluationPeriod, pk=period_id, school=school)
    evaluations = (
        period_evaluations(period)
        .annotate(response_count=Count("answer_sheets"))
    )
    rows = [
        {
            "evaluation": evaluation,
            "response_count": evaluation.response_count,
            "released": evaluation.response_count >= MINIMUM_DISCLOSURE_COUNT,
        }
        for evaluation in evaluations
    ]
    pending_comments = AnonymousComment.objects.filter(
        evaluation__period=period,
        status=AnonymousComment.Status.PENDING,
    ).count()
    return render(request, "accounts/cycle_detail.html", {
        "school": school,
        "period": period,
        "status": _period_status(period, timezone.localdate()),
        "rows": rows,
        "released_count": sum(1 for row in rows if row["released"]),
        "total_responses": sum(row["response_count"] for row in rows),
        "pending_comments": pending_comments,
        "validation": questionnaire_validation(period),
        "selection": list(selection_queryset(period)),
        "participants": participants_summary(period),
        "is_draft": not period.is_published,
        "participants_locked": participants_are_locked(period),
        "questionnaire_locked": questionnaire_is_locked(period),
    })


@login_required
def cycle_edit_view(request, period_id):
    _coordinator_school(request)
    return redirect("accounts:cycle_wizard", period_id=period_id, step="dados")


@login_required
def cycle_delete_view(request, period_id):
    if request.method != "POST":
        raise Http404
    school = _coordinator_school(request)
    period = get_object_or_404(EvaluationPeriod, pk=period_id, school=school)
    has_content = (
        period.teacher_evaluations.filter(answer_sheets__isnull=False).exists()
        or AnonymousComment.objects.filter(evaluation__period=period).exists()
    )
    if has_content:
        messages.error(request, "Este ciclo já reúne respostas ou comentários e não pode ser excluído. Ajuste as datas ou mantenha o histórico.")
        return redirect("accounts:cycle_detail", period_id=period.pk)
    period.delete()
    log_event("evaluation_period_deleted", actor=request.user, object_type="evaluation_period", object_id=period_id)
    messages.success(request, "Ciclo excluído. Nenhuma resposta foi removida porque não havia registros.")
    return redirect("accounts:cycles")


@login_required
def cycle_questionnaire_preview_view(request, period_id):
    school = _coordinator_school(request)
    period = get_object_or_404(EvaluationPeriod, pk=period_id, school=school)
    questions = questions_for_period(period)
    if not questions:
        messages.warning(request, "Selecione perguntas no questionário antes de pré-visualizar.")
        return redirect("accounts:cycle_wizard", period_id=period.pk, step="questionario")
    return render(request, "accounts/cycle_questionnaire_preview.html", {
        "period": period,
        "questions": questions,
        "selection": list(selection_queryset(period)),
        "preview": True,
    })


def _is_ajax(request):
    return (
        request.headers.get("x-requested-with") == "XMLHttpRequest"
        or request.GET.get("parcial") == "1"
    )


@login_required
def results_view(request):
    school = _coordinator_school(request)
    context = build_coordination_panel(request, school)
    if context.get("period") and _is_ajax(request):
        return render(request, "accounts/_results_panel.html", context)
    return render(request, "accounts/results.html", context)


@login_required
def results_export_view(request):
    from .report_exports import panel_csv

    kind = request.GET.get("tipo", "painel")
    school = _coordinator_school(request)
    context = build_coordination_panel(request, school)
    if not context.get("period") or kind not in {"painel", "dimensoes", "vinculos"}:
        raise Http404
    content = panel_csv(context, kind)
    response = HttpResponse(content, content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="trilha-{kind}-{context["period"].pk}.csv"'
    response["Cache-Control"] = "no-store"
    return response


@login_required
def moderation_view(request):
    school = _coordinator_school(request)
    period_id = request.GET.get("ciclo", "") or request.GET.get("periodo", "")
    comments = (
        AnonymousComment.objects.filter(
            evaluation__period__school=school,
            status=AnonymousComment.Status.PENDING,
        )
        .select_related(
            "evaluation__period",
            "evaluation__teaching_assignment__teacher",
            "evaluation__teaching_assignment__classroom",
            "evaluation__teaching_assignment__subject",
        )
        .annotate(response_count=Count("evaluation__answer_sheets", distinct=True))
        .filter(response_count__gte=MINIMUM_DISCLOSURE_COUNT)
        .order_by("evaluation__period__starts_on", "evaluation__teaching_assignment__classroom__name")
    )
    if period_id.isdigit():
        comments = comments.filter(evaluation__period_id=int(period_id))
    paginator = Paginator(comments, MODERATION_PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("pagina", 1))
    query = f"ciclo={period_id}&" if period_id.isdigit() else ""
    context = {
        "school": school,
        "comments": page_obj.object_list,
        "page_obj": page_obj,
        "page_size": MODERATION_PAGE_SIZE,
        "querystring": query,
        "periods": EvaluationPeriod.objects.filter(school=school).order_by("-starts_on"),
        "selected_period": period_id,
        "pending_count": paginator.count,
    }
    if _is_ajax(request):
        return render(request, "accounts/_moderation_list.html", context)
    return render(request, "accounts/moderation.html", context)


