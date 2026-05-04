"""
Servicios de dominio (MVP).

Motivo:
- Encapsular reglas de negocio para que las views sean delgadas.
- Facilitar pruebas y evitar duplicación de validaciones en varias pantallas.

Supuestos documentados (según contexto):
- Préstamo activo: fecha_devolucion IS NULL.
- UsuarioBiblioteca debe estar ACTIVO para recibir préstamo.
- Estado de Ejemplar es derivado: se considera Prestado si hay préstamo activo.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Ejemplar, Prestamo, Reserva, ReservaEstado, Titulo, UsuarioBiblioteca, UsuarioBibliotecaEstado


@dataclass(frozen=True)
class PrestamoInput:
    usuario_id: int
    ejemplar_id: int
    fecha_inicio: date
    fecha_prevista_devolucion: date


def validar_disponibilidad_ejemplar(ejemplar: Ejemplar) -> None:
    if ejemplar.esta_prestado:
        raise ValidationError("El ejemplar no está disponible (ya tiene un préstamo activo).")


def validar_usuario_activo(usuario: UsuarioBiblioteca) -> None:
    if usuario.estado != UsuarioBibliotecaEstado.ACTIVO:
        raise ValidationError("El usuario debe estar ACTIVO para registrar un préstamo.")


@transaction.atomic
def crear_prestamo(data: PrestamoInput) -> Prestamo:
    """
    Crea un préstamo aplicando reglas de negocio mínimas del MVP.

    Importante:
    - Se usa transacción para reducir problemas en caso de accesos concurrentes.
    - La unicidad del préstamo activo por ejemplar también está protegida por constraint
      (UniqueConstraint condicional) en el modelo Prestamo.
    """
    usuario = UsuarioBiblioteca.objects.select_for_update().get(pk=data.usuario_id)
    ejemplar = Ejemplar.objects.select_for_update().get(pk=data.ejemplar_id)

    validar_usuario_activo(usuario)
    validar_disponibilidad_ejemplar(ejemplar)

    prestamo = Prestamo(
        usuario=usuario,
        ejemplar=ejemplar,
        fecha_inicio=data.fecha_inicio,
        fecha_prevista_devolucion=data.fecha_prevista_devolucion,
        fecha_devolucion=None,
    )
    prestamo.full_clean()
    prestamo.save()
    return prestamo


@transaction.atomic
def registrar_devolucion(prestamo: Prestamo, fecha_devolucion: date | None = None) -> Prestamo:
    """
    Cierra un préstamo (devolución) manteniendo el historial consistente.

    Reglas:
    - No se puede devolver un préstamo ya cerrado.
    - La devolución queda registrada en `fecha_devolucion`.
    - El estado del ejemplar queda coherente al ser derivado (ya no hay préstamo activo).
    """
    if prestamo.fecha_devolucion is not None:
        raise ValidationError("El préstamo ya está cerrado.")

    prestamo.fecha_devolucion = fecha_devolucion or timezone.localdate()
    prestamo.full_clean()
    prestamo.save()
    return prestamo


def crear_reserva(*, usuario_id: int, titulo_id: int) -> Reserva:
    """
    Crea una reserva ACTIVA aplicando reglas mínimas del MVP.

    Reglas:
    - Usuario debe estar ACTIVO.
    - No permitir duplicidad: (usuario, titulo) con estado ACTIVA.
    """
    usuario = UsuarioBiblioteca.objects.get(pk=usuario_id)
    titulo = Titulo.objects.get(pk=titulo_id)

    validar_usuario_activo(usuario)

    existente = Reserva.objects.filter(usuario=usuario, titulo=titulo, estado=ReservaEstado.ACTIVA).first()
    if existente:
        raise ValidationError("Ya existe una reserva ACTIVA para este usuario y este título.")

    reserva = Reserva(usuario=usuario, titulo=titulo, estado=ReservaEstado.ACTIVA)
    reserva.full_clean()
    reserva.save()
    return reserva


@transaction.atomic
def cambiar_estado_reserva(reserva: Reserva, nuevo_estado: str) -> Reserva:
    """
    Cambio de estado simple:
    - ACTIVA -> CANCELADA
    - ACTIVA -> CUMPLIDA
    No se reabre en MVP.
    """
    if reserva.estado != ReservaEstado.ACTIVA:
        raise ValidationError("Solo se pueden cambiar reservas en estado ACTIVA.")

    if nuevo_estado not in {ReservaEstado.CANCELADA, ReservaEstado.CUMPLIDA}:
        raise ValidationError("Estado no válido.")

    reserva.estado = nuevo_estado
    reserva.full_clean()
    reserva.save()
    return reserva


def buscar_prestamo_activo_por_ejemplar(ejemplar_id: int) -> Prestamo:
    """
    Devuelve el préstamo activo de un ejemplar o lanza ValidationError si no existe.
    """
    prestamo = (
        Prestamo.objects.select_related("usuario", "ejemplar", "ejemplar__titulo")
        .filter(ejemplar_id=ejemplar_id, fecha_devolucion__isnull=True)
        .first()
    )
    if prestamo is None:
        raise ValidationError("No existe préstamo activo para este ejemplar.")
    return prestamo
