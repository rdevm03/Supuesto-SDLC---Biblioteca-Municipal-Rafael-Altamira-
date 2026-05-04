"""
Utilidades comunes de testing (MVP).

Decisiones:
- Usamos Django TestCase + Client (integración ligera).
- Creamos un usuario staff por defecto porque la app está protegida con `staff_required`.
- Helpers simples tipo “factory” sin dependencias externas.
"""

from __future__ import annotations

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.utils import timezone

from core.models import (
    Ejemplar,
    Prestamo,
    Reserva,
    ReservaEstado,
    Titulo,
    UsuarioBiblioteca,
    UsuarioBibliotecaEstado,
)

User = get_user_model()


class BaseMVPTestCase(TestCase):
    """
    Base para tests autenticados como staff.

    Nota:
    - `staff_required` suele redirigir a login si no estás autenticado.
    - Además, el decorador exige `is_staff=True`.
    """

    username = "staff"
    password = "staffpass"

    def setUp(self):
        self.client = Client()
        self.staff = User.objects.create_user(
            username=self.username,
            password=self.password,
            is_staff=True,
        )
        ok = self.client.login(username=self.username, password=self.password)
        assert ok, "No se pudo hacer login en setUp()"

    # ---- Helpers de datos ----

    def crear_usuario_biblioteca(
        self,
        *,
        codigo: str = "U001",
        nombre: str = "Usuario Uno",
        estado: str = UsuarioBibliotecaEstado.ACTIVO,
    ) -> UsuarioBiblioteca:
        return UsuarioBiblioteca.objects.create(
            codigo=codigo,
            nombre=nombre,
            tipo="Adulto",
            contacto=f"{codigo.lower()}@example.com",
            estado=estado,
        )

    def crear_titulo(
        self,
        *,
        codigo: str = "T001",
        nombre: str = "Libro Uno",
        autor: str = "Autor",
    ) -> Titulo:
        return Titulo.objects.create(codigo=codigo, nombre=nombre, autor=autor)

    def crear_ejemplar(
        self,
        *,
        titulo: Titulo,
        codigo: str = "E001",
    ) -> Ejemplar:
        return Ejemplar.objects.create(codigo=codigo, titulo=titulo)

    def crear_titulo_y_ejemplar(
        self,
        *,
        codigo_titulo: str = "T001",
        codigo_ejemplar: str = "E001",
    ) -> tuple[Titulo, Ejemplar]:
        titulo = self.crear_titulo(codigo=codigo_titulo)
        ejemplar = self.crear_ejemplar(titulo=titulo, codigo=codigo_ejemplar)
        return titulo, ejemplar

    def registrar_prestamo(
        self,
        *,
        usuario: UsuarioBiblioteca,
        ejemplar: Ejemplar,
        fecha_inicio=None,
        fecha_prevista=None,
    ) -> Prestamo:
        if fecha_inicio is None:
            fecha_inicio = timezone.localdate()
        if fecha_prevista is None:
            fecha_prevista = timezone.localdate() + timedelta(days=7)

        prestamo = Prestamo.objects.create(
            usuario=usuario,
            ejemplar=ejemplar,
            fecha_inicio=fecha_inicio,
            fecha_prevista_devolucion=fecha_prevista,
        )
        return prestamo

    def registrar_reserva(
        self,
        *,
        usuario: UsuarioBiblioteca,
        titulo: Titulo,
        estado: str = ReservaEstado.ACTIVA,
    ) -> Reserva:
        return Reserva.objects.create(usuario=usuario, titulo=titulo, estado=estado)
