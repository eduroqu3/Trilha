"""Hashers de senha da TRILHA.

O plano free do Render tem CPU compartilhada e lenta. O PBKDF2 padrão do
Django (1.000.000 de iterações) levava cerca de 3 s por login; 600.000
iterações seguem a recomendação da OWASP para PBKDF2-SHA256 e mantêm o login
responsivo. Hashes antigos são atualizados automaticamente no próximo acesso.
"""

from django.contrib.auth.hashers import PBKDF2PasswordHasher


class TrilhaPBKDF2PasswordHasher(PBKDF2PasswordHasher):
    iterations = 600_000
