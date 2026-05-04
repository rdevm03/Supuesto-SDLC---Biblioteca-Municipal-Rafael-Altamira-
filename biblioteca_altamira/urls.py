"""
URL configuration principal.

Decisiones:
- Admin habilitado para gestión interna rápida en MVP.
- Auth estándar (LoginView/LogoutView) con plantillas en templates/registration/.
- Rutas de la app `core` en la raíz del sitio.
"""

from django.contrib import admin
from django.urls import path, include

from core.views_auth import LoginView, LogoutView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/login/", LoginView.as_view(), name="login"),
    path("accounts/logout/", LogoutView.as_view(), name="logout"),
    path("", include("core.urls")),
]
