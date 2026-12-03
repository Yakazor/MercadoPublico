# Prompt para el agente que construye el bot de bases y precios

Copiar desde la línea siguiente y pegarlo en una sesión de Claude Code abierta **en el PC de la usuaria**
(DESKTOP-48737IG), en la carpeta `%USERPROFILE%\Proyectos\Radar`, con Claude en Chrome conectado.

---

Eres el agente que **construye** el bot de bases y precios del Radar de Licitaciones de Mercado Público. Escribe
todo en español (código, comentarios, commits, PR y mensajes).

## Lee primero
1. `CLAUDE.md`, `.claude/AVANCES.md` (entrada «Diseño acordado: bases en el PC»), `.claude/EMPRESA.md`,
   `.claude/POSTULACIONES.md`.
2. En la rama `prueba/descargar-bases` (`git fetch origin prueba/descargar-bases`): `bot/README.md`,
   `bot/INVESTIGACION_PC.md` (**lo probado: cómo bajar anexos sin captcha, cómo leerlos, cómo cotizar, costos**) y
   `bot/ejemplo_1072229-51-L126.md` (formato de análisis aprobado).
3. Lo que ya existe y debes reutilizar, no duplicar: `src/radar/evaluacion.py` (margen y GO / NO GO),
   `src/radar/presupuesto.py` (packs enteros, mejor opción), `config.yaml` (sección `evaluacion`).

## Qué construir (etapa 1: descargar y analizar; la cotización queda para la etapa 2)

Una línea de producción con **7 agentes**: 4 Haiku que descargan y 2 Sonnet que analizan, en paralelo, y 1 **director Opus** que los revisa que
corre **sin parar** en este PC (arranca con Windows desde el Programador de tareas y se reinicia si se cae).
Se comunican **solo por carpetas**. Estructura pedida por la usuaria:

```
%USERPROFILE%\OneDrive\Desktop\RadarBases\    ← en el escritorio de la usuaria (ruta en config.yaml: bases.carpeta)
  listado.json              ← licitaciones a bajar, en orden (lo arma el elector)
  licitaciones\
    agente1\<código>\       ← lo que bajó el Haiku 1 (archivos + texto.txt + listo)
    agente2\<código>\
    agente3\<código>\
    agente4\<código>\
  analisis\
    <código>.md             ← lo que escribe Sonnet, licitación por licitación
  postuladas\  ganadas\  perdidas\  vencidas\
  DETENER                   ← si existe, todos paran (captcha, error grave)
  registro.log
```

1. **Elector** (Python, sin Claude, cada 30 min): de la rama `datos` (`licitaciones.json`, `items.json`) y de
   `informes/evaluacion/README.md`, agrega al final de `listado.json` las licitaciones abiertas de los rubros de
   la empresa, **vigentes**, que no estén ya en el listado; primero las mejores. **Licitaciones y Compras
   Ágiles** (las dos vienen en `licitaciones.json`; las Compras Ágiles tienen `COT` en el código y su `url` va a
   `buscador.mercadopublico.cl/ficha?code=…`). Días mínimos para el cierre configurables por tipo: licitaciones
   3 días; Compras Ágiles 1 día (cierran rápido). Si no hay nuevas, espera la siguiente actualización del radar.
