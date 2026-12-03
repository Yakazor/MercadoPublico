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

Una línea de producción con **9 agentes** que corre **sin parar** en este PC (arranca con Windows desde el
Programador de tareas y se reinicia si se cae): **3 Haiku descargan licitaciones**, **3 Haiku descargan Compras
Ágiles**, **2 Sonnet analizan** y **1 director Opus** supervisa. Se comunican **solo por carpetas**, con
licitaciones y Compras Ágiles **separadas en carpetas distintas** (pedido de la usuaria):

```
%USERPROFILE%\OneDrive\Desktop\RadarBases\    ← en el escritorio de la usuaria (ruta en config.yaml: bases.carpeta)
  listado_licitaciones.json  ← licitaciones a bajar, de la más nueva a la más antigua (lo arma el elector)
  listado_compras_agiles.json← Compras Ágiles a bajar, de la más nueva a la más antigua
  licitaciones\
    agente1\<código>\        ← lo que bajó el Haiku 1 de licitaciones (archivos + texto.txt + listo)
    agente2\<código>\
    agente3\<código>\
  compras_agiles\
    agente1\<código>\        ← lo que bajó el Haiku 1 de Compras Ágiles (archivos + ficha.txt + texto.txt + listo)
    agente2\<código>\
    agente3\<código>\
  analisis\
    licitaciones\<código>.md ← lo que escriben los Sonnet
    compras_agiles\<código>.md
  publicados.json            ← qué análisis ya se subieron a GitHub (lo lleva el publicador)
  postuladas\  ganadas\  perdidas\  vencidas\
  DETENER                    ← si existe, todos paran (captcha, error grave)
  ESTADO.md  DIRECTOR.md  registro.log
```

1. **Elector** (Python, sin Claude, cada 30 min): de la rama `datos` (`licitaciones.json`, `items.json`) arma
   **dos listados**, uno de licitaciones y otro de Compras Ágiles (las que tienen `COT` en el código; su `url` va
   a `buscador.mercadopublico.cl/ficha?code=…`), con las **vigentes** de los rubros de la empresa que no estén
   ya en el listado ni bajadas, **ordenadas de la más nueva a la más antigua** (por `fecha_publicacion`). Las
   nuevas que lleguen después se ponen **adelante**, para que se bajen primero. Días mínimos para el cierre
   configurables por tipo: licitaciones 3 días; Compras Ágiles 1 día (cierran rápido).
