"""Pruebas del bot de bases (sin API, sin Chrome, sin Claude, sin GitHub: todo con dobles)."""
import json
import re
import subprocess
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from radar.bases import claude_cli, director, elector, extractor, ordenador, publicador, reanudador, trabajadores, vigilante
from radar.bases.carpetas import Carpetas, bloqueo, equipo_de, escribir_json, leer_json
from radar.config import cargar_config

AHORA = datetime(2026, 12, 3, 10, 0, 0)


@pytest.fixture
def cfg():
    c = dict(cargar_config()["bases"])
    c.update(pausa_licitaciones_s=[0, 0], espera_descargas_s=1, pdftotext="pdftotext-falso", ocrmypdf="no-existe",
             carpetas_descargas={}, navegadores={},  # sin rutas ni navegadores reales del PC
             motor_descarga="claude")                 # las pruebas de abajo simulan a Claude con `ejecutar`
    return c


@pytest.fixture
def carpetas(tmp_path):
    c = Carpetas(tmp_path / "RadarBases")
    c.crear(3)
    return c


def fila(codigo, pub="2026-12-01 10:00:00", cierre="2026-12-20 15:00:00", **extra):
    return {"codigo": codigo, "nombre": f"Compra {codigo}", "estado": "Publicada", "fecha_publicacion": pub,
            "fecha_cierre": cierre, "url": f"https://ejemplo/{codigo}", **extra}


# ------------------------------------------------------------ carpetas
def test_equipo_por_codigo():
    assert equipo_de("3659-255-COT26") == "compras_agiles"
    assert equipo_de("1072229-51-L126") == "licitaciones"


def test_toma_atomica_solo_uno_gana(carpetas):
    t = carpetas.tomadas("licitaciones")
    assert carpetas.tomar(t, "1-1-LE26", "a1")
    assert not carpetas.tomar(t, "1-1-LE26", "a2")
    carpetas.liberar(t, "1-1-LE26")
    assert carpetas.tomar(t, "1-1-LE26", "a2")


def test_toma_vencida_se_libera_y_borra_lo_bajado_a_medias(carpetas):
    t = carpetas.tomadas("licitaciones")
    carpetas.tomar(t, "1-1-LE26", "a1")
    viejo = (datetime.now() - timedelta(hours=2)).isoformat()
    (t / "1-1-LE26").write_text(json.dumps({"quien": "a1", "desde": viejo}), encoding="utf-8")
    medias = carpetas.agente("licitaciones", 1) / "1-1-LE26"
    medias.mkdir()
    (medias / "a.pdf").write_bytes(b"x")
    # una lista no se toca aunque su toma sea vieja
    carpetas.tomar(t, "2-2-LE26", "a2")
    (t / "2-2-LE26").write_text(json.dumps({"quien": "a2", "desde": viejo}), encoding="utf-8")
    lista = carpetas.agente("licitaciones", 2) / "2-2-LE26"
    lista.mkdir()
    (lista / "listo").write_text("x")
    assert carpetas.liberar_vencidas("licitaciones", 60) == ["1-1-LE26"]
    assert not medias.exists() and lista.exists()


def test_bloqueo_exclusivo(carpetas):
    ruta = carpetas.publicados
    with bloqueo(ruta):
        with pytest.raises(TimeoutError):
            with bloqueo(ruta, espera_s=0.3):
                pass
    with bloqueo(ruta, espera_s=0.3):
        pass


# ------------------------------------------------------------ elector
def test_elector_separa_ordena_y_filtra(carpetas):
    filas = [
        fila("1-1-LE26", pub="2026-11-28 09:00:00"),
        fila("2-2-LE26", pub="2026-12-02 09:00:00"),
        fila("3-3-LE26", cierre="2026-12-05 10:00:00"),          # cierra en 2 días: menos de 3
        fila("4-4-COT26", cierre="2026-12-04 12:00:00"),         # Compra Ágil, cierra en 26 h: sirve
        fila("5-5-COT26", cierre="2026-12-03 20:00:00"),         # cierra hoy: no
        fila("6-6-LE26", estado="Cancelada"),
        fila("7-7-LE26"),                                         # ya bajada
    ]
    (carpetas.agente("licitaciones", 1) / "7-7-LE26").mkdir()
    res = elector.elegir(filas, carpetas, {"licitaciones": 3, "compras_agiles": 1}, AHORA)
    assert res == {"licitaciones": 2, "compras_agiles": 1}
    lic = [f["codigo"] for f in leer_json(carpetas.listado("licitaciones"), {})["pendientes"]]
    assert lic == ["2-2-LE26", "1-1-LE26"]  # la más nueva primero
    ca = leer_json(carpetas.listado("compras_agiles"), {})["pendientes"]
    assert ca[0]["url"] == "https://buscador.mercadopublico.cl/ficha?code=4-4-COT26"
    assert "7-7-LE26" in leer_json(carpetas.catalogo, {})


# ------------------------------------------------------------ extractor
def _docx(ruta: Path, parrafos):
    cuerpo = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in parrafos)
    xml = ('<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/'
           f'wordprocessingml/2006/main"><w:body>{cuerpo}</w:body></w:document>')
    with zipfile.ZipFile(ruta, "w") as z:
        z.writestr("word/document.xml", xml)


def test_limpiar_quita_repetidos_y_vistos():
    # Como en las bases reales: el bloque de normativa se repite dentro de cada línea, pegado a su
    # especificación propia, con fines de línea de Windows.
    bloque = ("Los productos ofertados deberán cumplir íntegramente con la normativa vigente aplicable en\r\n"
              "materia de seguridad y calidad para materiales destinados al uso infantil, incluyendo lo\r\n")
    texto = ("VISTOS:\nla ley 19.886\n\nCONSIDERANDO:\nque...\n\nRESUELVO:\nAprobar.\n\n"
             f"1) Batidora de madera\r\n{bloque}2) Conectables: set de 40 figuras de 6 x 6 cms\r\n{bloque}Fin")
    limpio = extractor.limpiar(texto)
    assert limpio.count("normativa vigente") == 1
    assert limpio.count(extractor.REPETIDO) == 1          # una marca por tramo, no por línea
    assert "set de 40 figuras" in limpio and "Fin" in limpio and "\r" not in limpio
    assert "19.886" not in limpio and "RESUELVO" in limpio


def test_extraer_carpeta(tmp_path, monkeypatch):
    c = tmp_path / "x"
    c.mkdir()
    _docx(c / "ANEXO_1.docx", ["Anexo 1: declaración jurada", "Plazo de entrega: 5 días hábiles"])
    (c / "bases.pdf").write_bytes(b"%PDF")
    (c / "escaneado.pdf").write_bytes(b"%PDF")
    (c / "foto.jpg").write_bytes(b"x")
    (c / "ficha.txt").write_text("Presupuesto $400.000", encoding="utf-8")
    monkeypatch.setattr(extractor, "_pdf", lambda ruta, _: "texto de bases " * 30 if ruta.name == "bases.pdf" else "")
    res = extractor.extraer_carpeta(c, "pdftotext", "no-existe")
    assert res == {"leidos": ["ANEXO_1.docx", "bases.pdf"], "escaneados": ["escaneado.pdf"], "no_leidos": ["foto.jpg"]}
    texto = (c / "texto.txt").read_text(encoding="utf-8")
    assert "Presupuesto $400.000" in texto and "5 días hábiles" in texto and "PDF escaneado" in texto


# ------------------------------------------------------------ claude_cli
def test_bloques_de_salida():
    salida = 'blabla\nRESULTADO: {"estado": "x"}\n<<<FICHA\nhola\nFICHA>>>\nRESULTADO: {"estado": "ok", "archivos": 2}\n'
    assert claude_cli.bloque_json(salida, "RESULTADO") == {"estado": "ok", "archivos": 2}
    assert claude_cli.bloque_texto(salida, "FICHA") == "hola"
    assert claude_cli.bloque_json("nada", "RESULTADO") is None


@pytest.mark.parametrize("nombre", ["descargador_licitaciones", "descargador_compras_agiles", "analista", "director"])
def test_plantillas_sin_variables_sueltas(nombre):
    texto = claude_cli.plantilla(nombre, codigo="1-1-LE26", url="u", descargas="d", navegador="n", pausa_min=1,
                                 pausa_max=10, tipo="t", datos="d", empresa="e", ejemplo="x", nota_director="",
                                 raiz="r", resumen="r", estado="e", registro="r", por_revisar="p", detenido="no",
                                 escaneados="")
    assert not re.findall(r"\$[a-z_]+", texto)


def test_ejecutar_arma_el_comando():
    visto = {}

    def correr(cmd, **kw):
        visto.update(cmd=cmd, entrada=kw["input"])
        return subprocess.CompletedProcess(cmd, 0, b"listo", b"")

    assert claude_cli.ejecutar("claude", "hola", "m", chrome=True, herramientas=["mcp__claude-in-chrome"],
                               correr=correr) == "listo"
    assert visto["cmd"][:4] == ["claude", "-p", "--model", "m"] and "--chrome" in visto["cmd"]
    assert visto["entrada"] == "hola".encode()


