"""
URLs de la app core (app única del MVP).

Decisión:
- Mantener el enrutado de la app separado para crecer en módulos sin tocar el urls.py global.
"""

from django.urls import path

from . import views
from .views_catalogo import (
    EjemplarCreateForTituloView,
    TituloCreateView,
    TituloDetailView,
    TituloListView,
)
from .views_devoluciones import DevolucionCreateView
from .views_informes import informe_prestamos_periodo
from .views_prestamos import PrestamoActivosListView, PrestamoCreateView
from .views_reservas import ReservaCambiarEstadoView, ReservaCreateView, ReservasActivasListView
from .views_usuarios import (
    UsuarioBibliotecaCreateView,
    UsuarioBibliotecaDetailView,
    UsuarioBibliotecaListView,
    UsuarioBibliotecaUpdateView,
)

app_name = "core"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("solo-admin/", views.solo_admin_demo, name="solo_admin_demo"),
    # Usuarios (lectores)
    path("usuarios/", UsuarioBibliotecaListView.as_view(), name="usuarios_list"),
    path("usuarios/nuevo/", UsuarioBibliotecaCreateView.as_view(), name="usuarios_create"),
    path("usuarios/<int:pk>/", UsuarioBibliotecaDetailView.as_view(), name="usuarios_detail"),
    path("usuarios/<int:pk>/editar/", UsuarioBibliotecaUpdateView.as_view(), name="usuarios_update"),
    # Catálogo (títulos y ejemplares)
    path("titulos/", TituloListView.as_view(), name="titulos_list"),
    path("titulos/nuevo/", TituloCreateView.as_view(), name="titulos_create"),
    path("titulos/<int:pk>/", TituloDetailView.as_view(), name="titulos_detail"),
    path("titulos/<int:titulo_pk>/ejemplares/nuevo/", EjemplarCreateForTituloView.as_view(), name="ejemplares_create"),
    # Préstamos
    path("prestamos/nuevo/", PrestamoCreateView.as_view(), name="prestamos_create"),
    path("prestamos/activos/", PrestamoActivosListView.as_view(), name="prestamos_activos"),
    # Devoluciones
    path("devoluciones/nuevo/", DevolucionCreateView.as_view(), name="devoluciones_create"),
    # Reservas (MVP extra)
    path("reservas/nuevo/", ReservaCreateView.as_view(), name="reservas_create"),
    path("reservas/activas/", ReservasActivasListView.as_view(), name="reservas_activas"),
    path("reservas/<int:pk>/estado/", ReservaCambiarEstadoView.as_view(), name="reservas_estado"),
    # Informes básicos (MVP)
    path("informes/prestamos/", informe_prestamos_periodo, name="informe_prestamos_periodo"),
]
