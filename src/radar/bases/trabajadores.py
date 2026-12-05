"""Descargadores (Python + Chrome con Playwright, o Haiku + Claude en Chrome) y analistas (Sonnet). Cada uno corre en su propio proceso.

Python lleva la cuenta (toma atómica, carpetas, extracción, marcas, registro); Claude solo navega
(descargador) o lee y escribe el análisis (analista)."""
from __future__ import annotations

import os
import random
import re
import time
from datetime import datetime, timedelta
from pathlib import Path

from . import cierre, claude_cli, navegador, prefiltro
from .carpetas import (EQUIPOS, Carpetas, ahora, bloqueo, borrar_con_reintentos, escribir_json, leer_json,
                       mover_con_reintentos)
from .estado import escribir_estado
from .extractor import FICHA, extraer_carpeta, fin_prioritarias, ordenar_secciones, prioridad

ESTADOS_OK = ("ok", "sin_adjuntos")


def _nombre(rol: str, equipo: str | None, n: int | str) -> str:
    return f"{rol}-{equipo}-{n}" if equipo else f"{rol}-{n}"


# ---------------------------------------------------------------- descargador
def _saltadas_ruta(carpetas: Carpetas) -> Path:
    return carpetas.raiz / "saltadas.json"


def saltar(carpetas: Carpetas, codigo: str, horas: float) -> None:
    with bloqueo(_saltadas_ruta(carpetas)):
        datos = leer_json(_saltadas_ruta(carpetas), {})
        datos[codigo] = (ahora() + timedelta(hours=horas)).isoformat()
        escribir_json(_saltadas_ruta(carpetas), datos)


def saltada(carpetas: Carpetas, codigo: str) -> bool:
    hasta = leer_json(_saltadas_ruta(carpetas), {}).get(codigo)
    try:
        return bool(hasta) and ahora() < datetime.fromisoformat(hasta)
    except ValueError:
        return False


def registrar_bloqueo(carpetas: Carpetas, cfg: dict, codigo: str, equipo: str | None = None) -> bool:
    """Anota el bloqueo; True si en los últimos `bloqueo_ventana_min` hubo otro en una licitación distinta.

    Los equipos en `bloqueo_detiene_solo_equipo` van aparte: sus bloqueos solo cuentan entre ellos mismos."""
    aparte = cfg.get("bloqueo_detiene_solo_equipo", [])

    def cuenta(b: dict) -> bool:
        suyo = b.get("equipo")
        return suyo == equipo if equipo in aparte else suyo not in aparte

    ruta = carpetas.raiz / "bloqueos.json"
    ventana = timedelta(minutes=cfg.get("bloqueo_ventana_min", 15))
    with bloqueo(ruta):
        lista = [b for b in leer_json(ruta, []) if ahora() - datetime.fromisoformat(b["hora"]) <= ventana]
        repetido = any(b["codigo"] != codigo and cuenta(b) for b in lista)
        lista.append({"codigo": codigo, "hora": ahora().isoformat(), "equipo": equipo})
        escribir_json(ruta, lista)
    return repetido


def proxima_saltada(carpetas: Carpetas, equipos: tuple[str, ...]) -> datetime | None:
    """Cuándo vuelve a la cola la primera saltada que sigue en el listado sin bajar (None si no hay)."""
    datos = leer_json(_saltadas_ruta(carpetas), {})
    horas = []
    for equipo in equipos:
        bajadas = carpetas.carpetas_de(equipo)
        for fila in leer_json(carpetas.listado(equipo), {}).get("pendientes", []):
            codigo = fila["codigo"]
            if codigo in bajadas or not saltada(carpetas, codigo):
                continue
            try:
                horas.append(datetime.fromisoformat(datos[codigo]))
            except (KeyError, ValueError):
                pass
    return min(horas) if horas else None


def siguiente_libre(carpetas: Carpetas, equipo: str, quien: str) -> dict | None:
    """La primera del listado (la más nueva) que nadie tomó ni bajó; la toma de forma atómica."""
    listado = leer_json(carpetas.listado(equipo), {}).get("pendientes", [])
    bajadas = carpetas.carpetas_de(equipo)
    for fila in listado:
        codigo = fila["codigo"]
        if codigo in bajadas or saltada(carpetas, codigo):
            continue
        if carpetas.tomar(carpetas.tomadas(equipo), codigo, quien):
            return fila
    return None


def _archivos(carpeta: Path) -> dict[str, float]:
    return {p.name: p.stat().st_mtime for p in carpeta.iterdir() if p.is_file()} if carpeta.exists() else {}


def esperar_descargas(carpeta: Path, tope_s: float, dormir=time.sleep) -> bool:
    """Espera a que no queden .crdownload / .tmp (Chrome aún bajando)."""
    fin = time.monotonic() + tope_s
    while True:
        pendientes = [p for p in carpeta.glob("*") if p.suffix.lower() in (".crdownload", ".tmp", ".partial")]
        if not pendientes:
            return True
        if time.monotonic() > fin:
            return False
        dormir(2)


def carpeta_descargas(carpetas: Carpetas, cfg: dict, equipo: str, n: int) -> Path:
    """La de bases.carpetas_descargas si está puesta (p. ej. la carpeta Descargas de un Chrome que no se quiere
    tocar); si no, <equipo>/agenteN/_descargas, donde debe apuntar el perfil de Chrome de ese agente."""
    propias = (cfg.get("carpetas_descargas") or {}).get(equipo) or []
    if len(propias) >= n and propias[n - 1]:
        return Path(os.path.expanduser(propias[n - 1]))
    return carpetas.descargas(equipo, n)


def apartar_sobrantes(carpetas: Carpetas, descargas: Path, agente: Path, quien: str, dormir=time.sleep) -> list[str]:
    """La carpeta de descargas es solo de este agente: si al empezar tiene archivos, son de una descarga que se
    cortó (proceso cerrado, Chrome lento). Se espera a que terminen y se apartan a _huerfanos, para que no se
    mezclen con los anexos de la licitación siguiente (pasó con 627786-26/27-LE26)."""
    esperar_descargas(descargas, 60, dormir)
    sobrantes = [p for p in descargas.iterdir() if p.is_file()] if descargas.exists() else []
    if not sobrantes:
        return []
    destino = agente / "_huerfanos" / ahora().strftime("%Y%m%d-%H%M%S")
    for p in sobrantes:
        mover_con_reintentos(p, destino / p.name)
    carpetas.anotar(quien, f"{len(sobrantes)} archivos sobrantes de una descarga cortada apartados en {destino}", "AVISO")
    return [p.name for p in sobrantes]


