"""Director Opus (cada 1 a 2 horas): revisa avance, orden, duplicados, calidad y seguridad.

Solo lee (Read, Glob, Grep sobre RadarBases). No descarga, no navega, no sube a GitHub y no cambia las
reglas. Devuelve sus decisiones en un bloque DECISIONES: {...}; Python las aplica a publicados.json y
escribe DIRECTOR.md. Lo aprobado pasa igual por la revisión de datos sensibles del publicador."""
from __future__ import annotations

import json

from . import claude_cli
from .carpetas import Carpetas, ahora, bloqueo, escribir_json, leer_json
from .estado import escribir_estado, resumen, ultimas_lineas


def aplicar_decisiones(carpetas: Carpetas, decisiones: dict) -> dict:
    aprobados = devueltos = 0
    with bloqueo(carpetas.publicados):
        pub = leer_json(carpetas.publicados, {})
        for clave in decisiones.get("aprobados") or []:
            if pub.get(clave, {}).get("estado") == "por_revisar":
                pub[clave].update(estado="aprobado", nota="", fecha=ahora().isoformat())
                aprobados += 1
        for d in decisiones.get("devueltos") or []:
            clave = d.get("id") if isinstance(d, dict) else None
            if clave and pub.get(clave, {}).get("estado") == "por_revisar":
                pub[clave].update(estado="devuelto", nota=str(d.get("nota", ""))[:1000], fecha=ahora().isoformat())
                devueltos += 1
        escribir_json(carpetas.publicados, pub)
    informe = str(decisiones.get("informe") or "").strip()
    if informe:
        (carpetas.raiz / "DIRECTOR.md").write_text(
            f"# Director — {ahora().strftime('%d-%m-%Y %H:%M')}\n\n{informe}\n", encoding="utf-8")
    return {"aprobados": aprobados, "devueltos": devueltos}


def dirigir(carpetas: Carpetas, cfg: dict, ejecutar=claude_cli.ejecutar) -> dict:
    escribir_estado(carpetas)
    pub = leer_json(carpetas.publicados, {})
    por_revisar = sorted(k for k, v in pub.items() if v.get("estado") == "por_revisar")
    if cfg.get("analistas_esperan_descargas"):
        from .trabajadores import pendientes_descarga
        pendientes = pendientes_descarga(carpetas)
        if pendientes > cfg.get("analistas_esperan_hasta", 5):
            # Parte junto con los analistas: mientras Haiku tenga cola, no se gasta Opus.
            carpetas.anotar("director", f"espera que terminen las descargas ({pendientes} pendientes)")
            return {"aprobados": 0, "devueltos": 0, "espera_descargas": pendientes}
    if not por_revisar:
        # Sin análisis nuevos no hay nada que aprobar: no se gasta Opus (así parte junto con los analistas).
        carpetas.anotar("director", "nada por revisar: no se llama a Claude")
        return {"aprobados": 0, "devueltos": 0, "por_revisar": 0}
    prompt = claude_cli.plantilla(
        "director",
        raiz=carpetas.raiz,
        resumen=json.dumps(resumen(carpetas), ensure_ascii=False, indent=1),
        estado=(carpetas.raiz / "ESTADO.md").read_text(encoding="utf-8"),
        registro="".join(ultimas_lineas(carpetas, 150)),
        por_revisar="\n".join(f"- {k}" for k in por_revisar) or "(ninguno)",
        detenido=carpetas.detenido() or "no",
    )
    try:
        salida = ejecutar(cfg.get("claude_cli", "claude"), prompt, cfg["modelos"]["director"],
                          herramientas=["Read", "Glob", "Grep"], dirs=[carpetas.raiz], timeout_s=2400)
    except claude_cli.ErrorClaude as e:
        carpetas.anotar("director", f"no pudo correr: {e}"[:400], "ERROR")
        return {"error": str(e)}
    decisiones = claude_cli.bloque_json(salida, "DECISIONES")
    if decisiones is None:
        carpetas.anotar("director", "su respuesta no trajo DECISIONES: no se aplicó nada", "ERROR")
        return {"error": "sin DECISIONES"}
    res = aplicar_decisiones(carpetas, decisiones)
    carpetas.anotar("director", f"{res['aprobados']} aprobados, {res['devueltos']} devueltos de {len(por_revisar)} por revisar")
    return res
