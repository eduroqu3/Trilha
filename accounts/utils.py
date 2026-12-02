import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.urls import reverse
from django.utils import timezone

from .models import AuditLog, Invitation, User


def log_event(action, *, actor=None, object_type="", object_id="", result="success"):
    return AuditLog.objects.create(actor=actor, action=action, object_type=object_type, object_id=str(object_id), result=result)


def create_invitation(*, email, school, role, invited_by):
    raw_token = secrets.token_urlsafe(32)
    invitation = Invitation.objects.create(
        email=email,
        school=school,
        role=role,
        invited_by=invited_by,
        token_hash=hashlib.sha256(raw_token.encode()).hexdigest(),
        expires_at=timezone.now() + timedelta(days=3),
    )
    return invitation, raw_token


def send_invitation_email(request, invitation, raw_token):
    link = request.build_absolute_uri(reverse("accounts:activate", kwargs={"token": raw_token}))
    send_mail(
        subject="Seu convite para a TRILHA",
        message=f"Acesse este link para ativar sua conta: {link}",
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@trilha.local"),
        recipient_list=[invitation.email],
        fail_silently=False,
    )
