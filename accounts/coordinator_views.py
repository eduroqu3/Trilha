from io import StringIO

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.management import call_command
from django.db import transaction
from django.db.models import Count, Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from .forms import EvaluationPeriodForm, EvaluationQuestionForm, SchoolReminderForm, UserEditForm
from .models import (
    AnonymousAnswer,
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

MINIMUM_DISCLOSURE_COUNT = 5


def _coordinator_school(request):
    user = request.user
    if user.role != User.Role.COORDINATOR or not user.school_id or not user.school.is_active:
        raise Http404
    return user.school


def _school_people(school):
    return User.objects.filter(school=school).order_by("role", "last_name", "first_name")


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
def questionnaire_view(request):
    school = _coordinator_school(request)
    questions = EvaluationQuestion.objects.annotate(
        answer_count=Count("answers", distinct=True)
    ).order_by("position", "id")
    context = {
        "school": school,
        "questions": questions,
        "question_form": EvaluationQuestionForm(initial={"position": (questions.count() + 1)}),
        "open_modal": "pergunta" if request.GET.get("nova") == "1" else "",
    }
    edit_id = request.GET.get("editar", "")
    if edit_id.isdigit():
        question = get_object_or_404(EvaluationQuestion, pk=int(edit_id))
        context.update({
            "open_modal": "pergunta-editar",
            "editing_question": question,
            "question_form": EvaluationQuestionForm(instance=question),
        })
    return render(request, "accounts/questionnaire.html", context)


def _questionnaire_context(school, question_form, open_modal="", editing_question=None):
    return {
        "school": school,
        "questions": EvaluationQuestion.objects.annotate(
            answer_count=Count("answers", distinct=True)
        ).order_by("position", "id"),
        "question_form": question_form,
        "open_modal": open_modal,
        "editing_question": editing_question,
    }


@login_required
def question_create_view(request):
    school = _coordinator_school(request)
    form = EvaluationQuestionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        question = form.save()
        log_event("evaluation_question_created", actor=request.user, object_type="evaluation_question", object_id=question.pk)
        messages.success(request, "Pergunta criada.")
        return redirect("accounts:questionnaire")
    return render(request, "accounts/questionnaire.html", _questionnaire_context(school, form, "pergunta"))


@login_required
def question_edit_view(request, question_id):
    school = _coordinator_school(request)
    question = get_object_or_404(EvaluationQuestion, pk=question_id)
    form = EvaluationQuestionForm(request.POST or None, instance=question)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_event("evaluation_question_updated", actor=request.user, object_type="evaluation_question", object_id=question.pk)
        messages.success(request, "Pergunta atualizada.")
        return redirect("accounts:questionnaire")
    return render(request, "accounts/questionnaire.html", _questionnaire_context(school, form, "pergunta-editar", question))


@login_required
def question_toggle_view(request, question_id):
    if request.method != "POST":
        raise Http404
    school = _coordinator_school(request)
    question = get_object_or_404(EvaluationQuestion, pk=question_id)
    question.is_active = not question.is_active
    question.save(update_fields=["is_active"])
    log_event("evaluation_question_status_changed", actor=request.user, object_type="evaluation_question", object_id=question.pk, result="active" if question.is_active else "inactive")
    messages.success(request, "Pergunta reativada." if question.is_active else "Pergunta desativada. O histórico de respostas é preservado.")
    return redirect("accounts:questionnaire")


def _period_status(period, today):
    if period.starts_on > today:
        return {"key": "scheduled", "label": "Agendado"}
    if period.ends_on < today:
        return {"key": "closed", "label": "Encerrado"}
    return {"key": "open", "label": "Em andamento"}


@login_required
def cycles_view(request):
    school = _coordinator_school(request)
    today = timezone.localdate()
    periods = (
        EvaluationPeriod.objects.filter(school=school)
        .annotate(
            evaluation_count=Count("teacher_evaluations", distinct=True),
            response_count=Count("teacher_evaluations__answer_sheets", distinct=True),
        )
        .order_by("-starts_on", "-pk")
    )
    for period in periods:
        period.status = _period_status(period, today)
    return render(request, "accounts/cycles.html", {
        "school": school,
        "periods": periods,
        "today": today,
    })


@login_required
def cycle_detail_view(request, period_id):
    school = _coordinator_school(request)
    period = get_object_or_404(EvaluationPeriod, pk=period_id, school=school)
    evaluations = (
        TeacherEvaluation.objects.filter(period=period)
        .select_related("teaching_assignment__teacher", "teaching_assignment__classroom", "teaching_assignment__subject")
        .annotate(response_count=Count("answer_sheets"))
        .order_by("teaching_assignment__classroom__name", "teaching_assignment__subject__name")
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
    })


