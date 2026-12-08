from io import StringIO
from unittest.mock import patch

from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.core.management.base import CommandError
from django.core.validators import EmailValidator
from django.db import connection
from django.db.migrations.recorder import MigrationRecorder
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from django.urls import reverse

from accounts.evaluation_metrics import coordinator_metrics, evaluation_metrics
from accounts.management.commands.seed_synthetic_data import (
    DEMO_QUESTION_KEY,
    DEMO_SCHOOL_SLUG,
    SUPERUSER_EMAIL,
    Command as SyntheticSeedCommand,
)
from accounts.models import (
    Announcement,
    AnnouncementRead,
    AnonymousAnswer,
    AnonymousAnswerSheet,
    AnonymousComment,
    AuditLog,
    Classroom,
    CoordinatorEvaluationControl,
    CoordinatorRating,
    EmailDelivery,
    Enrollment,
    EvaluationParticipation,
    EvaluationPeriod,
    EvaluationPeriodQuestion,
    EvaluationQuestion,
    FeedbackMessage,
    FeedbackThread,
    Invitation,
    School,
    Subject,
    TeacherEvaluation,
    TeachingAssignment,
    User,
)
from accounts.presentation import demo_evaluations, demo_question, metrics_for


class SyntheticSeedCommandTests(TestCase):
    def test_seed_populates_every_application_table_with_a_realistic_scenario(self):
        call_command("seed_synthetic_data", stdout=StringIO())

        self.assertEqual(School.objects.count(), 3)
        self.assertGreater(User.objects.count(), 60)
        self.assertGreater(Classroom.objects.count(), 8)
        self.assertGreater(Subject.objects.count(), 12)
        self.assertGreater(Enrollment.objects.count(), 50)
        self.assertGreater(TeachingAssignment.objects.count(), 12)
        self.assertGreater(EvaluationPeriod.objects.count(), 5)
        self.assertGreater(EvaluationQuestion.objects.count(), 5)
        self.assertGreater(TeacherEvaluation.objects.count(), 12)
        self.assertGreater(EvaluationParticipation.objects.count(), 100)
        self.assertGreater(AnonymousAnswerSheet.objects.count(), 100)
        self.assertGreater(AnonymousAnswer.objects.count(), 500)
        self.assertGreater(AnonymousComment.objects.count(), 10)
        self.assertGreater(CoordinatorRating.objects.count(), 20)
        self.assertGreater(CoordinatorEvaluationControl.objects.count(), 40)
        self.assertGreater(FeedbackThread.objects.count(), 10)
        self.assertGreater(FeedbackMessage.objects.count(), 20)
        self.assertGreater(Announcement.objects.count(), 4)
        self.assertGreater(AnnouncementRead.objects.count(), 20)
        self.assertGreater(EmailDelivery.objects.count(), 10)
        self.assertGreater(Invitation.objects.count(), 3)
        self.assertGreater(AuditLog.objects.count(), 4)
        self.assertGreater(Group.objects.count(), 1)
        self.assertGreater(LogEntry.objects.count(), 2)

        # Disciplinas e turmas com nomes reais e plausíveis.
        names = set(Subject.objects.values_list("name", flat=True))
        self.assertIn("Matemática", names)
        self.assertIn("Língua Portuguesa", names)
        self.assertIn("Desenvolvimento de Sistemas", names)
        self.assertIn("SENAI", set(Classroom.objects.values_list("name", flat=True)))

        # Indicadores agregados liberados nos ciclos encerrados.
        released = 0
        for evaluation in TeacherEvaluation.objects.filter(period__ends_on__lt=evaluation_metrics.__globals__["timezone"].localdate()):
            metrics = evaluation_metrics(evaluation)
            if metrics["released"]:
                released += 1
                self.assertGreaterEqual(metrics["response_count"], 5)
        self.assertGreater(released, 0)

        coordinator_result = coordinator_metrics(
            School.objects.get(slug="colegio-estadual-dom-pedro-ii")
        )
        self.assertTrue(coordinator_result["released"])

        # Contas com a senha combinada para a apresentação.
        student = User.objects.filter(role=User.Role.STUDENT).first()
        self.assertTrue(student.check_password("Trilha123"))
        self.assertTrue(student.can_authenticate())
        admin = User.objects.get(email=SUPERUSER_EMAIL)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.check_password("Trilha123"))

        # Escola dedicada à atividade por QR: ciclo de pergunta única.
        demo_school = School.objects.get(slug=DEMO_SCHOOL_SLUG)
        demo_periods = list(demo_school.evaluation_periods.all())
        self.assertEqual(len(demo_periods), 1)
        self.assertTrue(demo_periods[0].is_open)
        self.assertEqual(
            EvaluationPeriodQuestion.objects.filter(period=demo_periods[0]).count(), 1
        )
        self.assertEqual(
            EvaluationPeriodQuestion.objects.get(period=demo_periods[0]).question.key,
            DEMO_QUESTION_KEY,
        )
        evaluations = list(demo_evaluations(demo_school, demo_periods[0]))
        self.assertEqual(len(evaluations), 1)
        self.assertEqual(
            demo_question(evaluations[0]).text,
            "Durante seus anos escolares e acadêmicos, o quanto sua opinião e "
            "posicionamento foram levados em conta pelas instituições?",
        )
        evaluation = evaluations[0]
        self.assertEqual(evaluation.teaching_assignment.classroom.name, "SENAI")
        self.assertEqual(evaluation.teaching_assignment.subject.name, "Desenvolvimento de Sistemas")
        self.assertEqual(evaluation.teaching_assignment.teacher.get_full_name(), "Equipe Trilha")
        self.assertEqual(TeachingAssignment.objects.filter(classroom__school=demo_school).count(), 1)
        result = metrics_for(evaluation)
        self.assertTrue(result["released"])
        self.assertEqual(result["response_count"], 6)
        self.assertEqual(result["average"], 4.17)
        self.assertEqual([bar["count"] for bar in result["bars"]], [0, 0, 1, 3, 2])

        self.assertNotIn("student", {field.name for field in AnonymousAnswerSheet._meta.fields})
        self.assertNotIn("student", {field.name for field in AnonymousAnswer._meta.fields})
        self.assertNotIn("student", {field.name for field in AnonymousComment._meta.fields})
        self.assertNotIn("participation", {field.name for field in AnonymousAnswerSheet._meta.fields})

        expected_tables = {
            "escola_escolas",
            "escola_usuarios",
            "escola_turmas",
            "escola_disciplinas",
            "escola_matriculas",
            "escola_vinculos_docencia",
            "escola_convites",
            "escola_registros_auditoria",
            "avaliacao_periodos",
            "avaliacao_perguntas",
            "avaliacao_avaliacoes_docentes",
            "avaliacao_participacoes",
            "avaliacao_conjuntos_respostas",
            "avaliacao_respostas",
            "avaliacao_comentarios",
            "avaliacao_controles_coordenacao",
            "avaliacao_notas_coordenacao",
            "comunicacao_devolutivas",
            "comunicacao_mensagens_devolutiva",
            "comunicacao_avisos",
            "comunicacao_avisos_turmas",
            "comunicacao_avisos_alunos",
            "comunicacao_leituras_avisos",
            "comunicacao_entregas_email",
            "auth_group",
            "auth_group_permissions",
            "auth_permission",
            "django_admin_log",
            "django_content_type",
            "django_migrations",
            "django_session",
            "escola_usuarios_groups",
            "escola_usuarios_user_permissions",
        }
        self.assertTrue(expected_tables.issubset(set(connection.introspection.table_names())))

    def test_seeded_accounts_can_reach_their_areas(self):
        call_command("seed_synthetic_data", stdout=StringIO())
        coordinator = User.objects.filter(role=User.Role.COORDINATOR).first()
        self.client.force_login(coordinator)
        self.assertEqual(self.client.get(reverse("accounts:dashboard")).status_code, 200)

    def test_seeded_emails_are_plain_and_accepted_by_the_login_form(self):
        call_command("seed_synthetic_data", stdout=StringIO())
        validator = EmailValidator()
        emails = list(User.objects.exclude(email="").values_list("email", flat=True))
        self.assertGreater(len(emails), 60)
        for email in emails:
            self.assertTrue(email.isascii(), email)
            validator(email)

        teacher = User.objects.filter(role=User.Role.TEACHER).order_by("id").first()
        response = self.client.post(
            reverse("accounts:login"),
            {"username": teacher.email, "password": "Trilha123"},
        )
        self.assertEqual(response.status_code, 302)

    def test_seed_can_be_repeated_without_duplicate_demo_data(self):
        call_command("seed_synthetic_data", stdout=StringIO())
        first = (User.objects.count(), TeacherEvaluation.objects.count(), School.objects.count())
        call_command("seed_synthetic_data", stdout=StringIO())
        second = (User.objects.count(), TeacherEvaluation.objects.count(), School.objects.count())
        self.assertEqual(first, second)

    def test_reset_all_requires_exact_confirmation_and_authorized_database(self):
        with self.assertRaises(CommandError):
            call_command(
                "seed_synthetic_data",
                reset_all=True,
                confirm_project_ref="outro-projeto",
                stdout=StringIO(),
            )

        with self.assertRaisesMessage(CommandError, "não corresponde ao banco"):
            call_command(
                "seed_synthetic_data",
                reset_all=True,
                confirm_project_ref="jgslsdtuzocjldwxnztw",
                stdout=StringIO(),
            )

    def test_reset_all_refuses_tables_outside_the_django_inventory(self):
        command = SyntheticSeedCommand()
        current_tables = connection.introspection.table_names()
        with patch.object(
            connection.introspection,
            "table_names",
            return_value=[*current_tables, "unmanaged_public_table"],
        ):
            with self.assertRaisesMessage(CommandError, "inventário de tabelas"):
                command._assert_flush_covers_application_tables()


class SyntheticSeedFullResetTests(TransactionTestCase):
    def test_full_reset_replaces_existing_rows_and_preserves_schema_metadata(self):
        School.objects.create(name="Registro anterior", slug="registro-anterior")

        with patch.object(SyntheticSeedCommand, "_assert_authorized_supabase_target"):
            call_command(
                "seed_synthetic_data",
                reset_all=True,
                confirm_project_ref="jgslsdtuzocjldwxnztw",
                stdout=StringIO(),
            )

        self.assertFalse(School.objects.filter(slug="registro-anterior").exists())
        self.assertEqual(School.objects.count(), 3)
        self.assertGreater(User.objects.count(), 60)
        self.assertGreater(TeacherEvaluation.objects.count(), 12)
        self.assertGreater(MigrationRecorder.Migration.objects.count(), 5)
        self.assertGreater(ContentType.objects.count(), 5)
        self.assertGreater(Permission.objects.count(), 5)
