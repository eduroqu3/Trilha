"""Hashers de senha da TRILHA.

Todos os ambientes gravam senhas novas com Argon2id, com parâmetros dentro da
recomendação mínima da OWASP para ambientes de CPU compartilhada. O PBKDF2 de
600.000 iterações fica como alternativa para conferir hashes antigos; eles são
regravados com Argon2id no próximo acesso.
"""

from django.contrib.auth.hashers import Argon2PasswordHasher, PBKDF2PasswordHasher


class TrilhaArgon2PasswordHasher(Argon2PasswordHasher):
    time_cost = 2
    memory_cost = 19456  # 19 MiB, recomendação mínima da OWASP para Argon2id
    parallelism = 1


class TrilhaPBKDF2PasswordHasher(PBKDF2PasswordHasher):
    iterations = 600_000
