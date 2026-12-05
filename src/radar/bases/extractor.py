"""Extractor: pasa los anexos bajados a un solo texto.txt limpio (sin Claude, cero tokens).

- PDF con texto: `pdftotext -layout -enc UTF-8`.
- PDF escaneado: `ocrmypdf -l spa` si está instalado; si no, queda anotado para leerlo aparte.
- DOCX: XML de word/document.xml (Python estándar). XLSX: openpyxl.
- Quita párrafos repetidos (las bases repiten la misma ficha por cada línea) y el bloque de
  VISTOS / CONSIDERANDO hasta RESUELVO (texto legal fijo)."""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path
from xml.etree import ElementTree

TEXTO = "texto.txt"
FICHA = "ficha.txt"
NO_ANEXOS = {TEXTO, FICHA, "listo", "resultado.json"}
MINIMO_CARACTERES_PDF = 200   # menos que esto en todo el PDF: probablemente escaneado


def _pdf(ruta: Path, pdftotext: str) -> str:
    salida = subprocess.run(
        [pdftotext, "-layout", "-enc", "UTF-8", str(ruta), "-"],
        capture_output=True, timeout=300,
    )
    if salida.returncode != 0:
        raise RuntimeError(f"pdftotext falló ({salida.returncode})")
    return salida.stdout.decode("utf-8", errors="replace")


TESSERACT = [r"C:\Program Files\Tesseract-OCR\tesseract.exe", "tesseract"]
TESSDATA = Path.home() / ".radar_ocr" / "tessdata"     # spa.traineddata (tessdata_fast)
MAX_PAGINAS_OCR = 40


def _tesseract() -> str | None:
    return next((t for t in TESSERACT if Path(t).exists() or shutil.which(t)), None)


def _ocr_tesseract(ruta: Path, max_paginas: int = MAX_PAGINAS_OCR) -> str | None:
    """OCR sin Ghostscript (04-12): pypdfium2 pasa cada página a imagen y Tesseract (español) la lee."""
    tesseract = _tesseract()
    if not tesseract:
        return None
    try:
        import pypdfium2
    except ImportError:
        return None
    extra = ["--tessdata-dir", str(TESSDATA)] if (TESSDATA / "spa.traineddata").exists() else []
    paginas = []
    pdf = pypdfium2.PdfDocument(str(ruta))
    try:
        total = len(pdf)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            for i in range(min(total, max_paginas)):
                imagen = Path(tmp) / f"p{i}.png"
                pdf[i].render(scale=200 / 72).to_pil().save(imagen)
                # A un archivo, no a stdout: en la consola de Windows Tesseract no escribe en UTF-8 (acentos rotos).
                base = Path(tmp) / f"p{i}"
                subprocess.run([tesseract, str(imagen), str(base), "-l", "spa", *extra],
                               capture_output=True, timeout=180)
                salida = base.with_suffix(".txt")
                if salida.exists():
                    paginas.append(salida.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n"))
    finally:
        pdf.close()
    texto = "\f".join(paginas)                     # salto de página, como pdftotext
    if total > max_paginas:
        texto += f"\n\n[OCR de las primeras {max_paginas} de {total} páginas]"
    return texto


def _ocr(ruta: Path, ocrmypdf: str, pdftotext: str) -> str | None:
    if not shutil.which(ocrmypdf):
        try:
            return _ocr_tesseract(ruta)
        except Exception:  # noqa: BLE001 — un PDF raro no debe frenar la extracción
            return None
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        destino = Path(tmp) / "ocr.pdf"
        r = subprocess.run([ocrmypdf, "-l", "spa", "--skip-text", "-q", str(ruta), str(destino)],
                           capture_output=True, timeout=900)
        if r.returncode != 0 or not destino.exists():
            return None
        return _pdf(destino, pdftotext)


def _docx(ruta: Path) -> str:
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(ruta) as z:
        raiz = ElementTree.fromstring(z.read("word/document.xml"))
    parrafos = []
    for p in raiz.iter(f"{ns}p"):
        texto = "".join(t.text or "" for t in p.iter(f"{ns}t"))
        parrafos.append(texto)
    return "\n".join(parrafos)


def _xlsx(ruta: Path) -> str:
    from openpyxl import load_workbook

    libro = load_workbook(ruta, read_only=True, data_only=True)
    lineas = []
    try:
        for hoja in libro.worksheets:
            lineas.append(f"[Hoja {hoja.title}]")
            for fila in hoja.iter_rows(values_only=True):
                celdas = [str(c) for c in fila if c not in (None, "")]
                if celdas:
                    lineas.append(" | ".join(celdas))
    finally:
        libro.close()          # en solo lectura openpyxl deja el archivo abierto (Windows no deja moverlo)
    return "\n".join(lineas)


def _normalizar(parrafo: str) -> str:
    return re.sub(r"\s+", " ", parrafo).strip().lower()


REPETIDO = "[…texto repetido, ya incluido más arriba…]"


def limpiar(texto: str) -> str:
    """Quita el bloque VISTOS/CONSIDERANDO … RESUELVO y las líneas largas repetidas.

    Las bases repiten el mismo bloque (normativa, ficha técnica) dentro de cada línea de producto,
    mezclado con la especificación propia de esa línea: por eso se compara línea a línea y no por
    párrafo. Cada tramo quitado deja una sola marca."""
    texto = texto.replace("\r\n", "\n").replace("\r", "\n")
    texto = re.sub(
        r"(?ims)^\s*VISTOS\s*:?.*?^\s*(RESUELVO|SE RESUELVE|DECRETO)\s*:?",
        "[Vistos y considerandos omitidos]\n\\1:",
        texto,
        count=1,
    )
    vistas, salida = set(), []
    for linea in texto.split("\n"):
        clave = _normalizar(linea)
        if len(clave) > 40 and not linea.startswith("=====") and clave in vistas:
            if not salida or salida[-1] != REPETIDO:
                salida.append(REPETIDO)
            continue
        vistas.add(clave)
        salida.append(linea.rstrip())
    return re.sub(r"\n{3,}", "\n\n", "\n".join(salida)).strip() + "\n"


def extraer_carpeta(carpeta: Path, pdftotext: str = "pdftotext", ocrmypdf: str = "ocrmypdf") -> dict:
    """Escribe <carpeta>/texto.txt. Devuelve {leidos, escaneados, no_leidos}."""
    partes, res = [], {"leidos": [], "escaneados": [], "no_leidos": []}
    ficha = carpeta / FICHA
    if ficha.exists():
        partes.append(f"===== FICHA =====\n{ficha.read_text(encoding='utf-8', errors='replace')}")
    for archivo in sorted(p for p in carpeta.iterdir() if p.is_file() and p.name not in NO_ANEXOS):
        _agregar(archivo, archivo.name, partes, res, pdftotext, ocrmypdf)
    (carpeta / TEXTO).write_text(limpiar("\n\n".join(partes)), encoding="utf-8")
    return res


IMAGENES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}