def pausa_de(cfg: dict, equipo: str, clave: str, defecto: list) -> list:
    """Pausa propia del equipo (`bases.pausas.<equipo>.<clave>`) o, si no hay, la común (`bases.<clave>`)."""
    return (cfg.get("pausas") or {}).get(equipo, {}).get(clave) or cfg.get(clave, defecto)


def descargar_una(carpetas: Carpetas, cfg: dict, equipo: str, n: int, fila: dict, ejecutar=claude_cli.ejecutar,
                  dormir=time.sleep, perfil: tuple[str, int] | None = None) -> str:
    """Baja una licitación o Compra Ágil ya tomada. Devuelve el estado final.
    `perfil` = (equipo, n) del descargador que la baja cuando apoya a otro equipo: usa su Chrome, su carpeta de
    descargas y su nombre; la carpeta final queda en el equipo de la licitación (agente `n`)."""
    pe, pn = perfil or (equipo, n)
    quien = _nombre("descargador", pe, pn)
    codigo = fila["codigo"]
    destino = carpetas.agente(equipo, n) / codigo
    descargas = carpeta_descargas(carpetas, cfg, pe, pn)
    descargas.mkdir(parents=True, exist_ok=True)
    apartar_sobrantes(carpetas, descargas, carpetas.agente(equipo, n), quien, dormir)
    antes = _archivos(descargas)
    navegadores = cfg.get("navegadores", {}).get(pe, [])
    id_navegador = navegadores[pn - 1] if len(navegadores) >= pn else ""
    pausa = pausa_de(cfg, equipo, "pausa_archivos_s", [1, 10])
    prompt = claude_cli.plantilla(
        f"descargador_{equipo}", codigo=codigo, url=fila["url"], descargas=descargas,
        navegador=id_navegador or "el que esté conectado", pausa_min=pausa[0], pausa_max=pausa[1],
    )
    inicio = time.monotonic()
    try:
        if cfg.get("motor_descarga", "claude") == "navegador":
            # Sin IA (05-12): Python maneja Chrome con Playwright; no gasta créditos de Claude.
            salida = navegador.descargar(cfg, equipo, fila["url"], descargas, tuple(pausa),
                                         navegador.perfil_de(cfg, pe, pn))
        else:
            salida = ejecutar(cfg.get("claude_cli", "claude"), prompt, cfg["modelos"]["descargador"], chrome=True,
                              herramientas=["mcp__claude-in-chrome"],
                              timeout_s=cfg.get("timeout_descargador_s", 720))
        resultado = claude_cli.bloque_json(salida, "RESULTADO") or {"estado": "error", "nota": "sin RESULTADO"}
    except claude_cli.ErrorLimite as e:
        carpetas.liberar(carpetas.tomadas(equipo), codigo)
        carpetas.anotar(quien, f"{codigo}: {e}"[:300], "AVISO")
        ULTIMO_LIMITE[quien] = str(e)
        return "sin_creditos"
    except claude_cli.ErrorClaude as e:
        salida, resultado = "", {"estado": "error", "nota": str(e)}
    estado = resultado.get("estado", "error")
    try:  # la última respuesta de Claude, para revisar qué pasó si algo falla
        (carpetas.agente(equipo, n) / "_ultima_salida.txt").write_text(salida[-20000:], encoding="utf-8")
    except OSError:
        pass

    if estado in ("bloqueo", "error") and claude_cli.LIMITE.search(str(resultado.get("nota", ""))):
        # El 429 / «hit your limit» es de Claude (límite del plan), no de Mercado Público: no se detiene a todos.
        carpetas.liberar(carpetas.tomadas(equipo), codigo)
        carpetas.anotar(quien, f"{codigo}: límite de uso de Claude ({resultado.get('nota', '')[:150]})", "AVISO")
        ULTIMO_LIMITE[quien] = str(resultado.get("nota", ""))
        return "sin_creditos"
    if estado == "no_disponible":
        # Ficha vacía sin error tras recargar: la Compra Ágil ya no se ve (cerrada o cancelada). No es bloqueo.
        horas = cfg.get("saltar_no_disponible_horas", 12)
        saltar(carpetas, codigo, horas)
        carpetas.anotar(quien, f"{codigo}: ficha vacía, no disponible; se salta por {horas} h", "AVISO")
    elif estado == "captcha":
        carpetas.detener_todo(f"captcha en {codigo} ({quien})")
        carpetas.anotar(quien, f"{codigo}: CAPTCHA. Todos detenidos hasta que la usuaria lo revise.", "ERROR")
    elif estado == "bloqueo":
        nota = resultado.get("nota", "")
        solo_equipo = equipo in cfg.get("bloqueo_detiene_solo_equipo", [])
        if registrar_bloqueo(carpetas, cfg, codigo, equipo):
            # Bloqueos en licitaciones distintas en poco tiempo: es el sitio. Se detiene todo (o solo este equipo, si
            # está en `bloqueo_detiene_solo_equipo`); `reanudar` lo reintenta.
            motivo = f"bloqueo en {codigo} ({quien}): {nota}"[:300]
            if solo_equipo:
                carpetas.detener_equipo(equipo, motivo)
                carpetas.anotar(quien, f"{codigo}: BLOQUEO de Mercado Público (repetido). Solo {equipo} detenido; "
                                "se reintenta solo.", "ERROR")
            else:
                carpetas.detener_todo(motivo)
                carpetas.anotar(quien, f"{codigo}: BLOQUEO de Mercado Público (repetido). Todos detenidos; "
                                "se reintenta solo.", "ERROR")
        else:
            # Uno aislado suele ser de esa licitación (ficha que no carga, adjuntos con 403): se salta un rato.
            horas = cfg.get("saltar_bloqueada_horas", 2)
            saltar(carpetas, codigo, horas)
            carpetas.anotar(quien, f"{codigo}: no se pudo abrir ({nota[:150]}); se salta por {horas} h", "AVISO")
    if estado not in ESTADOS_OK:
        if destino.exists() and not borrar_con_reintentos(destino):
            carpetas.anotar(quien, f"{codigo}: no se pudo borrar {destino.name} (¿OneDrive?); se reintenta luego", "AVISO")
        carpetas.liberar(carpetas.tomadas(equipo), codigo)
        if estado not in ("captcha", "bloqueo", "no_disponible"):
            carpetas.anotar(quien, f"{codigo}: {estado} — {resultado.get('nota', '')}"[:400], "ERROR")
        return estado

    def nuevos_ahora() -> list[str]:
        return [nombre for nombre, mtime in _archivos(descargas).items()
                if (nombre not in antes or antes[nombre] != mtime)
                and not nombre.lower().endswith((".crdownload", ".tmp", ".partial"))]

    esperados = resultado.get("archivos")
    # Chrome puede tardar unos segundos en crear el archivo después del último clic.
    for _ in range(10):
        if not (isinstance(esperados, int) and esperados > 0) or nuevos_ahora():
            break
        dormir(2)
    if not esperar_descargas(descargas, cfg.get("espera_descargas_s", 180), dormir):
        carpetas.anotar(quien, f"{codigo}: quedaron descargas a medias (.crdownload); se mueve lo completo", "AVISO")
    nuevos = nuevos_ahora()
    if isinstance(esperados, int) and esperados > 0 and not nuevos:
        # Claude pulsó «Ver» pero no llegó nada a la carpeta de este agente: otro navegador, descargas
        # bloqueadas por Chrome («descargar varios archivos») o carpeta mal configurada. Vuelve a la cola.
        carpetas.liberar(carpetas.tomadas(equipo), codigo)
        carpetas.anotar(quien, f"{codigo}: Claude pulsó {esperados} «Ver» pero no llegó ningún archivo a {descargas} "
                               "(¿otro navegador, descargas bloqueadas o carpeta del perfil mal puesta?)", "ERROR")
        return "sin_archivos"
    ficha = claude_cli.bloque_texto(salida, "FICHA")
    if not nuevos and not (ficha or "").strip():
        # «sin_adjuntos» pero tampoco trajo la ficha (04-12, 2335-607-COT26): no hay nada que analizar. Es la ficha
        # que el sitio carga sin dibujar datos; se trata como no disponible y se reintenta más tarde.
        horas = cfg.get("saltar_no_disponible_horas", 12)
        saltar(carpetas, codigo, horas)
        carpetas.liberar(carpetas.tomadas(equipo), codigo)
        carpetas.anotar(quien, f"{codigo}: sin archivos ni texto de la ficha; se salta por {horas} h", "AVISO")
        return "no_disponible"
    destino.mkdir(parents=True, exist_ok=True)
    for nombre in nuevos:
        mover_con_reintentos(descargas / nombre, destino / nombre)
    if ficha:
        (destino / FICHA).write_text(ficha + "\n", encoding="utf-8")
    texto = extraer_carpeta(destino, cfg.get("pdftotext", "pdftotext"), cfg.get("ocrmypdf", "ocrmypdf"))
    duracion = round(time.monotonic() - inicio)
    escribir_json(destino / "resultado.json", {
        **resultado, "codigo": codigo, "agente": quien, "archivos": nuevos, "extraccion": texto,
        "duracion_s": duracion, "terminado": ahora().isoformat(),
    })
    (destino / "listo").write_text(ahora().isoformat(), encoding="utf-8")
    carpetas.liberar(carpetas.tomadas(equipo), codigo)
    aviso = f" (Claude informó {esperados})" if isinstance(esperados, int) and esperados != len(nuevos) else ""
    if aviso and isinstance(esperados, int) and esperados > len(nuevos):
        aviso += " — faltan anexos: ¿Chrome pidió permiso para «descargar varios archivos»?"
    carpetas.anotar(quien, f"{codigo}: {len(nuevos)} archivos{aviso}, {len(texto['escaneados'])} escaneados, {duracion} s",
                    "AVISO" if aviso else "INFO")
    return estado


