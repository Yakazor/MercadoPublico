"""Convierte formatos antiguos de Office (.doc, .rtf, .odt → .docx; .xls, .ods → .xlsx) con el Word y el Excel
instalados (pywin32), para que el extractor los lea (04-12: 130 .doc y 7 .xls quedaban «no leídos").

Corre en un proceso aparte (`python -m radar.bases.office <origen> <destino>`) para poder cortarlo con un
tiempo límite si Office se queda pegado en un archivo dañado. Abre en solo lectura, sin alertas ni macros."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

A_WORD = {".doc", ".rtf", ".odt", ".wpd"}
A_EXCEL = {".xls", ".ods", ".xlsb"}
WORD_DOCX = 16          # wdFormatXMLDocument
EXCEL_XLSX = 51         # xlOpenXMLWorkbook


def destino_de(origen: Path, carpeta: Path) -> Path:
    return carpeta / (origen.stem + (".docx" if origen.suffix.lower() in A_WORD else ".xlsx"))


def convertir(origen: Path, carpeta_tmp: Path, timeout_s: int = 180) -> Path | None:
    """Devuelve la ruta del .docx/.xlsx convertido, o None si no hay Office o falló."""
    destino = destino_de(origen, carpeta_tmp)
    try:
        r = subprocess.run([sys.executable, "-m", "radar.bases.office", str(origen), str(destino)],
                           capture_output=True, timeout=timeout_s,
                           cwd=str(Path(__file__).resolve().parents[2]))
    except (subprocess.TimeoutExpired, OSError):
        return None
    return destino if r.returncode == 0 and destino.exists() else None


def _convertir_aqui(origen: Path, destino: Path) -> None:
    import pythoncom
    import win32com.client
    pythoncom.CoInitialize()
    if origen.suffix.lower() in A_WORD:
        app = win32com.client.DispatchEx("Word.Application")
        try:
            app.Visible = False
            app.DisplayAlerts = 0
            app.AutomationSecurity = 3                 # msoAutomationSecurityForceDisable: sin macros
            doc = app.Documents.Open(str(origen), ConfirmConversions=False, ReadOnly=True,
                                     AddToRecentFiles=False, Visible=False)
            doc.SaveAs2(str(destino), FileFormat=WORD_DOCX)
            doc.Close(False)
        finally:
            app.Quit()
    else:
        app = win32com.client.DispatchEx("Excel.Application")
        try:
            app.Visible = False
            app.DisplayAlerts = False
            app.AutomationSecurity = 3
            libro = app.Workbooks.Open(str(origen), ReadOnly=True, AddToMru=False, UpdateLinks=0)
            libro.SaveAs(str(destino), FileFormat=EXCEL_XLSX)
            libro.Close(False)
        finally:
            app.Quit()


if __name__ == "__main__":
    _convertir_aqui(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
