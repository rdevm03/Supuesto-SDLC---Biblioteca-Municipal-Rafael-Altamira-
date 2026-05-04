"""
Tests básicos (MVP) para Biblioteca Altamira.

Estrategia (mínima y didáctica):
- Usar Django TestCase + Client para probar flujos end-to-end (integración ligera):
  - login
  - creación de entidades vía vistas (usuarios, títulos/ejemplares)
  - préstamo/devolución/reserva vía vistas + validaciones
  - acceso a informe (y contenido básico)
- Usar factories simples (helpers) en vez de librerías externas (factory_boy) para mantener simplicidad.

Notas:
- Los tests asumen que las vistas están protegidas por staff_required y que existe un usuario staff.
- El foco está en el flujo principal, no en todos los edge cases ni en permisos finos.
"""

from __future__ import annotations

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Ejemplar, Prestamo, Reserva, ReservaEstado, Titulo, UsuarioBiblioteca, UsuarioBibliotecaEstado


User = get_user_model()


class BaseMVPTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.staff = User.objects.create_user(username="staff", password="staffpass", is_staff=True)
        self.client.login(username="staff", password="staffpass")

    def crear_usuario_biblioteca(self, codigo="U001", nombre="Usuario Uno"):
        return UsuarioBiblioteca.objects.create(
            codigo=codigo,
            nombre=nombre,
            tipo="Adulto",
            contacto="u1@example.com",
            estado=UsuarioBibliotecaEstado.ACTIVO,
        )

    def crear_titulo_y_ejemplar(self, codigo_titulo="T001", codigo_ejemplar="E001"):
        titulo = Titulo.objects.create(codigo=codigo_titulo, nombre="Libro Uno", autor="Autor")
        ejemplar = Ejemplar.objects.create(codigo=codigo_ejemplar, titulo=titulo)
        return titulo, ejemplar


class AuthTests(TestCase):
    def test_login_correcto(self):
        user = User.objects.create_user(username="demo", password="demopass", is_staff=True)
        c = Client()
        ok = c.login(username="demo", password="demopass")
        self.assertTrue(ok)


class UsuariosTests(BaseMVPTestCase):
    def test_creacion_usuario_biblioteca(self):
        url = reverse("core:usuarios_create")
        resp = self.client.post(
            url,
            data={
                "codigo": "U100",
                "nombre": "Ana Pérez",
                "tipo": "Adulto",
                "contacto": "ana@example.com",
                "estado": UsuarioBibliotecaEstado.ACTIVO,
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(UsuarioBiblioteca.objects.filter(codigo="U100").exists())


class CatalogoTests(BaseMVPTestCase):
    def test_creacion_titulo_y_ejemplar(self):
        # Crear título
        resp = self.client.post(
            reverse("core:titulos_create"),
            data={"codigo": "T100", "nombre": "El Quijote", "autor": "Cervantes"},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        titulo = Titulo.objects.get(codigo="T100")

        # Crear ejemplar asociado a título
        resp2 = self.client.post(
            reverse("core:ejemplares_create", kwargs={"titulo_pk": titulo.pk}),
            data={"codigo": "E100", "titulo": titulo.pk},
            follow=True,
        )
        self.assertEqual(resp2.status_code, 200)
        self.assertTrue(Ejemplar.objects.filter(codigo="E100", titulo=titulo).exists())


class PrestamosTests(BaseMVPTestCase):
    def test_prestamo_valido(self):
        usuario = self.crear_usuario_biblioteca()
        _, ejemplar = self.crear_titulo_y_ejemplar()

        resp = self.client.post(
            reverse("core:prestamos_create"),
            data={
                "usuario": usuario.pk,
                "ejemplar": ejemplar.pk,
                "fecha_inicio": timezone.localdate(),
                "fecha_prevista_devolucion": timezone.localdate() + timedelta(days=7),
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(Prestamo.objects.filter(ejemplar=ejemplar, fecha_devolucion__isnull=True).exists())

    def test_intento_prestamo_ejemplar_no_disponible(self):
        usuario1 = self.crear_usuario_biblioteca(codigo="U001")
        usuario2 = self.crear_usuario_biblioteca(codigo="U002")
        _, ejemplar = self.crear_titulo_y_ejemplar()

        # primer préstamo OK
        self.client.post(
            reverse("core:prestamos_create"),
            data={
                "usuario": usuario1.pk,
                "ejemplar": ejemplar.pk,
                "fecha_inicio": timezone.localdate(),
                "fecha_prevista_devolucion": timezone.localdate() + timedelta(days=7),
            },
            follow=True,
        )
        self.assertTrue(Prestamo.objects.filter(ejemplar=ejemplar, fecha_devolucion__isnull=True).exists())

        # segundo préstamo debería fallar (ya no disponible)
        resp = self.client.post(
            reverse("core:prestamos_create"),
            data={
                "usuario": usuario2.pk,
                "ejemplar": ejemplar.pk,  # aunque el form normalmente no lo ofrezca, forzamos el POST
                "fecha_inicio": timezone.localdate(),
                "fecha_prevista_devolucion": timezone.localdate() + timedelta(days=7),
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        # debe seguir habiendo 1 préstamo activo
        self.assertEqual(Prestamo.objects.filter(ejemplar=ejemplar, fecha_devolucion__isnull=True).count(), 1)
        # y debería aparecer error no-field en la respuesta
        self.assertContains(resp, "préstamo activo", status_code=200)


class DevolucionesTests(BaseMVPTestCase):
    def test_devolucion_valida(self):
        usuario = self.crear_usuario_biblioteca()
        _, ejemplar = self.crear_titulo_y_ejemplar()

        # préstamo
        self.client.post(
            reverse("core:prestamos_create"),
            data={
                "usuario": usuario.pk,
                "ejemplar": ejemplar.pk,
                "fecha_inicio": timezone.localdate(),
                "fecha_prevista_devolucion": timezone.localdate() + timedelta(days=7),
            },
            follow=True,
        )
        prestamo = Prestamo.objects.get(ejemplar=ejemplar, fecha_devolucion__isnull=True)

        # devolución
        resp = self.client.post(
            reverse("core:devoluciones_create"),
            data={"ejemplar": ejemplar.pk, "fecha_devolucion": timezone.localdate()},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        prestamo.refresh_from_db()
        self.assertIsNotNone(prestamo.fecha_devolucion)


class ReservasTests(BaseMVPTestCase):
    def test_reserva_valida(self):
        usuario = self.crear_usuario_biblioteca()
        titulo, _ = self.crear_titulo_y_ejemplar()

        resp = self.client.post(
            reverse("core:reservas_create"),
            data={"usuario": usuario.pk, "titulo": titulo.pk},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(Reserva.objects.filter(usuario=usuario, titulo=titulo, estado=ReservaEstado.ACTIVA).exists())


class InformesTests(BaseMVPTestCase):
    def test_informe_prestamos_periodo(self):
        usuario = self.crear_usuario_biblioteca()
        _, ejemplar = self.crear_titulo_y_ejemplar()

        # crear préstamo (para que el informe tenga datos)
        self.client.post(
            reverse("core:prestamos_create"),
            data={
                "usuario": usuario.pk,
                "ejemplar": ejemplar.pk,
                "fecha_inicio": timezone.localdate(),
                "fecha_prevista_devolucion": timezone.localdate() + timedelta(days=7),
            },
            follow=True,
        )

        url = reverse("core:informe_prestamos_periodo")
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Informe: Préstamos por período")
        self.assertContains(resp, "Total préstamos")
