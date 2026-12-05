# Bot de bases: cómo se instala y se opera

Etapa 1 (descargar y analizar) construida según `bot/PROMPT_CONSTRUCCION.md`. La cotización (etapa 2) no está.

## Piezas

| Pieza | Quién | Cuándo | Código |
|---|---|---|---|
| Elector: arma `listado_licitaciones.json` y `listado_compras_agiles.json` (de la más nueva a la más antigua) | Python | cada 30 min | `src/radar/bases/elector.py` |
| Descargadores (equipos de licitaciones y de Compras Ágiles, máx. 3 + 3) | **Python + Chrome con Playwright, sin IA** (`motor_descarga: "navegador"`, desde el 05-12). Antes: Claude Haiku en Chrome (`"claude"`) | sin parar | `navegador.py`, `trabajadores.py` (y `bot/agentes/descargador_*.md` si se vuelve a Haiku) |
| Extractor: `texto.txt` (pdftotext, Word, Excel, OCR opcional, sin repetidos) | Python | al terminar cada descarga | `extractor.py` |
| Analistas | Python + Claude Sonnet (sin Chrome) | sin parar, parten 15–20 min después | `trabajadores.py`, `bot/agentes/analista.md` |
| Director: aprueba o devuelve análisis, escribe `DIRECTOR.md`. Entra solo cuando todo está bajado y analizado (`director_espera_todo`) y revisa de a 10 hasta terminar; lo devuelto lo corrige Sonnet (`devueltos_a_sonnet`) | Claude Opus, solo lectura | revisa cada 1 h si ya puede entrar | `director.py`, `bot/agentes/director.md` |
| Publicador: único que sube a GitHub, revisa datos sensibles; sube también el avance (`informes/bases/ESTADO.md`, sin la sección de errores) | Python | cada 1 h | `publicador.py` |
| Ordenador: cerradas → postuladas / ganadas / perdidas / vencidas | Python (+ API para adjudicación) | diario 6:30 | `ordenador.py` |
| Vigilante: reinicia al que no avanza en 15 min | Python | cada 5 min | `vigilante.py` |

Python lleva toda la cuenta (toma atómica, carpetas, marcas `listo`, registro, `ESTADO.md`). Claude solo navega
(descargador) o lee y escribe (analista, director). Todo se comunica por `RadarBases\` (ver `carpetas.py`).
Punto de entrada: `python scripts/bot_bases.py <orden>` (ver el docstring del script).

## Descargas sin IA (05-12-2026)

Los descargadores Haiku gastaban casi todo el crédito: cada licitación era una sesión de Claude Code con ~16 mil
tokens fijos por turno y 5 o más turnos, solo para hacer clics que ya estaban escritos en JavaScript. Al llegar al
límite quedaban dormidos hasta el reinicio, con la cola a medias. Ahora Python hace esos mismos pasos con
Playwright (`src/radar/bases/navegador.py`) y **no gasta créditos**: los créditos quedan para los analistas.

- Mismas reglas: «Ver» fila por fila, pausas al azar, nunca se toca un captcha; si aparece uno visible se crea
  `DETENER`; un 403 / 429 / 503 es «bloqueo». No se ocultan las marcas de automatización del navegador.
- Abre **su propio Chrome** con un perfil por descargador en `~/.radar_bot/chrome/<equipo>-<n>` (no usa los
  perfiles de Claude en Chrome ni el Chrome personal, y no necesita la extensión). Los archivos los guarda Python
  directo en la carpeta del agente: ya no importan la carpeta de descargas del perfil ni el permiso de «descargar
  varios archivos».
- La ficha de la Compra Ágil se guarda tal cual la muestra la página (sin correos, teléfonos ni RUT), en vez del
  resumen que escribía Haiku. El analista la lee igual.
- Instalar (una vez): `.venv\Scripts\python.exe -m pip install -r requirements.txt` (agrega `playwright`). Usa el
  Chrome instalado (`navegador_canal: "chrome"`): no hace falta `playwright install`.
- Probar una antes de dejarlo solo: `.venv\Scripts\python.exe scripts\bot_bases.py descargar --equipo licitaciones --agente 1 --una`
  (y lo mismo con `--equipo compras_agiles`). Se abre una ventana de Chrome, baja y se cierra.
- Si en el sitio real algo no calza (o Mercado Público pide captcha a este navegador y no al de la extensión):
  `motor_descarga: "claude"` en `config.yaml` vuelve a los Haiku sin tocar nada más.

## Analistas: menos créditos (05-12-2026)

Cada análisis es una llamada a `claude -p`, con unos 16 mil tokens fijos del CLI, más la ficha de la empresa, el
ejemplo de 8 mil caracteres y las instrucciones. En una Compra Ágil, la compra misma es la parte más chica del
mensaje. Por eso hay dos cambios:

- **Prefiltro sin Claude** (`bases.prefiltro`, `src/radar/bases/prefiltro.py`): con los datos del radar (producto
  regulado, monto, plazo de entrega frente a la región, regiones excluidas) se descarta lo que no se puede ganar,
  antes de llamar a Claude. Queda un análisis corto «🔴 Descartada sin leer las bases» y el estado `descartada`: el
  director no lo revisa y no se publica. Para volver a analizar una, se borra su `.md` y su línea en
  `publicados.json`. Por defecto solo está activa la regla de productos regulados; los umbrales de monto y plazo
  los decide la usuaria.
- **Compras Ágiles en lote** (`bases.analisis_en_lote`): el jr junta hasta 5 Compras Ágiles cortas (≤ 12 mil
  caracteres cada una, ≤ 40 mil en total, sin escaneados ni nota del director) en una sola llamada, con un formato
  corto propio (`bot/agentes/analista_lote.md`, sin el ejemplo de licitación). La que no vuelve en la respuesta
  queda libre y se analiza sola. `tamano: 1` apaga los lotes.

## Instalar (lo haces tú, una vez)

1. **CLI de Claude** con su propio instalador (el de la app de escritorio cambia de ruta en cada versión):
   `irm https://claude.ai/install.ps1 | iex`. Cierra y abre PowerShell y revisa `claude --version`.
   Inicia sesión (`claude`, luego `/login`) con la cuenta que va a pagar el bot.
