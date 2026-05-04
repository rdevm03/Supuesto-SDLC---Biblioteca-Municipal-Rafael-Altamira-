"""
Tests del módulo de Préstamos.

Cobertura obligatoria:
- creación válida de préstamo
- intento de prestar ejemplar no disponible
- intento de prestar a usuario inactivo
- intento de crear préstamo con fecha prevista < fecha inicio (validación de PrestamoForm)
- listado de préstamos activos
- garantía de un único préstamo activo por ejemplar (constraint + service)
"""

from __future__ import annotations

from datetime import timedelta

from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from core.models import Prestamo, UsuarioBibliotecaEstado
from core.services import PrestamoInput, crear_prestamo
from core.tests.base import BaseMVPTestCase


class PrestamosTests(BaseMVPTestCase):
    def test_creacion_valida_prestamo(self):
        usuario = self.crear_usuario_biblioteca(codigo="U001")
        _, ejemplar = self.crear_titulo_y_ejemplar(codigo_titulo="T001", codigo_ejemplar="E001")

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

    def test_intento_prestar_ejemplar_no_disponible(self):
        usuario1 = self.crear_usuario_biblioteca(codigo="U010")
        usuario2 = self.crear_usuario_biblioteca(codigo="U011")
        _, ejemplar = self.crear_titulo_y_ejemplar(codigo_titulo="T010", codigo_ejemplar="E010")

        # Primer préstamo OK
        crear_prestamo(
            PrestamoInput(
                usuario_id=usuario1.pk,
                ejemplar_id=ejemplar.pk,
                fecha_inicio=timezone.localdate(),
                fecha_prevista_devolucion=timezone.localdate() + timedelta(days=7),
            )
        )

        # Segundo préstamo debe fallar por no disponibilidad
        with self.assertRaises(ValidationError) as ctx:
            crear_prestamo(
                PrestamoInput(
                    usuario_id=usuario2.pk,
                    ejemplar_id=ejemplar.pk,
                    fecha_inicio=timezone.localdate(),
                    fecha_prevista_devolucion=timezone.localdate() + timedelta(days=7),
                )
            )
        self.assertIn("no está disponible", str(ctx.exception))

    def test_intento_prestar_a_usuario_inactivo(self):
        usuario = self.crear_usuario_biblioteca(codigo="U020", estado=UsuarioBibliotecaEstado.INACTIVO)
        _, ejemplar = self.crear_titulo_y_ejemplar(codigo_titulo="T020", codigo_ejemplar="E020")

        with self.assertRaises(ValidationError) as ctx:
            crear_prestamo(
                PrestamoInput(
                    usuario_id=usuario.pk,
                    ejemplar_id=ejemplar.pk,
                    fecha_inicio=timezone.localdate(),
                    fecha_prevista_devolucion=timezone.localdate() + timedelta(days=7),
                )
            )
        self.assertIn("ACTIVO", str(ctx.exception))

    def test_intento_crear_prestamo_fecha_prevista_anterior_a_inicio(self):
        usuario = self.crear_usuario_biblioteca(codigo="U030")
        _, ejemplar = self.crear_titulo_y_ejemplar(codigo_titulo="T030", codigo_ejemplar="E030")

        resp = self.client.post(
            reverse("core:prestamos_create"),
            data={
                "usuario": usuario.pk,
                "ejemplar": ejemplar.pk,
                "fecha_inicio": timezone.localdate(),
                "fecha_prevista_devolucion": timezone.localdate() - timedelta(days=1),
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        # La validación es non-field error del PrestamoForm; en HTML el >= se escapa como >=
        self.assertContains(resp, "La fecha prevista de devoluci", status_code=200)

    def test_listado_prestamos_activos(self):
        usuario = self.crear_usuario_biblioteca(codigo="U040")
        _, ejemplar = self.crear_titulo_y_ejemplar(codigo_titulo="T040", codigo_ejemplar="E040")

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

        resp = self.client.get(reverse("core:prestamos_activos"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "E040", status_code=200)

    def test_garantia_unico_prestamo_activo_por_ejemplar(self):
        usuario = self.crear_usuario_biblioteca(codigo="U050")
        _, ejemplar = self.crear_titulo_y_ejemplar(codigo_titulo="T050", codigo_ejemplar="E050")

        # Creamos el primer préstamo (el modelo valida en save/full_clean).
        Prestamo.objects.create(
            usuario=usuario,
            ejemplar=ejemplar,
            fecha_inicio=timezone.localdate(),
            fecha_prevista_devolucion=timezone.localdate() + timedelta(days=7),
            fecha_devolucion=None,
        )

        # Segundo préstamo activo: debe fallar (ya sea por validación de modelo o constraint DB).
        with self.assertRaises(ValidationError):
            Prestamo.objects.create(
                usuario=usuario,
                ejemplar=ejemplar,
                fecha_inicio=timezone.localdate(),
                fecha_prevista_devolucion=timezone.localdate() + timedelta(days=7),
                fecha_devolucion=None,
            )
