from django.contrib.auth.views import PasswordResetCompleteView, PasswordResetDoneView
from django.urls import path

from . import communication_views, coordinator_views, evaluation_views, views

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
    path("usuarios/", coordinator_views.users_view, name="users"),
    path("estrutura/", views.structure_view, name="structure"),
    path("questionario/", coordinator_views.questionnaire_view, name="questionnaire"),
    path("ciclos/", coordinator_views.cycles_view, name="cycles"),
    path("ciclos/<int:period_id>/", coordinator_views.cycle_detail_view, name="cycle_detail"),
    path("resultados/", coordinator_views.results_view, name="results"),
    path("moderacao/", coordinator_views.moderation_view, name="moderation"),
    path("gestao-escolar/", views.school_management_view, name="school_management"),
    path("gestao-escolar/turmas/criar/", views.create_classroom_view, name="classroom_create"),
    path("gestao-escolar/disciplinas/criar/", views.create_subject_view, name="subject_create"),
    path("gestao-escolar/vinculos/criar/", views.create_teaching_assignment_view, name="teaching_assignment_create"),
    path("gestao-escolar/usuarios/<int:user_id>/credencial-provisoria/", views.temporary_credential_view, name="temporary_credential"),
    path("avaliacoes/periodos/criar/", evaluation_views.evaluation_period_create_view, name="evaluation_period_create"),
    path("avaliacoes/professor/<int:evaluation_id>/", evaluation_views.student_evaluation_view, name="student_evaluation"),
    path("avaliacoes/professor/<int:evaluation_id>/resultados/", evaluation_views.evaluation_results_view, name="evaluation_results"),
    path("relatorios/avaliacao/<int:evaluation_id>.csv", evaluation_views.evaluation_csv_view, name="evaluation_csv"),
    path("relatorios/avaliacao/<int:evaluation_id>.pdf", evaluation_views.evaluation_pdf_view, name="evaluation_pdf"),
    path("avaliacoes/comentarios/<uuid:comment_id>/moderar/", evaluation_views.moderate_comment_view, name="moderate_comment"),
    path("avaliacoes/coordenacao/", evaluation_views.coordinator_rating_view, name="coordinator_rating"),
    path("devolutivas/", communication_views.feedback_list_view, name="feedback_list"),
    path("devolutivas/nova/", communication_views.feedback_start_view, name="feedback_start"),
    path("devolutivas/<int:thread_id>/", communication_views.feedback_detail_view, name="feedback_detail"),
    path("avisos/gestao/", communication_views.announcement_manage_view, name="announcement_manage"),
    path("avisos/", communication_views.announcement_list_view, name="announcement_list"),
    path("avisos/<int:announcement_id>/ler/", communication_views.announcement_read_view, name="announcement_read"),
    path("ativar/<str:token>/", views.activate_view, name="activate"),
    path("senha/redefinir/", views.SafePasswordResetView.as_view(), name="password_reset"),
    path("senha/redefinir/enviado/", PasswordResetDoneView.as_view(template_name="registration/password_reset_done.html"), name="password_reset_done"),
    path("senha/redefinir/<uidb64>/<token>/", views.SafePasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("senha/redefinir/concluido/", PasswordResetCompleteView.as_view(template_name="registration/password_reset_complete.html"), name="password_reset_complete"),
]
