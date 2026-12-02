from django.contrib.auth.views import PasswordResetCompleteView, PasswordResetDoneView
from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("entrar/", views.login_view, name="login"),
    path("sair/", views.logout_view, name="logout"),
    path("criar-conta/", views.register_view, name="register"),
    path("painel/", views.dashboard_view, name="dashboard"),
    path("perfil/", views.profile_view, name="profile"),
    path("perfil/senha/", views.password_change_view, name="password_change"),
    path("escola/", views.school_view, name="school"),
    path("escola/excluir/", views.school_delete_view, name="school_delete"),
    path("convidar/", views.invite_view, name="invite"),
    path("ativar/<str:token>/", views.activate_view, name="activate"),
    path("senha/redefinir/", views.SafePasswordResetView.as_view(), name="password_reset"),
    path("senha/redefinir/enviado/", PasswordResetDoneView.as_view(template_name="registration/password_reset_done.html"), name="password_reset_done"),
    path("senha/redefinir/<uidb64>/<token>/", views.SafePasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("senha/redefinir/concluido/", PasswordResetCompleteView.as_view(template_name="registration/password_reset_complete.html"), name="password_reset_complete"),
]
