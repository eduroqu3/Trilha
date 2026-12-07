import uuid

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


DEFAULT_QUESTIONNAIRE_INSTRUCTIONS = (
    "Leia cada afirmação pensando nas aulas deste ciclo. Escolha de 1 (discordo) "
    "a 5 (concordo) ou “Não se aplica”. O comentário é opcional, anônimo e "
    "revisado antes de qualquer exibição."
)


class School(models.Model):
    class ApprovalStatus(models.TextChoices):
        PENDING = "pending", "Aguardando aprovação"
        APPROVED = "approved", "Aprovada"
        REJECTED = "rejected", "Recusada"

    name = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True)
    is_active = models.BooleanField(default=True)
    approval_status = models.CharField(
        max_length=12, choices=ApprovalStatus.choices, default=ApprovalStatus.APPROVED
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey("User", null=True, blank=True, on_delete=models.SET_NULL, related_name="approved_schools")
    review_note = models.CharField(max_length=300, blank=True)
    address_street = models.CharField("Logradouro", max_length=160, blank=True)
    address_number = models.CharField("Número", max_length=20, blank=True)
    address_complement = models.CharField("Complemento", max_length=80, blank=True)
    address_district = models.CharField("Bairro", max_length=80, blank=True)
    address_city = models.CharField("Cidade", max_length=80, blank=True)
    address_state = models.CharField("UF", max_length=2, blank=True)
    address_postal_code = models.CharField("CEP", max_length=9, blank=True)
    created_by = models.ForeignKey("User", null=True, blank=True, on_delete=models.SET_NULL, related_name="owned_schools")
    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_by = models.ForeignKey("User", null=True, blank=True, on_delete=models.SET_NULL, related_name="deleted_schools")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        db_table = "escola_escolas"
        verbose_name = "escola"
        verbose_name_plural = "escolas"
        indexes = [
            models.Index(fields=["approval_status", "is_active"], name="school_approval_active_idx"),
        ]

    def __str__(self):
        return self.name

    def is_owned_by(self, user):
        return bool(user and user.is_authenticated and self.created_by_id == user.pk and user.role == User.Role.COORDINATOR)

    @property
    def is_pending_approval(self):
        return self.approval_status == self.ApprovalStatus.PENDING

    @property
    def is_rejected(self):
        return self.approval_status == self.ApprovalStatus.REJECTED

    @property
    def address_summary(self):
        street = self.address_street or ""
        if self.address_street and self.address_number:
            street = f"{self.address_street}, {self.address_number}"
        elif self.address_number:
            street = self.address_number
        city = " / ".join(part for part in (self.address_city, self.address_state) if part)
        parts = [part for part in (street, self.address_complement, self.address_district, city, self.address_postal_code) if part]
        return " · ".join(parts)

    @property
    def has_address(self):
        return any(
            (
                self.address_street,
                self.address_number,
                self.address_complement,
                self.address_district,
                self.address_city,
                self.address_state,
                self.address_postal_code,
            )
        )

class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("O email é obrigatório.")
        user = self.model(email=self.normalize_email(email), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def get_by_natural_key(self, username):
        return self.select_related("school").get(email__iexact=username)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", User.Role.ADMIN)
        extra_fields.setdefault("status", User.Status.ACTIVE)
        extra_fields.setdefault("email_verified", True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        ADMIN = "admin", "Administração da TRILHA"
        COORDINATOR = "coordinator", "Coordenação"
        TEACHER = "teacher", "Professor"
        STUDENT = "student", "Aluno"

    class Status(models.TextChoices):
        PENDING = "pending", "Convite pendente"
        ACTIVE = "active", "Ativa"
        DISABLED = "disabled", "Desativada"

    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100, blank=True)
    school = models.ForeignKey(School, null=True, blank=True, on_delete=models.PROTECT, related_name="users")
    role = models.CharField(max_length=20, choices=Role.choices)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    email_verified = models.BooleanField(default=False)
    must_change_password = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        ordering = ["first_name", "last_name", "email"]
        db_table = "escola_usuarios"
        indexes = [
            models.Index(fields=["school", "role", "last_name", "first_name"], name="user_school_role_name_idx"),
        ]

    def __str__(self):
        return self.email

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    def can_authenticate(self):
        if self.role == self.Role.ADMIN or self.is_superuser:
            return self.is_active and self.status == self.Status.ACTIVE and self.email_verified
        return self.is_active and self.status == self.Status.ACTIVE and self.email_verified and bool(self.school_id and self.school.is_active)


class Classroom(models.Model):
    school = models.ForeignKey(School, on_delete=models.PROTECT, related_name="classrooms")
    name = models.CharField(max_length=80)
    academic_year = models.CharField(max_length=9)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["academic_year", "name"]
        db_table = "escola_turmas"
        constraints = [models.UniqueConstraint(fields=["school", "name", "academic_year"], name="unique_school_classroom_year")]
        indexes = [models.Index(fields=["school", "is_active"], name="classroom_school_active_idx")]
        verbose_name = "turma"
        verbose_name_plural = "turmas"

    def __str__(self):
        return f"{self.name} · {self.academic_year}"


class Subject(models.Model):
    school = models.ForeignKey(School, on_delete=models.PROTECT, related_name="subjects")
    name = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        db_table = "escola_disciplinas"
        constraints = [models.UniqueConstraint(fields=["school", "name"], name="unique_school_subject_name")]
        indexes = [models.Index(fields=["school", "is_active"], name="subject_school_active_idx")]
        verbose_name = "disciplina"
        verbose_name_plural = "disciplinas"

    def __str__(self):
        return self.name


class Enrollment(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="enrollments")
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name="enrollments")
    created_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name="created_enrollments")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["classroom__name", "student__last_name", "student__first_name"]
        db_table = "escola_matriculas"
        constraints = [models.UniqueConstraint(fields=["student", "classroom"], name="unique_student_classroom_enrollment")]
        verbose_name = "matrícula"
        verbose_name_plural = "matrículas"

    def __str__(self):
        return f"{self.student} · {self.classroom}"