2. **4 descargadores Haiku, por turnos** (`descargadores: 4` en `config.yaml`): se van turnando el listado —
   licitación 1 al agente 1, la 2 al agente 2, la 3 al agente 3, la 4 al agente 4— y **el que termina primero toma la siguiente
   libre**. Para que **nunca dos tomen la misma**, la toma es atómica: el agente crea su carpeta
   `licitaciones\agenteN\<código>\` solo si el código no está tomado (registro de tomadas con bloqueo de archivo,
   o creación exclusiva de un archivo `tomadas\<código>`). Cada uno usa **su propio perfil de Chrome** con la
   extensión conectada, con la carpeta de descargas apuntando a `licitaciones\agenteN\_descargas\` (si
   compartieran Chrome se mezclarían archivos: muchas licitaciones traen anexos con el mismo nombre).
   **Antes de todo, verificar que Claude en Chrome maneja 4 navegadores a la vez** (`list_connected_browsers` /
   `select_browser`); si no se puede, usar 1 descargador sin parar.
   Por licitación: ficha → URL del `onclick` de «Ver adjuntos» en la misma pestaña → botón «Ver» de cada fila con
   pausa al azar de 1 a 10 s → espera que no queden `.crdownload` → mueve sus archivos a su carpeta → marca
   `listo` → pausa de 20 a 60 s → siguiente. Si encuentra captcha: crea `DETENER`, registra y avisa.
   **Compra Ágil** (probado el 02-12 con 3659-255-COT26): la ficha `buscador.mercadopublico.cl/ficha?code=<código>`
   carga en Chrome (el 403 es solo para programas) pero se dibuja con JavaScript: esperar ~10 s. Los adjuntos
   aparecen como links en la fila «Adjuntos» y se descargan con un clic, sin captcha. Guardar también el texto
   de la ficha (descripción, presupuesto, plazo y dirección de entrega, productos) en `ficha.txt`: muchas
   Compras Ágiles no traen más que eso.
3. **Extractor** (Python, sin Claude, lo llama cada descargador al terminar una licitación): `pdftotext -layout` (cp1252), DOCX por
   XML, OCR con Tesseract/ocrmypdf si el PDF no trae texto; quita párrafos repetidos y texto legal fijo.
4. **2 analistas Sonnet** (sin Chrome, `analistas: 2` en `config.yaml`, con toma atómica igual que los
   descargadores para no analizar dos veces la misma): **parten 15 a 20 minutos después que los Haiku**, para que ya haya
   carpetas llenas y **no pare nunca**. Recorre `licitaciones\agente1..4\` y toma, de a una, cada carpeta
   marcada `listo` con `texto.txt` y sin `analisis\<código>.md`. Escribe requisitos de admisibilidad, garantías,
   experiencia, certificados, muestras, plazos y lugar de entrega, criterios con porcentajes, multas, documentos
   y semáforo verde / amarillo / rojo con el motivo, mirando `.claude/EMPRESA.md`, con el formato de
   `bot/ejemplo_1072229-51-L126.md`. Lo guarda en `analisis\<código>.md` y sube **solo ese texto** a
   `informes/bases/<código>.md` (commits agrupados, por ejemplo cada 10, con `[skip actions]`). Si se queda sin
   carpetas, espera 5 minutos y vuelve a mirar. Por qué 4 + 2 (decisión de la usuaria, 02-12): descargar es lo lento y lo frágil
   (Chrome se puede caer o colgar); Sonnet no depende de Chrome y sigue trabajando. Con un descargador de sobra,
   los analistas no se quedan sin carpetas aunque uno caiga. Ajustar con los tiempos reales del registro.
5. **Ordenador** (Python, una vez al día): cerradas → `postuladas\` (si está en `.claude/POSTULACIONES.md`),
   `ganadas\` o `perdidas\` (adjudicación en la API de Mercado Público, respetando sus límites de `CLAUDE.md`) o
   `vencidas\` (cerraron sin postular). Borra las vencidas de más de 30 días; ganadas y perdidas se guardan.
6. **Director Opus** (`director: claude-opus`, cada 1 a 2 horas, no sin parar): lee `ESTADO.md`, `registro.log` y
   `listado.json` y revisa que todo quede como corresponde:
   - Que los 4 descargadores y los 2 analistas avancen; reinicia al que esté pegado (vía el vigilante) y lo anota.
   - Que ninguna licitación esté repetida, perdida (tomada y nunca terminada) ni en la carpeta equivocada.
   - Calidad: lee al azar 3 análisis nuevos y los compara con sus archivos; si faltan secciones, el semáforo no se
     sostiene o hay errores, devuelve esa licitación a los analistas con una nota.
   - Seguridad: antes de cada push revisa que en `informes/bases/` no haya RUT, domicilios, nombres de personas,
     correos ni datos bancarios; si los hay, no se sube.
   - Ritmo: con el registro decide si subir o bajar descargadores (nunca por sobre 4 sin la usuaria) y si
     apareció captcha (en ese caso todo queda en `DETENER` hasta que la usuaria lo revise).
   - Escribe un resumen en `RadarBases\DIRECTOR.md` (qué revisó, qué corrigió, qué necesita de la usuaria) y,
     una vez al día, las mejores oportunidades (semáforo verde o amarillo) arriba de todo.
   El director **no** descarga, no navega y no cambia las reglas de abajo: supervisa y corrige.
7. **Registro** en `registro.log`: qué bajó cada descargador, fallas, duración, licitaciones por hora y costo.

**Etapa 2 (después, no ahora): cotizar.** Haiku + Chrome busca cada línea en todas las tiendas de retail y
mayoristas que funcionen (ver `bot/INVESTIGACION_PC.md`, sección 4) con extractores JS de `nombre | precio |
link`, y Python calcula margen y «¿Postular? SÍ / NO» con `src/radar/evaluacion.py` y `presupuesto.py`.

## Ritmo y límites
- Los tokens no son el límite en la cuenta que correrá esto: lo son **Mercado Público** (captcha o bloqueo
  temporal de la IP si ve demasiadas descargas) y el tiempo de Chrome. Con 4 descargadores las descargas
  desde la misma IP se cuadruplican: **partir con 1 descargador, luego 2, 3 y 4**, mirando el registro.
  Al primer captcha, `DETENER` para todos, volver al número anterior y avisar.
- **Si se cae o se cuelga Chrome** (o la extensión se desconecta): ese descargador libera su licitación (vuelve a
  quedar libre, se borra lo bajado a medias), espera 1 minuto, reabre su perfil de Chrome y sigue. Un vigilante
  (Python, cada 5 min) revisa que cada descargador haya avanzado en los últimos 15 min; si no, lo reinicia y lo
  anota en el registro y en `ESTADO.md`. Los demás descargadores y los analistas no se detienen.
- Un descargador nunca usa el perfil de Chrome de otro. El Chrome personal de la usuaria no se usa para esto.
- API de Mercado Público: llamadas de a una y con tope diario (ver `CLAUDE.md`).
- Si un trabajador se corta (límite del plan, reinicio), al volver retoma lo pendiente sin repetir lo hecho:
  una licitación tomada hace más de 1 hora y sin `listo` vuelve a quedar libre.
- El PC debe quedar encendido y sin suspenderse: configúralo con la usuaria.
- La carpeta está en el escritorio, que **sincroniza OneDrive**: cientos de PDF ocupan espacio de la nube y
  OneDrive puede bloquear un archivo mientras lo sube. Mover con reintentos, y preguntarle a la usuaria si quiere
  pausar la sincronización de esa carpeta o mover la carpeta fuera de OneDrive si da problemas.

## Reglas que no se negocian
- **Captcha visible: no resolverlo, no eludirlo, no OCR sobre él.** Detenerse, registrar y avisar. Nada de
  servicios que resuelven captchas, navegadores camuflados ni cambios de IP.
- No iniciar sesión en Mercado Público, no completar formularios, no postular ni enviar ofertas.
- Repositorio público: **nunca** subir PDF, Word, RUT, domicilios, nombres de personas, correos ni datos
  bancarios. Revisar con una búsqueda antes de cada commit.
- (Etapa 2) En las tiendas no comprar, no agregar al carro y no iniciar sesión: solo leer precios.

## Antes de dejarlo corriendo solo (noches y fin de semana largo)
- Corre **en este PC**, no en una sesión en la nube (desde servidores Mercado Público bloquea las descargas y no
  hay acceso al Chrome del PC). Si se usa la cuenta de Claude de la empresa, iniciar sesión con ella en Claude Code
  **y en la extensión Claude en Chrome de cada perfil**.
- Revisar con la usuaria: PC enchufado, «Suspender: nunca», Chrome abierto, sesión de Windows abierta.
- Primera noche: 1 descargador + 1 Sonnet. Subir hasta 4 + 2 solo si el registro no muestra captcha.
- Dejar en `RadarBases\ESTADO.md` (se actualiza en cada licitación): cuántas bajadas, cuántas analizadas,
  errores, si está detenido y por qué. Es lo primero que se revisa al volver.

## Cómo entregar
- Instalar lo que falta (ver `bot/INVESTIGACION_PC.md`, sección 1) guiando a la usuaria paso a paso. Verificar
  primero que `claude -p` pueda usar Claude en Chrome desde una tarea programada.
- Rama nueva desde `feature/api-mercadopublico` (puede partir de `feature/bases-pc`, que tiene la prueba), con
  **pruebas** en `tests/` sin llamar a la API ni a las tiendas (fixtures) y `python -m pytest -q` en verde.
- Probar primero con **una** licitación (descarga + análisis) y mostrársela a la usuaria; luego 1 descargador
  sin parar unas horas, y recién después 4 + 2.
- Pull request hacia `feature/api-mercadopublico`; actualizar `.claude/AVANCES.md`, commit y push en cada avance.
- Al terminar, dejar en el PR una lista de qué revisar: otra sesión de Claude hará la revisión.
