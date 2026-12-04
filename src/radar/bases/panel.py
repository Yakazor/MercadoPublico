"""PANEL.html: visualizador local del avance del bot (pedido de la usuaria, 04-12).

Lo escribe Python junto con ESTADO.md (no usa Claude ni gasta créditos). Es un HTML autocontenido, sin
librerías externas, que se recarga solo cada minuto. Queda en la carpeta RadarBases (no se sube a GitHub)."""
from __future__ import annotations

import html
import os
import re
import time
from collections import Counter
from datetime import datetime, timedelta

from .carpetas import EQUIPOS, Carpetas, ahora, leer_json

NOMBRES = {"licitaciones": "Licitaciones", "compras_agiles": "Compras Ágiles"}
ESTADOS_REVISION = [("por_revisar", "Por revisar"), ("devuelto", "Devueltos a Sonnet"), ("aprobado", "Aprobados"),
                    ("publicado", "Publicados"), ("rechazado_seguridad", "Rechazados (datos sensibles)")]
LINEA = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}):\d{2}:\d{2} \| ([^|]+?) \| (\w+) \| (.*)$")


def _e(texto) -> str:
    return html.escape(str(texto))


def _saltadas_activas(carpetas: Carpetas, momento: datetime) -> set[str]:
    activas = set()
    for codigo, hasta in leer_json(carpetas.raiz / "saltadas.json", {}).items():
        try:
            if datetime.fromisoformat(hasta) > momento:
                activas.add(codigo)
        except (TypeError, ValueError):
            pass
    return activas


def _por_hora(carpetas: Carpetas, momento: datetime, horas: int = 24) -> tuple[list[str], dict[str, Counter]]:
    """Descargas y análisis terminados por hora en las últimas `horas`."""
    desde = (momento - timedelta(hours=horas - 1)).strftime("%Y-%m-%d %H")
    claves = [(momento - timedelta(hours=h)).strftime("%Y-%m-%d %H") for h in range(horas - 1, -1, -1)]
    series = {"descargas": Counter(), "analisis": Counter()}
    try:
        with open(carpetas.registro, encoding="utf-8", errors="replace") as f:
            for linea in f:
                m = LINEA.match(linea.strip())
                if not m or m.group(1) < desde:
                    continue
                hora, quien, _, texto = m.groups()
                if quien.startswith("descargador") and re.search(r": \d+ archivos,", texto):
                    series["descargas"][hora] += 1
                elif quien.startswith("analista") and "análisis listo" in texto:
                    series["analisis"][hora] += 1
    except OSError:
        pass
    return claves, series


