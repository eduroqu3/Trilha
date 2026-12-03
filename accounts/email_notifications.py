import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone

from .models import EmailDelivery

logger = logging.getLogger("accounts.email")


def _eligible(user):
    return bool(
        user and user.is_active and user.status == user.Status.ACTIVE
        and user.email_verified and user.school_id and user.school.is_active
    )


def send_once(*, user, kind, target_type, target_id, subject, route_name):
    """Send one short, non-sensitive notification per user and event."""
    if not _eligible(user):
        return False
    base_url = getattr(settings, "PUBLIC_BASE_URL", "").rstrip("/")
    path = reverse(route_name)
    link = f"{base_url}{path}" if base_url else path
    message = EmailMultiAlternatives(
        subject=subject,
        body=(
            "Olá.\n\nHá uma nova atualização disponível na TRILHA. "
            f"Acesse sua conta para consultar os detalhes:\n{link}\n\n"
            "Este email não contém respostas de avaliação nem informações de alunos."
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
        headers={"X-Trilha-Email-Type": "notification"},
    )
    try:
        with transaction.atomic():
            delivery, created = EmailDelivery.objects.get_or_create(
                user=user,
                kind=kind,
                target_type=target_type,
                target_id=str(target_id),
            )
    except IntegrityError:
        return False
    if not created:
        return False

    try:
        sent = message.send(fail_silently=False)
    except Exception:
        delivery.delete()
        logger.exception("email_delivery type=%s result=failed", kind)
        return False
    if not sent:
        delivery.delete()
        return False
    delivery.sent_at = timezone.now()
    delivery.save(update_fields=["sent_at"])
    logger.info("email_delivery type=%s result=success", kind)
    return True