@login_required
def cycle_edit_view(request, period_id):
    school = _coordinator_school(request)
    period = get_object_or_404(EvaluationPeriod, pk=period_id, school=school)
    form = EvaluationPeriodForm(request.POST or None, school=school, instance=period)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            period.name = form.cleaned_data["name"]
            period.starts_on = form.cleaned_data["starts_on"]
            period.ends_on = form.cleaned_data["ends_on"]
            period.save(update_fields=["name", "starts_on", "ends_on"])
            existing = set(period.teacher_evaluations.values_list("teaching_assignment_id", flat=True))
            for assignment in form.cleaned_data["teaching_assignments"]:
                if assignment.pk not in existing:
                    TeacherEvaluation.objects.create(teaching_assignment=assignment, period=period)
        log_event("evaluation_period_updated", actor=request.user, object_type="evaluation_period", object_id=period.pk)
        messages.success(request, "Ciclo atualizado. Vínculos já avaliados foram preservados.")
        return redirect("accounts:cycle_detail", period_id=period.pk)
    return render(request, "accounts/evaluation_period_form.html", {
        "form": form,
        "period": period,
        "is_edit": True,
    })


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
def results_view(request):
    school = _coordinator_school(request)
    period_id = request.GET.get("ciclo", "") or request.GET.get("periodo", "")
    classroom_id = request.GET.get("turma", "")
    subject_id = request.GET.get("disciplina", "")

    evaluations = TeacherEvaluation.objects.filter(period__school=school).select_related(
        "period", "teaching_assignment__teacher", "teaching_assignment__classroom", "teaching_assignment__subject"
    )
    if period_id.isdigit():
        evaluations = evaluations.filter(period_id=int(period_id))
    if classroom_id.isdigit():
        evaluations = evaluations.filter(teaching_assignment__classroom_id=int(classroom_id))
    if subject_id.isdigit():
        evaluations = evaluations.filter(teaching_assignment__subject_id=int(subject_id))

    evaluations = evaluations.annotate(response_count=Count("answer_sheets")).order_by(
        "-period__starts_on", "teaching_assignment__classroom__name"
    )
    rows = [
        {
            "evaluation": evaluation,
            "response_count": evaluation.response_count,
            "released": evaluation.response_count >= MINIMUM_DISCLOSURE_COUNT,
        }
        for evaluation in evaluations
    ]
    released_count = sum(1 for row in rows if row["released"])
    pending_comments = AnonymousComment.objects.filter(
        evaluation__period__school=school,
        status=AnonymousComment.Status.PENDING,
    ).count()

    return render(request, "accounts/results.html", {
        "school": school,
        "rows": rows,
        "released_count": released_count,
        "waiting_count": len(rows) - released_count,
        "pending_comments": pending_comments,
        "periods": EvaluationPeriod.objects.filter(school=school).order_by("-starts_on"),
        "classrooms": Classroom.objects.filter(school=school, is_active=True),
        "subjects": Subject.objects.filter(school=school, is_active=True),
        "selected_period": period_id,
        "selected_classroom": classroom_id,
        "selected_subject": subject_id,
        "has_filters": bool(period_id or classroom_id or subject_id),
    })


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
    return render(request, "accounts/moderation.html", {
        "school": school,
        "comments": comments,
        "periods": EvaluationPeriod.objects.filter(school=school).order_by("-starts_on"),
        "selected_period": period_id,
        "pending_count": comments.count(),
    })


@login_required
def reminders_view(request):
    school = _coordinator_school(request)
    form = SchoolReminderForm(request.POST or None, instance=school)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_event("reminder_settings_updated", actor=request.user, object_type="school", object_id=school.pk)
        messages.success(request, "Configuração de lembretes atualizada.")
        return redirect("accounts:reminders")
    return render(request, "accounts/reminders.html", {
        "school": school,
        "form": form,
        "next_cycles": EvaluationPeriod.objects.filter(
            school=school, ends_on__gte=timezone.localdate()
        ).order_by("ends_on")[:5],
    })


@login_required
def reminders_send_view(request):
    if request.method != "POST":
        raise Http404
    school = _coordinator_school(request)
    output = StringIO()
    call_command(
        "send_trilha_reminders",
        school_id=school.pk,
        stdout=output,
    )
    summary = output.getvalue().strip()
    school.refresh_from_db()
    log_event("reminders_sent_manually", actor=request.user, object_type="school", object_id=school.pk)
    messages.success(request, f"Lembretes processados. {summary}")
    return redirect("accounts:reminders")


@login_required
def reminder_preview_view(request):
    school = _coordinator_school(request)
    next_cycle = EvaluationPeriod.objects.filter(
        school=school, ends_on__gte=timezone.localdate()
    ).order_by("ends_on").first()
    cycle_name = next_cycle.name if next_cycle else "Exemplo de ciclo"
    end_date = next_cycle.ends_on.strftime("%d/%m/%Y") if next_cycle else "15/12/2026"
    html = render_to_string("accounts/email_notification.html", {
        "subject": "Lembrete: avaliação próxima do encerramento na TRILHA",
        "heading": "O ciclo está perto de encerrar.",
        "detail": f"O ciclo “{cycle_name}” da {school.name} termina em {end_date}. Sua participação continua anônima.",
        "link": request.build_absolute_uri(reverse("accounts:dashboard")),
        "first_name": request.user.first_name,
        "school_name": school.name,
        "kind": "preview",
    })
    response = HttpResponse(html, content_type="text/html; charset=utf-8")
    response["Cache-Control"] = "no-store"
    return response