def _grafico(claves: list[str], series: dict[str, Counter]) -> str:
    ancho, alto, izq, abajo, arriba = 760, 220, 34, 26, 12
    maximo = max([series[s][k] for s in series for k in claves] + [1])
    paso_y = max(1, round(maximo / 4))
    tope = paso_y * (-(-maximo // paso_y))
    banda = (ancho - izq) / len(claves)
    barra = banda * 0.36
    y = lambda v: arriba + (alto - arriba - abajo) * (1 - v / tope)
    partes = [f'<svg viewBox="0 0 {ancho} {alto}" role="img" aria-label="Descargas y análisis por hora">']
    for v in range(0, tope + 1, paso_y):
        partes.append(f'<line x1="{izq}" x2="{ancho}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="grid"/>'
                      f'<text x="{izq - 6}" y="{y(v) + 4:.1f}" class="eje" text-anchor="end">{v}</text>')
    for i, k in enumerate(claves):
        x0 = izq + i * banda + banda * 0.14
        for j, (serie, clase) in enumerate((("descargas", "s1"), ("analisis", "s2"))):
            v = series[serie][k]
            if v:
                partes.append(f'<rect x="{x0 + j * barra:.1f}" y="{y(v):.1f}" width="{barra - 1:.1f}" '
                              f'height="{y(0) - y(v):.1f}" rx="2" class="{clase}">'
                              f'<title>{k[-2:]}:00 — {v} {"descargas" if serie == "descargas" else "análisis"}</title></rect>')
        if i % 3 == 0 or i == len(claves) - 1:
            partes.append(f'<text x="{izq + i * banda + banda / 2:.1f}" y="{alto - 8}" class="eje" '
                          f'text-anchor="middle">{k[-2:]}h</text>')
    partes.append("</svg>")
    return "".join(partes)


def _barra(valor: int, total: int) -> str:
    pct = 0 if total <= 0 else round(100 * valor / total)
    return (f'<div class="barra"><div style="width:{pct}%"></div></div>'
            f'<div class="nota">{valor} de {total} ({pct}%)</div>')


def generar_panel(carpetas: Carpetas, r: dict, momento: datetime | None = None) -> str:
    momento = momento or ahora()
    saltadas = _saltadas_activas(carpetas, momento)
    terminados = leer_json(carpetas.raiz / "terminados.json", {})
    detenido = carpetas.detenido()

    # Equipos
    tarjetas = []
    for e in EQUIPOS:
        d = r["equipos"][e]
        pendientes = leer_json(carpetas.listado(e), {}).get("pendientes", [])
        bajadas_cods = carpetas.carpetas_de(e)
        en_cola = [p["codigo"] for p in pendientes if p["codigo"] not in bajadas_cods]
        saltadas_eq = sum(1 for c in en_cola if c in saltadas)
        por_bajar = len(en_cola) - saltadas_eq
        pausa = carpetas.detenido_equipo(e)
        tarjetas.append(f"""
      <section class="tarjeta">
        <h2>{NOMBRES[e]}{' <span class="chip rojo">en pausa</span>' if pausa else ''}</h2>
        <div class="kpis">
          <div><b>{por_bajar}</b><span>por bajar</span></div>
          <div><b>{d['bajadas']}</b><span>bajadas</span></div>
          <div><b>{d['analizadas']}</b><span>analizadas</span></div>
          <div><b>{saltadas_eq}</b><span>saltadas (ficha vacía)</span></div>
        </div>
        <h3>Descarga</h3>{_barra(d['bajadas'], d['bajadas'] + por_bajar)}
        <h3>Análisis</h3>{_barra(d['analizadas'], d['bajadas'])}
      </section>""")

    # Revisión del director
    pub = r.get("publicados", {})
    revision = "".join(f'<div><b>{pub.get(k, 0)}</b><span>{_e(n)}</span></div>' for k, n in ESTADOS_REVISION)

    # Trabajadores
    filas = []
    latidos = {a.stem: leer_json(a, {}) for a in sorted(carpetas.latidos.glob("*.json"))} if carpetas.latidos.exists() else {}
    for nombre in sorted(set(latidos) | set(terminados)):
        if nombre in terminados:
            filas.append(f'<tr><td>{_e(nombre)}</td><td><span class="chip gris">apagado</span> terminó su trabajo</td>'
                         f'<td>{_e(str(terminados[nombre])[11:16])}</td></tr>')
            continue
        d = latidos[nombre]
        estado = str(d.get("estado", ""))
        try:
            min_latido = (momento - datetime.fromisoformat(d.get("latido", ""))).total_seconds() / 60
        except (TypeError, ValueError):
            min_latido = 999
        if min_latido > 20:
            chip = '<span class="chip rojo">sin señal</span>'
        elif "créditos" in estado or "límite" in estado:
            chip = '<span class="chip amarillo">sin créditos</span>'
        elif estado.startswith(("bajando", "analizando", "revisando")):
            chip = '<span class="chip verde">trabajando</span>'
        else:
            chip = '<span class="chip gris">esperando</span>'
        filas.append(f'<tr><td>{_e(nombre)}</td><td>{chip} {_e(estado)}</td>'
                     f'<td>{_e(str(d.get("latido", ""))[11:16])}</td></tr>')

    # Avisos
    avisos = []
    try:
        with open(carpetas.registro, encoding="utf-8", errors="replace") as f:
            lineas = f.readlines()[-400:]
    except OSError:
        lineas = []
    for linea in [l for l in lineas if "| ERROR |" in l or "| AVISO |" in l][-10:][::-1]:
        m = LINEA.match(linea.strip())
        if m:
            nivel = m.group(3)
            avisos.append(f'<li><span class="chip {"rojo" if nivel == "ERROR" else "amarillo"}">{_e(nivel)}</span> '
                          f'<b>{_e(linea[11:16])}</b> {_e(m.group(2))}: {_e(m.group(4)[:220])}</li>')

    claves, series = _por_hora(carpetas, momento)
    total_d, total_a = sum(series["descargas"].values()), sum(series["analisis"].values())
    estado_general = (f'<span class="chip rojo">DETENIDO</span> {_e(detenido)}' if detenido
                      else '<span class="chip verde">en marcha</span>')

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta http-equiv="refresh" content="60">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Radar de bases — avance</title>
<style>
  :root {{ --fondo:#f6f7f9; --tarjeta:#fff; --texto:#1d2330; --suave:#677085; --borde:#e3e6ec;
          --s1:#2f6fdf; --s2:#e08a1e; --verde:#1f8a4c; --amarillo:#b7791f; --rojo:#c53030; --gris:#8a93a6; }}
  @media (prefers-color-scheme: dark) {{
    :root {{ --fondo:#14171d; --tarjeta:#1d2129; --texto:#e7eaf0; --suave:#9aa3b5; --borde:#2c323d;
            --s1:#5b8ff0; --s2:#f0a443; --verde:#3fb877; --amarillo:#e0a43c; --rojo:#f06363; --gris:#7d8699; }} }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font:15px/1.45 system-ui, "Segoe UI", sans-serif; background:var(--fondo); color:var(--texto); }}
  main {{ max-width:1100px; margin:0 auto; padding:24px 20px 40px; }}
  header {{ display:flex; justify-content:space-between; align-items:baseline; flex-wrap:wrap; gap:8px; }}
  h1 {{ font-size:22px; margin:0; }} h2 {{ font-size:17px; margin:0 0 12px; }}
  h3 {{ font-size:13px; color:var(--suave); font-weight:600; margin:14px 0 4px; }}
  .sub {{ color:var(--suave); font-size:13px; }}
  .grilla {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(320px, 1fr)); gap:16px; margin-top:18px; }}
  .tarjeta {{ background:var(--tarjeta); border:1px solid var(--borde); border-radius:12px; padding:18px; }}
  .ancha {{ margin-top:16px; }}
  .kpis {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(90px, 1fr)); gap:10px; }}
  .kpis div {{ display:flex; flex-direction:column; }}
  .kpis b {{ font-size:26px; font-variant-numeric:tabular-nums; line-height:1.1; }}
  .kpis span {{ color:var(--suave); font-size:12px; }}
  .barra {{ height:10px; background:var(--borde); border-radius:6px; overflow:hidden; }}
  .barra div {{ height:100%; background:var(--s1); border-radius:6px; }}
  .nota {{ color:var(--suave); font-size:12px; margin-top:3px; font-variant-numeric:tabular-nums; }}
  svg {{ width:100%; height:auto; display:block; }}
  .grid {{ stroke:var(--borde); }} .eje {{ fill:var(--suave); font-size:11px; }}
  .s1 {{ fill:var(--s1); }} .s2 {{ fill:var(--s2); }}
  .leyenda {{ display:flex; gap:16px; font-size:13px; color:var(--suave); margin-bottom:6px; }}
  .leyenda i {{ display:inline-block; width:10px; height:10px; border-radius:2px; margin-right:5px; vertical-align:-1px; }}
  table {{ width:100%; border-collapse:collapse; font-size:14px; }}
  td {{ padding:7px 6px; border-top:1px solid var(--borde); vertical-align:top; }}
  td:first-child {{ white-space:nowrap; font-weight:600; }} td:last-child {{ color:var(--suave); white-space:nowrap; }}
  .chip {{ display:inline-block; font-size:11px; font-weight:600; padding:1px 7px; border-radius:10px; color:#fff; }}
  .verde {{ background:var(--verde); }} .amarillo {{ background:var(--amarillo); }}
  .rojo {{ background:var(--rojo); }} .gris {{ background:var(--gris); }}
  button {{ margin-left:8px; font:inherit; font-size:13px; padding:4px 12px; border-radius:8px; cursor:pointer;
            border:1px solid var(--borde); background:var(--tarjeta); color:var(--texto); }}
  button:hover {{ border-color:var(--s1); }}
  ul {{ list-style:none; padding:0; margin:0; font-size:13px; }} li {{ padding:6px 0; border-top:1px solid var(--borde); }}
</style>
</head>
<body><main>
  <header>
    <h1>Radar de bases — avance</h1>
    <div class="sub">{estado_general} · actualizado {momento.strftime('%d-%m-%Y %H:%M')} <span id="hace"></span> · se recarga cada minuto
      <button onclick="location.reload()">⟳ Actualizar</button></div>
  </header>
  <div class="grilla">{''.join(tarjetas)}
  </div>
  <section class="tarjeta ancha">
    <h2>Revisión del director</h2>
    <div class="kpis">{revision}</div>
  </section>
  <section class="tarjeta ancha">
    <h2>Últimas 24 horas</h2>
    <div class="leyenda"><span><i class="s1" style="background:var(--s1)"></i>Descargas ({total_d})</span>
      <span><i style="background:var(--s2)"></i>Análisis ({total_a})</span></div>
    {_grafico(claves, series)}
  </section>
  <section class="tarjeta ancha">
    <h2>Bots</h2>
    <table>{''.join(filas) or '<tr><td>—</td><td>ningún bot activo</td><td></td></tr>'}</table>
  </section>
  <section class="tarjeta ancha">
    <h2>Últimos avisos y errores</h2>
    <ul>{''.join(avisos) or '<li>Sin avisos.</li>'}</ul>
  </section>
</main>
<script>
  const generado = new Date("{momento.isoformat()}");
  const min = Math.round((Date.now() - generado) / 60000);
  if (min >= 5) document.getElementById("hace").textContent = "(hace " + min + " min: ningún bot lo ha actualizado)";
</script>
</body>
</html>
"""


def escribir_panel(carpetas: Carpetas, r: dict) -> None:
    """Se escribe en un temporal y se reemplaza de una vez: el navegador nunca lee una página a medias."""
    destino = carpetas.raiz / "PANEL.html"
    temporal = destino.with_name(f"PANEL.{os.getpid()}.tmp")
    temporal.write_text(generar_panel(carpetas, r), encoding="utf-8")
    for _ in range(5):
        try:
            os.replace(temporal, destino)
            return
        except PermissionError:  # abierto o subiéndose a OneDrive: reintenta un momento
            time.sleep(0.3)
    temporal.unlink(missing_ok=True)
