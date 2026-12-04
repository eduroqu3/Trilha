from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .evaluation_metrics import coordinator_metrics, ensure_default_questions, evaluation_metrics
from .forms import CoordinatorRatingForm, EvaluationPeriodForm, TeacherEvaluationForm
from .models import AnonymousAnswer, AnonymousAnswerSheet, AnonymousComment, CoordinatorEvaluationControl, CoordinatorRating, Enrollment, EvaluationParticipation, EvaluationPeriod, EvaluationQuestion, TeacherEvaluation
from .report_exports import evaluation_csv, evaluation_pdf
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
def evaluation_period_create_view(request):
    school = _school_for_coordinator(request)
    form = EvaluationPeriodForm(request.POST or None, school=school)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            ensure_default_questions()
            period = EvaluationPeriod.objects.create(
                school=school,
                name=form.cleaned_data["name"],
                starts_on=form.cleaned_data["starts_on"],
                ends_on=form.cleaned_data["ends_on"],
                created_by=request.user,
            )
            TeacherEvaluation.objects.bulk_create([
                TeacherEvaluation(teaching_assignment=assignment, period=period)
                for assignment in form.cleaned_data["teaching_assignments"]
            ])
            log_event("evaluation_period_created", actor=request.user, object_type="evaluation_period", object_id=period.pk)
        messages.success(request, "Período de avaliação criado para as turmas selecionadas.")
        return redirect("accounts:cycles")
    return render(request, "accounts/evaluation_period_form.html", {"form": form})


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
        teaching_assignment__classroom__enrollments__student=user,
    )
    if not evaluation.period.is_open:
        from django.http import Http404

        raise Http404
    if EvaluationParticipation.objects.filter(student=user, evaluation=evaluation).exists():
        messages.info(request, "Sua participação neste período já foi registrada.")
        return redirect("accounts:dashboard")
    questions = list(EvaluationQuestion.objects.filter(is_active=True))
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
        except IntegrityError:
            messages.info(request, "Sua participação neste período já foi registrada.")
            return redirect("accounts:dashboard")
        messages.success(request, "Sua participação foi registrada. O conteúdo das respostas não fica associado ao seu nome.")
        return redirect("accounts:dashboard")
    return render(request, "accounts/teacher_evaluation_form.html", {"form": form, "evaluation": evaluation})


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
    messages.success(request, "Comentário aprovado para exibição." if status == AnonymousComment.Status.APPROVED else "Comentário ocultado.")
    if request.POST.get("next") == "moderation":
        return redirect("accounts:moderation")
    return redirect("accounts:evaluation_results", evaluation_id=comment.evaluation_id)
