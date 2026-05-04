"""
Vistas del módulo: Usuarios de Biblioteca (lectores) - MVP.

Funcionalidades mínimas:
- listado
- detalle
- alta
- edición
- consulta de estado (en detalle/listado)

Decisiones:
- Usamos CBVs genéricas (ListView/DetailView/CreateView/UpdateView) para código limpio.
- Protegemos todo con staff_required (solo personal).
"""

from __future__ import annotations

from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from .audit import audit_log
from .auth import staff_required
from .forms import UsuarioBibliotecaForm
from .models import AuditLog, UsuarioBiblioteca


class StaffRequiredMixin:
    """Mixin simple para aplicar el decorador staff_required a CBVs."""

    @classmethod
    def as_view(cls, **initkwargs):
        view = super().as_view(**initkwargs)
        return staff_required(view)


class UsuarioBibliotecaListView(StaffRequiredMixin, ListView):
    model = UsuarioBiblioteca
    template_name = "core/usuarios_list.html"
    context_object_name = "usuarios"
    paginate_by = 25
    ordering = ["codigo"]


class UsuarioBibliotecaDetailView(StaffRequiredMixin, DetailView):
    model = UsuarioBiblioteca
    template_name = "core/usuarios_detail.html"
    context_object_name = "usuario"


class UsuarioBibliotecaCreateView(StaffRequiredMixin, CreateView):
    """
    Auditoría:
    - Registramos el alta en AuditLog.
    """

    model = UsuarioBiblioteca
    form_class = UsuarioBibliotecaForm
    template_name = "core/usuarios_form.html"
    success_url = reverse_lazy("core:usuarios_list")

    def form_valid(self, form):
        response = super().form_valid(form)
        audit_log(
            actor=self.request.user,
            action=AuditLog.Action.CREATE,
            entity="UsuarioBiblioteca",
            entity_id=self.object.pk,
            message=f"Alta usuario biblioteca {self.object.codigo}",
        )
        messages.success(self.request, "Usuario de biblioteca creado correctamente.")
        return response


class UsuarioBibliotecaUpdateView(StaffRequiredMixin, UpdateView):
    """
    Auditoría:
    - Registramos la modificación en AuditLog (payload mínimo).
    """

    model = UsuarioBiblioteca
    form_class = UsuarioBibliotecaForm
    template_name = "core/usuarios_form.html"

    def get_success_url(self):
        return reverse_lazy("core:usuarios_detail", kwargs={"pk": self.object.pk})

    def form_valid(self, form):
        before = UsuarioBiblioteca.objects.get(pk=self.get_object().pk)
        response = super().form_valid(form)

        audit_log(
            actor=self.request.user,
            action=AuditLog.Action.UPDATE,
            entity="UsuarioBiblioteca",
            entity_id=self.object.pk,
            message=f"Modificación usuario biblioteca {self.object.codigo}",
            payload={
                "before": {"nombre": before.nombre, "estado": before.estado},
                "after": {"nombre": self.object.nombre, "estado": self.object.estado},
            },
        )
        messages.success(self.request, "Usuario de biblioteca actualizado correctamente.")
        return response
