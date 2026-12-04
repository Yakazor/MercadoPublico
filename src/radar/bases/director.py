"""Director en tres capas (04-12, pedido de la usuaria: el director Opus leyendo cada texto.txt era lo más caro).

1. **Python** (gratis): secciones, semáforo y datos sensibles. Lo que falla se devuelve sin llamar a Claude.
2. **Sonnet** (revisor, sin herramientas): recibe 10 análisis en un solo mensaje y aprueba, devuelve o marca
   «oportunidad» (las que la empresa podría ganar).
3. **Opus** (director): solo las oportunidades; verifica lo decisivo con Grep en su `texto.txt` (sin leerlo
   entero) y escribe DIRECTOR.md con las mejores.

Lo devuelto lo corrige el analista Sonnet y vuelve a pasar por las capas. Lo aprobado pasa igual por la
revisión de datos sensibles del publicador."""
from __future__ import annotations

import re

from . import cierre, claude_cli
from .carpetas import Carpetas, ahora, bloqueo, escribir_json, leer_json
from .estado import escribir_estado
from .publicador import hallazgos_sensibles

# Secciones que todo análisis debe tener (por palabra clave del título «## …»; el formato varía un poco).
SECCIONES = {"qué se compra": r"qu[ée] se compra", "plazos": r"plazo", "garantías": r"garant", "pago": r"pago"}
SEMAFORO = re.compile(r"(?im)^##\s*Sem[áa]foro\s*:?.*(🟢|🟡|🔴|VERDE|AMARILLO|ROJO)")


def revisar_formato(texto: str, codigo: str) -> list[str]:
    """Capa 1: problemas de forma que no necesitan a Claude (lista vacía si está bien)."""
    problemas = []
    primera = texto.lstrip().splitlines()[0] if texto.strip() else ""
    if not (primera.startswith("# ") and codigo in primera):
        problemas.append(f"el título debe partir con «# {codigo}»")
    if not SEMAFORO.search(texto):
        problemas.append("falta «## Semáforo» con su color (verde, amarillo o rojo)")
    titulos = " ".join(re.findall(r"(?m)^##\s*(.+)$", texto)).lower()
    faltan = [nombre for nombre, patron in SECCIONES.items() if not re.search(patron, titulos)]
    if len(faltan) >= 2:
        problemas.append("faltan secciones: " + ", ".join(faltan))
    sensibles = hallazgos_sensibles(texto)
    if sensibles:
        problemas.append("trae datos que no pueden publicarse (" + "; ".join(sensibles[:3]) + "): quítalos")
    return problemas


def _empresa() -> str:
    from ..config import RAIZ
    try:
        return (RAIZ / ".claude" / "EMPRESA.md").read_text(encoding="utf-8")
    except OSError:
        return "(sin datos de la empresa)"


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
        oportunidades = 0
        for d in decisiones.get("oportunidades") or []:
            clave = d.get("id") if isinstance(d, dict) else None
            if clave and vale(clave) and pub.get(clave, {}).get("estado") == "por_revisar":
                pub[clave]["oportunidad"] = str(d.get("motivo", "")).strip()[:500] or "sí"
                oportunidades += 1
        escribir_json(carpetas.publicados, pub)
    if oportunidades:
        return {"aprobados": aprobados, "devueltos": devueltos, "oportunidades": oportunidades}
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
    total = {"aprobados": 0, "devueltos": 0, "auto_devueltos": revisar_auto(carpetas)}
    vistos: set[str] = set()
    informes = []
    # Capa 2 (Sonnet) sobre lo que no es oportunidad; capa 3 (Opus) sobre las oportunidades.
    for capa, tam in (("revisor", cfg.get("director_max_por_vuelta", 10)), ("director", cfg.get("director_opus_por_tanda", 5))):
        for _ in range(cfg.get("director_max_tandas", 30)):
            pub = leer_json(carpetas.publicados, {})
            pendientes_rev = sorted(
                (k for k, v in pub.items() if v.get("estado") == "por_revisar" and k not in vistos
                 and bool(v.get("oportunidad")) == (capa == "director")),
                key=lambda k: pub[k].get("fecha", ""), reverse=True)
            por_revisar = pendientes_rev[:tam]
            if not por_revisar:
                break
            vistos.update(por_revisar)
            res = _una_tanda(carpetas, cfg, ejecutar, por_revisar, len(pendientes_rev), capa)
            if "error" in res:
                _escribir_informe(carpetas, informes)
                return {**total, **res}
            total["aprobados"] += res["aprobados"]
            total["devueltos"] += res["devueltos"]
            total["oportunidades"] = total.get("oportunidades", 0) + res.get("oportunidades", 0)
            if res.get("informe"):
                informes.append(res["informe"])
            if capa == "revisor":
                # Las que Sonnet marcó como oportunidad pasan a Opus en esta misma vuelta.
                vistos.difference_update(k for k in por_revisar if leer_json(carpetas.publicados, {}).get(k, {})
                                         .get("oportunidad"))
    _escribir_informe(carpetas, informes)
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