def _con_reintentos(funcion, *args, intentos: int = 3, pausa_s: float = 2.0):
    """04-12: 199 PDF quedaron «no se pudo leer» por un error pasajero (OneDrive aún sincronizando el archivo
    recién movido); al reintentar se leían bien."""
    for i in range(intentos):
        try:
            return funcion(*args)
        except Exception:
            if i == intentos - 1:
                raise
            time.sleep(pausa_s)


def _ocr_imagen(ruta: Path) -> str | None:
    tesseract = _tesseract()
    if not tesseract:
        return None
    extra = ["--tessdata-dir", str(TESSDATA)] if (TESSDATA / "spa.traineddata").exists() else []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        base = Path(tmp) / "img"
        subprocess.run([tesseract, str(ruta), str(base), "-l", "spa", *extra], capture_output=True, timeout=180)
        salida = base.with_suffix(".txt")
        return salida.read_text(encoding="utf-8", errors="replace") if salida.exists() else None


def _agregar(archivo: Path, nombre: str, partes: list, res: dict, pdftotext: str, ocrmypdf: str,
             en_zip: bool = False) -> None:
    """Lee un anexo y agrega su sección a `partes` (y su nombre a leídos / escaneados / no leídos)."""
    from . import office
    ext = archivo.suffix.lower()
    try:
        if ext == ".pdf":
            texto = _con_reintentos(_pdf, archivo, pdftotext)
            if len(texto.strip()) < MINIMO_CARACTERES_PDF:
                ocr = _ocr(archivo, ocrmypdf, pdftotext)
                if ocr and len(ocr.strip()) >= MINIMO_CARACTERES_PDF:
                    texto = ocr
                else:
                    res["escaneados"].append(nombre)
                    partes.append(f"===== {nombre} =====\n[PDF escaneado sin texto: revisar el archivo]")
                    return
        elif ext == ".docx":
            texto = _con_reintentos(_docx, archivo)
        elif ext in (".xlsx", ".xlsm"):
            texto = _con_reintentos(_xlsx, archivo)
        elif ext in (".txt", ".csv"):
            texto = archivo.read_text(encoding="utf-8", errors="replace")
        elif ext in office.A_WORD | office.A_EXCEL:
            # 04-12: .doc, .xls, .rtf, .odt, .ods con el Word/Excel instalados (convertidos a docx/xlsx).
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
                moderno = office.convertir(archivo, Path(tmp))
                if not moderno:
                    raise RuntimeError("Office no pudo convertirlo")
                texto = _docx(moderno) if moderno.suffix == ".docx" else _xlsx(moderno)
        elif ext in IMAGENES:
            texto = _ocr_imagen(archivo) or ""
            if len(texto.strip()) < 30:
                res["no_leidos"].append(nombre)
                partes.append(f"===== {nombre} =====\n[Imagen sin texto legible: revisar el archivo]")
                return
        elif ext == ".zip" and not en_zip:
            # 04-12: se descomprime y se lee cada archivo de adentro (un nivel).
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, zipfile.ZipFile(archivo) as z:
                miembros = [m for m in z.infolist() if not m.is_dir() and ".." not in m.filename
                            and not m.filename.startswith(("/", "\\"))][:50]
                for m in miembros:
                    destino = Path(tmp) / f"{len(list(Path(tmp).iterdir()))}_{Path(m.filename).name}"
                    destino.write_bytes(z.read(m))
                    _agregar(destino, f"{nombre}/{m.filename}", partes, res, pdftotext, ocrmypdf, en_zip=True)
            res["leidos"].append(nombre)
            return
        else:
            res["no_leidos"].append(nombre)
            partes.append(f"===== {nombre} =====\n[Formato {ext or 'sin extensión'} no leído: revisar el archivo]")
            return
    except Exception as e:  # un archivo dañado no debe frenar a los demás
        res["no_leidos"].append(nombre)
        partes.append(f"===== {nombre} =====\n[No se pudo leer: {type(e).__name__}]")
        return
    res["leidos"].append(nombre)
    partes.append(f"===== {nombre} =====\n{texto}")


