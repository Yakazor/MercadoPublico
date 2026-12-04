"""Director Opus (entra cuando todo está bajado y analizado): revisa avance, orden, duplicados, calidad y seguridad.

Solo lee (Read, Glob, Grep sobre RadarBases). No descarga, no navega, no sube a GitHub y no cambia las
reglas. Devuelve sus decisiones en un bloque DECISIONES: {...}; Python las aplica a publicados.json y
escribe DIRECTOR.md. Lo aprobado pasa igual por la revisión de datos sensibles del publicador."""
from __future__ import annotations

import json

from . import cierre, claude_cli
from .carpetas import Carpetas, ahora, bloqueo, escribir_json, leer_json
from .estado import escribir_estado, resumen, ultimas_lineas


def aplicar_decisiones(carpetas: Carpetas, decisiones: dict, permitidos: set[str] | None = None) -> dict:
    """Solo se aplican sobre análisis «por revisar» y, si se indica, solo sobre los que se le mostraron."""
    aprobados = devueltos = 0
    vale = lambda clave: permitidos is None or clave in permitidos
    with bloqueo(carpetas.publicados):
        pub = leer_json(carpetas.publicados, {})
        for clave in decisiones.get("aprobados") or []:
            if vale(clave) and pub.get(clave, {}).get("estado") == "por_revisar":
                pub[clave].update(estado="aprobado", nota="", fecha=ahora().isoformat())
                aprobados += 1
        for d in decisiones.get("devueltos") or []:
            clave = d.get("id") if isinstance(d, dict) else None
            if clave and vale(clave) and pub.get(clave, {}).get("estado") == "por_revisar":
                pub[clave].update(estado="devuelto", nota=str(d.get("nota", ""))[:1000], fecha=ahora().isoformat())
                devueltos += 1
        escribir_json(carpetas.publicados, pub)
    informe = str(decisiones.get("informe") or "").strip()
    if informe:
        (carpetas.raiz / "DIRECTOR.md").write_text(
            f"# Director — {ahora().strftime('%d-%m-%Y %H:%M')}\n\n{informe}\n", encoding="utf-8")
    return {"aprobados": aprobados, "devueltos": devueltos}


def falta_para_director(carpetas: Carpetas, cfg: dict) -> str | None:
    """Por qué el director todavía no debe entrar, o None si ya está todo listo (pedido de la usuaria, 03-12):
    descargas terminadas (salvo `director_espera_hasta` recién llegadas) y ningún análisis ni corrección pendiente."""
    if not cfg.get("director_espera_todo"):
        return None
    from .trabajadores import candidatas, pendientes_descarga
    hasta = cfg.get("director_espera_hasta", 5)
    pendientes = 0 if cierre.descargas_terminadas(carpetas, cfg) else pendientes_descarga(carpetas)
    if pendientes > hasta:
        return f"{pendientes} descargas pendientes"
    por_analizar = sum(len(v) for v in candidatas(carpetas).values())
    if por_analizar:
        return f"{por_analizar} análisis o correcciones pendientes"
    return None


def _proxima_vuelta(carpetas: Carpetas, cfg: dict, mensaje: str) -> str:
    """Anota hasta cuándo esperar (el próximo reinicio de los créditos) para no reintentar antes."""
    from .trabajadores import proximo_reintento
    hasta = proximo_reintento(cfg, mensaje)
    escribir_json(carpetas.raiz / "director_espera.json", {"hasta": hasta.isoformat()})
    return hasta.strftime("%d-%m %H:%M")


def _esperando_creditos(carpetas: Carpetas) -> str | None:
    from datetime import datetime
    try:
        hasta = datetime.fromisoformat(leer_json(carpetas.raiz / "director_espera.json", {})["hasta"])
    except (KeyError, TypeError, ValueError):
        return None
    return hasta.strftime("%d-%m %H:%M") if ahora() < hasta else None


def _quizas_terminar(carpetas: Carpetas, cfg: dict, desactivar) -> bool:
    """Sin nada por revisar ni por corregir y con las descargas terminadas: el director termina (04-12)."""
    if (cfg.get("desactivar_al_terminar") and cierre.descargas_terminadas(carpetas, cfg)
            and falta_para_director(carpetas, cfg) is None and cierre.revision_pendiente(carpetas) == 0):
        cierre.terminar(carpetas, "director", "nada por revisar ni por corregir", desactivar)
        return True
    return False


