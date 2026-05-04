"""
Vistas del módulo de reservas (MVP extra solicitado).

Decisión explícita:
- La reserva se realiza sobre un TÍTULO (no sobre ejemplar).

Funcionalidades mínimas:
- registrar reserva
- consultar reservas activas
- cambiar estado (cancelar / cumplida)
- evitar duplicidades conflictivas (usuario, titulo) activa

Todo protegido con staff_required.
"""

from __future__ import annotations

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import FormView, ListView

from .audit import audit_log
from .auth import staff_required
from .forms import ReservaEstadoForm, ReservaForm
from .models import AuditLog, Reserva, ReservaEstado
from .services import cambiar_estado_reserva, crear_reserva


class StaffRequiredMixin:
    @classmethod
    def as_view(cls, **initkwargs):
        view = super().as_view(**initkwargs)
        return staff_required(view)


class ReservaCreateView(StaffRequiredMixin, FormView):
    template_name = "core/reservas_form.html"
    form_class = ReservaForm
    success_url = reverse_lazy("core:reservas_activas")

    def form_valid(self, form):
        usuario = form.cleaned_data["usuario"]
        titulo = form.cleaned_data["titulo"]

        try:
            reserva = crear_reserva(usuario_id=usuario.pk, titulo_id=titulo.pk)
            audit_log(
                actor=self.request.user,
                action=AuditLog.Action.RESERVE,
                entity="Reserva",
                entity_id=reserva.pk,
                message=f"Reserva registrada (usuario={usuario.codigo}, titulo={titulo.codigo})",
            )
        except ValidationError as exc:
            form.add_error(None, exc.message)
            return self.form_invalid(form)

        messages.success(self.request, "Reserva registrada correctamente.")
        return super().form_valid(form)


class ReservasActivasListView(StaffRequiredMixin, ListView):
    model = Reserva
    template_name = "core/reservas_activas_list.html"
    context_object_name = "reservas"
    paginate_by = 25
    ordering = ["-created_at"]

    def get_queryset(self):
        return (
            Reserva.objects.select_related("usuario", "titulo")
            .filter(estado=ReservaEstado.ACTIVA)
            .order_by("-created_at")
        )


class ReservaCambiarEstadoView(StaffRequiredMixin, FormView):
    template_name = "core/reservas_estado_form.html"
    form_class = ReservaEstadoForm
    success_url = reverse_lazy("core:reservas_activas")

    def dispatch(self, request, *args, **kwargs):
        self.reserva = get_object_or_404(Reserva, pk=kwargs["pk"])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["reserva"] = self.reserva
        return ctx

    def form_valid(self, form):
        nuevo_estado = form.cleaned_data["estado"]
        try:
            cambiar_estado_reserva(self.reserva, nuevo_estado)
            audit_log(
                actor=self.request.user,
                action=AuditLog.Action.RESERVE_STATUS,
                entity="Reserva",
                entity_id=self.reserva.pk,
                message=f"Cambio estado reserva -> {nuevo_estado}",
                payload={"nuevo_estado": nuevo_estado},
            )
        except ValidationError as exc:
            form.add_error(None, exc.message)
            return self.form_invalid(form)

        messages.success(self.request, "Estado de la reserva actualizado.")
        return super().form_valid(form)
