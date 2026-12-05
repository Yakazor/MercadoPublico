"""Bot de bases: punto de entrada de cada trabajador (ver bot/OPERACION.md).

Uso (desde la raíz del repositorio, con el Python del proyecto):
    python scripts/bot_bases.py crear                       # crea la carpeta RadarBases
    python scripts/bot_bases.py elegir                      # arma los listados (cada 30 min)
    python scripts/bot_bases.py descargar --equipo licitaciones --agente 1   # sin parar
    python scripts/bot_bases.py descargar --equipo compras_agiles --agente 1 --codigo 3659-255-COT26 --una
    python scripts/bot_bases.py analizar --agente 1 --retraso 15            # sin parar
    python scripts/bot_bases.py analizar --agente 1 --una
    python scripts/bot_bases.py analizar --jr [2]                            # analista jr (Haiku, Compras Ágiles)
    python scripts/bot_bases.py extraer <carpeta>           # rehace texto.txt de una carpeta
    python scripts/bot_bases.py dirigir                     # director Opus (cada 1–2 h)
    python scripts/bot_bases.py publicar                    # sube lo aprobado (cada 30 min)
    python scripts/bot_bases.py ordenar                     # cerradas a su carpeta (diario)
    python scripts/bot_bases.py vigilar                     # reinicia trabajadores pegados (cada 5 min)
    python scripts/bot_bases.py reanudar                    # quita DETENER si fue un bloqueo (cada 30 min)
    python scripts/bot_bases.py estado                      # reescribe y muestra ESTADO.md
    python scripts/bot_bases.py ocr                         # OCR a los escaneados aún sin analizar
    python scripts/bot_bases.py reextraer                   # relee carpetas con anexos no leídos (.doc, .xls, zip…)
"""
import argparse
import json
import sys
from pathlib import Path