2. **Dependencias de Python** en el `.venv` del repositorio: `.venv\Scripts\python.exe -m pip install -r requirements.txt`.
3. **Opcional, OCR:** `winget install --id UB-Mannheim.TesseractOCR` y `pip install ocrmypdf` (sin esto, los
   PDF escaneados quedan anotados en el análisis como «no leídos»).
4. **Repositorio de publicación** (para que el publicador no choque con tu trabajo): un clon o worktree en
   `bases.repo_publicacion` (por defecto `~\Proyectos\Radar-bot`) con la rama `feature/bot-bases`.
5. **Perfiles de Chrome:** uno por descargador, cada uno con la extensión Claude en Chrome conectada y su
   carpeta de descargas apuntando a la que muestra `python scripts/bot_bases.py crear`. Pon el nombre de cada
   navegador en `config.yaml` → `bases.navegadores` (su deviceId: con varios computadores en la misma cuenta, la
   extensión muestra también los de otros equipos). No uses tu Chrome personal.
   En cada perfil, **permite las descargas automáticas** de Mercado Público: `chrome://settings/content/automaticDownloads`
   → «Se permite descargar varios archivos automáticamente» → **Agregar** `[*.]mercadopublico.cl`. Sin eso Chrome
   pregunta en cada licitación y solo baja el primer anexo.
6. **El PC:** enchufado, «Suspender: nunca», sesión de Windows abierta.

## Primera prueba (antes de dejarlo solo)

```powershell
.venv\Scripts\python.exe scripts\bot_bases.py elegir
.venv\Scripts\python.exe scripts\bot_bases.py descargar --equipo licitaciones --agente 1 --una
.venv\Scripts\python.exe scripts\bot_bases.py analizar --agente 1 --una
.venv\Scripts\python.exe scripts\bot_bases.py estado
```

Revisa la carpeta bajada, su `texto.txt` y el análisis en `RadarBases\analisis\`. Repite con una Compra Ágil
(`--equipo compras_agiles`). Si todo está bien: `powershell -ExecutionPolicy Bypass -File bot\windows\instalar_tareas.ps1`
crea las tareas (1 + 1 descargadores y 1 analista, según `config.yaml`). Déjalo unas horas, mira `registro.log`
y recién entonces sube de a uno hasta 3 + 3 + 2 (cambia `bases.descargadores` / `bases.analistas` y vuelve a
correr el instalador).

## Operar

- **Lo primero al volver:** `RadarBases\ESTADO.md` y `RadarBases\DIRECTOR.md`.
- **Detener todo ya:** crea el archivo `RadarBases\DETENER` (con el motivo adentro). Los descargadores paran
  solos al ver un captcha o un bloqueo y lo crean ellos. Para seguir: revisa y borra el archivo. Si el motivo es
  un **bloqueo** (403, sitio saturado), la tarea `reanudador` lo quita sola cada 30 min (desde
  `bases.reanudar_bloqueos_desde`); un **captcha** espera siempre a que lo revises.
- **Pausar y reanudar todo:** `powershell -ExecutionPolicy Bypass -File bot\windows\reanudar_bot.ps1 -Pausar`
  (desactiva las tareas, cierra los procesos y deja DETENER) y sin `-Pausar` para retomar.
- **Quitar las tareas:** `powershell -ExecutionPolicy Bypass -File bot\windows\instalar_tareas.ps1 -Quitar`.
- **Ganadas / perdidas:** el ordenador las distingue si pones `BASES_RUT_EMPRESA=...` en `.env` (nunca en el
  repositorio). Sin eso, quedan en `postuladas\` y se anota. Las Compras Ágiles se revisan a mano.
- **OneDrive:** la carpeta está en el escritorio sincronizado. Si da problemas (archivos bloqueados, espacio),
  pausa la sincronización de `RadarBases` o mueve la carpeta y cambia `bases.carpeta`.

## Sin verificar (revisar en la primera prueba)

- Que `claude -p --chrome` lance Claude en Chrome desde el Programador de tareas (sesión interactiva).
- Que con varios navegadores conectados, el descargador use el suyo (`select_browser`).
- Que la API v1 traiga `Items.Listado[].Adjudicacion.RutProveedor` en las adjudicadas (ordenador).

## Límite de uso de Claude

Con el límite del plan, cada trabajador (y el director) duerme hasta el reinicio: la hora que trae el aviso del CLI
(«resets 11:10pm») o, si no la trae, el siguiente reinicio de `bases.reinicio_creditos` (cada 5 h desde el viernes
04-12 a las 3:00: 3, 8, 13, 18, 23 h), más `margen_reinicio_min`. Sin ninguna de las dos, cada `espera_sin_creditos_min` (60).
