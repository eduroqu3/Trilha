"""Popula a base com um cenário escolar realista para a apresentação.

O comando sempre limpa as tabelas da aplicação antes de semear:

* ``--reset-all --confirm-project-ref jgslsdtuzocjldwxnztw`` faz ``flush`` nas
  tabelas geridas pelo Django (schema e migrations preservados) e repovoa o
  cenário completo. É o caminho usado no Supabase Trilha, autorizado para a
  apresentação.
* Sem ``--reset-all`` o comando só roda no banco temporário de testes.

O cenário inclui três escolas fictícias com nomes, turmas, disciplinas e
ciclos plausíveis, além da escola dedicada à atividade por QR Code
(``apresentacao-*``), com um ciclo de pergunta única.
"""

import random
from datetime import timedelta
from hashlib import sha256

from django.contrib.admin.models import ADDITION, LogEntry
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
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

PASSWORD = "Trilha123"
SUPERUSER_EMAIL = "eduardo.v.roque@aluno.senai.br"
SUPABASE_PROJECT_REF = "jgslsdtuzocjldwxnztw"
SUPABASE_DIRECT_HOST = f"db.{SUPABASE_PROJECT_REF}.supabase.co"
SUPABASE_POOLER_HOST = "aws-1-sa-east-1.pooler.supabase.com"

DEMO_SCHOOL_SLUG = "apresentacao-escola-estadual-vila-esperanca"
DEMO_QUESTION_KEY = "apresentacao_clareza"
DEMO_QUESTION_TEXT = (
    "Durante seus anos escolares e acadêmicos, o quanto sua opinião e "
    "posicionamento foram levados em conta pelas instituições?"
)
DEMO_EMAIL_DOMAIN = "trilha.demo"

SCHOOL_SPECS = (
    {
        "slug": "colegio-estadual-dom-pedro-ii",
        "name": "Colégio Estadual Dom Pedro II",
        "coordinators": [("Regina", "Albuquerque"), ("Paulo", "Siqueira")],
        "classrooms": [
            ("6º ano A", "2026"),
            ("7º ano B", "2026"),
            ("8º ano A", "2026"),
            ("9º ano B", "2026"),
            ("1º ano do Ensino Médio", "2026"),
            ("2º ano do Ensino Médio", "2026"),
        ],
        "subjects": [
            "Língua Portuguesa",
            "Matemática",
            "Ciências",
            "História",
            "Geografia",
            "Língua Inglesa",
            "Arte",
            "Educação Física",
        ],
        "teachers": [
            ("Fernanda", "Cavalcanti", "Língua Portuguesa"),
            ("Marcos", "Andrade", "Matemática"),
            ("Juliana", "Ferreira", "Ciências"),
            ("Roberto", "Nascimento", "História"),
            ("Camila", "Ribeiro", "Geografia"),
            ("Thiago", "Barros", "Língua Inglesa"),
            ("Patrícia", "Gonçalves", "Arte"),
            ("André", "Figueiredo", "Educação Física"),
        ],
        "students_per_class": 6,
        "closed_cycles": [
            ("Ciclo de escuta · 1º bimestre", 300, 240),
            ("Ciclo de escuta · 2º bimestre", 200, 140),
            ("Ciclo de escuta · 3º bimestre", 120, 60),
        ],
        "open_cycle": ("Ciclo de escuta · 4º bimestre", 15, 25),
        "response_rate": 0.85,
    },
    {
        "slug": "escola-municipal-monteiro-lobato",
        "name": "Escola Municipal Monteiro Lobato",
        "coordinators": [("Luciana", "Teixeira")],
        "classrooms": [("4º ano A", "2026"), ("5º ano B", "2026"), ("6º ano C", "2026")],
        "subjects": ["Língua Portuguesa", "Matemática", "Ciências", "História", "Arte"],
        "teachers": [
            ("Sônia", "Machado", "Língua Portuguesa"),
            ("Eduardo", "Pereira", "Matemática"),
            ("Renata", "Vasconcelos", "Ciências"),
            ("Cláudio", "Moraes", "História"),
            ("Vanessa", "Pinto", "Arte"),
        ],
        "students_per_class": 6,
        "closed_cycles": [("Ciclo de escuta · 2º trimestre", 210, 150)],
        "open_cycle": ("Ciclo de escuta · 3º trimestre", 12, 30),
        "response_rate": 0.8,
    },
    {
        "slug": DEMO_SCHOOL_SLUG,
        "name": "Escola Estadual Vila Esperança",
        "coordinators": [("Helena", "Prado")],
        "classrooms": [("SENAI", "2026")],
        "subjects": ["Desenvolvimento de Sistemas"],
        "teachers": [("Equipe", "Trilha", "Desenvolvimento de Sistemas")],
        "students_per_class": 8,
        "closed_cycles": [],
        "open_cycle": ("Aula-exemplo · escuta rápida", 1, 30),
        "response_rate": 0.0,
    },
)