def dirigir(carpetas: Carpetas, cfg: dict, ejecutar=claude_cli.ejecutar, desactivar=cierre.desactivar_windows) -> dict:
    """Revisa de a `director_max_por_vuelta` hasta que no quede nada «por revisar» (o `director_max_tandas`).
    Lo devuelto lo corrige el analista Sonnet; cuando lo entrega, el director vuelve a entrar a revisarlo."""
    escribir_estado(carpetas)
    from .trabajadores import espera_por_descargas
    pendientes = espera_por_descargas(carpetas, cfg)
    if pendientes is not None:
        carpetas.anotar("director", f"espera que terminen las descargas ({pendientes} pendientes)")
        return {"aprobados": 0, "devueltos": 0, "espera_descargas": pendientes}
    espera = _esperando_creditos(carpetas)
    if espera:
        return {"aprobados": 0, "devueltos": 0, "espera_creditos": espera}
    falta = falta_para_director(carpetas, cfg)
    if falta:
        carpetas.anotar("director", f"todavía no entra: {falta}")
        return {"aprobados": 0, "devueltos": 0, "espera": falta}
    total = {"aprobados": 0, "devueltos": 0}
    vistos: set[str] = set()
    for _ in range(cfg.get("director_max_tandas", 30)):
        pub = leer_json(carpetas.publicados, {})
        pendientes_rev = sorted((k for k, v in pub.items() if v.get("estado") == "por_revisar" and k not in vistos),
                                key=lambda k: pub[k].get("fecha", ""), reverse=True)
        por_revisar = pendientes_rev[:cfg.get("director_max_por_vuelta", 10)]
        if not por_revisar:
            break
        vistos.update(por_revisar)
        res = _una_tanda(carpetas, cfg, ejecutar, por_revisar, len(pendientes_rev))
        if "error" in res:
            return {**total, **res}
        total["aprobados"] += res["aprobados"]
        total["devueltos"] += res["devueltos"]
    if not vistos:
        # Sin análisis nuevos no hay nada que aprobar: no se gasta Opus.
        carpetas.anotar("director", "nada por revisar: no se llama a Claude")
        res = {"aprobados": 0, "devueltos": 0, "por_revisar": 0}
        if _quizas_terminar(carpetas, cfg, desactivar):
            res["terminado"] = True
        return res
    escribir_estado(carpetas)
    if _quizas_terminar(carpetas, cfg, desactivar):
        total["terminado"] = True
    return total


def _una_tanda(carpetas: Carpetas, cfg: dict, ejecutar, por_revisar: list[str], quedan: int) -> dict:
    prompt = claude_cli.plantilla(
        "director",
        raiz=carpetas.raiz,
        resumen=json.dumps(resumen(carpetas), ensure_ascii=False, indent=1),
        estado=(carpetas.raiz / "ESTADO.md").read_text(encoding="utf-8"),
        registro="".join(ultimas_lineas(carpetas, 150)),
        por_revisar="\n".join(f"- {k}" for k in por_revisar),
        detenido=carpetas.detenido() or "no",
    )
    try:
        salida = ejecutar(cfg.get("claude_cli", "claude"), prompt, cfg["modelos"]["director"],
                          herramientas=["Read", "Glob", "Grep"], dirs=[carpetas.raiz], timeout_s=2400)
    except claude_cli.ErrorLimite as e:
        carpetas.anotar("director", f"límite de uso de Claude: reintenta a las {_proxima_vuelta(carpetas, cfg, str(e))}",
                        "AVISO")
        return {"error": "sin_creditos", "mensaje": str(e)}
    except claude_cli.ErrorClaude as e:
        carpetas.anotar("director", f"no pudo correr: {e}"[:400], "ERROR")
        return {"error": str(e)}
    decisiones = claude_cli.bloque_json(salida, "DECISIONES")
    if decisiones is None:
        carpetas.anotar("director", "su respuesta no trajo DECISIONES: no se aplicó nada", "ERROR")
        return {"error": "sin DECISIONES"}
    res = aplicar_decisiones(carpetas, decisiones, set(por_revisar))
    carpetas.anotar("director", f"{res['aprobados']} aprobados, {res['devueltos']} devueltos de {len(por_revisar)} revisados "
                                f"({quedan - len(por_revisar)} quedan por revisar)")
    return res
