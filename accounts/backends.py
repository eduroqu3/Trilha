"""Backend de autenticação com a escola carregada junto do usuário.

O Django carrega o usuário da sessão com uma consulta e só busca a escola
quando a primeira tela precisa do nome dela. Carregando as duas juntas, toda
requisição autenticada economiza uma ida ao banco.
"""

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class TrilhaModelBackend(ModelBackend):
    def get_user(self, user_id):
        UserModel = get_user_model()
        try:
            user = UserModel._default_manager.select_related("school").get(pk=user_id)
        except UserModel.DoesNotExist:
            return None
        return user if self.user_can_authenticate(user) else None
