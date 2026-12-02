import hashlib
import logging
import time

from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.views import PasswordResetConfirmView, PasswordResetView
from django.db import transaction
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone

from .forms import ActivationForm, InviteForm, LoginForm, ProfileForm, RegistrationForm, SchoolDeleteForm, SchoolForm
from .models import Invitation, School
from .utils import create_invitation, log_event, send_invitation_email

User = get_user_model()
auth_timing_logger = logging.getLogger("accounts.auth_timing")
email_logger = logging.getLogger("accounts.email")


def login_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")
    started_at = time.perf_counter()
    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST":
        validation_started_at = time.perf_counter()
        is_valid = form.is_valid()
        validation_ms = (time.perf_counter() - validation_started_at) * 1000
        if is_valid:
            user = form.get_user()
            if not user.can_authenticate():
                audit_started_at = time.perf_counter()
                log_event("login", actor=user, object_type="user", object_id=user.pk, result="blocked")
                audit_ms = (time.perf_counter() - audit_started_at) * 1000
                form.add_error(None, "Esta conta ainda não está ativa ou foi desativada.")
                outcome = "blocked"
            else:
                login_started_at = time.perf_counter()
                login(request, user)
                login_ms = (time.perf_counter() - login_started_at) * 1000
                audit_started_at = time.perf_counter()
                log_event("login", actor=user, object_type="user", object_id=user.pk)
                audit_ms = (time.perf_counter() - audit_started_at) * 1000
                total_ms = (time.perf_counter() - started_at) * 1000
                auth_timing_logger.info(
                    "login_timing outcome=success validation_ms=%.1f login_ms=%.1f audit_ms=%.1f total_ms=%.1f",
                    validation_ms,
                    login_ms,
                    audit_ms,
                    total_ms,
                )
                return redirect(request.GET.get("next") or "accounts:dashboard")
        else:
            outcome = "invalid"
            audit_ms = 0.0
        total_ms = (time.perf_counter() - started_at) * 1000
        auth_timing_logger.info(
            "login_timing outcome=%s validation_ms=%.1f audit_ms=%.1f total_ms=%.1f",
            outcome,
            validation_ms,
            audit_ms,
            total_ms,
        )
    return render(request, "accounts/login.html", {"form": form})


def logout_view(request):
    actor = request.user if request.user.is_authenticated else None
    if request.method == "POST":
        log_event("logout", actor=actor, object_type="session")
        logout(request)
        return redirect("home")
    return render(request, "accounts/logout.html")


def register_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            user = form.save()
            log_event("account_created", actor=user, object_type="user", object_id=user.pk)
        login(request, user)
        return redirect("accounts:dashboard")
    return render(request, "accounts/register.html", {"form": form})


@login_required
def dashboard_view(request):
    return render(request, "accounts/dashboard.html", {"profile": request.user})


