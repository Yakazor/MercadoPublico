"""Cierre: cada bot se desactiva solo cuando termina su trabajo (pedido de la usuaria, 04-12).

Orden: descargadores (cola vacía) → analista jr (sus equipos ya bajados y analizados) → director (nada por revisar)
→ analista Sonnet (después del director, porque corrige lo devuelto) → publicador (última subida) y tareas de
apoyo (elector, vigilante, reanudador). Quién terminó queda en `terminados.json`; `reanudar_bot.ps1` lo borra."""
from __future__ import annotations

import subprocess

from .carpetas import EQUIPOS, Carpetas, bloqueo, escribir_json, leer_json

CARPETA_TAREAS = "\\RadarBases\\"
APOYO = ("elector", "vigilante", "reanudador", "publicador")


def desactivar_windows(nombre: str) -> None:
    subprocess.run(["schtasks", "/Change", "/TN", CARPETA_TAREAS + nombre, "/DISABLE"], capture_output=True)


def nombres_jr(cfg: dict) -> list[str]:
    """Analistas jr activos: «jr», «jr2»… según `analista_jr.cantidad` (1 si no se indica)."""
    jr = cfg.get("analista_jr") or {}
    if not jr.get("activo"):
        return []
    return ["jr"] + [f"jr{i}" for i in range(2, int(jr.get("cantidad", 1)) + 1)]


def terminados(carpetas: Carpetas) -> set[str]:
    return set(leer_json(carpetas.raiz / "terminados.json", {}))


def terminar(carpetas: Carpetas, quien: str, motivo: str, desactivar=desactivar_windows) -> None:
    """Anota que `quien` terminó, desactiva su tarea y borra su latido (para que el vigilante no lo reinicie)."""
    from .carpetas import ahora
    ruta = carpetas.raiz / "terminados.json"
    with bloqueo(ruta):
        datos = leer_json(ruta, {})
        datos[quien] = ahora().isoformat()
        escribir_json(ruta, datos)
    (carpetas.latidos / f"{quien}.json").unlink(missing_ok=True)
    carpetas.anotar(quien, f"terminó ({motivo}): tarea desactivada")
    desactivar(quien)


def descargadores_de(cfg: dict, equipos) -> list[str]:
    return [f"descargador-{e}-{n}" for e in equipos for n in range(1, (cfg.get("descargadores") or {}).get(e, 0) + 1)]


def descargas_terminadas(carpetas: Carpetas, cfg: dict, equipos=EQUIPOS) -> bool:
    """Todos los descargadores de esos equipos terminaron (o el equipo no tiene descargadores)."""
    hechos = terminados(carpetas)
    return all(d in hechos for d in descargadores_de(cfg, equipos))


def bajando(carpetas: Carpetas, equipo: str) -> int:
    tomadas = carpetas.tomadas(equipo)
    return sum(1 for _ in tomadas.glob("*")) if tomadas.exists() else 0


def revision_pendiente(carpetas: Carpetas) -> int:
    """Análisis que el director aún debe revisar o que Sonnet debe corregir."""
    return sum(1 for v in leer_json(carpetas.publicados, {}).values() if v.get("estado") in ("por_revisar", "devuelto"))


def cerrar_apoyo(carpetas: Carpetas, cfg: dict, desactivar=desactivar_windows) -> bool:
    """Tras la última publicación: si ya terminaron todos los que usan Claude, se apagan las tareas de apoyo."""
    if not cfg.get("desactivar_al_terminar"):
        return False
    hechos = terminados(carpetas)
    con_claude = descargadores_de(cfg, EQUIPOS) + [f"analista-{n}" for n in range(1, cfg.get("analistas", 1) + 1)]
    con_claude += [f"analista-{n}" for n in nombres_jr(cfg)]
    if cfg.get("director_activo", True):
        con_claude.append("director")
    if not all(q in hechos for q in con_claude):
        return False
    if any(v.get("estado") == "aprobado" for v in leer_json(carpetas.publicados, {}).values()):
        return False                                  # queda algo por subir: la próxima vuelta lo sube
    for nombre in APOYO:
        if nombre not in hechos:
            terminar(carpetas, nombre, "todo bajado, analizado, revisado y publicado", desactivar)
    return True
