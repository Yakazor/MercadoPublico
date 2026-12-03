# Investigación 2: bases y precios desde el PC de la usuaria (02-12-2026)

**Modo investigación: no se construyó nada.** Lo construye otro agente con `bot/PROMPT_CONSTRUCCION.md`.
Antecedentes: `bot/README.md` (investigación 1) y la entrada «Diseño acordado: bases en el PC» de `.claude/AVANCES.md`.

## 1. El PC (DESKTOP-48737IG, Windows 11)

| Herramienta | Estado |
|---|---|
| Git 2.55, Python 3.12 | ✅ |
| Claude en Chrome | ✅ conectado (sin sesión iniciada en Mercado Público; no hace falta) |
| `pdftotext` | ✅ viene con Git: `C:\Program Files\Git\mingw64\bin\pdftotext.exe` |
| CLI `claude` en el PATH | ❌ Solo está el de la app de escritorio, en una ruta que cambia con cada versión (`AppData\Local\Claude-Data\…\claude-code\<versión>\claude.exe`). Para el Programador de tareas: instalar `irm https://claude.ai/install.ps1 \| iex` |
| `gh` | ❌ `winget install --id GitHub.cli` y luego `gh auth login` |
| Tesseract (OCR) | ❌ opcional: `winget install --id UB-Mannheim.TesseractOCR` |
| Clon del repo | El antiguo `Proyectos\MercadoPublico` tiene otra historia (el remoto se reescribió). Clon nuevo: `Proyectos\Radar`. Git no tenía `user.name` ni `user.email`: se puso «Claude» solo en ese clon |

## 2. Descargar anexos: SÍ se puede, sin tocar el captcha

Probado con 1072229-51-L126 (11 de 11 archivos):

1. Ficha: `https://www.mercadopublico.cl/Procurement/Modules/RFB/DetailsAcquisition.aspx?idlicitacion=<código>`
   carga sin captcha. El texto de la ficha (líneas, cantidades, fechas) sale con `get_page_text`.
2. El ícono «Ver adjuntos» (`#imgAdjuntos`) abre una **ventana emergente fuera del grupo de pestañas de
   Claude** (no se ve ni se maneja). Solución: leer la URL de su `onclick` (`open('../Attachment/ViewAttachment.aspx?enc=…')`)
   y navegar a ella en la misma pestaña. Redirige a `ViewAttachmentLC.aspx` con la tabla de anexos.
3. Abajo hay un **captcha de imagen visible** que protege solo «Descargar seleccionados» (varios archivos
   juntos). **No se usa, no se resuelve y no se intenta eludir, tampoco con OCR.** El sistema de permisos de
   Claude además bloquea inspeccionar el código del captcha.
4. El botón **«Ver» de cada fila** (`input` con nombre «Ver Anexo») **descarga el archivo directo** a
   `%USERPROFILE%\Downloads`, sin captcha. Se hizo con pausas al azar de 1 a 10 s.
5. Los nombres llegan con `_` en vez de espacios (`ANEXO_N_6_OFERTA_ECONOMICA_...DOCX`). Para moverlos, comparar
   la carpeta Descargas antes y después (por fecha de modificación); esperar a que no queden `.crdownload`.
6. Si algún día «Ver» pide captcha: detenerse, registrar y avisar (regla de la usuaria).

## 2b. Compras Ágiles: también se pueden bajar

Probado con 3659-255-COT26 (insumos veterinarios, Chillán Viejo, $400.000): desde Chrome la ficha
`buscador.mercadopublico.cl/ficha?code=<código>` **sí carga** (el 403 de la investigación 1 era para programas);
tarda ~10 s en dibujarse. La fila «Adjuntos» trae links (`TERMINOS DE REFERENCIA.pdf`) que se descargan con un
clic, **sin captcha**. El archivo llegó como `TERMINOS DE REFERENCIA (1).pdf` porque ya había otro con el mismo
nombre en Descargas: confirma que cada descargador necesita su propia carpeta. La ficha misma trae presupuesto,
plazo y dirección de entrega y productos: guardarla como texto.

## 3. Leer los archivos (sin gastar tokens hasta el final)

| Tipo | Cómo | Nota |
|---|---|---|
| PDF con texto | `pdftotext -layout` | Sale en Windows-1252: leer con `encoding="cp1252"` |
| DOCX | `zipfile` + quitar etiquetas de `word/document.xml` | Python estándar, sin dependencias |
| PDF escaneado | Tesseract / `ocrmypdf -l spa`; si no hay, Claude lo lee como imagen (más caro) | El certificado presupuestario venía escaneado |