# Descargadores que están apoyando a otro equipo (para anotar solo el cambio).
APOYANDO: dict[str, str] = {}
# Último aviso de límite de cada descargador: trae la hora de reinicio («resets 11:10pm»).
ULTIMO_LIMITE: dict[str, str] = {}
RESETEA = re.compile(r"resets\s+(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*([ap])\.?\s*m\b", re.I)


def proximo_reintento(cfg: dict, mensaje: str = "", momento: datetime | None = None) -> datetime:
    """Cuándo volver a intentar tras el límite de Claude (pedido de la usuaria, 03-12):
    1) la hora que trae el aviso del CLI («resets 11:10pm»); 2) si no la trae, el siguiente reinicio del patrón
    `reinicio_creditos` (cada 5 h desde el viernes 3:00: 3, 8, 13, 18, 23…); 3) si no, `espera_sin_creditos_min`.
    Se suman `margen_reinicio_min` minutos para no llegar antes de tiempo."""
    momento = momento or ahora()
    margen = timedelta(minutes=cfg.get("margen_reinicio_min", 3))
    m = RESETEA.search(mensaje or "")
    if m:
        hora = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "p" else 0)
        t = momento.replace(hour=hora, minute=int(m.group(2) or 0), second=0, microsecond=0)
        if t + margen <= momento:
            t += timedelta(days=1)
        return t + margen
    patron = cfg.get("reinicio_creditos") or {}
    if patron.get("desde") and patron.get("cada_horas"):
        base = datetime.fromisoformat(str(patron["desde"]))
        paso = timedelta(hours=float(patron["cada_horas"]))
        t = base
        if momento >= base:
            t = base + paso * (int((momento - base) / paso) + 1)
        return t + margen
    return momento + timedelta(minutes=cfg.get("espera_sin_creditos_min", 30))


def esperar_creditos(carpetas: Carpetas, cfg: dict, quien: str, dormir=time.sleep, mensaje: str = "") -> None:
    """Sin créditos o con el límite del plan: dormir hasta el próximo reinicio de los créditos."""
    momento = ahora()
    hasta = proximo_reintento(cfg, mensaje, momento)
    minutos = max(1.0, (hasta - momento).total_seconds() / 60)
    texto = hasta.strftime("%H:%M") if hasta.date() == momento.date() else hasta.strftime("%d-%m %H:%M")
    carpetas.anotar(quien, f"sin créditos o límite de uso: vuelve a intentar a las {texto}", "AVISO")
    # «esperando N min» le dice al vigilante cuánto puede durar la espera (si no, lo reiniciaría).
    carpetas.latir(quien, f"esperando {minutos:.0f} min: sin créditos, reintenta a las {texto}", avance=False)
    dormir(minutos * 60)


