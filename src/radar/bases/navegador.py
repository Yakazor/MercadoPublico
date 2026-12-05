"""Descargador sin IA: Python maneja Chrome con Playwright y hace los mismos pasos que hacía Haiku con
Claude en Chrome (bot/agentes/descargador_*.md). No gasta créditos de Claude.

Reglas que se mantienen (de la usuaria y de la investigación del 02-12):
- No se resuelve, elude ni inspecciona ningún captcha. Si aparece uno al pulsar «Ver», se detiene (`captcha`).
- El captcha de imagen de «Descargar seleccionados» no se toca: se pulsa «Ver» fila por fila.
- No se ocultan las marcas de automatización del navegador (nada de «stealth»): si Mercado Público pide
  captcha o bloquea, el bot se detiene igual que antes.
- Pausas al azar entre archivos (`pausa_archivos_s`) y entre licitaciones (las pone `trabajadores`).

`descargar(...)` devuelve el mismo texto que devolvía Claude (ficha entre <<<FICHA … FICHA>>> y una línea
`RESULTADO: {...}`), así `trabajadores.descargar_una` sigue igual.
"""
from __future__ import annotations

import json
import os
import random
import re
import time
from pathlib import Path

from .claude_cli import ErrorClaude

BLOQUEO = re.compile(r"acceso denegado|access denied|server (is )?overloaded|demasiadas solicitudes|"
                     r"too many requests|service unavailable", re.I)
ESTADOS_BLOQUEO = {403, 429, 503}
CAPTCHA_TEXTO = re.compile(r"no soy un robot|i'?m not a robot", re.I)
# Captcha *visible* (casilla o desafío). El reCAPTCHA invisible que la página carga sola no cuenta.
JS_CAPTCHA_VISIBLE = ("() => [...document.querySelectorAll('iframe')].some(f => "
                      "/recaptcha|hcaptcha/.test(f.src) && !/size=invisible/.test(f.src) && "
                      "f.offsetWidth > 30 && f.offsetHeight > 30 && getComputedStyle(f).visibility !== 'hidden')")

# Mismo JavaScript que usaba el descargador de licitaciones: la URL de «Ver adjuntos» (abre en ventana emergente).
JS_URL_ADJUNTOS = ("() => { const m=(document.querySelector('#imgAdjuntos')?.getAttribute('onclick')||'')"
                   ".match(/open\\('([^']+)'/); return m ? new URL(m[1], location.href).href : null }")
JS_ENLACES_CA = ("() => [...document.querySelectorAll('a')].map((a,i)=>[i,a.textContent.trim()])"
                 ".filter(([i,t])=>/\\.(pdf|docx?|xlsx?|zip|rar|7z|jpe?g|png|odt|ods|rtf|txt)\\s*$/i.test(t))")

# Datos de contacto que no se guardan en la ficha (el repo es público; el análisis sale de este texto).
CORREO = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
TELEFONO = re.compile(r"(?<!\d)(\+?56\s?)?(\(?\d{1,2}\)?[\s-]?)?\d{4}[\s-]?\d{4}(?!\d)")
RUT = re.compile(r"\b\d{1,2}\.?\d{3}\.?\d{3}-[\dkK]\b")


class Captcha(Exception):
    pass


class Bloqueo(Exception):
    pass


def limpiar_ficha(texto: str, tope: int = 6000) -> str:
    texto = RUT.sub("[RUT]", CORREO.sub("[correo]", texto))
    texto = TELEFONO.sub("[teléfono]", texto)
    texto = re.sub(r"[ \t]+", " ", texto)
    texto = re.sub(r"\n\s*\n+", "\n", texto).strip()
    return texto[:tope]


def salida(resultado: dict, ficha: str | None = None) -> str:
    partes = []
    if ficha:
        partes.append(f"<<<FICHA\n{ficha}\nFICHA>>>")
    partes.append("RESULTADO: " + json.dumps(resultado, ensure_ascii=False))
    return "\n".join(partes) + "\n"


def nombre_libre(carpeta: Path, nombre: str) -> Path:
    """`nombre` en `carpeta` sin pisar otro archivo (anexo.pdf, anexo (1).pdf…)."""
    nombre = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", nombre).strip() or "anexo"
    ruta = carpeta / nombre
    base, ext = os.path.splitext(nombre)
    n = 1
    while ruta.exists():
        ruta = carpeta / f"{base} ({n}){ext}"
        n += 1
    return ruta


