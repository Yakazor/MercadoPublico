"""ESTADO.md: lo primero que se revisa al volver (cuántas bajadas, analizadas, errores, si está detenido)."""
from __future__ import annotations

from collections import Counter

from .carpetas import DESTINOS_FINALES, EQUIPOS, Carpetas, ahora, leer_json

NOMBRES = {"licitaciones": "Licitaciones", "compras_agiles": "Compras Ágiles"}


def ultimas_lineas(carpetas: Carpetas, n: int = 200) -> list[str]:
    try:
        with open(carpetas.registro, encoding="utf-8", errors="replace") as f:
            return f.readlines()[-n:]
    except OSError:
        return []


def resumen(carpetas: Carpetas) -> dict:
    pub = leer_json(carpetas.publicados, {})
    estados = Counter(v.get("estado") for v in pub.values())
    equipos = {}
    for e in EQUIPOS:
        todas = carpetas.carpetas_de(e)
        listas = carpetas.listas(e)
        pendientes = leer_json(carpetas.listado(e), {}).get("pendientes", [])
        equipos[e] = {
            "en_listado": len([p for p in pendientes if p["codigo"] not in todas]),
            "bajando": len(todas) - len(listas),
            "bajadas": len(listas),
            "analizadas": sum(1 for c in listas if carpetas.analisis(e, c).exists()),
        }
    return {"equipos": equipos, "publicados": dict(estados),
            "ordenadas": {d: len(list((carpetas.raiz / d).glob("*"))) if (carpetas.raiz / d).exists() else 0
                          for d in DESTINOS_FINALES}}


def escribir_estado(carpetas: Carpetas) -> str:
    r = resumen(carpetas)
    detenido = carpetas.detenido()
    lineas = [f"# Estado del bot de bases — {ahora().strftime('%d-%m-%Y %H:%M')}", ""]
    lineas.append(f"**🛑 DETENIDO:** {detenido}. Revisar y borrar el archivo DETENER para seguir." if detenido
                  else "**En marcha.**")
    for equipo in NOMBRES:
        if motivo_equipo := carpetas.detenido_equipo(equipo):
            lineas.append(f"\n**🛑 {NOMBRES[equipo]} detenido:** {motivo_equipo}. Se reintenta solo cada 30 min.")
    lineas += ["", "| | En listado | Bajando | Bajadas | Analizadas |", "|---|---:|---:|---:|---:|"]
    for e, d in r["equipos"].items():
        lineas.append(f"| {NOMBRES[e]} | {d['en_listado']} | {d['bajando']} | {d['bajadas']} | {d['analizadas']} |")
    if r["publicados"]:
        lineas += ["", "Análisis: " + ", ".join(f"{k} {v}" for k, v in sorted(r["publicados"].items()))]
    lineas += ["", "Ordenadas: " + ", ".join(f"{k} {v}" for k, v in r["ordenadas"].items())]
    lineas += ["", "## Trabajadores", "", "| Trabajador | Estado | Último latido | Último avance |", "|---|---|---|---|"]
    for archivo in sorted(carpetas.latidos.glob("*.json")) if carpetas.latidos.exists() else []:
        d = leer_json(archivo, {})
        lineas.append(f"| {archivo.stem} | {d.get('estado', '')} | {d.get('latido', '')[11:16]} | {d.get('avance', '')[11:16]} |")
    errores = [l.strip() for l in ultimas_lineas(carpetas) if "| ERROR |" in l or "| AVISO |" in l][-8:]
    if errores:
        lineas += ["", "## Últimos errores y avisos", ""] + [f"- {e}" for e in errores]
    texto = "\n".join(lineas) + "\n"
    try:
        (carpetas.raiz / "ESTADO.md").write_text(texto, encoding="utf-8")
    except PermissionError:  # OneDrive subiéndolo: se reescribe en la siguiente vuelta
        pass
    try:                     # visualizador local (04-12); nunca debe frenar al bot
        from .panel import escribir_panel
        escribir_panel(carpetas, r)
    except Exception as e:   # noqa: BLE001
        carpetas.anotar("panel", f"no se pudo escribir PANEL.html: {e}"[:300], "AVISO")
    return texto