def bucle_descargador(carpetas: Carpetas, cfg: dict, equipo: str, n: int, vueltas: int | None = None,
                      ejecutar=claude_cli.ejecutar, dormir=time.sleep, desactivar=cierre.desactivar_windows) -> str | None:
    quien = _nombre("descargador", equipo, n)
    carpetas.anotar(quien, "inicio")
    hechas = 0
    vacias = 0                                       # vueltas seguidas sin nada que bajar
    while vueltas is None or hechas < vueltas:
        hechas += 1
        if carpetas.detenido() or carpetas.detenido_equipo(equipo):
            carpetas.latir(quien, "detenido (DETENER)" if carpetas.detenido() else f"detenido (DETENER_{equipo})",
                           avance=False)
            dormir(60)
            continue
        liberadas = carpetas.liberar_vencidas(equipo, cfg.get("toma_vencida_min", 60))
        for codigo in liberadas:
            carpetas.anotar(quien, f"{codigo}: toma vencida, vuelve a quedar libre", "AVISO")
        fila = siguiente_libre(carpetas, equipo, quien)
        eq_fila, n_fila, perfil = equipo, n, None
        if not fila:
            # Apoyo (pedido de la usuaria, 03-12): sin trabajo propio, baja del equipo de `apoyo` con su propio
            # Chrome y carpeta de descargas. Lo propio siempre va primero (se revisa en cada vuelta).
            otro = (cfg.get("apoyo") or {}).get(equipo)
            if otro and not carpetas.detenido_equipo(otro):
                carpetas.liberar_vencidas(otro, cfg.get("toma_vencida_min", 60))
                fila = siguiente_libre(carpetas, otro, quien)
                if fila:
                    eq_fila, n_fila, perfil = otro, cfg.get("apoyo_agente", 9), (equipo, n)
                    if not carpetas.agente(otro, n_fila).exists():
                        carpetas.agente(otro, n_fila).mkdir(parents=True, exist_ok=True)
                    if APOYANDO.get(quien) != otro:
                        carpetas.anotar(quien, f"sin {equipo} por bajar: apoya a {otro}")
                    APOYANDO[quien] = otro
        if not fila:
            otro = (cfg.get("apoyo") or {}).get(equipo)
            if otro and carpetas.detenido_equipo(otro) and not cierre.descargas_terminadas(carpetas, cfg, (otro,)):
                # El equipo apoyado está en pausa por bloqueo: no cuenta como cola vacía (no se apaga antes de tiempo).
                carpetas.latir(quien, f"sin trabajo: {otro} en pausa", avance=False)
                dormir(cfg.get("espera_sin_trabajo_min", 5) * 60)
                continue
            proxima = proxima_saltada(carpetas, tuple(e for e in (equipo, otro) if e))
            if proxima:
                # Quedan saltadas (fichas vacías, bloqueos aislados) que vuelven a la cola más tarde: no es cola
                # vacía (04-12: 133 Compras Ágiles saltadas quedaban sin reintentar porque el descargador se apagaba).
                espera_s = (proxima - ahora()).total_seconds() + 60
                carpetas.latir(quien, f"sin trabajo: hay saltadas, reintenta a las {proxima:%H:%M}", avance=False)
                dormir(min(max(espera_s, 60), cfg.get("espera_sin_trabajo_min", 5) * 60 * 6))
                continue
            vacias += 1
            # Cola vacía dos veces seguidas (con 5 min entre medio): terminó; se desactiva (pedido del 04-12).
            if cfg.get("desactivar_al_terminar") and vacias >= cfg.get("vueltas_vacias_para_terminar", 2):
                cierre.terminar(carpetas, quien, f"sin {equipo} por bajar", desactivar)
                return "terminado"
            carpetas.latir(quien, "sin trabajo", avance=False)
            dormir(cfg.get("espera_sin_trabajo_min", 5) * 60)
            continue
        vacias = 0
        if perfil is None and APOYANDO.pop(quien, None):
            carpetas.anotar(quien, f"vuelve a {equipo}")
        carpetas.latir(quien, f"bajando {fila['codigo']}" + (f" (apoyo {eq_fila})" if perfil else ""))
        estado = descargar_una(carpetas, cfg, eq_fila, n_fila, fila, ejecutar, dormir, perfil)
        if estado == "sin_creditos":
            esperar_creditos(carpetas, cfg, quien, dormir, ULTIMO_LIMITE.pop(quien, ""))
            continue
        carpetas.latir(quien, f"{fila['codigo']}: {estado}")
        escribir_estado(carpetas)
        a, b = pausa_de(cfg, eq_fila, "pausa_licitaciones_s", [20, 60])
        dormir(random.uniform(a, b) if estado in ESTADOS_OK + ("no_disponible",) else 60)


# ---------------------------------------------------------------- analista
def _fecha_pub(catalogo: dict, codigo: str) -> str:
    return str(catalogo.get(codigo, {}).get("fecha_publicacion") or "")


MAX_FALLOS = 2


def _ruta_fallos(carpetas: Carpetas):
    return carpetas.raiz / "analisis" / "_fallos.json"


def anotar_fallo(carpetas: Carpetas, clave: str) -> int:
    ruta = _ruta_fallos(carpetas)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with bloqueo(ruta):
        fallos = leer_json(ruta, {})
        fallos[clave] = fallos.get(clave, 0) + 1
        escribir_json(ruta, fallos)
    return fallos[clave]


def candidatas(carpetas: Carpetas) -> dict[str, list[str]]:
    """Por equipo: carpetas «listo» sin análisis, o devueltas por el director; de la más nueva a la más antigua."""
    catalogo = leer_json(carpetas.catalogo, {})
    publicados = leer_json(carpetas.publicados, {})
    # 04-12: lo que falló MAX_FALLOS veces (p. ej. bases vacías o solo escaneadas) se deja para revisar a mano.
    fallos = leer_json(_ruta_fallos(carpetas), {})
    res = {}
    for equipo in EQUIPOS:
        cods = [c for c in carpetas.listas(equipo)
                if (not carpetas.analisis(equipo, c).exists() and fallos.get(f"{equipo}/{c}", 0) < MAX_FALLOS)
                or publicados.get(f"{equipo}/{c}", {}).get("estado") == "devuelto"]
        res[equipo] = sorted(cods, key=lambda c: _fecha_pub(catalogo, c), reverse=True)
    return res


def es_jr(n: int | str) -> bool:
    """«jr», «jr2», «jr3»…: analistas Haiku de Compras Ágiles (05-12, usuaria: un segundo jr para acelerarlas)."""
    return str(n).startswith("jr")


def perfil_analista(cfg: dict, n: int | str) -> tuple[str, tuple[str, ...]]:
    """Modelo y equipos de cada analista. El analista «jr» (Haiku) hace los equipos de `analista_jr.equipos`
    (Compras Ágiles); mientras esté activo, los analistas numerados (Sonnet) solo hacen el resto."""
    jr = cfg.get("analista_jr") or {}
    equipos_jr = tuple(jr.get("equipos", ["compras_agiles"]))
    if es_jr(n):
        # `analista_jr.modelos`: modelo propio de un jr (05-12, usuaria: «y un sonnet» para las Compras Ágiles).
        modelo = (jr.get("modelos") or {}).get(str(n)) or jr.get("modelo", cfg["modelos"]["descargador"])
        return modelo, equipos_jr
    equipos = tuple(e for e in EQUIPOS if not (jr.get("activo") and e in equipos_jr))
    return cfg["modelos"]["analista"], equipos