@login_required
def profile_view(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_event("profile_updated", actor=request.user, object_type="user", object_id=request.user.pk)
        messages.success(request, "Seu perfil foi atualizado.")
        return redirect("accounts:profile")
    return render(request, "accounts/profile.html", {"form": form})


@login_required
def password_change_view(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        update_session_auth_hash(request, request.user)
        log_event("password_changed", actor=request.user, object_type="user", object_id=request.user.pk)
        messages.success(request, "Sua senha foi alterada com segurança.")
        return redirect("accounts:profile")
    return render(request, "registration/password_change_form.html", {"form": form})


@login_required
def school_view(request):
    school = get_object_or_404(School, pk=request.user.school_id, is_active=True)
    if not school.is_owned_by(request.user):
        raise Http404
    form = SchoolForm(request.POST or None, instance=school)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_event("school_updated", actor=request.user, object_type="school", object_id=school.pk)
        messages.success(request, "Os dados da escola foram atualizados.")
        return redirect("accounts:school")
    return render(request, "accounts/school.html", {"form": form, "school": school})


@login_required
def school_delete_view(request):
    school = get_object_or_404(School, pk=request.user.school_id, is_active=True)
    if not school.is_owned_by(request.user):
        raise Http404
    form = SchoolDeleteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if form.cleaned_data["confirm_name"].strip() != school.name:
            form.add_error("confirm_name", "Digite o nome exatamente como aparece no aviso.")
        else:
            with transaction.atomic():
                school.deleted_at = timezone.now()
                school.deleted_by = request.user
                school.is_active = False
                school.save(update_fields=["deleted_at", "deleted_by", "is_active"])
                log_event("school_deleted", actor=request.user, object_type="school", object_id=school.pk)
                User.objects.filter(school=school).update(status=User.Status.DISABLED, is_active=False)
            logout(request)
            return render(request, "accounts/school_deleted.html", {"school_name": school.name})
    return render(request, "accounts/school_delete.html", {"form": form, "school": school})


@login_required
def invite_view(request):
    if request.user.role != User.Role.COORDINATOR or not request.user.school_id or not request.user.school.is_active:
        raise Http404
    form = InviteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        invitation, raw_token = create_invitation(email=form.cleaned_data["email"], school=request.user.school, role=form.cleaned_data["role"], invited_by=request.user)
        try:
            send_invitation_email(request, invitation, raw_token)
        except Exception:
            email_logger.exception("invitation_delivery status=failed")
            log_event("invitation_sent", actor=request.user, object_type="invitation", object_id=invitation.pk, result="failed")
            form.add_error(None, "Não foi possível enviar o convite agora. Tente novamente.")
        else:
            log_event("invitation_sent", actor=request.user, object_type="invitation", object_id=invitation.pk)
            messages.success(request, "Convite enviado. O link expira em 3 dias.")
            return redirect("accounts:invite")
    return render(request, "accounts/invite.html", {"form": form})


def activate_view(request, token):
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    invitation = get_object_or_404(Invitation, token_hash=token_hash)
    if not invitation.is_valid:
        return render(request, "accounts/activation_expired.html", status=410)
    user = User.objects.filter(email__iexact=invitation.email).first()
    if not user:
        user = User(email=invitation.email, first_name="", school=invitation.school, role=invitation.role)
    form = ActivationForm(user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            user.set_password(form.cleaned_data["new_password1"])
            user.status = User.Status.ACTIVE
            user.email_verified = True
            user.is_active = True
            user.school = invitation.school
            user.role = invitation.role
            user.save()
            invitation.accepted_at = timezone.now()
            invitation.save(update_fields=["accepted_at"])
            log_event("invitation_accepted", actor=user, object_type="invitation", object_id=invitation.pk)
        login(request, user)
        return redirect("accounts:dashboard")
    return render(request, "accounts/activate.html", {"form": form, "email": invitation.email})


class SafePasswordResetView(PasswordResetView):
    template_name = "registration/password_reset_form.html"
    email_template_name = "registration/password_reset_email.txt"
    html_email_template_name = "registration/password_reset_email.html"
    subject_template_name = "registration/password_reset_subject.txt"
    success_url = reverse_lazy("accounts:password_reset_done")

    def form_valid(self, form):
        from .utils import public_url

        try:
            reset_base_url = public_url(self.request, "")
            form.save(
                domain_override=reset_base_url.split("//", 1)[-1].rstrip("/"),
                use_https=reset_base_url.startswith("https://"),
                token_generator=self.token_generator,
                from_email=self.from_email,
                email_template_name=self.email_template_name,
                subject_template_name=self.subject_template_name,
                html_email_template_name=self.html_email_template_name,
                request=self.request,
                extra_email_context=self.extra_email_context,
            )
        except Exception:
            log_event("password_reset_requested", object_type="user", result="failed")
        else:
            log_event("password_reset_requested", object_type="user", result="success")
        return HttpResponseRedirect(self.get_success_url())


class SafePasswordResetConfirmView(PasswordResetConfirmView):
    template_name = "registration/password_reset_confirm.html"
    success_url = reverse_lazy("accounts:password_reset_complete")
