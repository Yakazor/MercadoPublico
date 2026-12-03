"""Ordenador (una vez al día): las cerradas pasan a postuladas/, ganadas/, perdidas/ o vencidas/.

- Cerró y está en .claude/POSTULACIONES.md → postuladas/.
- En postuladas/ con adjudicación en la API → ganadas/ (si figura el RUT de la empresa, variable
  BASES_RUT_EMPRESA en .env, nunca en el repositorio) o perdidas/. Sin RUT configurado, se queda y se anota.
- Cerró sin postular → vencidas/; se borran a los `borrar_vencidas_dias`. Ganadas y perdidas se guardan.
El análisis (si hay) se copia dentro de la carpeta movida."""
from __future__ import annotations

import os
import re
import shutil
from datetime import datetime, timedelta
from pathlib import Path

from .carpetas import EQUIPOS, Carpetas, ahora, borrar_con_reintentos, leer_json, mover_con_reintentos


def _cierre(catalogo: dict, codigo: str) -> datetime | None:
    texto = (catalogo.get(codigo) or {}).get("fecha_cierre")
    try:
        return datetime.fromisoformat(str(texto).split(".")[0]) if texto else None
    except ValueError:
        return None


def codigos_postulados(texto_postulaciones: str) -> set[str]:
    return set(re.findall(r"\b\d{1,7}-\d{1,5}-[A-Z]{1,3}\d{2}\b", texto_postulaciones))


def _normalizar_rut(rut: str) -> str:
    return re.sub(r"[^0-9kK]", "", rut or "").upper()


def ordenar(carpetas: Carpetas, cfg: dict, postulaciones: str, adjudicados=None,
            momento: datetime | None = None) -> dict:
    """`adjudicados(codigo)` devuelve la lista de RUT adjudicados, [] si no hay adjudicación aún, o None
    si no se pudo consultar."""
    momento = momento or ahora()
    catalogo = leer_json(carpetas.catalogo, {})
    postuladas = codigos_postulados(postulaciones)
    cuenta = {"postuladas": 0, "ganadas": 0, "perdidas": 0, "vencidas": 0, "borradas": 0}

    def mover(carpeta: Path, equipo: str, destino: str) -> None:
        codigo = carpeta.name
        analisis = carpetas.analisis(equipo, codigo)
        if analisis.exists():
            shutil.copyfile(analisis, carpeta / "analisis.md")
        (carpeta / "movida").write_text(momento.isoformat(), encoding="utf-8")
        mover_con_reintentos(carpeta, carpetas.raiz / destino / codigo)
        cuenta[destino] += 1
        carpetas.anotar("ordenador", f"{codigo} → {destino}")

    for equipo in EQUIPOS:
        for codigo, carpeta in carpetas.listas(equipo).items():
            cierre = _cierre(catalogo, codigo)
            if cierre is None or cierre > momento:
                continue
            mover(carpeta, equipo, "postuladas" if codigo in postuladas else "vencidas")

    rut = _normalizar_rut(os.getenv("BASES_RUT_EMPRESA", ""))
    dir_post = carpetas.raiz / "postuladas"
    if adjudicados and dir_post.exists():
        for carpeta in list(dir_post.iterdir()):
            ruts = adjudicados(carpeta.name)
            if not ruts:
                continue
            if not rut:
                carpetas.anotar("ordenador", f"{carpeta.name}: adjudicada, pero falta BASES_RUT_EMPRESA en .env", "AVISO")
                continue
            destino = "ganadas" if rut in {_normalizar_rut(r) for r in ruts} else "perdidas"
            mover_con_reintentos(carpeta, carpetas.raiz / destino / carpeta.name)
            cuenta[destino] += 1
            carpetas.anotar("ordenador", f"{carpeta.name} → {destino}")

    limite = momento - timedelta(days=cfg.get("borrar_vencidas_dias", 30))
    dir_venc = carpetas.raiz / "vencidas"
    for carpeta in list(dir_venc.iterdir()) if dir_venc.exists() else []:
        marca = carpeta / "movida"
        try:
            movida = datetime.fromisoformat(marca.read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            movida = datetime.fromtimestamp(carpeta.stat().st_mtime)
        if movida < limite:
            borrar_con_reintentos(carpeta)
            cuenta["borradas"] += 1
    return cuenta


def adjudicados_api(cliente):
    """Para licitaciones: RUT adjudicados según la API v1 (una llamada por código, respetando la pausa del
    cliente). Compras Ágiles: None (se revisan a mano)."""
    def consultar(codigo: str):
        if "COT" in codigo.upper():
            return None
        try:
            datos = cliente.licitaciones(codigo=codigo)
        except Exception:
            return None
        ruts = []
        for lic in datos.get("Listado") or []:
            for item in ((lic.get("Items") or {}).get("Listado") or []):
                adj = item.get("Adjudicacion") or {}
                if adj.get("RutProveedor"):
                    ruts.append(adj["RutProveedor"])
        return ruts
    return consultar
