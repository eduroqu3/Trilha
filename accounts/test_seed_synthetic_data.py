from io import StringIO
from unittest.mock import patch

from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.db.migrations.recorder import MigrationRecorder
from django.contrib.sessions.models import Session
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from accounts.evaluation_metrics import coordinator_metrics, evaluation_metrics
from accounts.management.commands.seed_synthetic_data import (
    Command as SyntheticSeedCommand,
)
from accounts.models import (
    Announcement,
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


class SyntheticSeedCommandTests(TestCase):
    def test_seed_populates_application_tables_and_releases_only_synthetic_aggregates(self):
        call_command("seed_synthetic_data", stdout=StringIO())

        self.assertEqual(School.objects.count(), 1)
        self.assertEqual(User.objects.count(), 14)
        self.assertEqual(Classroom.objects.count(), 6)
        self.assertEqual(Subject.objects.count(), 6)
        self.assertEqual(Enrollment.objects.count(), 42)
        self.assertEqual(TeachingAssignment.objects.count(), 6)
        self.assertEqual(EvaluationPeriod.objects.count(), 1)
        self.assertEqual(EvaluationQuestion.objects.count(), 5)
        self.assertEqual(TeacherEvaluation.objects.count(), 6)
        self.assertEqual(EvaluationParticipation.objects.count(), 36)
        self.assertEqual(AnonymousAnswerSheet.objects.count(), 36)
        self.assertEqual(AnonymousAnswer.objects.count(), 180)
        self.assertEqual(AnonymousComment.objects.count(), 36)
        self.assertEqual(CoordinatorEvaluationControl.objects.count(), 6)
        self.assertEqual(CoordinatorRating.objects.count(), 6)
        coordinator_result = coordinator_metrics(School.objects.get(slug="seed-trilha-sintetica"))
        self.assertTrue(coordinator_result["released"])
        self.assertEqual(coordinator_result["count"], 6)
        self.assertEqual(FeedbackThread.objects.count(), 6)
        self.assertEqual(FeedbackMessage.objects.count(), 12)
        self.assertEqual(Announcement.objects.count(), 6)
        self.assertEqual(Announcement.objects.first().classrooms.count(), 6)
        self.assertEqual(Announcement.objects.first().students.count(), 7)
        self.assertEqual(Announcement.objects.first().reads.count(), 7)
        self.assertEqual(EmailDelivery.objects.count(), 7)
        self.assertEqual(Invitation.objects.count(), 6)
        self.assertEqual(AuditLog.objects.count(), 6)
        self.assertEqual(Group.objects.count(), 7)
        self.assertGreater(Permission.objects.count(), 5)
        self.assertEqual(Group.permissions.through.objects.count(), 7)
        self.assertEqual(User.groups.through.objects.count(), 7)
        self.assertEqual(User.user_permissions.through.objects.count(), 7)
        self.assertGreater(ContentType.objects.count(), 5)
        self.assertGreater(MigrationRecorder.Migration.objects.count(), 5)
        self.assertEqual(Session.objects.count(), 7)
        self.assertEqual(LogEntry.objects.count(), 7)

        for evaluation in TeacherEvaluation.objects.all():
            with self.subTest(evaluation=evaluation.pk):
                metrics = evaluation_metrics(evaluation)
                self.assertTrue(metrics["released"])
                self.assertEqual(metrics["response_count"], 6)
                self.assertEqual(len(metrics["questions"]), 5)
                self.assertTrue(all(item["released"] for item in metrics["questions"]))

        demo_user = User.objects.get(email="seed-aluno-1@example.test")
        self.assertTrue(demo_user.check_password("Trilha"))
        self.assertTrue(demo_user.can_authenticate())

        eligible_student = User.objects.get(email="seed-aluno-7@example.test")
        self.assertFalse(
            EvaluationParticipation.objects.filter(student=eligible_student).exists()
        )
        self.assertFalse(
            CoordinatorEvaluationControl.objects.filter(student=eligible_student).exists()
        )
        self.client.force_login(eligible_student)
        evaluation = TeacherEvaluation.objects.first()
        self.assertEqual(
            self.client.get(
                reverse("accounts:student_evaluation", args=[evaluation.pk])
            ).status_code,
            200,
        )
        rating_response = self.client.get(reverse("accounts:coordinator_rating"))
        self.assertTrue(rating_response.context["can_rate"])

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

    def test_seed_can_be_repeated_without_duplicate_demo_data(self):
        call_command("seed_synthetic_data", stdout=StringIO())
        call_command("seed_synthetic_data", stdout=StringIO())
        self.assertEqual(User.objects.count(), 14)
        self.assertEqual(TeacherEvaluation.objects.count(), 6)
        self.assertEqual(AnonymousAnswerSheet.objects.count(), 36)
        self.assertEqual(Group.objects.count(), 7)
        self.assertEqual(Group.permissions.through.objects.count(), 7)
        self.assertEqual(User.groups.through.objects.count(), 7)
        self.assertEqual(User.user_permissions.through.objects.count(), 7)
        self.assertEqual(Session.objects.count(), 7)
        self.assertEqual(LogEntry.objects.count(), 7)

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
        self.assertEqual(School.objects.count(), 1)
        self.assertEqual(User.objects.count(), 14)
        self.assertEqual(TeacherEvaluation.objects.count(), 6)
        self.assertGreater(MigrationRecorder.Migration.objects.count(), 5)
        self.assertGreater(ContentType.objects.count(), 5)
        self.assertGreater(Permission.objects.count(), 5)
