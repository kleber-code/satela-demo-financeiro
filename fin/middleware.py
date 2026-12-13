import threading

from django.conf import settings
from django.shortcuts import redirect

from .demo import entrar_como_demo

_local = threading.local()


def usuario_atual():
    return getattr(_local, "user", None)


class UsuarioAtualMiddleware:
    """Disponibiliza o usuario da requisicao para a trilha de auditoria."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        _local.user = getattr(request, "user", None)
        try:
            return self.get_response(request)
        finally:
            _local.user = None


class LoginObrigatorioMiddleware:
    """Tudo exige login, exceto saude, entrada, estaticos e admin (que tem login proprio).
    Na demonstracao, o visitante sem sessao entra sozinho como "financeiro"."""
    LIVRES = ("/saude/", "/entrar/", "/entrar-demo/", "/sair/", "/static/", "/admin/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        protegida = not request.path.startswith(self.LIVRES)
        # So em GET/HEAD: login() troca o token CSRF e faria um POST falhar.
        if protegida and not request.user.is_authenticated and settings.DEMO_MODE and request.method in ("GET", "HEAD"):
            entrar_como_demo(request)
        if protegida and not request.user.is_authenticated:
            return redirect(f"{settings.LOGIN_URL}?next={request.path}")
        return self.get_response(request)