class TeachingAssignment(models.Model):
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name="teaching_assignments")
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name="teaching_assignments")
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="teaching_assignments")
    created_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name="created_teaching_assignments")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["classroom__name", "subject__name", "teacher__last_name", "teacher__first_name"]
        db_table = "escola_vinculos_docencia"
        constraints = [models.UniqueConstraint(fields=["teacher", "classroom", "subject"], name="unique_teacher_class_subject")]
        verbose_name = "vínculo de ensino"
        verbose_name_plural = "vínculos de ensino"

    def __str__(self):
        return f"{self.teacher} · {self.subject} · {self.classroom}"


class EvaluationPeriod(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="evaluation_periods")
    name = models.CharField(max_length=120)
    starts_on = models.DateField()
    ends_on = models.DateField()
    is_published = models.BooleanField(default=True)
    questionnaire_instructions = models.TextField(default=DEFAULT_QUESTIONNAIRE_INSTRUCTIONS)
    created_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name="created_evaluation_periods")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-starts_on", "name"]
        db_table = "avaliacao_periodos"
        indexes = [
            models.Index(fields=["school", "is_published", "starts_on"], name="period_school_pub_start_idx"),
        ]
        verbose_name = "ciclo de avaliação"
        verbose_name_plural = "ciclos de avaliação"

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.ends_on and self.starts_on and self.ends_on < self.starts_on:
            raise ValidationError({"ends_on": "A data final deve ser igual ou posterior à inicial."})

    @property
    def is_open(self):
        if not self.is_published:
            return False
        today = timezone.localdate()
        return self.starts_on <= today <= self.ends_on

    @property
    def is_scheduled(self):
        return self.is_published and self.starts_on > timezone.localdate()

    @property
    def is_closed(self):
        return self.is_published and self.ends_on < timezone.localdate()

    @property
    def has_started(self):
        return self.starts_on <= timezone.localdate()

    @property
    def response_count(self):
        return self.teacher_evaluations.filter(answer_sheets__isnull=False).distinct().count()

    def questions(self):
        return [selection.question for selection in self.question_selection.select_related("question")]

    def __str__(self):
        return self.name


class EvaluationPeriodQuestion(models.Model):
    """Perguntas escolhidas para um ciclo, preservando o histórico de cada questionário."""

    period = models.ForeignKey(EvaluationPeriod, on_delete=models.CASCADE, related_name="question_selection")
    question = models.ForeignKey("EvaluationQuestion", on_delete=models.PROTECT, related_name="period_selections")
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]
        db_table = "avaliacao_ciclo_perguntas"
        constraints = [models.UniqueConstraint(fields=["period", "question"], name="unique_period_question_selection")]
        verbose_name = "pergunta do ciclo"
        verbose_name_plural = "perguntas do ciclo"

    def __str__(self):
        return f"{self.period} · {self.question}"


