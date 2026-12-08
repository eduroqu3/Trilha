import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from .models import AuditLog, Invitation, User


def log_event(action, *, actor=None, object_type="", object_id="", result="success"):
    return AuditLog.objects.create(actor=actor, action=action, object_type=object_type, object_id=str(object_id), result=result)


def is_ajax(request):
    """Indica chamadas feitas por JavaScript ou renderização parcial."""
    return (
        request.headers.get("x-requested-with") == "XMLHttpRequest"
        or request.GET.get("parcial") == "1"
    )


def create_invitation(*, email, school, role, invited_by, classroom=None):
    raw_token = secrets.token_urlsafe(32)
    invitation = Invitation.objects.create(
        email=email,
        school=school,
        role=role,
        classroom=classroom,
        invited_by=invited_by,
        token_hash=hashlib.sha256(raw_token.encode()).hexdigest(),
        expires_at=timezone.now() + timedelta(days=3),
    )
    return invitation, raw_token


def send_invitation_email(request, invitation, raw_token):
    link = public_url(request, reverse("accounts:activate", kwargs={"token": raw_token}))
    context = {
        "invite_url": link,
        "school_name": invitation.school.name,
        "role_label": invitation.get_role_display(),
    }
    message = EmailMultiAlternatives(
        subject="Seu convite para a TRILHA",
        body=render_to_string("accounts/invitation_email.txt", context),
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@trilha.local"),
        to=[invitation.email],
    )
    message.attach_alternative(
        render_to_string("accounts/invitation_email.html", context), "text/html"
    )
    message.extra_headers["X-Trilha-Email-Type"] = "invitation"
    message.send(fail_silently=False)


def public_url(request, path):
    base_url = getattr(settings, "PUBLIC_BASE_URL", "").rstrip("/")
    if not base_url:
        return request.build_absolute_uri(path)
    return f"{base_url}{path}"