def test_ejecutar_sin_cli():
    def correr(cmd, **kw):
        raise FileNotFoundError

    with pytest.raises(claude_cli.ErrorClaude, match="No se encontró"):
        claude_cli.ejecutar("claude", "x", "m", correr=correr)


# ------------------------------------------------------------ descargador
def _preparar_listado(carpetas, *codigos):
    elector.elegir([fila(c) for c in codigos], carpetas, {}, AHORA)


def _claude_que_baja(carpetas, equipo, n, archivos, estado="ok", ficha=None):
    def ejecutar(cli, prompt, modelo, **kw):
        assert kw["chrome"] is True
        for nombre in archivos:
            (carpetas.descargas(equipo, n) / nombre).write_bytes(b"x")
        salida = f"<<<FICHA\n{ficha}\nFICHA>>>\n" if ficha else ""
        return salida + f'RESULTADO: {{"estado": "{estado}", "archivos": {len(archivos)}}}'
    return ejecutar


def test_descarga_mueve_extrae_y_marca_listo(carpetas, cfg, monkeypatch):
    monkeypatch.setattr(extractor, "_pdf", lambda ruta, _: "bases " * 100)
    _preparar_listado(carpetas, "1-1-LE26", "2-2-LE26")
    (carpetas.descargas("licitaciones", 1) / "viejo.pdf").write_bytes(b"de antes")
    fila_ = trabajadores.siguiente_libre(carpetas, "licitaciones", "d1")
    assert fila_["codigo"] in ("1-1-LE26", "2-2-LE26")
    estado = trabajadores.descargar_una(carpetas, cfg, "licitaciones", 1, fila_,
                                        _claude_que_baja(carpetas, "licitaciones", 1, ["bases.pdf", "anexo.pdf"]))
    destino = carpetas.agente("licitaciones", 1) / fila_["codigo"]
    assert estado == "ok"
    assert sorted(p.name for p in destino.iterdir()) == ["anexo.pdf", "bases.pdf", "listo", "resultado.json", "texto.txt"]
    # lo que quedó de una descarga cortada no se mezcla: queda apartado en _huerfanos
    assert list((carpetas.agente("licitaciones", 1) / "_huerfanos").rglob("viejo.pdf"))
    assert not (destino / "viejo.pdf").exists()
    assert not (carpetas.tomadas("licitaciones") / fila_["codigo"]).exists()
    # el siguiente toma la otra
    assert trabajadores.siguiente_libre(carpetas, "licitaciones", "d2")["codigo"] != fila_["codigo"]


def test_motor_navegador_no_llama_a_claude(carpetas, cfg, monkeypatch, tmp_path):
    from radar.bases import navegador
    monkeypatch.setattr(extractor, "_pdf", lambda ruta, _: "bases " * 100)
    llamadas = []

    def descargar(cfg_, tipo, url, carpeta, pausa, perfil):
        llamadas.append((tipo, url, carpeta, perfil.name))
        (carpeta / "bases.pdf").write_bytes(b"x")
        return navegador.salida({"estado": "ok", "archivos": 1, "nota": ""})

    def claude(*a, **k):
        raise AssertionError("no debe llamar a Claude")

    monkeypatch.setattr(navegador, "descargar", descargar)
    cfg.update(motor_descarga="navegador", perfiles_navegador=str(tmp_path / "perfiles"))
    _preparar_listado(carpetas, "1-1-LE26")
    f = trabajadores.siguiente_libre(carpetas, "licitaciones", "d1")
    assert trabajadores.descargar_una(carpetas, cfg, "licitaciones", 2, f, claude) == "ok"
    assert llamadas == [("licitaciones", f["url"], carpetas.descargas("licitaciones", 2), "licitaciones-2")]
    assert (carpetas.agente("licitaciones", 2) / "1-1-LE26" / "bases.pdf").exists()


def test_compra_agil_guarda_ficha(carpetas, cfg):
    _preparar_listado(carpetas, "4-4-COT26")
    f = trabajadores.siguiente_libre(carpetas, "compras_agiles", "d1")
    trabajadores.descargar_una(carpetas, cfg, "compras_agiles", 1, f,
                               _claude_que_baja(carpetas, "compras_agiles", 1, [], "sin_adjuntos", "Presupuesto $400.000"))
    destino = carpetas.agente("compras_agiles", 1) / "4-4-COT26"
    assert (destino / "ficha.txt").read_text(encoding="utf-8").strip() == "Presupuesto $400.000"
    assert (destino / "listo").exists()


def test_captcha_detiene_a_todos_y_libera(carpetas, cfg):
    _preparar_listado(carpetas, "1-1-LE26")
    f = trabajadores.siguiente_libre(carpetas, "licitaciones", "d1")
    estado = trabajadores.descargar_una(carpetas, cfg, "licitaciones", 1, f,
                                        _claude_que_baja(carpetas, "licitaciones", 1, [], "captcha"))
    assert estado == "captcha"
    assert "captcha en 1-1-LE26" in carpetas.detenido()
    assert not (carpetas.agente("licitaciones", 1) / "1-1-LE26").exists()
    assert not (carpetas.tomadas("licitaciones") / "1-1-LE26").exists()
    # con DETENER el bucle no toma nada
    trabajadores.bucle_descargador(carpetas, cfg, "licitaciones", 1, vueltas=1,
                                   ejecutar=lambda *a, **k: pytest.fail("no debía llamar a Claude"),
                                   dormir=lambda s: None)


def test_error_de_claude_libera_la_toma(carpetas, cfg):
    _preparar_listado(carpetas, "1-1-LE26")
    f = trabajadores.siguiente_libre(carpetas, "licitaciones", "d1")

    def falla(*a, **k):
        raise claude_cli.ErrorClaude("se cayó Chrome")

    assert trabajadores.descargar_una(carpetas, cfg, "licitaciones", 1, f, falla) == "error"
    assert trabajadores.siguiente_libre(carpetas, "licitaciones", "d1")["codigo"] == "1-1-LE26"
    assert "se cayó Chrome" in carpetas.registro.read_text(encoding="utf-8")


# ------------------------------------------------------------ analista
def _lista(carpetas, equipo, codigo, n=1, texto="Bases: plazo 5 días"):
    c = carpetas.agente(equipo, n) / codigo
    c.mkdir(parents=True)
    (c / "texto.txt").write_text(texto, encoding="utf-8")
    (c / "listo").write_text("x")
    return c


def test_analista_alterna_y_escribe(carpetas, cfg, tmp_path):
    elector.elegir([fila("1-1-LE26", pub="2026-12-01 10:00:00"), fila("2-2-LE26", pub="2026-12-02 10:00:00"),
                    fila("4-4-COT26")], carpetas, {}, AHORA)
    for c in ("1-1-LE26", "2-2-LE26"):
        _lista(carpetas, "licitaciones", c)
    _lista(carpetas, "compras_agiles", "4-4-COT26")
    assert trabajadores.siguiente_analisis(carpetas, "a1", None) == ("licitaciones", "2-2-LE26")
    assert trabajadores.siguiente_analisis(carpetas, "a1", "licitaciones") == ("compras_agiles", "4-4-COT26")

    prompts = []

    def ejecutar(cli, prompt, modelo, **kw):
        prompts.append(prompt)
        return "<<<ANALISIS\n# 1-1-LE26 — algo\n\n## Semáforo: 🟡 AMARILLO\nANALISIS>>>"

    carpetas.liberar(carpetas.analisis_tomadas, "2-2-LE26")
    carpetas.liberar(carpetas.analisis_tomadas, "4-4-COT26")
    assert trabajadores.analizar_una(carpetas, cfg, "licitaciones", "1-1-LE26", "EMPRESA", "EJEMPLO", 1, ejecutar)
    assert carpetas.analisis("licitaciones", "1-1-LE26").read_text(encoding="utf-8").startswith("# 1-1-LE26")
    assert leer_json(carpetas.publicados, {})["licitaciones/1-1-LE26"]["estado"] == "por_revisar"
    assert "Bases: plazo 5 días" in prompts[0] and "EMPRESA" in prompts[0]
    assert "1-1-LE26" not in trabajadores.candidatas(carpetas)["licitaciones"]


def test_analista_lee_escaneados_con_read(carpetas, cfg):
    c = _lista(carpetas, "licitaciones", "1-1-LE26")
    (c / "BASES.pdf").write_bytes(b"%PDF")
    escribir_json(c / "resultado.json", {"extraccion": {"escaneados": ["BASES.pdf"]}})
    visto = {}

    def ejecutar(cli, prompt, modelo, **kw):
        visto.update(kw, prompt=prompt)
        return "# 1-1-LE26 — algo"

    assert trabajadores.analizar_una(carpetas, cfg, "licitaciones", "1-1-LE26", "E", "X", 1, ejecutar)
    assert visto["herramientas"] == ["Read"] and visto["dirs"] == [c]
    assert str(c / "BASES.pdf") in visto["prompt"]
    # sin escaneados no se dan herramientas
    trabajadores.analizar_una(carpetas, cfg, "licitaciones", "1-1-LE26", "E", "X", 1,
                              lambda cli, p, m, **kw: visto.update(kw) or "# x")
    escribir_json(c / "resultado.json", {"extraccion": {"escaneados": []}})
    trabajadores.analizar_una(carpetas, cfg, "licitaciones", "1-1-LE26", "E", "X", 1,
                              lambda cli, p, m, **kw: visto.update(kw) or "# x")
    assert visto["herramientas"] is None


