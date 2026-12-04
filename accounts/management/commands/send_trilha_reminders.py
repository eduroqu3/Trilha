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
    School,
    TeacherEvaluation,
)

User = get_user_model()

REMINDER_KINDS = (
    "evaluation_open",
    "evaluation_closing",
    "evaluation_coordinator",
    "feedback",
    "moderation",
    "coordinator_rating",
)


def _pending_students(evaluation):
    return User.objects.filter(
        school=evaluation.period.school,
        role=User.Role.STUDENT,
        status=User.Status.ACTIVE,
        is_active=True,
        email_verified=True,
        enrollments__classroom=evaluation.teaching_assignment.classroom,
    ).exclude(evaluation_participations__evaluation=evaluation).distinct()


def _eligible_schools():
    return School.objects.filter(
        is_active=True,
        approval_status=School.ApprovalStatus.APPROVED,
        reminders_enabled=True,
    )


class Command(BaseCommand):
    help = "Envia lembretes TRILHA pendentes, sem repetir o mesmo evento."

    def add_arguments(self, parser):
        parser.add_argument("--days-before", type=int, default=None, help="Sobrescreve os dias antes do encerramento configurados por escola.")
        parser.add_argument("--school-id", type=int, default=None, help="Processa somente a escola indicada.")
        parser.add_argument("--dry-run", action="store_true", help="Conta destinatários sem enviar emails nem registrar entregas.")

    def handle(self, *args, **options):
        days_before_override = options["days_before"]
        if days_before_override is not None and (days_before_override < 0 or days_before_override > 30):
            raise CommandError("--days-before precisa estar entre 0 e 30.")
        dry_run = options["dry_run"]
        today = timezone.localdate()
        schools = _eligible_schools()
        if options["school_id"]:
            schools = schools.filter(pk=options["school_id"])
            if not schools.exists():
                raise CommandError("Escola não encontrada, inativa ou com lembretes desativados.")
        school_ids = list(schools.values_list("pk", flat=True))
        if not school_ids:
            self.stdout.write("Nenhuma escola ativa com lembretes habilitados.")
            return
        school_settings = {school.pk: school for school in schools}

        sent = {key: 0 for key in REMINDER_KINDS}
        considered = {key: 0 for key in REMINDER_KINDS}
        coordinators_by_school = {}

        def coordinators(school):
            if school.pk not in coordinators_by_school:
                coordinators_by_school[school.pk] = list(User.objects.filter(
                    school=school,
                    role=User.Role.COORDINATOR,
                    status=User.Status.ACTIVE,
                    is_active=True,
                    email_verified=True,
                ))
            return coordinators_by_school[school.pk]

        def days_for(school):
            return days_before_override if days_before_override is not None else school.reminder_days_before

        opening_evaluations = TeacherEvaluation.objects.filter(
            period__starts_on__gte=today - timedelta(days=3),
            period__starts_on__lte=today,
            period__ends_on__gte=today,
            period__school_id__in=school_ids,
        ).select_related("period", "period__school", "teaching_assignment__classroom")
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
                    heading="Há uma nova avaliação aberta para você.",
                    detail=f"O ciclo “{evaluation.period.name}” está em andamento e você ainda pode contribuir com sua percepção sobre as aulas.",
                ):
                    sent["evaluation_open"] += 1

        evaluations = TeacherEvaluation.objects.filter(
            period__starts_on__lte=today,
            period__ends_on__gte=today,
            period__school_id__in=school_ids,
        ).select_related("period", "period__school", "teaching_assignment__classroom")
        for evaluation in evaluations.iterator(chunk_size=100):
            school = evaluation.period.school
            end_date = today + timedelta(days=days_for(school))
            if evaluation.period.ends_on > end_date:
                continue
            for student in _pending_students(evaluation).iterator(chunk_size=200):
                considered["evaluation_closing"] += 1
                if not dry_run and send_once(
                    user=student,
                    kind="evaluation_closing",
                    target_type="teacher_evaluation",
                    target_id=evaluation.pk,
                    subject="Lembrete: avaliação próxima do encerramento na TRILHA",
                    route_name="accounts:dashboard",
                    heading="O ciclo está perto de encerrar.",
                    detail=f"O ciclo “{evaluation.period.name}” termina em {evaluation.period.ends_on.strftime('%d/%m/%Y')}. Sua participação continua anônima.",
                ):
                    sent["evaluation_closing"] += 1
            for coordinator in coordinators(school):
                considered["evaluation_coordinator"] += 1
                if not dry_run and send_once(
                    user=coordinator,
                    kind="evaluation_closing_coordinator",
                    target_type="teacher_evaluation",
                    target_id=evaluation.pk,
                    subject="Um ciclo de avaliação está próximo do encerramento na TRILHA",
                    route_name="accounts:dashboard",
                    heading="Um ciclo de escuta está perto de encerrar.",
                    detail=f"O ciclo “{evaluation.period.name}” termina em {evaluation.period.ends_on.strftime('%d/%m/%Y')}. Consulte a participação na área interna.",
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
            school_id__in=school_ids,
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
                heading="Há uma devolutiva aguardando você.",
                detail=f"A conversa “{thread.title}” está aberta para a sua resposta na área interna.",
            ):
                sent["feedback"] += 1

        pending_comments = AnonymousComment.objects.filter(
            status=AnonymousComment.Status.PENDING,
            evaluation__period__school_id__in=school_ids,
        ).select_related("evaluation__period__school").iterator(chunk_size=200)
        for comment in pending_comments:
            for coordinator in coordinators(comment.evaluation.period.school):
                considered["moderation"] += 1
                if not dry_run and send_once(
                    user=coordinator,
                    kind="moderation_pending",
                    target_type="anonymous_comment",
                    target_id=comment.pk,
                    subject="Há um comentário aguardando moderação na TRILHA",
                    route_name="accounts:moderation",
                    heading="Um comentário aguarda revisão.",
                    detail="A moderação protege estudantes e professores antes de qualquer exibição na área interna.",
                ):
                    sent["moderation"] += 1

        controls = CoordinatorEvaluationControl.objects.filter(
            next_available_at__date=today,
            school_id__in=school_ids,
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
                heading="Você já pode avaliar a coordenação.",
                detail="A resposta é anônima, sem texto e disponível novamente após o intervalo de 90 dias.",
            ):
                sent["coordinator_rating"] += 1

        if not dry_run:
            schools.update(last_reminder_run_at=timezone.now())

        summary = ", ".join(
            f"{name}: {considered[name]} verificados, {sent[name]} emails enviados"
            for name in sent
        )
        self.stdout.write(("Simulação — " if dry_run else "Concluído — ") + summary)