def revisar_auto(carpetas: Carpetas) -> int:
    """Capa 1 sobre todo lo «por revisar» que no ha pasado por ella. Devuelve cuántos devolvió.
    Un análisis devuelto dos veces por lo mismo pasa igual a Sonnet (puede ser un falso positivo de los patrones)."""
    ruta = carpetas.raiz / "director_auto.json"
    with bloqueo(carpetas.publicados):
        pub = leer_json(carpetas.publicados, {})
        veces = leer_json(ruta, {})
        devueltos = 0
        for clave, v in pub.items():
            if v.get("estado") != "por_revisar" or v.get("auto"):
                continue
            equipo, codigo = clave.split("/", 1)
            try:
                texto = carpetas.analisis(equipo, codigo).read_text(encoding="utf-8")
            except OSError:
                continue
            problemas = revisar_formato(texto, codigo)
            if problemas and veces.get(clave, 0) < 2:
                veces[clave] = veces.get(clave, 0) + 1
                v.update(estado="devuelto", fecha=ahora().isoformat(),
                         nota="Revisión automática: " + "; ".join(problemas))
                devueltos += 1
            else:
                v["auto"] = "ok" if not problemas else "; ".join(problemas)[:300]
        escribir_json(carpetas.publicados, pub)
        escribir_json(ruta, veces)
    if devueltos:
        carpetas.anotar("director", f"revisión automática: {devueltos} devueltos sin llamar a Claude")
    return devueltos


def _escribir_informe(carpetas: Carpetas, informes: list[str]) -> None:
    if informes:
        (carpetas.raiz / "DIRECTOR.md").write_text(
            f"# Director — {ahora().strftime('%d-%m-%Y %H:%M')}\n\n" + "\n\n---\n\n".join(informes) + "\n",
            encoding="utf-8")


def _bloque_analisis(carpetas: Carpetas, clave: str, pub: dict) -> str:
    equipo, codigo = clave.split("/", 1)
    try:
        texto = carpetas.analisis(equipo, codigo).read_text(encoding="utf-8", errors="replace")
    except OSError:
        texto = "(no se encontró el archivo del análisis: devuélvelo)"
    extra = []
    if pub.get("oportunidad"):
        extra.append(f"Por qué el revisor la marcó como oportunidad: {pub['oportunidad']}")
        carpeta = carpetas.listas(equipo).get(codigo)
        if carpeta:
            extra.append(f"Bases en: {carpeta / 'texto.txt'}")
    if pub.get("auto") not in (None, "ok"):
        extra.append(f"Aviso de la revisión automática: {pub['auto']}")
    return f"\n\n<analisis id=\"{clave}\">\n" + "\n".join(extra) + ("\n\n" if extra else "") + texto + "\n</analisis>"


def _una_tanda(carpetas: Carpetas, cfg: dict, ejecutar, por_revisar: list[str], quedan: int,
               capa: str = "revisor") -> dict:
    pub = leer_json(carpetas.publicados, {})
    # Lo fijo primero (instrucciones y empresa: se reutiliza la caché), los análisis al final.
    prompt = claude_cli.plantilla(capa, empresa=_empresa()) + "".join(
        _bloque_analisis(carpetas, k, pub.get(k, {})) for k in por_revisar)
    if capa == "director":
        carpetas_bases = [c for k in por_revisar if (c := carpetas.listas(k.split("/", 1)[0]).get(k.split("/", 1)[1]))]
        modelo, herramientas, dirs = cfg["modelos"]["director"], ["Read", "Grep"], carpetas_bases
    else:
        modelo, herramientas, dirs = cfg["modelos"].get("revisor", cfg["modelos"]["analista"]), None, None
    quien = "director" if capa == "director" else "revisor"
    try:
        salida = ejecutar(cfg.get("claude_cli", "claude"), prompt, modelo,
                          herramientas=herramientas, dirs=dirs, timeout_s=2400)
    except claude_cli.ErrorLimite as e:
        carpetas.anotar(quien, f"límite de uso de Claude: reintenta a las {_proxima_vuelta(carpetas, cfg, str(e))}",
                        "AVISO")
        return {"error": "sin_creditos", "mensaje": str(e)}
    except claude_cli.ErrorClaude as e:
        carpetas.anotar(quien, f"no pudo correr: {e}"[:400], "ERROR")
        return {"error": str(e)}
    decisiones = claude_cli.bloque_json(salida, "DECISIONES")
    if decisiones is None:
        carpetas.anotar(quien, "su respuesta no trajo DECISIONES: no se aplicó nada", "ERROR")
        return {"error": "sin DECISIONES"}
    if capa == "revisor":
        decisiones.pop("informe", None)
    res = aplicar_decisiones(carpetas, {k: v for k, v in decisiones.items() if k != "informe"}, set(por_revisar))
    res.setdefault("oportunidades", 0)
    if capa == "director" and decisiones.get("informe"):
        res["informe"] = str(decisiones["informe"]).strip()
    carpetas.anotar(quien, f"{res['aprobados']} aprobados, {res['devueltos']} devueltos, {res['oportunidades']} "
                           f"oportunidades de {len(por_revisar)} revisados ({quedan - len(por_revisar)} quedan)")
    return res
