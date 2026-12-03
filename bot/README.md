# Investigación: un bot que revise cada licitación

> **03-12-2026: etapa 1 construida** (descargar y analizar), rama `feature/bot-bases`. Cómo instalarla y operarla:
> `bot/OPERACION.md`. Lo de abajo es la investigación que la originó.

> **Actualización 02-12-2026 (noche):** desde el PC de la usuaria sí se bajan los anexos sin tocar el captcha
> (botón «Ver» de cada fila) y se pueden cotizar precios en tiendas con Claude en Chrome. Ver
> `INVESTIGACION_PC.md`, el ejemplo `ejemplo_1072229-51-L126.md` y el prompt para construirlo,
> `PROMPT_CONSTRUCCION.md`.

**Estado: solo investigación (pedido del 02-12-2026: «no crees ningún bot, estamos en modo de
investigación»).** Aquí queda lo que se descubrió, para decidir después si se construye algo.

La idea: que un bot entre a cada licitación, lea las bases y anexos, verifique valores y diga si es
factible postular. Lo que ya hace el sistema (radar, precios, presupuestos, GO / NO GO) está en
`README.md` y `.claude/RUTINA.md`. Lo que falta es **leer las bases**, y para eso primero hay que
**conseguir los PDF**.

## 1. ¿Se pueden descargar solas las bases?

Pruebas hechas desde GitHub Actions (que sí tiene salida a mercadopublico.cl) con
`bot/sondeo_bases.py` y el workflow «Investigación bases (sondeo)», rama `prueba/descargar-bases`,
corridas 46995330371 a 46996295710 (02-12-2026).

| Vía | Resultado |
|---|---|
| API de Mercado Público (v1, la del radar) | No entrega adjuntos. Ya se sabía. |
| Ficha web de la licitación (`DetailsAcquisition.aspx`) | Abre (HTTP 200) y trae el link a «Ver anexos» (`ViewAttachment.aspx?enc=…`). |
| Página «Ver anexos» | Abre, pero llega **vacía**: la lista de archivos se pide después con `ViewAttachment.aspx?ajax=1`, enviando un **token de Google reCAPTCHA Enterprise**. **No se puede descargar con un programa sin eludir el reCAPTCHA, y eso no se hace**: es una protección puesta a propósito contra descargas automáticas. `ViewAttachmentLC.aspx` responde vacío. |
| API de datos abiertos OCDS (`api.mercadopublico.cl/APISOCDS/OCDS/tender/{código}`, sin ticket) | Responde, pero **sin documentos**: el `tender` trae título, descripción, ítems, plazos y monto, no `documents`. En licitaciones ya adjudicadas trae además **`bids` y `tenderers`** (quiénes ofertaron). |
| Compra Ágil, API v2 (detalle) | Trae un campo **`documentos`** con `id` y `nombre` (p. ej. «Ficha Cotización_sc51420.pdf»), pero no la descarga. Cuatro rutas probadas para bajarlo (`/v2/compra-agil/{código}/documentos/{id}` y variantes) no existen («Missing Authentication Token» = ruta desconocida). |
| Compra Ágil, ficha web (`buscador.mercadopublico.cl`) | Responde **HTTP 403** a un programa. |

**Conclusión:** hoy no hay una forma permitida de que un programa descargue solo las bases. Las
opciones legítimas son:

1. **Tú las descargas** en tu navegador (unos 2 minutos por licitación) y las subes; Claude las lee
   desde GitHub. Es lo más simple y no depende de nadie.
2. **Claude en Chrome en tu computador**, con tu sesión y contigo presente, licitación por licitación.
   Es un navegador real manejado por ti; no sirve para cientos al día y no conviene usarlo como robot.
3. **Pedir acceso oficial a ChileCompra** (Mesa de Ayuda 600 0061 211 o el portal de desarrolladores
   de la API): preguntar si existe una vía para obtener adjuntos con el ticket. Si existe, se automatiza
   sin problema.

## 2. Lo que sí se puede automatizar sin las bases

- **Competencia (nuevo hallazgo):** la API OCDS trae, para licitaciones adjudicadas, quiénes ofertaron
  (`tenderers`) y sus ofertas (`bids`). Sirve para ver quién gana compras parecidas a las tuyas y a qué
  precio. No requiere reCAPTCHA ni ticket.
- **Factibilidad básica:** monto, plazo de cierre, región, rubro, llamado (EMT) y si es compra y venta
  directa: ya lo hace el radar.
- **Nombres de documentos de Compra Ágil:** la API v2 dice qué archivos tiene cada compra (sin bajarlos):
  sirve para avisar «esta Compra Ágil tiene especificaciones en un PDF».

## 3. OCR

Solo aplica una vez que se tienen los PDF. Es factible y gratis en GitHub Actions (`ocrmypdf` con
Tesseract en español) para los PDF escaneados: deja el texto buscable y más barato de leer para Claude.
Claude también puede leer un PDF escaneado directamente como imagen, pero gasta más y se equivoca más.

## 4. ¿Y n8n?

n8n es otra herramienta para encadenar pasos (como GitHub Actions o Zapier). **No resuelve el problema
de fondo:** el reCAPTCHA y el 403 bloquean igual a n8n. Hoy GitHub Actions ya cumple ese papel gratis y
con todo el código del radar; n8n agregaría un servidor o suscripción que mantener. Tendría sentido solo
si se quisiera conectar muchos servicios sin código (correo, planillas, WhatsApp), no para descargar bases.

## 5. Próximos pasos posibles (no hechos)

- Preguntar a ChileCompra por acceso oficial a los adjuntos.
- Probar el análisis de competencia con OCDS en 3 licitaciones parecidas a las tuyas.
- Si se decide la opción 1: botón «Subir bases» en la ficha de la plataforma, lectura con Claude y
  semáforo de factibilidad.