**Ahorro de tokens importante:** las bases de prueba tenían 72 KB (~25 mil tokens), pero el mismo párrafo
(normativa, ficha técnica obligatoria) se repetía 12 veces, una por línea. Quitar con Python los párrafos
repetidos y las partes legales fijas (vistos, considerandos, jurisdicción, seguridad de la información) antes
de mandarlo a Claude debería reducirlo a menos de la mitad.

Tiempos: descargar 11 archivos ≈ 2 min (casi todo son las pausas); extraer texto: segundos.

## 4. Cotizar precios con Claude en Chrome

| Sitio | Resultado |
|---|---|
| **SoloTodo** | Solo tecnología, electrohogar y perfumería. Para juguetes devuelve cosas sin relación. Útil para los rubros computación y electrónica. La lista se dibuja con JavaScript: esperar ~5 s |
| **Mercado Libre** (`listado.mercadolibre.cl/<palabras-con-guiones>`) | Funciona. Hay que **esperar 3–5 s** antes de leer (si no, sale vacío). Saltar los avisos pagados (link `click1.mercadolibre.cl`) y los duplicados |
| **Falabella** (`falabella.com/falabella-cl/search?Ntt=<palabras>`) | Funciona con los elementos `[data-pod]` |
| **Líder** (`lider.cl/supermercado/search?q=`) | Redirige a la portada: falta encontrar la URL de búsqueda correcta |
| París, Ripley, Hites, Jumbo, Sodimac, Easy, PC Factory, mayoristas (librería, aseo, juguetes) | **No probados.** La usuaria quiere «casi todas» las tiendas de retail y mayoristas: el constructor debe probar cada una y dejar en una tabla qué funciona y su URL de búsqueda |

**Ahorro de tokens:** no usar capturas de pantalla ni `get_page_text` en las búsquedas. Un extractor en
JavaScript que devuelve solo `nombre | precio | link` de los 4 primeros resultados gasta unas 8 líneas por
búsqueda. Ejemplo que funcionó en Mercado Libre:

```js
[...new Set([...document.querySelectorAll('li.ui-search-layout__item')].map(li=>{
  const a=li.querySelector('a.poly-component__title, h3 a');
  const p=li.querySelector('.poly-price__current .andes-money-amount__fraction, .andes-money-amount__fraction');
  return a&&p&&!a.href.includes('click1')?[a.textContent.trim().slice(0,60),p.textContent,a.href.split('#')[0].split('?')[0]].join(' | '):null
}).filter(Boolean))].slice(0,4).join('\n')
```

**Problemas encontrados:**
- El buscador mezcla productos parecidos (pelota «antiestrés» en vez de «sensorial con pinchos», muñecas reborn
  de 55 cm en vez de muñeco de 21 cm). Hace falta elegir bien las palabras y que Haiku decida si calza
  (exacto / equivalente / no sirve), o un puntaje simple de palabras en Python antes.
- Packs: «Set 5 pelotas» a $3.990 = 5 unidades; para 30 unidades se compran 6 packs (ya lo resuelve
  `precio_por_packs_enteros` en `src/radar/presupuesto.py`).
- El **plazo de despacho** no sale en el listado: hay que abrir la página de cada producto (más tokens) o
  dejarlo «por confirmar». Para ofertas con entrega en 3 días hábiles es decisivo.
- Precios de retail al detalle: sirven de techo de costo; los mayoristas deberían bajar el costo.

## 5. Ejemplo completo: 1072229-51-L126 (material didáctico, Integra Ñuble, $3.047.559 con IVA)

Análisis de bases completo en `bot/ejemplo_1072229-51-L126.md`. Cotización de prueba (Mercado Libre, 02-12):

