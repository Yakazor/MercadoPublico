"""INVESTIGACIÓN (no es un bot): ¿se pueden obtener solos los adjuntos (bases y anexos) de una licitación?

Resultados en bot/README.md. Uso (en GitHub Actions, que tiene salida a mercadopublico.cl):
    python bot/sondeo_bases.py --salida bases_prueba 5574-15-LP26 1058900-100-COT26

Para cada licitación guarda el HTML de la ficha y de la página de adjuntos, intenta descargar cada
archivo (la página es ASP.NET: cada archivo se pide con un POST que reenvía su __VIEWSTATE) y deja
un resumen en resumen.json. Para las Compras Ágiles revisa qué campos de adjuntos trae la API v2.
"""
import argparse
import html
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from radar.config import obtener_ticket

FICHA = "https://www.mercadopublico.cl/Procurement/Modules/RFB/DetailsAcquisition.aspx?idlicitacion={}"
ADJUNTOS = re.compile(r"(?:/Procurement/Modules/Attachment/)?ViewAttachment\.aspx\?enc=[^'\"\s<>]+", re.I)
OCULTOS = re.compile(r'<input[^>]+type="hidden"[^>]*>', re.I)
IMAGENES = re.compile(r'<input[^>]+type="image"[^>]*>', re.I)
ATRIBUTO = r'{}="([^"]*)"'
NAVEGADOR = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
                           "Chrome/124.0 Safari/537.36", "Accept-Language": "es-CL,es;q=0.9"}


def _attr(etiqueta: str, nombre: str) -> str | None:
    m = re.search(ATRIBUTO.format(nombre), etiqueta, re.I)
    return html.unescape(m.group(1)) if m else None


def _nombre_archivo(resp: requests.Response, defecto: str) -> str:
    cd = resp.headers.get("Content-Disposition", "")
    m = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";]+)', cd, re.I)
    nombre = m.group(1) if m else defecto
    return re.sub(r"[^\w.\- ]", "_", nombre)[:120]


