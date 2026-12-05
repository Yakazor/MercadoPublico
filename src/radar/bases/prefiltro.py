"""Prefiltro sin Claude: descarta antes de analizar lo que la empresa no puede ganar (05-12-2026).

Con los datos del radar (catálogo del elector), sin leer las bases. Lo descartado queda con un análisis corto
escrito por Python y el estado «descartada» en publicados.json: no gasta Claude, el director no lo revisa y el
publicador no lo sube. Las reglas están en `config.yaml` → `bases.prefiltro`; una regla en null queda apagada.
Para volver a analizar una descartada: borrar su .md en `analisis/` y su línea en publicados.json.
"""
from __future__ import annotations

from .carpetas import Carpetas, ahora, bloqueo, escribir_json, leer_json


def _num(valor) -> float | None:
    try:
        return float(valor) if valor not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _miles(n: float) -> str:
    return f"{n:,.0f}".replace(",", ".")


def motivo(datos: dict, equipo: str, reglas: dict | None) -> str | None:
    """Por qué se descarta sin analizar (None = se analiza)."""
    reglas = reglas or {}
    if not reglas.get("activo"):
        return None
    if reglas.get("solo_regulados") and datos.get("solo_regulados"):
        return "todo lo que se compra exige registro ISP (producto regulado)"
    region = str(datos.get("region") or "").lower()
    for excluida in reglas.get("regiones_excluidas") or []:
        if excluida and excluida.lower() in region:
            return f"entrega en {datos.get('region')} (región excluida en el prefiltro)"
    monto = _num(datos.get("monto_estimado"))
    minimo = (reglas.get("monto_minimo") or {}).get(equipo)
    if minimo and monto and monto < minimo:
        return f"monto estimado ${_miles(monto)}, bajo el mínimo de ${_miles(minimo)}"
    maximo = (reglas.get("monto_maximo") or {}).get(equipo)
    if maximo and monto and monto > maximo:
        return f"monto estimado ${_miles(monto)}, sobre el máximo de ${_miles(maximo)}"
    plazo = _num(datos.get("plazo_entrega_dias"))
    plazo_min = reglas.get("plazo_entrega_minimo_dias")
    if plazo_min and plazo is not None and plazo < plazo_min:
        cercanas = [r.lower() for r in reglas.get("regiones_plazo_corto_ok") or []]
        if not any(c and c in region for c in cercanas):
            return (f"plazo de entrega de {plazo:g} día(s) en {datos.get('region') or 'otra región'}: "
                    f"no alcanza desde Puerto Varas (mínimo {plazo_min} fuera de la zona cercana)")
    return None


def descartar(carpetas: Carpetas, equipo: str, codigo: str, datos: dict, razon: str) -> None:
    """Deja el análisis corto y el estado «descartada» (así no vuelve a la cola de análisis)."""
    tipo = "Compra Ágil" if equipo == "compras_agiles" else "Licitación"
    lineas = [
        f"# {codigo} — {datos.get('nombre') or 'sin nombre'}",
        "",
        "## Semáforo",
        f"🔴 ROJO — **Descartada sin leer las bases (prefiltro):** {razon}.",
        "",
        "| Dato | Valor |",
        "|---|---|",
        f"| Tipo | {tipo} |",
        f"| Región | {datos.get('region') or '—'} |",
        f"| Monto estimado | {('$' + _miles(_num(datos['monto_estimado']))) if _num(datos.get('monto_estimado')) else '—'} |",
        f"| Cierre | {datos.get('fecha_cierre') or '—'} |",
        "",
        "Análisis automático sin Claude. Si conviene mirarla igual, borra este archivo y su línea en "
        "publicados.json: vuelve a la cola de análisis.",
    ]
    destino = carpetas.analisis(equipo, codigo)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    with bloqueo(carpetas.publicados):
        pub = leer_json(carpetas.publicados, {})
        pub[f"{equipo}/{codigo}"] = {"estado": "descartada", "analista": "prefiltro", "modelo": "",
                                     "fecha": ahora().isoformat(), "nota": razon}
        escribir_json(carpetas.publicados, pub)