class EvaluationQuestion(models.Model):
    key = models.SlugField(max_length=50, unique=True)
    text = models.CharField(max_length=240)
    position = models.PositiveSmallIntegerField(default=0)
    is_general = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["position", "id"]
        db_table = "avaliacao_perguntas"
        verbose_name = "pergunta de avaliação"
        verbose_name_plural = "perguntas de avaliação"

    def __str__(self):
        return self.text


class TeacherEvaluation(models.Model):
    teaching_assignment = models.ForeignKey(TeachingAssignment, on_delete=models.CASCADE, related_name="evaluations")
    period = models.ForeignKey(EvaluationPeriod, on_delete=models.CASCADE, related_name="teacher_evaluations")

    class Meta:
        ordering = ["teaching_assignment__classroom__name", "teaching_assignment__subject__name"]
        db_table = "avaliacao_avaliacoes_docentes"
        constraints = [models.UniqueConstraint(fields=["teaching_assignment", "period"], name="unique_assignment_period_evaluation")]
        indexes = [
            models.Index(fields=["period", "teaching_assignment"], name="eval_period_assignment_idx"),
        ]
        verbose_name = "avaliação de professor"
        verbose_name_plural = "avaliações de professores"

    def __str__(self):
        assignment = self.teaching_assignment
        return f"{assignment.teacher} · {assignment.subject} · {assignment.classroom} · {self.period}"


class EvaluationParticipation(models.Model):
    """Controle de resposta única; não aponta para registros de conteúdo anônimo."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="evaluation_participations")
    evaluation = models.ForeignKey(TeacherEvaluation, on_delete=models.CASCADE, related_name="participations")

    class Meta:
        db_table = "avaliacao_participacoes"
        constraints = [models.UniqueConstraint(fields=["student", "evaluation"], name="unique_student_evaluation_participation")]
        verbose_name = "participação em avaliação"
        verbose_name_plural = "participações em avaliações"


class AnonymousAnswerSheet(models.Model):
    """Conteúdo sem estudante, participação ou instante individual de envio."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    evaluation = models.ForeignKey(TeacherEvaluation, on_delete=models.CASCADE, related_name="answer_sheets")

    class Meta:
        db_table = "avaliacao_conjuntos_respostas"
        verbose_name = "conjunto anônimo de respostas"
        verbose_name_plural = "conjuntos anônimos de respostas"


class AnonymousAnswer(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sheet = models.ForeignKey(AnonymousAnswerSheet, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(EvaluationQuestion, on_delete=models.PROTECT, related_name="answers")
    score = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        db_table = "avaliacao_respostas"
        constraints = [
            models.UniqueConstraint(fields=["sheet", "question"], name="unique_question_anonymous_sheet"),
            models.CheckConstraint(condition=models.Q(score__isnull=True) | models.Q(score__gte=1, score__lte=5), name="anonymous_score_null_or_1_to_5"),
        ]
        indexes = [models.Index(fields=["question", "score"], name="answer_question_score_idx")]
        verbose_name = "resposta anônima"
        verbose_name_plural = "respostas anônimas"


class AnonymousComment(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pendente"
        APPROVED = "approved", "Aprovado"
        HIDDEN = "hidden", "Oculto"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    evaluation = models.ForeignKey(TeacherEvaluation, on_delete=models.CASCADE, related_name="comments")
    text = models.TextField(max_length=1200)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    moderated_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="moderated_comments")
    moderated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["id"]
        db_table = "avaliacao_comentarios"
        indexes = [
            models.Index(fields=["status", "evaluation"], name="comment_status_eval_idx"),
            models.Index(fields=["evaluation", "status"], name="comment_eval_status_idx"),
        ]
        verbose_name = "comentário anônimo"
        verbose_name_plural = "comentários anônimos"


class CoordinatorEvaluationControl(models.Model):
    """Calendário individual de elegibilidade, sem vínculo com a nota enviada."""

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="coordinator_evaluation_controls")
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="coordinator_evaluation_controls")
    next_available_at = models.DateTimeField()

    class Meta:
        db_table = "avaliacao_controles_coordenacao"
        constraints = [models.UniqueConstraint(fields=["student", "school"], name="unique_student_coordinator_control")]


