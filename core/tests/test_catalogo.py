"""
Tests del módulo Catálogo: Títulos y Ejemplares.

Cobertura obligatoria:
- creación válida de título
- intento de crear título con código duplicado
- creación válida de ejemplar asociado a título
- estado derivado de ejemplar disponible
- estado derivado de ejemplar prestado
"""

from __future__ import annotations

from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from core.models import Ejemplar, Prestamo, Titulo
from core.tests.base import BaseMVPTestCase


class CatalogoTests(BaseMVPTestCase):
    def test_creacion_valida_titulo(self):
        resp = self.client.post(
            reverse("core:titulos_create"),
            data={"codigo": "T100", "nombre": "El Quijote", "autor": "Cervantes"},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(Titulo.objects.filter(codigo="T100").exists())

    def test_intento_crear_titulo_codigo_duplicado(self):
        self.crear_titulo(codigo="T200")

        resp = self.client.post(
            reverse("core:titulos_create"),
            data={"codigo": "T200", "nombre": "Duplicado", "autor": "Autor"},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Ya existe un título con este código.", status_code=200)

    def test_creacion_valida_ejemplar_asociado_a_titulo(self):
        titulo = self.crear_titulo(codigo="T300")

        resp = self.client.post(
            reverse("core:ejemplares_create", kwargs={"titulo_pk": titulo.pk}),
            data={"codigo": "E300", "titulo": titulo.pk},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(Ejemplar.objects.filter(codigo="E300", titulo=titulo).exists())

    def test_estado_derivado_ejemplar_disponible(self):
        titulo, ejemplar = self.crear_titulo_y_ejemplar(codigo_titulo="T400", codigo_ejemplar="E400")
        ejemplar.refresh_from_db()
        self.assertFalse(ejemplar.esta_prestado)
        self.assertEqual(ejemplar.estado, "Disponible")

    def test_estado_derivado_ejemplar_prestado(self):
        usuario = self.crear_usuario_biblioteca(codigo="U500")
        titulo, ejemplar = self.crear_titulo_y_ejemplar(codigo_titulo="T500", codigo_ejemplar="E500")

        # Crear préstamo activo a nivel de modelo (es suficiente para comprobar estado derivado)
        Prestamo.objects.create(
            usuario=usuario,
            ejemplar=ejemplar,
            fecha_inicio=timezone.localdate(),
            fecha_prevista_devolucion=timezone.localdate() + timedelta(days=7),
        )

        ejemplar.refresh_from_db()
        self.assertTrue(ejemplar.esta_prestado)
        self.assertEqual(ejemplar.estado, "Prestado")
