from unittest.mock import patch

from django.core import mail
from django.db import DatabaseError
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

    @patch("accounts.views.log_event", side_effect=DatabaseError("auditoria indisponível"))
    def test_login_continues_when_audit_log_fails(self, mocked_log_event):
        response = self.client.post(reverse("accounts:login"), {"username": self.user.email, "password": "SenhaSegura123!"})
        self.assertRedirects(response, reverse("accounts:dashboard"))
        mocked_log_event.assert_called_once()

    def test_initial_registration_creates_school_and_coordinator(self):
        response = self.client.post(reverse("accounts:register"), {"school_name": "Nova Escola", "first_name": "Bia", "last_name": "Lima", "email": "bia@example.com", "password": "SenhaSegura123!", "password_confirm": "SenhaSegura123!"})
        self.assertRedirects(response, reverse("accounts:dashboard"))
        created = User.objects.get(email="bia@example.com")
        self.assertEqual(created.school.created_by_id, created.pk)

    def test_password_reset_response_does_not_reveal_account_existence(self):
        known = self.client.post(reverse("accounts:password_reset"), {"email": self.user.email})
        unknown = self.client.post(reverse("accounts:password_reset"), {"email": "unknown@example.com"})
        self.assertRedirects(known, reverse("accounts:password_reset_done"))
        self.assertRedirects(unknown, reverse("accounts:password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)

    def test_owner_can_change_password_and_keep_session(self):
        self.login()
        response = self.client.post(reverse("accounts:password_change"), {"old_password": "SenhaSegura123!", "new_password1": "NovaSenhaSegura123!", "new_password2": "NovaSenhaSegura123!"})
        self.assertRedirects(response, reverse("accounts:profile"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NovaSenhaSegura123!"))
        self.assertTrue(AuditLog.objects.filter(action="password_changed", actor=self.user).exists())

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
