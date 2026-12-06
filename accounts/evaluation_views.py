from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .cycle_config import questions_for_period
from .evaluation_metrics import (
    MINIMUM_DISCLOSURE_COUNT,
    answers_cache,
    change_signal,
    coordinator_metrics,
    enrollments_for,
    equivalence_key,
    evaluation_metrics,
    group_metrics,
    metrics_from_cache,
    participation_metrics,
    previous_comparable_period,
    school_general_metrics,
    svg_line_chart,
)
from .email_notifications import send_once
from .forms import CoordinatorRatingForm, TeacherEvaluationForm
from .models import (
    AnonymousAnswer,
    AnonymousAnswerSheet,
    AnonymousComment,
    Classroom,
    CoordinatorEvaluationControl,
    CoordinatorRating,
    Enrollment,
    EvaluationParticipation,
    EvaluationPeriod,
    Subject,
    TeacherEvaluation,
)
from .utils import log_event

User = get_user_model()


def _school_for_coordinator(request):
    user = request.user
    if user.role != User.Role.COORDINATOR or not user.school_id or not user.school.is_active:
        from django.http import Http404

        raise Http404
    return user.school


def _evaluation_for_viewer(request, evaluation_id):
    evaluation = get_object_or_404(
        TeacherEvaluation.objects.select_related(
            "period", "period__school", "teaching_assignment__teacher",
            "teaching_assignment__classroom", "teaching_assignment__subject",
        ),
        pk=evaluation_id,
    )
    user = request.user
    if user.role == User.Role.COORDINATOR:
        if evaluation.period.school_id != user.school_id:
            from django.http import Http404

            raise Http404
    elif user.role == User.Role.TEACHER:
        if evaluation.teaching_assignment.teacher_id != user.pk or evaluation.period.school_id != user.school_id:
            from django.http import Http404

            raise Http404
    else:
        from django.http import Http404

        raise Http404
    return evaluation


@login_required
def student_evaluation_view(request, evaluation_id):
    user = request.user
    if user.role != User.Role.STUDENT or not user.school_id:
        from django.http import Http404

        raise Http404
    evaluation = get_object_or_404(
        TeacherEvaluation.objects.select_related(
            "period", "teaching_assignment__teacher", "teaching_assignment__classroom", "teaching_assignment__subject"
        ),
        pk=evaluation_id,
        period__school_id=user.school_id,
        period__is_published=True,
        teaching_assignment__classroom__enrollments__student=user,
    )
    if not evaluation.period.is_open:
        from django.http import Http404

        raise Http404
    if EvaluationParticipation.objects.filter(student=user, evaluation=evaluation).exists():
        messages.info(request, "Sua participação neste ciclo já foi registrada.")
        return redirect("accounts:dashboard")
    questions = questions_for_period(evaluation.period)
    if not questions:
        messages.error(request, "O questionário deste ciclo ainda não está disponível.")
        return redirect("accounts:dashboard")
    form = TeacherEvaluationForm(request.POST or None, questions=questions)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                locked_evaluation = TeacherEvaluation.objects.select_for_update().select_related("period").get(pk=evaluation.pk)
                if not locked_evaluation.period.is_open:
                    from django.http import Http404

                    raise Http404
                EvaluationParticipation.objects.create(student=user, evaluation=locked_evaluation)
                sheet = AnonymousAnswerSheet.objects.create(evaluation=locked_evaluation)
                AnonymousAnswer.objects.bulk_create([
                    AnonymousAnswer(
                        sheet=sheet,
                        question=question,
                        score=None if form.cleaned_data[question.key] == "na" else int(form.cleaned_data[question.key]),
                    )
                    for question in questions
                ])
                comment = form.cleaned_data.get("comment", "").strip()
                if comment:
                    AnonymousComment.objects.create(evaluation=locked_evaluation, text=comment)
                released_now = locked_evaluation.answer_sheets.count() == MINIMUM_DISCLOSURE_COUNT
        except IntegrityError:
            messages.info(request, "Sua participação neste ciclo já foi registrada.")
            return redirect("accounts:dashboard")
        if released_now:
            send_once(
                user=locked_evaluation.teaching_assignment.teacher,
                kind="results_released",
                target_type="teacher_evaluation",
                target_id=locked_evaluation.pk,
                subject="Seus resultados foram liberados na TRILHA",
                heading="Já é possível ler os resultados deste ciclo.",
                detail=(
                    f"O ciclo “{locked_evaluation.period.name}” alcançou o mínimo de "
                    f"{MINIMUM_DISCLOSURE_COUNT} respostas na avaliação de "
                    f"{locked_evaluation.teaching_assignment.subject.name} em "
                    f"{locked_evaluation.teaching_assignment.classroom.name}. "
                    "Os indicadores continuam agregados, sem identificar estudantes."
                ),
                route_name="accounts:teacher_results",
                cta_label="Ver meus resultados",
                eyebrow="RESULTADOS LIBERADOS",
                footer="Você recebeu este aviso porque leciona nesta turma. Nenhuma resposta individual é enviada por email.",
            )
        messages.success(request, "Sua participação foi registrada. O conteúdo das respostas não fica associado ao seu nome.")
        return redirect("accounts:dashboard")
    return render(request, "accounts/teacher_evaluation_form.html", {
        "form": form,
        "evaluation": evaluation,
        "questions": questions,
        "period": evaluation.period,
    })