def test_analista_rechaza_respuesta_sin_formato(carpetas, cfg):
    _lista(carpetas, "licitaciones", "1-1-LE26")
    ok = trabajadores.analizar_una(carpetas, cfg, "licitaciones", "1-1-LE26", "E", "X", 1,
                                   lambda *a, **k: "No pude leer las bases.")
    assert not ok and not carpetas.analisis("licitaciones", "1-1-LE26").exists()
    assert not (carpetas.analisis_tomadas / "1-1-LE26").exists()


def test_devuelto_vuelve_a_analizarse_con_la_nota(carpetas, cfg):
    _lista(carpetas, "licitaciones", "1-1-LE26")
    carpetas.analisis("licitaciones", "1-1-LE26").write_text("# viejo", encoding="utf-8")
    escribir_json(carpetas.publicados, {"licitaciones/1-1-LE26": {"estado": "devuelto", "nota": "faltan multas"}})
    assert trabajadores.candidatas(carpetas)["licitaciones"] == ["1-1-LE26"]
    prompts = []
    trabajadores.analizar_una(carpetas, cfg, "licitaciones", "1-1-LE26", "E", "X", 1,
                              lambda c, p, m, **k: prompts.append(p) or "# nuevo")
    assert "faltan multas" in prompts[0]
    assert leer_json(carpetas.publicados, {})["licitaciones/1-1-LE26"]["estado"] == "por_revisar"


# ------------------------------------------------------------ director
def test_director_aplica_solo_sobre_por_revisar(carpetas, cfg):
    escribir_json(carpetas.publicados, {
        "licitaciones/1-1-LE26": {"estado": "por_revisar"},
        "licitaciones/2-2-LE26": {"estado": "por_revisar"},
        "licitaciones/3-3-LE26": {"estado": "publicado"},
    })
    salida = ('Revisé todo.\nDECISIONES: {"aprobados": ["licitaciones/1-1-LE26", "licitaciones/3-3-LE26"], '
              '"devueltos": [{"id": "licitaciones/2-2-LE26", "nota": "semáforo sin sustento"}], '
              '"informe": "## Qué necesito de la usuaria\\nNada."}')
    res = director.dirigir(carpetas, cfg, lambda *a, **k: salida)
    assert (res["aprobados"], res["devueltos"]) == (1, 1)
    pub = leer_json(carpetas.publicados, {})
    assert pub["licitaciones/1-1-LE26"]["estado"] == "aprobado"
    assert pub["licitaciones/2-2-LE26"] == {**pub["licitaciones/2-2-LE26"], "estado": "devuelto",
                                             "nota": "semáforo sin sustento"}
    assert pub["licitaciones/3-3-LE26"]["estado"] == "publicado"


def test_director_sin_decisiones_no_cambia_nada(carpetas, cfg):
    escribir_json(carpetas.publicados, {"licitaciones/1-1-LE26": {"estado": "por_revisar"}})
    assert "error" in director.dirigir(carpetas, cfg, lambda *a, **k: "no sé")
    assert leer_json(carpetas.publicados, {})["licitaciones/1-1-LE26"]["estado"] == "por_revisar"


# ------------------------------------------------------------ publicador
@pytest.mark.parametrize("texto", [
    "Proveedor RUT 76.123.456-7", "contacto: compras@municipio.cl", "Fono +56 9 8765 4321",
    "Cuenta corriente N° 123456789", "Domicilio: Los Aromos 123",
])
def test_datos_sensibles_detectados(texto):
    assert publicador.hallazgos_sensibles(texto)


def test_texto_limpio_pasa():
    texto = "# 1-1-LE26\nMonto $3.047.559 con IVA. Entrega en 3 días hábiles. Plazo 07-12-2026 15:00. 12 unidades."
    assert publicador.hallazgos_sensibles(texto) == []


def test_publicador_sube_solo_lo_aprobado_y_limpio(carpetas, cfg, tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    cfg = {**cfg, "repo_publicacion": str(repo), "rama_publicacion": "feature/bot-bases"}
    for codigo, texto in (("1-1-LE26", "# limpio"), ("2-2-LE26", "# con correo a@b.cl"), ("3-3-LE26", "# sin aprobar")):
        carpetas.analisis("licitaciones", codigo).write_text(texto, encoding="utf-8")
    escribir_json(carpetas.publicados, {"licitaciones/1-1-LE26": {"estado": "aprobado"},
                                        "licitaciones/2-2-LE26": {"estado": "aprobado"},
                                        "licitaciones/3-3-LE26": {"estado": "por_revisar"}})
    comandos = []

    def git(cmd, **kw):
        comandos.append(cmd[3:])
        salida = {"branch": "feature/bot-bases\n", "rev-list": "1\n"}.get(cmd[3], "")
        return subprocess.CompletedProcess(cmd, 0, salida, "")

    res = publicador.publicar(carpetas, cfg, git)
    assert res == {"publicados": 1, "rechazados": 1}
    assert (repo / "informes/bases/licitaciones/1-1-LE26.md").exists()
    assert not (repo / "informes/bases/licitaciones/2-2-LE26.md").exists()
    pub = leer_json(carpetas.publicados, {})
    assert pub["licitaciones/1-1-LE26"]["estado"] == "publicado"
    assert pub["licitaciones/2-2-LE26"]["estado"] == "rechazado_seguridad"
    assert ["push", "-q", "origin", "feature/bot-bases"] in comandos
    assert all("--force" not in c and "-f" not in c for c in comandos)
    assert any(c[0] == "commit" and "[skip actions]" in c[-1] for c in comandos)


def test_publicador_no_publica_en_otra_rama(carpetas, cfg, tmp_path):
    cfg = {**cfg, "repo_publicacion": str(tmp_path), "rama_publicacion": "feature/bot-bases"}
    git = lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, "feature/api-mercadopublico\n", "")
    assert publicador.publicar(carpetas, cfg, git)["error"] == "rama"


# ------------------------------------------------------------ ordenador
def test_ordenador(carpetas, cfg, monkeypatch):
    monkeypatch.setenv("BASES_RUT_EMPRESA", "77.777.777-7")
    elector.elegir([fila("1-1-LE26", cierre="2026-12-20 10:00:00")], carpetas, {}, AHORA)
    cat = leer_json(carpetas.catalogo, {})
    for c in ("2-2-LE26", "3-3-LE26"):
        cat[c] = {"codigo": c, "fecha_cierre": "2026-12-01 10:00:00"}
        _lista(carpetas, "licitaciones", c)
    escribir_json(carpetas.catalogo, cat)
    _lista(carpetas, "licitaciones", "1-1-LE26")
    carpetas.analisis("licitaciones", "3-3-LE26").write_text("# análisis", encoding="utf-8")
    vieja = carpetas.raiz / "vencidas" / "9-9-LE26"
    vieja.mkdir()
    (vieja / "movida").write_text((AHORA - timedelta(days=40)).isoformat())

    res = ordenador.ordenar(carpetas, cfg, "Oferta enviada 2-2-LE26", lambda c: ["77777777-7"], AHORA)
    assert res == {"postuladas": 1, "ganadas": 1, "perdidas": 0, "vencidas": 1, "borradas": 1}
    assert (carpetas.raiz / "ganadas" / "2-2-LE26").exists()
    assert (carpetas.raiz / "vencidas" / "3-3-LE26" / "analisis.md").exists()
    assert (carpetas.agente("licitaciones", 1) / "1-1-LE26").exists()  # sigue abierta
    assert not vieja.exists()


# ------------------------------------------------------------ vigilante
def test_vigilante_reinicia_solo_al_pegado(carpetas, cfg):
    def latido(nombre, estado, latido_min, avance_min):
        escribir_json(carpetas.latidos / f"{nombre}.json", {
            "pid": 1, "estado": estado,
            "latido": (AHORA - timedelta(minutes=latido_min)).isoformat(),
            "avance": (AHORA - timedelta(minutes=avance_min)).isoformat()})

    latido("descargador-licitaciones-1", "bajando 1-1-LE26", 20, 20)       # pegado
    latido("descargador-licitaciones-2", "bajando 2-2-LE26", 5, 5)         # sano
    latido("descargador-compras_agiles-1", "sin trabajo", 3, 300)          # esperando, late
    latido("analista-1", "esperando 16 min a que haya carpetas", 25, 25)   # aún en su espera inicial
    latido("analista-2", "sin carpetas por analizar", 40, 300)             # dejó de latir
    reiniciados = []
    vigilante.vigilar(carpetas, cfg, lambda nombre, pid: reiniciados.append(nombre), AHORA)
    assert reiniciados == ["analista-2", "descargador-licitaciones-1"]


