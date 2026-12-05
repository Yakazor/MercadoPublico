"""Elector: arma los dos listados de descarga desde la rama `datos` (sin Claude, cada 30 min).

Toma las vigentes de los rubros de la empresa (licitaciones.json ya viene filtrado por rubro) que no
estén bajadas ni en curso, separa licitaciones y Compras Ágiles, descarta las que cierran antes de
los días mínimos y ordena de la más nueva a la más antigua por `fecha_publicacion` (así las que
llegan después quedan adelante)."""
from __future__ import annotations

import json
import subprocess
from datetime import datetime
from pathlib import Path

from .carpetas import EQUIPOS, Carpetas, ahora, equipo_de, escribir_json, leer_json

CAMPOS = ("codigo", "nombre", "organismo", "region", "comuna", "tipo", "rubro", "monto_estimado",
          "fecha_publicacion", "fecha_cierre", "url", "plazo_entrega_dias", "solo_regulados",
          "alertas_regulatorias", "llamado")                 # los últimos, para el prefiltro (05-12)


def leer_datos_git(repo: Path, rama: str = "datos") -> list[dict]:
    """licitaciones.json de origin/<rama> (hace fetch antes)."""
    subprocess.run(["git", "-C", str(repo), "fetch", "-q", "origin", rama], check=True)
    salida = subprocess.run(
        ["git", "-C", str(repo), "show", f"origin/{rama}:licitaciones.json"],
        check=True, capture_output=True,
    ).stdout
    return json.loads(salida.decode("utf-8"))


def _fecha(texto) -> datetime | None:
    if not texto:
        return None
    try:
        return datetime.fromisoformat(str(texto).replace("T", " ").split(".")[0])
    except ValueError:
        return None


def url_de(fila: dict) -> str:
    codigo = fila["codigo"]
    if equipo_de(codigo) == "compras_agiles":
        return f"https://buscador.mercadopublico.cl/ficha?code={codigo}"
    return fila.get("url") or (
        "https://www.mercadopublico.cl/Procurement/Modules/RFB/DetailsAcquisition.aspx?idlicitacion=" + codigo
    )


def elegir(filas: list[dict], carpetas: Carpetas, dias_minimos: dict, momento: datetime | None = None) -> dict:
    """Reescribe los listados y suma al catálogo lo nuevo. Devuelve cuántas quedaron por equipo."""
    momento = momento or ahora()
    vistos = carpetas.ya_vistos()
    catalogo = leer_json(carpetas.catalogo, {})
    nuevos = {e: [] for e in EQUIPOS}
    for fila in filas:
        codigo = fila.get("codigo")
        if not codigo or (fila.get("estado") or "Publicada") != "Publicada":
            continue
        equipo = equipo_de(codigo)
        cierre = _fecha(fila.get("fecha_cierre"))
        if cierre is None or (cierre - momento).total_seconds() < dias_minimos.get(equipo, 0) * 86400:
            continue
        datos = {k: fila.get(k) for k in CAMPOS}
        datos["url"] = url_de(fila)
        catalogo[codigo] = {**catalogo.get(codigo, {}), **datos, "equipo": equipo}
        if codigo not in vistos:
            nuevos[equipo].append(datos)

    resumen = {}
    for equipo in EQUIPOS:
        unicos = {d["codigo"]: d for d in nuevos[equipo]}
        lista = sorted(unicos.values(), key=lambda d: _fecha(d["fecha_publicacion"]) or datetime.min, reverse=True)
        escribir_json(carpetas.listado(equipo), {"generado": momento.isoformat(), "pendientes": lista})
        resumen[equipo] = len(lista)
    escribir_json(carpetas.catalogo, catalogo)
    return resumen