class Descargas:
    """Junta las descargas de todas las pestañas del contexto (un «Ver» puede abrir otra ventana)."""

    def __init__(self, contexto, carpeta: Path):
        self.carpeta = carpeta
        self.guardados: list[str] = []
        self.fallidos: list[str] = []
        self.pendientes: list = []
        self._vistas: set[int] = set()
        for pagina in contexto.pages:
            self.escuchar(pagina)
        contexto.on("page", self.escuchar)

    def escuchar(self, pagina) -> None:
        if id(pagina) not in self._vistas:
            self._vistas.add(id(pagina))
            pagina.on("download", self._guardar)

    def _guardar(self, descarga) -> None:
        # En el evento solo se anota: guardar (save_as) espera a Playwright y se hace desde el flujo principal.
        self.pendientes.append(descarga)

    def guardar(self) -> None:
        while self.pendientes:
            descarga = self.pendientes.pop(0)
            destino = nombre_libre(self.carpeta, descarga.suggested_filename)
            try:
                descarga.save_as(destino)
                self.guardados.append(destino.name)
            except Exception as e:  # noqa: BLE001 — la descarga falló en Chrome; se anota y se sigue
                self.fallidos.append(f"{descarga.suggested_filename}: {e}"[:200])

    def total(self) -> int:
        return len(self.guardados) + len(self.fallidos) + len(self.pendientes)


def _revisar(pagina, respuesta=None) -> None:
    """Captcha o bloqueo en la página actual: se detiene (nunca se intenta pasar)."""
    if respuesta is not None and respuesta.status in ESTADOS_BLOQUEO:
        raise Bloqueo(f"HTTP {respuesta.status} en {respuesta.url[:120]}")
    try:
        texto = pagina.inner_text("body", timeout=5000)
        visible = pagina.evaluate(JS_CAPTCHA_VISIBLE)
    except Exception:  # noqa: BLE001 — página navegando: se revisa en la próxima
        return
    if CAPTCHA_TEXTO.search(texto) or visible:
        raise Captcha()
    if BLOQUEO.search(texto[:1500]):
        raise Bloqueo(texto[:200].replace("\n", " "))


def _esperar_descarga(pagina, descargas: Descargas, antes: int, tope_s: float) -> bool:
    fin = time.monotonic() + tope_s
    while time.monotonic() < fin:
        if descargas.total() > antes:
            descargas.guardar()
            return True
        pagina.wait_for_timeout(250)
    return False


def _pausa(pagina, pausa: tuple[float, float]) -> None:
    pagina.wait_for_timeout(random.uniform(*pausa) * 1000)


def bajar_licitacion(pagina, url: str, descargas: Descargas, pausa: tuple[float, float],
                     espera_archivo_s: float = 60) -> dict:
    _revisar(pagina, pagina.goto(url, wait_until="domcontentloaded"))
    adjuntos = pagina.evaluate(JS_URL_ADJUNTOS)
    if not adjuntos:
        return {"estado": "sin_adjuntos", "archivos": 0, "nota": ""}
    respuesta = pagina.goto(adjuntos, wait_until="domcontentloaded")
    pagina.wait_for_load_state("networkidle", timeout=30000)
    _revisar(pagina, respuesta)
    clics, vistas = 0, {"1"}
    sin_llegar = 0
    while True:
        botones = pagina.locator('input[title="Ver Anexo"]')
        for i in range(botones.count()):
            antes = descargas.total()
            pagina.locator('input[title="Ver Anexo"]').nth(i).click()
            clics += 1
            if not _esperar_descarga(pagina, descargas, antes, espera_archivo_s):
                sin_llegar += 1
            _revisar(pagina)
            _pausa(pagina, pausa)
        # Más páginas de anexos (enlaces «Page$N» del GridView): se recorren una vez cada una.
        siguiente = None
        for enlace in pagina.locator('a[href*="Page$"]').all():
            numero = (enlace.inner_text() or "").strip()
            if numero.isdigit() and numero not in vistas:
                siguiente = (numero, enlace)
                break
        if not siguiente:
            break
        vistas.add(siguiente[0])
        antes = pagina.inner_text("body")
        siguiente[1].click()                            # postback (página completa o UpdatePanel)
        for _ in range(60):
            pagina.wait_for_timeout(500)
            try:
                if pagina.inner_text("body") != antes:
                    break
            except Exception:  # noqa: BLE001 — navegando
                continue
        pagina.wait_for_load_state("networkidle", timeout=30000)
        _revisar(pagina)
    descargas.guardar()
    nota = f"{sin_llegar} «Ver» sin archivo" if sin_llegar else ""
    if descargas.fallidos:
        nota = (nota + "; " if nota else "") + "fallidas: " + " | ".join(descargas.fallidos)[:300]
    return {"estado": "ok", "archivos": clics, "nota": nota}


