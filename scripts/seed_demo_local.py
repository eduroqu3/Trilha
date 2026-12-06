"""Cenário sintético para o banco de demonstração LOCAL (capturas e vídeos).

Este comando NUNCA deve rodar no Supabase Trilha. Ele recusa qualquer banco
cujo host não seja local ou cujo nome não comece por "trilha_demo". Não envia
email (o backend precisa ser console) e não altera o banco ativo.

Uso:
    $env:DATABASE_URL="postgresql://postgres@127.0.0.1:55432/trilha_demo"
    $env:EMAIL_BACKEND="django.core.mail.backends.console.EmailBackend"
    python scripts/seed_demo_local.py
"""
from datetime import date, timedelta
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")

import django  # noqa: E402

django.setup()

from django.db import connection, transaction  # noqa: E402
from django.utils import timezone  # noqa: E402

from accounts.cycle_config import default_selection  # noqa: E402
from accounts.evaluation_metrics import ensure_default_questions  # noqa: E402
from accounts.models import (  # noqa: E402
    AnonymousAnswer,
    AnonymousAnswerSheet,
    AnonymousComment,
    Announcement,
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

PASSWORD = "TrilhaDemo1!"
ADMIN_PASSWORD = "TrilhaAdmin1!"
SCHOOL_SLUG = "escola-horizonte-demo"
SCHOOL_NAME = "Escola Horizonte"

TEACHERS = [
    ("docente.marina@trilha.demo", "Marina", "Alves"),
    ("docente.rafael@trilha.demo", "Rafael", "Nunes"),
    ("docente.clara@trilha.demo", "Clara", "Prado"),
    ("docente.davi@trilha.demo", "Davi", "Moraes"),
    ("docente.elisa@trilha.demo", "Elisa", "Tavares"),
    ("docente.fabio@trilha.demo", "Fábio", "Ramos"),
]
STUDENT_NAMES = [
    ("Ana Beatriz", "Souza"), ("Bruno", "Lima"), ("Camila", "Rocha"), ("Diego", "Santos"),
    ("Eduarda", "Melo"), ("Felipe", "Castro"), ("Gabriela", "Dias"), ("Henrique", "Alves"),
    ("Isabela", "Freitas"), ("João Pedro", "Martins"), ("Larissa", "Gomes"), ("Matheus", "Barros"),
    ("Natália", "Campos"), ("Otávio", "Pereira"), ("Paula", "Andrade"), ("Rafaela", "Lopes"),
    ("Samuel", "Teixeira"), ("Tainá", "Oliveira"), ("Vitor Hugo", "Costa"), ("Yasmin", "Cardoso"),
    ("Arthur", "Mendes"), ("Beatriz", "Nogueira"), ("Caio", "Fernandes"), ("Débora", "Pinheiro"),
    ("Enzo", "Carvalho"), ("Fernanda", "Batista"), ("Gustavo", "Rezende"), ("Helena", "Siqueira"),
    ("Igor", "Vasconcelos"), ("Júlia", "Macedo"), ("Kaique", "Borges"), ("Lívia", "Fonseca"),
    ("Miguel", "Azevedo"), ("Nicole", "Farias"), ("Pedro Henrique", "Correia"), ("Queila", "Monteiro"),
    ("Renan", "Peixoto"), ("Sofia", "Araújo"), ("Thiago", "Nascimento"), ("Vitória", "Bezerra"),
    ("Wesley", "Cunha"), ("Xênia", "Pacheco"), ("Yuri", "Machado"), ("Zoe", "Figueiredo"),
    ("Alice", "Sampaio"), ("Bernardo", "Furtado"), ("Cecília", "Brandão"), ("Daniel", "Rios"),
]
COMMENTS = [
    "As atividades em grupo ajudaram a entender o conteúdo.",
    "Senti falta de mais exemplos antes dos exercícios.",
    "As explicações ficaram mais claras depois das revisões em aula.",
    "Os materiais de apoio foram úteis para estudar em casa.",
    "Gostei quando a aula conectou o tema com situações do dia a dia.",
    "O ritmo da aula foi adequado para acompanhar o conteúdo.",
]
PENDING_COMMENTS = [
    "A revisão antes da prova fez diferença para mim.",
    "Gostaria de mais tempo para tirar dúvidas no fim da aula.",
    "Os trabalhos em equipe deixaram o tema mais leve.",
]


def guard():
    settings = connection.settings_dict
    host = (settings.get("HOST") or "").lower()
    name = str(settings.get("NAME") or "")
    backend = os.getenv("EMAIL_BACKEND", "")
    if host not in {"127.0.0.1", "localhost", "::1"} or not name.startswith("trilha_demo"):
        raise SystemExit(
            f"Recusado: banco {name}@{host} não é o banco local de demonstração."
        )
    if backend != "django.core.mail.backends.console.EmailBackend":
        raise SystemExit(
            "Recusado: EMAIL_BACKEND precisa ser o backend de console nesta sessão."
        )
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_database(), inet_server_addr()::text")
        print("Banco de demonstração confirmado:", cursor.fetchone())


def reset():
    User.objects.filter(email__endswith="@trilha.demo").delete()
    for school in School.objects.filter(slug__in=[SCHOOL_SLUG, "escola-vila-nova-demo", "escola-campo-verde-demo"]):
        Classroom.objects.filter(school=school).delete()
        Subject.objects.filter(school=school).delete()
        school.delete()


def new_user(email, first, last, role, school=None, password=PASSWORD, **extra):
    return User.objects.create_user(
        email=email,
        password=password,
        first_name=first,
        last_name=last,
        school=school,
        role=role,
        status=User.Status.ACTIVE,
        email_verified=True,
        is_active=True,
        **extra,
    )


def add_sheet(evaluation, questions, scores):
    sheet = AnonymousAnswerSheet.objects.create(evaluation=evaluation)
    AnonymousAnswer.objects.bulk_create(
        [
            AnonymousAnswer(sheet=sheet, question=question, score=score)
            for question, score in zip(questions, scores)
        ]
    )


def main():
    guard()
    reset()
    today = timezone.localdate()
    now = timezone.now()

    admin = User.objects.create_superuser(
        email="admin@trilha.demo",
        password=ADMIN_PASSWORD,
        first_name="Administração",
        last_name="TRILHA",
    )
    school = School.objects.create(
        name=SCHOOL_NAME,
        slug=SCHOOL_SLUG,
        approval_status=School.ApprovalStatus.APPROVED,
        approved_at=now - timedelta(days=90),
        approved_by=admin,
        reminders_enabled=True,
        reminder_offsets=[7, 3, 0],
        last_reminder_run_at=now - timedelta(days=1),
    )
    coordinator = new_user("coordenacao@trilha.demo", "Helena", "Duarte", User.Role.COORDINATOR, school)
    school.created_by = coordinator
    school.save(update_fields=["created_by"])

    teachers = [new_user(email, first, last, User.Role.TEACHER, school) for email, first, last in TEACHERS]

    classrooms = [
        Classroom.objects.create(school=school, name=name, academic_year="2026")
        for name in ["1º Ano A", "1º Ano B", "2º Ano A", "2º Ano B", "3º Ano A", "3º Ano B"]
    ]
    subjects = [
        Subject.objects.create(school=school, name=name)
        for name in ["Matemática", "Língua Portuguesa", "Ciências", "História", "Geografia", "Artes"]
    ]

    students = []
    for index, (first, last) in enumerate(STUDENT_NAMES, start=1):
        students.append(new_user(f"aluno{index:02d}@trilha.demo", first, last, User.Role.STUDENT, school))

    enrollments = []
    for index, student in enumerate(students):
        enrollments.append(Enrollment(student=student, classroom=classrooms[index % 6], created_by=coordinator))
    Enrollment.objects.bulk_create(enrollments)

    plan = [
        (teachers[0], classrooms[0], subjects[0]),
        (teachers[0], classrooms[2], subjects[0]),
        (teachers[1], classrooms[1], subjects[1]),
        (teachers[1], classrooms[3], subjects[1]),
        (teachers[2], classrooms[4], subjects[2]),
        (teachers[2], classrooms[0], subjects[2]),
        (teachers[3], classrooms[5], subjects[3]),
        (teachers[3], classrooms[1], subjects[3]),
        (teachers[4], classrooms[2], subjects[4]),
        (teachers[4], classrooms[4], subjects[4]),
        (teachers[5], classrooms[3], subjects[5]),
        (teachers[5], classrooms[5], subjects[5]),
    ]
    assignments = [
        TeachingAssignment.objects.create(teacher=t, classroom=c, subject=s, created_by=coordinator)
        for t, c, s in plan
    ]

    ensure_default_questions()
    questions = list(EvaluationQuestion.objects.order_by("position", "id"))
    base_patterns = {
        "clarity": [5, 4, 5, 4, 5, 3, 4, 4],
        "organization": [4, 5, 4, 4, 3, 4, 5, 4],
        "learning_support": [4, 4, 5, 3, 4, 4, 4, 5],
        "communication": [5, 4, 4, 5, 4, 3, 4, 4],
        "overall": [5, 4, 5, 4, 4, 4, 5, 4],
    }

    current = EvaluationPeriod.objects.create(
        school=school,
        name="1º Ciclo · 2026",
        starts_on=today - timedelta(days=12),
        ends_on=today + timedelta(days=18),
        is_published=True,
        created_by=coordinator,
    )
    previous = EvaluationPeriod.objects.create(
        school=school,
        name="2º Ciclo · 2025",
        starts_on=today - timedelta(days=150),
        ends_on=today - timedelta(days=110),
        is_published=True,
        created_by=coordinator,
    )
    draft = EvaluationPeriod.objects.create(
        school=school,
        name="3º Ciclo · 2026",
        starts_on=today + timedelta(days=15),
        ends_on=today + timedelta(days=45),
        is_published=False,
        created_by=coordinator,
    )
    for period in (current, previous, draft):
        default_selection(period)

    # O ciclo rascunho já tem participantes escolhidos, prontos para a revisão.
    for assignment in assignments:
        TeacherEvaluation.objects.create(teaching_assignment=assignment, period=draft)

    for index, assignment in enumerate(assignments):
        cohort = list(Enrollment.objects.filter(classroom=assignment.classroom).select_related("student"))
        cohort = [enrollment.student for enrollment in cohort]
        evaluation = TeacherEvaluation.objects.create(teaching_assignment=assignment, period=current)
        responders = cohort if index != 11 else cohort[:3]
        if index == 7:
            responders = cohort[:5]
        if index == 5:
            # O primeiro aluno fica com uma avaliação pendente para a demonstração.
            responders = [student for student in cohort if student != students[0]]
        for position, student in enumerate(responders):
            EvaluationParticipation.objects.create(student=student, evaluation=evaluation)
            scores = [
                base_patterns[question.key][(position + index) % len(base_patterns[question.key])]
                for question in questions
            ]
            add_sheet(evaluation, questions, scores)
        for position in range(2):
            AnonymousComment.objects.create(
                evaluation=evaluation,
                text=COMMENTS[(index + position) % len(COMMENTS)],
                status=AnonymousComment.Status.APPROVED,
                moderated_by=coordinator,
                moderated_at=now - timedelta(days=2),
            )
        if index < 3:
            AnonymousComment.objects.create(
                evaluation=evaluation,
                text=PENDING_COMMENTS[index],
                status=AnonymousComment.Status.PENDING,
            )

        past = TeacherEvaluation.objects.create(teaching_assignment=assignment, period=previous)
        for position, student in enumerate(cohort):
            EvaluationParticipation.objects.create(student=student, evaluation=past)
            scores = [
                max(1, min(5, base_patterns[question.key][(position + index) % 8] - 1))
                for question in questions
            ]
            add_sheet(past, questions, scores)
        AnonymousComment.objects.create(
            evaluation=past,
            text=COMMENTS[index % len(COMMENTS)],
            status=AnonymousComment.Status.APPROVED,
            moderated_by=coordinator,
            moderated_at=now - timedelta(days=100),
        )

    AnonymousComment.objects.create(
        evaluation=TeacherEvaluation.objects.filter(period=current).first(),
        text="Comentário ocultado pela moderação por conter dados pessoais.",
        status=AnonymousComment.Status.HIDDEN,
        moderated_by=coordinator,
        moderated_at=now - timedelta(days=1),
    )

    for student in students[:8]:
        CoordinatorEvaluationControl.objects.create(
            student=student,
            school=school,
            next_available_at=now + timedelta(days=45),
        )
    for student in students[8:10]:
        CoordinatorEvaluationControl.objects.create(
            student=student,
            school=school,
            next_available_at=now - timedelta(days=1),
        )
    for offset in (2, 1, 0):
        month = (today.replace(day=1) - timedelta(days=offset * 30)).replace(day=1)
        for position in range(8):
            CoordinatorRating.objects.create(
                school=school,
                score=[5, 4, 4, 5, 3, 4, 5, 4][position],
                month=month,
            )

    thread_data = [
        (teachers[0], "Devolutiva · Clareza das explicações",
         "Marina, o ciclo trouxe sinal positivo sobre a clareza das explicações. Que tal começarmos a próxima unidade com um exemplo guiado?",
         "Combinado. Vou preparar um exemplo resolvido antes da atividade prática."),
        (teachers[2], "Devolutiva · Ritmo das atividades",
         "Clara, parte da turma pediu mais tempo para dúvidas. Podemos reservar os últimos minutos da aula para perguntas?",
         "Sim. Vou testar esse fechamento nas próximas duas aulas e trago como foi."),
        (teachers[4], "Devolutiva · Materiais de apoio",
         "Elisa, os materiais de apoio foram bem avaliados. Podemos compartilhar o modelo com o grupo de docentes?",
         "Claro. Deixo o roteiro revisado para a coordenação."),
    ]
    for teacher, title, first_text, reply in thread_data:
        thread = FeedbackThread.objects.create(school=school, coordinator=coordinator, teacher=teacher, title=title)
        FeedbackMessage.objects.create(thread=thread, author=coordinator, text=first_text)
        FeedbackMessage.objects.create(thread=thread, author=teacher, text=reply)

    announcements = [
        ("Ciclo de escuta aberto", "O 1º Ciclo de 2026 está aberto até o fim do mês. Sua participação ajuda a planejar as próximas aulas. As respostas são anônimas.", Announcement.Scope.ALL),
        ("Devolutivas em andamento", "As devolutivas pedagógicas deste ciclo já começaram. Cada professor recebe uma conversa individual a partir dos resultados agregados.", Announcement.Scope.CLASSROOMS),
        ("Resultados do ciclo anterior", "Os resultados do 2º Ciclo de 2025 estão disponíveis para a coordenação. Lembre-se: abaixo de cinco respostas, o sistema não exibe indicadores.", Announcement.Scope.STUDENTS),
    ]
    for index, (title, body, scope) in enumerate(announcements):
        announcement = Announcement.objects.create(
            school=school,
            author=coordinator,
            title=title,
            body=body,
            scope=scope,
            published_at=now - timedelta(days=index * 3),
        )
        if scope != Announcement.Scope.STUDENTS:
            announcement.classrooms.set(classrooms[:3])
        if scope != Announcement.Scope.CLASSROOMS:
            announcement.students.set(students[:8])

    EmailDelivery.objects.bulk_create(
        [
            EmailDelivery(
                user=student,
                kind="lembrete_ciclo",
                target_type="ciclo",
                target_id=str(current.pk),
                sent_at=now - timedelta(days=1),
                status=EmailDelivery.Status.SENT,
                last_attempt_at=now - timedelta(days=1),
            )
            for student in students
        ]
    )
    EmailDelivery.objects.create(
        user=students[0],
        kind="lembrete_ciclo",
        target_type="ciclo",
        target_id="previa",
        status=EmailDelivery.Status.FAILED,
        error_message="Remetente em validação.",
        last_attempt_at=now - timedelta(hours=3),
    )

    Invitation.objects.create(
        email="professor.novo@trilha.demo",
        school=school,
        role=User.Role.TEACHER,
        invited_by=coordinator,
        token_hash="a" * 64,
        expires_at=now + timedelta(days=7),
    )

    AuditLog.objects.bulk_create(
        [
            AuditLog(actor=coordinator, action="ciclo_publicado", object_type="ciclo", object_id=str(current.pk)),
            AuditLog(actor=coordinator, action="comentario_moderado", object_type="comentario", object_id="exemplo"),
            AuditLog(actor=coordinator, action="devolutiva_aberta", object_type="devolutiva", object_id="exemplo"),
        ]
    )

    pending = School.objects.create(
        name="Escola Vila Nova",
        slug="escola-vila-nova-demo",
        approval_status=School.ApprovalStatus.PENDING,
        created_at=now - timedelta(days=2),
    )
    pending_coordinator = new_user("coordenacao.vilanova@trilha.demo", "Marcos", "Pires", User.Role.COORDINATOR, pending)
    pending.created_by = pending_coordinator
    pending.save(update_fields=["created_by"])

    rejected = School.objects.create(
        name="Escola Campo Verde",
        slug="escola-campo-verde-demo",
        approval_status=School.ApprovalStatus.REJECTED,
        review_note="Cadastro incompleto: falta confirmação do email institucional.",
        approved_at=now - timedelta(days=6),
        approved_by=admin,
    )

    print(
        f"OK: 1 escola demo, {len(students)} alunos, {len(teachers)} docentes, "
        f"{TeacherEvaluation.objects.count()} avaliações, "
        f"{AnonymousAnswerSheet.objects.count()} conjuntos de respostas, "
        f"{AnonymousComment.objects.count()} comentários."
    )


if __name__ == "__main__":
    with transaction.atomic():
        main()
