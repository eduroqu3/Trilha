import json
import os
import subprocess
import sys
from unittest.mock import patch
from urllib import error

from django.core import mail
from django.core.mail import EmailMultiAlternatives
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .email_backend import BrevoEmailBackend
from .evaluation_metrics import ensure_default_questions
from .models import AnonymousAnswer, AnonymousAnswerSheet, AnonymousComment, AuditLog, Classroom, CoordinatorEvaluationControl, CoordinatorRating, Enrollment, EvaluationParticipation, EvaluationPeriod, EvaluationQuestion, Invitation, School, Subject, TeacherEvaluation, TeachingAssignment, User


class InternalDashboardPresentationTests(TestCase):
    def setUp(self):
        self.school = School.objects.create(name="Escola sintética de interface", slug="escola-interface-sintetica")
        self.coordinator = User.objects.create_user(
            email="coord-ui@example.test", password="SenhaSintetica123!", first_name="Coordenação",
            school=self.school, role=User.Role.COORDINATOR, status=User.Status.ACTIVE, email_verified=True,
        )
        self.school.created_by = self.coordinator
        self.school.save(update_fields=["created_by"])
        self.teacher = User.objects.create_user(
            email="docente-ui@example.test", password="SenhaSintetica123!", first_name="Docente",
            school=self.school, role=User.Role.TEACHER, status=User.Status.ACTIVE, email_verified=True,
        )
        self.student = User.objects.create_user(
            email="aluno-ui@example.test", password="SenhaSintetica123!", first_name="Estudante",
            school=self.school, role=User.Role.STUDENT, status=User.Status.ACTIVE, email_verified=True,
        )

    def test_dashboard_renders_profile_navigation_for_each_role(self):
        dashboard_url = reverse("accounts:dashboard")
        profile_url = reverse("accounts:profile")
        profiles = (
            (self.coordinator, "Usuários"),
            (self.teacher, "Meus resultados"),
            (self.student, "Minhas avaliações"),
        )
        for user, navigation_label in profiles:
            with self.subTest(role=user.role):
                self.client.force_login(user)
                response = self.client.get(dashboard_url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, '<h1>Painel</h1>')
                self.assertContains(response, 'id="avaliacoes"')
                self.assertContains(response, navigation_label)
                self.assertContains(response, 'data-help-popover')
                self.assertContains(response, "Como ler este painel")
                self.assertNotContains(response, "Como ler estes dados")
                self.assertContains(
                    response,
                    'class="internal-account" aria-label="Conta atual"',
                )
                self.assertContains(
                    response,
                    f'class="account-edit" href="{profile_url}"',
                )
                if user == self.student:
                    self.assertNotContains(response, f'href="{dashboard_url}#avaliacoes"')
                self.assertNotContains(response, "ir ao painel interno")
        self.client.force_login(self.coordinator)
        coordinator_dashboard = self.client.get(dashboard_url)
        self.assertContains(coordinator_dashboard, "Avaliação da escola")
        self.assertContains(coordinator_dashboard, "Avaliação da coordenação")
        self.assertNotContains(coordinator_dashboard, "Conversas da escola")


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
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Cadastro em análise")
        self.assertNotIn("_auth_user_id", self.client.session)
        created = User.objects.get(email="bia@example.com")
        self.assertEqual(created.school.created_by_id, created.pk)
        self.assertEqual(created.status, User.Status.PENDING)
        self.assertFalse(created.email_verified)
        self.assertFalse(created.school.is_active)
        self.assertEqual(created.school.approval_status, School.ApprovalStatus.PENDING)
        login = self.client.post(reverse("accounts:login"), {"username": "bia@example.com", "password": "SenhaSegura123!"})
        self.assertContains(login, "aguardando aprovação")

    def test_initial_registration_rejects_weak_password(self):
        response = self.client.post(reverse("accounts:register"), {"school_name": "Escola Fraca", "first_name": "Bia", "last_name": "Lima", "email": "fraca@example.com", "password": "12345678", "password_confirm": "12345678"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Esta senha é inteiramente numérica.")
        self.assertFalse(User.objects.filter(email="fraca@example.com").exists())

    def test_new_registration_notifies_admins_once(self):
        admin = User.objects.create_superuser(
            email="admin-cadastro@example.test", password="SenhaSegura123!", first_name="Admin",
        )
        response = self.client.post(reverse("accounts:register"), {
            "school_name": "Escola Avisada", "first_name": "Bia", "last_name": "Lima",
            "email": "avisada@example.com", "password": "SenhaSegura123!",
            "password_confirm": "SenhaSegura123!",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        notice = mail.outbox[0]
        self.assertEqual(notice.to, [admin.email])
        self.assertIn("Novo cadastro de escola", notice.subject)
        self.assertIn("Escola Avisada", notice.body)
        self.assertEqual(notice.extra_headers["X-Trilha-Email-Type"], "school-registration-admin")

        from .email_notifications import send_once
        school = School.objects.get(name="Escola Avisada")
        repeated = send_once(
            user=admin, kind="admin_school_registration", target_type="school",
            target_id=school.pk, subject="Novo cadastro de escola", heading="Repetido",
            route_name="accounts:admin_registrations", require_verified=False,
            require_school=False,
        )
        self.assertFalse(repeated)
        self.assertEqual(len(mail.outbox), 1)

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
        html = message.alternatives[0][0]
        self.assertIn('href="https://app.trilha.example/conta/senha/redefinir/', html)
        self.assertIn("border-bottom:3px solid #E6A447", html)
        self.assertIn("ESCUTA QUE VIRA CAMINHO", html)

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
        html = message.alternatives[0][0]
        self.assertIn("Professor", html)
        self.assertIn('href="https://app.trilha.example/conta/ativar/', html)
        self.assertIn("border-bottom:3px solid #E6A447", html)
        self.assertIn("ESCUTA QUE VIRA CAMINHO", html)

    @override_settings(PUBLIC_BASE_URL="https://app.trilha.example")
    def test_invitation_provider_failure_is_audited_without_exposing_error(self):
        self.login()
        with patch("accounts.email_backend.request.urlopen", side_effect=OSError("provider down")):
            with override_settings(
                EMAIL_BACKEND="accounts.email_backend.BrevoEmailBackend",
                BREVO_API_KEY="synthetic-api-key",
            ):
                response = self.client.post(
                    reverse("accounts:invite"),
                    {"email": "falha@example.com", "role": User.Role.TEACHER},
                )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Não foi possível enviar o convite agora.")
        self.assertTrue(AuditLog.objects.filter(action="invitation_sent", result="failed").exists())

    def test_owner_can_change_password_and_keep_session(self):
        self.login()
        password_page = self.client.get(reverse("accounts:password_change"))
        self.assertContains(password_page, "Cancelar")
        self.assertContains(password_page, f'href="{reverse("accounts:profile")}"')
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
        read_only = self.client.get(reverse("accounts:school"))
        self.assertEqual(read_only.status_code, 200)
        self.assertContains(read_only, "Somente a coordenação que criou a escola")
        self.assertNotContains(read_only, "Salvar escola")
        response = self.client.post(reverse("accounts:school"), {"name": "Nome alterado"})
        self.assertEqual(response.status_code, 200)
        self.school.refresh_from_db()
        self.assertEqual(self.school.name, "Escola Teste")
        self.assertEqual(self.client.get(reverse("accounts:school_delete")).status_code, 404)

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


class AcademicAccessTests(TestCase):
    def setUp(self):
        self.school = School.objects.create(name="Escola Sintética", slug="escola-sintetica")
        self.coordinator = User.objects.create_user(
            email="coordenacao@example.test", password="SenhaSegura123!", first_name="Coordenação",
            school=self.school, role=User.Role.COORDINATOR, status=User.Status.ACTIVE, email_verified=True,
        )
        self.teacher = User.objects.create_user(
            email="docente@example.test", password="SenhaSegura123!", first_name="Docente",
            school=self.school, role=User.Role.TEACHER, status=User.Status.ACTIVE, email_verified=True,
        )
        self.student = User.objects.create_user(
            email="aluno@example.test", password="SenhaSegura123!", first_name="Estudante",
            school=self.school, role=User.Role.STUDENT, status=User.Status.ACTIVE, email_verified=True,
        )
        self.classroom = Classroom.objects.create(school=self.school, name="Turma A", academic_year="2026")
        self.other_classroom = Classroom.objects.create(school=self.school, name="Turma B", academic_year="2026")
        self.subject = Subject.objects.create(school=self.school, name="Ciências")
        TeachingAssignment.objects.create(teacher=self.teacher, classroom=self.classroom, subject=self.subject, created_by=self.coordinator)

    def test_teacher_invite_form_only_offers_owned_classrooms(self):
        self.client.force_login(self.teacher)
        response = self.client.get(reverse("accounts:invite"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Turma A")
        self.assertNotContains(response, "Turma B")

    def test_teacher_cannot_enroll_student_outside_owned_classroom(self):
        self.client.force_login(self.teacher)
        response = self.client.post(reverse("accounts:invite"), {
            "email": "novo-aluno@example.test", "role": User.Role.STUDENT, "classroom": self.other_classroom.pk,
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Invitation.objects.exists())
        self.assertFalse(Enrollment.objects.exists())

    def test_teacher_can_enroll_existing_student_in_owned_classroom(self):
        self.client.force_login(self.teacher)
        response = self.client.post(reverse("accounts:invite"), {
            "email": self.student.email, "role": User.Role.STUDENT, "classroom": self.classroom.pk,
        })
        self.assertRedirects(response, reverse("accounts:dashboard"))
        self.assertTrue(Enrollment.objects.filter(student=self.student, classroom=self.classroom, created_by=self.teacher).exists())
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.student.email])
        self.assertEqual(mail.outbox[0].extra_headers["X-Trilha-Email-Type"], "notification")
        self.assertIn("Turma A", mail.outbox[0].body)

    def test_teacher_can_invite_new_student_only_into_owned_classroom(self):
        self.client.force_login(self.teacher)
        response = self.client.post(reverse("accounts:invite"), {
            "email": "novo-aluno@example.test", "role": User.Role.STUDENT, "classroom": self.classroom.pk,
        })
        self.assertRedirects(response, reverse("accounts:dashboard"))
        invitation = Invitation.objects.get(email="novo-aluno@example.test")
        self.assertEqual(invitation.classroom_id, self.classroom.pk)
        self.assertEqual(invitation.invited_by_id, self.teacher.pk)
        self.assertEqual(len(mail.outbox), 1)

    def test_activation_creates_enrollment_from_valid_invitation(self):
        from .utils import create_invitation

        invitation, token = create_invitation(
            email="novo-aluno@example.test", school=self.school, role=User.Role.STUDENT,
            invited_by=self.teacher, classroom=self.classroom,
        )
        response = self.client.post(reverse("accounts:activate", args=[token]), {
            "new_password1": "SenhaNovaRobusta!2026", "new_password2": "SenhaNovaRobusta!2026",
        })
        self.assertRedirects(response, reverse("accounts:dashboard"))
        new_student = User.objects.get(email=invitation.email)
        self.assertTrue(Enrollment.objects.filter(student=new_student, classroom=self.classroom).exists())

    def test_teacher_cannot_open_school_management(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("accounts:school_management")).status_code, 404)

    def test_coordinator_can_manage_school_but_cannot_assign_foreign_records(self):
        foreign_school = School.objects.create(name="Outra escola", slug="outra-escola")
        foreign_classroom = Classroom.objects.create(school=foreign_school, name="Turma externa", academic_year="2026")
        self.client.force_login(self.coordinator)
        page = self.client.get(reverse("accounts:school_management"))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Turma A")
        self.assertNotContains(page, "Turma externa")
        response = self.client.post(reverse("accounts:invite"), {
            "email": "novo-aluno@example.test", "role": User.Role.STUDENT, "classroom": foreign_classroom.pk,
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Invitation.objects.exists())

    def test_temporary_credential_is_shown_once_and_forces_password_change(self):
        self.client.force_login(self.coordinator)
        url = reverse("accounts:temporary_credential", args=[self.student.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        temporary_password = response.context["temporary_password"]
        self.assertTrue(temporary_password)
        self.student.refresh_from_db()
        self.assertTrue(self.student.must_change_password)
        self.assertTrue(self.student.check_password(temporary_password))

        student_client = self.client_class()
        login_response = student_client.post(reverse("accounts:login"), {
            "username": self.student.email, "password": temporary_password,
        })
        self.assertRedirects(login_response, reverse("accounts:password_change"), fetch_redirect_response=False)
        blocked = student_client.get(reverse("accounts:dashboard"))
        self.assertRedirects(blocked, reverse("accounts:password_change"), fetch_redirect_response=False)
        changed = student_client.post(reverse("accounts:password_change"), {
            "old_password": temporary_password,
            "new_password1": "NovaSenhaRobusta!2026",
            "new_password2": "NovaSenhaRobusta!2026",
        })
        self.assertRedirects(changed, reverse("accounts:profile"), fetch_redirect_response=False)
        self.student.refresh_from_db()
        self.assertFalse(self.student.must_change_password)
        self.assertTrue(self.student.check_password("NovaSenhaRobusta!2026"))
        self.assertEqual(student_client.get(reverse("accounts:dashboard")).status_code, 200)


class EvaluationPrivacyTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.school = School.objects.create(name="Escola de Avaliação", slug="escola-avaliacao")
        self.coordinator = User.objects.create_user(
            email="coord-avaliacao@example.test", password="SenhaSegura123!", first_name="Coordenação",
            school=self.school, role=User.Role.COORDINATOR, status=User.Status.ACTIVE, email_verified=True,
        )
        self.teacher = User.objects.create_user(
            email="prof-avaliacao@example.test", password="SenhaSegura123!", first_name="Professora",
            school=self.school, role=User.Role.TEACHER, status=User.Status.ACTIVE, email_verified=True,
        )
        self.student = User.objects.create_user(
            email="estudante-avaliacao@example.test", password="SenhaSegura123!", first_name="Estudante",
            school=self.school, role=User.Role.STUDENT, status=User.Status.ACTIVE, email_verified=True,
        )
        self.classroom = Classroom.objects.create(school=self.school, name="Turma de Teste", academic_year=str(self.today.year))
        self.subject = Subject.objects.create(school=self.school, name="Linguagens")
        self.assignment = TeachingAssignment.objects.create(
            teacher=self.teacher, classroom=self.classroom, subject=self.subject, created_by=self.coordinator,
        )
        Enrollment.objects.create(student=self.student, classroom=self.classroom, created_by=self.coordinator)
        self.period = EvaluationPeriod.objects.create(
            school=self.school, name="Ciclo sintético", starts_on=self.today, ends_on=self.today + timezone.timedelta(days=7), created_by=self.coordinator,
        )
        self.evaluation = TeacherEvaluation.objects.create(teaching_assignment=self.assignment, period=self.period)
        ensure_default_questions()
        self.questions = list(EvaluationQuestion.objects.filter(is_active=True))

    def response_payload(self, value="4"):
        return {**{question.key: value for question in self.questions}, "comment": "Comentário sintético sem identificação."}

    def add_anonymous_sheet(self, score=4):
        sheet = AnonymousAnswerSheet.objects.create(evaluation=self.evaluation)
        AnonymousAnswer.objects.bulk_create([
            AnonymousAnswer(sheet=sheet, question=question, score=score)
            for question in self.questions
        ])
        return sheet

    def test_student_can_submit_once_without_linking_answers_to_identity(self):
        self.client.force_login(self.student)
        page = self.client.get(reverse("accounts:student_evaluation", args=[self.evaluation.pk]))
        self.assertEqual(page.status_code, 200)
        submitted = self.client.post(reverse("accounts:student_evaluation", args=[self.evaluation.pk]), self.response_payload())
        self.assertRedirects(submitted, reverse("accounts:dashboard"))
        self.assertEqual(EvaluationParticipation.objects.filter(student=self.student, evaluation=self.evaluation).count(), 1)
        self.assertEqual(AnonymousAnswerSheet.objects.filter(evaluation=self.evaluation).count(), 1)
        sheet = AnonymousAnswerSheet.objects.get(evaluation=self.evaluation)
        self.assertEqual(sheet.answers.count(), len(self.questions))
        self.assertNotIn("student", {field.name for field in AnonymousAnswerSheet._meta.fields})
        self.assertNotIn("participation", {field.name for field in AnonymousAnswerSheet._meta.fields})
        self.assertNotIn("student", {field.name for field in AnonymousComment._meta.fields})
        self.assertNotIn("student", {field.name for field in AnonymousAnswer._meta.fields})
        repeated = self.client.get(reverse("accounts:student_evaluation", args=[self.evaluation.pk]))
        self.assertRedirects(repeated, reverse("accounts:dashboard"))
        self.assertEqual(AnonymousAnswerSheet.objects.filter(evaluation=self.evaluation).count(), 1)

    def test_student_outside_class_cannot_view_or_submit_evaluation(self):
        outsider = User.objects.create_user(
            email="sem-matricula@example.test", password="SenhaSegura123!", first_name="Sem matrícula",
            school=self.school, role=User.Role.STUDENT, status=User.Status.ACTIVE, email_verified=True,
        )
        self.client.force_login(outsider)
        url = reverse("accounts:student_evaluation", args=[self.evaluation.pk])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, self.response_payload()).status_code, 404)
        self.assertEqual(AnonymousAnswerSheet.objects.count(), 0)

    def test_coordinator_can_open_period_only_for_own_school_assignments(self):
        other_school = School.objects.create(name="Outra escola", slug="outra-avaliacao")
        other_class = Classroom.objects.create(school=other_school, name="Externa", academic_year=str(self.today.year))
        other_subject = Subject.objects.create(school=other_school, name="Música")
        other_teacher = User.objects.create_user(
            email="outro-prof@example.test", password="SenhaSegura123!", first_name="Outro",
            school=other_school, role=User.Role.TEACHER, status=User.Status.ACTIVE, email_verified=True,
        )
        foreign_assignment = TeachingAssignment.objects.create(teacher=other_teacher, classroom=other_class, subject=other_subject)
        self.client.force_login(self.coordinator)
        page = self.client.get(reverse("accounts:evaluation_period_create"))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Dados e período")
        self.assertNotContains(page, "Externa")
        response = self.client.post(reverse("accounts:evaluation_period_create"), {
            "name": "Novo ciclo", "starts_on": self.today.isoformat(),
            "ends_on": (self.today + timezone.timedelta(days=5)).isoformat(),
            "questionnaire_instructions": "Responda com tranquilidade.",
        })
        created = EvaluationPeriod.objects.get(name="Novo ciclo")
        self.assertRedirects(
            response,
            reverse("accounts:cycle_wizard", args=[created.pk, "questionario"]),
        )
        self.assertFalse(created.is_published)
        participants = self.client.get(reverse("accounts:cycle_wizard", args=[created.pk, "vinculos"]))
        self.assertContains(participants, "Turma de Teste")
        self.assertNotContains(participants, "Externa")
        self.assertFalse(
            TeacherEvaluation.objects.filter(period=created, teaching_assignment=foreign_assignment).exists()
        )

    def test_cycle_wizard_configures_questionnaire_and_participants_before_activation(self):
        self.client.force_login(self.coordinator)
        response = self.client.post(reverse("accounts:evaluation_period_create"), {
            "name": "Período válido", "starts_on": self.today.isoformat(),
            "ends_on": (self.today + timezone.timedelta(days=5)).isoformat(),
            "questionnaire_instructions": "Responda com tranquilidade.",
        })
        created_period = EvaluationPeriod.objects.get(name="Período válido")
        self.assertRedirects(
            response,
            reverse("accounts:cycle_wizard", args=[created_period.pk, "questionario"]),
        )
        self.assertEqual(created_period.question_selection.count(), len(self.questions))
        self.assertEqual(created_period.teacher_evaluations.count(), 0)

        questionnaire = self.client.post(
            reverse("accounts:cycle_wizard", args=[created_period.pk, "questionario"]),
            {"questions": [question.pk for question in self.questions]},
        )
        self.assertRedirects(
            questionnaire,
            reverse("accounts:cycle_wizard", args=[created_period.pk, "vinculos"]),
        )
        self.assertEqual(created_period.question_selection.count(), len(self.questions))

        participants = self.client.post(
            reverse("accounts:cycle_wizard", args=[created_period.pk, "vinculos"]),
            {"action": "add_manual", "assignments": [self.assignment.pk], "continue": "1"},
        )
        self.assertRedirects(
            participants,
            reverse("accounts:cycle_wizard", args=[created_period.pk, "revisao"]),
        )
        self.assertEqual(created_period.teacher_evaluations.count(), 1)
        self.assertEqual(EvaluationQuestion.objects.filter(is_active=True).count(), 5)

        activated = self.client.post(
            reverse("accounts:cycle_wizard", args=[created_period.pk, "revisao"]),
            {"action": "activate"},
        )
        self.assertRedirects(activated, reverse("accounts:cycle_detail", args=[created_period.pk]))
        created_period.refresh_from_db()
        self.assertTrue(created_period.is_published)

    def test_cycle_cannot_be_activated_without_valid_questionnaire(self):
        self.client.force_login(self.coordinator)
        response = self.client.post(reverse("accounts:evaluation_period_create"), {
            "name": "Ciclo incompleto", "starts_on": self.today.isoformat(),
            "ends_on": (self.today + timezone.timedelta(days=5)).isoformat(),
        })
        period = EvaluationPeriod.objects.get(name="Ciclo incompleto")
        self.assertRedirects(
            response,
            reverse("accounts:cycle_wizard", args=[period.pk, "questionario"]),
        )
        invalid = self.client.post(
            reverse("accounts:cycle_wizard", args=[period.pk, "questionario"]),
            {"questions": [self.questions[0].pk]},
        )
        self.assertEqual(invalid.status_code, 200)
        self.assertContains(invalid, "ao menos três perguntas")
        period.refresh_from_db()
        self.assertFalse(period.is_published)

    def test_results_and_comments_are_hidden_until_five_responses(self):
        comment = AnonymousComment.objects.create(evaluation=self.evaluation, text="Comentário único confidencial.")
        self.client.force_login(self.coordinator)
        results_url = reverse("accounts:evaluation_results", args=[self.evaluation.pk])
        self.add_anonymous_sheet()
        response = self.client.get(results_url)
        self.assertContains(response, "mínimo de cinco respostas")
        self.assertNotContains(response, "Comentário único confidencial")
        self.assertNotContains(response, "4.0")
        moderate_url = reverse("accounts:moderate_comment", args=[comment.pk])
        self.assertEqual(self.client.post(moderate_url, {"status": AnonymousComment.Status.APPROVED}).status_code, 404)

        for _ in range(4):
            self.add_anonymous_sheet()
        released = self.client.get(results_url)
        self.assertContains(released, "Comentário único confidencial")
        self.assertContains(released, "4,0")
        moderated = self.client.post(moderate_url, {"status": AnonymousComment.Status.APPROVED})
        self.assertRedirects(moderated, results_url)
        comment.refresh_from_db()
        self.assertEqual(comment.status, AnonymousComment.Status.APPROVED)

    def test_moderation_shows_one_comment_per_page_without_inner_scroll(self):
        for _ in range(5):
            self.add_anonymous_sheet()
        for index in range(3):
            AnonymousComment.objects.create(
                evaluation=self.evaluation, text=f"Comentário pendente {index}"
            )
        self.client.force_login(self.coordinator)
        first_page = self.client.get(reverse("accounts:moderation"))
        self.assertEqual(first_page.status_code, 200)
        self.assertEqual(first_page.context["page_obj"].paginator.num_pages, 3)
        self.assertEqual(len(first_page.context["comments"]), 1)
        self.assertContains(first_page, "data-moderation-panel")
        self.assertContains(first_page, "data-moderation-form")
        self.assertContains(first_page, "data-toast-stack")
        self.assertContains(first_page, "Comentário 1 de 3")
        self.assertNotContains(first_page, "moderation-scroll")
        second_page = self.client.get(reverse("accounts:moderation"), {"pagina": 2})
        self.assertEqual(len(second_page.context["comments"]), 1)
        partial = self.client.get(
            reverse("accounts:moderation"), {"pagina": 2}, HTTP_X_REQUESTED_WITH="XMLHttpRequest"
        )
        self.assertNotContains(partial, "<html")
        self.assertContains(partial, "data-comment-card")
        self.assertContains(partial, "Comentário 2 de 3")

    def test_moderation_approves_without_reload_and_returns_next_comment(self):
        for _ in range(5):
            self.add_anonymous_sheet()
        for index in range(2):
            AnonymousComment.objects.create(
                evaluation=self.evaluation, text=f"Comentário pendente {index}"
            )
        self.client.force_login(self.coordinator)
        page = self.client.get(reverse("accounts:moderation"))
        current = page.context["comments"][0]
        approved = self.client.post(
            reverse("accounts:moderate_comment", args=[current.pk]),
            {"status": AnonymousComment.Status.APPROVED},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(approved.status_code, 200)
        payload = approved.json()
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["remove"], str(current.pk))
        self.assertEqual(payload["remaining"], 1)
        self.assertEqual(payload["url"], reverse("accounts:moderation") + "?pagina=1")
        self.assertIn("data-comment-card", payload["html"])
        self.assertIn("Comentário 1 de 1", payload["html"])
        self.assertNotIn(str(current.pk), payload["html"])
        current.refresh_from_db()
        self.assertEqual(current.status, AnonymousComment.Status.APPROVED)

    def test_moderation_hides_without_email_and_closes_the_queue(self):
        for _ in range(5):
            self.add_anonymous_sheet()
        comment = AnonymousComment.objects.create(
            evaluation=self.evaluation, text="Comentário para ocultar."
        )
        self.client.force_login(self.coordinator)
        hidden = self.client.post(
            reverse("accounts:moderate_comment", args=[comment.pk]),
            {"status": AnonymousComment.Status.HIDDEN},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        payload = hidden.json()
        self.assertEqual(payload["message"], "Comentário ocultado.")
        self.assertEqual(payload["remaining"], 0)
        self.assertIn("Nenhum comentário aguardando revisão", payload["html"])
        comment.refresh_from_db()
        self.assertEqual(comment.status, AnonymousComment.Status.HIDDEN)
        from .models import EmailDelivery

        self.assertFalse(EmailDelivery.objects.filter(kind="comment_published").exists())

    def test_csv_and_pdf_exports_contain_only_aggregates(self):
        for _ in range(5):
            self.add_anonymous_sheet(score=4)
        self.client.force_login(self.coordinator)
        csv_response = self.client.get(reverse("accounts:evaluation_csv", args=[self.evaluation.pk]))
        self.assertEqual(csv_response.status_code, 200)
        csv_text = csv_response.content.decode("utf-8-sig")
        self.assertIn("Respostas consideradas", csv_text)
        self.assertIn("4.00", csv_text)
        self.assertNotIn(self.student.email, csv_text)
        self.assertNotIn(self.student.get_full_name(), csv_text)

        pdf_response = self.client.get(reverse("accounts:evaluation_pdf", args=[self.evaluation.pk]))
        self.assertEqual(pdf_response.status_code, 200)
        self.assertEqual(pdf_response["Content-Type"], "application/pdf")
        self.assertTrue(pdf_response.content.startswith(b"%PDF-1.4"))
        self.assertTrue(pdf_response.content.endswith(b"%%EOF\n"))
        self.assertNotIn(self.student.email.encode(), pdf_response.content)
        self.assertNotIn(self.student.get_full_name().encode(), pdf_response.content)

    def test_exports_are_unavailable_below_threshold_and_outside_permissions(self):
        csv_url = reverse("accounts:evaluation_csv", args=[self.evaluation.pk])
        pdf_url = reverse("accounts:evaluation_pdf", args=[self.evaluation.pk])
        self.client.force_login(self.coordinator)
        self.assertEqual(self.client.get(csv_url).status_code, 404)
        self.assertEqual(self.client.get(pdf_url).status_code, 404)
        for _ in range(5):
            self.add_anonymous_sheet()
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(csv_url).status_code, 404)
        self.assertEqual(self.client.get(pdf_url).status_code, 404)

    def test_teacher_cannot_see_another_teachers_results_and_student_cannot_see_details(self):
        other_teacher = User.objects.create_user(
            email="outro-docente@example.test", password="SenhaSegura123!", first_name="Outro docente",
            school=self.school, role=User.Role.TEACHER, status=User.Status.ACTIVE, email_verified=True,
        )
        self.client.force_login(other_teacher)
        self.assertEqual(self.client.get(reverse("accounts:evaluation_results", args=[self.evaluation.pk])).status_code, 404)
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("accounts:evaluation_results", args=[self.evaluation.pk])).status_code, 404)

    def test_coordinator_rating_is_anonymous_limited_to_ninety_days_and_aggregated(self):
        self.client.force_login(self.student)
        page = self.client.get(reverse("accounts:coordinator_rating"))
        self.assertEqual(page.status_code, 200)
        invalid = self.client.post(reverse("accounts:coordinator_rating"), {"score": "6"})
        self.assertEqual(invalid.status_code, 200)
        self.assertEqual(CoordinatorRating.objects.count(), 0)
        submitted = self.client.post(reverse("accounts:coordinator_rating"), {"score": "5"})
        self.assertRedirects(submitted, reverse("accounts:dashboard"))
        rating = CoordinatorRating.objects.get()
        control = CoordinatorEvaluationControl.objects.get(student=self.student, school=self.school)
        self.assertEqual(rating.score, 5)
        self.assertEqual(rating.month, self.today.replace(day=1))
        self.assertGreaterEqual(control.next_available_at, timezone.now() + timezone.timedelta(days=89))
        self.assertNotIn("student", {field.name for field in CoordinatorRating._meta.fields})
        self.assertNotIn("created_at", {field.name for field in CoordinatorRating._meta.fields})
        limited = self.client.post(reverse("accounts:coordinator_rating"), {"score": "3"})
        self.assertEqual(limited.status_code, 200)
        self.assertEqual(CoordinatorRating.objects.count(), 1)

    def test_coordinator_rating_suppresses_small_aggregates_and_releases_at_five(self):
        CoordinatorRating.objects.bulk_create([
            CoordinatorRating(school=self.school, score=score, month=self.today.replace(day=1))
            for score in (1, 2, 3, 4)
        ])
        self.client.force_login(self.student)
        hidden = self.client.get(reverse("accounts:coordinator_rating"))
        self.assertContains(hidden, "Ainda não há respostas suficientes")
        self.assertNotContains(hidden, "2,50")
        CoordinatorRating.objects.create(school=self.school, score=5, month=self.today.replace(day=1))
        released = self.client.get(reverse("accounts:coordinator_rating"))
        self.assertContains(released, "3,0")
        self.assertContains(released, "5 respostas")


class ProductionEmailSettingsTests(SimpleTestCase):
    def import_production_settings(self, email_backend):
        env = os.environ.copy()
        env.update(
            {
                "DJANGO_SETTINGS_MODULE": "config.settings.production",
                "DJANGO_SECRET_KEY": "synthetic-settings-secret",
                "DATABASE_URL": "postgresql://synthetic:synthetic@localhost:5432/trilha_test",
                "ALLOWED_HOSTS": "trilhaatual.onrender.com",
                "CSRF_TRUSTED_ORIGINS": "https://trilhaatual.onrender.com",
                "EMAIL_BACKEND": email_backend,
                "BREVO_API_KEY": "synthetic-brevo-key",
                "DEFAULT_FROM_EMAIL": "TRILHA <no-reply@example.com>",
                "PUBLIC_BASE_URL": "https://trilhaatual.onrender.com",
                "PYTHONIOENCODING": "utf-8",
            }
        )
        return subprocess.run(
            [sys.executable, "-c", "import config.settings.production"],
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )

    def test_production_accepts_brevo_backend(self):
        result = self.import_production_settings(
            "accounts.email_backend.BrevoEmailBackend"
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_production_rejects_smtp_backend(self):
        result = self.import_production_settings(
            "django.core.mail.backends.smtp.EmailBackend"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(
            "EMAIL_BACKEND na produção deve ser accounts.email_backend.BrevoEmailBackend.",
            result.stderr,
        )


class _FakeResponse:
    def __init__(self, status=201):
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _message(**overrides):
    message = EmailMultiAlternatives(
        subject="Convite sintético",
        body="Olá, texto simples.",
        from_email="TRILHA <no-reply@trilha.example>",
        to=["pessoa@example.com"],
        cc=["coord@example.com"],
    )
    message.attach_alternative("<p>Olá, HTML.</p>", "text/html")
    message.extra_headers["X-Trilha-Email-Type"] = "invitation"
    for key, value in overrides.items():
        setattr(message, key, value)
    return message


@override_settings(
    EMAIL_BACKEND="accounts.email_backend.BrevoEmailBackend",
    BREVO_API_KEY="synthetic-api-key",
    BREVO_API_URL="https://api.brevo.example/v3/smtp/email",
    EMAIL_TIMEOUT=7,
)
class BrevoEmailBackendTests(TestCase):
    def test_payload_uses_brevo_api_without_exposing_secrets_in_body(self):
        captured = {}

        def fake_urlopen(http_request, timeout=None):
            captured["url"] = http_request.full_url
            captured["timeout"] = timeout
            captured["headers"] = dict(http_request.headers)
            captured["payload"] = json.loads(http_request.data.decode("utf-8"))
            return _FakeResponse()

        with patch("accounts.email_backend.request.urlopen", side_effect=fake_urlopen):
            sent = BrevoEmailBackend().send_messages([_message()])

        self.assertEqual(sent, 1)
        self.assertEqual(captured["url"], "https://api.brevo.example/v3/smtp/email")
        self.assertEqual(captured["timeout"], 7)
        self.assertEqual(captured["headers"]["Api-key"], "synthetic-api-key")
        payload = captured["payload"]
        self.assertEqual(payload["sender"], {"email": "no-reply@trilha.example", "name": "TRILHA"})
        self.assertEqual(payload["to"], [{"email": "pessoa@example.com"}])
        self.assertEqual(payload["cc"], [{"email": "coord@example.com"}])
        self.assertEqual(payload["textContent"], "Olá, texto simples.")
        self.assertEqual(payload["htmlContent"], "<p>Olá, HTML.</p>")
        self.assertEqual(payload["headers"], {"X-Trilha-Email-Type": "invitation"})
        self.assertNotIn("synthetic-api-key", json.dumps(payload))

    def test_missing_api_key_fails_without_network_call(self):
        with override_settings(BREVO_API_KEY=""):
            with patch("accounts.email_backend.request.urlopen") as urlopen:
                with self.assertRaises(ValueError):
                    BrevoEmailBackend().send_messages([_message()])
                urlopen.assert_not_called()

    def test_missing_api_key_returns_zero_when_fail_silently(self):
        with override_settings(BREVO_API_KEY=""):
            backend = BrevoEmailBackend(fail_silently=True)
            self.assertEqual(backend.send_messages([_message()]), 0)

    def test_http_error_is_not_masked(self):
        http_error = error.HTTPError("https://api.brevo.example", 400, "Bad Request", {}, None)
        with patch("accounts.email_backend.request.urlopen", side_effect=http_error):
            with self.assertRaises(error.HTTPError):
                BrevoEmailBackend().send_messages([_message()])

    def test_logs_technical_fields_only(self):
        with patch("accounts.email_backend.request.urlopen", return_value=_FakeResponse()):
            with self.assertLogs("accounts.email", level="INFO") as logs:
                BrevoEmailBackend().send_messages([_message()])

        output = "\n".join(logs.output)
        self.assertIn("type=invitation", output)
        self.assertIn("result=success", output)
        self.assertNotIn("pessoa@example.com", output)
        self.assertNotIn("synthetic-api-key", output)


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    PUBLIC_BASE_URL="https://trilha.example",
)
class CommunicationFlowTests(TestCase):
    def setUp(self):
        from .models import Classroom, Enrollment, School, Subject, TeachingAssignment, User

        self.school = School.objects.create(name="Escola de Comunicação", slug="escola-comunicacao")
        self.coordinator = User.objects.create_user(
            email="coord-comunicacao@example.test", password="SenhaSegura123!", first_name="Coordenação",
            school=self.school, role=User.Role.COORDINATOR, status=User.Status.ACTIVE, email_verified=True,
        )
        self.teacher = User.objects.create_user(
            email="docente-comunicacao@example.test", password="SenhaSegura123!", first_name="Docente",
            school=self.school, role=User.Role.TEACHER, status=User.Status.ACTIVE, email_verified=True,
        )
        self.other_teacher = User.objects.create_user(
            email="outro-docente-comunicacao@example.test", password="SenhaSegura123!", first_name="Outro docente",
            school=self.school, role=User.Role.TEACHER, status=User.Status.ACTIVE, email_verified=True,
        )
        self.student = User.objects.create_user(
            email="estudante-comunicacao@example.test", password="SenhaSegura123!", first_name="Estudante",
            school=self.school, role=User.Role.STUDENT, status=User.Status.ACTIVE, email_verified=True,
        )
        self.other_student = User.objects.create_user(
            email="outro-estudante-comunicacao@example.test", password="SenhaSegura123!", first_name="Outro estudante",
            school=self.school, role=User.Role.STUDENT, status=User.Status.ACTIVE, email_verified=True,
        )
        self.classroom = Classroom.objects.create(school=self.school, name="Turma Avisos A", academic_year="2026")
        self.other_classroom = Classroom.objects.create(school=self.school, name="Turma Avisos B", academic_year="2026")
        self.subject = Subject.objects.create(school=self.school, name="Projeto")
        TeachingAssignment.objects.create(
            teacher=self.teacher, classroom=self.classroom, subject=self.subject, created_by=self.coordinator,
        )
        Enrollment.objects.create(student=self.student, classroom=self.classroom, created_by=self.coordinator)
        Enrollment.objects.create(student=self.other_student, classroom=self.other_classroom, created_by=self.coordinator)

    def test_feedback_is_private_and_both_participants_can_reply(self):
        from .models import EmailDelivery, FeedbackMessage, FeedbackThread

        self.client.force_login(self.coordinator)
        response = self.client.post(reverse("accounts:feedback_start"), {
            "teacher": self.teacher.pk,
            "title": "Devolutiva sintética",
            "text": "Mensagem privada sintética para a conversa.",
        })
        thread = FeedbackThread.objects.get()
        self.assertRedirects(response, reverse("accounts:feedback_detail", args=[thread.pk]))
        self.assertEqual(FeedbackMessage.objects.filter(thread=thread).count(), 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertNotIn("Mensagem privada sintética", mail.outbox[0].body)
        self.assertIn("https://trilha.example/conta/devolutivas/", mail.outbox[0].body)
        self.assertEqual(EmailDelivery.objects.filter(sent_at__isnull=False).count(), 1)

        teacher_client = self.client_class()
        teacher_client.force_login(self.teacher)
        self.assertEqual(teacher_client.get(reverse("accounts:feedback_detail", args=[thread.pk])).status_code, 200)
        reply = teacher_client.post(reverse("accounts:feedback_detail", args=[thread.pk]), {
            "text": "Resposta sintética do professor.",
        })
        self.assertRedirects(reply, reverse("accounts:feedback_detail", args=[thread.pk]))
        self.assertEqual(FeedbackMessage.objects.filter(thread=thread).count(), 2)
        self.assertEqual(len(mail.outbox), 2)

        outsider_client = self.client_class()
        outsider_client.force_login(self.other_teacher)
        self.assertEqual(outsider_client.get(reverse("accounts:feedback_detail", args=[thread.pk])).status_code, 404)
        self.assertNotContains(outsider_client.get(reverse("accounts:feedback_list")), "Devolutiva sintética")

        student_client = self.client_class()
        student_client.force_login(self.student)
        self.assertEqual(student_client.get(reverse("accounts:feedback_list")).status_code, 404)

    def test_announcement_is_limited_to_selected_class_and_read_is_idempotent(self):
        from .models import Announcement, AnnouncementRead, EmailDelivery

        self.client.force_login(self.coordinator)
        response = self.client.post(reverse("accounts:announcement_manage"), {
            "title": "Aviso sintético de turma",
            "body": "Conteúdo demonstrativo, sem dados pessoais.",
            "scope": Announcement.Scope.CLASSROOMS,
            "classrooms": [self.classroom.pk],
        })
        self.assertRedirects(response, reverse("accounts:announcement_manage"))
        announcement = Announcement.objects.get()
        self.assertEqual(list(announcement.classrooms.all()), [self.classroom])
        self.assertEqual(len(mail.outbox), 1)
        self.assertNotIn("Conteúdo demonstrativo", mail.outbox[0].body)
        self.assertEqual(EmailDelivery.objects.filter(target_type="announcement", sent_at__isnull=False).count(), 1)

        student_client = self.client_class()
        student_client.force_login(self.student)
        page = student_client.get(reverse("accounts:announcement_list"))
        self.assertContains(page, "Aviso sintético de turma")
        mark_url = reverse("accounts:announcement_read", args=[announcement.pk])
        self.assertEqual(student_client.post(mark_url).status_code, 302)
        self.assertEqual(student_client.post(mark_url).status_code, 302)
        self.assertEqual(AnnouncementRead.objects.filter(announcement=announcement, student=self.student).count(), 1)

        other_client = self.client_class()
        other_client.force_login(self.other_student)
        self.assertNotContains(other_client.get(reverse("accounts:announcement_list")), "Aviso sintético de turma")
        self.assertEqual(other_client.post(mark_url).status_code, 404)

        management_page = self.client.get(reverse("accounts:announcement_manage"))
        self.assertEqual(management_page.status_code, 200)
        self.assertEqual(management_page.context["announcements"][0].read_count, 1)
        teacher_client = self.client_class()
        teacher_client.force_login(self.teacher)
        self.assertEqual(teacher_client.get(reverse("accounts:announcement_manage")).status_code, 404)

    def test_email_notification_is_idempotent_and_contains_no_private_content(self):
        from .email_notifications import send_once
        from .models import EmailDelivery

        first = send_once(
            user=self.teacher,
            kind="test_notification",
            target_type="synthetic_event",
            target_id="event-1",
            subject="Atualização sintética",
            route_name="accounts:feedback_list",
        )
        second = send_once(
            user=self.teacher,
            kind="test_notification",
            target_type="synthetic_event",
            target_id="event-1",
            subject="Atualização sintética",
            route_name="accounts:feedback_list",
        )
        self.assertTrue(first)
        self.assertFalse(second)
        self.assertEqual(len(mail.outbox), 1)
        self.assertNotIn("event-1", mail.outbox[0].body)
        self.assertEqual(EmailDelivery.objects.filter(user=self.teacher, sent_at__isnull=False).count(), 1)


class InternalNavigationAndFeedbackTests(TestCase):
    def setUp(self):
        self.school = School.objects.create(name="Escola de navegação", slug="escola-navegacao")
        self.coordinator = User.objects.create_user(
            email="coord-nav@example.test", password="SenhaSintetica123!", first_name="Coordenação",
            school=self.school, role=User.Role.COORDINATOR, status=User.Status.ACTIVE, email_verified=True,
        )
        self.school.created_by = self.coordinator
        self.school.save(update_fields=["created_by"])
        self.teacher = User.objects.create_user(
            email="docente-nav@example.test", password="SenhaSintetica123!", first_name="Docente",
            school=self.school, role=User.Role.TEACHER, status=User.Status.ACTIVE, email_verified=True,
        )
        self.student = User.objects.create_user(
            email="aluno-nav@example.test", password="SenhaSintetica123!", first_name="Estudante",
            school=self.school, role=User.Role.STUDENT, status=User.Status.ACTIVE, email_verified=True,
        )
        self.classroom = Classroom.objects.create(school=self.school, name="Turma navegação", academic_year=2026)
        self.subject = Subject.objects.create(school=self.school, name="Disciplina navegação")
        self.assignment = TeachingAssignment.objects.create(
            classroom=self.classroom, subject=self.subject, teacher=self.teacher,
        )
        today = timezone.localdate()
        self.period = EvaluationPeriod.objects.create(
            school=self.school, name="Ciclo de navegação",
            starts_on=today, ends_on=today + timezone.timedelta(days=7), created_by=self.coordinator,
        )

    def test_coordinator_pages_render_with_shared_shell(self):
        self.client.force_login(self.coordinator)
        pages = [
            reverse("accounts:users"),
            reverse("accounts:structure"),
            reverse("accounts:cycles"),
            reverse("accounts:cycle_detail", args=[self.period.pk]),
            reverse("accounts:cycle_wizard", args=[self.period.pk, "questionario"]),
            reverse("accounts:results"),
            reverse("accounts:moderation"),
        ]
        for url in pages:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'class="internal-app"')
                self.assertNotContains(response, "ir ao painel interno")

    def test_restricted_pages_are_hidden_from_other_roles(self):
        pages = [
            reverse("accounts:users"),
            reverse("accounts:structure"),
            reverse("accounts:cycles"),
            reverse("accounts:results"),
            reverse("accounts:moderation"),
        ]
        for user in (self.teacher, self.student):
            client = self.client_class()
            client.force_login(user)
            for url in pages:
                with self.subTest(role=user.role, url=url):
                    self.assertEqual(client.get(url).status_code, 404)

    def test_login_and_logout_use_standard_messages(self):
        login = self.client.post(reverse("accounts:login"), {
            "username": self.coordinator.email, "password": "SenhaSintetica123!",
        }, follow=True)
        self.assertContains(login, "Bem-vindo de volta, Coordenação.")

        logout = self.client.post(reverse("accounts:logout"), follow=True)
        self.assertRedirects(logout, reverse("accounts:login"))
        self.assertContains(logout, "Você saiu da sua conta com segurança.")

    @override_settings(DEBUG=False)
    def test_error_pages_keep_trilha_identity(self):
        not_found = self.client.get("/endereco-inexistente/")
        self.assertEqual(not_found.status_code, 404)
        self.assertContains(not_found, "error-shell", status_code=404)
        self.assertContains(not_found, "Página não encontrada", status_code=404)

        csrf_client = self.client_class(enforce_csrf_checks=True)
        csrf_client.force_login(self.coordinator)
        forbidden = csrf_client.post(reverse("accounts:logout"))
        self.assertEqual(forbidden.status_code, 403)
        self.assertContains(forbidden, "Este trecho pede outra permissão.", status_code=403)

    @override_settings(DEBUG=False)
    def test_server_error_page_keeps_trilha_identity(self):
        from django.test import RequestFactory
        from django.views.defaults import server_error

        response = server_error(RequestFactory().get("/"))
        self.assertEqual(response.status_code, 500)
        self.assertIn("TRILHA", response.content.decode())
        self.assertIn("error-shell", response.content.decode())

    def test_not_found_page_keeps_trilha_identity_with_debug_on(self):
        not_found = self.client.get("/endereco-inexistente/")
        self.assertEqual(not_found.status_code, 404)
        self.assertContains(not_found, "error-shell", status_code=404)
        self.assertContains(not_found, "Página não encontrada", status_code=404)
        self.assertNotContains(not_found, "Page not found", status_code=404)

class AdministrationAndCrudTests(TestCase):
    def setUp(self):
        from datetime import timedelta

        self.today = timezone.localdate()
        self.school = School.objects.create(
            name="Escola de Gestão", slug="escola-gestao", is_active=True,
            approval_status=School.ApprovalStatus.APPROVED,
        )
        self.coordinator = User.objects.create_user(
            email="coord-gestao@example.test", password="SenhaSegura123!", first_name="Coordenação",
            school=self.school, role=User.Role.COORDINATOR, status=User.Status.ACTIVE, email_verified=True,
        )
        self.school.created_by = self.coordinator
        self.school.save(update_fields=["created_by"])
        self.teacher = User.objects.create_user(
            email="docente-gestao@example.test", password="SenhaSegura123!", first_name="Docente",
            school=self.school, role=User.Role.TEACHER, status=User.Status.ACTIVE, email_verified=True,
        )
        self.student = User.objects.create_user(
            email="aluno-gestao@example.test", password="SenhaSegura123!", first_name="Estudante",
            school=self.school, role=User.Role.STUDENT, status=User.Status.ACTIVE, email_verified=True,
        )
        self.classroom = Classroom.objects.create(school=self.school, name="Turma Gestão", academic_year="2026")
        self.subject = Subject.objects.create(school=self.school, name="Matemática")
        self.assignment = TeachingAssignment.objects.create(
            teacher=self.teacher, classroom=self.classroom, subject=self.subject, created_by=self.coordinator,
        )
        Enrollment.objects.create(student=self.student, classroom=self.classroom, created_by=self.coordinator)
        self.period = EvaluationPeriod.objects.create(
            school=self.school, name="Ciclo de gestão", starts_on=self.today,
            ends_on=self.today + timedelta(days=7), created_by=self.coordinator,
        )
        self.evaluation = TeacherEvaluation.objects.create(teaching_assignment=self.assignment, period=self.period)
        self.admin = User.objects.create_superuser(
            email="admin@example.test", password="SenhaSegura123!", first_name="Administração",
        )

    def test_admin_approves_rejects_and_toggles_school_access(self):
        pending_school = School.objects.create(
            name="Escola Pendente", slug="escola-pendente", is_active=False,
            approval_status=School.ApprovalStatus.PENDING,
        )
        pending_coord = User.objects.create_user(
            email="pendente@example.test", password="SenhaSegura123!", first_name="Pendente",
            school=pending_school, role=User.Role.COORDINATOR, status=User.Status.PENDING, email_verified=False,
        )
        pending_school.created_by = pending_coord
        pending_school.save(update_fields=["created_by"])
        self.client.force_login(self.admin)
        dashboard = self.client.get(reverse("accounts:admin_dashboard"))
        self.assertEqual(dashboard.status_code, 200)
        self.assertContains(dashboard, "data-help-popover")
        self.assertContains(dashboard, "Como ler este painel")
        self.assertNotContains(dashboard, "Escola Pendente")
        self.assertNotContains(dashboard, "Cadastros pendentes")
        self.assertNotContains(dashboard, reverse("accounts:admin_school_demo", args=[pending_school.pk]))
        registrations = self.client.get(reverse("accounts:admin_registrations"))
        self.assertContains(registrations, "Escola Pendente")
        self.assertContains(registrations, "Cadastros pendentes")

        approved = self.client.post(reverse("accounts:admin_school_approve", args=[pending_school.pk]))
        self.assertRedirects(approved, reverse("accounts:admin_registrations"))
        pending_school.refresh_from_db()
        pending_coord.refresh_from_db()
        self.assertEqual(pending_school.approval_status, School.ApprovalStatus.APPROVED)
        self.assertTrue(pending_school.is_active)
        self.assertEqual(pending_school.approved_by_id, self.admin.pk)
        self.assertEqual(pending_coord.status, User.Status.ACTIVE)
        self.assertFalse(pending_coord.email_verified)
        self.assertFalse(pending_coord.can_authenticate())
        self.assertEqual(len(mail.outbox), 1)
        approval_email = mail.outbox[0]
        self.assertIn("foi aprovada", approval_email.body)
        self.assertIn("Confirme seu email", approval_email.body)
        self.assertEqual(approval_email.alternatives[0][1], "text/html")
        self.assertIn("#216B58", approval_email.alternatives[0][0])
        self.assertIn("Confirmar meu email", approval_email.alternatives[0][0])
        self.assertEqual(approval_email.extra_headers["X-Trilha-Email-Type"], "school-approval-confirmation")

        coordinator_client = self.client_class()
        login = coordinator_client.post(reverse("accounts:login"), {
            "username": pending_coord.email, "password": "SenhaSegura123!",
        }, follow=True)
        self.assertContains(login, "Enviamos um email para confirmar seu endereço")
        self.assertNotIn("_auth_user_id", coordinator_client.session)
        confirmation_path = next(line for line in approval_email.body.splitlines() if "/confirmar-email-escola/" in line)
        confirmation_url = confirmation_path.replace("https://testserver", "")
        self.assertEqual(coordinator_client.get(confirmation_url).status_code, 200)
        self.assertFalse(User.objects.get(pk=pending_coord.pk).email_verified)
        self.assertEqual(coordinator_client.post(confirmation_url).status_code, 200)
        pending_coord.refresh_from_db()
        self.assertTrue(pending_coord.email_verified)
        logged_in = coordinator_client.post(reverse("accounts:login"), {
            "username": pending_coord.email, "password": "SenhaSegura123!",
        })
        self.assertRedirects(logged_in, reverse("accounts:dashboard"))
        self.assertEqual(coordinator_client.post(confirmation_url).status_code, 410)

        disabled = self.client.post(reverse("accounts:admin_school_toggle", args=[pending_school.pk]))
        self.assertRedirects(disabled, reverse("accounts:admin_school_detail", args=[pending_school.pk]))
        pending_school.refresh_from_db()
        self.assertFalse(pending_school.is_active)
        self.assertRedirects(
            coordinator_client.get(reverse("accounts:dashboard")),
            reverse("accounts:login"),
            fetch_redirect_response=False,
        )

        rejected_school = School.objects.create(
            name="Escola Recusada", slug="escola-recusada", is_active=False,
            approval_status=School.ApprovalStatus.PENDING,
        )
        rejected_coord = User.objects.create_user(
            email="recusada@example.test", password="SenhaSegura123!", first_name="Recusada",
            school=rejected_school, role=User.Role.COORDINATOR, status=User.Status.PENDING, email_verified=False,
        )
        rejected = self.client.post(reverse("accounts:admin_school_reject", args=[rejected_school.pk]), {"review_note": "Cadastro incompleto."})
        self.assertRedirects(rejected, reverse("accounts:admin_registrations"))
        rejected_school.refresh_from_db()
        rejected_coord.refresh_from_db()
        self.assertEqual(rejected_school.approval_status, School.ApprovalStatus.REJECTED)
        self.assertEqual(rejected_school.review_note, "Cadastro incompleto.")
        self.assertEqual(rejected_coord.status, User.Status.DISABLED)
        rejection_email = next(
            message for message in mail.outbox if message.to == [rejected_coord.email]
        )
        self.assertIn("não foi aprovado", rejection_email.body)
        self.assertIn("Cadastro incompleto.", rejection_email.body)
        self.assertEqual(rejection_email.extra_headers["X-Trilha-Email-Type"], "school-rejection")
        extra_coord = User.objects.create_user(
            email="outra-coord@example.test", password="SenhaSegura123!", first_name="Coordenação secundária",
            school=self.school, role=User.Role.COORDINATOR, status=User.Status.ACTIVE, email_verified=True,
        )
        self.assertEqual(self.client.get(reverse("accounts:admin_schools")).status_code, 200)
        schools_page = self.client.get(reverse("accounts:admin_schools"))
        self.assertContains(schools_page, self.coordinator.get_full_name())
        self.assertNotContains(schools_page, extra_coord.email)
        detail_page = self.client.get(reverse("accounts:admin_school_detail", args=[self.school.pk]))
        self.assertEqual(detail_page.status_code, 200)
        self.assertNotContains(detail_page, "Coordenação atual")
        self.assertNotContains(detail_page, "Contas da coordenação")
        self.assertContains(detail_page, self.coordinator.email)
        self.assertNotContains(detail_page, extra_coord.email)
        self.assertNotContains(detail_page, "Ciclos recentes")
        self.assertContains(detail_page, 'class="panel-columns school-detail-columns"')
        demo_page = self.client.get(reverse("accounts:admin_school_demo", args=[self.school.pk]))
        self.assertEqual(demo_page.status_code, 200)
        self.assertContains(demo_page, "Coordenação")
        self.assertContains(demo_page, self.coordinator.email)
        self.assertContains(demo_page, extra_coord.email)
        self.assertContains(demo_page, f"/demonstracao/{extra_coord.pk}/entrar/")
        self.assertContains(demo_page, 'class="button button-primary button-compact"')
        self.assertNotContains(demo_page, "Ver contas de todas as escolas")
        self.assertEqual(self.client.get("/conta/administracao/notas/").status_code, 404)
        self.assertEqual(self.client.get("/conta/administracao/demonstracao/").status_code, 404)

    def test_approval_email_failure_keeps_access_blocked_and_can_be_resent(self):
        school = School.objects.create(
            name="Escola sem entrega", slug="escola-sem-entrega", is_active=False,
            approval_status=School.ApprovalStatus.PENDING,
        )
        coordinator = User.objects.create_user(
            email="falha-email@example.test", password="SenhaSegura123!", first_name="Criadora",
            school=school, role=User.Role.COORDINATOR, status=User.Status.PENDING, email_verified=False,
        )
        school.created_by = coordinator
        school.save(update_fields=["created_by"])
        self.client.force_login(self.admin)
        approval_url = reverse("accounts:admin_school_approve", args=[school.pk])
        with patch("accounts.email_notifications.EmailMultiAlternatives.send", side_effect=OSError("provider unavailable")):
            failed = self.client.post(approval_url, follow=True)
        self.assertContains(failed, "não foi possível enviar o email")
        coordinator.refresh_from_db()
        school.refresh_from_db()
        self.assertEqual(school.approval_status, School.ApprovalStatus.APPROVED)
        self.assertEqual(coordinator.status, User.Status.ACTIVE)
        self.assertFalse(coordinator.email_verified)
        self.assertFalse(coordinator.can_authenticate())

        detail = self.client.get(reverse("accounts:admin_school_detail", args=[school.pk]))
        self.assertContains(detail, "Reenviar confirmação")
        with patch("accounts.email_notifications.EmailMultiAlternatives.send", return_value=1) as send:
            resent = self.client.post(approval_url, follow=True)
        self.assertContains(resent, "Enviamos à coordenação criadora")
        self.assertEqual(send.call_count, 1)
        coordinator.refresh_from_db()
        self.assertFalse(coordinator.email_verified)
        self.assertFalse(coordinator.can_authenticate())
        school.refresh_from_db()
        self.assertEqual(school.review_note, "")

    def test_expired_school_email_confirmation_link_is_rejected(self):
        from django.core import signing

        self.coordinator.email_verified = False
        self.coordinator.save(update_fields=["email_verified"])
        with patch("django.core.signing.time.time", return_value=timezone.now().timestamp() - 4 * 24 * 60 * 60):
            token = signing.dumps(
                [self.coordinator.pk, self.coordinator.email],
                salt="trilha.school-email-confirmation",
            )
        response = self.client.get(reverse("accounts:confirm_school_email", args=[token]))
        self.assertEqual(response.status_code, 410)
        self.coordinator.refresh_from_db()
        self.assertFalse(self.coordinator.email_verified)

    def test_demo_mode_behaves_as_a_real_login_and_restores_admin(self):
        self.client.force_login(self.admin)
        started = self.client.post(reverse("accounts:admin_demo_login", args=[self.school.pk, self.coordinator.pk]))
        self.assertRedirects(started, reverse("accounts:dashboard"))
        self.assertEqual(self.client.session.get("trilha_demo_admin_id"), self.admin.pk)
        self.assertEqual(self.client.session.get("trilha_demo_user_id"), self.coordinator.pk)
        dashboard = self.client.get(reverse("accounts:dashboard"))
        self.assertContains(dashboard, "Modo demonstrativo")

        created = self.client.post(reverse("accounts:classroom_create"), {"name": "Turma Demonstrativa", "academic_year": "2027"})
        self.assertRedirects(created, reverse("accounts:structure"))
        self.assertTrue(Classroom.objects.filter(name="Turma Demonstrativa").exists())

        self.assertEqual(self.client.get(reverse("accounts:admin_dashboard")).status_code, 200)
        self.teacher.first_name = ""
        self.teacher.last_name = ""
        self.teacher.save(update_fields=["first_name", "last_name"])
        school_demo = self.client.get(reverse("accounts:admin_school_demo", args=[self.school.pk]))
        self.assertEqual(school_demo.status_code, 200)
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.admin.pk)
        self.assertIsNone(self.client.session.get("trilha_demo_user_id"))
        self.assertTrue(self.client.session.get("trilha_demo_account_selection"))
        self.assertNotContains(school_demo, 'aria-label="Navegação da TRILHA"')
        self.assertContains(school_demo, "Encerrar modo")
        self.assertContains(school_demo, "Acessar")
        self.assertNotContains(school_demo, "Acessar como")
        self.assertContains(school_demo, self.coordinator.email)
        self.assertContains(school_demo, self.teacher.email, count=1)
        self.assertContains(school_demo, 'data-demo-filter="coordinator"')
        self.assertContains(school_demo, 'data-demo-filter="teacher"')
        self.assertContains(school_demo, 'data-demo-filter="student"')
        self.assertContains(school_demo, 'data-demo-search')
        self.assertContains(school_demo, 'data-demo-account')
        self.assertNotContains(school_demo, "Ver contas de todas as escolas")

        foreign_school = School.objects.create(name="Outra escola demo", slug="outra-escola-demo")
        foreign_user = User.objects.create_user(
            email="externo-demo@example.test", password="SenhaSegura123!", first_name="Externo",
            school=foreign_school, role=User.Role.TEACHER, status=User.Status.ACTIVE, email_verified=True,
        )
        self.assertEqual(
            self.client.post(reverse("accounts:admin_demo_login", args=[self.school.pk, foreign_user.pk])).status_code,
            404,
        )

        switched = self.client.post(reverse("accounts:admin_demo_login", args=[self.school.pk, self.student.pk]))
        self.assertRedirects(switched, reverse("accounts:dashboard"))
        self.assertEqual(self.client.session.get("trilha_demo_user_id"), self.student.pk)
        self.assertEqual(self.client.session.get("trilha_demo_admin_id"), self.admin.pk)
        self.assertIsNone(self.client.session.get("trilha_demo_account_selection"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.student.pk)

        exited = self.client.post(reverse("accounts:demo_exit"))
        self.assertRedirects(exited, reverse("accounts:admin_dashboard"))
        self.assertEqual(self.client.session.get("trilha_demo_admin_id"), None)
        self.assertEqual(self.client.get(reverse("accounts:admin_dashboard")).status_code, 200)

    def test_demo_account_selection_can_exit_and_restore_admin_navigation(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("accounts:admin_demo_login", args=[self.school.pk, self.coordinator.pk]))
        selection = self.client.get(reverse("accounts:admin_school_demo", args=[self.school.pk]))
        self.assertNotContains(selection, 'aria-label="Navegação da TRILHA"')

        exited = self.client.post(reverse("accounts:demo_exit"))
        self.assertRedirects(exited, reverse("accounts:admin_dashboard"))
        self.assertIsNone(self.client.session.get("trilha_demo_admin_id"))
        self.assertIsNone(self.client.session.get("trilha_demo_user_id"))
        self.assertIsNone(self.client.session.get("trilha_demo_account_selection"))
        dashboard = self.client.get(reverse("accounts:admin_dashboard"))
        self.assertContains(dashboard, 'aria-label="Navegação da TRILHA"')

    def test_global_demo_directory_is_in_admin_menu_and_banner_switches_across_schools(self):
        directory_url = reverse("accounts:admin_demo_accounts")
        self.client.force_login(self.admin)
        dashboard = self.client.get(reverse("accounts:admin_dashboard"))
        self.assertContains(dashboard, f'href="{directory_url}"')

        other_school = School.objects.create(name="Outra escola demonstrativa", slug="outra-escola-demonstrativa")
        other_teacher = User.objects.create_user(
            email="professor-global@example.test", password="SenhaSegura123!", first_name="Professor Global",
            school=other_school, role=User.Role.TEACHER, status=User.Status.ACTIVE, email_verified=True,
        )
        started = self.client.post(
            reverse("accounts:admin_demo_login", args=[self.school.pk, self.coordinator.pk])
        )
        self.assertRedirects(started, reverse("accounts:dashboard"))
        demo_dashboard = self.client.get(reverse("accounts:dashboard"))
        self.assertContains(demo_dashboard, f'href="{directory_url}"')

        directory = self.client.get(directory_url)
        self.assertEqual(directory.status_code, 200)
        self.assertContains(directory, other_teacher.email)
        self.assertContains(directory, other_school.name)
        self.assertContains(directory, 'data-demo-pagination')
        self.assertContains(directory, 'data-demo-sort')
        self.assertNotContains(directory, 'aria-label="Navegação da TRILHA"')
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.admin.pk)
        self.assertTrue(self.client.session.get("trilha_demo_account_selection"))

        switched = self.client.post(
            reverse("accounts:admin_demo_login", args=[other_school.pk, other_teacher.pk])
        )
        self.assertRedirects(switched, reverse("accounts:dashboard"))
        self.assertEqual(self.client.session.get("trilha_demo_user_id"), other_teacher.pk)
        self.assertEqual(self.client.session.get("trilha_demo_admin_id"), self.admin.pk)
        self.assertIsNone(self.client.session.get("trilha_demo_account_selection"))

    def test_admin_and_school_creator_can_change_own_email(self):
        self.client.force_login(self.admin)
        profile = self.client.get(reverse("accounts:profile"))
        self.assertNotContains(profile, 'name="email"')
        self.assertContains(profile, "Trocar email")
        updated = self.client.post(reverse("accounts:email_change"), {
            "current_password": "SenhaSegura123!", "email": "nova-admin@example.test",
        })
        self.assertRedirects(updated, reverse("accounts:profile"))
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.email, "nova-admin@example.test")

        wrong_password = self.client.post(reverse("accounts:email_change"), {
            "current_password": "senha-incorreta", "email": "outro-admin@example.test",
        })
        self.assertEqual(wrong_password.status_code, 200)
        self.assertContains(wrong_password, "A senha atual não confere")
        duplicate = self.client.post(reverse("accounts:email_change"), {
            "current_password": "SenhaSegura123!", "email": self.coordinator.email,
        })
        self.assertEqual(duplicate.status_code, 200)
        self.assertContains(duplicate, "Já existe uma conta com este email.")
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.email, "nova-admin@example.test")

        # A coordenação que criou a escola troca o próprio email, como o admin.
        self.client.force_login(self.coordinator)
        coordinator_profile = self.client.get(reverse("accounts:profile"))
        self.assertNotContains(coordinator_profile, 'name="email"')
        self.assertContains(coordinator_profile, "Trocar email")
        self.client.post(reverse("accounts:profile"), {
            "first_name": "Coordenação", "last_name": "Silva", "email": "intruso@example.test",
        })
        self.coordinator.refresh_from_db()
        self.assertEqual(self.coordinator.email, "coord-gestao@example.test")
        creator_change = self.client.get(reverse("accounts:email_change"))
        self.assertEqual(creator_change.status_code, 200)
        self.assertContains(creator_change, self.coordinator.email)
        creator_saved = self.client.post(reverse("accounts:email_change"), {
            "current_password": "SenhaSegura123!", "email": "coord-criadora@example.test",
        })
        self.assertRedirects(creator_saved, reverse("accounts:profile"))
        self.coordinator.refresh_from_db()
        self.assertEqual(self.coordinator.email, "coord-criadora@example.test")

        # Coordenação convidada depois continua sem alterar o próprio email.
        invited_coordinator = User.objects.create_user(
            email="coord-convidada@example.test", password="SenhaSegura123!", first_name="Convidada",
            school=self.school, role=User.Role.COORDINATOR, status=User.Status.ACTIVE, email_verified=True,
        )
        self.client.force_login(invited_coordinator)
        self.assertEqual(self.client.get(reverse("accounts:email_change")).status_code, 404)

    def test_school_address_is_editable_only_by_the_creator(self):
        self.client.force_login(self.coordinator)
        page = self.client.get(reverse("accounts:school"))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'name="address_street"')
        self.assertContains(page, 'name="address_postal_code"')
        saved = self.client.post(reverse("accounts:school"), {
            "name": "Escola de Gestão",
            "address_street": "Rua das Escutas",
            "address_number": "120",
            "address_complement": "Sala 2",
            "address_district": "Centro",
            "address_city": "São Paulo",
            "address_state": "sp",
            "address_postal_code": "01310100",
        })
        self.assertRedirects(saved, reverse("accounts:school"))
        self.school.refresh_from_db()
        self.assertEqual(self.school.address_street, "Rua das Escutas")
        self.assertEqual(self.school.address_state, "SP")
        self.assertEqual(self.school.address_postal_code, "01310-100")
        self.assertIn("Rua das Escutas, 120", self.school.address_summary)
        self.assertTrue(self.school.has_address)

        invited_coordinator = User.objects.create_user(
            email="coord-endereco@example.test", password="SenhaSegura123!", first_name="Convidada",
            school=self.school, role=User.Role.COORDINATOR, status=User.Status.ACTIVE, email_verified=True,
        )
        self.client.force_login(invited_coordinator)
        read_only = self.client.get(reverse("accounts:school"))
        self.assertEqual(read_only.status_code, 200)
        self.assertContains(read_only, "Rua das Escutas")
        self.assertNotContains(read_only, 'name="address_street"')
        self.assertNotContains(read_only, "Alterar meu email")
        self.client.post(reverse("accounts:school"), {"name": "Outro nome", "address_street": "Rua Nova"})
        self.school.refresh_from_db()
        self.assertEqual(self.school.name, "Escola de Gestão")
        self.assertEqual(self.school.address_street, "Rua das Escutas")

    def test_structure_users_invitations_cycles_and_announcements_crud(self):
        from datetime import timedelta

        from .models import Announcement

        self.client.force_login(self.coordinator)
        created = self.client.post(reverse("accounts:classroom_create"), {"name": "Turma Nova", "academic_year": "2027"})
        self.assertRedirects(created, reverse("accounts:structure"))
        classroom = Classroom.objects.get(name="Turma Nova")
        edited = self.client.post(reverse("accounts:classroom_edit", args=[classroom.pk]), {"name": "Turma Editada", "academic_year": "2027"})
        self.assertRedirects(edited, reverse("accounts:structure"))
        classroom.refresh_from_db()
        self.assertEqual(classroom.name, "Turma Editada")
        self.client.post(reverse("accounts:classroom_toggle", args=[classroom.pk]))
        classroom.refresh_from_db()
        self.assertFalse(classroom.is_active)
        self.assertContains(self.client.get(reverse("accounts:structure") + "?inativos=1"), "Turma Editada")
        self.client.post(reverse("accounts:classroom_toggle", args=[classroom.pk]))
        classroom.refresh_from_db()
        self.assertTrue(classroom.is_active)

        self.client.post(reverse("accounts:subject_create"), {"name": "Arte"})
        subject = Subject.objects.get(name="Arte")
        self.client.post(reverse("accounts:subject_edit", args=[subject.pk]), {"name": "Arte Visual"})
        subject.refresh_from_db()
        self.assertEqual(subject.name, "Arte Visual")
        self.client.post(reverse("accounts:subject_toggle", args=[subject.pk]))
        subject.refresh_from_db()
        self.assertFalse(subject.is_active)

        active_subject = Subject.objects.create(school=self.school, name="Música")
        assignment = TeachingAssignment.objects.create(
            teacher=self.teacher, classroom=classroom, subject=self.subject, created_by=self.coordinator,
        )
        self.client.post(reverse("accounts:teaching_assignment_edit", args=[assignment.pk]), {
            "teacher": self.teacher.pk, "classroom": classroom.pk, "subject": active_subject.pk,
        })
        assignment.refresh_from_db()
        self.assertEqual(assignment.subject_id, active_subject.pk)
        self.client.post(reverse("accounts:teaching_assignment_delete", args=[assignment.pk]))
        self.assertFalse(TeachingAssignment.objects.filter(pk=assignment.pk).exists())
        protected = self.client.post(reverse("accounts:teaching_assignment_delete", args=[self.assignment.pk]))
        self.assertRedirects(protected, reverse("accounts:structure"))
        self.assertTrue(TeachingAssignment.objects.filter(pk=self.assignment.pk).exists())

        self.client.post(reverse("accounts:user_edit", args=[self.teacher.pk]), {
            "first_name": "Docente Editado", "last_name": "Silva", "email": self.teacher.email,
        })
        self.teacher.refresh_from_db()
        self.assertEqual(self.teacher.first_name, "Docente Editado")
        self.client.post(reverse("accounts:user_toggle_status", args=[self.teacher.pk]))
        self.teacher.refresh_from_db()
        self.assertEqual(self.teacher.status, User.Status.DISABLED)
        self.client.post(reverse("accounts:user_toggle_status", args=[self.teacher.pk]))
        self.teacher.refresh_from_db()
        self.assertEqual(self.teacher.status, User.Status.ACTIVE)

        invitation = Invitation.objects.create(
            email="convite@example.test", school=self.school, role=User.Role.TEACHER,
            invited_by=self.coordinator, token_hash="a" * 64,
            expires_at=timezone.now() + timedelta(days=3),
        )
        self.client.post(reverse("accounts:invitation_cancel", args=[invitation.pk]))
        self.assertFalse(Invitation.objects.filter(pk=invitation.pk).exists())

        ensure_default_questions()
        question = EvaluationQuestion.objects.filter(is_active=True).first()
        original_text = question.text
        self.assertEqual(
            self.client.post(reverse("accounts:cycle_wizard", args=[self.period.pk, "questionario"]), {
                "questions": [item.pk for item in EvaluationQuestion.objects.filter(is_active=True)],
            }).status_code,
            302,
        )
        self.assertEqual(
            self.client.get(reverse("accounts:cycle_wizard", args=[self.period.pk, "questionario"])).status_code,
            200,
        )
        question.refresh_from_db()
        self.assertEqual(question.text, original_text)
        self.assertTrue(question.is_active)

        self.client.post(reverse("accounts:cycle_wizard", args=[self.period.pk, "dados"]), {
            "name": "Ciclo editado", "starts_on": self.today.isoformat(),
            "ends_on": (self.today + timedelta(days=10)).isoformat(),
            "questionnaire_instructions": "Instruções atualizadas.",
        })
        self.period.refresh_from_db()
        self.assertEqual(self.period.name, "Ciclo editado")
        self.client.post(reverse("accounts:cycle_delete", args=[self.period.pk]))
        self.assertFalse(EvaluationPeriod.objects.filter(pk=self.period.pk).exists())

        announcement = Announcement.objects.create(
            school=self.school, author=self.coordinator, title="Aviso original",
            body="Conteúdo original.", scope=Announcement.Scope.ALL,
        )
        self.client.post(reverse("accounts:announcement_edit", args=[announcement.pk]), {
            "title": "Aviso atualizado", "body": "Conteúdo atualizado.",
        })
        announcement.refresh_from_db()
        self.assertEqual(announcement.title, "Aviso atualizado")
        self.client.post(reverse("accounts:announcement_delete", args=[announcement.pk]))
        self.assertFalse(Announcement.objects.filter(pk=announcement.pk).exists())

    def test_school_general_metrics_releases_inside_open_cycle(self):
        from .evaluation_metrics import school_general_metrics

        ensure_default_questions()
        questions = list(EvaluationQuestion.objects.filter(is_active=True))
        general = next(question for question in questions if question.is_general)
        self.assertTrue(self.period.is_open)

        def add_sheets(quantity):
            for _ in range(quantity):
                sheet = AnonymousAnswerSheet.objects.create(evaluation=self.evaluation)
                AnonymousAnswer.objects.bulk_create([
                    AnonymousAnswer(sheet=sheet, question=question, score=4) for question in questions
                ])

        add_sheets(4)
        metrics = school_general_metrics(TeacherEvaluation.objects.filter(teaching_assignment__classroom__school=self.school))
        self.assertFalse(metrics["released"])
        self.assertEqual(metrics["count"], 0)
        add_sheets(1)
        metrics = school_general_metrics(TeacherEvaluation.objects.filter(teaching_assignment__classroom__school=self.school))
        self.assertTrue(metrics["released"])
        self.assertEqual(metrics["count"], 5)
        self.assertEqual(metrics["average"], 4.0)

        self.client.force_login(self.student)
        dashboard = self.client.get(reverse("accounts:dashboard"))
        self.assertContains(dashboard, "Avaliação da escola")
        self.assertContains(dashboard, "4,0")

    def test_ajax_actions_answer_without_reload(self):
        from datetime import timedelta

        from .models import Announcement

        ajax = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}
        self.client.force_login(self.coordinator)

        toggled = self.client.post(reverse("accounts:classroom_toggle", args=[self.classroom.pk]), **ajax)
        self.assertEqual(toggled.status_code, 200)
        payload = toggled.json()
        self.assertTrue(payload["ok"])
        self.assertFalse(payload["active"])
        self.assertIn("inactive_count", payload)
        self.classroom.refresh_from_db()
        self.assertFalse(self.classroom.is_active)
        self.client.post(reverse("accounts:classroom_toggle", args=[self.classroom.pk]), **ajax)

        subject_toggle = self.client.post(reverse("accounts:subject_toggle", args=[self.subject.pk]), **ajax)
        self.assertTrue(subject_toggle.json()["ok"])
        self.client.post(reverse("accounts:subject_toggle", args=[self.subject.pk]), **ajax)

        user_toggle = self.client.post(reverse("accounts:user_toggle_status", args=[self.teacher.pk]), **ajax)
        user_payload = user_toggle.json()
        self.assertFalse(user_payload["active"])
        self.assertEqual(user_payload["credential_url"], "")
        self.client.post(reverse("accounts:user_toggle_status", args=[self.teacher.pk]), **ajax)

        invitation = Invitation.objects.create(
            email="convite-ajax@example.test", school=self.school, role=User.Role.TEACHER,
            invited_by=self.coordinator, token_hash="b" * 64,
            expires_at=timezone.now() + timedelta(days=3),
        )
        cancelled = self.client.post(reverse("accounts:invitation_cancel", args=[invitation.pk]), **ajax)
        self.assertTrue(cancelled.json()["ok"])
        self.assertEqual(
            cancelled.json()["count"],
            Invitation.objects.filter(school=self.school, accepted_at__isnull=True).count(),
        )

        extra_subject = Subject.objects.create(school=self.school, name="Física")
        assignment = TeachingAssignment.objects.create(
            teacher=self.teacher, classroom=self.classroom, subject=extra_subject, created_by=self.coordinator,
        )
        removed = self.client.post(reverse("accounts:teaching_assignment_delete", args=[assignment.pk]), **ajax)
        self.assertTrue(removed.json()["ok"])
        self.assertIn("count", removed.json())

        announcement = Announcement.objects.create(
            school=self.school, author=self.coordinator, title="Aviso assíncrono",
            body="Conteúdo do aviso.", scope=Announcement.Scope.ALL,
        )
        self.client.force_login(self.student)
        read = self.client.post(reverse("accounts:announcement_read", args=[announcement.pk]), **ajax)
        self.assertTrue(read.json()["ok"])
        self.assertEqual(read.json()["unread"], 0)
        self.assertEqual(
            self.client.post(reverse("accounts:announcement_read", args=[announcement.pk]), **ajax).json()["message"],
            "Este aviso já estava marcado como lido.",
        )