def devueltos_de_analista(cfg: dict, n: int | str) -> tuple[tuple[str, ...], bool]:
    """Quién corrige lo que devuelve el director (pedido de la usuaria, 03-12): con `devueltos_a_sonnet`, el
    analista Sonnet corrige también los devueltos de los equipos del jr, y el jr (Haiku) no toma devueltos.
    Devuelve (equipos extra cuyos devueltos toma, si debe saltarse los devueltos)."""
    jr = cfg.get("analista_jr") or {}
    if not (cfg.get("devueltos_a_sonnet") and jr.get("activo")):
        return (), False
    if es_jr(n):
        return (), True
    return tuple(jr.get("equipos", ["compras_agiles"])), False


def siguiente_analisis(carpetas: Carpetas, quien: str, ultimo_equipo: str | None,
                       equipos: tuple[str, ...] = EQUIPOS, devueltos_de: tuple[str, ...] = (),
                       sin_devueltos: bool = False) -> tuple[str, str] | None:
    """Primero las correcciones que pidió el director; después alterna entre licitaciones y Compras Ágiles
    (las de `equipos`) para que ninguna se atrase."""
    cands = candidatas(carpetas)
    pub = leer_json(carpetas.publicados, {})
    es_devuelto = lambda e, c: pub.get(f"{e}/{c}", {}).get("estado") == "devuelto"
    if not sin_devueltos:
        for equipo in EQUIPOS:
            if equipo in equipos or equipo in devueltos_de:
                for codigo in cands[equipo]:
                    if es_devuelto(equipo, codigo) and carpetas.tomar(carpetas.analisis_tomadas, codigo, quien):
                        return equipo, codigo
    orden = [e for e in EQUIPOS if e in equipos]
    if ultimo_equipo in orden:
        orden.remove(ultimo_equipo)
        orden.append(ultimo_equipo)
    for equipo in orden:
        for codigo in cands[equipo]:
            if sin_devueltos and es_devuelto(equipo, codigo):
                continue
            if carpetas.tomar(carpetas.analisis_tomadas, codigo, quien):
                return equipo, codigo
    return None


def extraer_analisis(salida: str) -> str | None:
    """El análisis desde su título. Acepta el bloque <<<ANALISIS … ANALISIS>>>, un bloque sin cerrar (respuesta
    cortada) o texto suelto con algo antes del título (Haiku a veces saluda primero)."""
    texto = claude_cli.bloque_texto(salida, "ANALISIS")
    if texto is None:
        texto = salida.split("<<<ANALISIS", 1)[1] if "<<<ANALISIS" in salida else salida
        texto = texto.replace("ANALISIS>>>", "")
    lineas = texto.strip().splitlines()
    for i, linea in enumerate(lineas):
        if linea.startswith("# "):
            return "\n".join(lineas[i:]).strip()
    return None


def analizar_una(carpetas: Carpetas, cfg: dict, equipo: str, codigo: str, empresa: str, ejemplo: str,
                 n: int | str = 1, ejecutar=claude_cli.ejecutar) -> bool:
    quien = _nombre("analista", None, n)
    modelo, _ = perfil_analista(cfg, n)
    carpeta = carpetas.listas(equipo)[codigo]
    clave = f"{equipo}/{codigo}"
    try:
        texto = (carpeta / "texto.txt").read_text(encoding="utf-8", errors="replace")
        texto = ordenar_secciones(texto)                 # bases primero, formularios recortados (04-12)
        # Tope (04-12): lo normal es `max_caracteres_analisis`, pero las bases/EETT/itemizado (que van primero)
        # entran completas hasta `max_caracteres_bases`; lo que se corta son anexos y trámites.
        tope = min(max(cfg.get("max_caracteres_analisis", 60000), fin_prioritarias(texto)),
                   cfg.get("max_caracteres_bases", 120000))
        if len(texto) > tope:
            texto = texto[:tope] + f"\n\n[Texto cortado: tenía {len(texto)} caracteres; revisar el resto en los archivos]"
        datos = leer_json(carpetas.catalogo, {}).get(codigo, {"codigo": codigo})
        nota = leer_json(carpetas.publicados, {}).get(clave, {}).get("nota", "")
        # PDF escaneados sin OCR: el analista los lee como imagen (solo lectura y solo esa carpeta).
        escaneados = sorted((carpeta / f for f in leer_json(carpeta / "resultado.json", {}).get("extraccion", {})
                             .get("escaneados", []) if (carpeta / f).exists()), key=lambda p: prioridad(p.name))
        # Leer un PDF como imagen cuesta ~1.500 tokens por página: certificados, CDP, decretos y declaraciones
        # van aparte y solo se leen si falta un dato clave (04-12, auditoría).
        principales = [p for p in escaneados if prioridad(p.name) != 3]
        secundarios = [p for p in escaneados if prioridad(p.name) == 3]
        if len(texto.strip()) < cfg.get("min_caracteres_analisis", 10) and not escaneados:
            # Sin bases ni ficha (04-12, 2335-607-COT26): no se gasta Claude. Si la carpeta no tiene archivos,
            # se borra para que vuelva a la cola de descarga (la ficha se reintenta más tarde).
            propios = {"listo", "resultado.json", "texto.txt", FICHA}
            if not any(p.name not in propios for p in carpeta.iterdir()) and borrar_con_reintentos(carpeta):
                carpetas.anotar(quien, f"{codigo}: sin texto ni archivos; vuelve a la cola de descarga", "AVISO")
                return False
            raise claude_cli.ErrorClaude("las bases no traen texto (revisar los archivos a mano)")
        aviso_escaneados = ""
        if escaneados:
            aviso_escaneados = (
                "## Archivos escaneados (sin texto)\n"
                "Estos PDF no traen texto, así que no aparecen en <bases>. **Léelos tú con la herramienta Read** "
                "(como imagen; de a 20 páginas con el parámetro `pages`). Cada página cuesta: lee solo lo que "
                "necesites (requisitos, plazos, montos, garantías). Si no puedes leer alguno, dilo en «Archivos leídos».\n"
                + "\n".join(f"- {p}" for p in principales)
                + ("\n\nDe trámite (certificados, CDP, decretos, declaraciones): **no los leas** salvo que falte un "
                   "dato clave:\n" + "\n".join(f"- {p}" for p in secundarios) if secundarios else ""))
        prompt = claude_cli.plantilla(
            "analista", codigo=codigo,
            tipo="Compra Ágil" if equipo == "compras_agiles" else "licitación",
            datos="\n".join(f"- {k}: {v}" for k, v in datos.items() if v not in (None, "")),
            empresa=empresa, ejemplo=ejemplo,
            nota_director=f"El director devolvió el análisis anterior con esta nota: {nota}" if nota else "",
            escaneados=aviso_escaneados,
        ) + f"\n\n<bases>\n{texto}\n</bases>\n"
        salida = ejecutar(cfg.get("claude_cli", "claude"), prompt, modelo,
                          herramientas=["Read"] if escaneados else None, dirs=[carpeta] if escaneados else None,
                          timeout_s=cfg.get("timeout_analista_s", 840))
        analisis = extraer_analisis(salida)
        if not analisis:
            fallido = carpetas.raiz / "analisis" / "_fallidos" / f"{codigo}.txt"
            fallido.parent.mkdir(parents=True, exist_ok=True)
            fallido.write_text(salida, encoding="utf-8")
            raise claude_cli.ErrorClaude(f"el análisis no tiene el formato esperado (respuesta en {fallido.name})")
        destino = carpetas.analisis(equipo, codigo)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(analisis.strip() + "\n", encoding="utf-8")
        with bloqueo(carpetas.publicados):
            pub = leer_json(carpetas.publicados, {})
            pub[clave] = {"estado": "por_revisar", "analista": quien, "modelo": modelo, "fecha": ahora().isoformat(),
                          "nota": ""}
            escribir_json(carpetas.publicados, pub)
        carpetas.anotar(quien, f"{codigo}: análisis listo ({len(analisis)} caracteres)")
        return True
    except claude_cli.ErrorLimite:
        raise
    except (OSError, claude_cli.ErrorClaude, KeyError, TimeoutError) as e:
        carpetas.anotar(quien, f"{codigo}: no se pudo analizar — {e}"[:400], "ERROR")
        if anotar_fallo(carpetas, clave) >= MAX_FALLOS:
            carpetas.anotar(quien, f"{codigo}: falló {MAX_FALLOS} veces; se deja para revisar a mano "
                                   f"(borrar su línea en analisis/_fallos.json para reintentar)", "AVISO")
        return False
    finally:
        carpetas.liberar(carpetas.analisis_tomadas, codigo)