FIRST_NAMES = (
    "Ana", "Bruno", "Carla", "Diego", "Eduarda", "Felipe", "Gabriela", "Henrique",
    "Isabela", "João", "Karina", "Lucas", "Mariana", "Nicolas", "Olívia", "Pedro",
    "Queren", "Rafaela", "Samuel", "Tainá", "Uriel", "Vitória", "Wesley", "Yasmin",
    "Alice", "Bernardo", "Clara", "Daniel", "Elisa", "Fábio", "Giovana", "Hugo",
    "Ingrid", "Júlia", "Kaique", "Larissa", "Miguel", "Natália", "Otávio", "Priscila",
)
LAST_NAMES = (
    "Almeida", "Barbosa", "Cardoso", "Duarte", "Esteves", "Fonseca", "Gomes",
    "Henriques", "Ibrahim", "Junqueira", "Lima", "Mendes", "Nunes", "Oliveira",
    "Pacheco", "Queiroz", "Rezende", "Santos", "Tavares", "Uchoa", "Valente",
    "Werneck", "Xavier", "Yamamoto", "Zanetti",
)
COMMENTS = (
    "As aulas práticas ajudaram muito a entender o conteúdo.",
    "Gostaria de mais tempo para tirar dúvidas antes das provas.",
    "As explicações no quadro ficaram mais claras neste bimestre.",
    "Os trabalhos em grupo deixaram a matéria mais leve.",
    "Senti falta de exemplos ligados ao nosso dia a dia.",
    "A professora retomou o conteúdo quando a turma ficou em dúvida.",
)
ANNOUNCEMENTS = (
    ("Reunião de pais e responsáveis", "A reunião do bimestre acontece na próxima quinta-feira, às 18h30, no auditório da escola. A presença de todos é importante."),
    ("Semana de provas e recuperação", "Confira no mural o calendário das avaliações da semana. A recuperação paralela acontece às terças e quintas, no contraturno."),
    ("Feira de ciências: inscrições abertas", "As equipes podem se inscrever até sexta-feira com a coordenação. Os projetos serão apresentados no pátio central."),
    ("Ajustes no horário das aulas", "A partir da próxima segunda-feira, a segunda aula começa às 7h20. O horário completo está afixado em cada sala."),
)
RANDOM = random.Random(20261206)


