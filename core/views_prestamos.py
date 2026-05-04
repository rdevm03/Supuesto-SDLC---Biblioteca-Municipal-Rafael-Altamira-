"""
Vistas del módulo de préstamos (MVP).

Funcionalidades mínimas:
- registrar préstamo (con validaciones de dominio en services.py)
- consultar préstamos activos

Decisiones:
- Usamos un FormView para registrar préstamo (no ModelForm).
- ListView filtrada por activos.
- Todo protegido con staff_required.
"""

from __future__ import annotations

from django.contrib import messages
from django.db.models import Q
from django.urls import reverse_lazy
from django.views.generic import FormView, ListView

from .audit import audit_log
from .auth import staff_required
from .forms import PrestamoForm
from .models import AuditLog, Prestamo
from .services import PrestamoInput, crear_prestamo


class StaffRequiredMixin:
    @classmethod
    def as_view(cls, **initkwargs):
        view = super().as_view(**initkwargs)
        return staff_required(view)


class PrestamoCreateView(StaffRequiredMixin, FormView):
    template_name = "core/prestamos_form.html"
    form_class = PrestamoForm
    success_url = reverse_lazy("core:prestamos_activos")

    def form_valid(self, form):
        usuario = form.cleaned_data["usuario"]
        ejemplar = form.cleaned_data["ejemplar"]
        fecha_inicio = form.cleaned_data["fecha_inicio"]
        fecha_prevista = form.cleaned_data["fecha_prevista_devolucion"]

        try:
            prestamo = crear_prestamo(
                PrestamoInput(
                    usuario_id=usuario.pk,
                    ejemplar_id=ejemplar.pk,
                    fecha_inicio=fecha_inicio,
                    fecha_prevista_devolucion=fecha_prevista,
                )
            )
        except Exception as exc:
            # Mostrar errores de dominio de forma amigable en la UI.
            form.add_error(None, str(exc))
            return self.form_invalid(form)

        audit_log(
            actor=self.request.user,
            action=AuditLog.Action.LOAN,
            entity="Prestamo",
            entity_id=prestamo.pk,
            message=f"Préstamo registrado (ejemplar={ejemplar.codigo}, usuario={usuario.codigo})",
            payload={
                "usuario_id": usuario.pk,
                "ejemplar_id": ejemplar.pk,
                "fecha_inicio": str(fecha_inicio),
                "fecha_prevista_devolucion": str(fecha_prevista),
            },
        )
        messages.success(self.request, f"Préstamo registrado (id={prestamo.pk}).")
        return super().form_valid(form)


class PrestamoActivosListView(StaffRequiredMixin, ListView):
    model = Prestamo
    template_name = "core/prestamos_activos_list.html"
    context_object_name = "prestamos"
    paginate_by = 25
    ordering = ["-fecha_inicio", "-created_at"]

    def get_queryset(self):
        return (
            Prestamo.objects.select_related("usuario", "ejemplar", "ejemplar__titulo")
            .filter(fecha_devolucion__isnull=True)
            .order_by("-fecha_inicio", "-created_at")
        )
