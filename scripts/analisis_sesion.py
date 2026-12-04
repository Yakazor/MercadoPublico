"""Análisis hechos desde una sesión de Claude Code (con sus créditos), usando el mismo flujo del bot.

Toma `--cantidad` carpetas por analizar del equipo, escribe para cada una el prompt completo del analista en
`<dir>/<código>.prompt.md` y espera la respuesta en `<dir>/<código>.respuesta.md` (la escribe un subagente de la
sesión). Cada respuesta se guarda como si la hubiera hecho el analista del bot (análisis, publicados.json, tomas,
fallos). Lo que no tenga respuesta en `--espera-min` se libera y vuelve a la cola del bot.

    python scripts/analisis_sesion.py --equipo licitaciones --cantidad 10 --dir C:/tmp/analisis
"""
import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import _ruta  # noqa: F401
from radar.bases import claude_cli, trabajadores
from radar.bases.carpetas import Carpetas
from radar.config import RAIZ, cargar_config


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--equipo", required=True, choices=["licitaciones", "compras_agiles"])
    p.add_argument("--cantidad", type=int, default=10)
    p.add_argument("--dir", type=Path, required=True)
    p.add_argument("--espera-min", type=float, default=45)
    args = p.parse_args(argv)
    cfg = cargar_config()["bases"]
    carpetas = Carpetas(cfg["carpeta"])
    args.dir.mkdir(parents=True, exist_ok=True)
    empresa = (RAIZ / ".claude" / "EMPRESA.md").read_text(encoding="utf-8")
    ejemplo = (RAIZ / "bot" / "ejemplo_1072229-51-L126.md").read_text(encoding="utf-8")
    quien = "analista-sesion"

    elegidas = []
    for _ in range(args.cantidad):
        e = trabajadores.siguiente_analisis(carpetas, quien, None, (args.equipo,), sin_devueltos=True)
        if not e:
            break
        elegidas.append(e[1])
    if not elegidas:
        print("nada por analizar")
        return 0

    def esperar_respuesta(codigo):
        def ejecutar(cli, prompt, modelo, **kw):
            (args.dir / f"{codigo}.prompt.md").write_text(prompt, encoding="utf-8")
            respuesta = args.dir / f"{codigo}.respuesta.md"
            limite = time.monotonic() + args.espera_min * 60
            while time.monotonic() < limite:
                if respuesta.exists() and respuesta.stat().st_size and time.time() - respuesta.stat().st_mtime > 5:
                    return respuesta.read_text(encoding="utf-8", errors="replace")
                time.sleep(5)
            raise claude_cli.ErrorLimite("sin respuesta de la sesión a tiempo")   # no cuenta como fallo
        return ejecutar

    def una(codigo):
        try:
            ok = trabajadores.analizar_una(carpetas, cfg, args.equipo, codigo, empresa, ejemplo, "sesion",
                                           esperar_respuesta(codigo))
        except claude_cli.ErrorLimite:
            carpetas.liberar(carpetas.analisis_tomadas, codigo)
            ok = False
        print(f"{codigo}: {'listo' if ok else 'sin análisis'}", flush=True)
        return ok

    print("PREPARADAS: " + " ".join(elegidas), flush=True)
    with ThreadPoolExecutor(max_workers=len(elegidas)) as pool:
        hechos = sum(pool.map(una, elegidas))
    print(f"TERMINADO: {hechos} de {len(elegidas)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
