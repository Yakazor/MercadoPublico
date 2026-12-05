# Avances y traspaso

Bitácora para que cualquier sesión o modelo retome el trabajo donde quedó. **Léela primero.**
Al cerrar cada avance: actualiza este archivo (estado, siguiente paso), haz commit y push.

## Cómo trabajar en este repo

- Idioma: español (código, comentarios, commits, PR y respuestas al usuario).
- **Actualización del radar: dos veces al día** (pedido de la usuaria, 01-12-2026). La hace la rutina
  programada a las 7:59 y a las 15:59, hora de Chile (radar en GitHub a las 10:07 y 18:07 UTC). **Siempre
  avisarle** (PushNotification + mensaje) cuando el radar quedó actualizado.
- Ramas: `feature/api-mercadopublico` es la principal (los workflows corren ahí). Cada tarea va
  en su rama y termina con un pull request hacia la principal. `feature/ordenes-compra` y
  `feature/plataforma` ya están unidas: la próxima tarea parte de la principal al día.
- Pruebas: `python3 -m pytest -q` (sin conexión a la API). La plataforma: `pip install -r
  plataforma/requirements.txt` y `streamlit run plataforma/app.py`.
- Repositorio público: **nunca** subir RUT, domicilios, claves ni órdenes llenas. Van en
  `.streamlit/secrets.toml` (ignorado) o en `proveedores/ordenes_proveedor/` (ignorado).
- Nunca inventar precios, correos, teléfonos ni links. Los correos a proveedores son
  borradores: nunca se envían solos.
- **Cuando la usuaria quiera postular** a una Compra Ágil o licitación, seguir desde el inicio
  `.claude/POSTULAR_COMPRA_AGIL.md`: leer ficha completa, EETT y anexos, y armar la tabla de
  requisitos antes de cotizar. No avisarle de requisitos faltantes recién al final.
- Ofertas enviadas y el carro a comprar si se adjudican: `.claude/POSTULACIONES.md`. Cuando la usuaria
  avise una adjudicación (o pregunte por una postulación), revisar ese archivo primero.
- Un commit que solo toca `informes/` dispara «Verificar precios e informes PDF»; si es un
  commit intermedio, agrega `[skip actions]` al mensaje.
  Ojo: al poner una rama al día con la principal, el push también lleva los informes que regeneró
  el bot y vuelve a dispararlo en esa rama (deja un commit de informes y después conflictos): el
  commit de arriba del push debe llevar `[skip actions]`.
- Pie de commits y PR: el que indique la sesión (Co-Authored-By / link de la sesión).
- Pull requests: `gh pr create` usa GraphQL y está bloqueado en estas sesiones; créalos con
  `gh api repos/Yakazor/MercadoPublico/pulls -f title=… -f head=<rama> -f base=feature/api-mercadopublico -F body=@<archivo>`.
  El modo automático no deja unir un PR sin revisión: lo une la usuaria en GitHub (o lo pide explícitamente).

## Estado (actualizado 2026-11-10, auditoría y búsqueda con Claude en Chrome)

