"""
Autenticación y control básico de acceso (MVP).

Propuesta simple de roles (sin sobrediseñar):
- PERSONAL (bibliotecarios/auxiliares): usuarios con `is_staff=True`. Acceden al sistema.
- DIRECCIÓN/ADMIN: usuarios con `is_superuser=True`. Acceso total (admin Django y operaciones críticas).
- (Opcional futuro) Roles finos con Groups/Permissions, pero no necesario para el MVP.

Estrategia recomendada (Django nativo):
- Autenticación: django.contrib.auth (User) + LoginView/LogoutView.
- Acceso al sistema: requerir `is_staff` para la app (además de estar autenticado).
- Protección: decoradores y mixins nativos (user_passes_test, login_required).
"""

from __future__ import annotations

from functools import wraps
from typing import Any, Callable, TypeVar

from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import HttpRequest, HttpResponse

F = TypeVar("F", bound=Callable[..., HttpResponse])


def es_personal(user) -> bool:
    """Personal autorizado del sistema (MVP): staff o superuser."""
    return bool(user and user.is_authenticated and user.is_staff)


def staff_required(view_func: F) -> F:
    """
    Decorador: requiere login y además `is_staff=True`.

    Motivo MVP:
    - Los lectores (UsuarioBiblioteca) NO inician sesión.
    - Solo personal interno debe operar el sistema.
    """
    @wraps(view_func)
    def _wrapped(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        return view_func(request, *args, **kwargs)

    # Primero fuerza login, luego chequea staff (redirige a login si no pasa).
    return user_passes_test(es_personal)(login_required(_wrapped))  # type: ignore[misc]
