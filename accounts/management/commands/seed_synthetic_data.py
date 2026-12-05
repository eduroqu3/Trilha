from datetime import timedelta
from hashlib import sha256

from django.contrib.admin.models import ADDITION, LogEntry
from django.contrib.auth import BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sessions.models import Session
from django.utils import timezone

from accounts.cycle_config import default_selection
from accounts.evaluation_metrics import ensure_default_questions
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
    EvaluationQuestion,
    EvaluationParticipation,
    EvaluationPeriod,
    FeedbackMessage,
    FeedbackThread,
    Invitation,
    School,
    Subject,
    TeacherEvaluation,
    TeachingAssignment,
    User,
)


PASSWORD = "Trilha"
SCHOOL_SLUG = "seed-trilha-sintetica"
STUDENT_EMAILS = [f"seed-aluno-{index}@example.test" for index in range(1, 8)]
TEACHER_EMAILS = [f"seed-docente-{index}@example.test" for index in range(1, 7)]
COORDINATOR_EMAIL = "seed-coordenacao@example.test"
GROUP_NAMES = [f"seed-grupo-{index}" for index in range(1, 8)]
ADMIN_LOG_MARKER = "Registro sintético de demonstração."
SUPABASE_PROJECT_REF = "jgslsdtuzocjldwxnztw"
SUPABASE_DIRECT_HOST = f"db.{SUPABASE_PROJECT_REF}.supabase.co"
SUPABASE_POOLER_HOST = "aws-1-sa-east-1.pooler.supabase.com"