def test_topes_de_claude_menores_que_el_vigilante(cfg):
    plazo = cfg["vigilante_sin_avance_min"] * 60
    assert cfg["timeout_descargador_s"] < plazo and cfg["timeout_analista_s"] < plazo
    assert cfg["descargadores"]["licitaciones"] <= cfg["maximo_por_equipo"] <= 3


def test_entorno_limpio_quita_sesion_y_suma_path(monkeypatch):
    monkeypatch.setattr(claude_cli, "path_de_windows", lambda: [r"C:\poppler\bin", r"C:\ya"])
    env = claude_cli.entorno_limpio({"CLAUDECODE": "1", "CLAUDE_CODE_CHILD_SESSION": "1", "CLAUDE_CONFIG_DIR": "c",
                                     "CLAUDE_CODE_OAUTH_TOKEN": "t", "Path": r"C:\ya", "OTRA": "x"})
    assert env == {"CLAUDE_CONFIG_DIR": "c", "CLAUDE_CODE_OAUTH_TOKEN": "t", "Path": r"C:\ya" + __import__("os").pathsep + r"C:\poppler\bin", "OTRA": "x"}


def test_claude_dice_que_bajo_pero_no_llega_nada(carpetas, cfg):
    _preparar_listado(carpetas, "1-1-LE26")
    f = trabajadores.siguiente_libre(carpetas, "licitaciones", "d1")
    ejecutar = lambda *a, **k: 'RESULTADO: {"estado": "ok", "archivos": 5}'  # pulsó «Ver», pero en otro navegador
    assert trabajadores.descargar_una(carpetas, cfg, "licitaciones", 1, f, ejecutar, dormir=lambda s: None) == "sin_archivos"
    assert not (carpetas.agente("licitaciones", 1) / "1-1-LE26").exists()
    assert trabajadores.siguiente_libre(carpetas, "licitaciones", "d2")["codigo"] == "1-1-LE26"  # vuelve a la cola
    assert "no llegó ningún archivo" in carpetas.registro.read_text(encoding="utf-8")


def test_publicador_crea_la_rama_en_el_primer_push(carpetas, cfg, tmp_path):
    cfg = {**cfg, "repo_publicacion": str(tmp_path), "rama_publicacion": "bot/informes-bases"}
    carpetas.analisis("licitaciones", "1-1-LE26").write_text("# limpio", encoding="utf-8")
    escribir_json(carpetas.publicados, {"licitaciones/1-1-LE26": {"estado": "aprobado"}})
    comandos = []

    def git(cmd, **kw):
        comandos.append(cmd[3:])
        codigo = 1 if cmd[3] == "fetch" else 0  # la rama no existe en GitHub
        return subprocess.CompletedProcess(cmd, codigo, "bot/informes-bases\n" if cmd[3] == "branch" else "", "")

    assert publicador.publicar(carpetas, cfg, git) == {"publicados": 1, "rechazados": 0}
    assert ["push", "-q", "-u", "origin", "bot/informes-bases"] in comandos


def test_analista_no_espera_si_ya_hay_carpetas(carpetas, cfg, tmp_path):
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "EMPRESA.md").write_text("E", encoding="utf-8")
    (tmp_path / "bot").mkdir()
    (tmp_path / "bot" / "ejemplo_1072229-51-L126.md").write_text("X", encoding="utf-8")
    esperas = []
    _lista(carpetas, "licitaciones", "1-1-LE26")
    trabajadores.bucle_analista(carpetas, cfg, 1, tmp_path, retraso_min=16, vueltas=1,
                                ejecutar=lambda *a, **k: "# 1-1-LE26 — x", dormir=esperas.append)
    assert 960 not in esperas and carpetas.analisis("licitaciones", "1-1-LE26").exists()


@pytest.mark.parametrize("mensaje", ["You've hit your limit · resets 3am (America/Santiago)",
                                     "Claude AI usage limit reached|1796280000",
                                     "API Error: 429 rate_limit_error"])
def test_detecta_limite_de_uso(mensaje):
    correr = lambda cmd, **kw: subprocess.CompletedProcess(cmd, 1, mensaje.encode(), b"")
    with pytest.raises(claude_cli.ErrorLimite):
        claude_cli.ejecutar("claude", "x", "m", correr=correr)


def test_sin_creditos_libera_y_espera_30_min(carpetas, cfg):
    _preparar_listado(carpetas, "1-1-LE26")
    llamadas, esperas = [], []

    def ejecutar(*a, **k):
        llamadas.append(1)
        raise claude_cli.ErrorLimite("sin créditos o límite de uso: You've hit your limit")

    trabajadores.bucle_descargador(carpetas, {**cfg, "espera_sin_creditos_min": 30, "reinicio_creditos": None},
                                   "licitaciones", 1, vueltas=1, ejecutar=ejecutar, dormir=esperas.append)
    assert abs(esperas[-1] - 30 * 60) <= 60 and len(llamadas) == 1
    assert not (carpetas.tomadas("licitaciones") / "1-1-LE26").exists()       # vuelve a la cola
    assert not (carpetas.agente("licitaciones", 1) / "1-1-LE26").exists()
    estado = leer_json(carpetas.latidos / "descargador-licitaciones-1.json", {})["estado"]
    assert "sin créditos" in estado
    # el vigilante no lo reinicia mientras espera
    assert vigilante.plazo_min(estado, cfg)[1] >= 29 + cfg["vigilante_sin_avance_min"]


def test_analista_espera_que_terminen_las_descargas(carpetas, cfg, tmp_path):
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "EMPRESA.md").write_text("E", encoding="utf-8")
    (tmp_path / "bot").mkdir()
    (tmp_path / "bot" / "ejemplo_1072229-51-L126.md").write_text("X", encoding="utf-8")
    cfg = {**cfg, "analistas_esperan_descargas": True, "analistas_esperan_hasta": 1, "analistas_libres_desde": None}
    elector.elegir([fila(f"{i}-1-LE26") for i in range(1, 5)], carpetas, {}, AHORA)   # 4 en cola
    _lista(carpetas, "licitaciones", "1-1-LE26")                                     # 1 ya bajada
    llamadas = []
    ejecutar = lambda *a, **k: llamadas.append(1) or "# x"
    trabajadores.bucle_analista(carpetas, cfg, 1, tmp_path, vueltas=1, ejecutar=ejecutar, dormir=lambda s: None)
    assert llamadas == []                                                            # 3 pendientes > 1: espera
    assert "espera que terminen las descargas (3 pendientes)" in \
        leer_json(carpetas.latidos / "analista-1.json", {})["estado"]
    assert vigilante.plazo_min(leer_json(carpetas.latidos / "analista-1.json", {})["estado"], cfg)[0] == "latido"
    for c in ("2-1-LE26", "3-1-LE26"):                                               # Haiku avanza
        _lista(carpetas, "licitaciones", c, n=2)
    trabajadores.bucle_analista(carpetas, cfg, 1, tmp_path, vueltas=1, ejecutar=ejecutar, dormir=lambda s: None)
    assert llamadas == [1]                                                           # queda 1 ≤ 1: analiza


def test_director_sin_nada_por_revisar_no_llama_a_claude(carpetas, cfg):
    escribir_json(carpetas.publicados, {"licitaciones/1-1-LE26": {"estado": "publicado"}})
    res = director.dirigir(carpetas, cfg, lambda *a, **k: pytest.fail("no debía llamar a Opus"))
    assert res["por_revisar"] == 0


def test_director_espera_que_terminen_las_descargas(carpetas, cfg):
    cfg = {**cfg, "analistas_esperan_descargas": True, "analistas_esperan_hasta": 0, "analistas_libres_desde": None}
    elector.elegir([fila("9-9-LE26")], carpetas, {}, AHORA)                 # 1 en cola
    escribir_json(carpetas.publicados, {"licitaciones/1-1-LE26": {"estado": "por_revisar"}})
    res = director.dirigir(carpetas, cfg, lambda *a, **k: pytest.fail("no debía llamar a Opus"))
    assert res["espera_descargas"] == 1


def test_reanudador_solo_bloqueos_y_desde_la_hora(carpetas):
    cfg = {"reanudar_bloqueos_desde": "2026-12-03 03:11"}
    assert reanudador.reanudar(carpetas, cfg, datetime(2026, 12, 3, 1, 0)) == "sin detención"
    carpetas.detener_todo("bloqueo en 1-1-LE26 (d1): 403 acceso denegado")
    assert reanudador.reanudar(carpetas, cfg, datetime(2026, 12, 3, 3, 0)).startswith("espera hasta")
    assert carpetas.detenido()
    assert reanudador.reanudar(carpetas, cfg, datetime(2026, 12, 3, 3, 11)) == "reanudado"
    assert not carpetas.detenido()
    carpetas.detener_todo("captcha en 2-2-LE26 (d1)")                       # un captcha real no se reanuda solo
    assert reanudador.reanudar(carpetas, cfg, datetime(2026, 12, 3, 4, 0)).startswith("captcha")
    assert carpetas.detenido()