def ocr_pendientes(carpetas: Carpetas, cfg: dict, avisar=print) -> dict:
    """Rehace texto.txt (con OCR) de las carpetas sin analizar que tienen PDF escaneados (04-12, auditoría: el
    analista los leía como imagen, ~1.500 tokens por página; con OCR van como texto). Cuenta lo que logró."""
    cuenta = {"carpetas": 0, "pdf_a_texto": 0, "siguen_escaneados": 0}
    for equipo in EQUIPOS:
        for codigo, carpeta in carpetas.listas(equipo).items():
            ruta = carpeta / "resultado.json"
            resultado = leer_json(ruta, {})
            antes = resultado.get("extraccion", {}).get("escaneados", [])
            if not antes or carpetas.analisis(equipo, codigo).exists():
                continue
            if not carpetas.tomar(carpetas.analisis_tomadas, codigo, "ocr"):
                continue                                  # la está analizando alguien
            try:
                extraccion = extraer_carpeta(carpeta, cfg.get("pdftotext", "pdftotext"), cfg.get("ocrmypdf", "ocrmypdf"))
                escribir_json(ruta, {**resultado, "extraccion": extraccion})
            finally:
                carpetas.liberar(carpetas.analisis_tomadas, codigo)
            cuenta["carpetas"] += 1
            cuenta["pdf_a_texto"] += len(antes) - len(extraccion["escaneados"])
            cuenta["siguen_escaneados"] += len(extraccion["escaneados"])
            avisar(f"{equipo}/{codigo}: {len(antes) - len(extraccion['escaneados'])} de {len(antes)} con OCR")
    carpetas.anotar("ocr", f"OCR de pendientes: {cuenta}")
    return cuenta


NO_LEIDO = re.compile(r"\[No se pudo leer: |\[Formato \.(doc|xls|rtf|odt|ods|zip|png|jpe?g|tiff?|bmp) no leído")


def reextraer_incompletas(carpetas: Carpetas, cfg: dict, avisar=print) -> dict:
    """04-12: relee las carpetas con anexos que quedaron sin leer (PDF con error pasajero, .doc, .xls, .rtf, zip,
    imágenes) con el extractor nuevo. Si una ya estaba analizada y ahora se lee más, su análisis se aparta a
    analisis/_reemplazados y sale de publicados.json, para que el analista la haga de nuevo con todo el texto."""
    cuenta = {"carpetas": 0, "mejoradas": 0, "a_reanalizar": 0}
    for equipo in EQUIPOS:
        for codigo, carpeta in carpetas.listas(equipo).items():
            texto = carpeta / "texto.txt"
            try:
                antes = len(NO_LEIDO.findall(texto.read_text(encoding="utf-8", errors="replace")))
            except OSError:
                continue
            if not antes or not carpetas.tomar(carpetas.analisis_tomadas, codigo, "reextraer"):
                continue
            try:
                ruta = carpeta / "resultado.json"
                extraccion = extraer_carpeta(carpeta, cfg.get("pdftotext", "pdftotext"), cfg.get("ocrmypdf", "ocrmypdf"))
                escribir_json(ruta, {**leer_json(ruta, {}), "extraccion": extraccion})
                despues = len(NO_LEIDO.findall(texto.read_text(encoding="utf-8", errors="replace")))
                cuenta["carpetas"] += 1
                if despues < antes:
                    cuenta["mejoradas"] += 1
                    analisis = carpetas.analisis(equipo, codigo)
                    clave = f"{equipo}/{codigo}"
                    with bloqueo(carpetas.publicados):
                        pub = leer_json(carpetas.publicados, {})
                        rehacer = analisis.exists() and pub.get(clave, {}).get("estado", "por_revisar") in (
                            "por_revisar", "devuelto")
                        if rehacer:
                            apartado = carpetas.raiz / "analisis" / "_reemplazados" / equipo / analisis.name
                            apartado.parent.mkdir(parents=True, exist_ok=True)
                            mover_con_reintentos(analisis, apartado)
                            pub.pop(clave, None)
                            escribir_json(carpetas.publicados, pub)
                            cuenta["a_reanalizar"] += 1
                avisar(f"{equipo}/{codigo}: no leídos {antes} -> {despues}"
                       + (" (se vuelve a analizar)" if despues < antes and rehacer else ""))
            finally:
                carpetas.liberar(carpetas.analisis_tomadas, codigo)
    carpetas.anotar("reextraer", f"anexos releídos: {cuenta}")
    return cuenta


