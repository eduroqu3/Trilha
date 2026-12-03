from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db.models import F, OuterRef, Subquery
from django.utils import timezone

from accounts.email_notifications import send_once
from accounts.models import (
    AnonymousComment,
    CoordinatorEvaluationControl,
    FeedbackMessage,
    FeedbackThread,
    TeacherEvaluation,
)

User = get_user_model()


def _pending_students(evaluation):
    return User.objects.filter(
        school=evaluation.period.school,
        role=User.Role.STUDENT,
        status=User.Status.ACTIVE,
        is_active=True,
        email_verified=True,
        enrollments__classroom=evaluation.teaching_assignment.classroom,
    ).exclude(evaluation_participations__evaluation=evaluation).distinct()


class Command(BaseCommand):
    help = "Envia lembretes TRILHA pendentes, sem repetir o mesmo evento."

    def add_arguments(self, parser):
        parser.add_argument("--days-before", type=int, default=3, help="Dias até o encerramento da avaliação (padrão: 3).")
        parser.add_argument("--dry-run", action="store_true", help="Conta destinatários sem enviar emails nem registrar entregas.")

    def handle(self, *args, **options):
        days_before = options["days_before"]
        if days_before < 0 or days_before > 30:
            raise CommandError("--days-before precisa estar entre 0 e 30.")
        dry_run = options["dry_run"]
        today = timezone.localdate()
        end_date = today + timedelta(days=days_before)
        sent = {"evaluation_open": 0, "evaluation_closing": 0, "evaluation_coordinator": 0,
                "feedback": 0, "moderation": 0, "coordinator_rating": 0}
        considered = {key: 0 for key in sent}

        opening_evaluations = TeacherEvaluation.objects.filter(
            period__starts_on=today,
            period__school__is_active=True,
        ).select_related("period", "teaching_assignment__classroom")
        for evaluation in opening_evaluations.iterator(chunk_size=100):
            for student in _pending_students(evaluation).iterator(chunk_size=200):
                considered["evaluation_open"] += 1
                if not dry_run and send_once(
                    user=student,
                    kind="evaluation_opened",
                    target_type="teacher_evaluation",
                    target_id=evaluation.pk,
                    subject="Uma avaliação está aberta na TRILHA",
                    route_name="accounts:dashboard",
                ):
                    sent["evaluation_open"] += 1

        evaluations = TeacherEvaluation.objects.filter(
            period__starts_on__lte=today,
            period__ends_on__gte=today,
            period__ends_on__lte=end_date,
            period__school__is_active=True,
        ).select_related("period", "teaching_assignment__classroom")
        coordinators_by_school = {}
        for evaluation in evaluations.iterator(chunk_size=100):
            for student in _pending_students(evaluation).iterator(chunk_size=200):
                considered["evaluation_closing"] += 1
                if not dry_run and send_once(
                    user=student,
                    kind="evaluation_closing",
                    target_type="teacher_evaluation",
                    target_id=evaluation.pk,
                    subject="Lembrete: avaliação próxima do encerramento na TRILHA",
                    route_name="accounts:dashboard",
                ):
                    sent["evaluation_closing"] += 1
            school = evaluation.period.school
            if school.pk not in coordinators_by_school:
                coordinators_by_school[school.pk] = list(User.objects.filter(
                    school=school,
                    role=User.Role.COORDINATOR,
                    status=User.Status.ACTIVE,
                    is_active=True,
                    email_verified=True,
                ))
            for coordinator in coordinators_by_school[school.pk]:
                considered["evaluation_coordinator"] += 1
                if not dry_run and send_once(
                    user=coordinator,
                    kind="evaluation_closing_coordinator",
                    target_type="teacher_evaluation",
                    target_id=evaluation.pk,
                    subject="Um período de avaliação está próximo do encerramento na TRILHA",
                    route_name="accounts:dashboard",
                ):
                    sent["evaluation_coordinator"] += 1

        latest_message = FeedbackMessage.objects.filter(thread=OuterRef("pk")).order_by("-created_at", "-id")
        pending_threads = FeedbackThread.objects.annotate(
            latest_author=Subquery(latest_message.values("author_id")[:1]),
            latest_message_id=Subquery(latest_message.values("pk")[:1]),
            latest_message_at=Subquery(latest_message.values("created_at")[:1]),
        ).filter(
            latest_author=F("coordinator_id"),
            latest_message_at__lte=timezone.now() - timedelta(days=7),
            school__is_active=True,
        )
        for thread in pending_threads.select_related("teacher").iterator(chunk_size=100):
            considered["feedback"] += 1
            if not dry_run and send_once(
                user=thread.teacher,
                kind="feedback_reply_reminder",
                target_type="feedback_message",
                target_id=thread.latest_message_id,
                subject="Lembrete: há uma devolutiva aguardando resposta na TRILHA",
                route_name="accounts:feedback_list",
            ):
                sent["feedback"] += 1

        pending_comments = AnonymousComment.objects.filter(
            status=AnonymousComment.Status.PENDING,
            evaluation__period__school__is_active=True,
        ).select_related("evaluation__period__school").iterator(chunk_size=200)
        for comment in pending_comments:
            school = comment.evaluation.period.school
            if school.pk not in coordinators_by_school:
                coordinators_by_school[school.pk] = list(User.objects.filter(
                    school=school,
                    role=User.Role.COORDINATOR,
                    status=User.Status.ACTIVE,
                    is_active=True,
                    email_verified=True,
                ))
            for coordinator in coordinators_by_school[school.pk]:
                considered["moderation"] += 1
                if not dry_run and send_once(
                    user=coordinator,
                    kind="moderation_pending",
                    target_type="anonymous_comment",
                    target_id=comment.pk,
                    subject="Há um comentário aguardando moderação na TRILHA",
                    route_name="accounts:dashboard",
                ):
                    sent["moderation"] += 1

        controls = CoordinatorEvaluationControl.objects.filter(
            next_available_at__date=today,
            school__is_active=True,
            student__role=User.Role.STUDENT,
            student__status=User.Status.ACTIVE,
            student__is_active=True,
            student__email_verified=True,
        ).select_related("student", "school").iterator(chunk_size=200)
        for control in controls:
            considered["coordinator_rating"] += 1
            target = f"{control.pk}:{control.next_available_at.isoformat()}"
            if not dry_run and send_once(
                user=control.student,
                kind="coordinator_rating_available",
                target_type="coordinator_control",
                target_id=target,
                subject="Sua avaliação da coordenação está disponível na TRILHA",
                route_name="accounts:coordinator_rating",
            ):
                sent["coordinator_rating"] += 1

        summary = ", ".join(
            f"{name}: {considered[name]} verificados, {sent[name]} emails enviados"
            for name in sent
        )
        self.stdout.write(("Simulação — " if dry_run else "Concluído — ") + summary)