import _ruta  # noqa: F401
from radar.bases import cierre, director, elector, extractor, ordenador, publicador, reanudador, trabajadores, vigilante
from radar.bases.carpetas import EQUIPOS, Carpetas, leer_json
from radar.bases.estado import escribir_estado
from radar.config import RAIZ, cargar_config


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Bot de bases de Mercado Público")
    sub = p.add_subparsers(dest="orden", required=True)
    sub.add_parser("crear")
    sub.add_parser("elegir")
    d = sub.add_parser("descargar")
    d.add_argument("--equipo", choices=EQUIPOS, required=True)
    d.add_argument("--agente", type=int, required=True)
    d.add_argument("--codigo", help="baja este código (debe estar en el listado o el catálogo)")
    d.add_argument("--una", action="store_true", help="baja una y termina (prueba)")
    d.add_argument("--descargas", help="carpeta donde Chrome deja las descargas (si no, la de config.yaml)")
    a = sub.add_parser("analizar")
    a.add_argument("--agente", type=int, default=1)
    a.add_argument("--jr", nargs="?", type=int, const=1, default=None,
                   help="analista jr (Haiku, solo Compras Ágiles); --jr 2 = el segundo jr")
    a.add_argument("--retraso", type=float, default=0, help="minutos de espera antes de partir")
    a.add_argument("--una", action="store_true")
    e = sub.add_parser("extraer")
    e.add_argument("carpeta", type=Path)
    for orden in ("dirigir", "publicar", "ordenar", "vigilar", "reanudar", "estado", "ocr", "reextraer"):
        sub.add_parser(orden)
    args = p.parse_args(argv)

    # Inspección HTTPS del equipo: usar los certificados de Windows (nunca verify=False).
    try:
        import truststore
        truststore.inject_into_ssl()
    except ImportError:
        pass

    config = cargar_config()
    cfg = config["bases"]
    carpetas = Carpetas(cfg["carpeta"])
    carpetas.crear(cfg.get("maximo_por_equipo", 3))

    if getattr(args, "descargas", None):
        lista = [""] * cfg.get("maximo_por_equipo", 3)
        lista[args.agente - 1] = args.descargas
        cfg["carpetas_descargas"] = {**(cfg.get("carpetas_descargas") or {}), args.equipo: lista}

    if args.orden == "crear":
        print(f"Carpeta lista: {carpetas.raiz}")
        print("Apunta la carpeta de descargas de cada perfil de Chrome a:")
        for eq in EQUIPOS:
            for n in range(1, cfg.get("maximo_por_equipo", 3) + 1):
                print(f"  {eq} agente {n}: {carpetas.descargas(eq, n)}")
    elif args.orden == "elegir":
        filas = elector.leer_datos_git(RAIZ, cfg.get("rama_datos", "datos"))
        res = elector.elegir(filas, carpetas, cfg.get("dias_minimos_cierre", {}))
        carpetas.anotar("elector", f"listados: {res}")
        print(res)
    elif args.orden == "descargar":
        if args.agente > cfg["descargadores"][args.equipo]:
            print(f"El agente {args.agente} no está habilitado (bases.descargadores.{args.equipo} = "
                  f"{cfg['descargadores'][args.equipo]}).")
            return 3
        if args.codigo or args.una:
            quien = f"descargador-{args.equipo}-{args.agente}"
            if args.codigo:
                fila = leer_json(carpetas.catalogo, {}).get(args.codigo) or next(
                    (f for f in leer_json(carpetas.listado(args.equipo), {}).get("pendientes", [])
                     if f["codigo"] == args.codigo), None)
                if not fila:
                    print(f"{args.codigo} no está en el catálogo: corre primero «elegir».")
                    return 1
                fila = {**fila, "url": fila.get("url") or elector.url_de(fila)}
                if not carpetas.tomar(carpetas.tomadas(args.equipo), args.codigo, quien):
                    print(f"{args.codigo} ya está tomada por otro descargador.")
                    return 1
            else:
                fila = trabajadores.siguiente_libre(carpetas, args.equipo, quien)
                if not fila:
                    print("No hay nada libre en el listado.")
                    return 0
            print(trabajadores.descargar_una(carpetas, cfg, args.equipo, args.agente, fila))
        else:
            if trabajadores.bucle_descargador(carpetas, cfg, args.equipo, args.agente) == "terminado":
                escribir_estado(carpetas)
                return 3                              # terminó y quedó desactivado: el lanzador no lo relanza
    elif args.orden == "analizar":
        jr = None if args.jr is None else ("jr" if args.jr == 1 else f"jr{args.jr}")
        if jr and jr not in cierre.nombres_jr(cfg):
            print(f"El analista {jr} no está habilitado (bases.analista_jr.activo / cantidad).")
            return 3
        if not jr and args.agente > cfg.get("analistas", 1):
            print(f"El analista {args.agente} no está habilitado (bases.analistas = {cfg.get('analistas', 1)}).")
            return 3
        if trabajadores.bucle_analista(carpetas, cfg, jr or args.agente, RAIZ,
                                       retraso_min=0 if args.una else args.retraso,
                                       vueltas=1 if args.una else None) == "terminado":
            escribir_estado(carpetas)
            return 3
    elif args.orden == "extraer":
        print(json.dumps(extractor.extraer_carpeta(args.carpeta, cfg.get("pdftotext", "pdftotext"),
                                                   cfg.get("ocrmypdf", "ocrmypdf")), ensure_ascii=False))
    elif args.orden == "dirigir":
        if not cfg.get("director_activo", True):
            print("El director está pausado (bases.director_activo = false).")
            return 3
        print(director.dirigir(carpetas, cfg))
    elif args.orden == "publicar":
        print(publicador.publicar(carpetas, cfg))
    elif args.orden == "ordenar":
        postulaciones = (RAIZ / ".claude" / "POSTULACIONES.md").read_text(encoding="utf-8")
        adjudicados = None
        try:
            from radar.cliente_api import ClienteMercadoPublico
            from radar.config import obtener_ticket
            adjudicados = ordenador.adjudicados_api(ClienteMercadoPublico.desde_config(config, obtener_ticket()))
        except RuntimeError as e:  # sin ticket: se ordena igual, sin revisar adjudicaciones
            carpetas.anotar("ordenador", str(e), "AVISO")
        print(ordenador.ordenar(carpetas, cfg, postulaciones, adjudicados))
    elif args.orden == "vigilar":
        print(vigilante.vigilar(carpetas, cfg))
    elif args.orden == "reanudar":
        print(reanudador.reanudar(carpetas, cfg))
    elif args.orden == "ocr":
        print(json.dumps(trabajadores.ocr_pendientes(carpetas, cfg), ensure_ascii=False))
    elif args.orden == "reextraer":
        print(json.dumps(trabajadores.reextraer_incompletas(carpetas, cfg), ensure_ascii=False))
    if args.orden != "crear":
        texto = escribir_estado(carpetas)
        if args.orden == "estado":
            sys.stdout.buffer.write(texto.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
