"""
Modelos del MVP: Biblioteca Municipal “Rafael Altamira”.

Entidades según el documento de contexto:
- UsuarioBiblioteca (lector)
- Titulo
- Ejemplar
- Prestamo

Decisiones (MVP, documentadas):
- App única `core` (según contexto).
- Estado del ejemplar NO se persiste: es derivado del préstamo activo (fecha_devolucion IS NULL).
- No se implementan Reservas en MVP.
- No se permiten borrados desde interfaz (eso se resuelve en admin/views); a nivel DB se usa PROTECT en FKs.
"""

from __future__ import annotations

from datetime import date

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone


class TimeStampedModel(models.Model):
    """Mixin simple para trazabilidad básica (MVP)."""

    created_at = models.DateTimeField(auto_now_add=True, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class UsuarioBibliotecaEstado(models.TextChoices):
    ACTIVO = "ACTIVO", "Activo"
    INACTIVO = "INACTIVO", "Inactivo"


class UsuarioBiblioteca(TimeStampedModel):
    """
    Lector de la biblioteca (no confundir con UsuarioSistema = Django User).

    Campos según contexto:
    - codigo (unique)
    - nombre
    - tipo
    - contacto
    - estado (ACTIVO/INACTIVO)
    """

    codigo = models.CharField(max_length=50, unique=True)
    nombre = models.CharField(max_length=255)
    tipo = models.CharField(max_length=50)
    contacto = models.CharField(max_length=255)
    estado = models.CharField(
        max_length=10,
        choices=UsuarioBibliotecaEstado.choices,
        default=UsuarioBibliotecaEstado.ACTIVO,
    )

    class Meta:
        verbose_name = "Usuario de biblioteca"
        verbose_name_plural = "Usuarios de biblioteca"
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} - {self.nombre}"


class Titulo(TimeStampedModel):
    """
    Título bibliográfico.

    Campos según contexto:
    - codigo (unique)
    - nombre
    - autor
    - created_at
    """

    codigo = models.CharField(max_length=50, unique=True)
    nombre = models.CharField(max_length=255)
    autor = models.CharField(max_length=255)

    class Meta:
        verbose_name = "Título"
        verbose_name_plural = "Títulos"
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} - {self.nombre}"


class Ejemplar(TimeStampedModel):
    """
    Ejemplar físico (copia) de un Titulo.

    Campos según contexto:
    - codigo (unique)
    - titulo (FK)
    - created_at

    Estado:
    - Derivado dinámicamente (Disponible/Prestado) según préstamo activo.
    """

    codigo = models.CharField(max_length=50, unique=True)
    titulo = models.ForeignKey(Titulo, on_delete=models.PROTECT, related_name="ejemplares")

    class Meta:
        verbose_name = "Ejemplar"
        verbose_name_plural = "Ejemplares"
        ordering = ["codigo"]

    def __str__(self) -> str:
        return f"{self.codigo} ({self.titulo.codigo})"

    @property
    def esta_prestado(self) -> bool:
        """True si existe un préstamo activo (fecha_devolucion NULL) para este ejemplar."""
        return self.prestamos.filter(fecha_devolucion__isnull=True).exists()

    @property
    def estado(self) -> str:
        """Estado derivado: 'Disponible' o 'Prestado'."""
        return "Prestado" if self.esta_prestado else "Disponible"


class ReservaEstado(models.TextChoices):
    ACTIVA = "ACTIVA", "Activa"
    CANCELADA = "CANCELADA", "Cancelada"
    CUMPLIDA = "CUMPLIDA", "Cumplida"


class Reserva(TimeStampedModel):
    """
    Reserva (MVP extra solicitado).

    Decisión (por simplicidad y explicitud):
    - La reserva se realiza sobre un **TITULO**, no sobre un ejemplar.
      Motivo: el lector normalmente reserva "el libro" y cuando haya un ejemplar disponible
      se le podrá asignar (esa asignación no se implementa en el MVP).

    Reglas mínimas:
    - Reserva activa = estado ACTIVA.
    - Evitar duplicidad conflictiva: no se permite más de una reserva ACTIVA
      para el mismo (usuario, titulo).
    """

    usuario = models.ForeignKey(
        UsuarioBiblioteca,
        on_delete=models.PROTECT,
        related_name="reservas",
    )
    titulo = models.ForeignKey(
        Titulo,
        on_delete=models.PROTECT,
        related_name="reservas",
    )
    estado = models.CharField(
        max_length=10,
        choices=ReservaEstado.choices,
        default=ReservaEstado.ACTIVA,
    )

    class Meta:
        verbose_name = "Reserva"
        verbose_name_plural = "Reservas"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "titulo"],
                condition=Q(estado=ReservaEstado.ACTIVA),
                name="uniq_reserva_activa_usuario_titulo",
            )
        ]

    def __str__(self) -> str:
        return f"Reserva #{self.pk or '—'} - {self.usuario.codigo} → {self.titulo.codigo} ({self.estado})"