@login_required
def coordinator_rating_view(request):
    user = request.user
    if user.role != User.Role.STUDENT or not user.school_id:
        from django.http import Http404

        raise Http404
    control = CoordinatorEvaluationControl.objects.filter(student=user, school=user.school).only("next_available_at").first()
    now = timezone.now()
    can_rate = not control or control.next_available_at <= now
    form = CoordinatorRatingForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            User.objects.select_for_update().get(pk=user.pk)
            control, _ = CoordinatorEvaluationControl.objects.get_or_create(
                student=user,
                school=user.school,
                defaults={"next_available_at": now},
            )
            if control.next_available_at > now:
                form.add_error(None, "Você poderá responder novamente após o intervalo de 90 dias.")
                can_rate = False
            else:
                local_day = timezone.localdate()
                CoordinatorRating.objects.create(
                    school=user.school,
                    score=form.cleaned_data["score"],
                    month=local_day.replace(day=1),
                )
                control.next_available_at = now + timedelta(days=90)
                control.save(update_fields=["next_available_at"])
                log_event("coordinator_rating_submitted", actor=None, object_type="coordinator_rating")
                messages.success(request, "Sua avaliação foi registrada sem texto e sem vínculo com sua identidade.")
                return redirect("accounts:dashboard")
    metrics = coordinator_metrics(user.school, timezone.localdate())
    return render(request, "accounts/coordinator_rating.html", {
        "form": form,
        "can_rate": can_rate,
        "next_available_at": control.next_available_at if control else None,
        "metrics": metrics,
        "school_metrics": school_general_metrics(
            TeacherEvaluation.objects.filter(teaching_assignment__classroom__school=user.school).select_related("period")
        ),
    })


