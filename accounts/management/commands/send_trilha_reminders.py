from datetime import time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db.models import F, OuterRef, Subquery
from django.utils import timezone

from accounts.email_notifications import send_once
from accounts.models import (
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


def _school_now(school):
    try:
        zone = ZoneInfo(school.reminder_timezone or "America/Sao_Paulo")
    except ZoneInfoNotFoundError:
        zone = ZoneInfo("America/Sao_Paulo")
    return timezone.now().astimezone(zone)


def _pending_students(period, evaluations):
    """Alunos com ao menos uma avaliação pendente no ciclo, sem revelar quem."""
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


def _eligible_schools(force):
    schools = School.objects.filter(
        is_active=True,
        approval_status=School.ApprovalStatus.APPROVED,
    )
    if not force:
        schools = schools.filter(reminders_enabled=True)
    return schools


def _failed_delivery(user, kind, target_type, target_id):
    return EmailDelivery.objects.filter(
        user=user,
        kind=kind,
        target_type=target_type,
        target_id=str(target_id),
        status=EmailDelivery.Status.FAILED,
    ).exists()


class Command(BaseCommand):
    help = "Envia lembretes TRILHA pendentes, respeitando o horário e o fuso da escola."

    def add_arguments(self, parser):
        parser.add_argument("--days-before", type=int, default=None, help="Usa uma única antecedência, sobrescrevendo a configuração da escola.")
        parser.add_argument("--school-id", type=int, default=None, help="Processa somente a escola indicada.")
        parser.add_argument("--force", action="store_true", help="Antecipa o envio para agora, ignorando horário e lembretes desligados.")
        parser.add_argument("--dry-run", action="store_true", help="Conta destinatários sem enviar emails nem registrar entregas.")

    def handle(self, *args, **options):
        days_before_override = options["days_before"]
        if days_before_override is not None and (days_before_override < 0 or days_before_override > 30):
            raise CommandError("--days-before precisa estar entre 0 e 30.")
        dry_run = options["dry_run"]
        force = options["force"]
        today = timezone.localdate()
        schools = _eligible_schools(force)
        if options["school_id"]:
            schools = schools.filter(pk=options["school_id"])
            if not schools.exists():
                raise CommandError("Escola não encontrada, inativa ou sem lembretes configurados.")
        schools = list(schools)
        if not schools:
            self.stdout.write("Nenhuma escola ativa com lembretes habilitados.")
            return

        considered = 0
        sent = 0
        failures = 0
        skipped_schedule = 0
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

        def notify(user, kind, target_type, target_id, subject, route_name, heading, detail):
            nonlocal considered, sent, failures
            considered += 1
            if dry_run:
                return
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
            elif _failed_delivery(user, kind, target_type, target_id):
                failures += 1

        for school in schools:
            local_now = _school_now(school)
            send_time = school.reminder_send_time or time(8, 0)
            if not force and local_now.time() < send_time:
                skipped_schedule += 1
                continue
            offsets = [days_before_override] if days_before_override is not None else school.effective_reminder_offsets
            periods = list(
                TeacherEvaluation.objects.filter(
                    period__school=school,
                    period__is_published=True,
                    period__starts_on__lte=today,
                    period__ends_on__gte=today,
                )
                .values_list("period_id", flat=True)
                .distinct()
            )
            for period_id in periods:
                evaluations = list(
                    TeacherEvaluation.objects.filter(period_id=period_id)
                    .select_related("period", "teaching_assignment__classroom")
                )
                if not evaluations:
                    continue
                period = evaluations[0].period
                students = _pending_students(period, evaluations)
                end_date = period.ends_on

                if period.starts_on >= today - timedelta(days=3):
                    for student in students:
                        notify(
                            student,
                            "evaluation_opened",
                            "evaluation_period",
                            period.pk,
                            "Uma avaliação está aberta na TRILHA",
                            "accounts:dashboard",
                            "Há uma nova avaliação aberta para você.",
                            f"O ciclo “{period.name}” está em andamento. Sua participação é anônima e ajuda a escola a escutar os estudantes.",
                        )

                if force:
                    applicable = [offset for offset in offsets if end_date - timedelta(days=offset) <= today]
                    due_offsets = [max(applicable)] if applicable else []
                else:
                    due_offsets = [offset for offset in offsets if end_date - timedelta(days=offset) == today]

                for offset in due_offsets:
                    target = f"{period.pk}:{offset}:{end_date.isoformat()}"
                    when = "hoje" if offset == 0 else f"em {offset} dia(s)"
                    for student in students:
                        notify(
                            student,
                            "evaluation_closing",
                            "evaluation_period",
                            target,
                            "Lembrete: avaliação próxima do encerramento na TRILHA",
                            "accounts:dashboard",
                            "O ciclo está perto de encerrar.",
                            f"O ciclo “{period.name}” termina {when} ({end_date.strftime('%d/%m/%Y')}). Se você ainda não participou, este é um bom momento. Sua resposta continua anônima.",
                        )
                    for coordinator in coordinators(school):
                        notify(
                            coordinator,
                            "evaluation_closing_coordinator",
                            "evaluation_period",
                            target,
                            "Um ciclo de avaliação está próximo do encerramento na TRILHA",
                            "accounts:results",
                            "Um ciclo de escuta está perto de encerrar.",
                            f"O ciclo “{period.name}” termina {when} ({end_date.strftime('%d/%m/%Y')}). Acompanhe a participação em Resultados.",
                        )

        latest_message = FeedbackMessage.objects.filter(thread=OuterRef("pk")).order_by("-created_at", "-id")
        pending_threads = FeedbackThread.objects.annotate(
            latest_author=Subquery(latest_message.values("author_id")[:1]),
            latest_message_id=Subquery(latest_message.values("pk")[:1]),
            latest_message_at=Subquery(latest_message.values("created_at")[:1]),
        ).filter(
            latest_author=F("coordinator_id"),
            latest_message_at__lte=timezone.now() - timedelta(days=7),
            school__in=schools,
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
                f"A conversa “{thread.title}” está aberta para a sua resposta na área interna.",
            )

        pending_comments = AnonymousComment.objects.filter(
            status=AnonymousComment.Status.PENDING,
            evaluation__period__school__in=schools,
        ).select_related("evaluation__period__school")
        for comment in pending_comments:
            for coordinator in coordinators(comment.evaluation.period.school):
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

        controls = CoordinatorEvaluationControl.objects.filter(
            next_available_at__date=today,
            school__in=schools,
            student__role=User.Role.STUDENT,
            student__status=User.Status.ACTIVE,
            student__is_active=True,
            student__email_verified=True,
        ).select_related("student", "school")
        for control in controls:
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

        if not dry_run:
            for school in schools:
                school.last_reminder_run_at = timezone.now()
                school.save(update_fields=["last_reminder_run_at"])

        prefix = "Simulação" if dry_run else "Concluído"
        self.stdout.write(
            f"{prefix}: {len(schools)} escola(s), {considered} verificação(ões), "
            f"{sent} enviado(s), {failures} falha(s), {skipped_schedule} fora do horário."
        )