def test_bloqueo_aislado_salta_y_repetido_detiene(carpetas, cfg):
    _preparar_listado(carpetas, "1-1-LE26", "2-2-LE26")
    bloq = lambda *a, **k: 'RESULTADO: {"estado": "bloqueo", "archivos": 0, "nota": "403"}'
    f = trabajadores.siguiente_libre(carpetas, "licitaciones", "d1")
    assert trabajadores.descargar_una(carpetas, cfg, "licitaciones", 1, f, bloq) == "bloqueo"
    assert not carpetas.detenido()                                           # uno aislado: no detiene
    g = trabajadores.siguiente_libre(carpetas, "licitaciones", "d1")
    assert g["codigo"] != f["codigo"]                                        # la bloqueada se salta
    trabajadores.descargar_una(carpetas, cfg, "licitaciones", 1, g, bloq)    # otra distinta en 15 min
    assert " bloqueo en " in carpetas.detenido()
    assert reanudador.reanudar(carpetas, {}) == "reanudado"


def test_bloqueo_de_compras_agiles_detiene_solo_ese_equipo(carpetas, cfg):
    cfg = {**cfg, "bloqueo_detiene_solo_equipo": ["compras_agiles"]}
    bloq = lambda *a, **k: 'RESULTADO: {"estado": "bloqueo", "archivos": 0, "nota": "ficha vacía"}'
    for codigo in ("1-1-COT26", "2-2-COT26"):
        trabajadores.descargar_una(carpetas, cfg, "compras_agiles", 1, {"codigo": codigo, "url": "u"}, bloq)
    assert not carpetas.detenido()                                           # licitaciones siguen
    assert " bloqueo en 2-2-COT26" in carpetas.detenido_equipo("compras_agiles")
    # los de Compras Ágiles no suman para licitaciones: el primero de licitaciones sigue siendo aislado
    assert not trabajadores.registrar_bloqueo(carpetas, cfg, "8-8-LE26", "licitaciones")
    assert reanudador.reanudar(carpetas, {}) == "compras_agiles: reanudado"
    assert not carpetas.detenido_equipo("compras_agiles")


def test_analistas_libres_desde_la_hora(carpetas):
    elector.elegir([fila(f"{i}-1-LE26") for i in range(1, 20)], carpetas, {}, AHORA)   # 19 en cola
    cfg = {"analistas_esperan_descargas": True, "analistas_esperan_hasta": 5,
           "analistas_libres_desde": "2026-12-03 03:11"}
    assert trabajadores.espera_por_descargas(carpetas, cfg, datetime(2026, 12, 3, 3, 10)) == 19
    assert trabajadores.espera_por_descargas(carpetas, cfg, datetime(2026, 12, 3, 3, 11)) is None


def test_limite_de_claude_informado_como_bloqueo_no_detiene(carpetas, cfg):
    _preparar_listado(carpetas, "1-1-LE26")
    f = trabajadores.siguiente_libre(carpetas, "licitaciones", "d1")
    salida = 'RESULTADO: {"estado": "bloqueo", "archivos": 0, "nota": "Error 429 rate_limit_error (cuota de 5 h agotada)"}'
    assert trabajadores.descargar_una(carpetas, cfg, "licitaciones", 1, f, lambda *a, **k: salida) == "sin_creditos"
    assert not carpetas.detenido()
    assert trabajadores.siguiente_libre(carpetas, "licitaciones", "d2")["codigo"] == "1-1-LE26"


def test_director_revisa_a_lo_mas_10_por_vuelta(carpetas, cfg):
    cfg = {**cfg, "director_max_por_vuelta": 10, "director_max_tandas": 1, "analistas_esperan_descargas": False}
    escribir_json(carpetas.publicados, {f"licitaciones/{i}-1-LE26": {"estado": "por_revisar",
                                                                     "fecha": f"2026-12-03T0{i % 10}:{i:02d}"}
                                        for i in range(1, 16)})
    vistos = {}

    def ejecutar(cli, prompt, modelo, **kw):
        vistos["claves"] = re.findall(r'<analisis id="(licitaciones/\d+-1-LE26)"', prompt)
        todos = [f"licitaciones/{i}-1-LE26" for i in range(1, 16)]
        return "DECISIONES: " + json.dumps({"aprobados": todos, "devueltos": [], "informe": "ok"})

    res = director.dirigir(carpetas, cfg, ejecutar)
    assert len(set(vistos["claves"])) == 10
    assert res["aprobados"] == 10                                      # aunque intente aprobar los 15
    pub = leer_json(carpetas.publicados, {})
    assert sum(v["estado"] == "aprobado" for v in pub.values()) == 10


def test_pausa_de_prefiere_la_del_equipo():
    from radar.bases.trabajadores import pausa_de
    cfg = {"pausa_licitaciones_s": [20, 60], "pausas": {"licitaciones": {"pausa_licitaciones_s": [10, 30]}}}
    assert pausa_de(cfg, "licitaciones", "pausa_licitaciones_s", [1, 2]) == [10, 30]
    assert pausa_de(cfg, "compras_agiles", "pausa_licitaciones_s", [1, 2]) == [20, 60]
    assert pausa_de({}, "licitaciones", "pausa_archivos_s", [1, 10]) == [1, 10]


def test_compra_agil_no_disponible_se_salta_sin_detener(carpetas, cfg):
    _preparar_listado(carpetas, "1-1-COT26", "2-2-COT26")
    vacia = lambda *a, **k: 'RESULTADO: {"estado": "no_disponible", "archivos": 0, "nota": "ficha vacía"}'
    f = trabajadores.siguiente_libre(carpetas, "compras_agiles", "d1")
    assert trabajadores.descargar_una(carpetas, cfg, "compras_agiles", 1, f, vacia) == "no_disponible"
    g = trabajadores.siguiente_libre(carpetas, "compras_agiles", "d1")
    trabajadores.descargar_una(carpetas, cfg, "compras_agiles", 1, g, vacia)
    assert not carpetas.detenido() and not carpetas.detenido_equipo("compras_agiles")
    assert trabajadores.saltada(carpetas, f["codigo"]) and trabajadores.saltada(carpetas, g["codigo"])


def test_analista_jr_haiku_solo_compras_agiles(carpetas, cfg):
    cfg = {**cfg, "analista_jr": {"activo": True, "modelo": "haiku-x", "equipos": ["compras_agiles"]}}
    elector.elegir([fila("1-1-LE26"), fila("4-4-COT26")], carpetas, {}, AHORA)
    _lista(carpetas, "licitaciones", "1-1-LE26")
    _lista(carpetas, "compras_agiles", "4-4-COT26")
    assert trabajadores.perfil_analista(cfg, "jr") == ("haiku-x", ("compras_agiles",))
    modelo, equipos = trabajadores.perfil_analista(cfg, 1)
    assert modelo == cfg["modelos"]["analista"] and equipos == ("licitaciones",)
    assert trabajadores.siguiente_analisis(carpetas, "analista-1", "licitaciones", equipos) == ("licitaciones", "1-1-LE26")
    assert trabajadores.siguiente_analisis(carpetas, "analista-jr", None, ("compras_agiles",)) == ("compras_agiles", "4-4-COT26")
    usados = []
    carpetas.liberar(carpetas.analisis_tomadas, "4-4-COT26")
    assert trabajadores.analizar_una(carpetas, cfg, "compras_agiles", "4-4-COT26", "E", "X", "jr",
                                     lambda cli, p, m, **kw: usados.append(m) or "# 4-4-COT26")
    assert usados == ["haiku-x"]
    assert leer_json(carpetas.publicados, {})["compras_agiles/4-4-COT26"]["analista"] == "analista-jr"
    # sin jr activo, Sonnet hace los dos equipos
    assert trabajadores.perfil_analista({**cfg, "analista_jr": {"activo": False}}, 1)[1] == ("licitaciones", "compras_agiles")


def test_extraer_analisis_tolerante():
    ex = trabajadores.extraer_analisis
    assert ex("<<<ANALISIS\n# T\nx\nANALISIS>>>") == "# T\nx"
    assert ex("Aquí va el análisis:\n\n# T\n## S\nx") == "# T\n## S\nx"
    assert ex("<<<ANALISIS\nprevio\n# T\nx (cortado") == "# T\nx (cortado"
    assert ex("no hay título") is None


# ------------------------------------------------------------ pedido del 03-12 22:15
def test_proximo_reintento_usa_aviso_o_patron():
    cfg = {"reinicio_creditos": {"desde": "2026-12-04 03:00", "cada_horas": 5}, "margen_reinicio_min": 3,
           "espera_sin_creditos_min": 60}
    t = datetime(2026, 12, 3, 22, 5)
    assert trabajadores.proximo_reintento(cfg, "You've hit your 5-hour limit · resets 11:10pm", t) == datetime(2026, 12, 3, 23, 13)
    assert trabajadores.proximo_reintento(cfg, "resets 3am (America/Santiago)", t) == datetime(2026, 12, 4, 3, 3)
    assert trabajadores.proximo_reintento(cfg, "hit your limit", t) == datetime(2026, 12, 4, 3, 3)
    assert trabajadores.proximo_reintento(cfg, "", datetime(2026, 12, 4, 9, 0)) == datetime(2026, 12, 4, 13, 3)
    assert trabajadores.proximo_reintento(cfg, "", datetime(2026, 12, 4, 8, 0)) == datetime(2026, 12, 4, 13, 3)
    sin = {"espera_sin_creditos_min": 60}
    assert trabajadores.proximo_reintento(sin, "", t) == datetime(2026, 12, 3, 23, 5)