@login_required
def student_evaluations_view(request):
    user = request.user
    if user.role != User.Role.STUDENT or not user.school_id:
        from django.http import Http404

        raise Http404
    today = timezone.localdate()
    classroom_ids = Enrollment.objects.filter(student=user).values_list("classroom_id", flat=True)
    evaluations = (
        TeacherEvaluation.objects.filter(
            teaching_assignment__classroom_id__in=classroom_ids,
            period__school=user.school,
            period__is_published=True,
        )
        .select_related("period", "teaching_assignment__teacher", "teaching_assignment__classroom", "teaching_assignment__subject")
        .order_by("-period__starts_on", "teaching_assignment__subject__name")
    )
    participated = set(
        EvaluationParticipation.objects.filter(student=user, evaluation__in=evaluations)
        .values_list("evaluation_id", flat=True)
    )
    rows = []
    for evaluation in evaluations:
        if evaluation.pk in participated:
            status_key, status_label = "answered", "Respondida"
        elif evaluation.period.is_open:
            status_key, status_label = "open", "A responder"
        elif evaluation.period.starts_on > today:
            status_key, status_label = "scheduled", "Ainda não abriu"
        else:
            status_key, status_label = "closed", "Encerrada"
        rows.append({
            "evaluation": evaluation,
            "status_key": status_key,
            "status_label": status_label,
            "can_answer": status_key == "open",
        })
    control = CoordinatorEvaluationControl.objects.filter(student=user, school=user.school).only("next_available_at").first()
    can_rate = not control or control.next_available_at <= timezone.now()
    return render(request, "accounts/student_evaluations.html", {
        "rows": rows,
        "open_count": sum(1 for row in rows if row["can_answer"]),
        "answered_count": sum(1 for row in rows if row["status_key"] == "answered"),
        "can_rate": can_rate,
        "next_available_at": control.next_available_at if control else None,
        "coordinator_metrics": coordinator_metrics(user.school, today),
        "school_metrics": school_general_metrics(
            TeacherEvaluation.objects.filter(teaching_assignment__classroom__school=user.school).select_related("period")
        ),
        "enrollment_count": Enrollment.objects.filter(student=user).count(),
    })


def _teacher_periods(teacher):
    return list(
        EvaluationPeriod.objects.filter(
            school=teacher.school,
            is_published=True,
            teacher_evaluations__teaching_assignment__teacher=teacher,
        )
        .distinct()
        .order_by("-starts_on", "-pk")
    )


def _teacher_evaluations(teacher, period, classroom_id="", subject_id=""):
    evaluations = (
        TeacherEvaluation.objects.filter(
            period=period,
            teaching_assignment__teacher=teacher,
        )
        .select_related("period", "teaching_assignment__teacher", "teaching_assignment__classroom", "teaching_assignment__subject")
        .order_by("teaching_assignment__classroom__name", "teaching_assignment__subject__name")
    )
    if str(classroom_id).isdigit():
        evaluations = evaluations.filter(teaching_assignment__classroom_id=int(classroom_id))
    if str(subject_id).isdigit():
        evaluations = evaluations.filter(teaching_assignment__subject_id=int(subject_id))
    return evaluations


def _teacher_comparison(teacher, period, previous, filters, current_metrics=None, previous_metrics=None):
    if not previous:
        return {"valid": False, "reason": "Ainda não há um ciclo encerrado equivalente para comparar."}
    if equivalence_key(period) != equivalence_key(previous):
        return {"valid": False, "reason": "Os ciclos usam perguntas ou escalas diferentes e não são equivalentes."}
    if current_metrics is None:
        current_metrics = group_metrics(_teacher_evaluations(teacher, period, **filters))
    if previous_metrics is None:
        previous_metrics = group_metrics(_teacher_evaluations(teacher, previous, **filters))
    if not current_metrics["general"]["released"] or not previous_metrics["general"]["released"]:
        return {"valid": False, "reason": "Um dos ciclos não reúne o mínimo de cinco respostas para comparação segura."}
    current_average = current_metrics["general"]["average"]
    previous_average = previous_metrics["general"]["average"]
    delta = round(current_average - previous_average, 2)
    return {
        "valid": True,
        "current": {"period": period, "average": current_average, "count": current_metrics["general"]["count"]},
        "previous": {"period": previous, "average": previous_average, "count": previous_metrics["general"]["count"]},
        "delta": delta,
        "signal": change_signal(delta),
    }


