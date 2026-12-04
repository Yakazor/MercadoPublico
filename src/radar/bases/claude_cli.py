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


class ErrorLimite(ErrorClaude):
    """Sin créditos o con el límite de uso del plan alcanzado: no sirve reintentar enseguida."""


# Mensajes del CLI cuando se acaba el uso del plan o los créditos (varían entre versiones).
LIMITE = re.compile(r"usage limit|limit reached|hit your (usage )?limit|credit balance is too low|"
                    r"out of (extra usage|credits)|resets (at )?\d|API Error: 429|rate_limit_error", re.I)


CONSERVAR = {"CLAUDE_CONFIG_DIR", "CLAUDE_CODE_OAUTH_TOKEN"}


def entorno_limpio(base: dict | None = None) -> dict:
    """Entorno sin las variables de una sesión de Claude Code que lo lance (CLAUDECODE, CLAUDE_CODE_*…).
    Con ellas, el CLI hijo espera la autenticación de la app y responde «Not logged in».
    Se conservan CLAUDE_CONFIG_DIR y el token de larga duración (CLAUDE_CODE_OAUTH_TOKEN, de `claude setup-token`)."""
    base = dict(os.environ if base is None else base)
    limpio = {k: v for k, v in base.items()
              if not (k == "CLAUDECODE" or (k.startswith("CLAUDE_") and k not in CONSERVAR))}
    clave = next((k for k in limpio if k.upper() == "PATH"), "PATH")
    actuales = [p for p in limpio.get(clave, "").split(os.pathsep) if p]
    faltan = [p for p in path_de_windows() if p.lower() not in {a.lower() for a in actuales}]
    if faltan:
        limpio[clave] = os.pathsep.join(actuales + faltan)
    return limpio


def path_de_windows() -> list[str]:
    """PATH actual del sistema y del usuario según el registro. Así un trabajador que lleva días corriendo ve los
    programas instalados después (p. ej. Poppler, que Claude Code usa para leer PDF escaneados grandes)."""
    try:
        import winreg
    except ImportError:
        return []
    rutas = []
    for raiz, sub in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
                      (winreg.HKEY_CURRENT_USER, "Environment")):
        try:
            with winreg.OpenKey(raiz, sub) as k:
                valor, _ = winreg.QueryValueEx(k, "Path")
        except OSError:
            continue
        rutas += [os.path.expandvars(p) for p in str(valor).split(";") if p]
    return rutas


def plantilla(nombre: str, **valores) -> str:
    """bot/agentes/<nombre>.md con $variables (no usa llaves: los extractores JS las llevan)."""
    texto = (RAIZ_BOT / f"{nombre}.md").read_text(encoding="utf-8")
    return Template(texto).safe_substitute({k: str(v) for k, v in valores.items()})


def carpeta_neutra() -> Path:
    """Carpeta vacía desde donde se lanza el CLI (sin CLAUDE.md ni memoria de proyecto)."""
    ruta = Path.home() / ".radar_cli"
    ruta.mkdir(exist_ok=True)
    return ruta


def ejecutar(cli: str, prompt: str, modelo: str, *, chrome: bool = False, herramientas: list[str] | None = None,
             dirs: list[Path] | None = None, timeout_s: int = 1800, correr=subprocess.run) -> str:
    cmd = [cli, "-p", "--model", modelo, "--output-format", "text"]
    cmd.append("--chrome" if chrome else "--no-chrome")
    if herramientas:
        cmd += ["--allowedTools", *herramientas]
    # Modo liviano (04-12, auditoría de tokens): solo las herramientas propias que se piden (ni Bash, ni Agent, ni
    # ToolSearch…), sin otros servidores MCP ni skills, y desde una carpeta vacía para no cargar el CLAUDE.md ni la
    # memoria del repositorio. El contexto fijo de cada turno baja de ~31 mil a ~16 mil tokens y las herramientas de
    # Chrome quedan cargadas desde el inicio (sin el turno de ToolSearch).
    propias = [h for h in herramientas or [] if not h.startswith("mcp__")]
    cmd += ["--tools", ",".join(propias), "--strict-mcp-config", "--disable-slash-commands"]
    for d in dirs or []:
        cmd += ["--add-dir", str(d)]
    try:
        r = correr(cmd, input=prompt.encode("utf-8"), capture_output=True, timeout=timeout_s, env=entorno_limpio(),
                   cwd=str(carpeta_neutra()))
    except FileNotFoundError as e:
        raise ErrorClaude(f"No se encontró el CLI de Claude ({cli}). Instálalo: ver bot/OPERACION.md") from e
    except subprocess.TimeoutExpired as e:
        raise ErrorClaude(f"Claude no terminó en {timeout_s} s") from e
    salida = (r.stdout or b"").decode("utf-8", errors="replace")
    if len(salida) < 200 and "Not logged in" in salida:
        raise ErrorClaude("el CLI de Claude no tiene sesión: corre «claude auth login»")
    if r.returncode != 0 or (len(salida) < 300 and LIMITE.search(salida)):
        todo = salida + (r.stderr or b"").decode("utf-8", errors="replace")
        if LIMITE.search(todo):
            raise ErrorLimite(f"sin créditos o límite de uso: {todo.strip()[-200:]}")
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
