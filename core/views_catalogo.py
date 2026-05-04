"""
Vistas del módulo de catálogo (Título) y ejemplares - MVP.

Funcionalidades mínimas:
- alta/listado/detalle de Título
- alta de Ejemplar asociado a un Título
- consulta de estado de Ejemplar (derivado) y consulta consolidada por título

Decisiones:
- CBVs genéricas para Título (List/Detail/Create).
- CreateView de Ejemplar contextualizada por título (se crea desde el detalle del título).
- Todo protegido con staff_required (solo personal).
"""

from __future__ import annotations

from django.contrib import messages
from django.shortcuts import get_object_or_404
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DetailView, ListView

from .audit import audit_log
from .auth import staff_required
from .forms import EjemplarForm, TituloForm
from .models import AuditLog, Ejemplar, Titulo


class StaffRequiredMixin:
    @classmethod
    def as_view(cls, **initkwargs):
        view = super().as_view(**initkwargs)
        return staff_required(view)


class TituloListView(StaffRequiredMixin, ListView):
    model = Titulo
    template_name = "core/titulos_list.html"
    context_object_name = "titulos"
    paginate_by = 25
    ordering = ["codigo"]


class TituloDetailView(StaffRequiredMixin, DetailView):
    model = Titulo
    template_name = "core/titulos_detail.html"
    context_object_name = "titulo"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        # Consolidado: ejemplares del título y su estado derivado.
        ctx["ejemplares"] = self.object.ejemplares.all().order_by("codigo")
        return ctx


class TituloCreateView(StaffRequiredMixin, CreateView):
    model = Titulo
    form_class = TituloForm
    template_name = "core/titulos_form.html"
    success_url = reverse_lazy("core:titulos_list")

    def form_valid(self, form):
        response = super().form_valid(form)
        audit_log(
            actor=self.request.user,
            action=AuditLog.Action.CREATE,
            entity="Titulo",
            entity_id=self.object.pk,
            message=f"Alta título {self.object.codigo}",
        )
        messages.success(self.request, "Título creado correctamente.")
        return response


class EjemplarCreateForTituloView(StaffRequiredMixin, CreateView):
    model = Ejemplar
    form_class = EjemplarForm
    template_name = "core/ejemplares_form.html"

    def dispatch(self, request, *args, **kwargs):
        self.titulo = get_object_or_404(Titulo, pk=kwargs["titulo_pk"])
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        initial = super().get_initial()
        initial["titulo"] = self.titulo
        return initial

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        # Forzar el título en el selector (evitamos errores en demo).
        form.fields["titulo"].queryset = Titulo.objects.filter(pk=self.titulo.pk)
        return form

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["titulo"] = self.titulo
        return ctx

    def form_valid(self, form):
        # Asegura que el ejemplar queda asociado al título indicado por URL.
        form.instance.titulo = self.titulo
        response = super().form_valid(form)
        audit_log(
            actor=self.request.user,
            action=AuditLog.Action.CREATE,
            entity="Ejemplar",
            entity_id=self.object.pk,
            message=f"Alta ejemplar {self.object.codigo} (título {self.titulo.codigo})",
        )
        messages.success(self.request, "Ejemplar creado correctamente.")
        return response

    def get_success_url(self):
        return reverse("core:titulos_detail", kwargs={"pk": self.titulo.pk})