class CycleConfigurationAndResultsTests(TestCase):
    def setUp(self):
        from datetime import timedelta

        self.today = timezone.localdate()
        self.school = School.objects.create(
            name="Escola de ciclos configuráveis", slug="escola-ciclos-configuraveis",
            approval_status=School.ApprovalStatus.APPROVED,
        )
        self.coordinator = User.objects.create_user(
            email="coord-ciclos@example.test", password="SenhaSegura123!", first_name="Coordenação",
            school=self.school, role=User.Role.COORDINATOR, status=User.Status.ACTIVE, email_verified=True,
        )
        self.school.created_by = self.coordinator
        self.school.save(update_fields=["created_by"])
        self.teacher = User.objects.create_user(
            email="docente-ciclos@example.test", password="SenhaSegura123!", first_name="Docente",
            school=self.school, role=User.Role.TEACHER, status=User.Status.ACTIVE, email_verified=True,
        )
        self.student = User.objects.create_user(
            email="aluno-ciclos@example.test", password="SenhaSegura123!", first_name="Estudante",
            school=self.school, role=User.Role.STUDENT, status=User.Status.ACTIVE, email_verified=True,
        )
        self.classroom = Classroom.objects.create(school=self.school, name="Turma Ciclos", academic_year="2026")
        self.subject = Subject.objects.create(school=self.school, name="Ciências")
        self.assignment = TeachingAssignment.objects.create(
            teacher=self.teacher, classroom=self.classroom, subject=self.subject, created_by=self.coordinator,
        )
        Enrollment.objects.create(student=self.student, classroom=self.classroom, created_by=self.coordinator)
        ensure_default_questions()
        self.questions = list(EvaluationQuestion.objects.order_by("position", "id"))
        general = next(question for question in self.questions if question.is_general)
        self.selection = [question for question in self.questions[:2]] + [general]
        self.period = EvaluationPeriod.objects.create(
            school=self.school, name="Ciclo configurável", starts_on=self.today - timedelta(days=1),
            ends_on=self.today + timedelta(days=7), created_by=self.coordinator, is_published=False,
        )
        from .cycle_config import save_selection
        save_selection(self.period, [question.pk for question in self.selection])
        self.period.is_published = True
        self.period.save(update_fields=["is_published"])
        self.evaluation = TeacherEvaluation.objects.create(teaching_assignment=self.assignment, period=self.period)

    def add_sheet(self, value=4, questions=None):
        sheet = AnonymousAnswerSheet.objects.create(evaluation=self.evaluation)
        AnonymousAnswer.objects.bulk_create([
            AnonymousAnswer(sheet=sheet, question=question, score=value)
            for question in (questions or self.selection)
        ])

    def test_participation_rate_counts_possible_responses_per_evaluation(self):
        from .evaluation_metrics import participation_metrics

        extra_students = [
            User.objects.create_user(
                email=f"aluno-extra-{index}@example.test", password="SenhaSegura123!",
                first_name=f"Extra {index}", school=self.school, role=User.Role.STUDENT,
                status=User.Status.ACTIVE, email_verified=True,
            )
            for index in range(5)
        ]
        for student in extra_students:
            Enrollment.objects.create(student=student, classroom=self.classroom, created_by=self.coordinator)
        second_classroom = Classroom.objects.create(school=self.school, name="Turma Ciclos 2", academic_year="2026")
        second_assignment = TeachingAssignment.objects.create(
            teacher=self.teacher, classroom=second_classroom, subject=self.subject, created_by=self.coordinator,
        )
        for student in [self.student, *extra_students]:
            Enrollment.objects.create(student=student, classroom=second_classroom, created_by=self.coordinator)
        second_evaluation = TeacherEvaluation.objects.create(teaching_assignment=second_assignment, period=self.period)

        for _ in range(6):
            self.add_sheet(value=4)

        metrics = participation_metrics([self.evaluation, second_evaluation])
        self.assertEqual(metrics["response_count"], 6)
        self.assertEqual(metrics["possible_responses"], 12)
        self.assertEqual(metrics["rate"], 50.0)

    def test_teacher_dashboard_shows_school_indicator(self):
        for _ in range(5):
            self.add_sheet(value=4)
        self.client.force_login(self.teacher)
        dashboard = self.client.get(reverse("accounts:dashboard"))
        self.assertContains(dashboard, "Avaliação da escola")
        self.assertContains(dashboard, "pergunta geral · 5 respostas")

    def test_compare_tab_hides_empty_form_when_no_equivalent_cycle_exists(self):
        self.client.force_login(self.coordinator)
        response = self.client.get(reverse("accounts:results"), {"aba": "comparar"})
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'id="compare-period"')
        self.assertContains(response, "Não há um ciclo encerrado equivalente anterior para comparar.")

    def test_results_panel_offers_six_readings_and_safe_exports(self):
        for _ in range(5):
            self.add_sheet(value=4)
        self.client.force_login(self.coordinator)
        page = self.client.get(reverse("accounts:results"))
        self.assertEqual(page.status_code, 200)
        for label in ("Visão geral", "Perguntas", "Dimensões", "Matriz de calor", "Vínculos", "Comparação"):
            self.assertContains(page, label)
        self.assertContains(page, "data-results-panel")
        self.assertContains(page, 'data-results-tab="matriz"')
        self.assertContains(page, "participation-ring")

        matrix = self.client.get(reverse("accounts:results"), {"aba": "matriz", "matriz": "favorable"})
        self.assertEqual(matrix.status_code, 200)
        self.assertContains(matrix, "heat-cell")
        self.assertContains(matrix, "Percentual favorável")

        partial = self.client.get(
            reverse("accounts:results"), {"aba": "perguntas"}, HTTP_X_REQUESTED_WITH="XMLHttpRequest"
        )
        self.assertNotContains(partial, "<html")
        self.assertContains(partial, "results-panel-head")
        self.assertContains(partial, "Cada pergunta do questionário")

        export = self.client.get(reverse("accounts:results_export"), {"tipo": "painel"})
        self.assertEqual(export.status_code, 200)
        self.assertIn("text/csv", export["Content-Type"])
        text = export.content.decode("utf-8-sig")
        self.assertIn("Pergunta", text)
        self.assertNotIn(self.student.email, text)
        self.assertNotIn(self.student.get_full_name(), text)
        self.assertEqual(
            self.client.get(reverse("accounts:results_export"), {"tipo": "invalido"}).status_code,
            404,
        )

        self.client.force_login(self.teacher)
        teacher_page = self.client.get(reverse("accounts:teacher_results"))
        self.assertEqual(teacher_page.status_code, 200)
        self.assertContains(teacher_page, "Alterar email")
        self.assertContains(teacher_page, "Exportar painel")
        self.assertNotContains(teacher_page, "Matriz de calor")
        teacher_export = self.client.get(reverse("accounts:teacher_results_export"))
        self.assertEqual(teacher_export.status_code, 200)
        self.assertIn("text/csv", teacher_export["Content-Type"])
        self.assertNotIn(self.student.email, teacher_export.content.decode("utf-8-sig"))

    def test_link_rows_compare_each_assignment_with_the_previous_cycle(self):
        from datetime import timedelta

        from .cycle_config import save_selection

        previous = EvaluationPeriod.objects.create(
            school=self.school, name="Ciclo anterior dos vínculos", starts_on=self.today - timedelta(days=40),
            ends_on=self.today - timedelta(days=30), created_by=self.coordinator, is_published=False,
        )
        previous_evaluation = TeacherEvaluation.objects.create(
            teaching_assignment=self.assignment, period=previous,
        )
        save_selection(previous, [question.pk for question in self.selection])
        previous.is_published = True
        previous.save(update_fields=["is_published"])
        for _ in range(5):
            sheet = AnonymousAnswerSheet.objects.create(evaluation=previous_evaluation)
            AnonymousAnswer.objects.bulk_create([
                AnonymousAnswer(sheet=sheet, question=question, score=3)
                for question in self.selection
            ])
        for _ in range(5):
            self.add_sheet(value=4)

        self.client.force_login(self.coordinator)
        page = self.client.get(reverse("accounts:results"), {"aba": "vinculos"})
        self.assertEqual(page.status_code, 200)
        link_rows = page.context["link_rows"]
        self.assertTrue(link_rows)
        self.assertIsNotNone(link_rows[0]["delta"])
        self.assertEqual(link_rows[0]["delta"], 1.0)
        self.assertContains(page, "+1,00")

    def test_questionnaire_selection_is_specific_to_each_cycle(self):
        self.client.force_login(self.student)
        page = self.client.get(reverse("accounts:student_evaluation", args=[self.evaluation.pk]))
        self.assertEqual(page.status_code, 200)
        for question in self.selection:
            self.assertContains(page, question.text)
        for question in self.questions:
            if question in self.selection:
                continue
            self.assertNotContains(page, question.text)
        for _ in range(5):
            self.add_sheet(value=5)
        from .evaluation_metrics import evaluation_metrics
        metrics = evaluation_metrics(self.evaluation)
        self.assertEqual(len(metrics["questions"]), 3)

    def test_draft_cycle_is_invisible_to_students_and_results(self):
        self.period.is_published = False
        self.period.save(update_fields=["is_published"])
        self.client.force_login(self.student)
        self.assertEqual(
            self.client.get(reverse("accounts:student_evaluation", args=[self.evaluation.pk])).status_code,
            404,
        )
        self.assertNotContains(self.client.get(reverse("accounts:student_evaluations")), self.period.name)
        self.client.force_login(self.coordinator)
        results = self.client.get(reverse("accounts:results"))
        self.assertNotContains(results, self.period.name)

    def test_questionnaire_and_participants_are_locked_after_first_response(self):
        self.add_sheet()
        from .cycle_config import questionnaire_validation
        original = list(self.period.question_selection.values_list("question_id", flat=True))
        self.client.force_login(self.coordinator)
        response = self.client.post(
            reverse("accounts:cycle_wizard", args=[self.period.pk, "questionario"]),
            {"questions": [question.pk for question in self.questions if question not in self.selection]},
        )
        self.assertRedirects(response, reverse("accounts:cycle_wizard", args=[self.period.pk, "questionario"]))
        self.assertEqual(list(self.period.question_selection.values_list("question_id", flat=True)), original)
        participants = self.client.post(
            reverse("accounts:cycle_wizard", args=[self.period.pk, "vinculos"]),
            {"action": "add_school"},
        )
        self.assertRedirects(participants, reverse("accounts:cycle_wizard", args=[self.period.pk, "vinculos"]))
        self.assertEqual(self.period.teacher_evaluations.count(), 1)
        self.assertEqual(len(questionnaire_validation(self.period)["errors"]), 0)

    def test_continue_to_review_is_navigation_only_when_participants_are_locked_or_unlocked(self):
        from datetime import timedelta

        self.client.force_login(self.coordinator)
        url = reverse("accounts:cycle_wizard", args=[self.period.pk, "vinculos"])
        review_url = reverse("accounts:cycle_wizard", args=[self.period.pk, "revisao"])
        self.period.starts_on = self.today + timedelta(days=1)
        self.period.save(update_fields=["starts_on"])

        for locked in (False, True):
            if locked:
                self.add_sheet()
            evaluation_count = self.period.teacher_evaluations.count()
            response = self.client.post(url, {"action": "continue"})
            self.assertRedirects(response, review_url)
            self.assertEqual(self.period.teacher_evaluations.count(), evaluation_count)

    def test_teacher_results_page_only_shows_own_assignments(self):
        other_teacher = User.objects.create_user(
            email="outro-docente-ciclos@example.test", password="SenhaSegura123!", first_name="Outra",
            school=self.school, role=User.Role.TEACHER, status=User.Status.ACTIVE, email_verified=True,
        )
        other_subject = Subject.objects.create(school=self.school, name="Arte")
        other_assignment = TeachingAssignment.objects.create(
            teacher=other_teacher, classroom=self.classroom, subject=other_subject, created_by=self.coordinator,
        )
        TeacherEvaluation.objects.create(teaching_assignment=other_assignment, period=self.period)
        for _ in range(5):
            self.add_sheet()
        self.client.force_login(self.teacher)
        page = self.client.get(reverse("accounts:teacher_results"))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Turma Ciclos")
        self.assertContains(page, "Ciências")
        self.assertNotContains(page, "Arte")
        self.assertContains(page, "4,0")

    def test_student_evaluations_page_lists_open_and_answered_status(self):
        self.client.force_login(self.student)
        page = self.client.get(reverse("accounts:student_evaluations"))
        self.assertContains(page, "A responder")
        self.add_sheet()
        page = self.client.get(reverse("accounts:student_evaluations"))
        self.assertContains(page, "Respondida")

    def test_comparison_requires_equivalent_questionnaires(self):
        from datetime import timedelta
        from .cycle_config import save_selection
        from .evaluation_metrics import comparison_metrics, previous_comparable_period

        previous = EvaluationPeriod.objects.create(
            school=self.school, name="Ciclo anterior", starts_on=self.today - timedelta(days=40),
            ends_on=self.today - timedelta(days=30), created_by=self.coordinator, is_published=False,
        )
        previous_evaluation = TeacherEvaluation.objects.create(teaching_assignment=self.assignment, period=previous)
        save_selection(previous, [question.pk for question in self.questions[1:4]])
        previous.is_published = True
        previous.save(update_fields=["is_published"])
        for _ in range(5):
            sheet = AnonymousAnswerSheet.objects.create(evaluation=previous_evaluation)
            AnonymousAnswer.objects.bulk_create([
                AnonymousAnswer(sheet=sheet, question=question, score=3)
                for question in self.questions[1:4]
            ])
        self.assertFalse(comparison_metrics(self.period, previous)["valid"])
        self.assertIsNone(previous_comparable_period(self.period))

        equivalent = EvaluationPeriod.objects.create(
            school=self.school, name="Ciclo equivalente", starts_on=self.today - timedelta(days=25),
            ends_on=self.today - timedelta(days=15), created_by=self.coordinator, is_published=False,
        )
        equivalent_evaluation = TeacherEvaluation.objects.create(
            teaching_assignment=self.assignment, period=equivalent,
        )
        save_selection(equivalent, [question.pk for question in self.selection])
        equivalent.is_published = True
        equivalent.save(update_fields=["is_published"])
        for _ in range(5):
            sheet = AnonymousAnswerSheet.objects.create(evaluation=equivalent_evaluation)
            AnonymousAnswer.objects.bulk_create([
                AnonymousAnswer(sheet=sheet, question=question, score=3)
                for question in self.selection
            ])
        for _ in range(5):
            self.add_sheet(value=4)
        self.assertEqual(previous_comparable_period(self.period).pk, equivalent.pk)
        self.assertTrue(comparison_metrics(self.period, equivalent)["valid"])

    def test_failed_email_is_recorded_and_retried(self):
        from unittest.mock import patch
        from .email_notifications import send_once
        from .models import EmailDelivery

        with patch("accounts.email_notifications.EmailMultiAlternatives.send", side_effect=RuntimeError("serviço fora do ar")):
            self.assertFalse(send_once(
                user=self.student, kind="teste_falha", target_type="event", target_id="1",
                subject="Teste", route_name="accounts:dashboard",
            ))
        delivery = EmailDelivery.objects.get(kind="teste_falha")
        self.assertEqual(delivery.status, EmailDelivery.Status.FAILED)
        self.assertIn("serviço fora do ar", delivery.error_message)
        self.assertTrue(send_once(
            user=self.student, kind="teste_falha", target_type="event", target_id="1",
            subject="Teste", route_name="accounts:dashboard",
        ))
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, EmailDelivery.Status.SENT)
        self.assertEqual(delivery.error_message, "")


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    PUBLIC_BASE_URL="https://trilha.example",
)
class EmailNotificationCoverageTests(TestCase):
    """Garante que ações importantes disparam o aviso por email correspondente."""

    def setUp(self):
        from .models import EmailDelivery  # noqa: F401  (garante migração aplicada)

        self.school = School.objects.create(name="Escola de Notificações", slug="escola-notificacoes")
        self.admin = User.objects.create_user(
            email="admin-notificacoes@example.test", password="SenhaSegura123!", first_name="Admin",
            role=User.Role.ADMIN, status=User.Status.ACTIVE, email_verified=True,
        )
        self.coordinator = User.objects.create_user(
            email="coord-notificacoes@example.test", password="SenhaSegura123!", first_name="Coordenação",
            school=self.school, role=User.Role.COORDINATOR, status=User.Status.ACTIVE, email_verified=True,
        )
        self.teacher = User.objects.create_user(
            email="docente-notificacoes@example.test", password="SenhaSegura123!", first_name="Docente",
            school=self.school, role=User.Role.TEACHER, status=User.Status.ACTIVE, email_verified=True,
        )
        self.classroom = Classroom.objects.create(school=self.school, name="Turma Notificações", academic_year="2026")
        self.subject = Subject.objects.create(school=self.school, name="Projeto")
        self.assignment = TeachingAssignment.objects.create(
            teacher=self.teacher, classroom=self.classroom, subject=self.subject, created_by=self.coordinator,
        )
        self.students = [
            User.objects.create_user(
                email=f"aluno{index}-notificacoes@example.test", password="SenhaSegura123!", first_name=f"Aluno {index}",
                school=self.school, role=User.Role.STUDENT, status=User.Status.ACTIVE, email_verified=True,
            )
            for index in range(1, 7)
        ]
        for student in self.students:
            Enrollment.objects.create(student=student, classroom=self.classroom, created_by=self.coordinator)

    def _delivery(self, kind):
        from .models import EmailDelivery

        return EmailDelivery.objects.filter(kind=kind)

    def _open_period(self, name="Ciclo Notificações"):
        today = timezone.localdate()
        period = EvaluationPeriod.objects.create(
            school=self.school, name=name, starts_on=today - timezone.timedelta(days=1),
            ends_on=today + timezone.timedelta(days=10), created_by=self.coordinator,
        )
        evaluation = TeacherEvaluation.objects.create(teaching_assignment=self.assignment, period=period)
        ensure_default_questions()
        from .cycle_config import default_selection

        default_selection(period)
        return period, evaluation

    def _release_evaluation(self, evaluation):
        questions = list(EvaluationQuestion.objects.filter(is_active=True))
        for student in self.students[:4]:
            EvaluationParticipation.objects.create(student=student, evaluation=evaluation)
            AnonymousAnswerSheet.objects.create(evaluation=evaluation)
        payload = {**{question.key: "4" for question in questions}, "comment": ""}
        self.client.force_login(self.students[4])
        response = self.client.post(reverse("accounts:student_evaluation", args=[evaluation.pk]), payload)
        self.assertEqual(response.status_code, 302)
        return questions

    def test_password_change_notifies_user(self):
        self.client.force_login(self.teacher)
        response = self.client.post(reverse("accounts:password_change"), {
            "old_password": "SenhaSegura123!",
            "new_password1": "NovaSenhaSegura456!",
            "new_password2": "NovaSenhaSegura456!",
        })
        self.assertEqual(response.status_code, 302)
        delivery = self._delivery("password_changed").get()
        self.assertEqual(delivery.status, "sent")
        self.assertEqual(delivery.user, self.teacher)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.teacher.email])
        self.assertEqual(mail.outbox[0].extra_headers["X-Trilha-Email-Type"], "security")

    def test_temporary_credential_never_sends_password(self):
        self.client.force_login(self.coordinator)
        response = self.client.post(reverse("accounts:temporary_credential", args=[self.students[0].pk]))
        self.assertEqual(response.status_code, 200)
        temporary_password = response.context["temporary_password"]
        self.assertTrue(temporary_password)
        delivery = self._delivery("temporary_credential").get()
        self.assertEqual(delivery.user, self.students[0])
        self.assertEqual(len(mail.outbox), 1)
        self.assertNotIn(temporary_password, mail.outbox[0].body)
        self.assertNotIn(temporary_password, mail.outbox[0].alternatives[0][0])

    def test_user_toggle_status_notifies_person(self):
        self.client.force_login(self.coordinator)
        url = reverse("accounts:user_toggle_status", args=[self.teacher.pk])
        self.client.post(url)
        self.assertEqual(self._delivery("access_disabled").get().status, "sent")
        self.client.post(url)
        self.assertEqual(self._delivery("access_reactivated").get().status, "sent")
        self.assertEqual(len(mail.outbox), 2)

    def test_cycle_activation_notifies_teachers(self):
        period, _evaluation = self._open_period()
        period.is_published = False
        period.save(update_fields=["is_published"])
        self.client.force_login(self.coordinator)
        response = self.client.post(
            reverse("accounts:cycle_wizard", args=[period.pk, "revisao"]), {"action": "activate"},
        )
        self.assertEqual(response.status_code, 302)
        period.refresh_from_db()
        self.assertTrue(period.is_published)
        delivery = self._delivery("cycle_activated").get()
        self.assertEqual(delivery.user, self.teacher)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(period.name, mail.outbox[0].subject)

    def test_results_release_and_comment_publication_notify_teacher(self):
        _period, evaluation = self._open_period()
        self._release_evaluation(evaluation)
        delivery = self._delivery("results_released").get()
        self.assertEqual(delivery.user, self.teacher)
        self.assertEqual(delivery.target_id, str(evaluation.pk))
        comment = AnonymousComment.objects.create(evaluation=evaluation, text="Comentário sintético sem identificação.")
        self.client.force_login(self.coordinator)
        response = self.client.post(
            reverse("accounts:moderate_comment", args=[comment.pk]), {"status": AnonymousComment.Status.APPROVED},
        )
        self.assertEqual(response.status_code, 302)
        comment.refresh_from_db()
        self.assertEqual(comment.status, AnonymousComment.Status.APPROVED)
        self.assertEqual(self._delivery("comment_published").get().status, "sent")

    def test_admin_school_status_and_removal_notify_coordinators(self):
        self.client.force_login(self.admin)
        toggle = reverse("accounts:admin_school_toggle", args=[self.school.pk])
        self.client.post(toggle)
        self.assertEqual(self._delivery("school_deactivated").get().user, self.coordinator)
        self.client.post(toggle)
        self.assertEqual(self._delivery("school_reactivated").get().user, self.coordinator)
        response = self.client.post(reverse("accounts:admin_school_delete", args=[self.school.pk]), {
            "confirm_name": self.school.name, "confirm_danger": "on",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self._delivery("school_removed").get().user, self.coordinator)
        self.assertEqual(len(mail.outbox), 3)

    def test_invitation_accepted_notifies_inviter(self):
        from .utils import create_invitation

        invitation, raw_token = create_invitation(
            email="nova-pessoa@example.test", school=self.school, role=User.Role.STUDENT,
            invited_by=self.teacher, classroom=self.classroom,
        )
        response = self.client.post(reverse("accounts:activate", args=[raw_token]), {
            "new_password1": "SenhaNovaSegura123!",
            "new_password2": "SenhaNovaSegura123!",
        })
        self.assertEqual(response.status_code, 302)
        delivery = self._delivery("invitation_accepted").get()
        self.assertEqual(delivery.user, self.teacher)
        self.assertEqual(delivery.target_id, str(invitation.pk))
        self.assertEqual(len(mail.outbox), 1)

    def test_admin_email_change_notifies_user(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("accounts:email_change"), {
            "current_password": "SenhaSegura123!", "email": "admin-novo@example.test",
        })
        self.assertEqual(response.status_code, 302)
        delivery = self._delivery("email_changed").get()
        self.assertEqual(delivery.user, self.admin)
        self.assertEqual(mail.outbox[0].to, ["admin-novo@example.test"])