def test_devueltos_los_corrige_sonnet(carpetas, cfg):
    cfg = {**cfg, "devueltos_a_sonnet": True,
           "analista_jr": {"activo": True, "modelo": "haiku-x", "equipos": ["compras_agiles"]}}
    for c in ("4-4-COT26", "5-5-COT26"):
        _lista(carpetas, "compras_agiles", c)
        carpetas.analisis("compras_agiles", c).write_text("# viejo", encoding="utf-8")
    escribir_json(carpetas.publicados, {"compras_agiles/4-4-COT26": {"estado": "devuelto", "nota": "x"},
                                        "compras_agiles/5-5-COT26": {"estado": "por_revisar"}})
    extra, sin = trabajadores.devueltos_de_analista(cfg, "jr")
    assert sin and trabajadores.siguiente_analisis(carpetas, "analista-jr", None, ("compras_agiles",), extra, sin) is None
    _, equipos = trabajadores.perfil_analista(cfg, 1)
    extra, sin = trabajadores.devueltos_de_analista(cfg, 1)
    assert trabajadores.siguiente_analisis(carpetas, "analista-1", None, equipos, extra, sin) == ("compras_agiles", "4-4-COT26")


def test_director_entra_solo_con_todo_listo_y_revisa_todo(carpetas, cfg):
    cfg = {**cfg, "director_espera_todo": True, "director_espera_hasta": 0, "analistas_esperan_descargas": False,
           "director_max_por_vuelta": 10}
    _lista(carpetas, "licitaciones", "1-1-LE26")                            # bajada, sin análisis
    escribir_json(carpetas.publicados, {f"licitaciones/{i}-2-LE26": {"estado": "por_revisar"} for i in range(25)})
    no = lambda *a, **k: pytest.fail("no debía llamar a Opus")
    assert "análisis" in director.dirigir(carpetas, cfg, no)["espera"]
    carpetas.analisis("licitaciones", "1-1-LE26").parent.mkdir(parents=True, exist_ok=True)
    carpetas.analisis("licitaciones", "1-1-LE26").write_text("# listo", encoding="utf-8")
    tandas = []

    def ejecutar(cli, prompt, modelo, **kw):
        claves = re.findall(r'<analisis id="(licitaciones/\d+-2-LE26)"', prompt)
        tandas.append(len(set(claves)))
        return "DECISIONES: " + json.dumps({"aprobados": claves[1:], "devueltos": [{"id": claves[0], "nota": "n"}]})

    res = director.dirigir(carpetas, cfg, ejecutar)
    assert tandas == [10, 10, 5] and (res["aprobados"], res["devueltos"]) == (22, 3)


def test_director_con_limite_espera_el_reinicio(carpetas, cfg):
    cfg = {**cfg, "director_espera_todo": True, "analistas_esperan_descargas": False}
    escribir_json(carpetas.publicados, {"licitaciones/1-2-LE26": {"estado": "por_revisar"}})

    def limite(*a, **k):
        raise claude_cli.ErrorLimite("You've hit your limit · resets 11:59pm")

    assert director.dirigir(carpetas, cfg, limite)["error"] == "sin_creditos"
    if trabajadores.ahora().hour < 23:
        assert "espera_creditos" in director.dirigir(carpetas, cfg, lambda *a, **k: pytest.fail("antes del reinicio"))


def test_estado_publico_sin_errores(carpetas):
    (carpetas.raiz / "ESTADO.md").write_text("# Estado\n\n| a | 1 |\n\n## Últimos errores y avisos\n\n- C:\\Users\\x",
                                             encoding="utf-8")
    texto = publicador.estado_publico(carpetas)
    assert "Últimos errores" not in texto and "Users" not in texto and "| a | 1 |" in texto


def test_descargador_de_compras_agiles_apoya_a_licitaciones(carpetas, cfg):
    cfg = {**cfg, "apoyo": {"compras_agiles": "licitaciones"}, "apoyo_agente": 9,
           "navegadores": {"compras_agiles": ["chrome-ca"], "licitaciones": ["chrome-l1"]}}
    _preparar_listado(carpetas, "1-1-LE26")
    vistos = []

    def ejecutar(cli, prompt, modelo, **kw):
        vistos.append(prompt)
        return 'RESULTADO: {"estado": "error", "archivos": 0, "nota": "prueba"}'

    trabajadores.bucle_descargador(carpetas, cfg, "compras_agiles", 1, vueltas=1, ejecutar=ejecutar,
                                   dormir=lambda s: None)
    assert len(vistos) == 1 and "chrome-ca" in vistos[0] and "1-1-LE26" in vistos[0]
    assert str(carpetas.descargas("compras_agiles", 1)) in vistos[0]                 # su propia carpeta
    assert "apoya a licitaciones" in carpetas.registro.read_text(encoding="utf-8")
    # sin apoyo configurado no toma licitaciones
    trabajadores.APOYANDO.clear()
    trabajadores.bucle_descargador(carpetas, {**cfg, "apoyo": {}}, "compras_agiles", 1, vueltas=1,
                                   ejecutar=lambda *a, **k: pytest.fail("no debía bajar"), dormir=lambda s: None)


# ------------------------------------------------------------ cierre (04-12)
def test_descargador_termina_y_se_desactiva(carpetas, cfg):
    from radar.bases import cierre
    cfg = {**cfg, "desactivar_al_terminar": True, "vueltas_vacias_para_terminar": 2, "apoyo": {}}
    apagados = []
    res = trabajadores.bucle_descargador(carpetas, cfg, "licitaciones", 1, vueltas=5, dormir=lambda s: None,
                                         ejecutar=lambda *a, **k: pytest.fail("no hay nada que bajar"),
                                         desactivar=apagados.append)
    assert res == "terminado" and apagados == ["descargador-licitaciones-1"]
    assert "descargador-licitaciones-1" in cierre.terminados(carpetas)


def test_descargador_no_termina_si_quedan_saltadas(carpetas, cfg):
    cfg = {**cfg, "desactivar_al_terminar": True, "vueltas_vacias_para_terminar": 2, "apoyo": {}}
    _preparar_listado(carpetas, "1-1-COT26")
    trabajadores.saltar(carpetas, "1-1-COT26", 12)                         # ficha vacía: vuelve en 12 h
    assert trabajadores.proxima_saltada(carpetas, ("compras_agiles",)) is not None
    apagados, esperas = [], []
    res = trabajadores.bucle_descargador(carpetas, cfg, "compras_agiles", 1, vueltas=4, dormir=esperas.append,
                                         ejecutar=lambda *a, **k: pytest.fail("está saltada"),
                                         desactivar=apagados.append)
    assert res is None and apagados == []                                    # sigue vivo, esperando
    assert esperas and max(esperas) <= cfg.get("espera_sin_trabajo_min", 5) * 60 * 6


def test_descargador_no_termina_si_el_apoyado_esta_en_pausa(carpetas, cfg):
    cfg = {**cfg, "desactivar_al_terminar": True, "vueltas_vacias_para_terminar": 2,
           "apoyo": {"licitaciones": "compras_agiles"}}
    carpetas.detener_equipo("compras_agiles", "bloqueo")
    apagados = []
    res = trabajadores.bucle_descargador(carpetas, cfg, "licitaciones", 1, vueltas=4, dormir=lambda s: None,
                                         ejecutar=lambda *a, **k: pytest.fail("no hay nada que bajar"),
                                         desactivar=apagados.append)
    assert res is None and apagados == []


def test_analistas_no_esperan_si_los_descargadores_terminaron(carpetas, cfg, monkeypatch):
    from radar.bases import cierre
    cfg = {**cfg, "analistas_esperan_descargas": True, "analistas_esperan_hasta": 5, "analistas_libres_desde": None}
    monkeypatch.setattr(trabajadores, "pendientes_descarga", lambda c, e=None: 39)
    assert trabajadores.espera_por_descargas(carpetas, cfg) == 39
    for d in cierre.descargadores_de(cfg, ("licitaciones", "compras_agiles")):
        cierre.terminar(carpetas, d, "prueba", lambda n: None)
    assert trabajadores.espera_por_descargas(carpetas, cfg) is None


def test_analisis_que_falla_dos_veces_se_deja(carpetas):
    _lista(carpetas, "compras_agiles", "9-9-COT26")
    assert trabajadores.candidatas(carpetas)["compras_agiles"] == ["9-9-COT26"]
    trabajadores.anotar_fallo(carpetas, "compras_agiles/9-9-COT26")
    assert trabajadores.candidatas(carpetas)["compras_agiles"] == ["9-9-COT26"]
    trabajadores.anotar_fallo(carpetas, "compras_agiles/9-9-COT26")
    assert trabajadores.candidatas(carpetas)["compras_agiles"] == []


