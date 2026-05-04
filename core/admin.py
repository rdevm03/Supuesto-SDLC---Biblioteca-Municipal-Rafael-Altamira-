"""
Configuración de Django Admin para el MVP.

Objetivo:
- Permitir una demo y gestión interna rápida (CRUD) de Usuarios, Títulos, Ejemplares y Préstamos.
- Mantenerlo simple y útil: búsquedas por códigos, filtros por estado/fechas, y enlaces cómodos.

Nota sobre "Reserva" y "Auditoría":
- En el contexto del MVP, Reservas NO se implementan y la auditoría es "simplificada con timestamps".
- Por tanto, aquí NO se registran modelos de Reserva/Auditoría porque no existen en models.py.
  Si se añaden en el futuro, se podrán registrar siguiendo los patrones de este archivo.
"""

from django.contrib import admin

from .models import AuditLog, Ejemplar, Prestamo, Reserva, Titulo, UsuarioBiblioteca


@admin.register(UsuarioBiblioteca)
class UsuarioBibliotecaAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre", "tipo", "contacto", "estado", "created_at", "updated_at")
    search_fields = ("codigo", "nombre", "contacto", "tipo")
    list_filter = ("estado", "tipo", "created_at", "updated_at")
    ordering = ("codigo",)
    list_per_page = 50

    fieldsets = (
        (None, {"fields": ("codigo", "nombre", "estado")}),
        ("Datos", {"fields": ("tipo", "contacto")}),
        ("Trazabilidad", {"fields": ("created_at", "updated_at")}),
    )
    readonly_fields = ("created_at", "updated_at")


@admin.register(Titulo)
class TituloAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre", "autor", "created_at", "updated_at")
    search_fields = ("codigo", "nombre", "autor")
    list_filter = ("autor", "created_at", "updated_at")
    ordering = ("codigo",)
    list_per_page = 50

    fieldsets = (
        (None, {"fields": ("codigo", "nombre", "autor")}),
        ("Trazabilidad", {"fields": ("created_at", "updated_at")}),
    )
    readonly_fields = ("created_at", "updated_at")


@admin.register(Ejemplar)
class EjemplarAdmin(admin.ModelAdmin):
    list_display = ("codigo", "titulo", "estado", "created_at", "updated_at")
    search_fields = ("codigo", "titulo__codigo", "titulo__nombre", "titulo__autor")
    list_filter = ("titulo", "created_at", "updated_at")
    ordering = ("codigo",)
    list_select_related = ("titulo",)
    autocomplete_fields = ("titulo",)
    list_per_page = 50

    fieldsets = (
        (None, {"fields": ("codigo", "titulo")}),
        ("Trazabilidad", {"fields": ("created_at", "updated_at")}),
    )
    readonly_fields = ("created_at", "updated_at")

    @admin.display(description="Estado")
    def estado(self, obj: Ejemplar) -> str:
        # Estado derivado según préstamo activo (MVP).
        return obj.estado


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor", "action", "entity", "entity_id", "message")
    list_filter = ("action", "entity", "created_at")
    search_fields = ("message", "entity", "actor__username")
    readonly_fields = ("created_at", "updated_at", "actor", "action", "entity", "entity_id", "message", "payload")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Prestamo)
class PrestamoAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "ejemplar",
        "usuario",
        "fecha_inicio",
        "fecha_prevista_devolucion",
        "fecha_devolucion",
        "activo",
        "created_at",
    )
    search_fields = (
        "id",
        "ejemplar__codigo",
        "ejemplar__titulo__codigo",
        "ejemplar__titulo__nombre",
        "usuario__codigo",
        "usuario__nombre",
    )
    list_filter = (
        "fecha_devolucion",
        "fecha_inicio",
        "fecha_prevista_devolucion",
        "created_at",
    )
    ordering = ("-fecha_inicio", "-created_at")
    date_hierarchy = "fecha_inicio"
    list_select_related = ("usuario", "ejemplar", "ejemplar__titulo")
    autocomplete_fields = ("usuario", "ejemplar")
    list_per_page = 50

    fieldsets = (
        (None, {"fields": ("usuario", "ejemplar")}),
        ("Fechas", {"fields": ("fecha_inicio", "fecha_prevista_devolucion", "fecha_devolucion")}),
        ("Trazabilidad", {"fields": ("created_at", "updated_at")}),
    )
    readonly_fields = ("created_at", "updated_at")

    @admin.display(boolean=True, description="Activo")
    def activo(self, obj: Prestamo) -> bool:
        return obj.activo
