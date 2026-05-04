"""
Tests del módulo de Auditoría (AuditLog).

Cobertura obligatoria (mínima y alineada con el proyecto):
- acceso al modelo en entorno de test
- comprobación de que se generan entradas para operaciones auditadas desde views:
  - alta usuario (CREATE UsuarioBiblioteca)
  - devolución (RETURN Prestamo)
  - reserva (RESERVE Reserva)
  - cambio estado reserva (RESERVE_STATUS Reserva)

Nota:
- No se testea “portal público” ni integraciones externas.
- No se asume auditoría automática por signals (el propio proyecto evita “magia”).
"""

from __future__ import annotations

from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from core.models import AuditLog, Prestamo
from core.tests.base import BaseMVPTestCase


class AuditoriaTests(BaseMVPTestCase):
    def test_puede_crear_y_leer_auditlog_en_tests(self):
        AuditLog.objects.create(
            actor=self.staff,
            action=AuditLog.Action.CREATE,
            entity="Test",
            entity_id=1,
            message="Evento de prueba",
            payload={"k": "v"},
        )
        self.assertEqual(AuditLog.objects.count(), 1)

    def test_auditoria_alta_usuario(self):
        self.client.post(
            reverse("core:usuarios_create"),
            data={
                "codigo": "UAUD1",
                "nombre": "Usuario Audit",
                "tipo": "Adulto",
                "contacto": "uaud1@example.com",
                "estado": "ACTIVO",
            },
            follow=True,
        )
        self.assertTrue(
            AuditLog.objects.filter(action=AuditLog.Action.CREATE, entity="UsuarioBiblioteca").exists()
        )

    def test_auditoria_devolucion(self):
        usuario = self.crear_usuario_biblioteca(codigo="UAUD2")
        _, ejemplar = self.crear_titulo_y_ejemplar(codigo_titulo="TAUD2", codigo_ejemplar="EAUD2")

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

        # devolución (audita RETURN)
        self.client.post(
            reverse("core:devoluciones_create"),
            data={"ejemplar": ejemplar.pk, "fecha_devolucion": timezone.localdate()},
            follow=True,
        )
        self.assertTrue(
            AuditLog.objects.filter(action=AuditLog.Action.RETURN, entity="Prestamo", entity_id=prestamo.pk).exists()
        )

    def test_auditoria_reserva_y_cambio_estado(self):
        usuario = self.crear_usuario_biblioteca(codigo="UAUD3")
        titulo = self.crear_titulo(codigo="TAUD3")

        # crear reserva (RESERVE)
        resp = self.client.post(
            reverse("core:reservas_create"),
            data={"usuario": usuario.pk, "titulo": titulo.pk},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        log_reserve = AuditLog.objects.filter(action=AuditLog.Action.RESERVE, entity="Reserva").order_by("-created_at").first()
        self.assertIsNotNone(log_reserve)

        # cambiar estado (RESERVE_STATUS)
        reserva_id = log_reserve.entity_id
        resp2 = self.client.post(
            reverse("core:reservas_estado", kwargs={"pk": reserva_id}),
            data={"estado": "CANCELADA"},
            follow=True,
        )
        self.assertEqual(resp2.status_code, 200)
        self.assertTrue(
            AuditLog.objects.filter(action=AuditLog.Action.RESERVE_STATUS, entity="Reserva", entity_id=reserva_id).exists()
        )
