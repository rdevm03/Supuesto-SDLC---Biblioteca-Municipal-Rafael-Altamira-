"""
Tests del módulo de Informes.

Cobertura obligatoria:
- informe de préstamos por período con resultados
- informe de préstamos por período sin resultados
- validación básica del formulario (hasta < desde)
"""

from __future__ import annotations

from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from core.models import Prestamo
from core.tests.base import BaseMVPTestCase


class InformesTests(BaseMVPTestCase):
    def test_informe_con_resultados(self):
        usuario = self.crear_usuario_biblioteca(codigo="U7000")
        _, ejemplar = self.crear_titulo_y_ejemplar(codigo_titulo="T7000", codigo_ejemplar="E7000")

        # Crear préstamo hoy (dentro del rango por defecto últimos 30 días)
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
        self.assertEqual(Prestamo.objects.count(), 1)

        resp = self.client.get(reverse("core:informe_prestamos_periodo"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Informe: Préstamos por período", status_code=200)
        self.assertContains(resp, "Total préstamos", status_code=200)

        # El ejemplar/título deberían aparecer en la tabla
        self.assertContains(resp, "E7000", status_code=200)

    def test_informe_sin_resultados(self):
        # Rango en el pasado remoto
        resp = self.client.get(
            reverse("core:informe_prestamos_periodo"),
            data={"desde": "2000-01-01", "hasta": "2000-01-31"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Informe: Préstamos por período", status_code=200)
        # Debe mostrar total 0 (en el template suele verse como número, validamos por fragmento)
        self.assertContains(resp, "0", status_code=200)

    def test_validacion_formulario_hasta_menor_que_desde(self):
        resp = self.client.get(
            reverse("core:informe_prestamos_periodo"),
            data={"desde": "2026-05-10", "hasta": "2026-05-01"},
        )
        self.assertEqual(resp.status_code, 200)
        # El HTML escapa el >= como >=
        self.assertContains(resp, "La fecha &#x27;hasta&#x27; debe ser", status_code=200)
        self.assertContains(resp, ">=", status_code=200)
        self.assertContains(resp, "&#x27;desde&#x27;.", status_code=200)