def pendientes_descarga(carpetas: Carpetas, equipos=EQUIPOS) -> int:
    """Licitaciones y Compras Ágiles del listado que nadie ha empezado a bajar."""
    total = 0
    for equipo in equipos:
        bajadas = carpetas.carpetas_de(equipo)
        tomadas = {p.name for p in carpetas.tomadas(equipo).glob("*")} if carpetas.tomadas(equipo).exists() else set()
        total += sum(1 for f in leer_json(carpetas.listado(equipo), {}).get("pendientes", [])
                     if f["codigo"] not in bajadas and f["codigo"] not in tomadas and not saltada(carpetas, f["codigo"]))
    return total


def espera_por_descargas(carpetas: Carpetas, cfg: dict, momento=None, equipos=EQUIPOS) -> int | None:
    """Cuántas descargas faltan si los analistas (y el director) deben seguir esperando; None si pueden trabajar.
    Desde `analistas_libres_desde` ya no esperan la cola (trabajan en paralelo con las descargas)."""
    if not cfg.get("analistas_esperan_descargas"):
        return None
    libres = cfg.get("analistas_libres_desde")
    if libres:
        from datetime import datetime
        try:
            if (momento or ahora()) >= datetime.fromisoformat(str(libres)):
                return None
        except ValueError:
            pass
    if cierre.descargadores_de(cfg, EQUIPOS) and cierre.descargas_terminadas(carpetas, cfg):
        return None                                  # 04-12: nadie más va a bajar (lo que llegue después espera)
    # 05-12 (usuaria): cada analista espera solo las descargas de sus equipos (Sonnet: licitaciones).
    pendientes = pendientes_descarga(carpetas, equipos)
    return pendientes if pendientes > cfg.get("analistas_esperan_hasta", 5) else None


def analista_termino(carpetas: Carpetas, cfg: dict, n: int | str) -> str | None:
    """Motivo para que el analista termine, o None. El jr, cuando sus equipos ya se bajaron; Sonnet, además,
    cuando el director terminó (si no, podría devolverle análisis para corregir)."""
    if not cfg.get("desactivar_al_terminar"):
        return None
    _, equipos = perfil_analista(cfg, n)
    extra, _ = devueltos_de_analista(cfg, n)
    todos = tuple(dict.fromkeys(equipos + extra))
    if not cierre.descargas_terminadas(carpetas, cfg, todos) or any(cierre.bajando(carpetas, e) for e in todos):
        return None
    if any(candidatas(carpetas)[e] for e in todos):
        return None
    if not es_jr(n) and cfg.get("director_activo", True) and "director" not in cierre.terminados(carpetas):
        return None
    return "todo lo bajado está analizado" + ("" if es_jr(n) else " y el director terminó")


def barrer_prefiltro(carpetas: Carpetas, cfg: dict, quien: str = "prefiltro") -> int:
    """Descarta sin Claude las carpetas listas que no pasan `bases.prefiltro` (ver prefiltro.py)."""
    reglas = cfg.get("prefiltro") or {}
    if not reglas.get("activo"):
        return 0
    catalogo = leer_json(carpetas.catalogo, {})
    publicados = leer_json(carpetas.publicados, {})
    n = 0
    for equipo, codigos in candidatas(carpetas).items():
        for codigo in codigos:
            if publicados.get(f"{equipo}/{codigo}", {}).get("estado") == "devuelto":
                continue
            datos = catalogo.get(codigo, {"codigo": codigo})
            razon = prefiltro.motivo(datos, equipo, reglas)
            if razon and carpetas.tomar(carpetas.analisis_tomadas, codigo, quien):
                try:
                    prefiltro.descartar(carpetas, equipo, codigo, datos, razon)
                    n += 1
                finally:
                    carpetas.liberar(carpetas.analisis_tomadas, codigo)
    if n:
        carpetas.anotar(quien, f"{n} descartadas sin Claude por el prefiltro")
    return n


BLOQUE_LOTE = re.compile(r"<<<ANALISIS[ \t]+([\w-]+)[ \t]*\n(.*?)(?:\n[ \t]*ANALISIS>>>|(?=\n<<<ANALISIS)|\Z)", re.S)


