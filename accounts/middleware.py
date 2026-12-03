from django.shortcuts import redirect


class RequirePasswordChangeMiddleware:
    """Restricta sessões com credencial provisória à troca obrigatória de senha."""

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
