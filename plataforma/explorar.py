"""Licitaciones y Compras Ágiles abiertas: filtros, tabla y ficha con sus ítems."""
import pandas as pd
import streamlit as st

import comun
import cotizar
import estilo
import manuales
from radar.evaluacion import CONDICIONADO, GO, NO_GO
from radar.plataforma import (AYUDA_MONTO, es_compra_agil, monto_maximo_postular, es_nueva, filtrar, monto_referencial, ranking, solo_emt,
                              soy_emt)
from radar.presupuesto import armar_presupuesto

DECISIONES = [comun.DECISION_CORTA[GO], comun.DECISION_CORTA[CONDICIONADO], comun.DECISION_CORTA[NO_GO],
              comun.SIN_EVALUAR]
OPCIONES_CV = ["Todas", *comun.COMPRA_VENTA.values()]


def licitaciones() -> None:
    _explorar(compra_agil=False)


def compras_agiles() -> None:
    _explorar(compra_agil=True)


def _explorar(compra_agil: bool) -> None:
    prep = comun.datos()
    pre = "ca" if compra_agil else "lic"
    todas = [l for l in prep["licitaciones"] if es_compra_agil(l) == compra_agil]
    if compra_agil:
        estilo.encabezado("Compras Ágiles", marcada="Ágiles", antetitulo="Hasta 100 UTM",
                          subtitulo="Se cotiza el total con IVA y despacho. En el primer llamado solo pueden cotizar "
                                    "empresas de menor tamaño; el plazo de entrega lo fija el comprador.")
        comun.avisar_compras_agiles(prep["meta"])
        emt = soy_emt()
        if not emt:
            st.info("No clasificas como Empresa de Menor Tamaño: solo puedes cotizar en el **2º llamado**. "
                    "Se muestran esas; elige «Todos» en Llamado (Más filtros) para ver también las de 1er llamado.",
                    icon="ℹ️")
    else:
        estilo.encabezado("Licitaciones abiertas", marcada="abiertas", antetitulo="Tus rubros",
                          subtitulo="Las bases y anexos están en la ficha de Mercado Público (la API no los entrega).")

    a, b, c = st.columns([2, 1.4, 1.6], vertical_alignment="bottom")
    texto = a.text_input("Buscar", placeholder="código, nombre, organismo o producto", key=f"{pre}_texto")
    decisiones = b.multiselect("Decisión", DECISIONES, key=f"{pre}_decision", placeholder="Todas",
                               help="GO / NO GO con tus supuestos (⚙️ Supuestos). ⚪ = todavía sin precios para "
                                    "evaluar: ingresa cotizaciones o activa «Estimar con OC del Estado».")
    cv_txt = c.segmented_control("Compra y venta directa", OPCIONES_CV, default="Todas", required=True,
                                 key=f"{pre}_cv", help=comun.AYUDA_COMPRA_VENTA)
    with st.expander("Más filtros"):
        b, c = st.columns(2)
        rubros = b.multiselect("Rubro", sorted({l["rubro_nombre"] for l in todas if l.get("rubro_nombre")}),
                               key=f"{pre}_rubros", placeholder="Todos")
        regiones = c.multiselect("Región", sorted({l["region"] for l in todas if l.get("region")}),
                                 key=f"{pre}_regiones", placeholder="Todas")
        a, b, c, d = st.columns(4)
        max_dias = a.slider("Cierra en máximo (días)", 0, 30, 30, key=f"{pre}_dias")
        monto_min = b.number_input("Monto mínimo ($)", 0, step=100_000, key=f"{pre}_min")
        monto_max = c.number_input("Monto máximo ($)", 0, value=monto_maximo_postular() if compra_agil else 0,
                                   step=100_000, key=f"{pre}_max",
                                   help="0 = sin tope. Las que no informan monto se muestran igual.")
        if monto_min and monto_max and monto_min > monto_max:
            st.warning("El monto mínimo es mayor que el máximo: no se aplica el filtro de monto. Corrige uno de los dos.")
            monto_min = monto_max = 0
        solo_precios = d.toggle("Solo con precios de tiendas", key=f"{pre}_precios")
        nuevas_primero = d.toggle("Más nuevas primero", key=f"{pre}_nuevas",
                                  help="🆕 = apareció en el radar hoy o ayer. Sin esto, la tabla va por fecha de cierre.")
        plazo = llamado = None
        if compra_agil:
            a, b, _ = st.columns([1, 1, 2])
            plazo_txt = a.selectbox("Entrega en máximo", ["Cualquiera", "2 días", "5 días", "10 días", "30 días"],
                                    key="ca_plazo")
            plazo = None if plazo_txt == "Cualquiera" else int(plazo_txt.split()[0])
            llamado_txt = b.segmented_control("Llamado", ["Todos", "1º", "2º"], default="Todos" if emt else "2º",
                                              key="ca_llamado",
                                              help="1º llamado: solo empresas de menor tamaño. 2º: cualquiera.")
            llamado = {"1º": 1, "2º": 2}.get(llamado_txt)

    lista = filtrar(todas, texto=texto, rubros=rubros, regiones=regiones, max_dias=max_dias if max_dias < 30 else None,
                    monto_min=monto_min or None, monto_max=monto_max or None,
                    con_precios=set(prep["mercado"]) if solo_precios else None, plazo_max=plazo, llamado=llamado,
                    nuevas_primero=nuevas_primero)
    rk = ranking(prep, comun.supuestos(), comun.margen(), comun.otros(), comun.estimar_oc(), comun.cotizaciones())
    evaluadas = {l["codigo"]: comun.DECISION_CORTA[e.decision] for l, _, e in rk}
    cv = comun.compra_venta_por_codigo()
    if decisiones:
        lista = [l for l in lista if evaluadas.get(l["codigo"], comun.SIN_EVALUAR) in decisiones]
    if cv_txt != "Todas":
        estado = next(k for k, v in comun.COMPRA_VENTA.items() if v == cv_txt)
        lista = [l for l in lista if cv.get(l["codigo"], (None, ""))[0] is estado]
    bloqueadas = compra_agil and not soy_emt()   # 🚫 = 1er llamado: sin EMT no se puede cotizar
    con_precio = sum(1 for l in lista if l["codigo"] in evaluadas)
    con_decision = sum(1 for l in lista if evaluadas.get(l["codigo"], comun.SIN_EVALUAR) != comun.SIN_EVALUAR)
    sin_monto = sum(1 for l in lista if l.get("monto_estimado") is None) if (monto_min or monto_max) else 0
    hoy = pd.Timestamp.now(tz="America/Santiago").date()
    nuevas = sum(1 for l in lista if es_nueva(l, hoy))
    resumen, cambio = st.columns([5, 1.3], vertical_alignment="center")
    vista = cambio.segmented_control("Vista", ["Tarjetas", "Tabla"], default="Tarjetas", required=True,
                                     key=f"{pre}_vista", label_visibility="collapsed")
    resumen.caption(f"{len(lista)} de {len(todas)} abiertas · {nuevas} 🆕 nuevas (hoy o ayer) · "
               f"{comun.evaluadas_texto(con_precio, con_precio)}, "
               f"{con_decision} con decisión (las demás: ⚪ falta precio). "
               + (f"Incluye {sin_monto} sin monto informado (el filtro de monto no las descarta). " if sin_monto else "")
               + "💲 = tiene precios de tiendas. "
               + ("🚫 = 1er llamado, no puedes cotizarla. " if bloqueadas else "")
               + ("«Ver detalle» abre el organismo, los ítems y el link a Mercado Público." if vista == "Tarjetas" else
                  "Marca la casilla a la izquierda de una fila para ver el detalle, con el organismo, los ítems y el "
                  "link a Mercado Público."))
    if not lista:
        primeras = [l for l in todas if l.get("llamado") == 1]
        if compra_agil and llamado == 2 and primeras:
            st.info(f"Ninguna Compra Ágil del 2º llamado ahora. Hay {len(primeras)} de 1er llamado (solo para "
                    "empresas de menor tamaño: puedes verlas, pero no cotizarlas).", icon="ℹ️")
            st.button("Ver las de 1er llamado", icon="👀", key="ver_primeras_ca",
                      on_click=lambda: st.session_state.update(ca_llamado="Todos"))
        else:
            st.info("Sin resultados con esta búsqueda y estos filtros. Prueba con menos palabras o quita filtros "
                    "(Decisión, Compra y venta directa, Más filtros).", icon="🔍")
        return
    if vista == "Tarjetas":
        _tarjetas(lista, prep, {l["codigo"]: e.decision for l, _, e in rk}, pre, bloqueadas)
        return
    filas = []
    utm = comun.supuestos().get("utm")
    for l in lista:
        marca = ("🆕 " if es_nueva(l, hoy) else "") + ("🚫 " if bloqueadas and solo_emt(l) else "") \
            + ("💲 " if l["codigo"] in prep["mercado"] else "")
        monto, origen = monto_referencial(l, prep["items"].get(l["codigo"]), utm)
        fila = {"Código": l["codigo"], "Nombre": marca + (l.get("nombre") or ""),
                "Decisión": evaluadas.get(l["codigo"], comun.SIN_EVALUAR),
                "Compra-venta": comun.COMPRA_VENTA[cv.get(l["codigo"], (None, ""))[0]]}
        if not compra_agil:
            fila["Organismo"] = l.get("organismo")
        fila |= {"Región": comun.region_corta(l.get("region")), "Monto ($)": comun.pesos(monto), "Origen": origen,
                 "Cierre": pd.to_datetime(l.get("fecha_cierre")), "Días": l.get("dias_restantes")}
        if compra_agil:
            fila |= {"Entrega": l.get("plazo_entrega_dias"), "Llamado": l.get("llamado")}
        filas.append(fila)
    # Anchos fijos: la tabla cabe en una pantalla de notebook (1366 px, menú arriba: ~1.200 px útiles).
    comunes = {"Decisión": 140, "Compra-venta": 105, "Región": 105, "Origen": 70, "Cierre": 110, "Días": 50}
    anchos = ({"Código": 150, "Nombre": 195, "Monto ($)": 90, "Entrega": 70, "Llamado": 60} if compra_agil else
              {"Código": 125, "Nombre": 215, "Organismo": 140, "Monto ($)": 95}) | comunes
    config = {col: st.column_config.TextColumn(width=ancho) for col, ancho in anchos.items()}
    config["Compra-venta"] = st.column_config.TextColumn(width=anchos["Compra-venta"], help=comun.AYUDA_COMPRA_VENTA)
    config["Decisión"] = st.column_config.TextColumn(width=anchos["Decisión"], help=comun.AYUDA_DECISION)
    config["Origen"] = st.column_config.TextColumn(width=anchos["Origen"], help=AYUDA_MONTO)
    config |= {
        "Monto ($)": st.column_config.NumberColumn(format="localized", width=anchos["Monto ($)"], help=AYUDA_MONTO),
        "Cierre": st.column_config.DatetimeColumn(format="DD-MM HH:mm", width=anchos["Cierre"]),
        "Días": st.column_config.NumberColumn(width=anchos["Días"], help="Días que faltan para el cierre"),
    }
    if compra_agil:
        config |= {"Entrega": st.column_config.NumberColumn(format="%g d", width=anchos["Entrega"],
                                                            help="Días para entregar desde la orden de compra"),
                   "Llamado": st.column_config.NumberColumn(width=anchos["Llamado"],
                                                            help="1 = solo empresas de menor tamaño; 2 = todas")}
    evento = st.dataframe(
        pd.DataFrame(filas), hide_index=True, on_select="rerun", selection_mode="single-row", key=f"{pre}_tabla",
        height=420, column_config=config, placeholder="—")
    # La selección queda guardada aunque la lista cambie (filtros, datos recién publicados): un
    # índice que ya no existe no abre nada.
    if evento.selection.rows and evento.selection.rows[0] < len(lista):
        ficha(lista[evento.selection.rows[0]], prep)


