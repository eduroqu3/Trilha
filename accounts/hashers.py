"""Hashers de senha da TRILHA.

O plano free do Render tem CPU compartilhada e lenta. O PBKDF2 padrão do
Django (1.000.000 de iterações) levava cerca de 3,5 s por login, então a
produção passa a gravar senhas novas com Argon2id (parâmetros de menor custo
de CPU, ainda dentro da recomendação da OWASP). O PBKDF2 de 600.000 iterações
fica como alternativa para conferir hashes antigos; eles são regravados com
Argon2id no próximo acesso.
"""

from django.contrib.auth.hashers import Argon2PasswordHasher, PBKDF2PasswordHasher


class TrilhaArgon2PasswordHasher(Argon2PasswordHasher):
    time_cost = 2
    memory_cost = 19456  # 19 MiB, recomendação mínima da OWASP para Argon2id
    parallelism = 1


class TrilhaPBKDF2PasswordHasher(PBKDF2PasswordHasher):
    iterations = 600_000
