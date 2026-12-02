from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, SetPasswordForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils.text import slugify

from .models import School

User = get_user_model()


class LoginForm(AuthenticationForm):
    username = forms.EmailField(label="Email", widget=forms.EmailInput(attrs={"autocomplete": "email", "autofocus": True}))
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
        school = School.objects.create(name=self.cleaned_data["school_name"], slug=school_slug)
        user = User.objects.create_user(
            email=self.cleaned_data["email"],
            password=self.cleaned_data["password"],
            first_name=self.cleaned_data["first_name"],
            last_name=self.cleaned_data["last_name"],
            school=school,
            role=User.Role.COORDINATOR,
            status=User.Status.ACTIVE,
            email_verified=True,
        )
        school.created_by = user
        school.save(update_fields=["created_by"])
        return user


class InviteForm(forms.Form):
    email = forms.EmailField(label="Email da pessoa", widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    role = forms.ChoiceField(label="Tipo de acesso", choices=[(User.Role.TEACHER, "Professor"), (User.Role.STUDENT, "Aluno")])

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("Este email já possui uma conta.")
        return email


class ActivationForm(SetPasswordForm):
    pass


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name"]
        labels = {"first_name": "Nome", "last_name": "Sobrenome"}


class SchoolForm(forms.ModelForm):
    class Meta:
        model = School
        fields = ["name"]
        labels = {"name": "Nome da escola"}


class SchoolDeleteForm(forms.Form):
    confirm_name = forms.CharField(label="Digite o nome da escola para confirmar", max_length=160)
    confirm_danger = forms.BooleanField(label="Entendo que esta ação desativará todos os acessos desta escola.")