def apto_para_lote(carpetas: Carpetas, cfg: dict, equipo: str, codigo: str) -> str | None:
    """Texto de la Compra Ágil si cabe en un lote (corta, sin escaneados ni nota del director); si no, None."""
    lote = cfg.get("analisis_en_lote") or {}
    if equipo not in lote.get("equipos", []):
        return None
    if leer_json(carpetas.publicados, {}).get(f"{equipo}/{codigo}", {}).get("estado") == "devuelto":
        return None
    carpeta = carpetas.listas(equipo).get(codigo)
    if not carpeta:
        return None
    if leer_json(carpeta / "resultado.json", {}).get("extraccion", {}).get("escaneados"):
        return None
    try:
        texto = ordenar_secciones((carpeta / "texto.txt").read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return None
    if len(texto.strip()) < cfg.get("min_caracteres_analisis", 10):
        return None
    return texto if len(texto) <= lote.get("max_caracteres_por_compra", 12000) else None


def analizar_lote(carpetas: Carpetas, cfg: dict, equipo: str, textos: dict[str, str], empresa: str,
                  n: int | str = 1, ejecutar=claude_cli.ejecutar) -> list[str]:
    """Varias Compras Ágiles cortas en una sola llamada (05-12): el contexto fijo de cada llamada al CLI (~16 mil
    tokens más la empresa y las instrucciones) se paga una vez por lote y no una vez por compra.
    Devuelve los códigos analizados; los que no vuelven en la respuesta quedan libres y se analizan solos."""
    quien = _nombre("analista", None, n)
    modelo, _ = perfil_analista(cfg, n)
    catalogo = leer_json(carpetas.catalogo, {})
    bloques = []
    for codigo, texto in textos.items():
        datos = catalogo.get(codigo, {"codigo": codigo})
        bloques.append(f"## Compra Ágil {codigo}\n" + "\n".join(
            f"- {k}: {v}" for k, v in datos.items() if v not in (None, "")) +
            f'\n\n<bases codigo="{codigo}">\n{texto}\n</bases>')
    prompt = claude_cli.plantilla("analista_lote", cantidad=len(textos), empresa=empresa,
                                  bloques="\n\n".join(bloques))
    hechos: list[str] = []
    try:
        salida = ejecutar(cfg.get("claude_cli", "claude"), prompt, modelo,
                          timeout_s=cfg.get("timeout_analista_s", 840))
        respuestas = {}
        for m in BLOQUE_LOTE.finditer(salida):
            analisis = extraer_analisis("<<<ANALISIS\n" + m.group(2) + "\nANALISIS>>>")
            if analisis and m.group(1) in textos and m.group(1) in analisis.splitlines()[0]:
                respuestas[m.group(1)] = analisis
        for codigo, analisis in respuestas.items():
            destino = carpetas.analisis(equipo, codigo)
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(analisis.strip() + "\n", encoding="utf-8")
            hechos.append(codigo)
        if hechos:
            with bloqueo(carpetas.publicados):
                pub = leer_json(carpetas.publicados, {})
                for codigo in hechos:
                    pub[f"{equipo}/{codigo}"] = {"estado": "por_revisar", "analista": quien, "modelo": modelo,
                                                 "fecha": ahora().isoformat(), "nota": "", "lote": len(textos)}
                escribir_json(carpetas.publicados, pub)
        faltan = [c for c in textos if c not in hechos]
        carpetas.anotar(quien, f"lote de {len(textos)}: {len(hechos)} análisis listos"
                        + (f"; sin respuesta {', '.join(faltan)} (se analizan solos)" if faltan else ""),
                        "AVISO" if faltan else "INFO")
        if faltan:
            fallido = carpetas.raiz / "analisis" / "_fallidos" / f"lote-{ahora():%Y%m%d-%H%M%S}.txt"
            fallido.parent.mkdir(parents=True, exist_ok=True)
            fallido.write_text(salida, encoding="utf-8")
            # Que no vuelvan a un lote: a la segunda van solos (con anotar_fallo cuentan como un intento).
            for codigo in faltan:
                anotar_fallo(carpetas, f"lote/{codigo}")
    except claude_cli.ErrorLimite:
        raise
    except (OSError, claude_cli.ErrorClaude) as e:
        carpetas.anotar(quien, f"lote de {len(textos)}: no se pudo analizar — {e}"[:400], "ERROR")
    finally:
        for codigo in textos:
            carpetas.liberar(carpetas.analisis_tomadas, codigo)
    return hechos


def armar_lote(carpetas: Carpetas, cfg: dict, quien: str, equipo: str, primero: str,
               equipos: tuple[str, ...]) -> dict[str, str]:
    """Junta hasta `analisis_en_lote.tamano` Compras Ágiles aptas partiendo por `primero` (ya tomada).
    Las que toma y no sirven para lote se liberan para que vayan solas."""
    lote = cfg.get("analisis_en_lote") or {}
    tamano = lote.get("tamano", 1)
    fallos = leer_json(_ruta_fallos(carpetas), {})
    apto = lambda c: None if fallos.get(f"lote/{c}") else apto_para_lote(carpetas, cfg, equipo, c)
    texto = apto(primero)
    if tamano < 2 or texto is None:
        return {}
    textos = {primero: texto}
    total = len(texto)
    tope_total = lote.get("max_caracteres_lote", 40000)
    for codigo in candidatas(carpetas).get(equipo, []):
        if len(textos) >= tamano:
            break
        if codigo in textos:
            continue
        t = apto(codigo)
        if t is None or total + len(t) > tope_total:
            continue
        if carpetas.tomar(carpetas.analisis_tomadas, codigo, quien):
            textos[codigo] = t
            total += len(t)
    return textos if len(textos) > 1 else {}


def bucle_analista(carpetas: Carpetas, cfg: dict, n: int | str, raiz_repo: Path, retraso_min: float = 0,
                   vueltas: int | None = None, ejecutar=claude_cli.ejecutar, dormir=time.sleep,
                   desactivar=cierre.desactivar_windows) -> str | None:
    quien = _nombre("analista", None, n)
    _, equipos = perfil_analista(cfg, n)
    empresa = (raiz_repo / ".claude" / "EMPRESA.md").read_text(encoding="utf-8")
    ejemplo = (raiz_repo / "bot" / "ejemplo_1072229-51-L126.md").read_text(encoding="utf-8")
    carpetas.anotar(quien, f"inicio (parte en {retraso_min} min)")
    # La espera inicial es para que los descargadores alcancen a llenar carpetas: si ya hay, se parte de inmediato.
    if retraso_min and not any(candidatas(carpetas).values()):
        carpetas.latir(quien, f"esperando {retraso_min} min a que haya carpetas", avance=False)
        dormir(retraso_min * 60)
    ultimo = None
    hechas = 0
    while vueltas is None or hechas < vueltas:
        hechas += 1
        # Tomas de analistas caídos: el análisis toma minutos, no horas.
        for toma in list(carpetas.analisis_tomadas.glob("*")):
            if carpetas.edad_toma_min(toma) >= cfg.get("toma_vencida_min", 60):
                toma.unlink(missing_ok=True)
        # Prioridad a las descargas (pedido de la usuaria, 03-12): mientras la cola de descargas sea grande, el
        # analista no gasta Sonnet; arranca cuando Haiku la termina (o baja de `analistas_esperan_hasta`).
        # 04-12 18:20 (usuaria): el jr Haiku puede partir sin esperar (`analista_jr.sin_espera`).
        sin_espera = es_jr(n) and (cfg.get("analista_jr") or {}).get("sin_espera")
        pendientes = None if sin_espera else espera_por_descargas(carpetas, cfg, equipos=equipos)
        if pendientes is not None:
            carpetas.latir(quien, f"sin trabajo: espera que terminen las descargas ({pendientes} pendientes)",
                           avance=False)
            dormir(cfg.get("espera_sin_trabajo_min", 5) * 60)
            continue
        barrer_prefiltro(carpetas, cfg)                 # sin Claude: lo que no se puede ganar no se analiza
        extra, sin_dev = devueltos_de_analista(cfg, n)
        elegida = siguiente_analisis(carpetas, quien, ultimo, equipos, extra, sin_dev)
        if not elegida:
            motivo = analista_termino(carpetas, cfg, n)
            if motivo:
                cierre.terminar(carpetas, quien, motivo, desactivar)
                return "terminado"
            carpetas.latir(quien, "sin carpetas por analizar", avance=False)
            dormir(cfg.get("espera_sin_trabajo_min", 5) * 60)
            continue
        ultimo, codigo = elegida
        lote = armar_lote(carpetas, cfg, quien, ultimo, codigo, equipos)
        try:
            if lote:
                carpetas.latir(quien, f"analizando lote de {len(lote)} ({codigo}…)")
                ok = bool(analizar_lote(carpetas, cfg, ultimo, lote, empresa, n, ejecutar))
                codigo = f"lote de {len(lote)}"
            else:
                carpetas.latir(quien, f"analizando {codigo}")
                ok = analizar_una(carpetas, cfg, ultimo, codigo, empresa, ejemplo, n, ejecutar)
        except claude_cli.ErrorLimite as e:
            esperar_creditos(carpetas, cfg, quien, dormir, str(e))
            continue
        carpetas.latir(quien, f"{codigo}: {'listo' if ok else 'error'}")
        escribir_estado(carpetas)
        if not ok:
            dormir(60)
