from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db.models import F, OuterRef, Subquery
from django.utils import timezone

from .email_notifications import send_once
from .models import (
    AnonymousComment,
    CoordinatorEvaluationControl,
    EmailDelivery,
    EvaluationParticipation,
    FeedbackMessage,
    FeedbackThread,
    School,
    TeacherEvaluation,
)

User = get_user_model()
OPENING_REMINDER_WINDOW_DAYS = 3
CLOSING_REMINDER_WINDOW_DAYS = 3
FEEDBACK_REMINDER_DELAY_DAYS = 7


def _pending_students(period, evaluations):
    """Retorna alunos ainda com alguma avaliação pendente, sem expor respostas."""
    classroom_ids = {evaluation.teaching_assignment.classroom_id for evaluation in evaluations}
    students = User.objects.filter(
        school=period.school,
        role=User.Role.STUDENT,
        status=User.Status.ACTIVE,
        is_active=True,
        email_verified=True,
        enrollments__classroom_id__in=classroom_ids,
    ).distinct()
    evaluations_by_classroom = {}
    for evaluation in evaluations:
        evaluations_by_classroom.setdefault(evaluation.teaching_assignment.classroom_id, set()).add(evaluation.pk)
    participated = set(
        EvaluationParticipation.objects.filter(
            student__in=students,
            evaluation__in=evaluations,
        ).values_list("student_id", "evaluation_id")
    )
    pending = []
    for student in students:
        student_classrooms = set(
            student.enrollments.filter(classroom_id__in=classroom_ids).values_list("classroom_id", flat=True)
        )
        evaluation_ids = set()
        for classroom_id in student_classrooms:
            evaluation_ids |= evaluations_by_classroom.get(classroom_id, set())
        if any((student.pk, evaluation_id) not in participated for evaluation_id in evaluation_ids):
            pending.append(student)
    return pending


def _has_failed_delivery(user, kind, target_type, target_id):
    return EmailDelivery.objects.filter(
        user=user,
        kind=kind,
        target_type=target_type,
        target_id=str(target_id),
        status=EmailDelivery.Status.FAILED,
    ).exists()