class CoordinatorRating(models.Model):
    """Nota mensal agregável, sem chave, estudante ou data/hora individual."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="coordinator_ratings")
    score = models.PositiveSmallIntegerField()
    month = models.DateField()

    class Meta:
        ordering = ["month"]
        db_table = "avaliacao_notas_coordenacao"
        constraints = [models.CheckConstraint(condition=models.Q(score__gte=1, score__lte=5), name="coordinator_score_1_to_5")]
        indexes = [models.Index(fields=["school", "month"], name="rating_school_month_idx")]
        verbose_name = "nota anônima da coordenação"
        verbose_name_plural = "notas anônimas da coordenação"


class FeedbackThread(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="feedback_threads")
    coordinator = models.ForeignKey(User, on_delete=models.CASCADE, related_name="coordinated_feedback_threads")
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name="received_feedback_threads")
    title = models.CharField(max_length=160)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        db_table = "comunicacao_devolutivas"
        indexes = [
            models.Index(fields=["school", "coordinator"], name="feedback_school_coord_idx"),
            models.Index(fields=["school", "teacher"], name="feedback_school_teacher_idx"),
        ]
        verbose_name = "devolutiva pedagógica"
        verbose_name_plural = "devolutivas pedagógicas"


class FeedbackMessage(models.Model):
    thread = models.ForeignKey(FeedbackThread, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="feedback_messages")
    text = models.TextField(max_length=3000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        db_table = "comunicacao_mensagens_devolutiva"
        indexes = [models.Index(fields=["thread", "created_at"], name="feedback_message_thread_idx")]
        verbose_name = "mensagem de devolutiva"
        verbose_name_plural = "mensagens de devolutiva"


class Announcement(models.Model):
    class Scope(models.TextChoices):
        ALL = "all", "Todos os alunos"
        CLASSROOMS = "classrooms", "Turmas selecionadas"
        STUDENTS = "students", "Alunos selecionados"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="announcements")
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="announcements")
    title = models.CharField(max_length=160)
    body = models.TextField(max_length=4000)
    scope = models.CharField(max_length=12, choices=Scope.choices)
    classrooms = models.ManyToManyField(Classroom, blank=True, related_name="announcements", db_table="comunicacao_avisos_turmas")
    students = models.ManyToManyField(User, blank=True, related_name="targeted_announcements", db_table="comunicacao_avisos_alunos")
    published_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-published_at", "-id"]
        db_table = "comunicacao_avisos"
        indexes = [models.Index(fields=["school", "published_at"], name="announcement_school_pub_idx")]
        verbose_name = "aviso"
        verbose_name_plural = "avisos"


class AnnouncementRead(models.Model):
    announcement = models.ForeignKey(Announcement, on_delete=models.CASCADE, related_name="reads")
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="announcement_reads")
    read_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "comunicacao_leituras_avisos"
        constraints = [models.UniqueConstraint(fields=["announcement", "student"], name="unique_announcement_read_student")]
        verbose_name = "leitura de aviso"
        verbose_name_plural = "leituras de avisos"


class EmailDelivery(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pendente"
        SENT = "sent", "Enviado"
        FAILED = "failed", "Falhou"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="email_deliveries")
    kind = models.CharField(max_length=40)
    target_type = models.CharField(max_length=40)
    target_id = models.CharField(max_length=80)
    sent_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    error_message = models.CharField(max_length=200, blank=True)
    last_attempt_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "comunicacao_entregas_email"
        constraints = [models.UniqueConstraint(fields=["user", "kind", "target_type", "target_id"], name="unique_email_delivery_target")]
        indexes = [models.Index(fields=["user", "last_attempt_at"], name="delivery_user_attempt_idx")]
        verbose_name = "registro de notificação por email"
        verbose_name_plural = "registros de notificações por email"


class Invitation(models.Model):
    email = models.EmailField()
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="invitations")
    role = models.CharField(max_length=20, choices=User.Role.choices)
    classroom = models.ForeignKey(Classroom, null=True, blank=True, on_delete=models.SET_NULL, related_name="invitations")
    invited_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name="sent_invitations")
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "escola_convites"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["school", "accepted_at"], name="invitation_school_accepted_idx")]

    @property
    def is_valid(self):
        return self.accepted_at is None and self.expires_at > timezone.now() and self.school.is_active


class AuditLog(models.Model):
    actor = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="audit_events")
    action = models.CharField(max_length=80)
    object_type = models.CharField(max_length=80)
    object_id = models.CharField(max_length=80, blank=True)
    result = models.CharField(max_length=20, default="success")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        db_table = "escola_registros_auditoria"
        indexes = [models.Index(fields=["created_at"], name="audit_created_idx")]

    def __str__(self):
        return f"{self.action} — {self.result}"
