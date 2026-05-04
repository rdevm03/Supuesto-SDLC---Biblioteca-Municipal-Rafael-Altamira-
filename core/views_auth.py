"""
Vistas de autenticación (MVP), usando mecanismos nativos de Django.

Motivo de tener wrappers:
- Permite personalizar template_name y añadir mensajes sin tocar el core de Django.
- Mantiene el código de auth explícito para la demo.

Se sigue usando `django.contrib.auth` como backend.
"""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.http import HttpRequest, HttpResponse
from django.urls import reverse_lazy


class LoginView(auth_views.LoginView):
    template_name = "registration/login.html"

    def form_valid(self, form) -> HttpResponse:
        messages.success(self.request, "Sesión iniciada correctamente.")
        return super().form_valid(form)

    def form_invalid(self, form) -> HttpResponse:
        messages.error(self.request, "Credenciales incorrectas.")
        return super().form_invalid(form)


class LogoutView(auth_views.LogoutView):
    next_page = reverse_lazy("login")

    def dispatch(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        messages.info(request, "Sesión cerrada.")
        return super().dispatch(request, *args, **kwargs)
