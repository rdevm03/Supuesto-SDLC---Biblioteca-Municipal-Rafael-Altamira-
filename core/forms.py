"""
Formularios del MVP.

En este módulo: gestión de UsuarioBiblioteca (lectores).
Decisiones:
- ModelForm directo (simple para demo).
- Validaciones básicas:
  - normalización/limpieza de campos (strip)
  - código obligatorio y único (lo refuerza DB, pero damos feedback más claro).
"""

from __future__ import annotations

from django import forms
from django.core.exceptions import ValidationError

from datetime import timedelta

from django.utils import timezone

from .models import Ejemplar, Prestamo, ReservaEstado, Titulo, UsuarioBiblioteca


class TituloForm(forms.ModelForm):
    class Meta:
        model = Titulo
        fields = ["codigo", "nombre", "autor"]
        widgets = {
            "codigo": forms.TextInput(attrs={"class": "form-control", "autofocus": "autofocus"}),
            "nombre": forms.TextInput(attrs={"class": "form-control"}),
            "autor": forms.TextInput(attrs={"class": "form-control"}),
        }

    def clean_codigo(self) -> str:
        codigo = (self.cleaned_data.get("codigo") or "").strip()
        if not codigo:
            raise ValidationError("El código es obligatorio.")
        qs = Titulo.objects.filter(codigo=codigo)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError("Ya existe un título con este código.")
        return codigo

    def clean_nombre(self) -> str:
        nombre = (self.cleaned_data.get("nombre") or "").strip()
        if not nombre:
            raise ValidationError("El nombre es obligatorio.")
        return nombre

    def clean_autor(self) -> str:
        autor = (self.cleaned_data.get("autor") or "").strip()
        if not autor:
            raise ValidationError("El autor es obligatorio.")
        return autor


class EjemplarForm(forms.ModelForm):
    class Meta:
        model = Ejemplar
        fields = ["codigo", "titulo"]
        widgets = {
            "codigo": forms.TextInput(attrs={"class": "form-control", "autofocus": "autofocus"}),
            "titulo": forms.Select(attrs={"class": "form-select"}),
        }

    def clean_codigo(self) -> str:
        codigo = (self.cleaned_data.get("codigo") or "").strip()
        if not codigo:
            raise ValidationError("El código es obligatorio.")
        qs = Ejemplar.objects.filter(codigo=codigo)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError("Ya existe un ejemplar con este código.")
        return codigo


class PrestamoForm(forms.Form):
    """
    Formulario de registro de préstamo (MVP).

    Decisiones:
    - Usamos Form (no ModelForm) para controlar mejor:
      - mostrar solo ejemplares disponibles
      - validaciones de dominio antes de crear el Prestamo en services.py
    """

    usuario = forms.ModelChoiceField(
        queryset=UsuarioBiblioteca.objects.all().order_by("codigo"),
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Usuario",
    )
    ejemplar = forms.ModelChoiceField(
        queryset=Ejemplar.objects.select_related("titulo").all().order_by("codigo"),
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Ejemplar",
    )
    fecha_inicio = forms.DateField(
        initial=timezone.localdate,
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
        label="Fecha inicio",
    )
    fecha_prevista_devolucion = forms.DateField(
        initial=lambda: timezone.localdate() + timedelta(days=14),
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
        label="Fecha prevista devolución",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Mostrar solo ejemplares disponibles (estado derivado).
        prestados = Prestamo.objects.filter(fecha_devolucion__isnull=True).values_list("ejemplar_id", flat=True)
        self.fields["ejemplar"].queryset = (
            Ejemplar.objects.select_related("titulo")
            .exclude(id__in=prestados)
            .order_by("codigo")
        )

    def clean(self):
        cleaned = super().clean()
        fecha_inicio = cleaned.get("fecha_inicio")
        fecha_prevista = cleaned.get("fecha_prevista_devolucion")
        if fecha_inicio and fecha_prevista and fecha_prevista < fecha_inicio:
            raise ValidationError("La fecha prevista de devolución debe ser >= fecha inicio.")
        return cleaned


class DevolucionForm(forms.Form):
    """
    Formulario de devolución (MVP).

    Decisión:
    - Se elige el ejemplar; el sistema busca su préstamo activo y lo cierra.
    - Esto evita que el usuario tenga que conocer el id del préstamo.
    """

    ejemplar = forms.ModelChoiceField(
        queryset=Ejemplar.objects.select_related("titulo").all().order_by("codigo"),
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Ejemplar",
    )
    fecha_devolucion = forms.DateField(
        initial=timezone.localdate,
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
        label="Fecha devolución",
    )


class ReservaForm(forms.Form):
    """
    Formulario de reserva (MVP).

    Decisión: se reserva por TÍTULO.
    Validación de duplicidad y usuario activo se hace en services.py.
    """

    usuario = forms.ModelChoiceField(
        queryset=UsuarioBiblioteca.objects.all().order_by("codigo"),
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Usuario",
    )
    titulo = forms.ModelChoiceField(
        queryset=Titulo.objects.all().order_by("codigo"),
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Título",
    )


class ReservaEstadoForm(forms.Form):
    estado = forms.ChoiceField(
        choices=[
            (ReservaEstado.CANCELADA, "Cancelar"),
            (ReservaEstado.CUMPLIDA, "Marcar como cumplida"),
        ],
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Acción",
    )


class InformePrestamosPeriodoForm(forms.Form):
    """
    Filtro de informe de préstamos por período (MVP).

    Decisión:
    - Filtramos por fecha_inicio en rango [desde, hasta].
    - Si faltan fechas, usamos un rango por defecto (últimos 30 días) desde la vista.
    """

    desde = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
        label="Desde",
    )
    hasta = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
        label="Hasta",
    )

    def clean(self):
        cleaned = super().clean()
        desde = cleaned.get("desde")
        hasta = cleaned.get("hasta")
        if desde and hasta and hasta < desde:
            raise ValidationError("La fecha 'hasta' debe ser >= 'desde'.")
        return cleaned


class UsuarioBibliotecaForm(forms.ModelForm):
    class Meta:
        model = UsuarioBiblioteca
        fields = ["codigo", "nombre", "tipo", "contacto", "estado"]
        widgets = {
            "codigo": forms.TextInput(attrs={"class": "form-control", "autofocus": "autofocus"}),
            "nombre": forms.TextInput(attrs={"class": "form-control"}),
            "tipo": forms.TextInput(attrs={"class": "form-control"}),
            "contacto": forms.TextInput(attrs={"class": "form-control"}),
            "estado": forms.Select(attrs={"class": "form-select"}),
        }

    def clean_codigo(self) -> str:
        codigo = (self.cleaned_data.get("codigo") or "").strip()
        if not codigo:
            raise ValidationError("El código es obligatorio.")
        qs = UsuarioBiblioteca.objects.filter(codigo=codigo)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError("Ya existe un usuario con este código.")
        return codigo

    def clean_nombre(self) -> str:
        nombre = (self.cleaned_data.get("nombre") or "").strip()
        if not nombre:
            raise ValidationError("El nombre es obligatorio.")
        return nombre

    def clean_tipo(self) -> str:
        return (self.cleaned_data.get("tipo") or "").strip()

    def clean_contacto(self) -> str:
        return (self.cleaned_data.get("contacto") or "").strip()