2. **6 descargadores Haiku, en dos equipos de 3** (`descargadores: {licitaciones: 3, compras_agiles: 3}` en
   `config.yaml`). Cada equipo trabaja **solo su listado y su carpeta**. Dentro del equipo se turnan —la 1 al
   agente 1, la 2 al agente 2, la 3 al agente 3— y **el que termina primero toma la siguiente libre**. Para que
   **nunca dos tomen la misma**, la toma es atómica (creación exclusiva de un archivo `tomadas\<código>` o
   registro con bloqueo de archivo). Cada descargador usa **su propio perfil de Chrome** con la extensión
   conectada y su carpeta de descargas apuntando a `<equipo>\agenteN\_descargas\` (si compartieran Chrome se
   mezclarían archivos: muchas traen anexos con el mismo nombre). **Antes de todo, verificar cuántos
   navegadores maneja Claude en Chrome a la vez** (`list_connected_browsers` / `select_browser`); si no llega a
   6, repartir los que haya entre los dos equipos (mínimo 1 y 1).
   - **Licitación:** ficha → URL del `onclick` de «Ver adjuntos» en la misma pestaña → botón «Ver» de cada fila
     con pausa al azar de 1 a 10 s → espera que no queden `.crdownload` → mueve sus archivos a su carpeta →
     marca `listo` → pausa de 20 a 60 s → siguiente.
   - **Compra Ágil** (probado el 02-12 con 3659-255-COT26): la ficha `buscador.mercadopublico.cl/ficha?code=<código>`
     carga en Chrome (el 403 es solo para programas) pero se dibuja con JavaScript: esperar ~10 s. Guardar el
     texto de la ficha (descripción, presupuesto, plazo y dirección de entrega, productos) en `ficha.txt` y bajar
     cada link de la fila «Adjuntos» con un clic (sin captcha), con las mismas pausas. Muchas no traen adjuntos:
     entonces basta con `ficha.txt`.
   - Si encuentra captcha: crea `DETENER`, registra y avisa.
3. **Extractor** (Python, sin Claude, lo llama cada descargador al terminar): `pdftotext -layout` (cp1252), DOCX
   por XML, OCR con Tesseract/ocrmypdf si el PDF no trae texto; quita párrafos repetidos y texto legal fijo.
4. **2 analistas Sonnet** (sin Chrome, `analistas: 2`, con toma atómica para no analizar dos veces la misma):
   **parten 15 a 20 minutos después que los Haiku** para que ya haya carpetas llenas y **no paren nunca**.
   Toman, de la más nueva a la más antigua, cada carpeta marcada `listo` de `licitaciones\` y `compras_agiles\`
   que no tenga análisis, alternando entre los dos tipos para que ninguno se atrase. Escriben requisitos de
   admisibilidad, garantías, experiencia, certificados, muestras, plazos y lugar de entrega, criterios con
   porcentajes, multas, documentos y semáforo verde / amarillo / rojo con el motivo, mirando `.claude/EMPRESA.md`,
   con el formato de `bot/ejemplo_1072229-51-L126.md` (las Compras Ágiles, más corto: suelen no tener criterios
   ni garantías). Lo guardan en `analisis\<tipo>\<código>.md`. **No suben nada a GitHub.** Si se quedan sin
   carpetas, esperan 5 minutos y vuelven a mirar. Si se atrasan mucho (con 6 descargadores es probable), el
   director puede proponerle a la usuaria un tercer analista.
5. **Publicador** (Python, sin Claude, cada 30 min, **el único que sube a GitHub**, así no hay choques entre
   agentes): toma los análisis nuevos que el director ya revisó (marcados en `publicados.json` como
   `aprobado`), hace una búsqueda de datos sensibles (RUT, correos, teléfonos, direcciones, datos bancarios) y,
   si está limpio, los copia a `informes/bases/licitaciones/<código>.md` y `informes/bases/compras_agiles/<código>.md`
   en la rama del bot, y hace **un solo commit y push** con todos (`[skip actions]`). Si el push falla, reintenta
   en la siguiente vuelta; nunca fuerza (`--force`). Si algo no pasa la revisión, no se sube y lo anota.
6. **Ordenador** (Python, una vez al día): cerradas → `postuladas\` (si está en `.claude/POSTULACIONES.md`),
   `ganadas\` o `perdidas\` (adjudicación en la API de Mercado Público, respetando sus límites de `CLAUDE.md`) o
   `vencidas\` (cerraron sin postular). Borra las vencidas de más de 30 días; ganadas y perdidas se guardan.
7. **Director Opus** (cada 1 a 2 horas, no sin parar): lee `ESTADO.md`, `registro.log` y los dos listados, y
   revisa que todo quede como corresponde:
   - Que los 6 descargadores y los 2 analistas avancen; reinicia al que esté pegado (vía el vigilante).
   - Que nada esté repetido, perdido (tomado y nunca terminado) ni en la carpeta o el equipo equivocado, y que
     se esté bajando de lo más nuevo a lo más antiguo.
   - Calidad: lee los análisis nuevos (o una muestra de al menos 5 si son muchos) y los compara con sus
     archivos; marca `aprobado` en `publicados.json` los que estén bien y devuelve a los analistas, con una
     nota, los que tengan secciones faltantes, errores o un semáforo que no se sostiene.
   - Seguridad: confirma que lo aprobado no tenga RUT, domicilios, nombres de personas, correos ni datos bancarios.
   - Ritmo: decide si subir o bajar descargadores (nunca por sobre 3 + 3 sin la usuaria); si apareció captcha,
     todo queda en `DETENER` hasta que la usuaria lo revise.
   - Escribe `DIRECTOR.md` (qué revisó, qué corrigió, qué necesita de la usuaria) y, una vez al día, las mejores
     oportunidades (semáforo verde o amarillo) arriba de todo.
   El director **no** descarga, no navega, no sube a GitHub y no cambia las reglas de abajo: supervisa y aprueba.
8. **Registro** en `registro.log`: qué bajó cada descargador, fallas, duración, cantidad por hora y costo.

**Etapa 2 (después, no ahora): cotizar.** Haiku + Chrome busca cada línea en todas las tiendas de retail y
mayoristas que funcionen (ver `bot/INVESTIGACION_PC.md`, sección 4) con extractores JS de `nombre | precio |
link`, y Python calcula margen y «¿Postular? SÍ / NO» con `src/radar/evaluacion.py` y `presupuesto.py`.

## Ritmo y límites
- Los tokens no son el límite en la cuenta que correrá esto: lo son **Mercado Público** (captcha o bloqueo
  temporal de la IP si ve demasiadas descargas) y el tiempo de Chrome. Con 6 descargadores las descargas
  desde la misma IP se multiplican por 6: **partir con 1 + 1 (uno por equipo) y subir de a uno hasta 3 + 3**, mirando el registro.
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
- Primera noche: 1 descargador de licitaciones + 1 de Compras Ágiles + 1 Sonnet + el director. Subir hasta
  3 + 3 + 2 solo si el registro no muestra captcha.
- Dejar en `RadarBases\ESTADO.md` (se actualiza en cada licitación): cuántas bajadas, cuántas analizadas,
  errores, si está detenido y por qué. Es lo primero que se revisa al volver.

## Cómo entregar
- Instalar lo que falta (ver `bot/INVESTIGACION_PC.md`, sección 1) guiando a la usuaria paso a paso. Verificar
  primero que `claude -p` pueda usar Claude en Chrome desde una tarea programada.
- Rama nueva desde `feature/api-mercadopublico` (puede partir de `feature/bases-pc`, que tiene la prueba), con
  **pruebas** en `tests/` sin llamar a la API ni a las tiendas (fixtures) y `python -m pytest -q` en verde.
- Probar primero con **una** licitación (descarga + análisis) y mostrársela a la usuaria; luego 1 + 1
  descargadores sin parar unas horas, y recién después 3 + 3 + 2.
- Pull request hacia `feature/api-mercadopublico`; actualizar `.claude/AVANCES.md`, commit y push en cada avance.
- Al terminar, dejar en el PR una lista de qué revisar: otra sesión de Claude hará la revisión.