class Command(BaseCommand):
    help = "Popula dados sintéticos; permite reset total apenas no Supabase Trilha autorizado."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset-all",
            action="store_true",
            help="Apaga os dados das tabelas geridas pelo Django e repovoa o cenário sintético.",
        )
        parser.add_argument(
            "--confirm-project-ref",
            default="",
            help="Confirma o projeto Supabase exato exigido por --reset-all.",
        )

    def handle(self, *args, **options):
        if options["reset_all"]:
            self._assert_authorized_supabase_target(options["confirm_project_ref"])
            self._assert_flush_covers_application_tables()
            self._reset_all_and_populate()
            self.stdout.write(
                self.style.SUCCESS(
                    "Reset sintético concluído no Supabase Trilha. "
                    "Schema e histórico de migrations preservados; nenhum email enviado."
                )
            )
            return

        if options["confirm_project_ref"]:
            raise CommandError("--confirm-project-ref só pode ser usado com --reset-all.")

        database_name = str(connection.settings_dict.get("NAME", ""))
        if not database_name.lower().startswith("test_") or not connection.in_atomic_block:
            raise CommandError(
                "Por segurança, este seed só pode ser executado em banco de teste "
                "com nome iniciado por 'test_' dentro de uma transação de teste. "
                f"(nome com prefixo de teste: "
                f"{database_name.lower().startswith('test_')}; transação ativa: "
                f"{connection.in_atomic_block})"
            )

        with transaction.atomic(using=connection.alias):
            self._remove_previous_seed()
            self._populate()

        self.stdout.write(
            self.style.SUCCESS(
                "Seed sintético concluído no banco temporário; nenhuma mensagem foi enviada."
            )
        )

    def _assert_authorized_supabase_target(self, confirmed_project_ref):
        if confirmed_project_ref != SUPABASE_PROJECT_REF:
            raise CommandError(
                "Reset total exige --confirm-project-ref com a referência exata "
                "do projeto Supabase Trilha autorizado."
            )

        settings = connection.settings_dict
        host = (settings.get("HOST") or "").lower()
        user = (settings.get("USER") or "").lower()
        port = str(settings.get("PORT") or "")
        direct_target = host == SUPABASE_DIRECT_HOST and user == "postgres"
        pooler_target = (
            host == SUPABASE_POOLER_HOST
            and user == f"postgres.{SUPABASE_PROJECT_REF}"
            and port == "5432"
        )
        if (
            connection.vendor != "postgresql"
            or settings.get("NAME") != "postgres"
            or not (direct_target or pooler_target)
        ):
            raise CommandError(
                "Reset total recusado: DATABASE_URL não corresponde ao banco "
                "postgres do projeto Supabase Trilha autorizado."
            )

        with connection.cursor() as cursor:
            cursor.execute("SELECT current_database(), current_user")
            database_name, database_user = cursor.fetchone()
        if database_name != "postgres" or database_user not in {
            "postgres",
            f"postgres.{SUPABASE_PROJECT_REF}",
        }:
            raise CommandError(
                "Reset total recusado: a conexão ativa não corresponde ao alvo autorizado."
            )

    def _assert_flush_covers_application_tables(self):
        existing_tables = set(connection.introspection.table_names())
        expected_tables = set(connection.introspection.django_table_names())
        existing_managed_tables = set(
            connection.introspection.django_table_names(only_existing=True)
        )
        unmanaged_tables = existing_tables - existing_managed_tables
        if (
            expected_tables != existing_managed_tables
            or unmanaged_tables != {"django_migrations"}
        ):
            raise CommandError(
                "Reset total recusado: o inventário de tabelas não corresponde "
                "ao conjunto gerido pelo Django; nenhuma linha foi removida."
            )

    def _reset_all_and_populate(self):
        with transaction.atomic(using=connection.alias):
            call_command(
                "flush",
                database=connection.alias,
                interactive=False,
                verbosity=0,
            )
            self._populate()

    def _remove_previous_seed(self):
        # Remove somente as contas sintéticas reservadas por este comando.
        user_ids = list(
            User.objects.filter(
                email__in=[COORDINATOR_EMAIL, *TEACHER_EMAILS, *STUDENT_EMAILS]
            ).values_list("pk", flat=True)
        )
        session_keys = [self._session_key(user_id) for user_id in user_ids]
        Session.objects.filter(session_key__in=session_keys).delete()
        LogEntry.objects.filter(
            user_id__in=user_ids, change_message=ADMIN_LOG_MARKER
        ).delete()
        Group.objects.filter(name__in=GROUP_NAMES).delete()
        User.objects.filter(
            email__in=[COORDINATOR_EMAIL, *TEACHER_EMAILS, *STUDENT_EMAILS]
        ).delete()
        Classroom.objects.filter(school__slug=SCHOOL_SLUG).delete()
        Subject.objects.filter(school__slug=SCHOOL_SLUG).delete()
        School.objects.filter(slug=SCHOOL_SLUG).delete()

    @staticmethod
    def _session_key(user_id):
        return sha256(f"trilha-seed-session-{user_id}".encode()).hexdigest()[:32]

    def _new_user(self, *, email, first_name, role, school, last_name="Demo"):
        user = User.objects.create_user(
            email=email,
            password=PASSWORD,
            first_name=first_name,
            last_name=last_name,
            school=school,
            role=role,
            status=User.Status.ACTIVE,
            email_verified=True,
            is_active=True,
        )
        return user

    def _populate(self):
        today = timezone.localdate()
        now = timezone.now()
        school = School.objects.create(name="Escola Sintética", slug=SCHOOL_SLUG)
        coordinator = self._new_user(
            email=COORDINATOR_EMAIL,
            first_name="Coordenação",
            role=User.Role.COORDINATOR,
            school=school,
        )
        school.created_by = coordinator
        school.save(update_fields=["created_by"])

        teachers = [
            self._new_user(
                email=email,
                first_name=f"Docente {index}",
                role=User.Role.TEACHER,
                school=school,
            )
            for index, email in enumerate(TEACHER_EMAILS, start=1)
        ]
        students = [
            self._new_user(
                email=email,
                first_name=f"Aluno {index}",
                role=User.Role.STUDENT,
                school=school,
            )
            for index, email in enumerate(STUDENT_EMAILS, start=1)
        ]

        classrooms = [
            Classroom.objects.create(
                school=school, name=f"Turma {index}", academic_year=str(today.year)
            )
            for index in range(1, 7)
        ]
        subjects = [
            Subject.objects.create(school=school, name=f"Disciplina {index}")
            for index in range(1, 7)
        ]
        for student in students:
            Enrollment.objects.bulk_create(
                [
                    Enrollment(
                        student=student,
                        classroom=classroom,
                        created_by=coordinator,
                    )
                    for classroom in classrooms
                ]
            )

        assignments = [
            TeachingAssignment.objects.create(
                teacher=teacher,
                classroom=classrooms[index],
                subject=subjects[index],
                created_by=coordinator,
            )
            for index, teacher in enumerate(teachers)
        ]
        period = EvaluationPeriod.objects.create(
            school=school,
            name="Ciclo sintético",
            starts_on=today - timedelta(days=30),
            ends_on=today + timedelta(days=30),
            created_by=coordinator,
        )
        ensure_default_questions()
        questions = list(
            EvaluationQuestion.objects.filter(is_active=True).order_by("position", "id")
        )
        default_selection(period)

        evaluations = []
        for index, assignment in enumerate(assignments):
            evaluation = TeacherEvaluation.objects.create(
                teaching_assignment=assignment, period=period
            )
            evaluations.append(evaluation)
            for student_index, student in enumerate(students[:6]):
                EvaluationParticipation.objects.create(
                    student=student, evaluation=evaluation
                )
                sheet = AnonymousAnswerSheet.objects.create(evaluation=evaluation)
                AnonymousAnswer.objects.bulk_create(
                    [
                        AnonymousAnswer(
                            sheet=sheet,
                            question=question,
                            score=3 + ((student_index + question_index + index) % 3),
                        )
                        for question_index, question in enumerate(questions)
                    ]
                )
                AnonymousComment.objects.create(
                    evaluation=evaluation,
                    text="Aula sintética: atividade clara e acolhedora.",
                    status=AnonymousComment.Status.APPROVED,
                    moderated_by=coordinator,
                    moderated_at=now,
                )

        for student in students[:6]:
            CoordinatorEvaluationControl.objects.create(
                student=student,
                school=school,
                next_available_at=now + timedelta(days=90),
            )
            CoordinatorRating.objects.create(
                school=school,
                score=3 + (student.pk % 3),
                month=today.replace(day=1),
            )

        for index, teacher in enumerate(teachers, start=1):
            thread = FeedbackThread.objects.create(
                school=school,
                coordinator=coordinator,
                teacher=teacher,
                title=f"Devolutiva {index}",
            )
            FeedbackMessage.objects.bulk_create(
                [
                    FeedbackMessage(
                        thread=thread,
                        author=coordinator,
                        text="Registro pedagógico sintético.",
                    ),
                    FeedbackMessage(
                        thread=thread,
                        author=teacher,
                        text="Resposta sintética recebida.",
                    ),
                ]
            )

        announcements = []
        for index in range(1, 7):
            announcement = Announcement.objects.create(
                school=school,
                author=coordinator,
                title=f"Aviso {index}",
                body="Comunicado sintético para demonstração.",
                scope=Announcement.Scope.CLASSROOMS,
                published_at=now,
            )
            announcement.classrooms.set(classrooms)
            announcement.students.set(students)
            announcements.append(announcement)
        AnnouncementRead.objects.bulk_create(
            [
                AnnouncementRead(announcement=announcement, student=student)
                for announcement in announcements
                for student in students
            ]
        )

        EmailDelivery.objects.bulk_create(
            [
                EmailDelivery(
                    user=student,
                    kind="demo",
                    target_type="aviso",
                    target_id=str(index),
                    sent_at=now,
                    status=EmailDelivery.Status.SENT,
                    last_attempt_at=now,
                )
                for index, student in enumerate(students, start=1)
            ]
        )
        Invitation.objects.bulk_create(
            [
                Invitation(
                    email=f"convite-{index}@example.test",
                    school=school,
                    role=User.Role.STUDENT,
                    classroom=classrooms[index - 1],
                    invited_by=coordinator,
                    token_hash=sha256(f"seed-trilha-{index}".encode()).hexdigest(),
                    expires_at=now + timedelta(days=30),
                )
                for index in range(1, 7)
            ]
        )
        AuditLog.objects.bulk_create(
            [
                AuditLog(
                    actor=coordinator,
                    action="seed_demo",
                    object_type="registro_sintetico",
                    object_id=str(index),
                )
                for index in range(1, 7)
            ]
        )
        self._populate_django_support(coordinator, students, school, now)

        released_evaluations = sum(
            evaluation.answer_sheets.count() >= 6 for evaluation in evaluations
        )
        self.stdout.write(
            f"Escola: 1; usuários: 14; turmas/matrículas: 6/42; "
            f"avaliações liberáveis: {released_evaluations}; "
            f"respostas anônimas: {AnonymousAnswer.objects.count()}; "
            f"avisos/leitura: {Announcement.objects.count()}/"
            f"{AnnouncementRead.objects.count()}."
        )

    def _populate_django_support(self, coordinator, students, school, now):
        permissions = list(
            Permission.objects.filter(content_type__app_label="accounts")
            .order_by("id")[:7]
        )
        if len(permissions) < 7:
            raise CommandError("As permissões padrão do Django ainda não foram criadas.")

        content_type = ContentType.objects.get_for_model(School)
        for index, (student, permission) in enumerate(
            zip(students, permissions), start=1
        ):
            group = Group.objects.create(name=GROUP_NAMES[index - 1])
            group.permissions.add(permission)
            student.groups.add(group)
            student.user_permissions.add(permission)

            session = SessionStore()
            session[SESSION_KEY] = str(student.pk)
            session[BACKEND_SESSION_KEY] = "django.contrib.auth.backends.ModelBackend"
            session[HASH_SESSION_KEY] = student.get_session_auth_hash()
            Session.objects.create(
                session_key=self._session_key(student.pk),
                session_data=session.encode(dict(session.items())),
                expire_date=now + timedelta(days=14),
            )
            LogEntry.objects.create(
                user=coordinator,
                content_type=content_type,
                object_id=str(school.pk),
                object_repr=f"Escola Sintética {index}",
                action_flag=ADDITION,
                change_message=ADMIN_LOG_MARKER,
            )