@login_required
def teacher_results_view(request):
    user = request.user
    if user.role != User.Role.TEACHER or not user.school_id:
        from django.http import Http404

        raise Http404
    periods = _teacher_periods(user)
    selected = None
    period_id = request.GET.get("ciclo", "")
    if period_id.isdigit():
        selected = next((period for period in periods if str(period.pk) == period_id), None)
    if selected is None and periods:
        selected = next((period for period in periods if period.is_open), periods[0])
    filters = {
        "classroom_id": request.GET.get("turma", "") if request.GET.get("turma", "").isdigit() else "",
        "subject_id": request.GET.get("disciplina", "") if request.GET.get("disciplina", "").isdigit() else "",
    }
    evaluations = list(_teacher_evaluations(user, selected, **filters)) if selected else []
    previous = previous_comparable_period(selected) if selected else None
    chart_periods = list(reversed(periods))[-6:]
    all_periods = {
        period.pk: period
        for period in chart_periods + [selected, previous]
        if period is not None
    }
    evals_by_period = {
        pk: list(_teacher_evaluations(user, period, **filters))
        for pk, period in all_periods.items()
    }
    question_ids = {
        pk: [question.pk for question in questions_for_period(period)]
        for pk, period in all_periods.items()
    }
    cache = answers_cache(
        [evaluation for period_evaluations in evals_by_period.values() for evaluation in period_evaluations]
    )
    period_metrics_cache = {}

    def period_metrics(period):
        if period.pk not in period_metrics_cache:
            period_metrics_cache[period.pk] = metrics_from_cache(
                cache, evals_by_period[period.pk], question_ids[period.pk]
            )
        return period_metrics_cache[period.pk]

    comparison = (
        _teacher_comparison(
            user,
            selected,
            previous,
            filters,
            current_metrics=period_metrics(selected),
            previous_metrics=period_metrics(previous) if previous else None,
        )
        if selected
        else {"valid": False, "reason": ""}
    )
    rows = [
        {"evaluation": evaluation, "metrics": metrics_from_cache(cache, [evaluation], question_ids[selected.pk])}
        for evaluation in evaluations
    ]
    series = []
    for period in chart_periods:
        metrics = period_metrics(period)
        if metrics["general"]["released"]:
            series.append({"period": period, "value": metrics["general"]["average"], "count": metrics["general"]["count"]})
    classrooms = Classroom.objects.filter(
        teaching_assignments__teacher=user, teaching_assignments__evaluations__period=selected
    ).distinct().order_by("name") if selected else Classroom.objects.none()
    subjects = Subject.objects.filter(
        teaching_assignments__teacher=user, teaching_assignments__evaluations__period=selected
    ).distinct().order_by("name") if selected else Subject.objects.none()
    return render(request, "accounts/teacher_results.html", {
        "periods": periods,
        "period": selected,
        "status": {
            "key": "open" if selected and selected.is_open else ("closed" if selected else "empty"),
            "label": "Em andamento" if selected and selected.is_open else ("Encerrado" if selected else "Sem ciclo"),
        },
        "metrics": period_metrics(selected) if selected else group_metrics(evaluations),
        "participation": participation_metrics(
            evaluations,
            response_count=period_metrics(selected)["response_count"] if selected else None,
            enrollments_by_classroom=enrollments_for(evaluations),
        ),
        "rows": rows,
        "comparison": comparison,
        "chart": svg_line_chart(series),
        "series": series,
        "filters": filters,
        "classrooms": classrooms,
        "subjects": subjects,
        "provisional": bool(selected and selected.is_open),
        "coordinator_metrics": coordinator_metrics(user.school, timezone.localdate()),
        "school_metrics": school_general_metrics(
            TeacherEvaluation.objects.filter(teaching_assignment__classroom__school=user.school).select_related("period")
        ),
    })


