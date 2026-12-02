from unittest.mock import patch

from django.core import mail
from django.test import override_settings
from django.test import TestCase
from django.urls import reverse

from .models import AuditLog, School, User


class AuthenticationFlowTests(TestCase):
    def setUp(self):
        self.school = School.objects.create(name="Escola Teste", slug="escola-teste")
        self.user = User.objects.create_user(email="coord@example.com", password="SenhaSegura123!", first_name="Ana", school=self.school, role=User.Role.COORDINATOR, status=User.Status.ACTIVE, email_verified=True)
        self.school.created_by = self.user
        self.school.save(update_fields=["created_by"])

    def login(self):
        self.client.force_login(self.user)

    def test_password_is_hashed_and_active_user_can_login(self):
        self.assertNotEqual(self.user.password, "SenhaSegura123!")
        response = self.client.post(reverse("accounts:login"), {"username": self.user.email, "password": "SenhaSegura123!"})
        self.assertRedirects(response, reverse("accounts:dashboard"))
        self.assertEqual(response.wsgi_request.user, self.user)

    def test_disabled_user_cannot_login(self):
        self.user.status = User.Status.DISABLED
        self.user.save(update_fields=["status"])
        response = self.client.post(reverse("accounts:login"), {"username": self.user.email, "password": "SenhaSegura123!"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "não está ativa ou foi desativada")

    def test_initial_registration_creates_school_and_coordinator(self):
        response = self.client.post(reverse("accounts:register"), {"school_name": "Nova Escola", "first_name": "Bia", "last_name": "Lima", "email": "bia@example.com", "password": "SenhaSegura123!", "password_confirm": "SenhaSegura123!"})
        self.assertRedirects(response, reverse("accounts:dashboard"))
        created = User.objects.get(email="bia@example.com")
        self.assertEqual(created.school.created_by_id, created.pk)

    def test_initial_registration_rejects_weak_password(self):
        response = self.client.post(reverse("accounts:register"), {"school_name": "Escola Fraca", "first_name": "Bia", "last_name": "Lima", "email": "fraca@example.com", "password": "12345678", "password_confirm": "12345678"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Esta senha é inteiramente numérica.")
        self.assertFalse(User.objects.filter(email="fraca@example.com").exists())

    def test_password_reset_response_does_not_reveal_account_existence(self):
        known = self.client.post(reverse("accounts:password_reset"), {"email": self.user.email})
        unknown = self.client.post(reverse("accounts:password_reset"), {"email": "unknown@example.com"})
        self.assertRedirects(known, reverse("accounts:password_reset_done"))
        self.assertRedirects(unknown, reverse("accounts:password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)

    @override_settings(PUBLIC_BASE_URL="https://app.trilha.example")
    def test_password_reset_email_uses_public_https_domain_and_html(self):
        response = self.client.post(reverse("accounts:password_reset"), {"email": self.user.email})
        self.assertRedirects(response, reverse("accounts:password_reset_done"))
        message = mail.outbox[-1]
        self.assertIn("https://app.trilha.example/conta/senha/redefinir/", message.body)
        self.assertTrue(message.alternatives)
        self.assertIn("text/html", message.alternatives[0][1])

    @override_settings(PUBLIC_BASE_URL="https://app.trilha.example")
    def test_invitation_email_is_multipart_and_uses_public_domain(self):
        self.login()
        response = self.client.post(
            reverse("accounts:invite"),
            {"email": "professor@example.com", "role": User.Role.TEACHER},
        )
        self.assertEqual(response.status_code, 302, response.content.decode())
        message = mail.outbox[-1]
        self.assertIn("https://app.trilha.example/conta/ativar/", message.body)
        self.assertTrue(message.alternatives)
        self.assertIn("Professor", message.alternatives[0][0])

    @override_settings(PUBLIC_BASE_URL="https://app.trilha.example")
    def test_invitation_provider_failure_is_audited_without_exposing_error(self):
        self.login()
        with patch(
            "django.core.mail.backends.smtp.EmailBackend.open",
            side_effect=OSError("provider down"),
        ):
            with override_settings(
                EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend",
                EMAIL_HOST="smtp.gmail.com",
                EMAIL_PORT=587,
                EMAIL_USE_TLS=True,
                EMAIL_HOST_USER="trilha.synthetic@gmail.com",
                EMAIL_HOST_PASSWORD="synthetic-app-password",
            ):
                response = self.client.post(
                    reverse("accounts:invite"),
                    {"email": "falha@example.com", "role": User.Role.STUDENT},
                )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Não foi possível enviar o convite agora.")
        self.assertTrue(AuditLog.objects.filter(action="invitation_sent", result="failed").exists())

    def test_owner_can_change_password_and_keep_session(self):
        self.login()
        response = self.client.post(reverse("accounts:password_change"), {"old_password": "SenhaSegura123!", "new_password1": "NovaSenhaSegura123!", "new_password2": "NovaSenhaSegura123!"})
        self.assertRedirects(response, reverse("accounts:profile"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NovaSenhaSegura123!"))
        self.assertTrue(AuditLog.objects.filter(action="password_changed", actor=self.user).exists())

    def test_owner_cannot_change_to_weak_password(self):
        self.login()
        response = self.client.post(reverse("accounts:password_change"), {"old_password": "SenhaSegura123!", "new_password1": "12345678", "new_password2": "12345678"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Esta senha é inteiramente numérica.")
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("SenhaSegura123!"))

    def test_only_owner_can_access_school_area(self):
        self.login()
        self.assertEqual(self.client.get(reverse("accounts:school")).status_code, 200)
        other = User.objects.create_user(email="other@example.com", password="SenhaSegura123!", first_name="Outra", school=self.school, role=User.Role.COORDINATOR, status=User.Status.ACTIVE, email_verified=True)
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse("accounts:school")).status_code, 404)

    def test_school_deletion_requires_exact_name_and_audits_actor(self):
        self.login()
        url = reverse("accounts:school_delete")
        invalid = self.client.post(url, {"confirm_name": "errado", "confirm_danger": "on"})
        self.assertEqual(invalid.status_code, 200)
        self.school.refresh_from_db()
        self.assertTrue(self.school.is_active)
        deleted = self.client.post(url, {"confirm_name": self.school.name, "confirm_danger": "on"})
        self.assertEqual(deleted.status_code, 200)
        self.school.refresh_from_db()
        self.user.refresh_from_db()
        self.assertFalse(self.school.is_active)
        self.assertEqual(self.school.deleted_by_id, self.user.pk)
        self.assertEqual(self.user.status, User.Status.DISABLED)
        self.assertTrue(AuditLog.objects.filter(action="school_deleted", actor=self.user, object_id=str(self.school.pk)).exists())
