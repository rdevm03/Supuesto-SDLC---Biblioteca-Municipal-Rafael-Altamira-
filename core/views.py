from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.http import HttpResponse
from django.shortcuts import render

from .auth import staff_required


@staff_required
def dashboard(request):
    """
    Dashboard del MVP.

    Decisión:
    - Solo PERSONAL (Django `is_staff`) accede al sistema (además de autenticación).
    """
    return render(request, "core/dashboard.html")


@user_passes_test(lambda u: bool(u and u.is_authenticated and u.is_superuser))
def solo_admin_demo(request) -> HttpResponse:
    """
    Ejemplo mínimo de permiso por rol:
    - Solo superuser (Dirección/Administrador) puede acceder.
    """
    messages.info(request, "Vista solo para administradores (superuser).")
    return render(request, "core/solo_admin_demo.html")
