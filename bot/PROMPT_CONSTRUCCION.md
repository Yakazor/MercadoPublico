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

## Qué construir
Un proceso que corre en este PC por el Programador de tareas de Windows (**8:30, 16:30 y una corrida de
noche**; la usuaria quiere dejarlo corriendo) y en cada corrida:

1. **Elegir** (Python, sin Claude): de la rama `datos` (`licitaciones.json`, `items.json`) y de
   `informes/evaluacion/README.md`, las mejores licitaciones abiertas de los rubros de la empresa, con 3 o más
   días para el cierre y sin carpeta todavía. Licitaciones (no Compra Ágil: su ficha da 403 a programas).
   **Cantidad por corrida configurable por horario** (`bases.max_por_corrida` en `config.yaml`). La descarga no
   usa la cuenta de la usuaria (no se inicia sesión) y **los tokens no son limitación** en la cuenta que correrá
   esto (sobre todo con Haiku): lo que limita es el tiempo de Chrome (todo va de a uno, con pausas) y no
   gatillar captchas. Valores iniciales: **mañana y tarde 15** (~1,5 h, para no ocupar Chrome mientras la usuaria
   lo usa) y **noche 40, subiendo de a poco hasta 60–80** (corrida de ~8 h) mientras ninguna encuentre captcha;
   si aparece, volver al valor anterior y anotarlo en el registro. Si se acaban las licitaciones nuevas, cotizar
   las que quedaron con precios incompletos.
2. **Descargar** (Claude **Haiku** + Claude en Chrome): ficha → URL del `onclick` de «Ver adjuntos» en la misma
   pestaña → botón «Ver» de cada fila, con pausa al azar de 1 a 10 s → mover lo nuevo de Descargas a
   `C:\RadarBases\en_curso\<AAAA-MM-DD>\<código>\`.
3. **Extraer texto** (Python): `pdftotext -layout` (cp1252), DOCX por XML, OCR con Tesseract/ocrmypdf si el PDF
   no trae texto. Quitar párrafos repetidos y texto legal fijo antes de dárselo a Claude.
4. **Analizar** (Claude **Sonnet**, solo con el texto limpio): requisitos de admisibilidad, garantías,
   experiencia, certificados, muestras, plazos y lugar de entrega, criterios con porcentajes, multas, documentos
   y semáforo verde / amarillo / rojo con el motivo, mirando `.claude/EMPRESA.md`. Mismo formato del ejemplo.
5. **Cotizar** (Claude **Haiku** + Chrome): por cada línea, buscar en **la mayor cantidad de tiendas de retail y
   mayoristas de Chile que funcionen** (empezar por Mercado Libre, Falabella, SoloTodo para tecnología, París,
   Ripley, Líder, Jumbo, Sodimac, Easy, PC Factory y mayoristas de librería, aseo, juguetes y ferretería; probar
   cada una y dejar en `config.yaml` la lista por rubro con su URL de búsqueda y su extractor JS). Guardar por
   opción: tienda, nombre, **link**, precio con IVA, unidades por pack y calce (exacto / equivalente / no sirve).
   Usar extractores JavaScript que devuelvan solo `nombre | precio | link`; **nada de capturas ni de
   `get_page_text` en las búsquedas**. El plazo de despacho, solo para la opción elegida de cada línea.
6. **Decidir** (Python con `evaluacion.py` y `presupuesto.py`): costo por línea con la tienda más barata que
   calce, cobertura, margen neto (IVA recuperable, despacho por región, horas, costo financiero), plazo de
   entrega posible frente al exigido y una línea final: **«¿Postular? SÍ / NO, porque…»**.
7. **Guardar**: `analisis.md` (bases + tabla de precios con links + margen + veredicto) en la carpeta de la
   licitación y **solo ese texto** en `informes/bases/<código>.md`, con commit y push.
8. **Ordenar** (Python): cerradas → `postuladas\` (si está en `.claude/POSTULACIONES.md`), `ganadas\` o
   `perdidas\` (adjudicación en la API de Mercado Público; respetar los límites de la API de `CLAUDE.md`) o
   `vencidas\` (cerraron sin postular). Borrar las vencidas de más de 30 días; ganadas y perdidas se guardan.
9. **Registro** de cada corrida en `C:\RadarBases\registro.log` (qué bajó, qué falló, tokens o costo si se sabe).

## Modelos y eficiencia
- Los tokens no son el límite, pero igual: todo lo mecánico en Python (más rápido y sin errores). Claude para
  navegar y cotizar (Haiku), leer bases (Sonnet) y decidir si un producto calza (Haiku).
- Como sobra cuota, cotizar en **todas las tiendas que funcionen**, no solo en las primeras.
- No volver a cotizar un producto ya cotizado ese día: caché por búsqueda (ahorra tiempo de Chrome).
- Medir en el registro: duración de cada corrida, licitaciones por hora y costo, para ajustar las cantidades.

## Límites al correr
- **Una sola corrida a la vez** (usar un archivo de bloqueo): el Chrome y la carpeta Descargas son uno solo, y
  dos corridas juntas mezclan archivos. Descargar y cotizar, siempre de a uno; leer bases con Sonnet sí puede ir
  en paralelo, porque no usa Chrome.
- El riesgo de muchas descargas es para la **conexión** (captcha o bloqueo temporal de la IP), no para la cuenta.
  Mantener pausas al azar de 1 a 10 s entre archivos y de 20 a 60 s entre licitaciones.
- API de Mercado Público: llamadas de a una y con tope diario (ver `CLAUDE.md`).
- Todos los agentes gastan la misma cuota del plan de Claude: si una corrida se corta por límite, la siguiente
  retoma lo pendiente sin repetir lo hecho.

## Reglas que no se negocian
- **Captcha visible: no resolverlo, no eludirlo, no OCR sobre él.** Detenerse, registrar y avisar. Nada de
  servicios que resuelven captchas, navegadores camuflados ni cambios de IP.
- No iniciar sesión en Mercado Público, no completar formularios, no postular ni enviar ofertas.
- Repositorio público: **nunca** subir PDF, Word, RUT, domicilios, nombres de personas, correos ni datos
  bancarios. Revisar con una búsqueda antes de cada commit.
- En las tiendas no comprar, no agregar al carro y no iniciar sesión: solo leer precios.

## Cómo entregar
- Instalar lo que falta (ver `bot/INVESTIGACION_PC.md`, sección 1) guiando a la usuaria paso a paso. Verificar
  primero que `claude -p` pueda usar Claude en Chrome desde una tarea programada.
- Rama nueva desde `feature/api-mercadopublico` (puede partir de `feature/bases-pc`, que tiene la prueba), con
  **pruebas** en `tests/` sin llamar a la API ni a las tiendas (fixtures) y `python -m pytest -q` en verde.
- Probar primero con **una** licitación completa (bases + precios + veredicto) y mostrársela a la usuaria antes
  de programar la tarea.
- Pull request hacia `feature/api-mercadopublico`; actualizar `.claude/AVANCES.md`, commit y push en cada avance.
- Al terminar, dejar en el PR una lista de qué revisar: otra sesión de Claude hará la revisión.
