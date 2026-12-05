from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import Resolver404, resolve


def landing_page(request):
    return render(request, "landing.html")


def error_403(request, exception=None):
    return render(request, "403.html", status=403)


def error_404(request, exception=None):
    return render(request, "404.html", status=404)


def error_500(request):
    return render(request, "500.html", status=500)


def csrf_failure(request, reason=""):
    return render(request, "403.html", status=403)


def not_found_view(request, rest=""):
    """Página 404 na identidade Trilha também em desenvolvimento.

    Em produção o `handler404` já entrega esta página. Com DEBUG ativado o Django
    troca o handler pela página de depuração, então esta rota garante que a
    aplicação continue mostrando o erro dentro da identidade visual.
    """
    if not request.path.endswith("/") and request.method in {"GET", "HEAD"}:
        try:
            match = resolve(request.path + "/")
        except Resolver404:
            match = None
        if match and match.url_name != "not_found":
            return redirect(request.path + "/")
    return error_404(request, Http404(request.path))
