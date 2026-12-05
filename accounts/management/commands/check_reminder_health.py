"""Resume a saúde dos lembretes sem expor destinatários ou dados pessoais."""
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count
from django.utils import timezone

from accounts.models import EmailDelivery, School

REMINDER_KINDS = (
    "evaluation_opened",
    "evaluation_closing",
    "evaluation_closing_coordinator",
    "feedback_reply_reminder",
    "moderation_pending",
    "coordinator_rating_available",
)


class Command(BaseCommand):
    help = "Verifica execuções e entregas recentes dos lembretes, apenas com contagens."

    def add_arguments(self, parser):
        parser.add_argument("--hours", type=int, default=26, help="Janela de análise em horas (padrão: 26).")
        parser.add_argument("--school-id", type=int, default=None, help="Analisa somente uma escola.")
        parser.add_argument(
            "--allow-failures",
            action="store_true",
            help="Não falha o comando quando houver entregas com falha na janela.",
        )

    def handle(self, *args, **options):
        hours = options["hours"]
        if hours < 1 or hours > 24 * 30:
            raise CommandError("--hours precisa estar entre 1 e 720.")
        since = timezone.now() - timedelta(hours=hours)
        schools = School.objects.filter(is_active=True, approval_status=School.ApprovalStatus.APPROVED)
        if options["school_id"]:
            schools = schools.filter(pk=options["school_id"])
            if not schools.exists():
                raise CommandError("Escola não encontrada ou inativa.")
        schools = list(schools)
        if not schools:
            self.stdout.write("Nenhuma escola ativa para verificar.")
            return

        problems = []
        self.stdout.write(f"Janela: últimas {hours} horas")
        for school in schools:
            deliveries = EmailDelivery.objects.filter(
                user__school=school,
                kind__in=REMINDER_KINDS,
                last_attempt_at__gte=since,
            )
            totals = {
                row["status"]: row["total"]
                for row in deliveries.values("status").annotate(total=Count("id"))
            }
            duplicates = list(
                deliveries.values("user_id", "kind", "target_type", "target_id")
                .annotate(total=Count("id"))
                .filter(total__gt=1)
                .values_list("kind", flat=True)
            )
            last_run = school.last_reminder_run_at
            stale = last_run is None or last_run < since
            self.stdout.write(
                f"- {school.name}: último processamento "
                f"{last_run.strftime('%d/%m/%Y %H:%M') if last_run else 'nunca'}; "
                f"enviados={totals.get('sent', 0)}, falhas={totals.get('failed', 0)}, "
                f"pendentes={totals.get('pending', 0)}, duplicidades={len(duplicates)}"
            )
            if stale:
                problems.append(f"{school.name}: sem processamento na janela")
            if duplicates:
                problems.append(f"{school.name}: {len(duplicates)} possível(is) duplicidade(s)")
            if totals.get("failed", 0) and not options["allow_failures"]:
                problems.append(f"{school.name}: {totals['failed']} falha(s) de entrega")

        if problems:
            for problem in problems:
                self.stderr.write(f"ATENÇÃO: {problem}")
            raise CommandError("A saúde dos lembretes exige atenção.")
        self.stdout.write(self.style.SUCCESS("Lembretes sem anomalias na janela analisada."))
