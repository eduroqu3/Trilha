from datetime import timedelta
from uuid import uuid4

from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from . import presentation as activity
from .models import (
    AnonymousAnswer,
    AnonymousAnswerSheet,
    Classroom,
    Enrollment,
    EvaluationParticipation,
    EvaluationPeriod,
    EvaluationPeriodQuestion,
    EvaluationQuestion,
    School,
    Subject,
    TeacherEvaluation,
    TeachingAssignment,
    User,
)

HTTPS_BASE = "https://trilha.exemplo.test"


def _user(email, role, school, first_name="Pessoa"):
    return User.objects.create_user(
        email=email,
        password="SenhaSegura123!",
        first_name=first_name,
        last_name="Teste",
        school=school,
        role=role,
        status=User.Status.ACTIVE,
        email_verified=True,
    )


class PresentationActivityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.demo_school = School.objects.create(
            name="Escola de demonstração", slug="apresentacao-escola-teste"
        )
        cls.real_school = School.objects.create(
            name="Escola real", slug="escola-real-teste"
        )
        cls.coordinator = _user(
            "coord@example.test", User.Role.COORDINATOR, cls.demo_school
        )
        cls.demo_school.created_by = cls.coordinator
        cls.demo_school.save(update_fields=["created_by"])

        cls.teacher = _user("docente@example.test", User.Role.TEACHER, cls.demo_school, "Rafael")
        cls.student = _user("aluno@example.test", User.Role.STUDENT, cls.demo_school, "Marina")
        cls.admin = User.objects.create_superuser(
            email="super@example.test", password="SenhaSegura123!", first_name="Super"
        )
        cls.plain_admin = _user("admin-comum@example.test", User.Role.ADMIN, None, "Admin")

        cls.classroom = Classroom.objects.create(
            school=cls.demo_school, name="9º ano A", academic_year="2026"
        )
        cls.subject = Subject.objects.create(school=cls.demo_school, name="Matemática")
        cls.assignment = TeachingAssignment.objects.create(
            teacher=cls.teacher, classroom=cls.classroom, subject=cls.subject
        )
        Enrollment.objects.create(student=cls.student, classroom=cls.classroom)
        cls.question = EvaluationQuestion.objects.create(
            key="apresentacao_clareza",
            text=(
                "Durante seus anos escolares e acadêmicos, o quanto sua opinião e "
                "posicionamento foram levados em conta pelas instituições?"
            ),
            position=1,
            is_general=True,
            is_active=False,
        )
        today = timezone.localdate()
        cls.period = EvaluationPeriod.objects.create(
            school=cls.demo_school,
            name="Aula-exemplo da apresentação",
            starts_on=today - timedelta(days=1),
            ends_on=today + timedelta(days=15),
        )
        EvaluationPeriodQuestion.objects.create(
            period=cls.period, question=cls.question, position=1
        )
        cls.evaluation = TeacherEvaluation.objects.create(
            teaching_assignment=cls.assignment, period=cls.period
        )

        # Cenário fora da demonstração: nunca deve ser alcançável.
        cls.real_coordinator = _user(
            "coord-real@example.test", User.Role.COORDINATOR, cls.real_school
        )
        cls.real_teacher = _user(
            "docente-real@example.test", User.Role.TEACHER, cls.real_school, "Helena"
        )
        real_classroom = Classroom.objects.create(
            school=cls.real_school, name="7º ano B", academic_year="2026"
        )
        real_subject = Subject.objects.create(school=cls.real_school, name="História")
        real_assignment = TeachingAssignment.objects.create(
            teacher=cls.real_teacher, classroom=real_classroom, subject=real_subject
        )
        cls.real_period = EvaluationPeriod.objects.create(
            school=cls.real_school,
            name="Ciclo institucional",
            starts_on=today - timedelta(days=1),
            ends_on=today + timedelta(days=15),
        )
        EvaluationPeriodQuestion.objects.create(
            period=cls.real_period, question=cls.question, position=1
        )
        cls.real_evaluation = TeacherEvaluation.objects.create(
            teaching_assignment=real_assignment, period=cls.real_period
        )

    def setUp(self):
        activity.clear_activity()
        self.panel_url = reverse("accounts:presentation_panel")
        self.open_url = reverse("accounts:presentation_open")

    # -- auxiliares ---------------------------------------------------------

    def open_session(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            self.open_url,
            {
                "escola": self.demo_school.pk,
                "ciclo": self.period.pk,
                "vinculo": self.evaluation.pk,
            },
        )
        self.assertEqual(response.status_code, 302)
        state = activity.load_state()
        self.assertTrue(state.get("session_id"), "A sessão de apresentação não foi aberta.")
        return state, state["token"]

    def join_url(self, token=None):
        token = token or activity.load_state()["token"]
        return reverse("accounts:presentation_join", args=[token])

    def add_responses(self, count, score=4):
        for _ in range(count):
            participant = User.objects.create(
                email=f"participante-{uuid4().hex}@apresentacao.invalid",
                first_name="Participante",
                last_name="da demonstração",
                school=self.demo_school,
                role=User.Role.STUDENT,
                status=User.Status.ACTIVE,
                email_verified=True,
            )
            EvaluationParticipation.objects.create(
                student=participant, evaluation=self.evaluation
            )
            sheet = AnonymousAnswerSheet.objects.create(evaluation=self.evaluation)
            AnonymousAnswer.objects.create(
                sheet=sheet, question=self.question, score=score
            )

    # -- autorização --------------------------------------------------------

    def test_only_superuser_reaches_the_control_panel(self):
        for user in (self.coordinator, self.teacher, self.student, self.plain_admin):
            with self.subTest(role=user.role, superuser=user.is_superuser):
                self.client.force_login(user)
                self.assertEqual(self.client.get(self.panel_url).status_code, 404)
                self.assertEqual(
                    self.client.post(
                        self.open_url,
                        {
                            "escola": self.demo_school.pk,
                            "ciclo": self.period.pk,
                            "vinculo": self.evaluation.pk,
                        },
                    ).status_code,
                    404,
                )
        self.assertFalse(activity.load_state())

        self.client.logout()
        anonymous = self.client.get(self.panel_url)
        self.assertEqual(anonymous.status_code, 302)
        self.assertIn(reverse("accounts:login"), anonymous["Location"])

        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(self.panel_url).status_code, 200)

    def test_participant_link_never_opens_the_internal_area(self):
        _, token = self.open_session()
        client = Client()
        response = client.get(self.join_url(token))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(client.session.get("_auth_user_id"))
        self.assertEqual(client.get(reverse("accounts:dashboard")).status_code, 302)

    # -- seleção e isolamento ----------------------------------------------

    def test_open_rejects_non_demo_school_cycle_and_assignment(self):
        self.client.force_login(self.admin)
        attempts = (
            {"escola": self.real_school.pk, "ciclo": self.real_period.pk, "vinculo": self.real_evaluation.pk},
            {"escola": self.demo_school.pk, "ciclo": self.real_period.pk, "vinculo": self.real_evaluation.pk},
            {"escola": self.demo_school.pk, "ciclo": self.period.pk, "vinculo": self.real_evaluation.pk},
        )
        for payload in attempts:
            with self.subTest(payload=payload):
                self.client.post(self.open_url, payload)
                self.assertFalse(activity.load_state())

    def test_open_rejects_closed_or_unpublished_cycle(self):
        self.period.ends_on = timezone.localdate() - timedelta(days=2)
        self.period.save(update_fields=["ends_on"])
        self.client.force_login(self.admin)
        self.client.post(
            self.open_url,
            {
                "escola": self.demo_school.pk,
                "ciclo": self.period.pk,
                "vinculo": self.evaluation.pk,
            },
        )
        self.assertFalse(activity.load_state())

        self.period.ends_on = timezone.localdate() + timedelta(days=5)
        self.period.is_published = False
        self.period.save(update_fields=["ends_on", "is_published"])
        self.client.post(
            self.open_url,
            {
                "escola": self.demo_school.pk,
                "ciclo": self.period.pk,
                "vinculo": self.evaluation.pk,
            },
        )
        self.assertFalse(activity.load_state())

    # -- token, validade e revogação ---------------------------------------

    def test_token_is_random_and_short_lived(self):
        state, token = self.open_session()
        self.assertGreaterEqual(len(token), 32)
        self.assertNotEqual(token, str(self.evaluation.pk))
        opened_at = activity.state_datetime(state["opened_at"])
        expires_at = activity.state_datetime(state["expires_at"])
        self.assertEqual(
            expires_at - opened_at, timedelta(minutes=activity.TOKEN_TTL_MINUTES)
        )
        second_state, second_token = self.open_session()
        self.assertNotEqual(token, second_token)
        self.assertNotEqual(state["session_id"], second_state["session_id"])

    def test_wrong_token_is_rejected(self):
        self.open_session()
        self.assertEqual(
            Client().get(reverse("accounts:presentation_join", args=["token-invalido"])).status_code,
            410,
        )

    def test_expired_token_is_rejected(self):
        state, token = self.open_session()
        state["expires_at"] = (timezone.now() - timedelta(minutes=1)).isoformat()
        activity.save_state(state)
        response = Client().get(self.join_url(token))
        self.assertEqual(response.status_code, 410)
        self.assertContains(response, "tempo desta atividade terminou", status_code=410)

    def test_closed_session_blocks_new_entries_and_answers(self):
        state, token = self.open_session()
        client = Client()
        self.assertEqual(client.get(self.join_url(token)).status_code, 200)
        self.client.post(reverse("accounts:presentation_close"))
        closed_state = activity.load_state()
        self.assertTrue(closed_state.get("closed_at"))

        response = client.get(self.join_url(token))
        self.assertEqual(response.status_code, 410)
        self.assertContains(response, "encerrada", status_code=410)
        self.assertEqual(
            client.post(self.join_url(token), {"score": "5"}).status_code, 410
        )
        self.assertFalse(
            EvaluationParticipation.objects.filter(evaluation=self.evaluation).exists()
        )

    def test_rotating_the_qr_invalidates_the_previous_link(self):
        state, first_token = self.open_session()
        self.client.post(reverse("accounts:presentation_rotate"))
        second_token = activity.load_state()["token"]
        self.assertNotEqual(first_token, second_token)
        self.assertEqual(Client().get(self.join_url(first_token)).status_code, 410)
        self.assertEqual(Client().get(self.join_url(second_token)).status_code, 200)

    @override_settings(PUBLIC_BASE_URL="http://127.0.0.1:8000")
    def test_qr_requires_a_public_https_address(self):
        self.open_session()
        panel = self.client.get(self.panel_url)
        self.assertContains(panel, "QR Code está temporariamente indisponível")
        self.assertNotContains(panel, "Endereço público validado")
        self.assertNotContains(panel, "PUBLIC_BASE_URL")
        self.assertNotContains(panel, "127.0.0.1")
        self.assertNotContains(panel, 'class="apresentacao-qr-image"')

    @override_settings(PUBLIC_BASE_URL=HTTPS_BASE)
    def test_qr_uses_the_validated_https_address(self):
        _, token = self.open_session()
        panel = self.client.get(self.panel_url)
        self.assertContains(panel, f"{HTTPS_BASE}/conta/apresentacao/{token}/")
        self.assertContains(panel, 'class="apresentacao-qr-image"')
        self.assertContains(panel, "aria-label=\"Ampliar QR Code em tela cheia\"")
        self.assertContains(panel, "apresentacao-qr-dialog")
        self.assertTrue(panel.context["join_url"].startswith(f"{HTTPS_BASE}/"))
        self.assertNotIn("127.0.0.1", panel.context["join_url"])

    def test_qr_svg_uses_high_contrast_and_a_large_quiet_zone(self):
        self.open_session()
        svg = activity.qr_svg(f"{HTTPS_BASE}/participar")
        self.assertIn('transform="scale(10)"', svg)
        self.assertRegex(svg, r'<svg viewBox="0 0 \d+ \d+" width="\d+" height="\d+"')
        self.assertRegex(svg, r'width="\d+" height="\d+"')
        self.assertIn('fill="#fff"', svg)
        self.assertIn('stroke="#000"', svg)

    # -- duplicidade por navegador ----------------------------------------

    def test_each_browser_answers_only_once(self):
        _, token = self.open_session()
        first = Client()
        first.get(self.join_url(token))
        first.post(self.join_url(token), {"score": "5"})
        first.post(self.join_url(token), {"score": "1"})

        again = first.get(self.join_url(token))
        self.assertContains(again, "Obrigado por participar")
        self.assertNotContains(again, 'name="score"')
        self.assertEqual(
            EvaluationParticipation.objects.filter(evaluation=self.evaluation).count(), 1
        )
        self.assertEqual(
            AnonymousAnswerSheet.objects.filter(evaluation=self.evaluation).count(), 1
        )

        second = Client()
        second.post(self.join_url(token), {"score": "3"})
        self.assertEqual(
            EvaluationParticipation.objects.filter(evaluation=self.evaluation).count(), 2
        )

    def test_invalid_score_is_not_recorded(self):
        _, token = self.open_session()
        client = Client()
        response = client.post(self.join_url(token), {"score": "9"})
        self.assertContains(response, "Escolha uma nota de 1 a 5")
        self.assertFalse(
            EvaluationParticipation.objects.filter(evaluation=self.evaluation).exists()
        )

    # -- anonimato ---------------------------------------------------------

    def test_answer_content_is_not_linked_to_the_participant(self):
        _, token = self.open_session()
        client = Client()
        client.post(self.join_url(token), {"score": "4"})

        participation = EvaluationParticipation.objects.get(evaluation=self.evaluation)
        participant = participation.student
        self.assertTrue(participant.email.endswith("@apresentacao.invalid"))
        self.assertEqual(participant.first_name, "Participante")
        self.assertFalse(participant.has_usable_password())

        sheet_fields = {field.name for field in AnonymousAnswerSheet._meta.fields}
        answer_fields = {field.name for field in AnonymousAnswer._meta.fields}
        self.assertNotIn("student", sheet_fields)
        self.assertNotIn("participation", sheet_fields)
        self.assertNotIn("student", answer_fields)
        self.assertNotIn("created_at", sheet_fields)
        self.assertEqual(AnonymousAnswerSheet.objects.filter(evaluation=self.evaluation).count(), 1)
        self.assertFalse(
            AnonymousAnswer.objects.filter(
                sheet__evaluation=self.evaluation, score=None
            ).exists()
        )

        page = client.get(self.join_url(token)).content.decode()
        for personal in (participant.email, self.student.email, "Marina"):
            self.assertNotIn(personal, page)

    def test_join_form_has_no_personal_or_free_text_fields(self):
        _, token = self.open_session()
        page = Client().get(self.join_url(token)).content.decode()
        self.assertIn('name="score"', page)
        self.assertNotIn('name="comment"', page)
        self.assertNotIn('name="email"', page)
        self.assertNotIn('name="name"', page)
        self.assertNotIn('name="phone"', page)
        self.assertNotIn("<textarea", page)
        self.assertIn("Sua opinião importa", page)
        self.assertNotIn("A escola, o ciclo e o vínculo", page)
        self.assertNotIn("contas temporárias são pseudônimas", page)

    # -- limiar ------------------------------------------------------------

    def test_results_stay_hidden_below_five_and_release_at_five(self):
        self.open_session()
        self.add_responses(4)
        panel = self.client.get(self.panel_url)
        self.assertContains(panel, "Amostra protegida")
        self.assertNotContains(panel, "Nota 4")
        self.assertNotContains(panel, "Média geral do grupo")

        self.add_responses(1, score=5)
        panel = self.client.get(self.panel_url)
        self.assertContains(panel, "RESULTADO DO CICLO")
        self.assertContains(panel, "Média geral do ciclo")
        self.assertNotContains(panel, "Média geral do grupo")
        self.assertNotContains(panel, "Carregar vínculos")
        self.assertContains(panel, 'class="apresentacao-seletor" data-auto-submit')
        self.assertContains(panel, "9º ano A · Matemática")
        self.assertNotContains(panel, "Turma: 9º ano A")
        self.assertNotContains(panel, "Disciplina: Matemática")
        self.assertNotContains(panel, "Professor: Rafael")
        self.assertContains(panel, "Nota 4")
        self.assertEqual(panel.context["metrics"]["average"], 4.2)
        self.assertEqual(panel.context["metrics"]["response_count"], 5)

    def test_participant_page_releases_the_aggregate_only_after_five(self):
        _, token = self.open_session()
        client = Client()
        client.post(self.join_url(token), {"score": "4"})
        hidden = client.get(self.join_url(token))
        self.assertContains(hidden, "Aguarde o mínimo de 5 avaliações")
        self.assertContains(hidden, "atualize esta página")

        self.add_responses(4, score=4)
        released = client.get(self.join_url(token))
        self.assertContains(released, "Resultado do grupo")
        self.assertContains(released, "Nota 4")

    def test_participant_scale_has_requested_endpoints(self):
        _, token = self.open_session()
        page = Client().get(self.join_url(token)).content.decode()
        self.assertIn("1 = Nenhuma vez", page)
        self.assertIn("5 = Muitas vezes", page)

    # -- limpeza -----------------------------------------------------------

    def test_cleanup_removes_only_temporary_records_of_the_activity(self):
        _, token = self.open_session()
        Client().post(self.join_url(token), {"score": "5"})
        other_sheet = AnonymousAnswerSheet.objects.create(evaluation=self.real_evaluation)
        AnonymousAnswer.objects.create(
            sheet=other_sheet, question=self.question, score=4
        )
        participant_ids = User.objects.filter(
            email__endswith="@apresentacao.invalid"
        ).values_list("pk", flat=True)

        self.client.post(reverse("accounts:presentation_cleanup"))
        self.assertFalse(
            EvaluationParticipation.objects.filter(evaluation=self.evaluation).exists()
        )
        self.assertFalse(
            AnonymousAnswerSheet.objects.filter(evaluation=self.evaluation).exists()
        )
        self.assertFalse(User.objects.filter(pk__in=list(participant_ids)).exists())
        self.assertTrue(User.objects.filter(pk=self.student.pk).exists())
        self.assertTrue(AnonymousAnswerSheet.objects.filter(pk=other_sheet.pk).exists())

    def test_audit_log_keeps_the_admin_without_participant_identity(self):
        self.open_session()
        event = self.admin.audit_events.filter(action="presentation_activity_opened").first()
        self.assertIsNotNone(event)
        self.assertNotIn("participante", event.object_id)