class AuditLog(TimeStampedModel):
    """
    Trazabilidad mínima (didáctica) para el MVP.

    Objetivo:
    - Registrar operaciones relevantes para demo y control interno,
      sin sobrediseñar (no hay auditoría completa tipo "event sourcing").

    Qué guarda:
    - actor (Django User opcional) -> quién realizó la operación
    - action -> tipo de operación (CREATE/UPDATE/...)
    - entity -> entidad afectada (UsuarioBiblioteca, Titulo, Prestamo, ...)
    - entity_id -> PK de la entidad
    - message -> texto corto (humano)
    - payload -> JSON opcional con datos mínimos (antes/después parcial)

    Limitaciones:
    - No captura automáticamente todas las modificaciones (solo donde la llamemos).
    - No garantiza 100% de cobertura si se modifica vía admin/ORM directo sin pasar por services/views.
    """

    class Action(models.TextChoices):
        CREATE = "CREATE", "Create"
        UPDATE = "UPDATE", "Update"
        LOAN = "LOAN", "Loan"
        RETURN = "RETURN", "Return"
        RESERVE = "RESERVE", "Reserve"
        RESERVE_STATUS = "RESERVE_STATUS", "Reserve status"

    actor = models.ForeignKey(
        "auth.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=30, choices=Action.choices)
    entity = models.CharField(max_length=50)
    entity_id = models.PositiveIntegerField(null=True, blank=True)
    message = models.CharField(max_length=255)
    payload = models.JSONField(null=True, blank=True)

    class Meta:
        verbose_name = "Audit log"
        verbose_name_plural = "Audit logs"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        who = self.actor.username if self.actor else "system"
        return f"[{self.created_at:%Y-%m-%d %H:%M}] {who} {self.action} {self.entity}({self.entity_id})"


class Prestamo(TimeStampedModel):
    """
    Préstamo de un ejemplar a un usuario.

    Reglas del contexto:
    - RN-01: No se puede prestar un ejemplar no disponible.
    - RN-02: Registrar fecha_inicio y fecha_prevista_devolucion.
    - RN-03: Un ejemplar solo puede tener un préstamo activo.
    - Préstamo activo = fecha_devolucion IS NULL.
    - Integridad: fecha_prevista >= fecha_inicio; fecha_devolucion >= fecha_inicio.

    Nota:
    - La condición de carrera (dos préstamos simultáneos) se mitiga con una restricción
      única condicional (si el motor la soporta). SQLite la soporta como índice parcial.
    """

    usuario = models.ForeignKey(
        UsuarioBiblioteca,
        on_delete=models.PROTECT,
        related_name="prestamos",
    )
    ejemplar = models.ForeignKey(
        Ejemplar,
        on_delete=models.PROTECT,
        related_name="prestamos",
    )

    fecha_inicio = models.DateField()
    fecha_prevista_devolucion = models.DateField()
    fecha_devolucion = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = "Préstamo"
        verbose_name_plural = "Préstamos"
        ordering = ["-fecha_inicio", "-created_at"]
        constraints = [
            # Un único préstamo activo por ejemplar.
            models.UniqueConstraint(
                fields=["ejemplar"],
                condition=Q(fecha_devolucion__isnull=True),
                name="uniq_prestamo_activo_por_ejemplar",
            ),
            # Fechas coherentes
            models.CheckConstraint(
                check=Q(fecha_prevista_devolucion__gte=models.F("fecha_inicio")),
                name="chk_prevista_gte_inicio",
            ),
            # Si hay devolución, debe ser >= inicio
            models.CheckConstraint(
                check=Q(fecha_devolucion__isnull=True) | Q(fecha_devolucion__gte=models.F("fecha_inicio")),
                name="chk_devolucion_gte_inicio_or_null",
            ),
        ]

    def __str__(self) -> str:
        estado = "ACTIVO" if self.fecha_devolucion is None else "CERRADO"
        return f"Préstamo #{self.pk or '—'} - {self.ejemplar.codigo} → {self.usuario.codigo} ({estado})"

    @property
    def activo(self) -> bool:
        return self.fecha_devolucion is None

    def clean(self) -> None:
        """
        Validaciones de modelo (complementarias a constraints):
        - Usuario debe estar ACTIVO para recibir préstamo (supuesto adoptado en el contexto).
        - No permitir crear un préstamo activo si ya existe otro activo (además de la constraint).
        """
        super().clean()

        if self.usuario_id and self.usuario.estado != UsuarioBibliotecaEstado.ACTIVO:
            raise ValidationError({"usuario": "El usuario debe estar ACTIVO para poder recibir un préstamo."})

        # Validación "amigable" (evita esperar al error de DB).
        if self.ejemplar_id and self.fecha_devolucion is None:
            qs = Prestamo.objects.filter(ejemplar_id=self.ejemplar_id, fecha_devolucion__isnull=True)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError({"ejemplar": "Este ejemplar ya tiene un préstamo activo."})

        if self.fecha_prevista_devolucion and self.fecha_inicio:
            if self.fecha_prevista_devolucion < self.fecha_inicio:
                raise ValidationError(
                    {"fecha_prevista_devolucion": "La fecha prevista debe ser igual o posterior a la fecha de inicio."}
                )

        if self.fecha_devolucion and self.fecha_inicio:
            if self.fecha_devolucion < self.fecha_inicio:
                raise ValidationError({"fecha_devolucion": "La fecha de devolución no puede ser anterior al inicio."})

    def save(self, *args, **kwargs):
        # Asegura que se ejecuten validaciones de modelo al guardar (útil en admin).
        self.full_clean()
        return super().save(*args, **kwargs)

    def registrar_devolucion_hoy(self) -> None:
        """
        Utilidad simple (MVP): registrar devolución con la fecha actual.
        La lógica "oficial" del dominio irá en services.py en la siguiente iteración.
        """
        if not self.activo:
            raise ValidationError("El préstamo ya está cerrado.")
        self.fecha_devolucion = timezone.localdate()
        self.save()