| # | Producto | Cant. | Mejor opción encontrada | Precio c/IVA | Calce |
|---:|---|---:|---|---:|---|
| 1 | Batidora (la ficha repite la juguera) | 12 | https://www.mercadolibre.cl/juguera-de-madera-para-ninos-barbazar/up/MLCU102477495 | $14.990 | Equivalente |
| 2 | Conectables 40 piezas | 12 | — (no hubo resultado que calce) | — | Falta |
| 3 | Set de 3 disfraces de oficios | 11 | https://articulo.mercadolibre.cl/MLC-502814510-disfraces-accesorios-de-profesiones-y-oficios-jugueton-_JM | $23.990 | Por verificar |
| 4 | Kit de limpieza de madera | 6 | https://www.mercadolibre.cl/set-de-aseo-y-limpieza-juguete-de-madera-para-ninos/up/MLCU3204144669 | $29.990 | Equivalente |
| 5 | Cocina 82 piezas | 12 | https://www.mercadolibre.cl/yunleo-set-cocinita-infantil-roja-82-piezas-juego-mini-chef-utensilios-de-cocina-juguete-regalo-cumpleanos-navidad-para-ninos-y-ninas-juego-didactico/p/MLC81440734 | $19.700 | Exacto |
| 6 | Pelota puercoespín 10–15 cm | 30 | https://www.mercadolibre.cl/set-5-pelota-sensorial-erizo-infantil-didactica-inflable18cm/up/MLCU5862227818 (pack de 5) | $3.990 el pack | Aproximada (18 cm) |
| 7 | Muñeco vinilo 21 cm sexuado | 12 | — (solo muñecas de 30–55 cm) | — | Falta |
| 8 | Tabla para cortar verduras | 12 | https://www.mercadolibre.cl/juguete-madera-didactico-cortar-verduras-tabla-montessori-3/up/MLCU3924861982 | $8.990 | Por verificar |
| 9 | Enlaces geométricos 108 piezas | 12 | — | — | Falta |
| 10 | Juguera de madera | 12 | https://www.mercadolibre.cl/juguera-de-madera-para-ninos-barbazar/up/MLCU102477495 · Falabella $24.990 | $14.990 | Exacto |
| 11 | Bloques goma eva 9 piezas | 12 | — | — | Falta |
| 12 | Cuna de muñecas de madera | 12 | https://www.mercadolibre.cl/cuna-munecas-youlebe-rosa-madera-50x35x29cm/p/MLC29489854 | $27.900 | Equivalente (más grande) |

- 8 de 12 líneas con precio (67 %, bajo el 80 % de `cobertura_minima`): según las reglas del radar sería
  **⚪ FALTA PRECIO**. Costo de esas 8 líneas: $1.506.610 con IVA.
- Con una estimación de las 4 que faltan, con productos parecidos (~$708.000): costo neto ~$1,86 M; con despacho
  9 % (Ñuble), horas y costo financiero de `config.yaml` ~$2,12 M; ofertando al tope neto ($2,56 M) el **margen
  sería ~17 %**. Pero el precio vale 60 puntos: ofertar al tope deja a la usuaria con poco puntaje.
- **Decisión: NO postular.** La SpA no tiene experiencia (pierde 30 de 100 puntos), la entrega es en 3 días
  hábiles en Chillán y faltan la factura electrónica y 4 productos. Es el tipo de veredicto que debe salir
  al final de cada análisis.

## 6. Costo: qué hace cada pieza

| Paso | Quién | Tokens |
|---|---|---|
| Elegir licitaciones, crear y ordenar carpetas, vencidas a 30 días | Python | 0 |
| Abrir la ficha, navegar a anexos y pulsar «Ver» en cada fila | Claude **Haiku** + Chrome | Bajos (usar `find`/refs, sin capturas) |
| Extraer texto, OCR, quitar repetidos | Python + pdftotext/Tesseract | 0 |
| Leer las bases y escribir requisitos y semáforo | Claude **Sonnet** (texto ya limpio) | Medios: el paso más caro |
| Buscar precios en las tiendas | Claude **Haiku** + Chrome con extractores JS fijos | Bajos por búsqueda; muchas búsquedas |
| Decidir si un producto calza | Haiku (o puntaje en Python primero) | Bajos |
| Margen, cobertura, decisión GO / NO GO | Python (`src/radar/evaluacion.py`, `presupuesto.py`) | 0 |
| Subir `informes/bases/<código>.md` | Python + git | 0 |

Por verificar (no se probó): que `claude -p` (sin ventana) pueda usar Claude en Chrome desde el Programador de
tareas; si no, cada corrida debe abrir una sesión con Chrome disponible.

## 7. Lo que quedó de la prueba (antes de pasar a modo investigación)

- `%USERPROFILE%\OneDrive\Desktop\RadarBases\` con `en_curso\2026-12-02\1072229-51-L126\` (11 archivos + `analisis.md`), `postuladas\`,
  `ganadas\`, `perdidas\` y `vencidas\` (vacías).
- Rama `feature/bases-pc`: `informes/bases/1072229-51-L126.md` y una entrada en `.claude/AVANCES.md`. No hay PR.
  Se puede borrar o dejar como base para el constructor.
