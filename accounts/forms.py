from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, SetPasswordForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.forms.models import ModelChoiceIterator
from django.utils.text import slugify

from .models import Announcement, Classroom, EvaluationPeriod, EvaluationQuestion, School, Subject, TeachingAssignment

User = get_user_model()


class PlainChoiceIterator(ModelChoiceIterator):
    """Carrega as opções em uma consulta simples.

    O iterador padrão usa cursor com retenção do PostgreSQL, que custa várias
    idas ao banco por campo; as listas daqui são pequenas e cabem na memória.
    """

    def __iter__(self):
        if self.field.empty_label is not None:
            yield ("", self.field.empty_label)
        for obj in self.queryset:
            yield self.choice(obj)


class PlainChoiceField(forms.ModelChoiceField):
    iterator = PlainChoiceIterator


class PlainMultipleChoiceField(forms.ModelMultipleChoiceField):
    iterator = PlainChoiceIterator


class LoginForm(AuthenticationForm):
    username = forms.EmailField(label="Email", widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    password = forms.CharField(label="Senha", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))


class RegistrationForm(forms.Form):
    school_name = forms.CharField(label="Nome da escola", max_length=160)
    first_name = forms.CharField(label="Seu nome", max_length=100)
    last_name = forms.CharField(label="Sobrenome", max_length=100, required=False)
    email = forms.EmailField(label="Email", widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    password = forms.CharField(label="Senha", min_length=8, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    password_confirm = forms.CharField(label="Confirme a senha", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("Já existe uma conta com este email.")
        return email

    def clean_password(self):
        password = self.cleaned_data["password"]
        validate_password(password)
        return password

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("password") and cleaned.get("password_confirm") and cleaned["password"] != cleaned["password_confirm"]:
            self.add_error("password_confirm", "As senhas precisam ser iguais.")
        return cleaned

    def save(self):
        base_slug = slugify(self.cleaned_data["school_name"]) or "escola"
        school_slug = base_slug
        suffix = 2
        while School.objects.filter(slug=school_slug).exists():
            school_slug = f"{base_slug}-{suffix}"
            suffix += 1
        school = School.objects.create(
            name=self.cleaned_data["school_name"],
            slug=school_slug,
            is_active=False,
            approval_status=School.ApprovalStatus.PENDING,
        )
        user = User.objects.create_user(
            email=self.cleaned_data["email"],
            password=self.cleaned_data["password"],
            first_name=self.cleaned_data["first_name"],
            last_name=self.cleaned_data["last_name"],
            school=school,
            role=User.Role.COORDINATOR,
            status=User.Status.PENDING,
            email_verified=False,
        )
        school.created_by = user
        school.save(update_fields=["created_by"])
        return user


class InviteForm(forms.Form):
    email = forms.EmailField(label="Email da pessoa", widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    role = forms.ChoiceField(
        label="Tipo de acesso",
        choices=[
            (User.Role.COORDINATOR, "Coordenação"),
            (User.Role.TEACHER, "Professor"),
            (User.Role.STUDENT, "Aluno"),
        ],
    )
    classroom = PlainChoiceField(label="Turma", queryset=Classroom.objects.none(), required=False)

    def __init__(self, *args, requesting_user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.requesting_user = requesting_user
        if requesting_user and requesting_user.school_id:
            if requesting_user.role == User.Role.TEACHER:
                self.fields["role"].choices = [(User.Role.STUDENT, "Aluno")]
                classroom_ids = TeachingAssignment.objects.filter(
                    teacher=requesting_user, classroom__is_active=True
                ).values_list("classroom_id", flat=True)
                self.fields["classroom"].queryset = Classroom.objects.filter(
                    pk__in=classroom_ids, school_id=requesting_user.school_id, is_active=True
                )
                self.fields["classroom"].required = True
                self.fields["classroom"].empty_label = "Selecione uma turma"
            elif requesting_user.role == User.Role.COORDINATOR:
                self.fields["classroom"].queryset = Classroom.objects.filter(
                    school_id=requesting_user.school_id, is_active=True
                )
                self.fields["classroom"].required = False
                self.fields["classroom"].empty_label = "Sem turma definida"

    def clean_email(self):
        return self.cleaned_data["email"].lower()

    def clean(self):
        cleaned = super().clean()
        user = self.requesting_user
        classroom = cleaned.get("classroom")
        self.existing_student = None
        if not user:
            return cleaned
        existing = User.objects.filter(email__iexact=cleaned.get("email", "")).first()
        if existing:
            if (
                cleaned.get("role") == User.Role.STUDENT
                and existing.school_id == user.school_id
                and existing.role == User.Role.STUDENT
                and existing.status == User.Status.ACTIVE
                and classroom
            ):
                self.existing_student = existing
            else:
                self.add_error("email", "Este email já possui uma conta que não pode ser vinculada por este fluxo.")
        if user.role == User.Role.TEACHER:
            if cleaned.get("role") != User.Role.STUDENT:
                self.add_error("role", "Professores podem convidar apenas alunos.")
            if not classroom or not TeachingAssignment.objects.filter(
                teacher=user, classroom=classroom
            ).exists():
                self.add_error("classroom", "Escolha uma turma sob sua responsabilidade.")
        elif user.role == User.Role.COORDINATOR and classroom and classroom.school_id != user.school_id:
            self.add_error("classroom", "Escolha uma turma da sua escola.")
        if cleaned.get("role") == User.Role.STUDENT and not classroom:
            self.add_error("classroom", "Selecione a turma do aluno.")
        if cleaned.get("role") in {User.Role.COORDINATOR, User.Role.TEACHER}:
            cleaned["classroom"] = None
        return cleaned


class ClassroomForm(forms.ModelForm):
    class Meta:
        model = Classroom
        fields = ["name", "academic_year"]
        labels = {"name": "Nome da turma", "academic_year": "Ano letivo"}

    def __init__(self, *args, school=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.school = school

    def clean(self):
        cleaned = super().clean()
        school = self.school or getattr(self.instance, "school", None)
        name = cleaned.get("name")
        year = cleaned.get("academic_year")
        if school and name and year:
            duplicates = Classroom.objects.filter(school=school, name=name, academic_year=year)
            if self.instance.pk:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            if duplicates.exists():
                self.add_error("name", "Já existe uma turma com esse nome nesse ano letivo.")
        return cleaned


class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ["name"]
        labels = {"name": "Nome da disciplina"}

    def __init__(self, *args, school=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.school = school

    def clean_name(self):
        name = self.cleaned_data["name"]
        school = self.school or getattr(self.instance, "school", None)
        if school:
            duplicates = Subject.objects.filter(school=school, name=name)
            if self.instance.pk:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            if duplicates.exists():
                raise ValidationError("Essa disciplina já está cadastrada.")
        return name


class TeachingAssignmentForm(forms.ModelForm):
    teacher = PlainChoiceField(queryset=User.objects.none(), label="Professor")
    classroom = PlainChoiceField(queryset=Classroom.objects.none(), label="Turma")
    subject = PlainChoiceField(queryset=Subject.objects.none(), label="Disciplina")

    class Meta:
        model = TeachingAssignment
        fields = ["teacher", "classroom", "subject"]
        labels = {"teacher": "Professor", "classroom": "Turma", "subject": "Disciplina"}

    def __init__(self, *args, school=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["teacher"].queryset = User.objects.filter(
            school=school, role=User.Role.TEACHER, status=User.Status.ACTIVE
        )
        self.fields["classroom"].queryset = Classroom.objects.filter(school=school, is_active=True)
        self.fields["subject"].queryset = Subject.objects.filter(school=school, is_active=True)


class CycleDataForm(forms.ModelForm):
    class Meta:
        model = EvaluationPeriod
        fields = ["name", "starts_on", "ends_on", "questionnaire_instructions"]
        labels = {
            "name": "Nome do ciclo",
            "starts_on": "Início",
            "ends_on": "Encerramento",
            "questionnaire_instructions": "Instruções para os alunos",
        }
        widgets = {
            "starts_on": forms.DateInput(attrs={"type": "date"}),
            "ends_on": forms.DateInput(attrs={"type": "date"}),
            "questionnaire_instructions": forms.Textarea(attrs={"rows": 4}),
        }
        help_texts = {
            "questionnaire_instructions": "Aparecem no topo do questionário apresentado aos alunos.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["questionnaire_instructions"].required = False

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("starts_on") and cleaned.get("ends_on") and cleaned["ends_on"] < cleaned["starts_on"]:
            self.add_error("ends_on", "A data final deve ser igual ou posterior à inicial.")
        return cleaned


class CycleQuestionnaireForm(forms.Form):
    questions = forms.ModelMultipleChoiceField(
        label="Perguntas do catálogo",
        queryset=EvaluationQuestion.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["questions"].queryset = EvaluationQuestion.objects.order_by("position", "id")
        self.fields["questions"].label_from_instance = lambda question: question.text

    def clean_questions(self):
        questions = list(self.cleaned_data["questions"])
        if not questions:
            raise ValidationError("Selecione ao menos uma pergunta para o ciclo.")
        if len(questions) < 3:
            raise ValidationError("Selecione ao menos três perguntas para compor o questionário.")
        if not any(question.is_general for question in questions):
            raise ValidationError("Inclua a pergunta geral que compõe o indicador da escola.")
        return questions


class TeacherEvaluationForm(forms.Form):
    def __init__(self, *args, questions=None, **kwargs):
        super().__init__(*args, **kwargs)
        for question in questions or EvaluationQuestion.objects.filter(is_active=True):
            self.fields[question.key] = forms.ChoiceField(
                label=question.text,
                choices=[("1", "1 — Discordo"), ("2", "2"), ("3", "3"), ("4", "4"), ("5", "5 — Concordo"), ("na", "Não se aplica")],
                widget=forms.RadioSelect,
            )
        self.fields["comment"] = forms.CharField(
            label="Comentário opcional",
            required=False,
            max_length=1200,
            widget=forms.Textarea(attrs={"rows": 4, "autocomplete": "off"}),
        )


class CoordinatorRatingForm(forms.Form):
    score = forms.TypedChoiceField(
        label="Como você avalia a experiência com a coordenação?",
        choices=[(value, str(value)) for value in range(1, 6)],
        coerce=int,
        widget=forms.RadioSelect,
    )


class FeedbackStartForm(forms.Form):
    teacher = PlainChoiceField(label="Professor destinatário", queryset=User.objects.none())
    title = forms.CharField(label="Assunto da devolutiva", max_length=160)
    text = forms.CharField(label="Mensagem", max_length=3000, widget=forms.Textarea(attrs={"rows": 5}))

    def __init__(self, *args, school=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["teacher"].queryset = User.objects.filter(
            school=school, role=User.Role.TEACHER, status=User.Status.ACTIVE, is_active=True
        ).order_by("last_name", "first_name")


class FeedbackMessageForm(forms.Form):
    text = forms.CharField(label="Sua resposta", max_length=3000, widget=forms.Textarea(attrs={"rows": 4}))


class AnnouncementForm(forms.Form):
    title = forms.CharField(label="Título", max_length=160)
    body = forms.CharField(label="Aviso", max_length=4000, widget=forms.Textarea(attrs={"rows": 5}))
    scope = forms.ChoiceField(label="Destinatários", choices=[(value, label) for value, label in Announcement.Scope.choices])
    classrooms = PlainMultipleChoiceField(label="Turmas", queryset=Classroom.objects.none(), required=False, widget=forms.CheckboxSelectMultiple)
    students = PlainMultipleChoiceField(label="Alunos", queryset=User.objects.none(), required=False, widget=forms.CheckboxSelectMultiple)

    def __init__(self, *args, school=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["classrooms"].queryset = Classroom.objects.filter(school=school, is_active=True)
        self.fields["students"].queryset = User.objects.filter(
            school=school, role=User.Role.STUDENT, status=User.Status.ACTIVE, is_active=True
        ).order_by("last_name", "first_name")

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("scope") == Announcement.Scope.CLASSROOMS and not cleaned.get("classrooms"):
            self.add_error("classrooms", "Selecione ao menos uma turma.")
        if cleaned.get("scope") == Announcement.Scope.STUDENTS and not cleaned.get("students"):
            self.add_error("students", "Selecione ao menos um aluno.")
        return cleaned


class AnnouncementEditForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ["title", "body"]
        labels = {"title": "Título", "body": "Aviso"}
        widgets = {"body": forms.Textarea(attrs={"rows": 5})}


class ActivationForm(SetPasswordForm):
    pass


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name"]
        labels = {"first_name": "Nome", "last_name": "Sobrenome"}


class AdminEmailChangeForm(forms.Form):
    current_password = forms.CharField(label="Senha atual", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))
    email = forms.EmailField(label="Novo email", widget=forms.EmailInput(attrs={"autocomplete": "email"}))

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_current_password(self):
        password = self.cleaned_data["current_password"]
        if not self.user or not self.user.check_password(password):
            raise ValidationError("A senha atual não confere.")
        return password

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        duplicates = User.objects.filter(email__iexact=email)
        if self.user and self.user.pk:
            duplicates = duplicates.exclude(pk=self.user.pk)
        if duplicates.exists():
            raise ValidationError("Já existe uma conta com este email.")
        return email


class SchoolForm(forms.ModelForm):
    class Meta:
        model = School
        fields = ["name"]
        labels = {"name": "Nome da escola"}


class SchoolDeleteForm(forms.Form):
    confirm_name = forms.CharField(label="Digite o nome da escola para confirmar", max_length=160)
    confirm_danger = forms.BooleanField(label="Entendo que esta ação desativará todos os acessos desta escola.")


class UserEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]
        labels = {"first_name": "Nome", "last_name": "Sobrenome", "email": "E-mail"}

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        duplicates = User.objects.filter(email__iexact=email)
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise ValidationError("Já existe uma conta com este email.")
        return email


class EvaluationQuestionForm(forms.ModelForm):
    class Meta:
        model = EvaluationQuestion
        fields = ["key", "text", "position", "is_general", "is_active"]
        labels = {
            "key": "Identificador interno",
            "text": "Pergunta",
            "position": "Ordem",
            "is_general": "Usar no indicador geral",
            "is_active": "Ativa",
        }
        help_texts = {
            "key": "Somente letras minúsculas, números e hífen. Não altere depois que houver respostas.",
            "is_general": "A pergunta geral compõe o indicador da escola.",
        }


REMINDER_OFFSET_CHOICES = (
    (14, "Duas semanas antes"),
    (7, "Uma semana antes"),
    (3, "Três dias antes"),
    (0, "No dia do encerramento"),
)

REMINDER_TIMEZONE_CHOICES = (
    ("America/Sao_Paulo", "Brasília / São Paulo (GMT-3)"),
    ("America/Manaus", "Manaus (GMT-4)"),
    ("America/Belem", "Belém (GMT-3)"),
    ("America/Fortaleza", "Fortaleza (GMT-3)"),
    ("America/Recife", "Recife (GMT-3)"),
    ("America/Cuiaba", "Cuiabá (GMT-4)"),
    ("America/Porto_Velho", "Porto Velho (GMT-4)"),
    ("America/Rio_Branco", "Rio Branco (GMT-5)"),
    ("America/Noronha", "Fernando de Noronha (GMT-2)"),
)


class SchoolReminderForm(forms.ModelForm):
    reminder_offsets = forms.MultipleChoiceField(
        label="Momentos de envio",
        choices=REMINDER_OFFSET_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=False,
    )
    reminder_send_time = forms.TimeField(
        label="Horário de envio",
        widget=forms.TimeInput(
            format="%H:%M",
            attrs={
                "type": "text",
                "inputmode": "numeric",
                "pattern": "[0-2][0-9]:[0-5][0-9]",
                "placeholder": "08:00",
                "maxlength": "5",
                "autocomplete": "off",
            },
        ),
        help_text="Use o formato 24 horas, como 08:00 ou 18:30.",
    )
    reminder_timezone = forms.ChoiceField(
        label="Fuso horário da escola",
        choices=REMINDER_TIMEZONE_CHOICES,
    )

    class Meta:
        model = School
        fields = [
            "reminders_enabled",
            "reminder_offsets",
            "reminder_send_time",
            "reminder_timezone",
        ]
        labels = {"reminders_enabled": "Enviar lembretes automáticos por email"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and not self.initial.get("reminder_offsets"):
            self.initial["reminder_offsets"] = [
                str(offset) for offset in self.instance.effective_reminder_offsets
            ]
        if self.instance and self.instance.pk and not self.instance.reminder_offsets:
            self.initial["reminder_offsets"] = [
                str(offset) for offset in self.instance.effective_reminder_offsets
            ]

    def clean_reminder_offsets(self):
        offsets = sorted({int(value) for value in self.cleaned_data["reminder_offsets"]}, reverse=True)
        if self.cleaned_data.get("reminders_enabled") and not offsets:
            raise ValidationError("Escolha ao menos um momento de envio.")
        return offsets

    def save(self, commit=True):
        school = super().save(commit=False)
        school.reminder_offsets = self.cleaned_data["reminder_offsets"]
        if school.reminder_offsets:
            school.reminder_days_before = max(school.reminder_offsets)
        if commit:
            school.save()
        return school


class SchoolReviewForm(forms.Form):
    review_note = forms.CharField(
        label="Observação para a escola (opcional)",
        max_length=300,
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
    )