def bajar_compra_agil(pagina, url: str, descargas: Descargas, pausa: tuple[float, float],
                      espera_archivo_s: float = 60) -> tuple[dict, str | None]:
    def leer() -> str:
        texto = ""
        for _ in range(30):
            texto = pagina.inner_text("body")
            if re.search(r"Detalle Compra Ágil[\s\S]{300,}", texto) and "Nombre" in texto:
                break
            _revisar(pagina)
            pagina.wait_for_timeout(1000)
        return texto

    _revisar(pagina, pagina.goto(url, wait_until="domcontentloaded"))
    texto = leer()
    if "Detalle Compra Ágil" not in texto:
        pagina.reload(wait_until="domcontentloaded")
        texto = leer()
        if "Detalle Compra Ágil" not in texto:
            _revisar(pagina)
            return {"estado": "no_disponible", "archivos": 0, "nota": "ficha vacía tras recargar"}, None
    _revisar(pagina)
    ficha = limpiar_ficha(texto[texto.index("Detalle Compra Ágil"):])
    enlaces = pagina.evaluate(JS_ENLACES_CA)
    clics, sin_llegar = 0, 0
    for indice, _nombre in enlaces:
        antes = descargas.total()
        pagina.locator("a").nth(indice).click()
        clics += 1
        if not _esperar_descarga(pagina, descargas, antes, espera_archivo_s):
            sin_llegar += 1
        _revisar(pagina)
        _pausa(pagina, pausa)
    descargas.guardar()
    nota = f"{sin_llegar} adjuntos sin archivo" if sin_llegar else ""
    return {"estado": "ok" if clics else "sin_adjuntos", "archivos": clics, "nota": nota}, ficha


def perfil_de(cfg: dict, equipo: str, n: int) -> Path:
    """Perfil de Chrome propio de cada descargador (fuera de OneDrive: Chrome escribe mucho ahí)."""
    base = Path(os.path.expanduser(cfg.get("perfiles_navegador", "~/.radar_bot/chrome")))
    return base / f"{equipo}-{n}"


def descargar(cfg: dict, tipo: str, url: str, carpeta: Path, pausa: tuple[float, float], perfil: Path,
              playwright_factory=None) -> str:
    """Abre Chrome con `perfil`, baja la licitación o Compra Ágil (`tipo` = equipo de la fila) a `carpeta` y lo
    cierra. Una ventana por licitación: si Chrome se cae, la siguiente parte limpia."""
    if playwright_factory is None:
        try:
            from playwright.sync_api import sync_playwright as playwright_factory
        except ImportError as e:
            raise ErrorClaude("Falta Playwright: pip install playwright (ver bot/OPERACION.md)") from e
    carpeta.mkdir(parents=True, exist_ok=True)
    perfil.mkdir(parents=True, exist_ok=True)
    opciones = {"headless": not cfg.get("navegador_visible", True), "accept_downloads": True,
                "viewport": {"width": 1280, "height": 900}, "locale": "es-CL",
                "chromium_sandbox": True}     # sin esto Playwright abre Chrome con --no-sandbox (inseguro)
    if cfg.get("navegador_canal"):
        opciones["channel"] = cfg["navegador_canal"]          # «chrome»: el Chrome instalado en el PC
    if cfg.get("navegador_ruta"):
        opciones["executable_path"] = os.path.expanduser(cfg["navegador_ruta"])
    espera = cfg.get("espera_archivo_s", 60)
    with playwright_factory() as pw:
        contexto = pw.chromium.launch_persistent_context(str(perfil), **opciones)
        contexto.set_default_timeout(cfg.get("timeout_pagina_s", 60) * 1000)
        try:
            descargas = Descargas(contexto, carpeta)
            pagina = contexto.pages[0] if contexto.pages else contexto.new_page()
            try:
                if tipo == "compras_agiles":
                    resultado, ficha = bajar_compra_agil(pagina, url, descargas, pausa, espera)
                    return salida(resultado, ficha)
                return salida(bajar_licitacion(pagina, url, descargas, pausa, espera))
            except Captcha:
                return salida({"estado": "captcha", "archivos": descargas.total(), "nota": "captcha en la página"})
            except Bloqueo as e:
                return salida({"estado": "bloqueo", "archivos": descargas.total(), "nota": str(e)})
            except Exception as e:  # noqa: BLE001 — tiempo agotado, página que cambió: queda en el registro
                return salida({"estado": "error", "archivos": descargas.total(),
                               "nota": f"{type(e).__name__}: {str(e).splitlines()[0] if str(e) else ''}"[:300]})
        finally:
            contexto.close()