def licitacion(codigo: str, carpeta: Path, s: requests.Session, max_archivos: int) -> dict:
    r = {"codigo": codigo, "tipo": "licitacion"}
    ficha = s.get(FICHA.format(codigo), timeout=60)
    r["ficha_status"] = ficha.status_code
    (carpeta / "ficha.html").write_text(ficha.text, encoding="utf-8")
    m = ADJUNTOS.search(html.unescape(ficha.text))
    if not m:
        r["error"] = "no se encontró el link a los adjuntos en la ficha"
        return r
    url = urljoin("https://www.mercadopublico.cl/Procurement/Modules/Attachment/", m.group(0).split("/")[-1])
    r["adjuntos_url"] = url
    pagina = s.get(url, timeout=60)
    r["adjuntos_status"] = pagina.status_code
    (carpeta / "adjuntos.html").write_text(pagina.text, encoding="utf-8")
    ocultos = {_attr(t, "name"): _attr(t, "value") or "" for t in OCULTOS.findall(pagina.text) if _attr(t, "name")}
    botones = [_attr(t, "name") for t in IMAGENES.findall(pagina.text) if _attr(t, "name")]
    r["botones"] = botones
    # Diagnóstico de la estructura de la página (prueba)
    r["inputs"] = [(_attr(t, "type"), _attr(t, "name"), (_attr(t, "value") or "")[:30])
                   for t in re.findall(r"<input[^>]*>", pagina.text, re.I) if _attr(t, "type") != "hidden"][:25]
    r["postbacks"] = sorted(set(re.findall(r"__doPostBack\(&#39;([^&]+)&#39;|__doPostBack\('([^']+)'", pagina.text)))[:15]
    r["links"] = [h for h in re.findall(r'href="([^"]+)"', pagina.text) if "javascript" in h or "Download" in h
                  or "Attachment" in h][:15]
    r["filas"] = len(re.findall(r"<tr", pagina.text, re.I))
    # La lista se carga por AJAX: el código que la pide y las dos páginas internas.
    r["js_ajax"] = [re.sub(r"\s+", " ", pagina.text[max(0, m.start() - 700):m.end() + 900])
                    for m in re.finditer(r"ajax=1", pagina.text)][:2]
    enc = url.split("enc=", 1)[1]
    lc = s.get(f"https://www.mercadopublico.cl/Procurement/Modules/Attachment/ViewAttachmentLC.aspx?enc={enc}", timeout=60)
    (carpeta / "adjuntos_lc.html").write_text(lc.text, encoding="utf-8")
    r["lc"] = [lc.status_code, lc.headers.get("Content-Type", ""), len(lc.text)]
    r["lc_inputs"] = [(_attr(t, "type"), _attr(t, "name"), (_attr(t, "value") or "")[:30])
                      for t in re.findall(r"<input[^>]*>", lc.text, re.I) if _attr(t, "type") != "hidden"][:25]
    r["lc_texto"] = re.sub(r"\s+", " ", re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", lc.text,
                                              flags=re.S | re.I))[:2500]
    cuerpo = pagina.text[pagina.text.lower().find("<body"):]
    r["largo_cuerpo"] = len(cuerpo)
    r["iframes"] = re.findall(r'<iframe[^>]+src="([^"]+)"', cuerpo, re.I)[:5]
    r["urls_js"] = sorted(set(re.findall(r'["\']([^"\']*(?:\.asmx|\.ashx|/api/|Download|Archivo|adjunto|attachment)[^"\']*)["\']',
                                         pagina.text, re.I)))[:20]
    texto = re.sub(r"<script.*?</script>|<style.*?</style>", " ", cuerpo, flags=re.S | re.I)
    r["muestra"] = re.sub(r"\s+", " ", texto)[:3000]
    r["archivos"] = []
    for nombre in botones[:max_archivos]:
        time.sleep(1.5)
        datos = dict(ocultos, **{f"{nombre}.x": "8", f"{nombre}.y": "8"})
        resp = s.post(url, data=datos, timeout=120)
        tipo = resp.headers.get("Content-Type", "")
        info = {"boton": nombre, "status": resp.status_code, "content_type": tipo, "bytes": len(resp.content)}
        if resp.ok and "html" not in tipo.lower():
            archivo = _nombre_archivo(resp, f"{nombre.replace('$', '_')}.bin")
            (carpeta / archivo).write_bytes(resp.content)
            info["archivo"] = archivo
        r["archivos"].append(info)
    return r


def ocds(codigo: str, carpeta: Path, s: requests.Session) -> dict:
    """API de datos abiertos (OCDS) de ChileCompra: ¿trae los documentos de la licitación y se pueden bajar?"""
    r = {"codigo": codigo, "tipo": "ocds"}
    resp = s.get(f"https://api.mercadopublico.cl/APISOCDS/OCDS/tender/{codigo}", timeout=90)
    r["status"] = [resp.status_code, resp.headers.get("Content-Type", ""), len(resp.content)]
    (carpeta / "ocds.json").write_text(resp.text, encoding="utf-8")
    try:
        datos = resp.json()
    except ValueError:
        r["texto"] = resp.text[:500]
        return r
    r["claves_release"] = sorted({k for rel in datos.get("releases") or [] for k in rel})
    r["claves_tender"] = sorted({k for rel in datos.get("releases") or [] for k in (rel.get("tender") or {})})
    r["fechas"] = [(rel.get("date"), rel.get("tag")) for rel in datos.get("releases") or []][:5]
    docs = [d for rel in datos.get("releases") or [] for sec in ("tender", "awards", "contracts")
            for parte in ((rel.get(sec) or []) if isinstance(rel.get(sec), list) else [rel.get(sec) or {}])
            for d in (parte.get("documents") or [])]
    r["n_documentos"] = len(docs)
    r["documentos"] = [{k: d.get(k) for k in ("id", "documentType", "title", "url", "format", "datePublished")}
                       for d in docs[:8]]
    r["descargas"] = []
    for d in docs[:2]:
        if not d.get("url"):
            continue
        time.sleep(2)
        dl = s.get(d["url"], timeout=120, allow_redirects=True)
        tipo = dl.headers.get("Content-Type", "")
        info = {"url": d["url"][:200], "final": dl.url[:200], "status": dl.status_code, "content_type": tipo,
                "bytes": len(dl.content), "recaptcha": "recaptcha" in dl.text[:20000].lower() if "html" in tipo else False}
        if dl.ok and "html" not in tipo.lower():
            nombre = _nombre_archivo(dl, (d.get("title") or str(d.get("id")) or "documento"))
            (carpeta / nombre).write_bytes(dl.content)
            info["archivo"] = nombre
            info["inicio"] = dl.content[:8].hex()
        r["descargas"].append(info)
    return r