class Command(BaseCommand):
    help = "Limpa e popula um cenário escolar realista, incluindo a escola da apresentação."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset-all",
            action="store_true",
            help="Apaga os dados das tabelas geridas pelo Django e repovoa o cenário.",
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
                    "Cenário de apresentação recriado no Supabase Trilha. "
                    "Schema e migrations preservados; nenhum email enviado."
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
                "Cenário escolar criado no banco temporário; nenhuma mensagem foi enviada."
            )
        )

    # -- proteções ---------------------------------------------------------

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
        """Remove somente o cenário reservado por este comando."""
        slugs = [spec["slug"] for spec in SCHOOL_SPECS]
        User.objects.filter(email=SUPERUSER_EMAIL).delete()
        User.objects.filter(school__slug__in=slugs).delete()
        Classroom.objects.filter(school__slug__in=slugs).delete()
        Subject.objects.filter(school__slug__in=slugs).delete()
        School.objects.filter(slug__in=slugs).delete()
        Group.objects.filter(name__in=["Coordenação pedagógica", "Corpo docente"]).delete()

    # -- população ---------------------------------------------------------

    def _populate(self):
        today = timezone.localdate()
        now = timezone.now()
        ensure_default_questions()
        password_hash = make_password(PASSWORD)
        catalog = list(EvaluationQuestion.objects.filter(is_active=True).order_by("position", "id"))
        demo_question = self._demo_question()

        admin = self._create_users(
            [
                {
                    "email": SUPERUSER_EMAIL,
                    "first_name": "Eduardo",
                    "last_name": "Roque",
                    "role": User.Role.ADMIN,
                    "school": None,
                    "is_superuser": True,
                    "is_staff": True,
                }
            ],
            password_hash,
        )[0]

        stats = {"respostas": 0, "avaliacoes": 0, "participacoes": 0}
        for spec in SCHOOL_SPECS:
            stats = self._populate_school(
                spec, today, now, password_hash, catalog, demo_question, admin, stats
            )

        self._populate_support(admin, now)
        self.stdout.write(
            f"Escolas: {School.objects.count()}; usuários: {User.objects.count()}; "
            f"turmas: {Classroom.objects.count()}; disciplinas: {Subject.objects.count()}; "
            f"ciclos: {EvaluationPeriod.objects.count()}; "
            f"avaliações: {stats['avaliacoes']}; "
            f"participações: {stats['participacoes']}; "
            f"respostas anônimas: {stats['respostas']}; "
            f"comentários: {AnonymousComment.objects.count()}; "
            f"avisos: {Announcement.objects.count()}."
        )

    def _demo_question(self):
        question, _ = EvaluationQuestion.objects.update_or_create(
            key=DEMO_QUESTION_KEY,
            defaults={
                "text": DEMO_QUESTION_TEXT,
                "position": 99,
                "is_general": True,
                "is_active": False,
            },
        )
        return question

    def _create_users(self, rows, password_hash):
        users = [
            User(
                email=row["email"],
                password=password_hash,
                first_name=row["first_name"],
                last_name=row["last_name"],
                school=row.get("school"),
                role=row["role"],
                status=User.Status.ACTIVE,
                email_verified=True,
                is_active=True,
                is_staff=row.get("is_staff", False),
                is_superuser=row.get("is_superuser", False),
            )
            for row in rows
        ]
        return User.objects.bulk_create(users)

    def _populate_school(self, spec, today, now, password_hash, catalog, demo_question, admin, stats):
        school = School.objects.create(
            name=spec["name"],
            slug=spec["slug"],
            is_active=True,
            approval_status=School.ApprovalStatus.APPROVED,
            approved_at=now - timedelta(days=400),
            approved_by=admin,
            reminders_enabled=True,
            reminder_offsets=[7, 3, 1],
        )

        user_rows = [
            {
                "email": f"coordenacao.{first.lower()}@{spec['slug'].replace('apresentacao-', '')}.edu.br",
                "first_name": first,
                "last_name": last,
                "role": User.Role.COORDINATOR,
                "school": school,
            }
            for first, last in spec["coordinators"]
        ]
        user_rows += [
            {
                "email": f"{first.lower()}.{last.lower()}@{spec['slug'].replace('apresentacao-', '')}.edu.br",
                "first_name": first,
                "last_name": last,
                "role": User.Role.TEACHER,
                "school": school,
            }
            for first, last, _subject in spec["teachers"]
        ]
        student_rows = []
        for index in range(len(spec["classrooms"]) * spec["students_per_class"]):
            first = FIRST_NAMES[(index * 7 + len(spec["slug"])) % len(FIRST_NAMES)]
            last = LAST_NAMES[(index * 5 + 3) % len(LAST_NAMES)]
            student_rows.append(
                {
                    "email": f"aluno.{first.lower()}.{last.lower()}{index + 1}@{spec['slug'].replace('apresentacao-', '')}.edu.br",
                    "first_name": first,
                    "last_name": last,
                    "role": User.Role.STUDENT,
                    "school": school,
                }
            )
        users = self._create_users(user_rows + student_rows, password_hash)
        coordinators = users[: len(spec["coordinators"])]
        teachers = users[len(spec["coordinators"]): len(user_rows)]
        students = users[len(user_rows):]

        school.created_by = coordinators[0]
        school.save(update_fields=["created_by"])

        classrooms = Classroom.objects.bulk_create(
            [
                Classroom(school=school, name=name, academic_year=year)
                for name, year in spec["classrooms"]
            ]
        )
        subjects = Subject.objects.bulk_create(
            [Subject(school=school, name=name) for name in spec["subjects"]]
        )
        subject_by_name = {subject.name: subject for subject in subjects}

        enrollments = []
        for index, student in enumerate(students):
            classroom = classrooms[index // spec["students_per_class"]]
            enrollments.append(
                Enrollment(student=student, classroom=classroom, created_by=coordinators[0])
            )
        Enrollment.objects.bulk_create(enrollments)

        assignments = []
        for index, (first, last, subject_name) in enumerate(spec["teachers"]):
            assignments.append(
                TeachingAssignment(
                    teacher=teachers[index],
                    classroom=classrooms[index % len(classrooms)],
                    subject=subject_by_name[subject_name],
                    created_by=coordinators[0],
                )
            )
        assignments = TeachingAssignment.objects.bulk_create(assignments)

        cycles = []
        for name, start_offset, end_offset in spec["closed_cycles"]:
            cycles.append(
                (name, today - timedelta(days=start_offset), today - timedelta(days=end_offset))
            )
        name, start_offset, end_offset = spec["open_cycle"]
        cycles.append(
            (name, today - timedelta(days=start_offset), today + timedelta(days=end_offset))
        )
        periods = EvaluationPeriod.objects.bulk_create(
            [
                EvaluationPeriod(
                    school=school,
                    name=name,
                    starts_on=starts_on,
                    ends_on=ends_on,
                    is_published=True,
                    created_by=coordinators[0],
                )
                for name, starts_on, ends_on in cycles
            ]
        )
        for period in periods:
            default_selection(period)
        if school.slug == DEMO_SCHOOL_SLUG:
            demo_period = periods[0]
            EvaluationPeriodQuestion.objects.filter(period=demo_period).delete()
            EvaluationPeriodQuestion.objects.create(
                period=demo_period, question=demo_question, position=1
            )

        planned = [
            (period, assignment) for period in periods for assignment in assignments
        ]
        TeacherEvaluation.objects.bulk_create(
            [
                TeacherEvaluation(teaching_assignment=assignment, period=period)
                for period, assignment in planned
            ]
        )
        evaluations = list(
            TeacherEvaluation.objects.filter(period__school=school).select_related(
                "period", "teaching_assignment"
            )
        )
        evaluation_by_pair = {
            (evaluation.period_id, evaluation.teaching_assignment_id): evaluation
            for evaluation in evaluations
        }
        stats["avaliacoes"] += len(evaluations)

        enrollments_by_classroom = {}
        for enrollment in Enrollment.objects.filter(classroom__school=school):
            enrollments_by_classroom.setdefault(enrollment.classroom_id, []).append(
                enrollment.student_id
            )

        participations = []
        sheets = []
        sheet_meta = []
        demo_scores = {0: [4, 5, 4, 3, 4, 5], 1: [4, 5, 4]}
        for period, assignment in planned:
            evaluation = evaluation_by_pair[(period.pk, assignment.pk)]
            classmates = enrollments_by_classroom.get(assignment.classroom_id, [])
            if school.slug == DEMO_SCHOOL_SLUG:
                position = assignments.index(assignment)
                answering = classmates[: len(demo_scores.get(position, []))]
            elif evaluation.period.is_open:
                answering = classmates[: max(1, round(len(classmates) * spec["response_rate"]))]
            else:
                answering = classmates
            for student_id in answering:
                participations.append(
                    EvaluationParticipation(student_id=student_id, evaluation=evaluation)
                )
                sheets.append(AnonymousAnswerSheet(evaluation=evaluation))
                sheet_meta.append((period, assignment))
        EvaluationParticipation.objects.bulk_create(participations, ignore_conflicts=True)
        sheets = AnonymousAnswerSheet.objects.bulk_create(sheets)
        stats["participacoes"] += len(participations)

        answers = []
        demo_index = {}
        for sheet, (period, assignment) in zip(sheets, sheet_meta):
            if school.slug == DEMO_SCHOOL_SLUG:
                position = assignments.index(assignment)
                index = demo_index.get(position, 0)
                demo_index[position] = index + 1
                answers.append(
                    AnonymousAnswer(
                        sheet=sheet,
                        question=demo_question,
                        score=demo_scores[position][index],
                    )
                )
                continue
            for question in catalog:
                answers.append(
                    AnonymousAnswer(
                        sheet=sheet,
                        question=question,
                        score=RANDOM.choices([1, 2, 3, 4, 5], weights=[2, 6, 16, 44, 32])[0],
                    )
                )
        AnonymousAnswer.objects.bulk_create(answers)
        stats["respostas"] += len(answers)

        comments = []
        for evaluation in evaluations:
            for index in range(2):
                comments.append(
                    AnonymousComment(
                        evaluation=evaluation,
                        text=COMMENTS[(evaluation.pk + index) % len(COMMENTS)],
                        status=(
                            AnonymousComment.Status.APPROVED
                            if index == 0
                            else AnonymousComment.Status.PENDING
                        ),
                        moderated_by=coordinators[0] if index == 0 else None,
                        moderated_at=now if index == 0 else None,
                    )
                )
        AnonymousComment.objects.bulk_create(comments)

        ratings = []
        controls = []
        for month_offset in range(4):
            month = (today.replace(day=1) - timedelta(days=30 * month_offset)).replace(day=1)
            for student in students[: max(5, len(students) // 4)]:
                ratings.append(
                    CoordinatorRating(
                        school=school,
                        score=RANDOM.choices([1, 2, 3, 4, 5], weights=[1, 4, 16, 46, 33])[0],
                        month=month,
                    )
                )
        CoordinatorRating.objects.bulk_create(ratings)
        for student in students:
            controls.append(
                CoordinatorEvaluationControl(
                    student=student,
                    school=school,
                    next_available_at=now + timedelta(days=90),
                )
            )
        CoordinatorEvaluationControl.objects.bulk_create(controls)

        threads = FeedbackThread.objects.bulk_create(
            [
                FeedbackThread(
                    school=school,
                    coordinator=coordinators[index % len(coordinators)],
                    teacher=teacher,
                    title=f"Devolutiva do ciclo · {teacher.get_full_name()}",
                )
                for index, teacher in enumerate(teachers)
            ]
        )
        messages = []
        for thread, teacher in zip(threads, teachers):
            messages.append(
                FeedbackMessage(
                    thread=thread,
                    author=thread.coordinator,
                    text=(
                        "Olá! Compartilho os sinais agregados do ciclo: a turma destacou "
                        "clareza nas explicações e pediu mais tempo para dúvidas. "
                        "Vamos conversar sobre um ajuste na retomada dos conteúdos?"
                    ),
                )
            )
            messages.append(
                FeedbackMessage(
                    thread=thread,
                    author=teacher,
                    text=(
                        "Obrigado pela leitura. Vou reservar os últimos dez minutos de cada "
                        "aula para dúvidas e trazer o plano de retomada na próxima reunião."
                    ),
                )
            )
        FeedbackMessage.objects.bulk_create(messages)

        announcements = []
        for index, (title, body) in enumerate(ANNOUNCEMENTS[: 3 if school.slug != DEMO_SCHOOL_SLUG else 1]):
            announcements.append(
                Announcement(
                    school=school,
                    author=coordinators[index % len(coordinators)],
                    title=title,
                    body=body,
                    scope=Announcement.Scope.CLASSROOMS if index % 2 else Announcement.Scope.ALL,
                    published_at=now - timedelta(days=index * 3),
                )
            )
        announcements = Announcement.objects.bulk_create(announcements)
        for announcement in announcements:
            announcement.classrooms.set(classrooms)
        reads = [
            AnnouncementRead(announcement=announcement, student=student)
            for announcement in announcements
            for student in students[: max(1, len(students) // 2)]
        ]
        AnnouncementRead.objects.bulk_create(reads, ignore_conflicts=True)

        EmailDelivery.objects.bulk_create(
            [
                EmailDelivery(
                    user=teacher,
                    kind="evaluation_opened",
                    target_type="evaluation_period",
                    target_id=str(periods[-1].pk),
                    sent_at=now - timedelta(days=3),
                    status=EmailDelivery.Status.SENT,
                    last_attempt_at=now - timedelta(days=3),
                )
                for teacher in teachers
            ]
        )
        Invitation.objects.bulk_create(
            [
                Invitation(
                    email=f"convite.docente{index + 1}@{spec['slug'].replace('apresentacao-', '')}.edu.br",
                    school=school,
                    role=User.Role.TEACHER,
                    invited_by=coordinators[0],
                    token_hash=sha256(f"convite-{school.pk}-{index}".encode()).hexdigest(),
                    expires_at=now + timedelta(days=5),
                )
                for index in range(2)
            ]
        )
        AuditLog.objects.bulk_create(
            [
                AuditLog(
                    actor=coordinators[0],
                    action="evaluation_period_created",
                    object_type="evaluation_period",
                    object_id=str(period.pk),
                )
                for period in periods
            ]
        )
        return stats

    def _populate_support(self, admin, now):
        """Grupos, permissões e registro administrativo de apoio."""
        permissions = list(
            Permission.objects.filter(content_type__app_label="accounts").order_by("id")[:6]
        )
        if len(permissions) < 6:
            raise CommandError("As permissões padrão do Django ainda não foram criadas.")

        coordination_group = Group.objects.create(name="Coordenação pedagógica")
        coordination_group.permissions.add(*permissions)
        teaching_group = Group.objects.create(name="Corpo docente")
        teaching_group.permissions.add(*permissions[:2])

        coordinators = User.objects.filter(role=User.Role.COORDINATOR)
        teachers = User.objects.filter(role=User.Role.TEACHER)
        for coordinator in coordinators:
            coordinator.groups.add(coordination_group)
        for teacher in teachers:
            teacher.groups.add(teaching_group)

        content_type = ContentType.objects.get_for_model(School)
        LogEntry.objects.bulk_create(
            [
                LogEntry(
                    user=admin,
                    content_type=content_type,
                    object_id=str(school.pk),
                    object_repr=school.name,
                    action_flag=ADDITION,
                    change_message="Aprovação de cadastro da escola na TRILHA.",
                )
                for school in School.objects.all()
            ]
        )
