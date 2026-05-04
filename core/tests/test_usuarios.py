"""
Tests del módulo de Usuarios de Biblioteca (lectores).

Cobertura obligatoria:
- creación válida
- intento de crear con código duplicado (validación de form)
- modificación de usuario
- consulta de detalle de usuario
"""

from __future__ import annotations

from django.urls import reverse

from core.models import AuditLog, UsuarioBiblioteca
from core.tests.base import BaseMVPTestCase


class UsuariosTests(BaseMVPTestCase):
    def test_creacion_valida_usuario_lector(self):
        resp = self.client.post(
            reverse("core:usuarios_create"),
            data={
                "codigo": "U100",
                "nombre": "Ana Pérez",
                "tipo": "Adulto",
                "contacto": "ana@example.com",
                "estado": "ACTIVO",
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(UsuarioBiblioteca.objects.filter(codigo="U100").exists())

        # Auditoría: se registra CREATE
        self.assertTrue(
            AuditLog.objects.filter(action=AuditLog.Action.CREATE, entity="UsuarioBiblioteca", entity_id__isnull=False).exists()
        )

    def test_intento_crear_usuario_codigo_duplicado(self):
        self.crear_usuario_biblioteca(codigo="U200")

        resp = self.client.post(
            reverse("core:usuarios_create"),
            data={
                "codigo": "U200",
                "nombre": "Otro",
                "tipo": "Adulto",
                "contacto": "otro@example.com",
                "estado": "ACTIVO",
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        # El form devuelve error amigable en core/forms.py
        self.assertContains(resp, "Ya existe un usuario con este código.", status_code=200)

    def test_modificacion_usuario(self):
        u = self.crear_usuario_biblioteca(codigo="U300", nombre="Nombre Inicial")

        resp = self.client.post(
            reverse("core:usuarios_update", kwargs={"pk": u.pk}),
            data={
                "codigo": "U300",
                "nombre": "Nombre Modificado",
                "tipo": u.tipo,
                "contacto": u.contacto,
                "estado": u.estado,
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)

        u.refresh_from_db()
        self.assertEqual(u.nombre, "Nombre Modificado")

        self.assertTrue(
            AuditLog.objects.filter(
                action=AuditLog.Action.UPDATE,
                entity="UsuarioBiblioteca",
                entity_id=u.pk,
            ).exists()
        )

    def test_consulta_detalle_usuario(self):
        u = self.crear_usuario_biblioteca(codigo="U400")
        resp = self.client.get(reverse("core:usuarios_detail", kwargs={"pk": u.pk}))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "U400", status_code=200)
