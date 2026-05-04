"""
Informes básicos (MVP).

Informe implementado:
- Préstamos por período (filtro por fecha_inicio en rango).

Decisiones:
- GET con parámetros ?desde=YYYY-MM-DD&hasta=YYYY-MM-DD para ser demo-friendly.
- Si no se proporciona rango, por defecto: últimos 30 días.
- Resumen simple: total préstamos, activos vs cerrados, top usuarios/títulos.
"""

from __future__ import annotations

from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone
from django.views.generic import TemplateView

from .auth import staff_required
from .forms import InformePrestamosPeriodoForm
from .models import Prestamo


@staff_required
def informe_prestamos_periodo(request):
    form = InformePrestamosPeriodoForm(request.GET or None)
    form.is_valid()

    desde = form.cleaned_data.get("desde") if form.is_valid() else None
    hasta = form.cleaned_data.get("hasta") if form.is_valid() else None

    if not desde and not hasta:
        hasta = timezone.localdate()
        desde = hasta - timedelta(days=30)
    elif desde and not hasta:
        hasta = timezone.localdate()
    elif hasta and not desde:
        desde = hasta - timedelta(days=30)

    qs = (
        Prestamo.objects.select_related("usuario", "ejemplar", "ejemplar__titulo")
        .filter(fecha_inicio__gte=desde, fecha_inicio__lte=hasta)
        .order_by("-fecha_inicio", "-created_at")
    )

    total = qs.count()
    activos = qs.filter(fecha_devolucion__isnull=True).count()
    cerrados = total - activos

    top_usuarios = (
        qs.values("usuario__codigo", "usuario__nombre")
        .annotate(total=Count("id"))
        .order_by("-total", "usuario__codigo")[:5]
    )
    top_titulos = (
        qs.values("ejemplar__titulo__codigo", "ejemplar__titulo__nombre")
        .annotate(total=Count("id"))
        .order_by("-total", "ejemplar__titulo__codigo")[:5]
    )

    context = {
        "form": form,
        "desde": desde,
        "hasta": hasta,
        "prestamos": qs,
        "resumen": {
            "total": total,
            "activos": activos,
            "cerrados": cerrados,
        },
        "top_usuarios": top_usuarios,
        "top_titulos": top_titulos,
    }
    from django.shortcuts import render

    return render(request, "core/informe_prestamos_periodo.html", context)