POR_PAGINA = 12


def _tarjetas(lista: list[dict], prep: dict, decisiones: dict, pre: str, bloqueadas: bool) -> None:
    """Las abiertas en tarjetas, de a 12 («Mostrar más»). «Ver detalle» abre la ficha en una ventana."""
    # Claves sin el prefijo «lic_»/«ca_»: app.py reasigna esas y Streamlit no deja asignar un botón.
    cuantas = st.session_state.get(f"mostrar_{pre}", POR_PAGINA)
    elegida = estilo.grilla(lista[:cuantas], prep, decisiones, pre, bloquear_emt=bloqueadas)
    if len(lista) > cuantas:
        st.button(f"Mostrar más ({len(lista) - cuantas} restantes)", key=f"mas_{pre}", width="stretch",
                  on_click=lambda: st.session_state.update({f"mostrar_{pre}": cuantas + POR_PAGINA}))
    if elegida:
        _ventana(elegida, prep)


@st.dialog("Detalle", width="large")
def _ventana(lic: dict, prep: dict) -> None:
    ficha(lic, prep)


def ficha(lic: dict, prep: dict) -> None:
    codigo = lic["codigo"]
    with st.container(border=True):
        st.subheader(f"{codigo} · {lic.get('nombre')}")
        st.caption(" · ".join(x for x in (lic.get("organismo"), lic.get("region"), lic.get("comuna")) if x))
        k = st.columns(4)
        monto, origen = monto_referencial(lic, prep["items"].get(codigo), comun.supuestos().get("utm"))
        k[0].metric("Monto estimado" if lic.get("monto_estimado") else f"Monto ({origen or 'sin dato'})",
                    comun.clp(monto) if monto else "—", help=AYUDA_MONTO)
        k[1].metric("Cierre", comun.fecha_hora(lic.get("fecha_cierre"), corta=True))
        k[2].metric("Días al cierre", comun.dias_texto(lic.get("dias_restantes")))
        if es_compra_agil(lic):
            plazo = lic.get("plazo_entrega_dias")
            k[3].metric("Plazo de entrega", f"{plazo:g} días" if plazo is not None else "—",
                        help="Desde que aceptas la orden de compra.")
            if lic.get("direccion_entrega"):
                st.markdown(f"**Entrega en:** {lic['direccion_entrega']}")
            if solo_emt(lic) and not soy_emt():
                st.error("🚫 **No puedes cotizar esta Compra Ágil:** es de 1er llamado, solo para empresas de menor "
                         "tamaño (EMT), y tu ficha de proveedor dice que no clasificas. Si nadie oferta, el organismo "
                         "puede abrir un 2º llamado para todos.")
            elif lic.get("llamado") == 1:
                st.info("Primer llamado: solo pueden cotizar empresas de menor tamaño (Mipymes).")
        else:
            k[3].metric("Tipo", lic.get("tipo") or "—")
        st.markdown(f"**Rubro:** {lic.get('rubro_nombre') or '—'} · **Palabras detectadas:** "
                    f"{lic.get('palabras_detectadas') or '—'}")
        estado, motivo = comun.compra_venta_por_codigo().get(codigo, (None, "Sin datos de sus ítems"))
        st.markdown(f"**Compra y venta directa:** {comun.COMPRA_VENTA[estado]} — {motivo}.")
        if lic.get("alertas_regulatorias"):
            st.warning(f"Requiere registro ISP: {lic['alertas_regulatorias']}.")

        items = prep["items"].get(codigo, [])
        st.markdown(f"**Ítems ({len(items)})**")
        if items:
            st.dataframe(pd.DataFrame([{
                "Línea": it.get("linea"), "Producto": it.get("producto"), "Descripción": it.get("descripcion"),
                "Cantidad": it.get("cantidad"), "Unidad": it.get("unidad"),
                "Pagado Estado": comun.numero_texto(it.get("ref_mediana")),
                "N° OC": comun.numero_texto(it.get("ref_n_ordenes")),
            } for it in items]), hide_index=True, column_config={
                "Línea": st.column_config.NumberColumn(width=50),
                "Producto": st.column_config.TextColumn(width=170),
                "Descripción": st.column_config.TextColumn(width=270),
                "Cantidad": st.column_config.NumberColumn(format="%g", width=75),
                "Unidad": st.column_config.TextColumn(width=65),
                "Pagado Estado": st.column_config.TextColumn(
                    alignment="right", width=110,
                    help="Mediana del precio unitario neto en órdenes de compra de productos parecidos"),
                "N° OC": st.column_config.TextColumn(alignment="right", width=60, help="Órdenes de compra comparadas")},
                placeholder="—")
        else:
            st.caption("El radar no trae los ítems de esta licitación: revísalos en la ficha.")

        mercado = prep["mercado"].get(codigo, [])
        if mercado:
            # ⭐ = la opción que usa el presupuesto en esa línea: la más barata entre las iguales o
            # equivalentes (una «aproximada» solo si no hay otra).
            # La misma tienda y link pueden repetirse (página de categoría): el precio desempata.
            def opcion(linea, tienda, url, precio) -> tuple:
                return linea, tienda, url, round(float(precio or 0), 2)
            elegidas = {opcion(f["linea"], f["tienda"], f.get("url"), f.get("costo_unitario_neto"))
                        for f in armar_presupuesto(items, mercado)["items"] if f.get("tienda")}
            def mejor(op: dict) -> bool:
                return opcion(op.get("linea"), op.get("tienda"), op.get("url"), op.get("precio_unitario_neto")) in elegidas
            con_precio = {op.get("linea") for op in mercado}
            faltan = [str(it.get("linea")) for it in items if it.get("linea") not in con_precio]
            st.markdown(f"**Precios de tiendas** ({len(mercado)} opciones · ⭐ = mejor proveedor de la línea)")
            st.dataframe(pd.DataFrame([{
                "Mejor": "⭐" if mejor(op) else "",
                "Línea": op.get("linea"), "Tienda": op.get("tienda"), "Producto": op.get("producto_mercado"),
                "Precio neto": comun.pesos(op.get("precio_unitario_neto")), "Coincidencia": op.get("coincidencia"),
                "Verificado": bool(op.get("verificado")), "Link": op.get("url"),
            } for op in sorted(mercado, key=lambda o: (o.get("linea") or 0, not mejor(o),
                                                       o.get("precio_unitario_neto") or 0))]),
                hide_index=True, column_config={
                    "Mejor": st.column_config.TextColumn(width=50),
                    "Línea": st.column_config.NumberColumn(width=50),
                    "Tienda": st.column_config.TextColumn(width=110),
                    "Producto": st.column_config.TextColumn(width=250),
                    "Precio neto": st.column_config.NumberColumn(format="localized", width=100,
                                                                 help="Precio unitario sin IVA"),
                    "Coincidencia": st.column_config.TextColumn(width=100),
                    "Verificado": st.column_config.CheckboxColumn(width=80),
                    "Link": st.column_config.LinkColumn(display_text="Ver", width=50)}, placeholder="—")
            if faltan:
                st.caption(f"Sin precio de tiendas: línea{'s' if len(faltan) > 1 else ''} {', '.join(faltan)}. "
                           "Cotízalas con un proveedor o pídele a Claude que las busque.")
        elif items:
            comun.pedir_precios(codigo, es_compra_agil(lic))

        pdfs = manuales.pdfs_de(codigo)
        if pdfs:
            st.markdown("**Informes en PDF**")
            for col, (tipo, ruta) in zip(st.columns(len(pdfs)), pdfs):
                with col:
                    manuales.descarga(tipo, ruta, clave=f"pdf_{codigo}_{ruta}", icon="📥", width="stretch")

        a, b, c = st.columns(3)
        if a.button("Evaluar GO / NO GO", icon="📊", type="primary", width="stretch", key=f"evaluar_{codigo}"):
            comun.ir_a("evaluacion", codigo)
        # La clave no puede empezar con «oc_»: app.py conserva esas claves reasignándolas y Streamlit no
        # deja asignar el valor de un botón (StreamlitValueAssignmentNotAllowedError).
        if b.button("Orden de compra al proveedor", icon="🧾", width="stretch", key=f"abrir_oc_{codigo}"):
            comun.ir_a("orden", codigo)
        c.link_button("Abrir en Mercado Público", lic.get("url") or "", icon="🔗", width="stretch")

        # Al final: si Claude tiene que buscar proveedores (1 a 2 minutos), lo de arriba ya se ve.
        cotizar.seccion(lic, items, mercado)
