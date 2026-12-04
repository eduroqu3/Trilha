from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect


class RequirePasswordChangeMiddleware:
    """Restringe sessões com credencial provisória à troca obrigatória de senha."""

    allowed_view_names = {"accounts:password_change", "accounts:logout"}

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        user = getattr(request, "user", None)
        if (
            user
            and user.is_authenticated
            and user.must_change_password
            and getattr(request.resolver_match, "view_name", None) not in self.allowed_view_names
        ):
            return redirect("accounts:password_change")
        return None


class SessionGuardMiddleware:
    """Encerra sessões cujo acesso deixou de ser válido (escola desativada, conta bloqueada)."""

    public_view_names = {
        "accounts:login",
        "accounts:logout",
        "accounts:register",
        "accounts:activate",
        "accounts:password_reset",
        "accounts:password_reset_done",
        "accounts:password_reset_confirm",
        "accounts:password_reset_complete",
    }

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        user = getattr(request, "user", None)
        view_name = getattr(request.resolver_match, "view_name", None)
        if (
            user
            and user.is_authenticated
            and not user.can_authenticate()
            and view_name not in self.public_view_names
        ):
            logout(request)
            messages.warning(request, "Sua sessão foi encerrada porque este acesso não está mais ativo.")
            return redirect("accounts:login")
        return None


class DemoModeMiddleware:
    """Mantém o modo demonstrativo somente para leitura."""

    allowed_write_views = {"accounts:demo_exit", "accounts:logout"}

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        if (
            request.method == "POST"
            and request.session.get("trilha_demo_admin_id")
            and getattr(request.resolver_match, "view_name", None) not in self.allowed_write_views
        ):
            messages.warning(request, "Modo demonstrativo: as ações de escrita estão desativadas para proteger os dados.")
            return redirect("accounts:dashboard")
        return None
