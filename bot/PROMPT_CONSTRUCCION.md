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

Una línea de producción que corre **sin parar** en este PC (arranca con Windows desde el Programador de
tareas y se reinicia si se cae). Tres tipos de trabajador se comunican **solo por carpetas** (cola de archivos):

```
C:\RadarBases\
  cola\pendientes\<código>.json   ← lo deja el elector
  cola\tomadas\<código>.json      ← un descargador la tomó (movimiento atómico: nadie más la toma)
  en_curso\<AAAA-MM-DD>\<código>\ ← archivos + texto.txt + analisis.md
  postuladas\ ganadas\ perdidas\ vencidas\
  DETENER                          ← si existe, todos paran (captcha, error grave)
  registro.log
```

1. **Elector** (Python, sin Claude, cada 30 min): de la rama `datos` (`licitaciones.json`, `items.json`) y de
   `informes/evaluacion/README.md`, pone en `cola\pendientes\` las licitaciones abiertas de los rubros de la
   empresa, con 3 o más días para el cierre, sin carpeta ni cola; primero las mejores. Solo licitaciones (no
   Compra Ágil: su ficha da 403 a programas). Cuando no hay nuevas, espera la siguiente actualización del radar.
2. **3 descargadores** (Claude **Haiku** + Claude en Chrome, `descargadores: 3` en `config.yaml`), cada uno
   con **su propio perfil de Chrome** con la extensión conectada y **su propia carpeta de descargas**
   (`C:\RadarBases\descargas\d1`, `d2`, `d3`): si compartieran Chrome se mezclarían archivos (muchas licitaciones
   traen anexos con el mismo nombre). **Antes de todo, verificar que Claude en Chrome maneja 3 navegadores a la
   vez** (`list_connected_browsers` / `select_browser`); si no se puede, usar 1 descargador sin parar.
   Cada uno: toma una de la cola → ficha → URL del `onclick` de «Ver adjuntos» en la misma pestaña → botón «Ver»
   de cada fila con pausa al azar de 1 a 10 s → espera que no queden `.crdownload` → mueve sus archivos a
   `en_curso\<fecha>\<código>\` → pausa de 20 a 60 s → siguiente. Si encuentra captcha: crea `DETENER`, registra
   y avisa.
3. **Extractor** (Python, sin Claude): para cada carpeta sin `texto.txt`: `pdftotext -layout` (cp1252), DOCX por
   XML, OCR con Tesseract/ocrmypdf si el PDF no trae texto; quita párrafos repetidos y texto legal fijo.
4. **Analista** (Claude **Sonnet**, sin Chrome, puede haber más de uno): para cada carpeta con `texto.txt` y sin
   `analisis.md`: requisitos de admisibilidad, garantías, experiencia, certificados, muestras, plazos y lugar
   de entrega, criterios con porcentajes, multas, documentos y semáforo verde / amarillo / rojo con el motivo,
   mirando `.claude/EMPRESA.md`. Mismo formato que `bot/ejemplo_1072229-51-L126.md`. Sube **solo ese texto** a
   `informes/bases/<código>.md` (commits agrupados, por ejemplo cada 10 análisis, con `[skip actions]`).
5. **Ordenador** (Python, una vez al día): cerradas → `postuladas\` (si está en `.claude/POSTULACIONES.md`),
   `ganadas\` o `perdidas\` (adjudicación en la API de Mercado Público, respetando sus límites de `CLAUDE.md`) o
   `vencidas\` (cerraron sin postular). Borra las vencidas de más de 30 días; ganadas y perdidas se guardan.
6. **Registro** en `registro.log`: qué bajó cada descargador, fallas, duración, licitaciones por hora y costo.

**Etapa 2 (después, no ahora): cotizar.** Haiku + Chrome busca cada línea en todas las tiendas de retail y
mayoristas que funcionen (ver `bot/INVESTIGACION_PC.md`, sección 4) con extractores JS de `nombre | precio |
link`, y Python calcula margen y «¿Postular? SÍ / NO» con `src/radar/evaluacion.py` y `presupuesto.py`.

## Ritmo y límites
- Los tokens no son el límite en la cuenta que correrá esto: lo son **Mercado Público** (captcha o bloqueo
  temporal de la IP si ve demasiadas descargas) y el tiempo de Chrome. Con 3 descargadores las descargas
  desde la misma IP se triplican: **partir con 1 descargador un día, luego 2 y luego 3**, mirando el registro.
  Al primer captcha, `DETENER` para todos, volver al número anterior y avisar.
- Un descargador nunca usa el perfil de Chrome de otro. El Chrome personal de la usuaria no se usa para esto.
- API de Mercado Público: llamadas de a una y con tope diario (ver `CLAUDE.md`).
- Si un trabajador se corta (límite del plan, reinicio), al volver retoma lo pendiente sin repetir lo hecho:
  las licitaciones de `cola\tomadas\` con más de 1 hora vuelven a `pendientes\`.
- El PC debe quedar encendido y sin suspenderse: configúralo con la usuaria.

## Reglas que no se negocian
- **Captcha visible: no resolverlo, no eludirlo, no OCR sobre él.** Detenerse, registrar y avisar. Nada de
  servicios que resuelven captchas, navegadores camuflados ni cambios de IP.
- No iniciar sesión en Mercado Público, no completar formularios, no postular ni enviar ofertas.
- Repositorio público: **nunca** subir PDF, Word, RUT, domicilios, nombres de personas, correos ni datos
  bancarios. Revisar con una búsqueda antes de cada commit.
- (Etapa 2) En las tiendas no comprar, no agregar al carro y no iniciar sesión: solo leer precios.

## Cómo entregar
- Instalar lo que falta (ver `bot/INVESTIGACION_PC.md`, sección 1) guiando a la usuaria paso a paso. Verificar
  primero que `claude -p` pueda usar Claude en Chrome desde una tarea programada.
- Rama nueva desde `feature/api-mercadopublico` (puede partir de `feature/bases-pc`, que tiene la prueba), con
  **pruebas** en `tests/` sin llamar a la API ni a las tiendas (fixtures) y `python -m pytest -q` en verde.
- Probar primero con **una** licitación (descarga + análisis) y mostrársela a la usuaria; luego 1 descargador
  sin parar durante un día, y recién después 3.
- Pull request hacia `feature/api-mercadopublico`; actualizar `.claude/AVANCES.md`, commit y push en cada avance.
- Al terminar, dejar en el PR una lista de qué revisar: otra sesión de Claude hará la revisión.
