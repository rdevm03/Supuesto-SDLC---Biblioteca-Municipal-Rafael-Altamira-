"""
Tests del módulo de Reservas (simplificadas).

Cobertura obligatoria:
- creación válida de reserva
- intento de duplicar reserva activa (mismo usuario y título)
- listado de reservas activas
- cambio válido a CANCELADA
- cambio válido a CUMPLIDA
- intento de cambio de estado sobre reserva no activa
"""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.urls import reverse

from core.models import AuditLog, Reserva, ReservaEstado
from core.services import cambiar_estado_reserva, crear_reserva
from core.tests.base import BaseMVPTestCase


class ReservasTests(BaseMVPTestCase):
    def test_creacion_valida_reserva(self):
        usuario = self.crear_usuario_biblioteca(codigo="U900")
        titulo = self.crear_titulo(codigo="T900")

        resp = self.client.post(
            reverse("core:reservas_create"),
            data={"usuario": usuario.pk, "titulo": titulo.pk},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(Reserva.objects.filter(usuario=usuario, titulo=titulo, estado=ReservaEstado.ACTIVA).exists())
        self.assertTrue(
            AuditLog.objects.filter(action=AuditLog.Action.RESERVE, entity="Reserva").exists()
        )

    def test_intento_duplicar_reserva_activa_mismo_usuario_titulo(self):
        usuario = self.crear_usuario_biblioteca(codigo="U901")
        titulo = self.crear_titulo(codigo="T901")

        crear_reserva(usuario_id=usuario.pk, titulo_id=titulo.pk)

        resp = self.client.post(
            reverse("core:reservas_create"),
            data={"usuario": usuario.pk, "titulo": titulo.pk},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Ya existe una reserva ACTIVA", status_code=200)

    def test_listado_reservas_activas(self):
        usuario = self.crear_usuario_biblioteca(codigo="U902")
        titulo = self.crear_titulo(codigo="T902")

        crear_reserva(usuario_id=usuario.pk, titulo_id=titulo.pk)

        resp = self.client.get(reverse("core:reservas_activas"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "U902", status_code=200)
        self.assertContains(resp, "T902", status_code=200)

    def test_cambio_estado_cancelada(self):
        usuario = self.crear_usuario_biblioteca(codigo="U903")
        titulo = self.crear_titulo(codigo="T903")
        reserva = crear_reserva(usuario_id=usuario.pk, titulo_id=titulo.pk)

        resp = self.client.post(
            reverse("core:reservas_estado", kwargs={"pk": reserva.pk}),
            data={"estado": ReservaEstado.CANCELADA},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado, ReservaEstado.CANCELADA)

        self.assertTrue(
            AuditLog.objects.filter(
                action=AuditLog.Action.RESERVE_STATUS,
                entity="Reserva",
                entity_id=reserva.pk,
            ).exists()
        )

    def test_cambio_estado_cumplida(self):
        usuario = self.crear_usuario_biblioteca(codigo="U904")
        titulo = self.crear_titulo(codigo="T904")
        reserva = crear_reserva(usuario_id=usuario.pk, titulo_id=titulo.pk)

        resp = self.client.post(
            reverse("core:reservas_estado", kwargs={"pk": reserva.pk}),
            data={"estado": ReservaEstado.CUMPLIDA},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        reserva.refresh_from_db()
        self.assertEqual(reserva.estado, ReservaEstado.CUMPLIDA)

    def test_intento_cambio_estado_reserva_no_activa(self):
        usuario = self.crear_usuario_biblioteca(codigo="U905")
        titulo = self.crear_titulo(codigo="T905")
        reserva = crear_reserva(usuario_id=usuario.pk, titulo_id=titulo.pk)
        # Cerramos la reserva primero
        cambiar_estado_reserva(reserva, ReservaEstado.CANCELADA)

        resp = self.client.post(
            reverse("core:reservas_estado", kwargs={"pk": reserva.pk}),
            data={"estado": ReservaEstado.CUMPLIDA},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Solo se pueden cambiar reservas en estado ACTIVA.", status_code=200)