| Tema | Estado |
|---|---|
| Radar, Compra Ágil, presupuestos, informes PDF | En producción (GitHub Actions en `feature/api-mercadopublico`). Compras Ágiles cada 3 horas (y se publican al terminar), OC 9:11 UTC todos los días. Radar **todos los días 10:07 UTC** (7:07 en Chile en verano, 6:07 en invierno; PR #9) |
| Orden de compra al proveedor | Unido (PR #1) |
| Evaluación GO / NO GO, Excel con Claude Log, correos | Unido (PR #2, 25-10) |
| Plataforma web (Streamlit) | Publicada en https://radar-mercadopublico.streamlit.app desde la cuenta de Streamlit de Yakazor (archivo principal `plataforma/app.py`, rama `feature/api-mercadopublico`; secretos `clave` y `github_token`). PR #3 a #6 unidos: menú arriba, tablas de ancho fijo (caben en 1366 px), «Recordarme» 30 días, filtros GO / NO GO y «Compra y venta directa», 💲 en el nombre = ya tiene precios de tiendas. Si la página muestra la versión anterior: Manage app → ⋮ → Reboot app (con la cuenta Yakazor) |
| Rutina con créditos de Claude | Tarea programada «Actualizar Radar de Licitaciones» (`trig_016CgWNwJxAa22bBQMtx7z4U`), **todos los días 7:59 y 15:59** America/Santiago (pedido del 25-10: «a las 8:00 de lunes a lunes»; antes días hábiles 8:59). Corre en la sesión dedicada `session_01XXFwMR2USPWee8pWawbiB7`, creada con el repo. Su prompt solo se puede cambiar desde esa sesión (el horario sí desde cualquiera). «Ejecutar ahora» (`fire_trigger`) **no** usa esa sesión: crea una nueva sin repo y falla (así falló la primera corrida, 25-10 03:55 UTC, con dos avisos al celular). En una sesión nueva `add_repo` existe, pero el modo automático lo niega. Para correrla a mano: escribirle «ACTUALIZACIÓN» a la sesión dedicada. Prueba de corrida programada hacia la sesión dedicada (`trig_01Bf1ZoTveVMJLP3jPi5bD71`, 04:56 UTC): **funcionó**: llegó a la sesión dedicada, que respondió «Prueba recibida. Sí, esta sesión tiene el repositorio». Las corridas programadas sí usan esa sesión. **Primera corrida programada: 25-10 11:00–11:20 UTC, bien** (precios para 4 licitaciones, commit e88ad5c de informes, publicación; ~US$ 3,6 de créditos). |
| Situación de la proveedora | Desde el 29-11-2026 se postula con la empresa (SpA, microempresa, EMT, acreditada y hábil hasta el 29-05-2027): ver **`.claude/EMPRESA.md`** antes de cada postulación. `compra_agil.soy_emt: true` (se cotiza también el 1er llamado). Pendientes de la empresa: factura electrónica (sin ella no se puede facturar), cuenta bancaria, patente, primer F29 el 20-12-2026. Mesa de Ayuda de ChileCompra: **600 0061 211 / 2 2595 0820** |
| Cuenta de la rutina | La tarea programada activa no aparece en la cuenta de esta sesión (en esa cuenta: solo `trig_01DtbqBbzE4aZVmpAnVjPWXQ`, desactivada desde el 22-10): vive en la otra cuenta de Claude y gasta sus créditos. Su prompt dice «sigue .claude/RUTINA.md», así que cambiar ese archivo basta para cambiar lo que hace |
| Workflow «Órdenes de compra históricas» | Corregido (PR #3): una OC traía un carácter de control («10U\x02POCA») y openpyxl rechazaba el Excel; `texto_excel`/`sin_formulas` lo quitan. Verificado: corrida 40150220712. Los errores de los workflows quedan como anotaciones (`gh api repos/Yakazor/MercadoPublico/check-runs/<job id>/annotations`) |

PRs unidos: #1 a #9 (el #9, radar diario y corrección de la rutina, el 25-10), #13 y #14 (botón de 1er llamado, 16-11).

Manuales (Claude Docs): orden de compra https://claude.ai/artifact/VqeWE84qTfsjj2xj3NJk5W ·
guía de despacho y factura https://claude.ai/artifact/XSskNUJg2g5E1HFud8UQ5U

## Siguientes pasos sugeridos

- La rutina busca precios con WebSearch y no puede abrir las tiendas: quedan «sin verificar» hasta que
  «Verificar precios e informes PDF» (GitHub) los revisa después del push (así pasó el 25-10: efd4b54).
- Ideas pendientes: botón «Pedir análisis a Claude», borradores en Gmail desde la plataforma, y que
  «Verificar precios e informes PDF» no reescriba los ~160 PDF cuando solo cambia su fecha interna
  (cada corrida deja un commit con PDF de igual tamaño, p. ej. 20e7f53).

## Última tarea: estilo de marketplace en la plataforma (pedido del 20-11) — unida (PR #21, a641867)

Pedido: «duplicar el formato de la página de WherEX, que es más amigable, pero con nuestra información» (en la
plataforma). La sesión no puede abrir wherex.com (red); la usuaria pasó la especificación medida por Claude en
Chrome (blog de wherex.com: colores, letras, tarjetas, píldoras). Se copió solo el estilo, nunca logo ni textos.

- [x] Tema en `.streamlit/config.toml`: fondo #f5f8fa, tarjetas y campos blancos, verde de acción #17806c (el de
      WherEX, #28b095, no da contraste con texto blanco), Montserrat en títulos y Open Sans en texto, radio 15 px
- [x] `plataforma/estilo.py`: encabezado con degradado celeste y palabra marcada, caja de indicadores, tarjetas
      (clave `wxcard_…`) con etiquetas en píldora (tipo, decisión, nueva, cierra pronto, solo EMT, con precios);
      todo dato pasa por `html.escape`
- [x] Inicio: encabezado, indicadores y «Mejores oportunidades» / «Cierran pronto» en tarjetas (abren Evaluación)
- [x] Licitaciones y Compras Ágiles: vista «Tarjetas» por defecto (de a 12, «Mostrar más»), la ficha se abre en
      una ventana (`st.dialog`); «Tabla» sigue igual. Claves de botones sin prefijo `lic_`/`ca_` (conservar_estado)
- [x] Pruebas: 605 OK (2 nuevas: tarjetas + ventana + escape de HTML, «Mostrar más»); revisado en Chromium a 1366
      y 390 px con los datos del 20-11, sin errores
- [x] PR #21 unido el 20-11 a pedido de la usuaria («revisa el estado y aplícalo»). Pendiente, si lo pide: el mismo estilo en Evaluación, Orden y Manuales, y el
      panel de proveedor de WherEX (no se pudo ver: sin sesión)

## Tarea anterior: proveedores al abrir una licitación (pedido del 02-11) — unida a la principal tras auditoría (PR #13)

Pedido: «al abrir las Compras Ágiles o licitaciones, empieza a buscar proveedores y déjame el correo para la
cotización formal» (captura de Evaluación con «None» en la tabla).

- [x] `src/radar/proveedores.py`: búsqueda con la API de Claude (búsqueda y lectura web, salida JSON, respaldo de
      modelo, reintentos más simples si la API rechaza las opciones); `depurar` solo deja correos/teléfonos que
      aparecen en páginas leídas; guarda en la rama huérfana `proveedores` (no lanza workflows ni reinicia la
      plataforma); `solicitud` arma el correo con las líneas que vende el proveedor; enlaces a Gmail y mailto
- [x] `plataforma/cotizar.py`: al final de la ficha busca solo al abrir (tope por sesión, no en 1er llamado sin
      EMT ni en servicios), tabla de proveedores y panel «Solicitud de cotización»; también en Evaluación
- [x] «None» → «—» en todas las tablas (`placeholder`, Streamlit ≥ 1.66)
- [x] «⚪ Sin evaluar» → «⚪ Falta precio», con ayuda en la columna y conteo de las que tienen decisión
- [x] Precios en la búsqueda (pedido del 02-11: «que siempre saque precio de distintas fuentes… con el objetivo
      del precio costo que me entregue el mayor margen»): hasta 3 alternativas por línea; `depurar_precios` deja
      solo las que están escritas en la página leída y las pasa a costo neto por unidad pedida; índice
      `proveedores/precios.json` en la rama `proveedores`; `comun.datos()` las suma al mercado de todas las páginas
      y la evaluación toma la más barata exacta o equivalente. Tabla «Precios encontrados» en la ficha (marca la
      mejor por línea). Búsquedas 8 y páginas 12: ~US$0,40–0,80 por licitación. 535 pruebas OK
- [x] Pruebas (521 OK) y revisión en Chromium con una búsqueda de ejemplo
- [x] Auditoría (pedido del 02-11, 10 hallazgos, todos corregidos con prueba): la evidencia ya no incluye las
      consultas de Claude ni el contenido cifrado; correo y teléfono se comparan completos (no como subcadena ni
      contra dígitos pegados); una búsqueda automática interrumpida no se vuelve a pagar sola (queda el botón);
      `depurar` tolera respuestas fuera de esquema; fecha de cierre mal formada → «próximamente»; proveedores sin
      nombre se saltan; `responder_antes` y las cabeceras de GitHub ya no están duplicadas; `config.yaml` se lee
      una vez (caché). 528 pruebas OK
- [ ] La usuaria agrega `anthropic_api_key` en los secretos de Streamlit y el permiso Contents: Read and write
      al `github_token`; probar una búsqueda real (no se pudo probar la API desde la sesión: sin clave)
- [x] Unir el PR (#13, 02-11 14:50 UTC, con la auditoría previa de otra sesión: precio «verificado» solo si se
      abrió su página, tope diario de búsquedas automáticas)

## Tarea anterior: actualización diaria con créditos de Claude (pedido del 25-10) — terminada

- [x] Tarea programada todos los días 7:59 hora de Chile (aplicado en la tarea)
- [x] Radar de GitHub todos los días 10:07 UTC (PR #9)
- [x] `.claude/RUTINA.md` paso 2: con datos frescos salta a los precios (5b), no al 6 (PR #9)
- [x] Diagnóstico de la corrida fallida («Ejecutar ahora» crea una sesión sin repo; `add_repo` negado)
- [x] Prueba de una corrida programada hacia la sesión dedicada (`trig_01Bf1ZoTveVMJLP3jPi5bD71`, 04:56 UTC): ver «Estado»
- [x] Unir el PR #9 (25-10, 01fbc93)
- [x] Primera corrida programada (25-10 10:59 UTC): terminó bien a las 11:20 UTC

## Tarea anterior: plataforma (pedido del 25-10) — terminada

- [x] Plataforma: Inicio, Licitaciones, Compras Ágiles, Evaluación, Orden de compra (PR #3)
- [x] Bitácora de avances (este archivo) y `CLAUDE.md` que apunta aquí
- [x] Lanzar ahora la actualización de la API (corridas 40145670239 radar y 40145668711
      Compras Ágiles, 25-10 00:10 UTC)
- [x] Página «Actualizar datos»: botón que lanza los workflows (`src/radar/actualizacion.py`,
      secreto `github_token` + `clave`), últimas corridas cada 30 s y recarga al terminar el radar
- [x] «Compras Ágiles» publica al terminar: lanza el radar en modo «solo exportar» (antes solo
      se publicaban con el radar de días hábiles; los datos tenían Compras Ágiles del 23-10)
- [x] Página «Manuales»: PDF en `manuales/` (exportados de los Claude Docs), Guía del Radar,
      erratas, plantillas e informes de `informes/pdf/`
- [x] Auditar y corregir (falla de «Órdenes de compra históricas», JSON de la orden, margen de recarga)
- [x] Actualizar la descripción del PR #3
- [x] Confirmar que «Órdenes de compra históricas» pasa con la corrección: corrida 40146638863 en
      `feature/plataforma` terminó bien (antes fallaba en «Descargar órdenes de compra»)
- [x] Radar «solo exportar» con `run-name` propio («Publicar datos»): no bloquea «Actualizar ahora»

## Bitácora

### 2026-12-05 (tarde) — Analistas: prefiltro sin Claude y Compras Ágiles en lote (rama `claude/epic-pascal-uc2314`)

- Diagnóstico (ESTADO 15:31): 707 análisis por revisar, 911 Compras Ágiles en el listado y analista-2 sin créditos.
  Se analiza **todo** lo bajado, sin filtrar. Cada llamada paga ~16 mil tokens fijos del CLI + empresa (5,5 mil
  caracteres) + ejemplo de licitación (8 mil) + instrucciones; en una Compra Ágil la compra es lo más chico.
- `prefiltro.py` + `barrer_prefiltro`: descarta sin Claude según `bases.prefiltro`. El elector ahora guarda en el
  catálogo `plazo_entrega_dias`, `solo_regulados`, `alertas_regulatorias`, `comuna` y `llamado`. Activa solo la
  regla de regulados: **pendiente que la usuaria fije monto mínimo/máximo, plazo mínimo y regiones excluidas**.
- `analizar_lote` / `armar_lote`: hasta 5 Compras Ágiles cortas por llamada con `bot/agentes/analista_lote.md`.
  El código del título debe calzar con la marca (si no, se descarta esa respuesta); la que falta va sola.
- 4 pruebas nuevas; 83 OK en test_bases (las 2 de siempre fallan en Linux). Sin probar en el PC: prompt en
  `bot/PROMPT_ANALISTAS.md`.

### 2026-12-05 (15:15) — Segundo analista jr y un Sonnet para licitaciones
- Varios jr: `analista_jr.cantidad` (ahora 2) → tareas `analista-jr`, `analista-jr2` (`analizar --jr 2`), ambos Haiku
  en Compras Ágiles. `es_jr()` en trabajadores, `cierre.nombres_jr()`; `instalar_tareas.ps1` crea los que falten.
  Opcional `analista_jr.modelos: {jrN: modelo}` (se probó un jr3 Sonnet y se quitó: la usuaria quiere Sonnet
  solo en licitaciones; 2 Compras Ágiles quedaron analizadas por Sonnet).
- Por pedido de la usuaria, `analista-1` (Sonnet, licitaciones) activo ya; `analista-2` sigue deshabilitado.
- Los análisis quedan en `RadarBases\analisis\{compras_agiles,licitaciones}` y en `publicados.json` como
  `por_revisar` (612): el director los revisa al final y recién ahí el publicador los sube.

### 2026-12-05 (tarde) — Descargas sin IA activadas en el PC (rama `feature/bot-bases`)
- `claude/epic-pascal-uc2314` unida a `feature/bot-bases` (avance rápido). Playwright instalado; 81 pruebas pasan.
- Prueba real con `descargar --equipo compras_agiles --agente 1 --una`: 5 Compras Ágiles bajaron bien (0 a 4
  adjuntos, 20–43 s cada una). `ficha.txt` sin correos, teléfonos ni RUT (el RUT sale como `[RUT]`).
- Arreglo: Playwright abría Chrome con `--no-sandbox` (Chrome avisaba que era inseguro): ahora va
  `chromium_sandbox: True`.
- Licitaciones: no quedaba ninguna por bajar, así que el camino de licitaciones no se probó en vivo.
- **Trabajo por etapas** (pedido de la usuaria): etapa 1 = descargas de Compras Ágiles + análisis del analista jr.
  Activos: los 4 descargadores (motor `navegador`) y `analista-jr`. **`analista-1` y `analista-2` (Sonnet) quedan
  deshabilitados** hasta cerrar la etapa 1; recién entonces se activan para las licitaciones (78 reanálisis en cola).
  La revisión (director) se deja para el final.
- Primeros 7 min: unas 5 descargas por minuto entre los 4, sin captcha ni bloqueo. El jr analiza unas 1,3 por
  minuto: él es ahora el cuello de botella (1098 Compras Ágiles en el listado).

### 2026-12-05 — Bot de bases: descargas sin IA (rama `claude/epic-pascal-uc2314`, desde `feature/bot-bases`)

- Problema (usuaria): los descargadores Haiku gastan demasiados créditos y quedan parados a la mitad. Causa: cada
  licitación es una sesión de `claude -p --chrome` (~16 mil tokens fijos por turno, 5+ turnos) solo para correr
  JavaScript que ya estaba escrito en `bot/agentes/descargador_*.md`.
- Hecho: `src/radar/bases/navegador.py` hace los mismos pasos con Playwright y el Chrome instalado (perfil propio
  por descargador en `~/.radar_bot/chrome`), devuelve el mismo `RESULTADO`/`FICHA`, y `descargar_una` lo usa con
  `bases.motor_descarga: "navegador"` (con `"claude"` vuelve a Haiku). Captcha visible → `captcha`; HTTP
  403/429/503 o «acceso denegado» → `bloqueo`; nunca se toca el captcha de «Descargar seleccionados».
- Pruebas: `tests/test_bases_navegador.py` con Chromium real contra un sitio local que imita la ficha, «Ver
  anexos» con 2 páginas y la ficha de Compra Ágil (6 OK), y prueba de que con el motor «navegador» no se llama a
  Claude. Las 2 fallas de `test_bases.py` (toma vencida, entorno limpio) ya fallaban antes en Linux.
- **Sin probar contra mercadopublico.cl** (la sesión en la nube no tiene salida a ese sitio). Pendiente de la
  usuaria en el PC: pegar en Claude Code el prompt de `bot/PROMPT_DESCARGAS_SIN_IA.md` (fusiona, instala, prueba `--una` en cada equipo y reanuda).

### 2026-12-03 — Bot de bases, etapa 1 construida (rama `feature/bot-bases`, sin PR aún)

- Pedido: «lee la carpeta bot y aplícala» (`bot/PROMPT_CONSTRUCCION.md`). Construido en el PC (DESKTOP-48737IG),
  clon `Proyectos\MercadoPublico` (ya igual a GitHub; la rama local vieja quedó como `respaldo/plan-local`).
- `src/radar/bases/` (carpetas y toma atómica, elector, extractor, descargador y analista, director, publicador,
  ordenador, vigilante, ESTADO.md), `scripts/bot_bases.py`, prompts en `bot/agentes/`, tareas de Windows en
  `bot/windows/`, sección `bases` en config.yaml. Guía: `bot/OPERACION.md`.
- Python lleva la cuenta; Claude solo navega (Haiku), lee (Sonnet) o aprueba (Opus, solo lectura; Python aplica
  sus decisiones). Publicador único con revisión de RUT, correos, teléfonos, cuentas y domicilios; nunca `--force`.
- Probado con datos reales: `elegir` (313 licitaciones y 112 Compras Ágiles en listado) y `extraer` sobre los 11
  archivos de 1072229-51-L126 (10 leídos, el certificado escaneado detectado; 84 → 69 KB sin repetidos).
  34 pruebas nuevas; 611 OK con `PYTHONUTF8=1` (sin eso, `test_evaluacion` falla solo en Windows por
  `read_text()` sin encoding: es anterior a esta rama).
- **Falta (la usuaria):** instalar el CLI `claude`, perfiles de Chrome por descargador, clon de publicación;
  luego la prueba con una licitación y una Compra Ágil, y recién después `instalar_tareas.ps1` con 1 + 1.
- **Prueba real (02-12, 22:05–22:15), con el Chrome de la usuaria y su carpeta Descargas (`--descargas`):**
  - `claude -p --chrome` sí llega a Claude en Chrome (1 navegador conectado). El CLI hijo debe correr sin las
    variables de una sesión de Claude Code (si no, «Not logged in»): `claude_cli.entorno_limpio`.
  - 1057822-70-LE26 (41 computadores, CESFAM O'Higgins): 2/2 archivos en 50 s. El 1er intento paró por el
    captcha fijo de «Descargar seleccionados» (falsa alarma; prompt aclarado, DETENER lo quitó la usuaria).
  - 2318-795-COT26 (muebles, San Javier, $850.000): ficha + EE.TT. en 49 s.
  - Análisis Sonnet: ~35 s cada uno, sin datos sensibles. La Compra Ágil leyó su PDF escaneado de 7 páginas
    como imagen. **Las bases de la licitación (PDF escaneado de 9 MB) no se pudieron leer:** Claude Code necesita
    `pdftoppm` (Poppler) para PDF grandes; el análisis lo dice y deja el semáforo como provisorio.
  - Con **Poppler** instalado (`winget install --id oschwartz10612.Poppler`), el análisis de 1057822-70-LE26 se
    rehízo leyendo las 34 páginas escaneadas como imagen (79 s): monto $51,4 M, garantía 5 %, sin experiencia
    exigida, entrega al 31-12 → 🟡. El bot relee el PATH de Windows en cada llamada (`path_de_windows`).
  - Falta: perfiles de Chrome propios para el bot y `claude setup-token` (la sesión del CLI vence el 01-01-2027).
- **Perfiles propios (02-12, 22:45):** «Bot compras 1» (perfil 2, deviceId 83aa0e37…) bajó 1479-190-COT26 bien a su
  carpeta. La licitación 425-88-LE26 (agente con deviceId 17c40c39…, que debería ser «Bot licitaciones 1») no dejó
  ningún archivo: ese deviceId era **un Chrome de otro computador con la misma cuenta** (la extensión lo marca
  «local» igual; los anexos quedaron allá). El de «Bot licitaciones 1» es ce96972b… (está en los datos de la
  extensión del perfil 3); con él, 425-88-LE26 bajó 5/5 en 72 s a su carpeta. Siempre elegir por deviceId.
  Ahora, si Claude pulsa «Ver» y no llega nada, queda como error y vuelve a la cola (`sin_archivos`).
- **En marcha sola desde 02-12 23:05** (tareas en `\RadarBases\` del Programador de tareas): 1 descargador de
  licitaciones, 1 de Compras Ágiles, 1 analista; elector y publicador cada 30 min, vigilante cada 5, director cada
  2 h, ordenador diario. `claude -p --chrome` sí funciona desde el Programador de tareas. Publicador: worktree
  `~/Proyectos/Radar-publicacion`, rama `bot/informes-bases` (la crea en su primer push).
  - Usa la sesión normal del CLI (vence 01-01-2027): **antes de esa fecha**, `claude setup-token` y guardar el token
    en la variable de usuario `CLAUDE_CODE_OAUTH_TOKEN` (la primera vez quedó con el texto de ejemplo y daba 401).
  - Cada perfil del bot necesita permitir descargas automáticas de `[*.]mercadopublico.cl` (sin eso, 1 de 3 anexos).
  - La usuaria decidió quedarse con 2 perfiles por ahora; para escalar, un perfil por agente (ver `bot/OPERACION.md`).
  - Detener tareas no cierra sus procesos Python: cerrarlos aparte (o crear `DETENER`).
- **03-12, 23:10–23:25:** pausas acortadas (5–15 s entre licitaciones, 1–4 s entre anexos), 2 analistas y 2.º
  perfil «Bot licitaciones 2» (e3abed7a…, `licitacionesgente3\_descargas`): 2 + 1 descargadores, sin captcha.
  Al reiniciar a mitad de una descarga, sus anexos llegaron tarde y se mezclaron con la licitación siguiente
  (627786-26 recibió 4 de 627786-27; se devolvió a la cola). Ahora cada descarga aparta antes los sobrantes de su
  carpeta a `_huerfanos`. Consumo medido (equivalente API): ~US$ 0,02 por descarga, ~US$ 0,14 por análisis.
- **03-12, 23:30 — prioridad a las descargas (pedido de la usuaria):** analistas (Sonnet) y director (Opus)
  pausados hasta que ella avise: `bases.analistas: 0`, `bases.director_activo: false` y sus tareas desactivadas
  (`Disable-ScheduledTask`). Para reanudar: volver a poner `analistas: 2` y `director_activo: true`, y
  `Enable-ScheduledTask -TaskPath '\RadarBases\' -TaskName analista-1` (también analista-2 y director).
  Sin créditos o con el límite del plan (`claude_cli.ErrorLimite`), el trabajador libera su licitación y
  reintenta cada `espera_sin_creditos_min` (30); el vigilante no lo reinicia mientras espera.
- **03-12, 23:50 — Sonnet después de Haiku (pedido de la usuaria):** analistas reactivados (`analistas: 2`) con
  `analistas_esperan_descargas: true`: no analizan mientras queden más de `analistas_esperan_hasta` (5) por bajar
  y parten solos cuando Haiku termina la cola (354 pendientes al activarlos). El director también quedó
  activo «junto con Sonnet»: misma espera, y sin llamar a Opus si no hay análisis «por revisar» (había 19 de las
  pruebas del 02-12, que revisará cuando termine la cola).
- **03-12, 23:45 — bloqueo 403:** con pausas cortas y 3 descargadores (~150 por hora), a los ~35 min Mercado
  Público respondió «acceso denegado» (403) al abrir los adjuntos de 3937-19-L126. El agente se detuvo y creó
  DETENER. A las 00:07 la ficha también respondía 403 a `curl` (incluso de licitaciones ya bajadas): probable
  bloqueo temporal de la IP. Se volvió a pausas originales y a 1 + 1 (licitaciones-2 desactivado). DETENER lo
  quita la usuaria tras comprobar en su Chrome que mercadopublico.cl carga.
- **03-12, 00:15 — reanudación programada a las 03:11 (pedido de la usuaria):** la portada de Mercado Público
  respondía 503 «unconditional drop overload». Desde `reanudar_bloqueos_desde` (03:11) la tarea `reanudador`
  (cada 30 min) quita DETENER si el motivo es un **bloqueo** (403/503; ahora el descargador responde `bloqueo`,
  distinto de `captcha`); si sigue bloqueado, se vuelve a detener y se reintenta a los 30 min. Un captcha real
  nunca se reanuda solo. Desde `analistas_libres_desde` (03:11), **3 analistas** y el director trabajan en paralelo
  con las descargas (antes esperaban la cola). Descargas con pausas originales y 1 + 1.
- **Noche 02→03-12 (resumen):** a las 03:19 el reanudador retomó; los 3 analistas hicieron 71 análisis entre 03:14 y
  03:53 (94 en total, todos «por revisar») y a las ~03:53 se agotó el **límite de 5 h del plan de Claude** (se
  liberó a las 08:10): de ahí hasta las 08:17 todo esperó reintentando cada 30 min. El director no alcanzó a correr
  (05:00 y 07:00 sin créditos), así que nada se aprobó ni publicó. Hubo dos «bloqueos» falsos que detuvieron todo:
  un 429 de Claude informado como bloqueo y una ficha de Compra Ágil (3659-258-COT26) que no carga. Corregido:
  el límite de Claude ya no detiene a todos, y un bloqueo aislado se salta 2 h (`saltadas.json`); solo se detiene
  todo con bloqueos en licitaciones distintas dentro de 15 min (`bloqueos.json`).
- **03-12, 08:30:** vuelta a **1 analista** (pedido de la usuaria; con 3 se agotó el límite de 5 h en ~40 min).
  Tareas analista-2 y analista-3 desactivadas. Director limitado a `director_max_por_vuelta: 10` (los más nuevos
  primero; solo puede aprobar o devolver esos): los 94 por revisar se van revisando de a 10 cada 2 h.
- **03-12, 08:40 — BOT EN PAUSA (pedido de la usuaria):** llevaba el 50 % del límite de Claude; se retoma de noche,
  **solo cuando ella lo diga**. Todas las tareas `\RadarBases\` desactivadas, sin procesos y con DETENER («pausa de la
  usuaria», el reanudador no lo quita). Quedaban 268 licitaciones y 43 Compras Ágiles por bajar (~10,5 h con 1 + 1
  y ritmo normal; ~5–6 h si se reactiva «Bot licitaciones 2»). **Para retomar:**
  `powershell -ExecutionPolicy Bypass -File bot\windows
eanudar_bot.ps1` (rehace tareas según config.yaml, quita
  DETENER y arranca); para pausar otra vez, el mismo script con `-Pausar`.
- Sin verificar: `claude -p --chrome` desde el Programador de tareas, `select_browser` con varios navegadores,
  campo de adjudicación de la API (ver `bot/OPERACION.md`).

### 2026-12-02 — Bases en el PC: primera prueba con una licitación (rama `feature/bases-pc`)

- PC de la usuaria (DESKTOP-48737IG): Git 2.55 y Python 3.12 instalados; Claude en Chrome conectado. El clon
  antiguo `Proyectos\MercadoPublico` tiene otra historia (el remoto se reescribió): se clonó de nuevo en
  `%USERPROFILE%\Proyectos\Radar`. Faltan el CLI `claude` en el PATH (el de la app de escritorio cambia de
  ruta con cada versión), `gh` y Tesseract (opcional).
- **Hallazgo clave:** en «Ver anexos», el captcha de imagen solo protege «Descargar seleccionados». El botón
  **«Ver» de cada fila descarga el archivo directo, sin captcha**. Ese es el único camino que se usa; el captcha
  nunca se resuelve ni se elude (tampoco con OCR). El ícono «Ver adjuntos» abre una ventana emergente fuera del
  grupo de pestañas de Claude: se navega a su URL (`ViewAttachment.aspx?enc=…`) en la misma pestaña.
- Prueba con **1072229-51-L126** (material didáctico, Integra Ñuble, $3,05 M, cierre 07-12): 11 de 11 archivos
  bajados con pausas de 1 a 10 s, movidos a `C:\RadarBases\en_curso\2026-12-02\1072229-51-L126\`; bases leídas con
  `pdftotext` (incluido en Git para Windows), Word leyendo su XML y el certificado escaneado como imagen.
  Análisis en `informes/bases/1072229-51-L126.md`: 🔴 rojo (experiencia = 30 % y la SpA no tiene; entrega en
  Chillán en 3 días hábiles).
- Siguiente: mostrar el resultado a la usuaria; después, script que ordena carpetas, instrucciones de cada corrida
  y tarea programada (8:30 y 16:30).

### 2026-12-03 — Auditoría cerrada: 5 de 5 con visto bueno

- Ronda 3 y siguientes: presupuestos ✅ (100/100: ⭐ y orden al proveedor por packs), datos ✅ (99/100; la que falla es 2026-586-COT26, que la API entregó sin ítems) y plataforma ✅ (100/100, navegador sin errores). Evaluación ✅ y selección ✅ desde la ronda 2.
- Menores aplicados: las opciones descartadas se reconocen por URL y producto (una página de categoría repite el link), la unidad de la orden dice «pack de N un.», el README habla de 4 por corrida y el Ranking deja vacía la oferta parcial con cobertura baja.
- Un commit (50c85a7d) se subió con 2 pruebas fallando, porque una variable pisaba el archivo previo en `combinar`. Se corrigió de inmediato en 995bd3ac. Lección: no encadenar `pytest | tail` con `&&`, porque el código de salida es el de `tail`.
- Pendientes de la usuaria: (1) agregar `Bash(gh api:*)` y `Bash(gh workflow run:*)` a `.claude/settings.json`; (2) región de preferencia (Metropolitana o Los Lagos); (3) reiniciar la app en Streamlit (⋮ → Reboot app).

### 2026-12-02 — Auditoría con 5 agentes (100 simulaciones c/u) y correcciones

- Primera ronda: evaluación ✅, selección ✅, presupuestos ❌ (45/100), plataforma ❌ (2 pruebas), datos ❌ (pruebas, corridas saltadas).
- Corregido:
  1. `src/radar/presupuesto.py`: los packs se compran enteros (`precio_por_packs_enteros`: 50 con pack de 36 = 2 packs), y cada línea informa `aproximada_mas_barata`. `scripts/presupuesto.py` avisa «Mejor margen posible» en el informe.
  2. `scripts/guardar_mercado.py`: una opción descartada sigue descartada aunque la búsqueda nueva traiga la misma URL. `unidades_equivalentes: 0` ya no se trata como 1.
  3. `tests/test_plataforma.py`: las 2 pruebas de 1er llamado fijan `soy_emt: false`, y se agregó una prueba con EMT.
  4. `.claude/RUTINA.md`: el radar se relanza si no corrió en 4 h, y Compras Ágiles si `listado_hasta` tiene más de 2 h o trae un 429. Además se actualizó el texto del 1er llamado.
- Menores: `plataforma/inicio.py` y `plataforma/evaluar.py` toman la cobertura mínima de config y el ranking deja vacío el margen con cobertura baja. `comun._supuestos_base` tiene caché de 10 min. En `tests/test_modelos.py` el RUT y el nombre reales se cambiaron por ficticios.
- Nuevas pruebas de packs, de la aproximada más barata y de las descartadas. Total: 609 OK.
- Ronda 2: evaluación ✅ y selección ✅. Presupuestos ❌: el ajuste de packs cambiaba `costo_unitario_neto` y la ⭐ de explorar.py y la orden al proveedor (`datos_orden`) lo usaban como precio de tienda. Corregido: `armar_presupuesto` agrega `precio_tienda_neto`, `unidades_por_pack` y `packs`; la ⭐ usa el precio de tienda y la orden pide packs enteros al precio del pack. Prueba nueva.
- Ronda 2, datos ❌ (99/100, por textos): se corrigieron las horas de la rutina (7:59 y 15:59) en RUTINA.md y AVANCES.md, `--maximo 4` en el paso 5b, el sondeo completo de compra-agil y el comentario de radar-diario.yml (10:07 y 18:07, 4 h). Queda pendiente, porque lo decide la usuaria: agregar `Bash(gh api:*)` y `Bash(gh workflow run:*)` a `.claude/settings.json`, donde solo quedan permisos `mcp__github__*` que ya no existen.

### 2026-12-02 — Diseño acordado: bases en el PC de la usuaria (pendiente de construir)

- Como el reCAPTCHA impide descargar desde GitHub, todo corre en el **PC con Windows** de la usuaria (DESKTOP-48737IG):
  **Claude Code local** usa su Chrome (integración con Claude en Chrome), X veces al día por el Programador de tareas.
- Carpeta `RadarBases\`: `en_curso\<AAAA-MM-DD>\<código>\` (PDF + `analisis.md`), `postuladas\`, `ganadas\`, `perdidas\`,
  `vencidas\` (se borran a los 30 días; ganadas y perdidas se guardan siempre).
- Cada corrida: elige ~5 licitaciones nuevas del radar → descarga anexos (pausa 1–10 s; si hay captcha, se detiene) →
  lee los PDF (OCR si son escaneados) → `analisis.md` (requisitos, garantías, experiencia, plazos, criterios, documentos,
  semáforo) → sube **solo el texto** a `informes/bases/<código>.md` → ordena por estado (API: adjudicación;
  `.claude/POSTULACIONES.md`). PDF solo en el PC (repo público). Haiku para descargar, modelo mayor para leer.
- Por defecto (si no responde): 8:30 y 16:30, 5 por corrida. Falta: instalar Git, Claude Code, Python y conectar
  Claude en Chrome en el PC; escribir script de orden, instrucciones y tarea programada (rama nueva + PR).
- La rama `bases` (carpetas de 5 licitaciones) quedó de una prueba anterior: con este diseño no se usa.

### 2026-12-02 — Investigación: bot que lea las bases (solo investigación, sin bot)

- Pedido: ¿un bot que entre a cada licitación, baje las bases y vea si es factible? La usuaria pidió **no crear
  ningún bot** y dejar lo descubierto en una carpeta `bot/`: rama `prueba/descargar-bases`, `bot/README.md`.
- Hallazgos: la página «Ver anexos» pide un token de **Google reCAPTCHA Enterprise** (no se elude: no hay
  descarga automática permitida); OCDS (`api.mercadopublico.cl/APISOCDS/OCDS/tender/{código}`) no trae documentos
  pero sí `bids`/`tenderers` de las adjudicadas (sirve para competencia); la API v2 de Compra Ágil trae
  `documentos` (id y nombre) sin ruta de descarga; la ficha de Compra Ágil da 403 a un programa. n8n no cambia
  nada (los mismos bloqueos). OCR factible con ocrmypdf una vez que se tengan los PDF.

### 2026-12-02 — Propuesta rehecha: aseo (2785-964) y librería (1481-35), con IVA recuperable

- A pedido de la usuaria («revisa todo nuevamente… siempre con el objetivo de obtener el mejor margen»), se cotizaron completas. 2785-964-COT26 quedó con 16 de 17 líneas con precio y 1481-35-COT26 con 11 de 14.
- **`evaluacion.recupera_iva_compras: true`** en config.yaml: con la empresa (1ª categoría, afecta a IVA) el IVA de las compras es crédito fiscal. Antes se contaba como costo, como persona natural, y eso inflaba los costos un 19 %.
- Resultado:
  - **1481-35-COT26** ($3 M) es NO GO firme. Sin el Shure SM58 original ×5, los audífonos Samson y los cables XLR, el costo ya es de $2,27 M neto. Con el Shure (~$160.000 c/u) pasa los $3 M con IVA.
  - **2785-964-COT26** ($797.000) queda en el límite. El costo neto es de $745.000 con los productos «exactos». Con el protector solar más barato bajaría a ~$683.000, y el máximo neto es de $670.000. Los perfumes (~$232.000 neto) son los que la hunden. Solo sería viable con perfumes «similares» a ≤ $5.000 c/u, sin precio confirmado.
- Lección: en compras con muchas líneas de marca, calcular primero el piso de costo de las líneas caras (perfumes, micrófonos, taca taca) antes de cotizar todo.

### 2026-12-02 — Márgenes absurdos (-975 %) por cobertura baja: corregido

- La usuaria vio en «Mejores oportunidades» NO GO con -975 %, -44 % y -12 %. Había dos causas:
  1. **Búsqueda insuficiente:** 1 de 12, 2 de 17 y 1 de 14 líneas con precio.
  2. **Error de cálculo:** las horas y el despacho se cargan por todas las líneas, pero la oferta solo suma las líneas con precio. Eso daba NO GO por «margen negativo» aunque faltaran casi todos los precios.
- Arreglo en `src/radar/evaluacion.py`: el margen negativo solo da NO GO con cobertura ≥ `cobertura_minima` (80 %). Bajo eso queda FALTA PRECIO, salvo que la oferta ya supere el monto o el techo, porque ese NO GO sigue en pie. En `plataforma/inicio.py`, las tarjetas con cobertura baja muestran «faltan precios» y el % cotizado en vez de margen y oferta. Se agregó una prueba de regresión.
- Lección para la rutina: no basta con 1 o 2 líneas por compra. Hay que buscar más líneas de las Compras Ágiles del lote, sobre todo las de hasta $200.000, antes de dar una decisión.

### 2026-12-02 — Monto para partir: recomendación, no filtro

- Primero se puso un tope de $200.000 que filtraba la rutina y la plataforma. La usuaria aclaró que quiere **ver todas** las Compras Ágiles de 1er y 2º llamado, de cualquier monto, y que se le **recomiende** según el monto con que quiere partir. Se revirtió el filtro: el código, las pruebas y la plataforma quedan como antes. Ahora solo queda `compra_agil.monto_recomendado_partir: 200000` en config.yaml, que no filtra nada, más la regla en EMPRESA.md y RUTINA.md: destacar primero las de hasta $200.000.

### 2026-12-02 — Rutina ACTUALIZACIÓN (tarde)

- El radar corrió a las 15:02 y a las 18:56 UTC y terminó bien. Compras Ágiles corrió a las 17:35 UTC y quedó al día hasta las 14:35 (hora de Chile), frenada por HTTP 429.
- Lote: 2249-185-COT26 (ferretería para oficina, 1/12 con precio), 3827-390-COT26 (apósitos, 0/4), 4323-243-COT26 (recursos pedagógicos y braille, Araucanía, 1/19) y 693-38-LE26 (repuestos técnicos, 0/17).
- Evaluación: 0 GO, 2 falta precio, 8 NO GO, con cobertura muy baja. Claude Log registrado. Sin ofertas, porque la factura electrónica sigue pendiente.
- 259 Compras Ágiles abiertas: 253 de 2º llamado, 6 de 1er llamado y 26 en Los Lagos. Pruebas OK.

### 2026-12-02 — Rutina ACTUALIZACIÓN (mañana)

- El radar programado corrió a las 07:54 UTC (con atraso) y terminó bien, así que no se disparó. Compras Ágiles quedó al día hasta el 01-12 18:32 y otra vez se detuvo por HTTP 429.
- Lote: 5178-5766-COT26 (laboratorio, 0/5), 623-336-COT26 (menaje, 0/5), 2785-964-COT26 (aseo personal, Biobío, 2/17) y 1481-35-COT26 (librería, audio y deportes, Coquimbo, 1/14).
- Evaluación: 0 GO, 2 falta precio, 8 NO GO. Los NO GO de 2785-964 y 1481-35 se deben a la poca cobertura de precios. Claude Log registrado. Sin ofertas, porque la factura electrónica sigue pendiente.
- 319 Compras Ágiles abiertas: 310 de 2º llamado, 9 de 1er llamado y 32 en Los Lagos. Pruebas OK.

### 2026-12-01 — Rutina ACTUALIZACIÓN (tarde)

- **GitHub no lanzó las corridas programadas:** el radar de las 10:07 y las 18:07 UTC, y Compras Ágiles desde las 02:34 UTC. Los workflows siguen activos. Se lanzaron a mano: el radar (run 46724781102) terminó bien y Compras Ágiles (run 46721162486) seguía poniéndose al día al cerrar.
- Lote: 3375-92-COT26 (computación, especificaciones en adjunto, 0/3), 2793-1173-COT26 (mobiliario, 0/3), 1428662-187-COT26 (juegos didácticos, Los Lagos, $260.000, 2/18) y 1376-23-LE26 (construcción, Atacama, 3/20).
- Evaluación: 0 GO, 4 falta precio, 4 NO GO. 1428662-187-COT26 y 1376-23-LE26 dan margen neto negativo con cobertura parcial. Claude Log registrado. Sin ofertas, porque la factura electrónica sigue pendiente.
- 148 Compras Ágiles abiertas según el listado de las 00:06: 143 de 2º llamado, 5 de 1er llamado y 19 en Los Lagos. Pruebas OK.

### 2026-12-01 — Rutina ACTUALIZACIÓN (mañana)

- El radar corrió a las 04:14 UTC y terminó bien, así que no se disparó. La corrida programada de las 10:07 todavía no aparecía. Compras Ágiles quedó al día hasta el 01-12 00:06 y se detuvo por **HTTP 429** (límite de la API). GitHub se saltó varias corridas horarias.
- Lote: 3328-1700-COT26 (menaje clínico, 2/6 con precio), 5251-1498-COT26 (impresoras 3D, 0/4), 2704-2338-COT26 (libros técnicos, 0/17) y 2064-52-COT26 (alimentos, 0/17, especificaciones en adjunto).
- Evaluación: 0 GO, 4 falta precio, 5 NO GO. Claude Log registrado. Sin ofertas, porque la factura electrónica sigue pendiente.
- 255 Compras Ágiles abiertas: 222 de 2º llamado, 33 de 1er llamado y 25 en Los Lagos. Pruebas OK.

### 2026-12-01 — Dos actualizaciones al día

- La usuaria pidió actualizar el radar **dos veces al día** y que se le avise siempre al terminar. Primero se entendió mal como «una vez» y se corrigió.
- Tarea programada de Claude: `CRON_TZ=America/Santiago 59 7,15 * * *`. Workflow `radar-diario.yml`: se agregó la corrida de las 18:07 UTC a la de las 10:07. Compras Ágiles sigue revisando cada hora.

### 2026-11-30 — Rutina ACTUALIZACIÓN

- El radar corrió a las 02:00 UTC y terminó bien, así que no se disparó. Listado de Compras Ágiles hasta el 29-11 23:00.
- Lote: 1419475-16-COT26 (mobiliario gastronómico, 0/2 con precio), 2460-1125-COT26 (corcheteras eléctricas, 0/2), 2063-4-L126 (oficina, 2/13: resmas en Lider) y 3756-55-LE26 (juguetes, 0/13).
- Para 2460-1125-COT26 se descartaron las grapas importadas ($34.990 la caja en Lider) porque daban un NO GO falso. Se quitaron a mano de `informes/mercado/2460-1125-COT26.json`, porque `guardar_mercado.py` conserva las opciones anteriores.
- Evaluación: 0 GO, 5 falta precio y 6 NO GO. 2063-4-L126 supera el monto estimado. Claude Log registrado. Sin ofertas, porque la factura electrónica de la empresa sigue pendiente.
- 189 Compras Ágiles abiertas: 174 de 2º llamado, 15 de 1er llamado y 16 en Los Lagos. Sin errores.

### 2026-11-30 — Ficha de la empresa

- La usuaria compartió los datos de la empresa. Se guardó en `.claude/EMPRESA.md` lo que sirve para postular, sin RUT, nombres, correo, teléfono, domicilio, rol ni CVE (el repositorio es público). El archivo tiene categoría SII, giros, tamaño y EMT, acreditación y su renovación, 46 rubros y pendientes. Enlazado desde CLAUDE.md y POSTULAR_COMPRA_AGIL.md.
- Pendiente crítico: la factura electrónica aún no está activa. Preguntar por ella antes de enviar la primera oferta.

### 2026-11-29 — Radar con Compras Ágiles de 1er llamado

- A pedido de la usuaria («ya se creó la empresa… agrégalo al radar»): `compra_agil.soy_emt: true` en config.yaml. El workflow Compras Ágiles ahora pide el detalle de las de 1er llamado, `seleccionar_mercado.py` las incluye en el lote y la plataforma las muestra sin 🚫. RUTINA.md actualizada.
- Actividades SII de la empresa (captura de la usuaria): 469000 venta al por mayor no especializada (la clave para vender bienes al Estado), 479100 venta por internet, 711002 ingeniería, 620200 consultoría informática, 462020, 477398 y 477391 (animales y mascotas). Falta confirmar en las columnas de la captura que estén «Afecta IVA: Sí» y «Categoría: 1», y que la empresa esté hábil en el Registro de Proveedores.

### 2026-11-29 — Rutina ACTUALIZACIÓN

- El radar ya había corrido a las 10:39 UTC (OK); no se disparó. Compras Ágiles al día hasta 29-11 07:38.
- Lote: 1298355-1350-COT26 (seguridad, 1/9 con precio), 1736-883-COT26 (rampas de skate a medida, 0/4), 2467-135-LE26 (herramientas forestales, 1/17) y 3145-9-LE26 (pinturas, 2/14).
- Evaluación: 0 GO, 6 falta precio, 4 NO GO (1298355-1350-COT26 y 2467-135-LE26 con margen negativo y cobertura parcial). Claude Log registrado. Sin ofertas ni borradores (empresa aún no habilitada).
- 235 Compras Ágiles abiertas (230 de 2º llamado, 21 en Los Lagos).
- Sin errores.

### 2026-11-28 — Rutina ACTUALIZACIÓN

- El radar programado no corrió en 12 h; se disparó con el archivo disparador (run 46137772778, OK). Compras Ágiles al día hasta 28-11 08:00.
- Lote: 5441-559-COT26 (ferretería FONDAP, 3/18 con precio), 1388961-219-COT26 (repuestos especializados, 0/6), 691944-46-L126 (EETT en adjunto, 0/17) y 1218462-13-COT26 (ferretería La Serena, 4/15).
- Evaluación: 0 GO, 5 falta precio, 3 NO GO (1218462-13-COT26 con margen neto negativo con cobertura parcial). Claude Log registrado. Sin ofertas ni borradores (empresa aún no habilitada).
- 362 Compras Ágiles abiertas (357 de 2º llamado, 36 en Los Lagos). Pruebas: 573 OK, 32 omitidas.
- Sin errores.
- 17:20 (a pedido de la usuaria, «actualiza todo»): se corrió Compras Ágiles y el radar completo, ambos OK. Quedan 269 Compras Ágiles abiertas (264 de 2º llamado, 24 en Los Lagos) y 454 licitaciones; listado al día hasta 28-11 17:17.

### 2026-11-27 — Rutina ACTUALIZACIÓN

- El radar programado no corrió en 12 h; se disparó con el archivo disparador y terminó bien. Compras Ágiles al día hasta 27-11 08:00.
- Precios nuevos: 578459-984-COT26 1/9, 2452-30-LE26 1/18, 877-184-COT26 0/9, 2859-1532-COT26 0/18 (sin decisión firme por cobertura).
- Evaluación: 0 GO, 0 GO con condiciones, 3 falta precio, 3 NO GO. 399 Compras Ágiles abiertas (393 de 2º llamado, 27 en Los Lagos).

### 2026-11-26 — Rutina ACTUALIZACIÓN

- El radar programado no corrió en 12 h; se disparó con el archivo disparador y terminó bien. Compras Ágiles al día hasta 25-11 22:50.
- Precios nuevos: 1214102-1501-COT26 1/7, 3000-46-LE26 1/14; 2974-282-COT26 (muebles a medida) y 2996-191-COT26 (repuestos por modelo) sin precio en tiendas.
- Evaluación: 0 GO, 0 GO con condiciones (neumáticos ya cerrados), 4 falta precio, 3 NO GO. 215 Compras Ágiles abiertas (206 de 2º llamado, 8 en Los Lagos).

### 2026-11-25 — Rutina ACTUALIZACIÓN

- El radar programado no corrió en 12 h; se disparó con el archivo disparador y terminó bien. Compras Ágiles al día hasta 25-11 08:00.
- Precios nuevos: 3907-15-LE26 3/15 (juguetes Navidad; tienda sobre lo que paga el Estado). 1736-882-COT26, 813-820-COT26 y 4238-97-LE26 no cotizables en tiendas.
- Evaluación: 0 GO, 2 GO con condiciones (994-42-LE26, 4590-26-LE26), 3 falta precio, 2 NO GO. 200 Compras Ágiles abiertas (187 de 2º llamado, 10 en Los Lagos).

### 2026-11-24 — Rutina ACTUALIZACIÓN

- El radar programado no corrió en 12 h; se disparó con el archivo disparador y terminó bien. Compras Ágiles al día hasta 23-11 23:20.
- Precios nuevos: 3892-454-COT26 2/19 y 1057430-1257-COT26 1/18 (NO GO solo por cobertura), 2296-704-COT26 0/10, 1561-101-COT26 no cotizable por línea.
- Evaluación: 0 GO, 2 GO con condiciones (994-42-LE26, 4590-26-LE26), 3 falta precio, 5 NO GO. 184 Compras Ágiles abiertas (164 de 2º llamado, 11 en Los Lagos).
- Contexto: la usuaria no puede ofertar hasta crear su empresa (ver `.claude/POSTULACIONES.md`); solo se revisan Compras Ágiles.

### 2026-11-23 — Rutina ACTUALIZACIÓN

- El radar programado no corrió en 12 h; se disparó con el archivo disparador y terminó bien. Compras Ágiles al día hasta 23-11 08:00.
- Lote sin precios: 813-780-COT26 (columna HPLC), 2020-230-COT26 (carpetas a pedido), 4513-10-LE26 (uniformes según anexo) y 564162-174-L126 (cultivo celular). Guardadas como no cotizables por línea.
- Evaluación: 0 GO, 2 GO con condiciones (994-42-LE26, 4590-26-LE26), 7 falta precio, 12 NO GO. 137 Compras Ágiles abiertas de 2º llamado (8 en Los Lagos).

### 2026-11-22 — Rutina ACTUALIZACIÓN

- El radar programado no corrió en 12 h; se disparó con el archivo disparador y terminó bien. Compras Ágiles al día hasta 22-11 05:08.
- Precios nuevos: 2343-582-COT26 1/7, 1057490-241-COT26 0/3, 1057532-572-COT26 1/17 (NO GO solo por cobertura) y 2107-181-LE26 2/17. Sin decisiones firmes: pocas líneas con precio. Precios de resultados de búsqueda, sin abrir las páginas.
- Evaluación: 0 GO, 2 GO con condiciones (994-42-LE26, 4590-26-LE26), 10 falta precio, 11 NO GO. 212 Compras Ágiles abiertas de 2º llamado (14 en Los Lagos).

### 2026-11-21 — Rutina ACTUALIZACIÓN

- El radar programado no corrió en 12 h; se disparó con el archivo disparador y terminó bien. Compras Ágiles al día hasta 21-11 08:24.
- Precios nuevos (Compras Ágiles de 2º llamado): 1057499-349-COT26 3/9 (NO GO: TV 50" ~$370 mil x5 + refrigerador ya pasan los $3 M), 2403-1020-COT26 1/10 (NO GO no concluyente), 2585-1578-COT26 1/19 y 4044-688-COT26 1/16 (falta precio). Precios de resultados de búsqueda, sin abrir las páginas.
- Evaluación: 0 GO, 2 GO con condiciones (994-42-LE26, 4590-26-LE26), 8 falta precio, 10 NO GO. 340 Compras Ágiles abiertas de 2º llamado (28 en Los Lagos).

### 2026-11-20 — Estilo de marketplace (WherEX) en la plataforma

- Estado revisado: workflows del 20-11 en verde; PR #11 (25-10) sigue abierto y parece obsoleto.
- Análisis de WherEX (marketplace B2B privado; registro gratis, comisión por adjudicación, sin API para proveedores).
- Rama `feature/diseno-wherex`: tema, `estilo.py`, Inicio y listados en tarjetas, ficha en ventana. 605 pruebas OK.

### 2026-11-20 — Rutina ACTUALIZACIÓN

- El radar programado no corrió en 12 h; se disparó con el archivo disparador y terminó bien. Compras Ágiles al día hasta 20-11 08:00 (el arreglo #20 funciona: sin bucle).
- Precios nuevos (Compras Ágiles de 2º llamado): 1624-203-COT26 6/16 (NO GO: ítems repetidos en dos líneas, oferta ~$1,02 M vs $503 mil), 3524-80-COT26 1/10 (NO GO no concluyente), 607-289-COT26 0/10 (libros, cotizar con librería) y 1638-980-COT26 0/20 (podología, no buscada por límite). Precios de resultados de búsqueda, sin abrir las páginas.
- Evaluación: 0 GO, 2 GO con condiciones (994-42-LE26, 4590-26-LE26), 6 falta precio, 11 NO GO. 359 Compras Ágiles abiertas de 2º llamado (18 en Los Lagos).

### 2026-11-19 — Rutina ACTUALIZACIÓN

- El radar programado de las 10:07 UTC no corrió (GitHub se lo saltó); se disparó con el archivo disparador y terminó bien (472 licitaciones en rubros). «Órdenes de compra históricas» quedó cancelada por la cola compartida.
- Problema detectado: con #19, al quedar al día, Compras Ágiles se encadenaba una corrida por minuto (62 publicaciones «solo exportar» entre 09 y 11 UTC). Arreglo en PR #20 (encadenar solo con el listado >90 min atrasado), unido a las 13:26 UTC y probado: la corrida de las 13:27 vio el listado 27 min atrasado y no lanzó otra («Listado al día: la siguiente corrida la lanza el cron»).
- Precios nuevos (todas Compras Ágiles de 2º llamado): 4205-310-COT26 5/18 (falta precio), 564953-965-COT26 5/14 (NO GO), 4044-664-COT26 0/16 (repuestos RS100, cotizar con proveedor), 1638-956-COT26 2/19 (NO GO por pocas líneas). Precios tomados de resultados de búsqueda de Lider y Ripley: jumbo.cl, ripley y falabella no abren desde la sesión.
- Evaluación: 0 GO, 2 GO con condiciones (994-42-LE26, 4590-26-LE26), 10 falta precio, 12 NO GO. Proveedores ya existían para las 3 primeras. 341 Compras Ágiles abiertas de 2º llamado (21 en Los Lagos); listado al día hasta 19-11 08:04.

### 2026-11-19 — Compras Ágiles: cada corrida lanza la siguiente

- Tras unir #18, GitHub no lanzó ninguna corrida programada entre 22:23 y 00:23 UTC (el cron cada hora no basta). El workflow ahora lanza la siguiente corrida al terminar con éxito (si no hay otra en curso o en cola); el cron queda de respaldo.
- Probado (PR #19 unido): la corrida 44427576561 terminó bien a las 02:14 UTC y lanzó sola la 44442862320 («Siguiente corrida de Compras Ágiles lanzada»). Listado al día hasta 18-11 22:28; 179 abiertas en 2º llamado en tus rubros. Cada corrida hace pocas llamadas (≈20) por el límite 429 de la API, así que avanza de a poco pero sin parar.

### 2026-11-18 — PR #18 unido y probado con la API real

- Corrida 44403071954 (21:35 UTC): lo reciente (14:36–18:36 hora de Chile) primero y después 1.434 atrasadas; 2 esperas por 429; 560 llamadas, 130 detalles. Listado al día hasta 18:36 (completo sin huecos hasta 10:36).
- Publicadas 101 Compras Ágiles de 2º llamado abiertas con tiempo en sus rubros (antes 39), 7 en Los Lagos.

### 2026-11-18 — Compras Ágiles: primero lo reciente y corrida cada hora

- Problema: el listado por cambios avanzaba más lento que el reloj (~600 cambios por hora en Chile y HTTP 429 tras ~270–450 llamadas) y GitHub se saltó dos corridas programadas: el radar iba ~1 día atrás de Mercado Público.
- Arreglo: cada corrida lista primero las últimas `recientes_horas` (4) sin repetir lo ya listado (estado `cambios_recientes`, 30 min de margen) y después, con lo que quede, lo atrasado desde `cambios_hasta` hasta donde empieza lo ya listado; hasta 3 esperas por 429 (`max_esperas_429`); workflow cada hora (concurrency deja una en cola). `listado_hasta` de la salida considera lo reciente; nuevo `cambios_completo_hasta`.
- 603 pruebas pasan (4 nuevas que fallan sin el cambio).

### 2026-11-18 — Rutina ACTUALIZACIÓN

- Radar disparado (último completo era de hace 16 h); datos publicados 12:18 y 12:30 UTC.
- Precios: 3608-687-COT26 (cocina, 2º llamado, Araucanía) 6/16 líneas → FALTA PRECIO; 867990-917-COT26 (merchandising con logo), 1271357-103-COT26 (pantalón capoeira) y 1952-103-LP26 (suturas) sin precio en retail (nota «por confirmar»). Se quitaron 2 precios cuya ficha no se pudo abrir (easy.cl no está permitido en la red de la sesión).
- Evaluación: 0 GO, 3 GO con condiciones (1171142-118-LE26, 994-42-LE26, 4590-26-LE26; proveedores ya registrados), 11 falta precio, 7 NO GO. 4 cerradas archivadas.
- Compras Ágiles: 39 abiertas de 2º llamado en sus rubros (2 en Los Lagos). **Problema:** el listado por cambios avanza más lento que el reloj (corrida 11:52 UTC llegó solo hasta 17-11 16:36; 645 cambios por hora y HTTP 429 tras 271 llamadas, 0 detalles). Hay que ajustar el código (no se tocó en la rutina).

### 2026-11-18 — Primera corrida con el arreglo de 2º llamado (PR #17)

- La corrida programada de 00:23 (Chile) no partió (GitHub atrasó/saltó el cron); se lanzó a mano la 44238507650.
- Resultado: 3205 Compras Ágiles listadas, 554 en 2º llamado; **41 abiertas en 2º llamado en sus rubros** publicadas en `datos` (2 en Los Lagos: 2297-1520-COT26 repuestos móvil 107, 2328-1424-COT26 libros literatura infantil Colegio Darío Salas, cierra 20-11).
- Siguió el HTTP 429 tras ~450 llamadas: 49 detalles, 625 pendientes y 634 por revisar. El listado por cambios va hasta 17-11 15:00; las siguientes corridas (cada 3 h) deberían ir completando.

- **18-11 (pedido de la usuaria: «sigue apareciendo que no hay de segundo llamado y en Mercado Público hay hartas»):**
  el PR #15 solo seguía las que cerraban su 1er llamado desde ahora; las ya reabiertas no se veían nunca. Según la
  documentación de la API v2 (guía de terceros `ssolis-ti/compra-agil-mcp`, docs/api), el listado acepta
  `cambio_desde`/`cambio_hasta` con `ordenar_por=FechaUltimaModificacion` y cada fila trae
  `convocatoria.estado_convocatoria` (1 o 2). Ahora cada corrida lista además por fecha de último cambio (memoria
  `cambios_hasta`; la primera vez, 3 días), las de 2º llamado van primero a pedir detalle (prioridad -1) y se revisan
  hasta 3 h antes del cierre (las demás, 12 h). Si la API rechaza esos filtros (400), sigue como antes. Verificación
  real: log del workflow «Compras Ágiles», línea «… N listadas en 2º llamado, M abiertas en 2º llamado en tus rubros».
  Ojo: la nota del 02-11 «el llamado solo viene en el detalle» puede estar equivocada (confirmar en ese log).
  **Ajuste tras la corrida de las 21:59 (17-11):** 3.973 listadas, 0 detalles: la API cortó (HTTP 429) tras 417
  consultas, casi todas de listado. Ahora se lista **una sola vez, por último cambio** (el de publicación queda de
  respaldo si la API rechaza o ignora el filtro, con log de diagnóstico de la primera página), sin EMT no se pide el
  detalle de las de 1er llamado (`solo_segundo_llamado`, de `compra_agil.soy_emt`) y las revisiones una a una de las
  cerradas solo corren si el listado por cambios no está disponible. `listado_hasta` de compras_agiles.json = el
  más reciente de los dos listados (aviso de atraso de la plataforma).
  **Prueba real en la rama (corrida 44218763604, 18-11 01:50 UTC):** el filtro `cambio_desde/cambio_hasta`
  funciona y las filas traen `convocatoria.estado_convocatoria`: **829 listadas en 2º llamado** (todo Chile). Pero 0
  detalles: el listado inicial de 3 días (3.065 filas) más 8 detalles repetidos de abiertas de 1er llamado (cierre
  con otro formato) agotaron las 410 consultas. Corregido: la primera vez 1 día de cambios
  (`compra_agil.dias_iniciales_cambios`) y una conocida solo se vuelve a pedir si el listado la muestra en 2º llamado.
- **18-11 (pedido de la usuaria, PR rubro libros):** nuevo rubro `libros_educativo` («Libros y material educativo»:
  libros, diccionarios, textos escolares, atlas, cuentos, material pedagógico, láminas…; excluye impresión, edición,
  ferias del libro y plataformas). «libros» sale de `deporte_didactico`. Motivo: la Compra Ágil 1126922-1087-COT26
  (45 diccionarios, Puerto Varas, 1er llamado, cierra 19-11 9:30) no calzaba con ningún rubro. Con los datos del
  17-11: 14 pasan de deporte_didactico a libros y 3 de impresión de libros quedan fuera. 592 pruebas OK.

- **18-11 (pedido de la usuaria; PR #15, unido el 18-11 a pedido de ella):** tres arreglos.
  - **2º llamado de Compras Ágiles:** desde el 25-10 no apareció ninguna en ~30 corridas. Causa probable: el
    workflow lista por fecha de publicación y pide el detalle una sola vez; una compra que reabre en 2º llamado
    conserva código y fecha de publicación (el listado no la vuelve a traer) y además se borraba de la memoria al
    cerrar su 1er llamado. Ahora (`compra_agil.revisar_reaperturas`) las de tus rubros que cierran su 1er llamado
    (y las candidatas que ya calzaban por nombre) quedan en `por_revisar` 3 días y se vuelve a pedir su detalle
    cada 6 h (máx. 60 por corrida, antes que las nuevas); si el cierre pasó a ser futuro, vuelven a las abiertas
    con el llamado nuevo. También se revisan las que reaparecen en el listado con otro cierre. Config:
    `compra_agil.revisar_segundo_llamado_dias`, `revisar_cada_horas`, `max_revisiones`. No se pudo confirmar
    contra la API desde la sesión (sin ticket ni salida a mercadopublico.cl): revisar en el log del workflow
    «Compras Ágiles» la línea «N revisadas por 2º llamado (M reabiertas…)» y `reabiertas` en compras_agiles.json.
  - **Montos que faltaban** (~180 de 450 licitaciones sin monto publicado): la plataforma muestra siempre un
    monto con su origen (columna «Origen»): «Publicado», «≈ OC» (cantidades × mediana de OC parecidas, si hay
    referencia en la mitad de las líneas y no son todas de cantidad 1, acotado al rango del tipo), «≤ tope» (tope
    legal del tipo; Compra Ágil 100 UTM) o «≥ piso» (LR). Solo para dimensionar: la evaluación GO / NO GO sigue
    usando el monto publicado (`plataforma.monto_referencial`). Datos del 17-11: 512 publicados, 54 ≈ OC,
    122 ≤ tope, 1 ≥ piso, 2 sin dato (tipo O1).
  - **«Veo siempre las mismas»:** el radar sí se renueva (50–60 licitaciones nuevas por día hábil), pero la tabla
    va por cierre y cada una dura 10–20 días. Marca 🆕 (detectada hoy o ayer), cuenta de nuevas y opción «Más
    nuevas primero» en Más filtros.

- **17-11 (rutina):** radar disparado (datos 11:42/11:48; 434 licitaciones, 527 Compras Ágiles; la API volvió a cortar con HTTP 429, listado al 17-11 08:00; ninguna de 2º llamado). Lote de 8: con precios 4469-263-L126 tablets/impresora/proyector → NO GO ($2,46 M vs $1,50 M), 3537-76-LE26 neumáticos → NO GO ($18,9 M vs $9,8 M), 4469-260-L126 repisas → NO GO ($0,78 M vs $0,75 M), 1953-26-LE26 anafes → falta precio (3/5). Sin precio con nota: 4928-37, 1057448-57, 1002-95, 1336-21. 10 cerradas archivadas. Top 3: 1171142-118-LE26, 994-42-LE26 y 4590-26-LE26 (proveedores nuevos para las dos de neumáticos). 572 tests OK. La corrida del 16-11 de esta sesión no se hizo (el aviso llegó junto con el del 17-11; otra sesión hizo la del 16-11).

- **16-11 (error en la plataforma, rama `fix/boton-1er-llamado`):** en Compras Ágiles, con «Ver las de 1er llamado» a la
  vista, cambiar un filtro (Región) cortaba la página con StreamlitValueAssignmentNotAllowedError: `conservar_estado`
  reasignaba la clave `ca_ver_primeras` del botón y Streamlit lo prohíbe al dibujarlo (el `try/except` nunca saltaba).
  Clave → `ver_primeras_ca`; regla en el docstring y dos pruebas: la página corrida como app.py con un cambio de filtro, y
  una revisión de que ningún botón/descarga/carga/data_editor use los prefijos conservados. 572 pruebas OK.
  **PR #14 unido** (6104eda, pedido de la usuaria). Auditoría: plataforma local con los datos del 16-11 y Playwright,
  29 pasos (7 páginas, filtros de Compras Ágiles y Licitaciones, «Ver las de 1er llamado», fichas, Evaluar, Ranking,
  Orden, ida y vuelta entre páginas): sin errores. Con el código anterior falla en «elegir región», como en la captura.

- **16-11 (pedido en el chat, «actualiza lo del mercado público»):** radar completo de las 20:22 UTC (<12 h) → sin disparar; datos 16-11 17:32 (525 licitaciones, 559 Compras Ágiles; listado de Compras Ágiles al 16-11 11:42, ninguna de 2º llamado; API con HTTP 429). Lote de 8, 39/77 líneas con precio (WebSearch; WebFetch no abre sitios .cl, quedan sin verificar). NO GO: 4590-26-LE26 y 994-42-LE26 neumáticos MOP (oferta 119 % y 57 % sobre OC; requieren precio de distribuidor), 4469-256-L126 impresoras/tablets (3 % sobre el monto estimado). Falta precio: 4469-257-L126 (7/12), 2703-218-L126 (3/8), 1108338-61-L126 (1/11; comodato/ISP). 867990-157-L126 y 2467-124-LE26 sin precio (especificación en bases). Cerraron hoy 4042-10-CO26, 1028-51-LE26, 5420-26-LE26 y 2048-94-LE26. Top: 1171142-118-LE26 (GO con condiciones, cierra 19-11), 3191-128-LE26, 1562-90-LE26. 570 pruebas OK.

- **15-11 (rutina):** radar disparado (datos 11:15/11:18; 468 licitaciones, 1828 Compras Ágiles). La API de Compras Ágiles volvió a responder (listado al 15-11 08:00, sin detención); ninguna de 2º llamado. Lote de 8: 5148-18-LP26 discos duros externos con precio en 3/4 líneas → NO GO (oferta neta $156,7 M sobre el tope LP de 2.000 UTM; 18–22 TB sin precio en CLP). Las otras 7 no son cotizables por línea y se guardaron con nota. Top 3 sin cambio (1171142-118-LE26, 4042-10-CO26, 3191-128-LE26). 570 tests OK.

- 2026-11-14 (rutina 11:00 UTC): último radar completo de hace ~17 h → radar y OC disparados (`datos` cambió 11:42 y
  11:48; datos del 14-11 08:46, 467 licitaciones, 250 Compras Ágiles, ninguna de 2º llamado; el listado de Compras
  Ágiles volvió a avanzar hasta 14-11 07:36, aún con HTTP 429). Lote de 8 nuevas: 691944-43-L126 (5/14), 2658-368-L126
  (2/4, NO GO); 6 sin precio guardadas con nota. 6 cerradas archivadas. Top sin cambio: 1171142-118-LE26,
  4042-10-CO26 (GO con condiciones) y 3191-128-LE26.

- 2026-11-13 (rutina 11:00 UTC): último radar completo de hace ~17 h → radar y OC disparados (`datos` cambió 11:41 y
  11:54; datos del 13-11 08:51, 456 licitaciones, 132 Compras Ágiles; API de Compras Ágiles con HTTP 429 por tercer día,
  listado al 12-11 17:30). Lote de 8 nuevas, 7 no cotizables por línea (guardadas con nota); 1490609-5-LE26 1/4 (TV).
  4 cerradas archivadas. Top sin cambio: 1171142-118-LE26 y 4042-10-CO26 (GO con condiciones) y 3191-128-LE26.

- 2026-11-12 (rutina 11:00 UTC): último radar completo de hace ~17 h → radar y OC disparados (`datos` cambió 11:12 y
  11:51; datos del 12-11 08:50, 457 licitaciones, 247 Compras Ágiles; la API de Compras Ágiles sigue con HTTP 429,
  listado al 11-11 16:44). Lote de 8 nuevas: 1171142-118-LE26 calzado de seguridad (4/4, **GO con condiciones**:
  $23,2 M c/IVA vs $24,5 M, margen 13 %), 4809-75-LE26 ferretería (4/9), 2048-94-LE26 basureros (3/5); 5 guardadas sin
  precio con nota. 2 cerradas archivadas. Top: 1171142-118-LE26, 4042-10-CO26 y 3191-128-LE26. 570 pruebas OK.

- 2026-11-12 (correcciones del «Informe de pruebas y fallas» del 11-11, 16 hallazgos; 570 pruebas OK):
  - 1 y 3 Evaluación: con líneas sin precio la oferta, el margen y el equilibrio dicen «· parcial (X de N
    líneas)» y la probabilidad sale «—» si falta precio; avisos si la oferta supera el monto estimado o queda
    bajo el punto de equilibrio. Un NO GO con precios parciales lo dice («con todas, el costo y la oferta
    serían mayores»): con margen 0 el NO GO por margen negativo es correcto (lo pone el supuesto).
  - 2 Orden de compra: `orden_proveedor.rut_valido` (módulo 11) y `validar` marca `<parte>.rut_invalido`; con
    faltantes, Excel y PDF solo se descargan marcando «Descargar igual, como borrador incompleto».
  - 4 Monto mínimo > máximo: aviso y no filtra (los 179 eran las que no informan monto, que el filtro no
    descarta: ahora el texto dice cuántas son). 12 Búsqueda: cada palabra debe ser comienzo de palabra.
  - 5 Una sola cifra: «evaluadas (con al menos un precio)» en Inicio, Licitaciones y Ranking (`comun.evaluadas_texto`).
  - 6 Compras Ágiles sin 2º llamado: mensaje con cuántas hay de 1er llamado y botón «Ver las de 1er llamado».
  - 7 Ranking con Decisión vacía = todas; 8 «Sin resultados» en vez de la tabla «empty»; 9 «Marca la casilla a
    la izquierda de una fila» (Streamlit solo selecciona con la casilla); 10 placeholders en español (el
    «Upload / 200MB per file» del cargador de archivos no se puede traducir en Streamlit: lo explica la ayuda);
    11 «1 evaluada»; 15 la hora de «Datos publicados» cambia cada 3 h con las Compras Ágiles (aclarado).
  - Sin cambio: 13 (los avisos de configuración son para la dueña, que administra la app), 14 (no existe rama
    `main`: `feature/api-mercadopublico` es la principal), 16 (no es mal emparejamiento: la línea 5 es un Legion
    i9 a $2.099.990 en Paris; los $563.025 son la mediana de todos los notebooks. La tabla de precios ahora
    marca «Ref. OC: precisa / categoría amplia»).
- 2026-11-11 (rutina 11:00 UTC): último radar completo de hace ~17 h → radar y OC disparados (`datos` cambió 11:39 y
  11:51; datos del 11-11 08:51, 454 licitaciones, 57 Compras Ágiles; la API de Compras Ágiles respondió HTTP 429 y su
  listado llega al 10-11 17:59). Lote de 8 nuevas (regla del 10-11: no se repiten líneas): 1427185-2-LE26 (8/11),
  1057404-111-CO26 (6/10), 691944-40-L126 (6/17), 1562-90-LE26 (4/7); 4 guardadas sin precio con nota. 5 cerradas
  archivadas. 4042-10-CO26 pasa a GO con condiciones (sin monto ni referencia precisa; ojo: OC parecidas $2,7 M vs
  $12,2 M). Top: 4042-10-CO26, 3191-128-LE26 y 1562-90-LE26. 561 pruebas OK.

- 2026-11-10 (búsqueda sin API, pedido de la usuaria: «un botón para que se active Claude Chrome y busque
  por ahí, para no gastar de la API»; 561 pruebas OK):
  - **Límite real:** una página web no puede abrir la extensión Claude en Chrome ni escribirle (solo se abre
    con su ícono; tiene atajos «/» y tareas programadas, pero nada que una página pueda llamar). El enlace
    `claude.ai/new?q=` no está documentado y hay reportes de que dejó de funcionar: no se usó.
  - **Lo que quedó:** bloque «Buscar con Claude en Chrome · sin costo de API» en la ficha y en Evaluación
    (`cotizar.panel_chrome`): la instrucción de esa licitación lista para copiar (`proveedores.pedido_chrome`,
    pide un JSON con la misma forma que la búsqueda con la API) y el cuadro «Respuesta de Claude en Chrome» +
    «Guardar precios» (`proveedores.importar`). La instrucción le pide a Claude en Chrome que pegue él mismo
    la respuesta si la pestaña sigue abierta, sin tocar otro botón. **No se pudo probar con la extensión real
    desde la sesión**: probado con AppTest; falta que la usuaria lo pruebe en su navegador.
  - **Sin inventar datos:** de esa búsqueda no hay registro de lo leído, así que al guardar la plataforma abre
    hasta 30 páginas (solo sitios públicos, no IP ni red interna). Precio «verificado» = escrito en la página
    del producto; el que no se pudo comprobar queda sin la marca (tiendas con JavaScript o que bloquean
    servidores). Correo o teléfono que no está en la página del proveedor: fuera de su campo, en la nota como
    «por confirmar: …». «14.990» escrito como número se lee 14990, no 14,99.
  - «Sumar a lo que ya hay» (`proveedores.sumar`) junta la respuesta con la búsqueda guardada sin repetir;
    sin la marca, la reemplaza. Se guarda en la rama `proveedores` como cualquier búsqueda (costo US$ 0).
  - De paso: el «Para» y las líneas del correo quedaban con lo del proveedor anterior tras una búsqueda
    manual (la clave del campo no cambiaba); ahora la clave lleva el proveedor.
- 2026-11-10 (auditoría y mejoras, pedido de la usuaria «revisa, audita y mejora»; 555 pruebas OK):
  - **Estado:** workflows de la semana todos en verde; sin claves ni tokens en el repo ni en su historial; la
    rutina corrió todos los días (03 al 09-11) y no hubo ninguna GO.
  - **NO GO falsos por el «techo con OC» (corregido).** La referencia OC es la mediana del producto ONU, que
    suele ser una categoría amplia: «Vestuario» (179 OC, p25 $7.200, mediana $12.900, p75 $30.000) marcaba NO GO
    una parka de pluma («361 % sobre OC») y «Pesas» (2 OC) una mancuerna de 30 kg («415 %»). La mitad de los
    productos tiene 1 o 2 OC. Ahora el techo solo usa referencias precisas (`presupuesto.referencia_confiable`:
    5+ OC y p75 ≤ 2 × p25; `ref_p75` se publica desde ahora en items.json) y, sin monto estimado, vale el **tope
    legal del tipo de licitación** (`evaluacion.TOPE_TIPO_UTM`: L1/E2 100 UTM, LE/CO 1.000, LP/B2 2.000, LQ/H2
    5.000). Sin monto ni referencia precisa queda la condición «revisar en las bases el presupuesto». Efecto:
    4042-10-CO26 pasa de NO GO a GO con condiciones y 1028-51-LE26 a falta precio; 29-101-LE26 sigue NO GO
    (oferta neta $104 M > 1.000 UTM). Con los datos del 10-11: 19 evaluadas, 1 GO con condiciones, 9 falta
    precio y 9 NO GO.
  - Sin monto publicado la **garantía** se calcula con la oferta (antes no se contaba nunca). El riesgo «supera
    el monto» dice cuánto más barato habría que comprar para entrar (p. ej. 3268-35-LE26: 25 %).
  - **La rutina repetía búsquedas sin resultado (corregido).** Del 03 al 09-11 volvió cada día sobre las mismas
    líneas sin precio («6 a completar, sin precios nuevos»): `seleccionar_mercado.py` ya no repite una línea
    buscada (`--reintentar` la fuerza). Tres licitaciones no cotizables por línea (2310-24-LE26, 1057421-44-LE26
    y 4284-176-L126) volvían al lote porque no quedaba registro: ahora tienen su JSON sin opciones y RUTINA 5b
    pide guardarlo siempre. Con los datos del 09-11 el lote son 8 licitaciones nuevas.
  - **Informes de licitaciones cerradas (corregido).** 175 de 198 archivos de `informes/mercado/` eran de
    licitaciones cerradas: cada corrida volvía a verificar sus precios y reescribía 379 archivos, y 171 de sus
    presupuestos estaban vacíos ($0, sin ítems: items.json solo trae las abiertas). `presupuesto.py` las archiva
    en `informes/mercado/cerradas/` (vuelven solas si la licitación reaparece; no archiva con menos de 50
    abiertas) y borra su presupuesto; `verificar_precios.py --licitaciones` solo revisa las abiertas. Quedan 29
    presupuestos y 45 PDF (antes 201 y 224).
  - **Hallazgo de negocio (sin cambio de código):** con precios de tienda, IVA sin crédito y margen 20 % la
    oferta sale ~1,5 veces el precio de tienda con IVA. De 16 evaluadas, recuperar el IVA y bajar el margen a
    10 % solo cambia 2: lo que mueve la aguja es comprar a precio de distribuidor (las «falta precio» y los
    «supera el monto» necesitan cotización de proveedor, no más búsquedas en tiendas).
  - **Compras Ágiles sin actualizar desde el 06-11 (aviso agregado).** La API de Compra Ágil responde HTTP 504
    («Endpoint request timed out») en el listado y en los detalles: el workflow termina en verde con «0 listadas»
    y «listado completo hasta 2026-11-06T16:54» (corridas del 09 y 10-11), por eso bajaron de 1.379 a 87 y el
    «ninguna de 2º llamado» de la rutina no era confiable. No es un error del código (es el servidor de Mercado
    Público), pero pasaba inadvertido: `meta.json` publica ahora `compras_agiles_listado_hasta` y la plataforma
    (Inicio y Compras Ágiles) avisa si lleva más de 24 h sin avanzar (`plataforma.compras_agiles_atrasadas`);
    RUTINA paso 9 lo informa. Si sigue así varios días: preguntar a la Mesa de Ayuda (600 0061 211) por la API.
  - **Pendiente de la usuaria:** PR #11 y #13 siguen abiertos (ya incluidos en la principal) y las 7 ramas viejas
    sin borrar (el modo automático no deja borrarlas desde aquí).

- 2026-11-10 (rutina 11:00 UTC): último radar completo de hace ~14 h → radar y OC disparados (`datos` cambió 11:39 y
  11:45; datos del 10-11 08:44, 433 licitaciones, 87 Compras Ágiles, ninguna de 2º llamado). Lote de 8 (3 a
  completar, sin precios nuevos): 5420-26-LE26 periféricos (2/7), 3191-128-LE26 textiles hospitalarios (1/7),
  1028-51-LE26 EPP (3/9, NO GO); juguetes 1638-105 y 5052-35 no se buscaron. Ninguna GO; top: 3191-128-LE26,
  5420-26-LE26 y 3996-45-LE26 (proveedores agregados a las dos primeras). 550 pruebas OK.

- 2026-11-09 (rutina 11:03 UTC): último radar completo de hace ~18 h → radar y OC disparados (`datos` cambió 11:09 y
  11:18; datos del 09-11 08:17, 468 licitaciones, 223 Compras Ágiles, ninguna de 2º llamado). Lote de 8 (4 a
  completar, sin precios nuevos): 4042-10-CO26 vestuario Los Lagos (6/6, NO GO: 361 % sobre OC); 2310-24, 1057421-44 y
  4284-176 no cotizables por línea. Ninguna GO; top: 3996-45-LE26, 3885-68-LE26 y 1362-13-LE26 (proveedores de
  neumáticos agregados). 550 pruebas OK.

- 2026-11-08 (rutina 11:00 UTC): último radar completo de hace ~18 h → radar y OC disparados; `datos` cambió solo una
  vez (11:15, radar; las OC no publicaron en 100 min). Datos del 08-11 08:15, 468 licitaciones, 248 Compras Ágiles,
  ninguna de 2º llamado. Lote de 8 (6 a completar, sin precios nuevos): 4964-30-LE26 juguetes (6/8, NO GO: $29,1 M
  contra $15 M); 4284-176-L126 no se buscó (líneas con varios productos). Ninguna GO; top sin cambio. 550 pruebas OK.

- 2026-11-07 (rutina 11:00 UTC): último radar completo de hace ~17 h → radar y OC disparados (`datos` cambió 11:38 y
  11:44; datos del 07-11 08:43, 466 licitaciones, 273 Compras Ágiles, ninguna de 2º llamado). Lote de 8 (6 a
  completar, sin precios nuevos): 1057420-43-L126 implementos deportivos (10/15, NO GO: 415 % sobre lo pagado en OC) y
  867990-146-L126 insumos de impresión 3D (2/13). Ninguna GO; top sin cambio: 3996-45-LE26, 3885-68-LE26 y
  1057448-53-LE26. 550 pruebas OK.

- 2026-11-06 (rutina 11:00 UTC): último radar completo de hace ~17 h → radar y OC disparados (`datos` cambió 11:42 y
  11:48; datos del 06-11 08:47, 474 licitaciones, 600 Compras Ágiles, ninguna de 2º llamado). Lote de 8 (7 a
  completar, sin precios nuevos): 3268-35-LE26 máquinas de ejercicio ILUS (Magallanes, 11/11 con precios de ILUS
  Fitness; NO GO, $41,2 M contra $30,8 M estimados). Ninguna GO; top: 3996-45-LE26, 3885-68-LE26 y 1057448-53-LE26.
  550 pruebas OK.

- 2026-11-05 (rutina 11:00 UTC): último radar completo de hace ~17 h → radar y OC disparados (`datos` cambió 11:42 y
  11:51; datos del 05-11 08:50, 468 licitaciones, 592 Compras Ágiles, ninguna de 2º llamado). Lote de 8 (7 a
  completar): 1134432-78-LE26 juguetes de Navidad (nueva, 3/14, NO GO a precio retail), 979-77-LE26 +2 líneas
  (5/14), 3996-45-LE26 +2 líneas (5/11). Ninguna GO; top sin cambio: 979-73-LE26 (cierra 06-11), 3996-45-LE26 y
  3885-68-LE26. 550 pruebas OK.

- 2026-11-04 (rutina 11:00 UTC): último radar completo de hace ~17 h → radar y OC disparados (el push dio error 500
  de GitHub dos veces; salió al tercer intento). `datos` cambió 11:40 y 11:46 (03-11 → 04-11 08:44, 454 licitaciones,
  826 Compras Ágiles, ninguna de 2º llamado). Lote de 8: 3996-45-LE26 computación (3/11), 979-78-LE26 eléctricos
  (2/10), 979-77-LE26 EPP (3/14), 3951-58-L126 salud (1/9, NO GO por monto), 1075963-447-LE26 quirúrgicos (0/20); las
  3 a completar sin precios nuevos. Ninguna GO; top: 979-73-LE26, 3996-45-LE26 y 3885-68-LE26. 550 pruebas OK.

- 2026-11-03 (rutina 11:00 UTC): último radar completo de hace ~15 h → radar y OC disparados (`datos` cambió 11:39 y
  11:45; datos del 03-11 08:44, 433 licitaciones, 657 Compras Ágiles, ninguna de 2º llamado). Lote de 8 (7 a
  completar): 3885-68-LE26 computación (nueva, 4/8), 4053-44-LE26 completa tops Cherokee y parkas (pasa a NO GO: supera
  el estimado), 1295444-14-L126 +1 línea; las demás sin precios nuevos. WebFetch no abre paris.cl ni apple.com desde
  la sesión (red): precios solo de resultados de búsqueda. Ninguna GO; top: 979-73-LE26, 3885-68-LE26 y
  1057448-53-LE26 (todas «falta precio»). Se usó --maximo 8 (RUTINA del 02-11) aunque la tarea dice 4. 550 pruebas OK.

- 2026-11-02 (pedido de la usuaria: que la rutina cubra más): `seleccionar_mercado.py` retoma primero las
  licitaciones a medias (con precio en algunas líneas) solo con las líneas que faltan (`completar: true`),
  salvo las que ya son NO GO por monto u OC (completarlas solo sube la oferta); antes una licitación ya
  buscada nunca volvía. `guardar_mercado.py` combina la búsqueda nueva con la guardada (conserva líneas y
  opciones, sin repetir URL). RUTINA 5b: `--maximo 8` (antes 4). Con los datos del 02-11 el lote serían 8
  licitaciones a medias (53 líneas); quedan ~73 nuevas en espera. Ojo: el doble de licitaciones gasta
  aproximadamente el doble de créditos de la cuenta de la rutina (la corrida del 25-10 fueron ~US$3,6 por 4).

- 2026-11-02 (pedido de la usuaria): búsqueda de proveedores manual. La ficha muestra «Búsqueda manual» y el
  botón «🔎 Buscar proveedores» (principal) con el modelo, el costo aproximado y el tope por búsqueda en la ayuda;
  `buscar_al_abrir: false` en config.yaml. «Buscar de nuevo» sigue para repetirla.

- 2026-11-02 (pedido de la usuaria: Haiku y que no vuelva a gastar de más; la prueba quemó ~US$15):
  `proveedores.modelo: claude-haiku-5-5`, 5 búsquedas y 6 páginas (antes 8 y 12), cada página cortada en 8.000
  tokens (`max_content_tokens`), `tope_usd_por_busqueda` 0,60 (se corta entre rondas y el error informa lo
  gastado) y `tope_usd_diario` 3,0 en la plataforma (suma todas las sesiones; se reinicia si la app se
  reinicia). Sin saldo no reintenta y lo dice. El pedido a Claude ahora trae «Cómo trabajar»: agrupar líneas
  por búsqueda, abrir solo páginas de producto o contacto, no repetir, terminar con respuesta parcial.
  `buscar_al_abrir` sigue apagada. Recomendado a la usuaria: límite de gasto en console.anthropic.com.

- 2026-11-02 (comparación de modelos con la clave de la usuaria): 4 corridas de «Comparar modelos de búsqueda»
  (nº 1 y 3 canceladas, nº 2 completa, nº 4 cancelada porque el saldo bajó de US$10,01 a 1,46). Gasto total
  ~US$12. La nº 2: Haiku en 1057448-53-LE26 (sillas) 6 proveedores, 11 precios, 7/7 líneas, US$0,31; Sonnet en
  1362-13-LE26 4/9 líneas, US$0,54; las demás fallaron con 400 por saldo agotado. **Opus gastó ~US$1,5–2 por
  búsqueda** (lee hasta 12 páginas y las reenvía en cada ronda); el costo que calcula `buscar` no cuenta las
  búsquedas que fallan. Por eso `proveedores.buscar_al_abrir: false` (solo con el botón). Pendiente: decidir
  modelo (Haiku parece suficiente) y bajar `max_paginas` antes de volver a encender la búsqueda automática.

- 2026-11-02 (prueba de modelos, pedido de la usuaria): la búsqueda de proveedores elige modelo en
  `config.yaml > proveedores.modelo` (Opus 5.5, Sonnet 5.5 o Haiku 5.5). Haiku usa las herramientas web básicas
  (`web_search_20250305`/`web_fetch_20250910`) y no tiene respaldo de modelo; el costo se calcula con la tarifa
  de cada modelo (`TARIFAS`, Haiku con tarifa larga sobre 100 mil tokens). La comparación no se pudo correr
  desde Claude Code: la API responde 400 «Requests sent from a sandbox with restricted network access are not
  allowed to use tool web_fetch» (no se cobra). Nuevo workflow **«Comparar modelos de búsqueda»**
  (`scripts/comparar_modelos.py`), que necesita el secreto de repositorio `ANTHROPIC_API_KEY`. El error 400
  ahora muestra el motivo de la API. La clave que la usuaria pegó en el chat no quedó en ningún archivo:
  recomendar rotarla en console.anthropic.com después de guardarla en Streamlit y GitHub.

- 2026-11-02 (ideas de mejora, pedido de la usuaria «aplícalas»):
  - **⚪ FALTA PRECIO** (`evaluacion.FALTA_PRECIO`): con precio para menos del 80 % de las líneas
    (`evaluacion.cobertura_minima`) no hay GO; antes salía «GO con condiciones» con el margen de una parte del
    pedido. En la plataforma se ve como «⚪ Falta precio»; en el ranking es un filtro más.
  - **Techo con OC sin monto estimado:** NO GO si la oferta de las líneas con referencia supera en más de 20 %
    (`tolerancia_sobre_oc`) lo que el Estado pagó en OC parecidas, con referencia en al menos la mitad de las
    líneas con precio (`referencia_minima`). Simulación con los datos del 02-11: de 16 «GO con condiciones» a 0;
    12 pasan a falta precio y 4 a NO GO (29-101-LE26 +82 % sobre OC, 2111-330-LE26 +245 %, 1904-10-LE26 +25 %,
    5611-23-LE26). Ojo: 2111-330 era el «GO» pedido el 01-11 (ropa de trabajo HUAP); un +245 % puede ser también
    una referencia de otra presentación: revisar las OC antes de descartarla.
  - **Búsqueda de proveedores automática** solo si falta precio (bajo `cobertura_minima`) y el monto estimado
    llega a `proveedores.monto_minimo_al_abrir` ($1.000.000; sin monto sí busca). El botón sigue disponible.
  - **PDF solo si cambia su contenido** (`informes/pdf/huellas.json`, SHA-256 del HTML): antes ~200 PDF por
    corrida (138 sin cambios, solo la fecha interna de Chromium). Se borran los PDF de evaluaciones que ya no
    tienen informe (36: la ficha ofrecía descargar evaluaciones antiguas).
  - No aplicada: saltarse el detalle de las Compras Ágiles de 1er llamado. El llamado solo viene en el detalle
    (`convocatoria.estado_convocatoria`), no en el listado: igual habría que pedirlo.
  - Ramas sin trabajo pendiente borradas (ver Estado).

- 2026-11-02 (auditoría del PR #13 antes de unirlo, pedido de la usuaria): uso de la API revisado contra la
  documentación vigente (herramientas `web_search_20260209`/`web_fetch_20260209`, `output_config` con esfuerzo y
  JSON, respaldo `fallbacks: "default"`, `pause_turn`, precio de Claude Opus 5.5 US$4/20 por MTok): correcto.
  Respeta la regla EMT, el IVA de las compras como costo (guarda precios netos) y no guarda datos personales.
  Corregido antes de unir: (1) un precio quedaba «verificado» si la URL salía en la búsqueda y el número en
  cualquier página: ahora solo si Claude abrió la página de ese producto y el precio está escrito ahí
  (`paginas()`), con columna «Verificado» en la tabla de precios; (2) el pedido de respaldo sin formato JSON no
  pedía precios; (3) el tope de búsquedas automáticas era por sesión (se reiniciaba al recargar): ahora es diario
  y suma todas las sesiones (`maximo_al_abrir_por_dia: 10`); (4) costos citados distintos (US$0,20–0,40 y
  0,40–0,80): queda 0,40–0,80 en todas partes. 538 pruebas OK. Unido a la principal: el PR #13 queda redundante.
  **Para usarlo en la plataforma:** secreto `anthropic_api_key` y, para guardar las búsquedas, `github_token` con
  Contents: Read and write.

- 2026-11-02 (auditoría, pedido de la usuaria): workflows de los últimos 3 días, todos en verde (el cron del
  radar sigue atrasándose 5–6 h; la rutina lo dispara a las 8:00). Evaluación del 02-11 al día: 27 evaluadas,
  16 GO con condiciones y 11 NO GO, con la fila de IVA de las compras en todas. Ninguna Compra Ágil de 1er llamado
  cotizada después de la regla EMT (las 5 con precios son del 25 y 26-10). Sin RUT reales en el repo (solo los de
  ejemplo en las pruebas). **Llevado a la principal el PR #11** (auditoria-datos), que nunca se unió:
  «Órdenes de compra históricas» restaura la caché de Compras Ágiles antes de publicar (sin eso, cada día la
  plataforma quedaba sin Compras Ágiles hasta la siguiente corrida de Compras Ágiles) y RUTINA paso 2 revisa si
  corrió un radar completo en 12 h en vez de `generado` (Compras Ágiles lo renueva cada 3 h). El PR #11 queda
  redundante (se puede cerrar). **PR #13** (buscar-proveedores, de otra sesión) abierto y sin unir: 535
  pruebas OK con `anthropic` instalado, respeta la regla EMT y guarda los precios netos (el IVA se suma
  como costo). Para que funcione hace falta el secreto `anthropic_api_key` en Streamlit. Ojo con el gasto:
  busca sola al abrir cada ficha (ver la entrada de arriba: costo y tope corregidos).
  Ramas sin trabajo pendiente: ordenes-compra, plataforma, arreglo-ficha, actualizacion-diaria y bitacora-pr9.

- 2026-11-02 (rutina 11:00 UTC): radar y OC disparados (`datos` cambió 11:13 y 11:16; datos del 02-11 08:15, 462
  licitaciones, 1.379 Compras Ágiles, ninguna de 2º llamado). Precios con WebSearch (sin verificar): 29-101-LE26
  vestuario interior ALR (4/4; GO con condiciones, pero a precio de tienda la oferta casi duplica las OC del Estado:
  solo con fabricante bajo ~$9.000 neto por prenda), 3436-107-LE26 ajuar mochila (3/3; NO GO, supera el estimado),
  1380-211-LE26 colchones clínicos y 2483-255-LE26 insumos de rescate por monto global (0, sin precio en tiendas).
  Top: 29-101-LE26, 2111-330-LE26 y 1090-17-LE26. Proveedores de 29-101 sin correo publicado. 511 pruebas OK.

- 2026-11-02 (pedido de la usuaria): proveedores al abrir la ficha y correo de solicitud de cotización (ver
  «Última tarea»). Costo por búsqueda ~US$0,20–0,40 con `claude-opus-5-5`; se configura en `config.yaml >
  proveedores`. Rama `feature/buscar-proveedores`; 521 pruebas OK.
  Auditoría el mismo día: 10 hallazgos corregidos (detalle en «Última tarea»); las pruebas de la ficha limpian
  las cachés de `cotizar` para no verse entre sí. 528 pruebas OK.
- 2026-11-02 (pedido de la usuaria «¿por qué dice sin evaluar?»): de 1.990 abiertas (licitaciones y Compras Ágiles) solo 25 tienen precio de
  tiendas; las demás no tienen costo y no se puede calcular el margen. Estimar con OC no sirve como arreglo (toma
  lo que pagó el Estado como costo: 1.308 NO GO falsos). Se cambió «⚪ Sin evaluar» por «⚪ Falta precio», con
  ayuda en la columna (qué hacer) y el conteo «N con decisión» sobre la tabla. 529 pruebas OK.
- 2026-11-02 (pedido de la usuaria): la búsqueda de proveedores trae también precios de varias fuentes por línea
  (solo los escritos en la página del producto) y la evaluación usa el más barato. Ver «Última tarea». 535 pruebas OK.

- 2026-11-01 (pedido de la usuaria «Actualiza todo», 21:29 UTC): radar, OC y Compras Ágiles disparados (OK; `datos`
  del 01-11 18:37, 462 licitaciones, 1.527 Compras Ágiles, ninguna de 2º llamado). Precios con WebSearch (sin
  verificar): 2111-330-LE26 ropa de trabajo HUAP (4/4) → **primer GO** (margen 17 %, cierre 04-11; ojo, la oferta
  triplica lo que el Estado pagó en OC), 5611-23-LE26 vestuario UV (1/4) y dos de mobiliario por líneas (0, no se
  buscaron). Top: 2111-330-LE26, 1090-17-LE26 y 979-73-LE26. 498 pruebas OK.

- 2026-11-01 (rutina 11:00 UTC): `datos` del 01-11 03:19 (menos de 6 h: sin disparar workflows; 462 licitaciones,
  1.537 Compras Ágiles, ninguna de 2º llamado). Precios con WebSearch (sin verificar): 4629-34-LE26 vestuario DT
  (4/5; NO GO, supera el estimado), 1703-17-LE26 uniformes clínicos (1/5; NO GO), 1709-29-LE26 grupo
  electrógeno y 1216088-27-LE26 aseo (0, sin productos detallados). Mejores sin cambio: 1090-17-LE26,
  979-73-LE26 y 4053-44-LE26. 498 pruebas OK.

- 2026-10-31 (pedido de la usuaria «Actualiza todo», 22:33 UTC): se dispararon radar y OC (ambos OK; `datos` del
  31-10 19:41, 462 licitaciones, 1.543 Compras Ágiles, ninguna de 2º llamado). Precios con WebSearch (sin
  verificar): 4451-129-L126 herramientas alumbrado (4/14), 4053-44-LE26 vestuario CESFAM (1/6; GO con
  condiciones solo por las parkas, entra al top 3), 2111-316-LR26 TPN en comodato (0/13, no se buscó) y
  2258-237-LE26 Zebra (0/6). Mejores: 1090-17-LE26, 979-73-LE26 y 4053-44-LE26. 498 pruebas OK.

- 2026-10-31 (rutina 11:00 UTC): `datos` del 31-10 03:44 (menos de 6 h: sin disparar workflows; 435 licitaciones,
  1.574 Compras Ágiles, ninguna de 2º llamado). Precios con WebSearch (sin verificar): 635-183-L126 herramientas
  Arica (4/9), 1057448-53-LE26 sillas Iquique (2/7; GO con condiciones, entra al top 3), 1725-232-LE26 libros
  (0/10) y 218-55-LE26 juguetes (0/6, sin productos). Mejores: 1090-17-LE26, 979-73-LE26 y 1057448-53-LE26
  (proveedores nuevos: Muebles Asenjo, Dimusa, Pandalino; sin correos). 498 pruebas OK.

- 2026-10-30 (rutina 11:00 UTC): `datos` del 30-10 07:31 (menos de 6 h: sin disparar workflows; 431 licitaciones,
  799 Compras Ágiles, ninguna de 2º llamado). Precios con WebSearch (sin verificar; algunos reutilizados del 25 y
  27-10): 1295444-14-L126 EPP cementerio (7/16), 3568-31-L126 ferretería (7/17), 2832-42-L126 deportes (4/9) y
  1362-13-LE26 neumáticos (5/9). Mejores: 1090-17-LE26, 979-73-LE26 y 3567-42-LE26 (proveedores: mayoristas de
  juguetes de 4768-55-LE26). 2446-307-LE26 cerró hoy. 498 pruebas OK.

- 2026-10-29 (rutina 11:00 UTC): `datos` del 29-10 07:56 (menos de 6 h: sin disparar workflows; 434 licitaciones,
  926 Compras Ágiles, ninguna de 2º llamado). Precios con WebSearch (sin verificar): 1417913-152-L126 audiovisual
  Iquique (5/18; GO con condiciones solo por esos ítems), 1057544-363-LE26 tóner Talcahuano (4/15),
  4236-30-LE26 juguetes Curanilahue (0/18, sin productos definidos) y 4407-29-L126 insumos FOFAR (0/7).
  Mejores sin cambio: 2446-307-LE26 (cierra 30-10), 1090-17-LE26 y 979-73-LE26. 498 pruebas OK.

- 2026-10-28 (rutina 11:03 UTC): `datos` del 28-10 03:25 (menos de 6 h: sin disparar workflows; 422 licitaciones,
  910 Compras Ágiles, ninguna de 2º llamado). Precios con WebSearch (sin verificar): 3567-42-LE26 juguetes (2/9),
  2018-37-LE26 vestuario antártico DGAC (3/8), 2335-67-LE26 insumos clínicos (0/7) y 1079580-34-LE26 repuestos
  Carabineros (0/7, no se buscó). Las dos con precios, GO con condiciones solo por los pocos ítems cotizados.
  Mejores sin cambio: 2446-307-LE26, 1090-17-LE26 y 979-73-LE26. 498 pruebas OK.

- 2026-10-27 (rutina 11:00 UTC): `datos` del 27-10 07:01 (menos de 6 h: sin disparar workflows; 395 licitaciones,
  1.113 Compras Ágiles, ninguna de 2º llamado). Precios con WebSearch (sin verificar): 1090-17-LE26 herramientas
  CONAF (7/13; GO con condiciones, margen 15 %, entra al top 3), 1904-10-LE26 neumáticos (4/12),
  2366-44-LE26 computación (3/14) y 2107-168-LE26 oficina (0/20). Mejores: 2446-307-LE26, 1090-17-LE26 y
  979-73-LE26. Proveedores nuevos para 1090-17-LE26 (sin correos: no hay borradores). 498 pruebas OK.

- 2026-10-26 (rutina 11:00 UTC): `datos` del 26-10 08:11 (466 licitaciones, 1.437 Compras Ágiles, ninguna
  de 2º llamado). Precios con WebSearch (sin verificar): 1057544-349-LE26 oficina (3/16), 3614-42-LE26 pie
  diabético (1/17), 1641-427-LP26 marcapasos (0/15, no se buscó) y 2981-298-LE26 laboratorio (0/14). Las dos
  con precios salen «GO con condiciones» solo por los pocos ítems cotizados. Mejores: 2446-307-LE26,
  3000-37-LE26 y 979-73-LE26 (proveedores nuevos, sin correos confirmados: no hay borradores). 498 pruebas OK.

- 2026-10-26 (pedido de la usuaria): 1) si la oferta con IVA supera el monto estimado, la evaluación es
  **NO GO** (antes solo sobre el 130 %; quedaba «GO con condiciones»); 2) **IVA sin crédito fiscal**:
  `evaluacion.recupera_iva_compras: false` en config.yaml (interruptor en ⚙️ Supuestos). El IVA de la compra
  es costo: `armar_presupuesto(..., iva_es_costo=True)` calcula costo con gastos y oferta sobre precio × 1,19
  (`iva_compras` en el presupuesto, fila propia en la tabla de costos y en el informe ejecutivo);
  `costo_unitario_neto` sigue siendo el precio sin IVA (la orden al proveedor lo usa); «Estimar con OC»
  descuenta también el IVA para que la oferta siga en la mediana. Con los datos del 25-10: 14 → 10 «GO con
  condiciones» y 5 → 9 NO GO (las 4 nuevas, por superar el monto); las ofertas suben 19 %.
- 2026-10-26 (auditoría de la plataforma del 25-10, PDF subido por la usuaria): 1) botón «Orden de compra»
  de la ficha: ya corregido (f91a307); 2) IndexError con selección obsoleta: se valida el índice en
  Licitaciones/Compras Ágiles, Inicio y el ranking; 3) «$…$» se dibujaba como fórmula: `comun.md` escapa
  los «$» en la tabla de costos, razones, condiciones, riesgos, correos y aviso de decisión; 4) «None» en la
  ficha (Pagado Estado, N° OC): texto «—» (`comun.numero_texto`); en las tablas grandes queda «None» para no
  perder el orden numérico (Streamlit no deja cambiarlo; `df.style.format(na_rep=...)` no funcionó con
  column_config); 5) errores sin traceback (`client.showErrorDetails = "type"`). Datos personales de la orden:
  vienen de los secretos (confirmado). Enlaces a `feature/api-mercadopublico`: es la rama por defecto, no se
  cambian. «Actualizar ahora» necesita el secreto `github_token` en Streamlit Cloud (lo agrega la usuaria).
- 2026-10-26: Compras Ágiles de 1er llamado marcadas con 🚫 en la tabla (si `soy_emt` es false) y la ficha
  dice en rojo que no puede cotizarla. La usuaria seguía viéndolas porque su sesión tenía Llamado = «Todos»
  de antes (los filtros se conservan); una sesión nueva parte en «2º».
- 2026-10-26 (informes y repositorio): guía en PDF revisada (14 páginas): sección 7.5 «EMT y giros del SII»
  con 13 códigos de actividad por rubro y la ruta del trámite, erratas integradas (aceptación de la OC,
  referencia 801, Mesa de Ayuda 600 0061 211). El generador es `pdf/generar.py` del scratchpad de la sesión
  (no está en el repo). `.claude/RUTINA.md` al día (EMT, Compras Ágiles de 2º llamado en el resumen). Unida
  `feature/arreglo-ficha` (otra sesión, mismo error de la ficha: texto «PRECIOS para» y prueba). Ramas
  `feature/actualizacion-diaria` y `feature/bitacora-pr9` ya están contenidas en la principal (lo que les
  falta es historia vieja); `feature/ordenes-compra` y `feature/plataforma` sin commits pendientes.
- 2026-10-26 (EMT): la ficha de proveedor de la usuaria dice «No clasifica como Empresa de Menor Tamaño»
  (persona natural, tamaño «Sin información» en el SII), así que no puede cotizar Compras Ágiles de 1er
  llamado. Nuevo `compra_agil.soy_emt: false` en config.yaml: `seleccionar_mercado.py` salta las de 1er
  llamado (la rutina no gasta búsquedas en ellas) y la página Compras Ágiles parte con Llamado = 2º y un
  aviso (con «Todos» se ven todas). Con los datos del 25-10 las 1.558 abiertas son de 1er llamado: 0 visibles.
  Si la reclasifican como EMT, poner `soy_emt: true`.
- 2026-10-26 (arreglo): al abrir la ficha y cambiar de página fallaba con StreamlitValueAssignmentNotAllowedError:
  el botón «Orden de compra al proveedor» tenía la clave `oc_<código>` y `conservar_estado("oc_")` lo
  reasignaba. Ahora se llama `abrir_oc_<código>` y `conservar_estado` salta cualquier valor que Streamlit no
  deja asignar (botones, tablas con selección, cargas de archivo). Recorrido en Chromium por las 7 páginas con
  fichas abiertas y los botones de la ficha: sin errores.
- 2026-10-26 (plataforma, pedido de la usuaria, directo en la principal): los filtros de Licitaciones, Compras
  Ágiles, el ranking de Evaluación y los supuestos se conservan al cambiar de página
  (`comun.conservar_estado` con más prefijos; salta las tablas `*_tabla`, que Streamlit no deja reasignar;
  aviso de valor duplicado silenciado en `.streamlit/config.toml`). La ficha de una fila marca con ⭐ el mejor
  proveedor de cada línea (el mismo que elige `armar_presupuesto`), dice qué líneas no tienen precio y trae
  botones para descargar sus PDF (presupuesto, ficha GO / NO GO, informe ejecutivo: `manuales.pdfs_de`).
  Probado en Chromium a 1366 y 390 px. Ojo: con los datos del 25-10 solo 19 licitaciones abiertas tienen
  precios de tiendas y ninguna Compra Ágil abierta (luego otra sesión cotizó 1057501-3710-COT26); las 143 de `informes/mercado` ya están todas en la rama
  `datos` (las demás cerraron).
- 2026-10-26 (plataforma, pedido de la usuaria, directo en la principal): «Precios por línea» salía con «None» en
  1956-37-COT26 aunque sus precios ya estaban publicados en `datos`: la plataforma guardaba los datos 30 minutos
  en caché. Ahora lee la rama `datos` en su último commit (`plataforma.version_datos` con `info/refs`, sin límite
  por hora, revisado cada minuto; `origen_en_commit` fija la URL raw en ese commit): cada publicación se ve en
  ~1 minuto. Probado en Chromium con los datos reales. 507 pruebas OK.
- 2026-10-26 (PRECIOS para 1956-37-COT26): Compra Ágil Deprov. Educación Cordillera, 1 termo hervidor 20 L
  (doble pared inox, termostato) y 2 termos de 2,8–3 L (Eco Boil 750 W, panel digital; cierra 26-10 08:00,
  estimado $250.000). Con WebSearch, sin verificar (algunos links son de listado, no de ficha): línea 1 Ventus
  20 L Sodimac $59.990 c/IVA (Easy VHA-20 $74.990; Nex 20 L Mercado Libre $55.170, aproximada: no confirma doble
  pared); línea 2 Electron BA-6928 (2,8 L, 750 W, Eco Boil, calza con la descripción) Sodimac $29.990, Easy
  $33.990, Falabella $34.990. Oferta sugerida $151.162 c/IVA (margen 20 %), bajo el estimado; el Estado pagó
  $129.990 neto por unidad (mediana OC). 495 pruebas OK.
- 2026-10-26 (PRECIOS para 4037-378-COT26, 01:45 UTC): Compra Ágil Municipalidad de Fresia, 1 impresora
  multifuncional para Dirección de Obras (cierra 26-10 08:00, estimado $800.000, entrega 2 días). El anexo
  con la especificación no se pudo abrir: se supuso A3 con wifi y dúplex. Con WebSearch, sin verificar: HP
  OfficeJet Pro 9730 (A3, dúplex, ADF, wifi) Mercado Libre $409.990 c/IVA ($344.529 neto), SP Digital
  $559.990; Brother MFC-T4500DW (A3, tanque) Ripley $693.990. Oferta sugerida $516.587 c/IVA (margen 20 %),
  bajo el estimado. OC del Estado: «impresoras multifuncionales» mediana $246.428 neto (p75 $402.248, 65 OC;
  mayormente A4); la ref. del ítem ($2,99 M, «impresoras de bandas», 2 OC) no es comparable. 495 pruebas OK.
- 2026-10-26 (PRECIOS para 1057501-3710-COT26, 01:30 UTC): Compra Ágil Sótero del Río, 10 sillas
  ergonómicas con brazos y respaldo medio (cierra 26-10 08:00, estimado $800.000). Con WebSearch, sin
  verificar: Paris (marketplace) y Sodimac Enzo, $69.990 c/IVA ($58.815 neto). Costo $617.559 neto, oferta
  sugerida $881.874 con IVA (margen 20 %): **supera el estimado**; con IVA, $800.000 deja ~8,9 % de margen.
  El Estado pagó $77.000 neto por silla (mediana OC). Sin precios de Dimerc, Prisa ni Mercado Libre. 495 pruebas OK.
- 2026-10-26: «no aparecen la mejor tienda y precio en las Compras Ágiles»: de 1.574 abiertas, 0 tienen precios de
  tiendas (la rutina hace 2 por día y las del 25-10, libros y oficina, no tenían resultados). La ficha y la
  evaluación sin precios ahora lo dicen y muestran «PRECIOS para: <código>» para copiar en la sesión de la rutina
  (`comun.pedir_precios`); «Mejor tienda» vacía muestra «—». Pedido a mano para 1057501-3710-COT26 (silla
  ergonómica) en `session_01L3RAfgqwUvEXxzpcqNoJmB`.

- 2026-10-26: error en la plataforma al abrir la ficha de una Compra Ágil y volver a dibujarla
  (`StreamlitValueAssignmentNotAllowedError` en el botón «Orden de compra al proveedor»): su clave era
  `oc_<código>` y `app.py` reasigna todas las claves `oc_` para conservar el formulario de la orden, pero
  Streamlit no deja asignar el valor de un botón. Clave nueva `ir_oc_<código>` y prueba que corre la ficha dos veces.

- 2026-10-25 (revisión de los 76 commits del 21 al 25-10, pedida por la usuaria; correcciones directo en la
  principal, a pedido): la orden al proveedor ya no lleva precios estimados con OC (van vacíos y el aviso
  dice cuántos faltan); textos que empiezan con «=» quedan como texto en el Excel de evaluación y en la orden
  (`almacenamiento.texto_en_celda`); `seleccionar_mercado.py` acepta Compras Ágiles con 1 día al cierre (antes
  3: quedaba fuera el 88 %) y sus cupos no gastan el tope por rubro; días al cierre contados desde hoy
  (`plataforma.dias_al_cierre`, también en `evaluar_licitaciones.py`); un solo conjunto de unidades «globales»
  (`presupuesto.UNIDADES_GLOBALES`, lo usa `item_concreto`); IVA de `totales` redondea como ROUND de Excel;
  la tabla «Precios por línea» se rearma si cambian los datos y las cotizaciones se guardan por línea.
  Simulado con los datos del 25-10: selección (2 Compras Ágiles RM de 14-15 ítems), evaluación completa
  (2.047 vigentes, 19 evaluadas, Excel sin fórmulas), las 7 páginas en Chromium (1366 y 390 px, sin errores)
  y la orden con «Estimar con OC». 506 pruebas OK.

- 2026-10-25: PR #9 unido (01fbc93): el radar corre todos los días desde el 26-10, 10:07 UTC.

- 2026-10-25 (rutina 11:00 UTC): datos `datos` del 25-10 08:16 (465 licitaciones, 1.596 Compras Ágiles).
  Precios con WebSearch (sin Workflow; la sesión no abre las tiendas: quedan sin verificar) para
  2452-25-LE26 tóner (14/18 ítems; GO con condiciones, pero la oferta supera el estimado),
  979-73-LE26 EPP (14/18; GO con condiciones, margen 16 %), 3384-167-COT26 libros (0/6) y
  1075956-166-COT26 oficina (0/5, especificación en anexo). Mejores: 3654-36-LE26, 612-44-LE26 y
  4768-55-LE26 (cierran 26-10; ya tenían proveedores). 482 pruebas OK.

- 2026-10-25: actualización diaria (pedido: «todos los días a las 8:00, de lunes a lunes»). Tarea de Claude
  todos los días 7:59 (aplicado); radar de GitHub todos los días 10:07 UTC y corrección de `.claude/RUTINA.md`
  paso 2 en el PR #9. Con datos frescos, y lo están siempre porque Compras Ágiles publica cada 3 horas, la rutina
  saltaba al paso 6 y nunca buscaba precios; ahora salta al 5b. La primera corrida falló porque «Ejecutar ahora»
  creó una sesión nueva sin repo (ver «Estado»).

- 2026-10-25: tarea programada creada y lanzada una vez. Una tarea con sesión nueva en cada corrida no
  sirve: esas sesiones no tienen el repo conectado y el modo automático les niega `add_repo` (probado en
  `session_01VZ5VVWs2D4QfuQfqbg4sYe`), por eso corre en una sesión dedicada creada con el repo
  (`create_session` con `source_url`).

- 2026-10-25: rutina con créditos de Claude: `.claude/RUTINA.md` ya no sube al dashboard (la plataforma
  lee sola), busca precios para hasta 4 licitaciones al día (`seleccionar_mercado.py --maximo 4
  --compras-agiles 2`, sin las que no son compra y venta directa) y publica con radar «solo exportar».
  Tarea programada «Actualizar Radar de Licitaciones», días hábiles 8:59 (America/Santiago).

- 2026-10-25: menú arriba y ⚙️ Supuestos en un botón (sin barra lateral: ~1.200 px útiles en 1366).
  Filtros y columnas «Decisión» (GO / con condiciones / NO GO / sin evaluar) y «Compra-venta»
  (`radar.plataforma.compra_venta`: ✅ productos para revender, ❌ servicios/ISP/licencias, ❓ bases);
  `item_concreto` se movió de `scripts/seleccionar_mercado.py` a `radar.plataforma`. 493 pruebas OK.

- 2026-10-25: «Recordarme en este equipo»: cookie `radar_acceso` (30 días) con una llave derivada de
  la clave (`comun.token_acceso`); se escribe con un componente invisible porque Streamlit solo lee
  cookies (`st.context.cookies`). «Cerrar sesión» en la barra lateral la borra. Probado en Chromium
  (recargar y abrir otra sección no piden la clave). 492 pruebas OK.

- 2026-10-25: las tablas no cabían en la pantalla de la usuaria (notebook 1366 px, ~904 px útiles
  con el menú abierto). Anchos fijos por columna, decisiones abreviadas («🟡 Con condiciones»),
  regiones cortas, 💲 = con precios de tiendas, ⚡ = Compra Ágil; organismo, tipo y link pasan a la
  ficha. Pruebas nuevas para el ranking y la ficha. 490 pruebas OK.

- 2026-10-25: creada de nuevo con `plataforma/app.py`: **la plataforma funciona** en
  https://radar-mercadopublico.streamlit.app (probada por la usuaria en incógnito). En su Chrome normal
  fallaban tablas e indicadores («Failed to fetch dynamically imported module»): copia defectuosa
  guardada o extensión; se arregla borrando los datos de ese sitio. Bajar los datos toma ~1,3 s y
  procesarlos ~0,2 s; la espera larga es el arranque de Streamlit Cloud cuando la app duerme.

- 2026-10-25: la plataforma se publicó en https://radar-mercadopublico.streamlit.app desde la cuenta
  Yakazor (Carlag96 no es admin del repo). El primer intento quedó con archivo principal
  `plataforma/evaluar.py` y la página salía en blanco: debe ser `plataforma/app.py`. Streamlit no deja
  cambiarlo: hay que borrar la app (guardando antes los secretos) y crearla de nuevo con el mismo URL.

- 2026-10-25: verificado en producción tras unir: «Órdenes de compra históricas» OK (40150220712,
  ya publica datos); «Compras Ágiles» (40150222091) lanzó sola «Publicar datos (solo exportar)»
  (40150264913, OK): `datos` del 24-10 22:25 con Compras Ágiles de las 22:20; informes regenerados
  (9e2fd96, 20e7f53). La plataforma lee bien esas corridas (`radar.actualizacion.corridas`).

- 2026-10-25: el usuario pidió unir: PR #2 y PR #3 unidos a `feature/api-mercadopublico`.

- 2026-10-25: PR #2 y #3 tenían conflictos con la principal solo en informes generados (las dos
  ramas corrieron «Verificar precios e informes PDF»). Resueltos tomando la versión de la principal
  (más reciente); ambos PR quedan «clean». La plataforma aún no está publicada: falta unir los PR
  y crear la app en share.streamlit.io (rama principal, `plataforma/app.py`, secretos).

- 2026-10-25: verificada la corrección de «Órdenes de compra históricas» (corrida 40146638863, éxito).
  Tarea del 25-10 terminada; PR #3 actualizado. Pendiente: que el usuario una los PR #2 y #3.

- 2026-10-25: causa de la falla diaria de «Órdenes de compra históricas»: carácter de control en
  una descripción de OC rompía la exportación a Excel. Corregido (y en la orden de compra y el
  Excel de evaluación). Carga de orden en JSON más robusta. 489 pruebas OK.

- 2026-10-25: radar lanzado a mano terminó bien: `datos` del 24-10 21:19 (465 licitaciones,
  1.600 Compras Ágiles). Auditoría de la plataforma: margen de recarga 5 min, ayuda del número
  de OC; prueba completa en Chromium OK con los datos nuevos.
- 2026-10-25: páginas «Actualizar datos» y «Manuales»; Compras Ágiles se publican al terminar;
  487 pruebas OK. Falta: auditoría y la falla de «Órdenes de compra históricas».
- 2026-10-25: plataforma web publicada en la rama `feature/plataforma` (PR #3), 482 pruebas OK.
  Pedido nuevo: bitácora, botón de actualización, manuales en PDF, auditoría.

- 2026-12-03 18:05 — A pedido de la usuaria se reactivaron **solo los descargadores Haiku** (licitaciones-1 y compras_agiles-1) más elector, vigilante y reanudador. Analistas (Sonnet), director (Opus), publicador y ordenador siguen **desactivados** hasta que ella diga. Para encender todo: `bot\windows\reanudar_bot.ps1`.
- 2026-12-03 20:30 — A pedido de la usuaria: 2.º descargador de licitaciones (perfil «Bot licitaciones 2», `bases.descargadores.licitaciones: 2`; tarea creada copiando la del agente 1, sin reinstalar) y **1 analista Sonnet** encendido. Director, publicador, ordenador y analistas 2–3 siguen desactivados.
- 2026-12-03 20:35 — Pausas propias por equipo (`bases.pausas.<equipo>`, función `pausa_de`). Licitaciones: [1, 6] entre adjuntos y [10, 30] entre licitaciones; Compras Ágiles sigue con [1, 10] / [20, 60]. Si vuelve el 403 seguido, borrar el bloque `pausas`. La usuaria pidió aviso cuando termine Compras Ágiles para pasar ese apoyo a licitaciones.
- 2026-12-03 20:32 — `bloqueo_detiene_solo_equipo: ["compras_agiles"]`: un bloqueo repetido de Compras Ágiles crea `DETENER_compras_agiles` y solo para ese equipo; sus bloqueos no suman para licitaciones. El reanudador también quita los `DETENER_<equipo>` de bloqueo. Captcha sigue deteniendo todo. Descargadores reiniciados.
- 2026-12-03 20:40 — Analista Sonnet pausado de nuevo por la usuaria (tokens). Había **dos** procesos de analista corriendo a la vez (por eso iba tan rápido y gastaba el doble). Pendiente decidir el ahorro: filtro por rubro en Python, Haiku para Compras Ágiles, menos texto por análisis.
- 2026-12-03 21:05 — Compras Ágiles acelerado a pedido de la usuaria: pausas [1, 6] / [10, 30]; nuevo estado `no_disponible` (ficha vacía tras recargar, sin error → se salta 12 h, no cuenta como bloqueo). Antes, esas fichas vacías detenían al equipo 30 min cada vez. Cuando termine Compras Ágiles, su perfil pasa a licitaciones (avisar a la usuaria).
- 2026-12-03 21:20 — **Analista jr** (pedido de la usuaria): Haiku analiza las Compras Ágiles (`bases.analista_jr`, orden `analizar --jr`, tarea `analista-jr`, corre sin parar). Mientras esté activo, los analistas Sonnet solo hacen licitaciones (`perfil_analista`). `publicados.json` anota el modelo de cada análisis. Sonnet sigue pausado.
- 2026-12-03 21:35 — Corrección: los «dos procesos de analista» de las 20:40 **no** eran dos analistas: en Windows, `.venv\Scripts\python.exe` es un lanzador que abre el Python real como hijo (mismo comando). Cada trabajador se ve como 2 python.exe; no hubo gasto doble. El primer análisis del jr falló por formato: `extraer_analisis` ahora acepta texto antes del título o bloque sin cerrar, y guarda la respuesta fallida en `analisis/_fallidos/`.
- 2026-12-03 21:55 — Resumen completo de la sesión en `.claude/sesiones/2026-12-02_03-bot-bases.md`. Borrado el latido viejo de analista-1 (el vigilante lo «reiniciaba» cada 5 min estando pausado).
- 2026-12-03 21:57 — **Bot pausado por completo** a pedido de la usuaria (`reanudar_bot.ps1 -Pausar`): 13 tareas desactivadas, sin procesos, DETENER puesto. Al retomar: el script reanuda TODO (incluye Sonnet y director); para solo Haiku, activar a mano descargadores, analista-jr, elector, vigilante y reanudador.
- 2026-12-03 22:03 — **Reanudados solo los Haiku** (pedido de la usuaria): `reanudar_bot.ps1` y luego desactivadas a mano `analista-1` (Sonnet), `director`, `publicador` y `ordenador` (latido de analista-1 borrado). Corren: descargadores licitaciones-1 y -2, compras_agiles-1, analista-jr, más elector, vigilante y reanudador. Al partir, el CLI respondió «5-hour limit · resets 11:10pm»: los trabajadores esperan y reintentan cada 30 min solos.
- 2026-12-03 22:10 — A pedido de la usuaria corren **3 descargadores + analista jr (Haiku) + 1 Sonnet** (`analista-1`, solo licitaciones). Director, publicador y ordenador siguen desactivados. El CLI sigue en la cuenta Team (límite de 5 h hasta las 23:10); los trabajadores reintentan solos.
- 2026-12-03 22:15 — **CLI en otra cuenta** (la usuaria hizo `claude auth login`: plan Pro personal; la cuenta Team quedó sin uso hasta las 23:10). Los trabajadores tomaron la cuenta nueva al reiniciarlos. **El Chrome «Bot licitaciones 2» (e3abed7a…) no aparece conectado con la cuenta nueva**: hay que entrar a la extensión Claude de ese perfil con la misma cuenta (los perfiles 83aa0e37 y ce96972b sí se ven).
- 2026-12-03 22:20 — **Director al final, correcciones con Sonnet, reintentos al reinicio y avance en GitHub** (pedido de la usuaria):
  - Director: entra solo cuando no quedan descargas (salvo 5) ni análisis o correcciones pendientes (`director_espera_todo`); revisa de a 10 hasta terminar (`director_max_tandas` 30). Tarea cada 1 h (solo Python si no está listo).
  - Lo devuelto lo corrige **Sonnet** primero, también las Compras Ágiles (`devueltos_a_sonnet`); el jr no toma devueltos. Cuando Sonnet entrega, el director vuelve a entrar.
  - Límite de Claude: se reintenta a la hora del aviso («resets 11:10pm») o en el patrón de la usuaria (`reinicio_creditos`: cada 5 h desde el viernes 04-12 3:00 → 3, 8, 13, 18, 23 h) + 3 min; sin datos, cada 60 min. El director anota su espera en `director_espera.json`.
  - Publicador activo cada 1 h: sube los aprobados y el avance `informes/bases/ESTADO.md` (sin la sección de errores, con revisión de datos sensibles) a la rama `bot/informes-bases`. Primera subida: 55ccc512. Lo hace Python (no Haiku): no gasta créditos y nunca usa `--force`.
  - Ordenador sigue desactivado. 61 pruebas del bot (638 en total) OK.
- 2026-12-03 22:20 — **Trabajadores duplicados (22:13–22:19):** `reanudar_bot.ps1` cerraba solo los Python, y `trabajador.ps1` (bucle -SinParar) los relanzaba al minuto junto con los de las tareas nuevas: cada trabajador corrió 2 veces, las descargas se mezclaron (archivos de más en unas, «no llegó ningún archivo» en otras) y Sonnet gastó el doble. Corregido: el script cierra primero los lanzadores `trabajador.ps1`. Reinicio limpio a las 22:19 (5 lanzadores, 1 por trabajador). Las 6 descargas de esa ventana (1057049-572-COT26, 1079486-235-COT26, 1082957-40-LE26, 1604-7-CO26, 377-419-COT26, 4284-201-E226) se apartaron a `RadarBases\_descartadas\20261203-mezcladas` y vuelven a la cola. El Chrome «Bot licitaciones 2» ya se conectó con la cuenta nueva.
- 2026-12-03 22:35 — Apoyo entre equipos (`bases.apoyo`, `descargar_una(..., perfil=)`): un descargador sin trabajo baja del otro equipo con su Chrome y carpeta (a `<equipo>/agente9`). **Queda apagado** (`apoyo: {}`): la usuaria prefiere no tocar al de Compras Ágiles y crear un perfil «Bot licitaciones 3». Para sumarlo: `descargadores.licitaciones: 3`, su deviceId en `navegadores.licitaciones[2]` y su carpeta (`~/OneDrive/Desktop/RadarBases/licitaciones/agente4/_descargas`) en `carpetas_descargas.licitaciones[2]`; luego `reanudar_bot.ps1`.
- 2026-12-03 22:50 — **3.er descargador de licitaciones**: perfil «Bot licitaciones 3» (Chrome Profile 6, deviceId 7dd5ead4…, cuenta nueva), carpeta `licitaciones\agente4\_descargas` (al principio la usuaria la dejó en agente3, la misma de «Bot licitaciones 2»: siempre comprobar en `Preferences` → `download.default_directory` que cada perfil tenga la suya). Perfiles: Profile 2 = Bot compras 1 (agente1), 3 = Bot licitaciones 1 (agente2), 4 = Bot licitaciones 2 (agente3), 6 = Bot licitaciones 3 (agente4). Ahora 3 + 1 descargadores, analista jr y 1 Sonnet; reinicio limpio con `reanudar_bot.ps1`.
- 2026-12-04 noche→mañana — La cuenta Pro también llegó al límite (22:33 → retomó 03:03; 08:35 → retomó 13:03). En la noche: licitaciones bajadas 125 → 239, analizadas 106 → 181.
- 2026-12-04 13:00 — **Cada bot se desactiva solo al terminar** (`desactivar_al_terminar`, `src/radar/bases/cierre.py`, `terminados.json`): descargadores tras 2 vueltas con la cola vacía; analista jr cuando sus equipos están bajados y analizados; director cuando no queda nada por revisar ni corregir; Sonnet después del director; al final el publicador sube lo último y apaga elector, vigilante, reanudador y a sí mismo. `pendientes_descarga` ya no cuenta las saltadas. `reanudar_bot.ps1` borra `terminados.json` (vuelven todos).
- 2026-12-04 13:00 — **Prioridad a las descargas** (usuaria): `analistas_libres_desde: null`; analistas (Haiku jr y Sonnet) y director esperan hasta que queden ≤ 5 por bajar. Ojo: un `\r` en un comentario de config.yaml lo dejó ilegible unos minutos (corregido antes de reiniciar). 66 pruebas del bot, 643 en total.

- 04-12 13:57 — Apoyo entre descargadores en ambos sentidos (`bases.apoyo: {licitaciones: compras_agiles, compras_agiles: licitaciones}`): el equipo que vacía su cola baja del otro con su propio Chrome (quedan en `<equipo>/agente9`). Un descargador solo se apaga cuando ambas colas están vacías; si el equipo apoyado está en pausa por bloqueo (DETENER_<equipo>) no cuenta como cola vacía. Analistas y director siguen esperando que ambas descargas terminen (≤5 pendientes). Bot reiniciado; ordenador desactivado a mano. Nota: `test_script_genera_excel_informes_correos_y_log` falla también sin este cambio (no es del bot).
- 04-12 15:58–18:15 — Los 4 descargadores terminaron a las 15:58 (apoyo y apagado funcionaron). Los analistas habían quedado sin créditos a las 15:55 (reintento 18:03). A las 16:28 el elector listó 39 licitaciones nuevas; con los descargadores ya apagados, los analistas quedaron esperando para siempre. Arreglo: `espera_por_descargas` devuelve None si todos los descargadores terminaron (lo que llegue después espera al próximo `reanudar_bot.ps1`). Bot reiniciado a las 18:15 para bajar esas 39. 68 pruebas del bot.
- 04-12 18:20 — Usuaria: el analista jr (Haiku, Compras Ágiles) parte ya, sin esperar descargas (`analista_jr.sin_espera: true`). Sonnet y el director siguen esperando. Reiniciado solo el jr.
- 04-12 18:35 — **Panel local** `RadarBases\PANEL.html` (`src/radar/bases/panel.py`): lo escribe `escribir_estado` junto con ESTADO.md, sin Claude; se recarga cada minuto (conteos, barras, gráfico 24 h de descargas/análisis, bots, avisos). Usuaria: Sonnet también analiza ya (`analistas_esperan_descargas: false`); el director sigue esperando (`director_espera_todo`). Sonnet arrancado a mano sin el retraso de 16 min de su tarea (el próximo `reanudar_bot.ps1` vuelve a la tarea normal). Arreglo: un análisis que falla 2 veces (p. ej. bases vacías) se deja para revisar a mano (`analisis/_fallos.json`); el jr repetía 2335-607-COT26 cada minuto. 70 pruebas del bot.
- 04-12 19:00 — **Auditoría de tokens** (usuaria: «audita y optimiza descargadores y analistas»). Medición en transcritos (`~/.claude/projects/...MercadoPublico/*.jsonl`, `message.usage`): descarga de licitación mediana 23 turnos y ~1,05 M tokens leídos de caché; Compra Ágil 14 turnos y ~600 mil; el contexto fijo de cada turno era ~31 mil (prompt de Claude Code con todas sus herramientas + CLAUDE.md del repo; algunos descargadores hasta leían AVANCES.md). Cambios:
  - `claude_cli.ejecutar` siempre liviano: `--tools` solo con las propias pedidas, `--strict-mcp-config`, `--disable-slash-commands`, cwd `~/.radar_cli` (vacía). Contexto fijo ~16 mil; Chrome sin turno de ToolSearch.
  - Descargadores: `select_browser` directo, `tabs_context_mcp` (sin tabs_create), `browser_batch`, y un solo JS que programa todos los clics con pausas al azar (javascript_exec **no espera promesas**: devuelve `{}`; por eso se programan con setTimeout y se espera con `wait` de 10 s en lote leyendo `window.__r`). Probado en vivo: licitación de 13 anexos 6 turnos, ~96 mil tokens, 64 s, 13/13; Compra Ágil 6 turnos, ~113 mil tokens, 24 s.
  - Analistas: secciones de texto.txt ordenadas por importancia (`extractor.ordenar_secciones`: ficha → bases/EETT/itemizado → resto → trámite; formularios recortados): antes «ACTA…/ANEXO…» iban antes que «BASES…» y en textos >120k las bases se cortaban (7 → 2 de 97). Escaneados de trámite (certificados, CDP, decretos) aparte con «no los leas salvo que falte un dato». Prompt reordenado: lo fijo primero (empresa, reglas, ejemplo) para reutilizar caché; lo variable al final.
  - Hallazgo: muchas «fichas vacías» de Compras Ágiles siguen abiertas (cierre 07-12); la página carga pero no dibuja datos (problema del sitio, no del bot). Pendiente: OCR (ocrmypdf/tesseract no instalados; 306 de 678 carpetas tienen PDF escaneados que el analista lee como imagen, ~1.500 tokens por página).
- 04-12 19:15 — Revisión y arreglos (usuaria: «corrige las 3»):
  - **Saltadas no apagan al descargador** (`proxima_saltada`): si la cola está vacía pero quedan saltadas en el listado (fichas vacías, bloqueos aislados), el descargador espera a que venzan (máx. 30 min por vuelta) en vez de desactivarse. Había 133 Compras Ágiles saltadas hasta ~01:00 con su descargador ya apagado. Reactivado `descargador-compras_agiles-1` (y quitado de `terminados.json`).
  - **Sin adjuntos ni ficha = no disponible** (2335-607-COT26 llegó con texto vacío y el jr falló 5 veces): el descargador la salta 12 h; el analista no llama a Claude con texto vacío y devuelve la carpeta vacía a la cola de descarga.
  - **OCR**: el cambio sin subir de otra sesión tenía caracteres de control en vez de `\t`, `\f`, `\n` y `\b` (las barras invertidas se pierden en heredocs de Bash: editar con Edit o con `chr(92)`). Corregido; falta Pillow (agregado a requirements); Tesseract escribe a archivo (por stdout en Windows rompía los acentos). Probado: 2 s por página, acentos bien.
  - **Analistas no estaban corriendo**: las tareas habían terminado a las 18:30 (código «detenida»); el aviso «reintenta a las 23:13» no se iba a cumplir. Arrancados de nuevo (esperan el límite sin gastar).
  - `leer_json` tolera BOM (PowerShell 5.1 escribe JSON con BOM). 651 pruebas OK.
- 04-12 19:35 — **Optimización de analistas** (usuaria: «continúa con la optimización de los analistas»). Medido con el CLI liviano: Sonnet ~79 mil tokens de entrada y ~8 mil de salida por análisis; Haiku jr ~25 mil y ~10 mil.
  - **OCR de pendientes** (`bot_bases.py ocr`, `ocr_pendientes`): rehace texto.txt de las carpetas sin analizar con PDF escaneados (139 de 306) para que el analista reciba texto y no imágenes (~1.500 tokens por página como imagen). Toma la carpeta como «analizando» mientras la procesa.
  - **Tope por importancia**: `max_caracteres_analisis` 120000 → 60000, pero ficha + bases/EETT/itemizado entran completas hasta `max_caracteres_bases` (120000) (`extractor.fin_prioritarias`). Lo cortado son anexos y trámite. En las 179 licitaciones pendientes: −15 % de texto (~440 mil tokens) sin perder bases (con 60000 parejo, 17 perdían bases o EETT).
  - Analistas reiniciados con lo nuevo; ambos corren en paralelo (Sonnet: licitaciones; Haiku jr: Compras Ágiles) y esperan el límite de Claude (23:13). 653 pruebas OK.
- 04-12 19:50 — **Director en tres capas** (usuaria: la revisión de Opus no debería ser tan cara; antes Opus leía cada `texto.txt` con Read, turno a turno, para 365 análisis):
  1. Python (`director.revisar_auto` / `revisar_formato`): título, «## Semáforo» con color, secciones (qué se compra, plazos, garantías, pago) y datos sensibles. Lo que falla se devuelve sin Claude (a la 2.ª vez pasa igual a Sonnet con el aviso, por si es falso positivo).
  2. Sonnet «revisor» (`bot/agentes/revisor.md`, `modelos.revisor`), sin herramientas: 10 análisis en un solo mensaje; aprueba, devuelve o marca `oportunidad` (en publicados.json).
  3. Opus (`bot/agentes/director.md`), solo oportunidades, de a `director_opus_por_tanda` (5): verifica lo decisivo con Grep/Read acotado en su `texto.txt`; escribe DIRECTOR.md con las mejores.
  Situación: 365 por revisar = 0 verdes, 270 amarillos, 94 rojos. 655 pruebas OK.
- 04-12 20:00 — Análisis con los créditos de la sesión de Claude Code (usuaria: «actívalos, ocupa tus créditos»; el CLI del bot está sin límite hasta las 23:10): `scripts/analisis_sesion.py` toma N carpetas, escribe el prompt del analista en un archivo y espera la respuesta que escribe un subagente (Sonnet para licitaciones, Haiku para Compras Ágiles); guarda igual que el bot (analista «analista-sesion»). Los analistas del bot siguen programados para las 23:13.
- 04-12 23:55 — Usuaria: otro Sonnet para licitaciones (`analistas: 2`). Tarea `analista-2` creada copiando analista-1 (retraso 18) y arrancada a mano sin retraso. También se reactivaron los 3 descargadores de licitaciones (16 licitaciones nuevas a las 23:42). La revisión sigue esperando que termine todo (usuaria).
- 05-12 00:00–10:00 — Créditos agotados 00:07 → 04:43 (3 analistas + 4 descargadores duran ~1 h). El PC se reinició a las 05:13: se cortó `reextraer` y los perfiles de Chrome de los bots no quedaron abiertos («navegador no conectado»); se abrieron con `chrome.exe --profile-directory="Profile 2|3|4|6"` (nunca Default). **Extractor nuevo** (`d259ec68`): .doc/.rtf/.odt y .xls/.ods con el Word/Excel instalados (`radar.bases.office`, pywin32, proceso aparte con tiempo límite), zip (un nivel), imágenes con OCR, reintento de PDF (199 «No se pudo leer: RuntimeError» eran pasajeros: OneDrive), `openpyxl` cerrado siempre. `bot_bases.py reextraer`: relee carpetas con anexos no leídos; las ya analizadas que mejoran se apartan a `analisis/_reemplazados` y salen de publicados.json para reanalizarse (103 carpetas, 63 analizadas). Usuaria (09:55): descargadores al día; el jr sigue con Compras Ágiles sin esperar; los Sonnet esperan solo las descargas de **licitaciones** (`espera_por_descargas(..., equipos=)`, `analistas_esperan_descargas: true`). 79 pruebas del bot.