def test_panel_se_genera(carpetas):
    from radar.bases import estado
    _lista(carpetas, "licitaciones", "1-1-LE26")
    estado.escribir_estado(carpetas)
    html = (carpetas.raiz / "PANEL.html").read_text(encoding="utf-8")
    assert "Licitaciones" in html and "<svg" in html and 'http-equiv="refresh"' in html


def test_analistas_terminan_en_orden(carpetas, cfg, tmp_path):
    from radar.bases import cierre
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "EMPRESA.md").write_text("E", encoding="utf-8")
    (tmp_path / "bot").mkdir()
    (tmp_path / "bot" / "ejemplo_1072229-51-L126.md").write_text("X", encoding="utf-8")
    cfg = {**cfg, "desactivar_al_terminar": True, "analistas_esperan_descargas": False, "director_activo": True,
           "devueltos_a_sonnet": True, "descargadores": {"licitaciones": 1, "compras_agiles": 1},
           "analista_jr": {"activo": True, "modelo": "h", "equipos": ["compras_agiles"]}}
    apagados = []
    correr = lambda n: trabajadores.bucle_analista(carpetas, cfg, n, tmp_path, vueltas=1, dormir=lambda s: None,
                                                   desactivar=apagados.append)
    assert correr("jr") is None                                   # Compras Ágiles todavía bajando
    cierre.terminar(carpetas, "descargador-compras_agiles-1", "prueba", lambda n: None)
    assert correr("jr") == "terminado"
    cierre.terminar(carpetas, "descargador-licitaciones-1", "prueba", lambda n: None)
    assert correr(1) is None                                      # espera al director
    escribir_json(carpetas.publicados, {})
    res = director.dirigir(carpetas, {**cfg, "director_espera_todo": True}, lambda *a, **k: pytest.fail("nada"),
                           desactivar=apagados.append)
    assert res.get("terminado")
    assert correr(1) == "terminado"
    assert apagados == ["analista-jr", "director", "analista-1"]


def test_director_no_termina_con_devueltos(carpetas, cfg):
    from radar.bases import cierre
    cfg = {**cfg, "desactivar_al_terminar": True, "analistas_esperan_descargas": False,
           "descargadores": {"licitaciones": 0, "compras_agiles": 0}}
    escribir_json(carpetas.publicados, {"licitaciones/1-1-LE26": {"estado": "devuelto"}})
    assert not director.dirigir(carpetas, cfg, lambda *a, **k: pytest.fail("nada"), desactivar=pytest.fail).get("terminado")
    assert "director" not in cierre.terminados(carpetas)


def test_apoyo_se_apaga_al_final(carpetas, cfg):
    from radar.bases import cierre
    cfg = {**cfg, "desactivar_al_terminar": True, "analistas": 1, "director_activo": True,
           "descargadores": {"licitaciones": 1, "compras_agiles": 0}, "analista_jr": {"activo": False}}
    apagados = []
    assert not cierre.cerrar_apoyo(carpetas, cfg, apagados.append)
    for q in ("descargador-licitaciones-1", "analista-1", "director"):
        cierre.terminar(carpetas, q, "prueba", lambda n: None)
    escribir_json(carpetas.publicados, {"licitaciones/1-1-LE26": {"estado": "aprobado"}})
    assert not cierre.cerrar_apoyo(carpetas, cfg, apagados.append)          # falta subir el aprobado
    escribir_json(carpetas.publicados, {"licitaciones/1-1-LE26": {"estado": "publicado"}})
    assert cierre.cerrar_apoyo(carpetas, cfg, apagados.append)
    assert apagados == list(cierre.APOYO)


def test_ordenar_secciones_pone_bases_primero_y_recorta_formularios():
    from radar.bases.extractor import ordenar_secciones
    texto = ("===== FICHA =====\nficha\n\n===== ACTA_COMISION.pdf =====\nacta\n\n"
             "===== ANEXO_1_DECLARACION_JURADA.docx =====\n" + "x" * 5000 + "\n\n"
             "===== BASES_ADMINISTRATIVAS.pdf =====\nbases\n\n===== OTRO.pdf =====\notro\n")
    res = ordenar_secciones(texto)
    orden = [l for l in res.splitlines() if l.startswith("=====")]
    assert orden[0] == "===== FICHA =====" and orden[1] == "===== BASES_ADMINISTRATIVAS.pdf ====="
    assert orden[2] == "===== OTRO.pdf =====" and "[Formulario recortado" in res and len(res) < 3000


def test_sin_adjuntos_ni_ficha_es_no_disponible(carpetas, cfg):
    _preparar_listado(carpetas, "1-1-COT26")
    f = trabajadores.siguiente_libre(carpetas, "compras_agiles", "d1")
    vacia = lambda *a, **k: 'RESULTADO: {"estado": "sin_adjuntos", "archivos": 0, "nota": ""}'
    assert trabajadores.descargar_una(carpetas, cfg, "compras_agiles", 1, f, vacia) == "no_disponible"
    assert "1-1-COT26" not in carpetas.listas("compras_agiles") and trabajadores.saltada(carpetas, "1-1-COT26")


def test_analista_no_gasta_claude_sin_texto(carpetas, cfg):
    c = _lista(carpetas, "compras_agiles", "4-4-COT26")
    (c / "texto.txt").write_text("\n", encoding="utf-8")
    ok = trabajadores.analizar_una(carpetas, cfg, "compras_agiles", "4-4-COT26", "E", "X", "jr",
                                   lambda *a, **k: pytest.fail("no debe llamar a Claude"))
    assert not ok and not c.exists()                                         # vuelve a la cola de descarga


def test_ocr_pendientes_solo_sin_analizar(carpetas, cfg, monkeypatch):
    hechas = []

    def falso(carpeta, *a):
        hechas.append(carpeta.name)
        return {"leidos": ["B.pdf"], "escaneados": [], "no_leidos": []}

    monkeypatch.setattr(trabajadores, "extraer_carpeta", falso)
    for cod in ("1-1-LE26", "2-2-LE26", "3-3-LE26"):
        c = _lista(carpetas, "licitaciones", cod)
        escribir_json(c / "resultado.json", {"extraccion": {"escaneados": ["B.pdf"] if cod != "3-3-LE26" else []}})
    carpetas.analisis("licitaciones", "2-2-LE26").parent.mkdir(parents=True, exist_ok=True)
    carpetas.analisis("licitaciones", "2-2-LE26").write_text("# ya", encoding="utf-8")
    cuenta = trabajadores.ocr_pendientes(carpetas, cfg, avisar=lambda m: None)
    assert hechas == ["1-1-LE26"] and cuenta["pdf_a_texto"] == 1
    assert leer_json(carpetas.agente("licitaciones", 1) / "1-1-LE26" / "resultado.json", {})["extraccion"]["escaneados"] == []


def test_tope_deja_completas_las_bases():
    from radar.bases.extractor import fin_prioritarias
    t = "===== FICHA =====\nf\n===== BASES.pdf =====\n" + "b" * 90 + "\n===== CDP.pdf =====\nc\n"
    fin = fin_prioritarias(t)
    assert t[:fin].endswith("b" * 90 + "\n") and "CDP" not in t[:fin]


def test_director_en_tres_capas(carpetas, cfg):
    cfg = {**cfg, "analistas_esperan_descargas": False, "director_espera_todo": False,
           "modelos": {**cfg["modelos"], "revisor": "sonnet-x", "director": "opus-x"}}
    bueno = ("# {c} — algo\n\n## Semáforo: 🟡 AMARILLO\n\n## Qué se compra\nx\n## Plazos y lugar de entrega\nx\n"
             "## Garantías\nx\n## Pago\nx\n")
    pub = {}
    for c in ("1-1-LE26", "2-2-LE26", "3-3-LE26"):
        _lista(carpetas, "licitaciones", c)
        carpetas.analisis("licitaciones", c).parent.mkdir(parents=True, exist_ok=True)
        carpetas.analisis("licitaciones", c).write_text(bueno.format(c=c), encoding="utf-8")
        pub[f"licitaciones/{c}"] = {"estado": "por_revisar"}
    carpetas.analisis("licitaciones", "3-3-LE26").write_text("# 3-3-LE26\nsin secciones", encoding="utf-8")
    escribir_json(carpetas.publicados, pub)
    llamadas = []

    def ejecutar(cli, prompt, modelo, **kw):
        ids = re.findall(r'<analisis id="([^"]+)"', prompt)
        llamadas.append((modelo, ids, kw.get("herramientas")))
        if modelo == "sonnet-x":
            return 'DECISIONES: {"aprobados": ["licitaciones/1-1-LE26"], "devueltos": [], ' \
                   '"oportunidades": [{"id": "licitaciones/2-2-LE26", "motivo": "resmas"}]}'
        return 'DECISIONES: {"aprobados": ["licitaciones/2-2-LE26"], "devueltos": [], "informe": "## Mejores 2-2"}'

    res = director.dirigir(carpetas, cfg, ejecutar)
    assert res["auto_devueltos"] == 1                                        # capa 1: sin Claude
    assert llamadas[0] == ("sonnet-x", ["licitaciones/1-1-LE26", "licitaciones/2-2-LE26"], None)
    assert llamadas[1][0] == "opus-x" and llamadas[1][1] == ["licitaciones/2-2-LE26"] and "Grep" in llamadas[1][2]
    p = leer_json(carpetas.publicados, {})
    assert p["licitaciones/1-1-LE26"]["estado"] == "aprobado" and p["licitaciones/2-2-LE26"]["estado"] == "aprobado"
    assert p["licitaciones/3-3-LE26"]["estado"] == "devuelto" and "automática" in p["licitaciones/3-3-LE26"]["nota"]
    assert "2-2" in (carpetas.raiz / "DIRECTOR.md").read_text(encoding="utf-8")


