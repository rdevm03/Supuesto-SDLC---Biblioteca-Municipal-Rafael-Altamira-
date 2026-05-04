"""
Tests del módulo de Devoluciones.

Cobertura obligatoria:
- devolución válida
- intento de devolución sin préstamo activo
- el préstamo desaparece del listado de activos tras devolución
"""

from __future__ import annotations

from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from core.models import AuditLog, Prestamo
from core.tests.base import BaseMVPTestCase


class DevolucionesTests(BaseMVPTestCase):
    def test_devolucion_valida(self):
        usuario = self.crear_usuario_biblioteca(codigo="U1000")
        _, ejemplar = self.crear_titulo_y_ejemplar(codigo_titulo="T1000", codigo_ejemplar="E1000")

        # Crear préstamo (via vista de préstamo)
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

        # Devolver
        resp = self.client.post(
            reverse("core:devoluciones_create"),
            data={
                "ejemplar": ejemplar.pk,
                "fecha_devolucion": timezone.localdate(),
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Devolución registrada. El préstamo ha quedado cerrado.", status_code=200)

        prestamo.refresh_from_db()
        self.assertIsNotNone(prestamo.fecha_devolucion)

        # Auditoría: RETURN
        self.assertTrue(
            AuditLog.objects.filter(
                action=AuditLog.Action.RETURN,
                entity="Prestamo",
                entity_id=prestamo.pk,
            ).exists()
        )

    def test_intento_devolucion_sin_prestamo_activo(self):
        _, ejemplar = self.crear_titulo_y_ejemplar(codigo_titulo="T2000", codigo_ejemplar="E2000")

        resp = self.client.post(
            reverse("core:devoluciones_create"),
            data={
                "ejemplar": ejemplar.pk,
                "fecha_devolucion": timezone.localdate(),
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "No existe préstamo activo para este ejemplar.", status_code=200)

    def test_prestamo_desaparece_de_activos_tras_devolucion(self):
        usuario = self.crear_usuario_biblioteca(codigo="U3000")
        _, ejemplar = self.crear_titulo_y_ejemplar(codigo_titulo="T3000", codigo_ejemplar="E3000")

        # Crear préstamo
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
        resp_activos = self.client.get(reverse("core:prestamos_activos"))
        self.assertContains(resp_activos, "E3000", status_code=200)

        # Devolver
        self.client.post(
            reverse("core:devoluciones_create"),
            data={
                "ejemplar": ejemplar.pk,
                "fecha_devolucion": timezone.localdate(),
            },
            follow=True,
        )

        resp_activos2 = self.client.get(reverse("core:prestamos_activos"))
        self.assertNotContains(resp_activos2, "E3000", status_code=200)
