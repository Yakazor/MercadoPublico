"""Carpeta RadarBases: rutas, toma atómica, marcas, registro, latidos y ESTADO.md.

Estructura (ver bot/PROMPT_CONSTRUCCION.md):

    RadarBases/
      listado_licitaciones.json  listado_compras_agiles.json  catalogo.json
      licitaciones/ agenteN/<código>/ (archivos + texto.txt + listo)   _tomadas/<código>
      compras_agiles/ agenteN/<código>/ (archivos + ficha.txt + texto.txt + listo)   _tomadas/<código>
      analisis/ licitaciones/<código>.md  compras_agiles/<código>.md  _tomadas/<código>
      publicados.json  postuladas/ ganadas/ perdidas/ vencidas/
      latidos/<trabajador>.json  DETENER  ESTADO.md  DIRECTOR.md  registro.log
"""
from __future__ import annotations

import json
import os
import shutil
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

EQUIPOS = ("licitaciones", "compras_agiles")
DESTINOS_FINALES = ("postuladas", "ganadas", "perdidas", "vencidas")
ZONA = ZoneInfo("America/Santiago")


def ahora() -> datetime:
    return datetime.now(ZONA).replace(tzinfo=None, microsecond=0)


def equipo_de(codigo: str) -> str:
    """Las Compras Ágiles llevan COT en el código."""
    return "compras_agiles" if "COT" in codigo.upper() else "licitaciones"


class Carpetas:
    def __init__(self, raiz: str | Path):
        self.raiz = Path(os.path.expanduser(str(raiz)))

    # --- rutas ---
    def listado(self, equipo: str) -> Path:
        return self.raiz / f"listado_{equipo}.json"

    @property
    def catalogo(self) -> Path:
        return self.raiz / "catalogo.json"

    def agente(self, equipo: str, n: int) -> Path:
        return self.raiz / equipo / f"agente{n}"

    def descargas(self, equipo: str, n: int) -> Path:
        return self.agente(equipo, n) / "_descargas"

    def tomadas(self, equipo: str) -> Path:
        return self.raiz / equipo / "_tomadas"

    def analisis(self, equipo: str, codigo: str | None = None) -> Path:
        base = self.raiz / "analisis" / equipo
        return base / f"{codigo}.md" if codigo else base

    @property
    def analisis_tomadas(self) -> Path:
        return self.raiz / "analisis" / "_tomadas"

    @property
    def publicados(self) -> Path:
        return self.raiz / "publicados.json"

    @property
    def detener(self) -> Path:
        return self.raiz / "DETENER"

    @property
    def registro(self) -> Path:
        return self.raiz / "registro.log"

    @property
    def latidos(self) -> Path:
        return self.raiz / "latidos"

    def crear(self, maximo_por_equipo: int = 3) -> None:
        for equipo in EQUIPOS:
            for n in range(1, maximo_por_equipo + 1):
                self.descargas(equipo, n).mkdir(parents=True, exist_ok=True)
            self.tomadas(equipo).mkdir(parents=True, exist_ok=True)
            self.analisis(equipo).mkdir(parents=True, exist_ok=True)
        self.analisis_tomadas.mkdir(parents=True, exist_ok=True)
        self.latidos.mkdir(parents=True, exist_ok=True)
        for d in DESTINOS_FINALES:
            (self.raiz / d).mkdir(parents=True, exist_ok=True)

    # --- descargas: dónde está cada código ---
    def carpetas_de(self, equipo: str) -> dict[str, Path]:
        """código -> carpeta bajada (o a medio bajar) en cualquier agente del equipo."""
        res = {}
        base = self.raiz / equipo
        if not base.exists():
            return res
        for agente in sorted(base.glob("agente*")):
            for c in agente.iterdir():
                if c.is_dir() and not c.name.startswith("_"):
                    res[c.name] = c
        return res

    def listas(self, equipo: str) -> dict[str, Path]:
        return {k: v for k, v in self.carpetas_de(equipo).items() if (v / "listo").exists()}

    def ya_vistos(self) -> set[str]:
        """Códigos bajados, en curso o ya ordenados (no se vuelven a listar)."""
        vistos = set()
        for equipo in EQUIPOS:
            vistos |= set(self.carpetas_de(equipo))
            if self.tomadas(equipo).exists():
                vistos |= {p.name for p in self.tomadas(equipo).iterdir()}
        for d in DESTINOS_FINALES:
            if (self.raiz / d).exists():
                vistos |= {p.name for p in (self.raiz / d).iterdir()}
        return vistos

    # --- toma atómica ---
    def tomar(self, dir_tomadas: Path, codigo: str, quien: str) -> bool:
        """Crea <dir_tomadas>/<código> en modo exclusivo: solo uno lo logra."""
        dir_tomadas.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(dir_tomadas / codigo, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            return False
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"quien": quien, "desde": ahora().isoformat()}, f)
        return True

    @staticmethod
    def liberar(dir_tomadas: Path, codigo: str) -> None:
        (dir_tomadas / codigo).unlink(missing_ok=True)

    @staticmethod
    def edad_toma_min(archivo: Path) -> float:
        try:
            desde = datetime.fromisoformat(json.loads(archivo.read_text(encoding="utf-8"))["desde"])
        except (OSError, ValueError, KeyError, TypeError):
            desde = datetime.fromtimestamp(archivo.stat().st_mtime)
        return (ahora() - desde).total_seconds() / 60

    def liberar_vencidas(self, equipo: str, minutos: float) -> list[str]:
        """Tomas de más de `minutos` sin «listo»: se borra lo bajado a medias y queda libre."""
        liberadas = []
        dir_t = self.tomadas(equipo)
        if not dir_t.exists():
            return liberadas
        carpetas = self.carpetas_de(equipo)
        for toma in dir_t.iterdir():
            carpeta = carpetas.get(toma.name)
            if carpeta and (carpeta / "listo").exists():
                continue
            if self.edad_toma_min(toma) >= minutos:
                if carpeta:
                    borrar_con_reintentos(carpeta)
                toma.unlink(missing_ok=True)
                liberadas.append(toma.name)
        return liberadas

    # --- detención ---
    def detenido(self) -> str | None:
        if self.detener.exists():
            return self.detener.read_text(encoding="utf-8", errors="replace").strip() or "sin motivo"
        return None

    def detener_todo(self, motivo: str) -> None:
        self.detener.write_text(f"{ahora().isoformat()} {motivo}\n", encoding="utf-8")

    # Detención de un solo equipo (DETENER_<equipo>): los demás siguen.
    def detener_de(self, equipo: str) -> Path:
        return self.raiz / f"DETENER_{equipo}"

    def detenido_equipo(self, equipo: str) -> str | None:
        ruta = self.detener_de(equipo)
        if ruta.exists():
            return ruta.read_text(encoding="utf-8", errors="replace").strip() or "sin motivo"
        return None

    def detener_equipo(self, equipo: str, motivo: str) -> None:
        self.raiz.mkdir(parents=True, exist_ok=True)
        self.detener_de(equipo).write_text(f"{ahora().isoformat()} {motivo}\n", encoding="utf-8")

    # --- registro y latidos ---
    def anotar(self, quien: str, mensaje: str, nivel: str = "INFO") -> None:
        self.raiz.mkdir(parents=True, exist_ok=True)
        linea = f"{ahora().isoformat(sep=' ')} | {quien} | {nivel} | {mensaje}\n"
        with open(self.registro, "a", encoding="utf-8") as f:
            f.write(linea)

    def latir(self, quien: str, estado: str, avance: bool = True) -> None:
        """`avance=False` (esperando trabajo o detenido) también cuenta como señal de vida."""
        self.latidos.mkdir(parents=True, exist_ok=True)
        ruta = self.latidos / f"{quien}.json"
        datos = leer_json(ruta, {})
        datos.update({"pid": os.getpid(), "estado": estado, "latido": ahora().isoformat()})
        if avance or "avance" not in datos:
            datos["avance"] = datos["latido"]
        escribir_json(ruta, datos)


