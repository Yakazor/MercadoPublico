"""Llamadas a Claude Code sin ventana (`claude -p`). El prompt va por la entrada estándar
(la línea de comandos de Windows se corta cerca de los 32 mil caracteres)."""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from string import Template

RAIZ_BOT = Path(__file__).resolve().parents[3] / "bot" / "agentes"


class ErrorClaude(RuntimeError):
    pass


def entorno_limpio(base: dict | None = None) -> dict:
    """Entorno sin las variables de una sesión de Claude Code que lo lance (CLAUDECODE, CLAUDE_CODE_*…).
    Con ellas, el CLI hijo espera la autenticación de la app y responde «Not logged in».
    Se conserva CLAUDE_CONFIG_DIR."""
    base = dict(os.environ if base is None else base)
    return {k: v for k, v in base.items()
            if not (k == "CLAUDECODE" or (k.startswith("CLAUDE_") and k != "CLAUDE_CONFIG_DIR"))}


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
        r = correr(cmd, input=prompt.encode("utf-8"), capture_output=True, timeout=timeout_s, env=entorno_limpio())
    except FileNotFoundError as e:
        raise ErrorClaude(f"No se encontró el CLI de Claude ({cli}). Instálalo: ver bot/OPERACION.md") from e
    except subprocess.TimeoutExpired as e:
        raise ErrorClaude(f"Claude no terminó en {timeout_s} s") from e
    salida = (r.stdout or b"").decode("utf-8", errors="replace")
    if len(salida) < 200 and "Not logged in" in salida:
        raise ErrorClaude("el CLI de Claude no tiene sesión: corre «claude auth login»")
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
