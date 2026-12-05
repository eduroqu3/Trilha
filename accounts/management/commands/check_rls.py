"""Confere se todas as tabelas públicas estão protegidas por RLS.

A TRILHA não expõe o banco ao navegador: o Django é o único cliente e acessa
o PostgreSQL com um papel proprietário. Ainda assim, manter RLS habilitado em
todas as tabelas públicas impede leitura acidental por papéis do Supabase
(anon/authenticated) caso uma chave pública seja usada no futuro.
"""
from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = "Verifica RLS nas tabelas públicas e, opcionalmente, testa o papel anon."

    def add_arguments(self, parser):
        parser.add_argument(
            "--probe",
            action="store_true",
            help="Tenta ler uma tabela de domínio como o papel anon (deve ser negado).",
        )

    def handle(self, *args, **options):
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT tablename, rowsecurity
                FROM pg_tables
                WHERE schemaname = 'public'
                ORDER BY tablename
                """
            )
            tables = cursor.fetchall()
            unprotected = [name for name, enabled in tables if not enabled]
            cursor.execute(
                """
                SELECT schemaname, tablename, policyname, roles, cmd
                FROM pg_policies
                WHERE schemaname = 'public'
                ORDER BY tablename, policyname
                """
            )
            policies = cursor.fetchall()

        self.stdout.write(f"Tabelas públicas: {len(tables)}")
        self.stdout.write(f"Com RLS habilitado: {len(tables) - len(unprotected)}")
        self.stdout.write(f"Políticas declaradas: {len(policies)}")
        if unprotected:
            raise CommandError(
                "RLS ausente em: " + ", ".join(unprotected)
            )

        self.stdout.write(self.style.SUCCESS("Todas as tabelas públicas têm RLS habilitado."))
        if policies:
            self.stdout.write("Políticas encontradas (revise antes de expor acesso direto):")
            for schema, table, name, roles, command in policies:
                self.stdout.write(f"  {schema}.{table}: {name} [{command}] roles={roles}")
        else:
            self.stdout.write("Nenhuma política permissiva declarada: acesso direto negado por padrão.")

        if options["probe"]:
            self._probe_anon()

    def _probe_anon(self):
        """Confirma que o papel anon não consegue ler dados de domínio."""
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1 FROM pg_roles WHERE rolname = 'anon'")
            if cursor.fetchone() is None:
                self.stdout.write("Papel anon não existe neste banco; teste direto ignorado.")
                return
            try:
                cursor.execute("SET ROLE anon")
                cursor.execute("SELECT COUNT(*) FROM escola_escolas")
                count = cursor.fetchone()[0]
            except Exception as exc:  # pragma: no cover - depende do PostgreSQL
                self.stdout.write(
                    self.style.SUCCESS(f"Acesso anon negado como esperado: {type(exc).__name__}.")
                )
                return
            finally:
                cursor.execute("RESET ROLE")
            if count:
                raise CommandError(
                    "O papel anon conseguiu ler escola_escolas; revise as políticas de RLS."
                )
            self.stdout.write(
                self.style.SUCCESS("O papel anon não retornou linhas de escola_escolas.")
            )