# --- utilidades de archivos ---
def leer_json(ruta: Path, defecto):
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8-sig"))   # -sig: tolera el BOM de PowerShell 5.1
    except (OSError, ValueError):
        return defecto


def escribir_json(ruta: Path, datos) -> None:
    """Escritura atómica (archivo temporal + reemplazo), con reintentos por OneDrive."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(ruta.suffix + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    _reintentar(lambda: os.replace(tmp, ruta))


@contextmanager
def bloqueo(ruta: Path, espera_s: float = 60, vencido_s: float = 120):
    """Bloqueo entre procesos con un archivo <ruta>.lock creado en modo exclusivo."""
    lock = Path(str(ruta) + ".lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    inicio = time.monotonic()
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(fd)
            break
        except FileExistsError:
            try:
                if time.time() - lock.stat().st_mtime > vencido_s:
                    lock.unlink(missing_ok=True)
                    continue
            except OSError:
                continue
            if time.monotonic() - inicio > espera_s:
                raise TimeoutError(f"No se pudo bloquear {ruta.name}")
            time.sleep(0.2)
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def _reintentar(fn, intentos: int = 8, espera_s: float = 1.0):
    """OneDrive puede tener tomado un archivo mientras lo sube: se reintenta."""
    for i in range(intentos):
        try:
            return fn()
        except PermissionError:
            if i == intentos - 1:
                raise
            time.sleep(espera_s * (i + 1))


def mover_con_reintentos(origen: Path, destino: Path) -> Path:
    destino.parent.mkdir(parents=True, exist_ok=True)
    return _reintentar(lambda: Path(shutil.move(str(origen), str(destino))))


def borrar_con_reintentos(carpeta: Path) -> bool:
    """True si quedó borrada. OneDrive puede negar el acceso un buen rato: no se cae por eso
    (la toma vencida la vuelve a intentar en la siguiente vuelta)."""
    if not carpeta.exists():
        return True
    try:
        _reintentar(lambda: shutil.rmtree(carpeta), intentos=4)
        return True
    except OSError:
        return False
