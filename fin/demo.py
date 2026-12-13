"""Entrada automatica na conta de demonstracao (sem senha, sem acesso ao /admin/)."""
from django.contrib.auth import get_user_model, login

from .models import Perfil


def entrar_como_demo(request):
    u, novo = get_user_model().objects.get_or_create(username="financeiro", defaults={"first_name": "Financeiro (demo)"})
    if u.is_staff or u.is_superuser or not u.is_active:
        return  # nunca entra sozinho numa conta privilegiada ou desativada
    if novo:
        u.set_unusable_password()
        u.save()
    Perfil.objects.get_or_create(usuario=u, defaults={"papel": Perfil.FINANCEIRO})
    login(request, u, backend="django.contrib.auth.backends.ModelBackend")