def test_extractor_lee_zip_y_reintenta(tmp_path, monkeypatch):
    import zipfile
    from radar.bases import extractor
    c = tmp_path / "1-1-LE26"
    c.mkdir()
    with zipfile.ZipFile(c / "EETT.zip", "w") as z:
        z.writestr("dentro/especificaciones.txt", "Requisito: casco certificado")
    res = extractor.extraer_carpeta(c)
    texto = (c / "texto.txt").read_text(encoding="utf-8")
    assert "EETT.zip/dentro/especificaciones.txt" in texto and "casco certificado" in texto
    assert res["no_leidos"] == []
    intentos = []
    def falla_una_vez(x):
        intentos.append(x)
        if len(intentos) == 1:
            raise RuntimeError("pasajero")
        return "ok"
    assert extractor._con_reintentos(falla_una_vez, 1, pausa_s=0) == "ok" and len(intentos) == 2


def test_sonnet_espera_solo_licitaciones(carpetas, cfg):
    elector.elegir([fila("1-1-COT26", tipo="Compra Ágil") if "tipo" in fila.__code__.co_varnames else fila("1-1-COT26")]
                   + [fila(f"{i}-9-COT26") for i in range(2, 12)], carpetas, {}, AHORA)
    cfg = {**cfg, "analistas_esperan_descargas": True, "analistas_esperan_hasta": 5, "analistas_libres_desde": None}
    total = trabajadores.pendientes_descarga(carpetas)
    lic = trabajadores.pendientes_descarga(carpetas, ("licitaciones",))
    ca = trabajadores.pendientes_descarga(carpetas, ("compras_agiles",))
    assert total == lic + ca


def test_varios_analistas_jr():
    from radar.bases import cierre, trabajadores
    cfg = {"analista_jr": {"activo": True, "cantidad": 2, "equipos": ["compras_agiles"], "modelo": "h"},
           "modelos": {"analista": "s", "descargador": "h"}}
    assert cierre.nombres_jr(cfg) == ["jr", "jr2"]
    assert cierre.nombres_jr({"analista_jr": {"activo": False, "cantidad": 3}}) == []
    assert trabajadores.perfil_analista(cfg, "jr2") == ("h", ("compras_agiles",))
    assert trabajadores.perfil_analista(cfg, 1)[1] == ("licitaciones",)
    cfg["analista_jr"]["modelos"] = {"jr3": "s"}
    assert trabajadores.perfil_analista(cfg, "jr3") == ("s", ("compras_agiles",))
    assert trabajadores.perfil_analista(cfg, "jr2")[0] == "h"


# ------------------------------------------------------------ prefiltro y lotes (05-12)
def test_prefiltro_reglas():
    from radar.bases import prefiltro
    reglas = {"activo": True, "solo_regulados": True, "monto_minimo": {"compras_agiles": 150000},
              "monto_maximo": {"licitaciones": 30000000}, "plazo_entrega_minimo_dias": 3,
              "regiones_plazo_corto_ok": ["los lagos"], "regiones_excluidas": ["magallanes"]}
    ca = {"region": "Región Metropolitana de Santiago", "monto_estimado": 500000, "plazo_entrega_dias": 5}
    assert prefiltro.motivo(ca, "compras_agiles", reglas) is None
    assert "ISP" in prefiltro.motivo({**ca, "solo_regulados": 1}, "compras_agiles", reglas)
    assert "mínimo" in prefiltro.motivo({**ca, "monto_estimado": 90000}, "compras_agiles", reglas)
    assert "máximo" in prefiltro.motivo({**ca, "monto_estimado": 90000000}, "licitaciones", reglas)
    assert "plazo" in prefiltro.motivo({**ca, "plazo_entrega_dias": 2}, "compras_agiles", reglas)
    assert prefiltro.motivo({**ca, "plazo_entrega_dias": 2, "region": "Región de los Lagos"}, "compras_agiles",
                            reglas) is None
    assert "excluida" in prefiltro.motivo({**ca, "region": "Región de Magallanes y de la Antártica"},
                                          "compras_agiles", reglas)
    # sin dato no se descarta, y apagado no descarta nada
    assert prefiltro.motivo({}, "compras_agiles", reglas) is None
    assert prefiltro.motivo({**ca, "solo_regulados": 1}, "compras_agiles", {**reglas, "activo": False}) is None


def test_prefiltro_descarta_sin_claude_y_el_director_no_lo_ve(carpetas, cfg):
    elector.elegir([fila("1-1-COT26", solo_regulados=1), fila("2-2-COT26")], carpetas, {}, AHORA)
    _lista(carpetas, "compras_agiles", "1-1-COT26")
    _lista(carpetas, "compras_agiles", "2-2-COT26")
    cfg["prefiltro"] = {"activo": True, "solo_regulados": True}
    assert trabajadores.barrer_prefiltro(carpetas, cfg) == 1
    pub = leer_json(carpetas.publicados, {})
    assert pub["compras_agiles/1-1-COT26"]["estado"] == "descartada"
    assert "ISP" in carpetas.analisis("compras_agiles", "1-1-COT26").read_text(encoding="utf-8")
    assert trabajadores.candidatas(carpetas)["compras_agiles"] == ["2-2-COT26"]
    assert not (carpetas.analisis_tomadas / "1-1-COT26").exists()


def test_lote_de_compras_agiles_en_una_llamada(carpetas, cfg):
    codigos = ["1-1-COT26", "2-2-COT26", "3-3-COT26"]
    elector.elegir([fila(c) for c in codigos], carpetas, {}, AHORA)
    for c in codigos:
        _lista(carpetas, "compras_agiles", c, texto=f"Ficha de {c}: 10 resmas")
    largo = _lista(carpetas, "compras_agiles", "9-9-COT26", texto="x" * 20000)   # muy larga: va sola
    cfg.update(analisis_en_lote={"equipos": ["compras_agiles"], "tamano": 5, "max_caracteres_por_compra": 12000,
                                 "max_caracteres_lote": 40000})
    primero = codigos[0]
    assert carpetas.tomar(carpetas.analisis_tomadas, primero, "jr")
    lote = trabajadores.armar_lote(carpetas, cfg, "jr", "compras_agiles", primero, ("compras_agiles",))
    assert sorted(lote) == codigos and largo.name not in lote
    llamadas = []

    def ejecutar(cli, prompt, modelo, **kw):
        llamadas.append(prompt)
        # responde 2 de 3 (el tercero «se le olvida»), uno sin cerrar la marca
        return ("Aquí van:\n<<<ANALISIS 1-1-COT26\n# 1-1-COT26 — Resmas, Puerto Montt (Los Lagos)\n"
                "## Semáforo: 🟢 VERDE\nANALISIS>>>\n\n<<<ANALISIS 2-2-COT26\n# 2-2-COT26 — Resmas\n"
                "## Semáforo: 🔴 ROJO\n")

    hechos = trabajadores.analizar_lote(carpetas, cfg, "compras_agiles", lote, "EMPRESA", "jr", ejecutar)
    assert len(llamadas) == 1 and all(f"Ficha de {c}" in llamadas[0] for c in codigos)
    assert sorted(hechos) == ["1-1-COT26", "2-2-COT26"]
    assert "ROJO" in carpetas.analisis("compras_agiles", "2-2-COT26").read_text(encoding="utf-8")
    assert "VERDE" not in carpetas.analisis("compras_agiles", "2-2-COT26").read_text(encoding="utf-8")
    pub = leer_json(carpetas.publicados, {})
    assert pub["compras_agiles/1-1-COT26"]["estado"] == "por_revisar"
    # el que no volvió queda libre y ya no entra a otro lote: va solo
    assert "3-3-COT26" in trabajadores.candidatas(carpetas)["compras_agiles"]
    assert not list(carpetas.analisis_tomadas.glob("*"))
    assert carpetas.tomar(carpetas.analisis_tomadas, "3-3-COT26", "jr")
    assert trabajadores.armar_lote(carpetas, cfg, "jr", "compras_agiles", "3-3-COT26", ("compras_agiles",)) == {}


def test_lote_no_mezcla_analisis_con_codigo_cambiado(carpetas, cfg):
    for c in ("1-1-COT26", "2-2-COT26"):
        _lista(carpetas, "compras_agiles", c)
    salida = "<<<ANALISIS 1-1-COT26\n# 2-2-COT26 — otra\nANALISIS>>>"
    hechos = trabajadores.analizar_lote(carpetas, cfg, "compras_agiles", {"1-1-COT26": "a", "2-2-COT26": "b"},
                                        "E", "jr", lambda *a, **k: salida)
    assert hechos == []