@login_required
def evaluation_results_view(request, evaluation_id):
    evaluation = _evaluation_for_viewer(request, evaluation_id)
    metrics = evaluation_metrics(evaluation)
    comments = []
    if metrics["released"]:
        if request.user.role == User.Role.COORDINATOR:
            comments = evaluation.comments.exclude(status=AnonymousComment.Status.HIDDEN)
        else:
            comments = evaluation.comments.filter(status=AnonymousComment.Status.APPROVED)
    return render(request, "accounts/evaluation_results.html", {
        "evaluation": evaluation,
        "metrics": metrics,
        "comments": comments,
        "is_coordinator": request.user.role == User.Role.COORDINATOR,
        "coordinator_metrics": coordinator_metrics(request.user.school, timezone.localdate())
        if request.user.role == User.Role.COORDINATOR else None,
    })


@login_required
def evaluation_csv_view(request, evaluation_id):
    from .report_exports import evaluation_csv

    evaluation = _evaluation_for_viewer(request, evaluation_id)
    metrics = evaluation_metrics(evaluation)
    if not metrics["released"]:
        from django.http import Http404

        raise Http404
    response = HttpResponse(evaluation_csv(evaluation, metrics), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="trilha-avaliacao-{evaluation.pk}.csv"'
    response["Cache-Control"] = "no-store"
    return response


@login_required
def evaluation_pdf_view(request, evaluation_id):
    from .report_exports import evaluation_pdf

    evaluation = _evaluation_for_viewer(request, evaluation_id)
    metrics = evaluation_metrics(evaluation)
    if not metrics["released"]:
        from django.http import Http404

        raise Http404
    response = HttpResponse(evaluation_pdf(evaluation, metrics), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="trilha-avaliacao-{evaluation.pk}.pdf"'
    response["Cache-Control"] = "no-store"
    return response


@login_required
def moderate_comment_view(request, comment_id):
    if request.method != "POST":
        from django.http import Http404

        raise Http404
    school = _school_for_coordinator(request)
    comment = get_object_or_404(
        AnonymousComment.objects.select_related("evaluation__period", "evaluation__teaching_assignment__classroom"),
        pk=comment_id,
        evaluation__period__school=school,
        status=AnonymousComment.Status.PENDING,
    )
    if not evaluation_metrics(comment.evaluation)["released"]:
        from django.http import Http404

        raise Http404
    status = request.POST.get("status")
    if status not in {AnonymousComment.Status.APPROVED, AnonymousComment.Status.HIDDEN}:
        from django.http import Http404

        raise Http404
    comment.status = status
    comment.moderated_by = request.user
    comment.moderated_at = timezone.now()
    comment.save(update_fields=["status", "moderated_by", "moderated_at"])
    log_event("anonymous_comment_moderated", actor=request.user, object_type="anonymous_comment", object_id=comment.pk)
    if status == AnonymousComment.Status.APPROVED:
        teacher = comment.evaluation.teaching_assignment.teacher
        send_once(
            user=teacher,
            kind="comment_published",
            target_type="anonymous_comment",
            target_id=comment.pk,
            subject="Um novo comentário foi publicado nos seus resultados",
            heading="Há um comentário novo na sua escuta.",
            detail=(
                "A coordenação revisou e liberou um comentário anônimo do ciclo "
                f"“{comment.evaluation.period.name}”. O texto aparece na leitura dos resultados; "
                "o estudante não é identificado em nenhum momento."
            ),
            route_name="accounts:teacher_results",
            cta_label="Ler meus resultados",
            eyebrow="COMENTÁRIO PUBLICADO",
            footer="Você recebeu este aviso porque é o professor desta avaliação. Comentários passam por moderação antes da publicação.",
        )
    messages.success(request, "Comentário aprovado para exibição." if status == AnonymousComment.Status.APPROVED else "Comentário ocultado.")
    if request.POST.get("next") == "moderation":
        return redirect("accounts:moderation")
    return redirect("accounts:evaluation_results", evaluation_id=comment.evaluation_id)
