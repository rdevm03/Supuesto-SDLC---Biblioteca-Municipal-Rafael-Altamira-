"""
Vistas del módulo de devoluciones (MVP).

Funcionalidades mínimas:
- registrar devolución
- verificar préstamo activo
- cerrar préstamo (fecha_devolucion)
- estado del ejemplar queda actualizado al ser derivado

Decisiones:
- FormView: selección de ejemplar + fecha devolución.
- La regla "no devolver sin préstamo activo" vive en services.py.
"""

from __future__ import annotations

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.urls import reverse_lazy
from django.views.generic import FormView

from .audit import audit_log
from .auth import staff_required
from .forms import DevolucionForm
from .models import AuditLog
from .services import buscar_prestamo_activo_por_ejemplar, registrar_devolucion


class StaffRequiredMixin:
    @classmethod
    def as_view(cls, **initkwargs):
        view = super().as_view(**initkwargs)
        return staff_required(view)


class DevolucionCreateView(StaffRequiredMixin, FormView):
    template_name = "core/devoluciones_form.html"
    form_class = DevolucionForm
    success_url = reverse_lazy("core:prestamos_activos")

    def form_valid(self, form):
        ejemplar = form.cleaned_data["ejemplar"]
        fecha_devolucion = form.cleaned_data["fecha_devolucion"]

        try:
            prestamo = buscar_prestamo_activo_por_ejemplar(ejemplar_id=ejemplar.pk)
            registrar_devolucion(prestamo, fecha_devolucion=fecha_devolucion)
            audit_log(
                actor=self.request.user,
                action=AuditLog.Action.RETURN,
                entity="Prestamo",
                entity_id=prestamo.pk,
                message=f"Devolución registrada (ejemplar={ejemplar.codigo})",
                payload={"ejemplar_id": ejemplar.pk, "fecha_devolucion": str(fecha_devolucion)},
            )
        except ValidationError as exc:
            form.add_error(None, exc.message)
            return self.form_invalid(form)

        messages.success(self.request, "Devolución registrada. El préstamo ha quedado cerrado.")
        return super().form_valid(form)