def send_school_reminders_now(school):
    """Envia imediatamente os lembretes elegíveis de uma escola, sem agendamento."""
    if not school.is_active or school.approval_status != School.ApprovalStatus.APPROVED:
        return "Nenhuma escola ativa e aprovada para envio de lembretes."

    today = timezone.localdate()
    considered = 0
    sent = 0
    failures = 0
    coordinators = list(User.objects.filter(
        school=school,
        role=User.Role.COORDINATOR,
        status=User.Status.ACTIVE,
        is_active=True,
        email_verified=True,
    ))

    def notify(user, kind, target_type, target_id, subject, route_name, heading, detail):
        nonlocal considered, sent, failures
        considered += 1
        delivered = send_once(
            user=user,
            kind=kind,
            target_type=target_type,
            target_id=target_id,
            subject=subject,
            route_name=route_name,
            heading=heading,
            detail=detail,
        )
        if delivered:
            sent += 1
        elif _has_failed_delivery(user, kind, target_type, target_id):
            failures += 1

    period_ids = list(
        TeacherEvaluation.objects.filter(
            period__school=school,
            period__is_published=True,
            period__starts_on__lte=today,
            period__ends_on__gte=today,
        )
        .values_list("period_id", flat=True)
        .distinct()
    )
    for period_id in period_ids:
        evaluations = list(
            TeacherEvaluation.objects.filter(period_id=period_id)
            .select_related("period", "teaching_assignment__classroom")
        )
        if not evaluations:
            continue
        period = evaluations[0].period
        students = _pending_students(period, evaluations)
        days_until_end = (period.ends_on - today).days

        if period.starts_on >= today - timedelta(days=OPENING_REMINDER_WINDOW_DAYS):
            for student in students:
                notify(
                    student,
                    "evaluation_opened",
                    "evaluation_period",
                    period.pk,
                    "Uma avaliação está aberta na TRILHA",
                    "accounts:dashboard",
                    "Há uma nova avaliação aberta para você.",
                    f'O ciclo “{period.name}” está em andamento. Sua participação é anônima e ajuda a escola a escutar os estudantes.',
                )

        if 0 <= days_until_end <= CLOSING_REMINDER_WINDOW_DAYS:
            target = f"{period.pk}:{CLOSING_REMINDER_WINDOW_DAYS}:{period.ends_on.isoformat()}"
            when = "hoje" if days_until_end == 0 else f"em {days_until_end} dia(s)"
            for student in students:
                notify(
                    student,
                    "evaluation_closing",
                    "evaluation_period",
                    target,
                    "Lembrete: avaliação próxima do encerramento na TRILHA",
                    "accounts:dashboard",
                    "O ciclo está perto de encerrar.",
                    f'O ciclo “{period.name}” termina {when} ({period.ends_on.strftime("%d/%m/%Y")}). Se você ainda não participou, este é um bom momento. Sua resposta continua anônima.',
                )
            for coordinator in coordinators:
                notify(
                    coordinator,
                    "evaluation_closing_coordinator",
                    "evaluation_period",
                    target,
                    "Um ciclo de avaliação está próximo do encerramento na TRILHA",
                    "accounts:results",
                    "Um ciclo de escuta está perto de encerrar.",
                    f'O ciclo “{period.name}” termina {when} ({period.ends_on.strftime("%d/%m/%Y")}). Acompanhe a participação em Resultados.',
                )

    latest_message = FeedbackMessage.objects.filter(thread=OuterRef("pk")).order_by("-created_at", "-id")
    pending_threads = FeedbackThread.objects.annotate(
        latest_author=Subquery(latest_message.values("author_id")[:1]),
        latest_message_id=Subquery(latest_message.values("pk")[:1]),
        latest_message_at=Subquery(latest_message.values("created_at")[:1]),
    ).filter(
        latest_author=F("coordinator_id"),
        latest_message_at__lte=timezone.now() - timedelta(days=FEEDBACK_REMINDER_DELAY_DAYS),
        school=school,
    )
    for thread in pending_threads.select_related("teacher"):
        notify(
            thread.teacher,
            "feedback_reply_reminder",
            "feedback_message",
            thread.latest_message_id,
            "Lembrete: há uma devolutiva aguardando resposta na TRILHA",
            "accounts:feedback_list",
            "Há uma devolutiva aguardando você.",
            f'A conversa “{thread.title}” está aberta para a sua resposta na área interna.',
        )

    pending_comments = AnonymousComment.objects.filter(
        status=AnonymousComment.Status.PENDING,
        evaluation__period__school=school,
    ).select_related("evaluation__period__school")
    for comment in pending_comments:
        for coordinator in coordinators:
            notify(
                coordinator,
                "moderation_pending",
                "anonymous_comment",
                comment.pk,
                "Há um comentário aguardando moderação na TRILHA",
                "accounts:moderation",
                "Um comentário aguarda revisão.",
                "A moderação protege estudantes e professores antes de qualquer exibição na área interna.",
            )

    available_controls = CoordinatorEvaluationControl.objects.filter(
        next_available_at__date=today,
        school=school,
        student__role=User.Role.STUDENT,
        student__status=User.Status.ACTIVE,
        student__is_active=True,
        student__email_verified=True,
    ).select_related("student", "school")
    for control in available_controls:
        notify(
            control.student,
            "coordinator_rating_available",
            "coordinator_control",
            f"{control.pk}:{control.next_available_at.isoformat()}",
            "Sua avaliação da coordenação está disponível na TRILHA",
            "accounts:coordinator_rating",
            "Você já pode avaliar a coordenação.",
            "A resposta é anônima, sem texto e disponível novamente após o intervalo de 90 dias.",
        )

    return f"Concluído: {considered} verificação(ões), {sent} enviado(s), {failures} falha(s)."