def compra_agil(codigo: str, carpeta: Path, s: requests.Session) -> dict:
    r = {"codigo": codigo, "tipo": "compra_agil"}
    resp = s.get(f"https://api2.mercadopublico.cl/v2/compra-agil/{codigo}",
                 headers={"ticket": obtener_ticket("MP_TICKET_COMPRA_AGIL")}, timeout=90)
    r["api_status"] = resp.status_code
    try:
        payload = resp.json().get("payload") or {}
    except ValueError:
        payload = {}
    (carpeta / "detalle_api.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    r["claves"] = sorted(payload) if isinstance(payload, dict) else []
    texto = json.dumps(payload, ensure_ascii=False)
    r["menciona_adjuntos"] = sorted(set(re.findall(r'"(\w*(?:adjunt|archiv|document|anexo|url)\w*)"', texto, re.I)))
    r["documentos"] = (payload.get("documentos") if isinstance(payload, dict) else None)
    # ¿Hay un recurso de la API para bajar un documento? Solo GET, una vez por ruta candidata.
    r["descarga_api"] = {}
    for doc in (r["documentos"] or [])[:1]:
        for ruta in (f"/v2/compra-agil/{codigo}/documentos/{doc['id']}", f"/v2/compra-agil/documentos/{doc['id']}",
                     f"/v2/compra-agil/{codigo}/documento/{doc['id']}", f"/v2/documentos/{doc['id']}"):
            time.sleep(4)
            d = s.get("https://api2.mercadopublico.cl" + ruta, headers={"ticket": obtener_ticket("MP_TICKET_COMPRA_AGIL")},
                      timeout=90)
            r["descarga_api"][ruta] = [d.status_code, d.headers.get("Content-Type", ""), len(d.content),
                                       d.text[:200] if "json" in d.headers.get("Content-Type", "") else ""]
            if d.ok and "pdf" in d.headers.get("Content-Type", "").lower():
                (carpeta / doc["nombre"].replace("/", "_")).write_bytes(d.content)
                break
    ficha = s.get(f"https://buscador.mercadopublico.cl/ficha?code={codigo}", timeout=60)
    r["ficha_status"] = ficha.status_code
    (carpeta / "ficha.html").write_text(ficha.text, encoding="utf-8")
    r["ficha_scripts"] = re.findall(r'<script[^>]+src="([^"]+)"', ficha.text)[:10]
    return r


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("codigos", nargs="+")
    p.add_argument("--salida", default="bases_prueba")
    p.add_argument("--max-archivos", type=int, default=8)
    args = p.parse_args()
    salida = Path(args.salida)
    resumen = []
    for codigo in args.codigos:
        carpeta = salida / codigo
        carpeta.mkdir(parents=True, exist_ok=True)
        s = requests.Session()
        s.headers.update(NAVEGADOR)
        try:
            # Las licitaciones se prueban solo por OCDS: la página de anexos exige reCAPTCHA (no se elude).
            r = compra_agil(codigo, carpeta, s) if codigo.upper().endswith(("COT26", "COT25", "COT27")) \
                else ocds(codigo, carpeta, s)
        except requests.RequestException as e:
            r = {"codigo": codigo, "error": f"{type(e).__name__}: {e}"}
        resumen.append(r)
        print(json.dumps(r, ensure_ascii=False))
        time.sleep(2)
    (salida / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
