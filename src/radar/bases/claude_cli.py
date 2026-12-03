"""Llamadas a Claude Code sin ventana (`claude -p`). El prompt va por la entrada estándar
(la línea de comandos de Windows se corta cerca de los 32 mil caracteres)."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from string import Template

RAIZ_BOT = Path(__file__).resolve().parents[3] / "bot" / "agentes"


class ErrorClaude(RuntimeError):
    pass


def plantilla(nombre: str, **valores) -> str:
    """bot/agentes/<nombre>.md con $variables (no usa llaves: los extractores JS las llevan)."""
    texto = (RAIZ_BOT / f"{nombre}.md").read_text(encoding="utf-8")
    return Template(texto).safe_substitute({k: str(v) for k, v in valores.items()})


def ejecutar(cli: str, prompt: str, modelo: str, *, chrome: bool = False, herramientas: list[str] | None = None,
             dirs: list[Path] | None = None, timeout_s: int = 1800, correr=subprocess.run) -> str:
    cmd = [cli, "-p", "--model", modelo, "--output-format", "text"]
    cmd.append("--chrome" if chrome else "--no-chrome")
    if herramientas:
        cmd += ["--allowedTools", *herramientas]
    for d in dirs or []:
        cmd += ["--add-dir", str(d)]
    try:
        r = correr(cmd, input=prompt.encode("utf-8"), capture_output=True, timeout=timeout_s)
    except FileNotFoundError as e:
        raise ErrorClaude(f"No se encontró el CLI de Claude ({cli}). Instálalo: ver bot/OPERACION.md") from e
    except subprocess.TimeoutExpired as e:
        raise ErrorClaude(f"Claude no terminó en {timeout_s} s") from e
    salida = (r.stdout or b"").decode("utf-8", errors="replace")
    if r.returncode != 0:
        error = (r.stderr or b"").decode("utf-8", errors="replace").strip()[-500:]
        raise ErrorClaude(f"claude terminó con código {r.returncode}: {error or salida[-500:]}")
    return salida


def bloque_json(salida: str, etiqueta: str) -> dict | None:
    """El último `ETIQUETA: {...}` de la salida (el JSON puede ocupar varias líneas)."""
    for m in reversed(list(re.finditer(rf"{etiqueta}\s*:\s*(\{{)", salida))):
        inicio = m.start(1)
        try:
            datos, _ = json.JSONDecoder().raw_decode(salida[inicio:])
            return datos
        except ValueError:
            continue
    return None


def bloque_texto(salida: str, etiqueta: str) -> str | None:
    """Texto entre <<<ETIQUETA y ETIQUETA>>>."""
    m = re.search(rf"<<<{etiqueta}\s*\n(.*?)\n\s*{etiqueta}>>>", salida, re.S)
    return m.group(1).strip() if m else None
