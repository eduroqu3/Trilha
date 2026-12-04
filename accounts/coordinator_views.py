from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from .evaluation_metrics import evaluation_metrics
from .models import (
    AnonymousComment,
    Classroom,
    EvaluationPeriod,
    EvaluationQuestion,
    Subject,
    TeacherEvaluation,
    TeachingAssignment,
)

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
    return render(request, "accounts/users.html", {
        "school": school,
        "coordinators": [person for person in people if person.role == User.Role.COORDINATOR],
        "teachers": [person for person in people if person.role == User.Role.TEACHER],
        "students": [person for person in people if person.role == User.Role.STUDENT],
        "people_count": len(people),
    })


@login_required
def questionnaire_view(request):
    school = _coordinator_school(request)
    questions = EvaluationQuestion.objects.filter(is_active=True)
    return render(request, "accounts/questionnaire.html", {
        "school": school,
        "questions": questions,
    })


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
    )
    rows = []
    for evaluation in evaluations:
        metrics = evaluation_metrics(evaluation)
        rows.append({
            "evaluation": evaluation,
            "response_count": metrics["response_count"],
            "released": metrics["released"],
        })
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
def results_view(request):
    school = _coordinator_school(request)
    period_id = request.GET.get("periodo", "")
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

    rows = []
    released_count = 0
    for evaluation in evaluations.annotate(response_count=Count("answer_sheets")).order_by("-period__starts_on", "teaching_assignment__classroom__name"):
        metrics = evaluation_metrics(evaluation)
        if metrics["released"]:
            released_count += 1
        rows.append({
            "evaluation": evaluation,
            "response_count": metrics["response_count"],
            "released": metrics["released"],
        })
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
    period_id = request.GET.get("periodo", "")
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