# ---------------------------------------------------------------- orden para el analista (04-12, auditoría)
# texto.txt se arma en orden alfabético y el analista recibe solo los primeros `max_caracteres_analisis`:
# «ACTA…» y «ANEXO…» quedaban antes que «BASES…» y en las licitaciones largas las bases se cortaban. Ahora van
# primero la ficha y las bases/especificaciones, y los formularios (declaraciones juradas, identificación del
# oferente…) se recortan: no traen requisitos y gastan tokens.
_PRIORIDAD = [
    (0, re.compile(r"FICHA", re.I)),
    (1, re.compile(r"bases|t[ée]rminos? de referencia|\btdr\b|especificaci|\beett\b|requerimiento|aprueba|"
                   r"itemizado|oferta econ[oó]mica|cotizaci", re.I)),
    (3, re.compile(r"declaraci[oó]n|identificaci[oó]n|integridad|\bcdp\b|certificado|decreto|\bacta\b|"
                   r"informe jur[ií]dico|pacto|garant[ií]a", re.I)),
]
_FORMULARIO = re.compile(r"declaraci[oó]n|identificaci[oó]n|integridad|pacto", re.I)
_SECCION = re.compile(r"^===== (.+?) =====$", re.M)


def prioridad(nombre: str) -> int:
    nombre = re.sub(r"[_\-.]+", " ", nombre)          # «ACTA_COMISION.pdf»: \b no corta en «_»
    for valor, patron in _PRIORIDAD:
        if patron.search(nombre):
            return valor
    return 2


def fin_prioritarias(texto: str) -> int:
    """Dónde terminan, en un texto ya ordenado, las secciones de prioridad 1 (ficha, bases, EETT, itemizado)."""
    marcas = list(_SECCION.finditer(texto))
    fin = 0
    for i, m in enumerate(marcas):
        if prioridad(m.group(1)) <= 1:
            fin = marcas[i + 1].start() if i + 1 < len(marcas) else len(texto)
    return fin


def ordenar_secciones(texto: str, recorte_formularios: int = 1500) -> str:
    """Reordena las secciones «===== archivo =====» de texto.txt por importancia y recorta los formularios."""
    marcas = list(_SECCION.finditer(texto))
    if not marcas:
        return texto
    inicio = texto[:marcas[0].start()]
    secciones = []
    for i, m in enumerate(marcas):
        fin = marcas[i + 1].start() if i + 1 < len(marcas) else len(texto)
        nombre, cuerpo = m.group(1), texto[m.end():fin]
        if _FORMULARIO.search(nombre) and prioridad(nombre) != 1 and len(cuerpo) > recorte_formularios:
            cuerpo = cuerpo[:recorte_formularios] + f"\n[Formulario recortado: {len(cuerpo)} caracteres]\n"
        secciones.append((prioridad(nombre), i, m.group(0) + cuerpo.rstrip() + "\n\n"))
    return inicio + "".join(s for _, _, s in sorted(secciones))
