"""Reanudador (cada 30 min): quita DETENER cuando el motivo fue un bloqueo de Mercado Público (403, sitio saturado),
desde la hora `reanudar_bloqueos_desde`. Si el sitio sigue bloqueado, el primer descargador que lo note vuelve a
crear DETENER y se reintenta en la vuelta siguiente: un intento cada 30 minutos.

Un captcha real nunca se reanuda solo: espera la revisión de la usuaria."""
from __future__ import annotations

from datetime import datetime

from .carpetas import Carpetas, ahora


def _fecha(texto) -> datetime | None:
    try:
        return datetime.fromisoformat(str(texto)) if texto else None
    except ValueError:
        return None


def reanudar(carpetas: Carpetas, cfg: dict, momento: datetime | None = None) -> str:
    momento = momento or ahora()
    motivo = carpetas.detenido()
    if not motivo:
        return "sin detención"
    desde = _fecha(cfg.get("reanudar_bloqueos_desde"))
    if desde and momento < desde:
        return f"espera hasta {desde:%d-%m %H:%M}"
    if "bloqueo" not in motivo.lower() or "captcha" in motivo.lower().split("bloqueo")[0]:
        return "captcha: requiere revisión de la usuaria"
    carpetas.detener.unlink(missing_ok=True)
    carpetas.anotar("reanudador", f"DETENER quitado (era un bloqueo, no captcha): {motivo[:200]}")
    return "reanudado"
