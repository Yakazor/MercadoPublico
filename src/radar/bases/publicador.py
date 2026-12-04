"""Publicador: el único que sube a GitHub (sin Claude, cada 30 min).

Toma los análisis que el director marcó `aprobado`, busca datos sensibles y, si está limpio, los copia a
informes/bases/<equipo>/<código>.md en el repositorio de publicación y hace un solo commit y push.
Nunca fuerza el push: si falla, el commit queda local y se reintenta en la siguiente vuelta."""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from .carpetas import Carpetas, ahora, bloqueo, escribir_json, leer_json

# El repositorio es público: nada de RUT, correos, teléfonos, cuentas bancarias ni domicilios.
PATRONES = {
    "RUT": re.compile(r"\b\d{1,2}\.?\d{3}\.?\d{3}\s?-\s?[\dkK]\b"),
    "correo": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    "teléfono": re.compile(r"(?:\+?56[\s-]?)?\b(?:9[\s-]?\d{4}[\s-]?\d{4}|2[\s-]?\d{4}[\s-]?\d{4})\b"),
    "cuenta bancaria": re.compile(r"(?i)\b(cuenta\s+(corriente|vista|rut|de\s+ahorro)|cta\.?\s*cte\.?)\b[^\n]{0,30}\d{5,}"),
    "domicilio": re.compile(r"(?i)\bdomicili\w*\s*:?\s*[^\n]{0,60}\d"),
}


def hallazgos_sensibles(texto: str) -> list[str]:
    res = []
    for nombre, patron in PATRONES.items():
        for m in patron.finditer(texto):
            res.append(f"{nombre}: «{m.group(0)[:40]}»")
    return res


def _git(repo: Path, *args, correr=subprocess.run) -> subprocess.CompletedProcess:
    return correr(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8")


def estado_publico(carpetas: Carpetas) -> str | None:
    """ESTADO.md sin la sección de errores (trae rutas del PC y mensajes largos): conteos y trabajadores.
    None si no existe o si aun así tiene algo sensible."""
    ruta = carpetas.raiz / "ESTADO.md"
    if not ruta.exists():
        return None
    texto = ruta.read_text(encoding="utf-8").split("## Últimos errores", 1)[0].rstrip() + "\n"
    return None if hallazgos_sensibles(texto) else texto


def publicar(carpetas: Carpetas, cfg: dict, correr=subprocess.run) -> dict:
    quien = "publicador"
    repo = Path(cfg["repo_publicacion"]).expanduser()
    rama = cfg["rama_publicacion"]
    rama_actual = _git(repo, "branch", "--show-current", correr=correr).stdout.strip()
    if rama_actual != rama:
        carpetas.anotar(quien, f"{repo} está en «{rama_actual}», no en «{rama}»: no se publica", "ERROR")
        return {"publicados": 0, "error": "rama"}

    nuevos, rechazados = [], []
    with bloqueo(carpetas.publicados):
        pub = leer_json(carpetas.publicados, {})
        for clave, d in pub.items():
            if d.get("estado") != "aprobado":
                continue
            equipo, codigo = clave.split("/", 1)
            origen = carpetas.analisis(equipo, codigo)
            if not origen.exists():
                continue
            hallados = hallazgos_sensibles(origen.read_text(encoding="utf-8"))
            if hallados:
                d.update(estado="rechazado_seguridad", nota="; ".join(hallados[:5]), fecha=ahora().isoformat())
                rechazados.append(clave)
                carpetas.anotar(quien, f"{codigo}: no se sube, datos sensibles ({d['nota']})", "AVISO")
                continue
            destino = repo / cfg.get("carpeta_informes", "informes/bases") / equipo / f"{codigo}.md"
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(origen, destino)
            nuevos.append((clave, destino))
        # Avance del bot (pedido de la usuaria, 03-12: «sube los avances cada cierto tiempo»).
        archivos = [p for _, p in nuevos]
        estado = estado_publico(carpetas) if cfg.get("publicar_estado", True) else None
        if estado:
            ruta_estado = repo / cfg.get("carpeta_informes", "informes/bases") / "ESTADO.md"
            ruta_estado.parent.mkdir(parents=True, exist_ok=True)
            if not ruta_estado.exists() or ruta_estado.read_text(encoding="utf-8") != estado:
                ruta_estado.write_text(estado, encoding="utf-8")
                archivos.append(ruta_estado)
        if archivos:
            _git(repo, "add", *[str(p) for p in archivos], correr=correr)
            msg = (f"Bases: {len(nuevos)} análisis nuevos [skip actions]" if nuevos
                   else "Bases: avance del bot [skip actions]")
            r = _git(repo, "commit", "-m", msg, correr=correr)
            if r.returncode != 0 and "nothing to commit" not in (r.stdout + r.stderr):
                carpetas.anotar(quien, f"commit falló: {r.stderr.strip()[:300]}", "ERROR")
                escribir_json(carpetas.publicados, pub)
                return {"publicados": 0, "rechazados": len(rechazados), "error": "commit"}
            for clave, _ in nuevos:
                pub[clave].update(estado="publicado", fecha=ahora().isoformat())
        escribir_json(carpetas.publicados, pub)

    # Push (también sube commits que quedaron de una vuelta anterior). Nunca --force.
    existe = _git(repo, "fetch", "-q", "origin", rama, correr=correr).returncode == 0
    if not existe:
        # La rama aún no está en GitHub: el primer push la crea (solo si hay algo que subir).
        if not archivos:
            return {"publicados": 0, "rechazados": len(rechazados)}
        r = _git(repo, "push", "-q", "-u", "origin", rama, correr=correr)
        if r.returncode != 0:
            carpetas.anotar(quien, f"push falló: {r.stderr.strip()[:300]}; se reintenta", "ERROR")
            return {"publicados": len(nuevos), "rechazados": len(rechazados), "error": "push"}
        carpetas.anotar(quien, f"{len(nuevos)} publicados (rama {rama} creada en GitHub)")
        return {"publicados": len(nuevos), "rechazados": len(rechazados)}
    adelante = _git(repo, "rev-list", "--count", f"origin/{rama}..HEAD", correr=correr).stdout.strip()
    if adelante not in ("", "0"):
        r = _git(repo, "pull", "--rebase", "-q", "origin", rama, correr=correr)
        if r.returncode != 0:
            _git(repo, "rebase", "--abort", correr=correr)
            carpetas.anotar(quien, "no se pudo poner al día con GitHub; se reintenta en la siguiente vuelta", "ERROR")
            return {"publicados": len(nuevos), "rechazados": len(rechazados), "error": "pull"}
        r = _git(repo, "push", "-q", "origin", rama, correr=correr)
        if r.returncode != 0:
            carpetas.anotar(quien, f"push falló: {r.stderr.strip()[:300]}; se reintenta", "ERROR")
            return {"publicados": len(nuevos), "rechazados": len(rechazados), "error": "push"}
    if nuevos or rechazados:
        carpetas.anotar(quien, f"{len(nuevos)} publicados, {len(rechazados)} rechazados por datos sensibles")
    from .cierre import cerrar_apoyo
    cerrar_apoyo(carpetas, cfg)
    return {"publicados": len(nuevos), "rechazados": len(rechazados)}
