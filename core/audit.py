"""
Utilidades de auditoría mínima (MVP).

Objetivo:
- Tener una API muy simple para registrar eventos relevantes sin acoplar demasiado
  las views/services al modelo AuditLog.

Decisiones:
- No se usan signals globales en MVP para evitar "magia" y sobre-registro.
- Registramos explícitamente desde los puntos clave (views/services).
"""

from __future__ import annotations

from typing import Any

from django.contrib.auth.models import AnonymousUser
from django.db import transaction

from .models import AuditLog


def audit_log(
    *,
    actor,
    action: str,
    entity: str,
    entity_id: int | None,
    message: str,
    payload: dict[str, Any] | None = None,
) -> AuditLog:
    """
    Crea un AuditLog.

    actor:
    - Puede ser request.user, o None/system.
    """
    actor_obj = None
    if actor and not isinstance(actor, AnonymousUser) and getattr(actor, "is_authenticated", False):
        actor_obj = actor

    log = AuditLog(
        actor=actor_obj,
        action=action,
        entity=entity,
        entity_id=entity_id,
        message=message,
        payload=payload,
    )
    log.full_clean()
    log.save()
    return log
