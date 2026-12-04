import os

from django.core.management.base import BaseCommand

from accounts.models import School, User


class Command(BaseCommand):
    help = "Cria contas sintéticas de autenticação para desenvolvimento local."

    def add_arguments(self, parser):
        parser.add_argument("--password", default=os.getenv("TRILHA_SEED_PASSWORD", "TrilhaTeste2026!"), help="Senha comum das contas sintéticas.")

    def handle(self, *args, **options):
        password = options["password"]
        school, _ = School.objects.get_or_create(
            slug="escola-trilha-teste",
            defaults={
                "name": "Escola TRILHA — ambiente de teste",
                "is_active": True,
                "approval_status": School.ApprovalStatus.APPROVED,
            },
        )
        school.is_active = True
        school.approval_status = School.ApprovalStatus.APPROVED
        school.save(update_fields=["is_active", "approval_status"])
        admin_email = "admin@teste.trilha.local"
        admin, admin_created = User.objects.get_or_create(
            email=admin_email,
            defaults={"first_name": "Administração", "last_name": "TRILHA", "role": User.Role.ADMIN},
        )
        admin.first_name = "Administração"
        admin.last_name = "TRILHA"
        admin.school = None
        admin.role = User.Role.ADMIN
        admin.status = User.Status.ACTIVE
        admin.email_verified = True
        admin.is_active = True
        admin.is_staff = True
        admin.is_superuser = True
        admin.set_password(password)
        admin.save()
        self.stdout.write(f"{admin_email}: {'criada' if admin_created else 'atualizada'}")
        coordinators = []
        for role, prefix in [(User.Role.COORDINATOR, "coordenacao"), (User.Role.TEACHER, "professor"), (User.Role.STUDENT, "aluno")]:
            for index in range(1, 4):
                email = f"{prefix}{index}@teste.trilha.local"
                user, created = User.objects.get_or_create(email=email, defaults={"first_name": f"Conta {prefix}", "last_name": str(index), "school": school, "role": role})
                user.first_name = f"Conta {prefix}"
                user.last_name = str(index)
                user.school = school
                user.role = role
                user.status = User.Status.ACTIVE
                user.email_verified = True
                user.is_active = True
                user.set_password(password)
                user.save()
                if role == User.Role.COORDINATOR:
                    coordinators.append(user)
                marker = "criada" if created else "atualizada"
                self.stdout.write(f"{email}: {marker}")
        if coordinators and school.created_by_id is None:
            school.created_by = coordinators[0]
            school.save(update_fields=["created_by"])
        self.stdout.write(self.style.SUCCESS("Seed de autenticação concluído. Use a senha informada em --password."))
