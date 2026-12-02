import json
import logging
from email.utils import parseaddr
from urllib import error, request

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend
from django.core.mail.message import EmailMessage

logger = logging.getLogger("accounts.email")

EMAIL_TYPE_HEADER = "X-Trilha-Email-Type"


class BrevoEmailBackend(BaseEmailBackend):
    """Envia emails transacionais do Django pela API HTTPS do Brevo.

    O envio é síncrono e feito por HTTPS; nenhuma senha SMTP é usada. O log
    registra apenas o tipo técnico, o resultado e a quantidade de destinatários,
    nunca endereços, assunto, conteúdo ou credenciais.
    """

    api_url = "https://api.brevo.com/v3/smtp/email"

    def send_messages(self, email_messages):
        if not email_messages:
            return 0

        sent = 0
        for message in email_messages:
            if self._send(message):
                sent += 1
        return sent

    def _send(self, message: EmailMessage):
        recipients = message.recipients()
        if not recipients:
            return False

        api_key = getattr(settings, "BREVO_API_KEY", "")
        if not api_key:
            return self._handle_error(
                ValueError("BREVO_API_KEY não configurada."), message, len(recipients)
            )

        sender_name, sender_email = parseaddr(message.from_email)
        if not sender_email:
            return self._handle_error(
                ValueError("Remetente do email não configurado."), message, len(recipients)
            )

        sender = {"email": sender_email}
        if sender_name:
            sender["name"] = sender_name

        payload = {
            "sender": sender,
            "to": [{"email": address} for address in message.to],
            "subject": message.subject,
            "textContent": message.body,
        }

        html_content = ""
        for content, mimetype in message.alternatives:
            if mimetype == "text/html":
                html_content = content
                break
        if html_content:
            payload["htmlContent"] = html_content

        if message.cc:
            payload["cc"] = [{"email": address} for address in message.cc]
        if message.bcc:
            payload["bcc"] = [{"email": address} for address in message.bcc]

        headers = {
            key: value
            for key, value in message.extra_headers.items()
            if isinstance(value, str)
        }
        if headers:
            payload["headers"] = headers

        http_request = request.Request(
            getattr(settings, "BREVO_API_URL", self.api_url),
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "accept": "application/json",
                "api-key": api_key,
                "content-type": "application/json",
            },
            method="POST",
        )

        try:
            with request.urlopen(
                http_request, timeout=getattr(settings, "EMAIL_TIMEOUT", 10)
            ) as response:
                status = getattr(response, "status", 0)
                if not 200 <= status < 300:
                    raise RuntimeError(f"Brevo respondeu HTTP {status}.")
        except (OSError, error.HTTPError, RuntimeError, ValueError) as exc:
            return self._handle_error(exc, message, len(recipients))

        logger.info(
            "email_delivery type=%s result=success recipients=%d",
            self._message_type(message),
            len(recipients),
        )
        return True

    def _handle_error(self, exc, message, recipients_count):
        logger.info(
            "email_delivery type=%s result=failed recipients=%d",
            self._message_type(message),
            recipients_count,
        )
        if not self.fail_silently:
            raise exc
        return False

    @staticmethod
    def _message_type(message):
        return str(message.extra_headers.get(EMAIL_TYPE_HEADER, "unknown")).strip() or "unknown"
