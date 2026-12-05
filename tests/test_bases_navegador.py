"""Descargador sin IA (Playwright) contra un sitio de prueba local que imita Mercado Público.

Se salta si no hay Playwright o un Chromium que lanzar (RADAR_CHROMIUM o /opt/pw-browsers)."""
from __future__ import annotations

import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from radar.bases import claude_cli, navegador

playwright = pytest.importorskip("playwright.sync_api")

CANDIDATOS = [os.environ.get("RADAR_CHROMIUM", ""), "/opt/pw-browsers/chromium/chrome-linux64/chrome",
              "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"]
CHROMIUM = next((c for c in CANDIDATOS if c and Path(c).exists()), None)
pytestmark = pytest.mark.skipif(not CHROMIUM, reason="sin Chromium para Playwright")

FICHA_LIC = """<html><body><h1>Licitación 1-1-L126</h1>
<img id="imgAdjuntos" onclick="open('../Attachment/ViewAttachment.aspx?enc=abc','x')" src="">
</body></html>"""
FICHA_SIN = "<html><body><h1>Licitación sin anexos</h1></body></html>"


def anexos(pagina: int) -> str:
    filas = {1: ["bases.pdf", "anexo 1.docx"], 2: ["eett.pdf"]}[pagina]
    botones = "".join(
        f'<tr><td>{n}</td><td><input type="image" title="Ver Anexo" '
        f'onclick="location.href=\'/archivo?n={n}\';return false;"></td></tr>' for n in filas)
    paginas = '<a href="javascript:location.href=\'/Attachment/ViewAttachmentLC.aspx?p=2\'" >2</a>' \
        if pagina == 1 else '<a href="javascript:location.href=\'/Attachment/ViewAttachmentLC.aspx?p=1\'">1</a>'
    paginas = paginas.replace("href=\"javascript:", "data-x=\"Page$\" href=\"javascript:/*Page$*/")
    return (f"<html><body><table>{botones}</table>{paginas}"
            "<p>Ingrese el texto de la imagen</p><button>Descargar seleccionados</button></body></html>")


FICHA_CA = """<html><body><div id="r"></div><script>
setTimeout(()=>{document.getElementById('r').innerHTML=`<h2>Detalle Compra Ágil</h2>
<p>Nombre: Resmas carta para oficina</p><p>Contacto: juan.perez@municipio.cl, +56 9 1234 5678, RUT 12.345.678-9</p>
<p>${'Producto resma carta 75 g x 10 unidades. '.repeat(12)}</p>
<a href="/archivo?n=TERMINOS DE REFERENCIA.pdf">TERMINOS DE REFERENCIA.pdf</a>`}, 800);
</script></body></html>"""


class Sitio(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _html(self, cuerpo: str, estado: int = 200):
        datos = cuerpo.encode("utf-8")
        self.send_response(estado)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

    def do_GET(self):  # noqa: N802
        ruta = self.path
        if ruta.startswith("/RFB/DetailsAcquisition.aspx?idlicitacion=sin"):
            return self._html(FICHA_SIN)
        if ruta.startswith("/RFB/DetailsAcquisition.aspx"):
            return self._html(FICHA_LIC)
        if ruta.startswith("/bloqueada"):
            return self._html("<html><body>Forbidden</body></html>", 403)
        if ruta.startswith("/Attachment/ViewAttachment.aspx"):
            self.send_response(302)
            self.send_header("Location", "/Attachment/ViewAttachmentLC.aspx?p=1")
            self.end_headers()
            return None
        if ruta.startswith("/Attachment/ViewAttachmentLC.aspx"):
            return self._html(anexos(2 if "p=2" in ruta else 1))
        if ruta.startswith("/ficha"):
            return self._html(FICHA_CA)
        if ruta.startswith("/archivo"):
            from urllib.parse import parse_qs, urlparse
            nombre = parse_qs(urlparse(ruta).query)["n"][0]
            datos = f"contenido de {nombre}".encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Disposition", f'attachment; filename="{nombre}"')
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)
            return None
        return self._html("no", 404)


@pytest.fixture(scope="module")
def sitio():
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), Sitio)
    hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    yield f"http://127.0.0.1:{servidor.server_address[1]}"
    servidor.shutdown()


@pytest.fixture
def cfg():
    return {"navegador_visible": False, "navegador_ruta": CHROMIUM, "espera_archivo_s": 10}


def _bajar(cfg, tipo, url, tmp_path):
    carpeta = tmp_path / "descargas"
    texto = navegador.descargar(cfg, tipo, url, carpeta, (0, 0.1), tmp_path / "perfil")
    return texto, claude_cli.bloque_json(texto, "RESULTADO"), carpeta


def test_licitacion_baja_todos_los_anexos_de_todas_las_paginas(sitio, cfg, tmp_path):
    texto, res, carpeta = _bajar(cfg, "licitaciones", f"{sitio}/RFB/DetailsAcquisition.aspx?idlicitacion=1-1-L126",
                                 tmp_path)
    assert res["estado"] == "ok", texto
    assert res["archivos"] == 3
    assert sorted(p.name for p in carpeta.iterdir()) == ["anexo 1.docx", "bases.pdf", "eett.pdf"]
    # El captcha de imagen de «Descargar seleccionados» no detiene nada ni se toca.
    assert "captcha" not in res["nota"]


def test_licitacion_sin_adjuntos(sitio, cfg, tmp_path):
    _, res, _ = _bajar(cfg, "licitaciones", f"{sitio}/RFB/DetailsAcquisition.aspx?idlicitacion=sin", tmp_path)
    assert res["estado"] == "sin_adjuntos"


def test_http_403_es_bloqueo(sitio, cfg, tmp_path):
    _, res, _ = _bajar(cfg, "licitaciones", f"{sitio}/bloqueada", tmp_path)
    assert res["estado"] == "bloqueo"
    assert "403" in res["nota"]


def test_compra_agil_trae_ficha_sin_contactos_y_adjunto(sitio, cfg, tmp_path):
    texto, res, carpeta = _bajar(cfg, "compras_agiles", f"{sitio}/ficha?code=1-1-COT26", tmp_path)
    assert res["estado"] == "ok", texto
    assert [p.name for p in carpeta.iterdir()] == ["TERMINOS DE REFERENCIA.pdf"]
    ficha = claude_cli.bloque_texto(texto, "FICHA")
    assert ficha.startswith("Detalle Compra Ágil") and "Resmas carta" in ficha
    assert "juan.perez" not in ficha and "1234 5678" not in ficha and "12.345.678-9" not in ficha


def test_nombre_libre_no_pisa(tmp_path):
    (tmp_path / "a.pdf").write_text("x")
    assert navegador.nombre_libre(tmp_path, "a.pdf").name == "a (1).pdf"
    assert navegador.nombre_libre(tmp_path, 'b:c?.pdf').name == "b_c_.pdf"


def test_salida_compatible_con_descargar_una():
    texto = navegador.salida({"estado": "ok", "archivos": 2, "nota": ""}, "ficha")
    assert claude_cli.bloque_texto(texto, "FICHA") == "ficha"
    assert json.dumps(claude_cli.bloque_json(texto, "RESULTADO")) == '{"estado": "ok", "archivos": 2, "nota": ""}'
