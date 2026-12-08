import logging
import threading

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.db import IntegrityError, connection, transaction
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from .models import EmailDelivery

logger = logging.getLogger("accounts.email")


def _can_receive(user, *, require_verified, require_school, allow_inactive):
    if not user or not user.email:
        return False
    if allow_inactive:
        return True
    if not user.is_active or user.status != user.Status.ACTIVE:
        return False
    if require_verified and not user.email_verified:
        return False
    if require_school and (not user.school_id or not user.school.is_active):
        return False
    return True


def send_once(
    *, user, kind, target_type, target_id, subject, route_name=None, heading=None,
    detail=None, link=None, cta_label=None, eyebrow=None, footer=None,
    require_verified=True, require_school=True, allow_inactive=False, force=False,
    email_type="notification",
):
    """Envia uma notificação curta por pessoa e evento, registrando o estado.

    Entregas já enviadas não são repetidas. Entregas que falharam ficam
    registradas e podem ser tentadas novamente na próxima execução.

    Cadastros e revisões de escola usam as exceções de elegibilidade para
    alcançar a coordenação antes da confirmação de email ou depois de uma
    recusa, sempre com uma entrega registrada por evento.
    """
    if not _can_receive(
        user, require_verified=require_verified, require_school=require_school,
        allow_inactive=allow_inactive,
    ):
        return False
    if not link:
        base_url = getattr(settings, "PUBLIC_BASE_URL", "").rstrip("/")
        path = reverse(route_name)
        link = f"{base_url}{path}" if base_url else path
    context = {
        "subject": subject,
        "heading": heading or subject,
        "detail": detail or "Há uma nova atualização disponível na sua área interna.",
        "link": link,
        "cta_label": cta_label or "Abrir a TRILHA",
        "eyebrow": eyebrow or "AVISO DA TRILHA",
        "footer": footer or (
            "Você recebeu este aviso porque participa da TRILHA. "
            "Nenhuma ação é necessária se o assunto já estiver resolvido."
        ),
        "first_name": user.first_name or "",
        "school_name": user.school.name if user.school_id else "",
        "kind": kind,
    }
    message = EmailMultiAlternatives(
        subject=subject,
        body=render_to_string("accounts/email_notification.txt", context),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
        headers={"X-Trilha-Email-Type": email_type},
    )
    message.attach_alternative(
        render_to_string("accounts/email_notification.html", context), "text/html"
    )
    try:
        with transaction.atomic():
            delivery, created = EmailDelivery.objects.get_or_create(
                user=user,
                kind=kind,
                target_type=target_type,
                target_id=str(target_id),
            )
            if not force and not created and delivery.status == EmailDelivery.Status.SENT:
                return False
            delivery.status = EmailDelivery.Status.PENDING
            delivery.last_attempt_at = timezone.now()
            delivery.save(update_fields=["status", "last_attempt_at"])
    except IntegrityError:
        return False

    try:
        sent = message.send(fail_silently=False)
    except Exception as error:
        delivery.status = EmailDelivery.Status.FAILED
        delivery.error_message = str(error)[:200]
        delivery.last_attempt_at = timezone.now()
        delivery.save(update_fields=["status", "error_message", "last_attempt_at"])
        logger.exception("email_delivery type=%s result=failed", kind)
        return False
    if not sent:
        delivery.status = EmailDelivery.Status.FAILED
        delivery.error_message = "O serviço de email não confirmou o envio."
        delivery.last_attempt_at = timezone.now()
        delivery.save(update_fields=["status", "error_message", "last_attempt_at"])
        return False
    delivery.status = EmailDelivery.Status.SENT
    delivery.error_message = ""
    delivery.sent_at = timezone.now()
    delivery.last_attempt_at = delivery.sent_at
    delivery.save(update_fields=["status", "error_message", "sent_at", "last_attempt_at"])
    logger.info("email_delivery type=%s result=success", kind)
    return True


def send_once_async(**kwargs):
    """Envia a notificação sem segurar a resposta da tela.

    Em produção o envio roda em uma thread própria, porque a chamada ao
    serviço de email leva mais tempo do que a gravação no banco. No ambiente
    local e nos testes o envio continua síncrono, para que o resultado da
    ação fique previsível.
    """
    if not getattr(settings, "EMAIL_SEND_IN_BACKGROUND", False):
        return send_once(**kwargs)

    def worker():
        try:
            send_once(**kwargs)
        except Exception:
            logger.exception("email_delivery background failure")
        finally:
            connection.close()

    threading.Thread(target=worker, daemon=True, name="trilha-email").start()
    return True
