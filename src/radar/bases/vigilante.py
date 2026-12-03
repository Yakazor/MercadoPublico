"""Vigilante (cada 5 min): reinicia al trabajador que no avanzó en `vigilante_sin_avance_min`.

Cada trabajador es una tarea del Programador de tareas «\\RadarBases\\<trabajador>»; reiniciarlo es
terminar su proceso y volver a lanzar la tarea.

- Trabajando: cuenta desde su último avance. Cada llamada a Claude tiene un tope menor que este plazo
  (`timeout_descargador_s`, `timeout_analista_s`), así que uno sano siempre avanza a tiempo.
- Esperando trabajo o detenido por DETENER: basta con que siga latiendo (late cada `espera_sin_trabajo_min`).
- Analista en su espera inicial («esperando N min…»): se le da ese tiempo más el plazo."""
from __future__ import annotations

import re
import subprocess
from datetime import datetime

from .carpetas import Carpetas, ahora, leer_json

CARPETA_TAREAS = "\\RadarBases\\"


def reiniciar_windows(trabajador: str, pid: int | None) -> None:
    if pid:
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
    subprocess.run(["schtasks", "/End", "/TN", CARPETA_TAREAS + trabajador], capture_output=True)
    subprocess.run(["schtasks", "/Run", "/TN", CARPETA_TAREAS + trabajador], capture_output=True)


def plazo_min(estado: str, cfg: dict) -> tuple[str, float]:
    """(qué marca contar: 'latido' o 'avance', minutos permitidos)."""
    tope = cfg.get("vigilante_sin_avance_min", 15)
    m = re.match(r"esperando ([\d.]+) min", estado)
    if m:
        return "latido", float(m.group(1)) + tope
    if estado.startswith("sin créditos"):
        return "latido", cfg.get("espera_sin_creditos_min", 30) + tope
    if estado.startswith(("sin ", "detenido")):
        return "latido", cfg.get("espera_sin_trabajo_min", 5) + tope
    return "avance", tope


def vigilar(carpetas: Carpetas, cfg: dict, reiniciar=reiniciar_windows, momento: datetime | None = None) -> list[str]:
    momento = momento or ahora()
    reiniciados = []
    for archivo in sorted(carpetas.latidos.glob("*.json")) if carpetas.latidos.exists() else []:
        d = leer_json(archivo, {})
        marca, permitido = plazo_min(d.get("estado", ""), cfg)
        try:
            ultimo = datetime.fromisoformat(d.get(marca) or d["latido"])
        except (KeyError, ValueError):
            continue
        if (momento - ultimo).total_seconds() / 60 <= permitido:
            continue
        reiniciar(archivo.stem, d.get("pid"))
        reiniciados.append(archivo.stem)
        carpetas.anotar("vigilante", f"{archivo.stem} sin avance desde {ultimo:%H:%M} ({d.get('estado')}): reiniciado", "AVISO")
    return reiniciados
