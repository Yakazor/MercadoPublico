# Rutina «Actualizar Radar de Licitaciones»

Instrucciones para la sesión de Claude que mantiene al día el radar. Repositorio
Yakazor/MercadoPublico, rama `feature/api-mercadopublico`. La plataforma
(https://radar-mercadopublico.streamlit.app, `plataforma/app.py`) lee sola la rama `datos` y
`informes/`: no hay que subirle nada. Los datos de la API se actualizan solos en GitHub (radar
dos veces al día, 10:07 y 18:07 UTC, aunque GitHub suele atrasarlo; Compras Ágiles cada hora, que se publican al terminar); esta
rutina agrega lo que necesita a Claude y gasta créditos: precios de mercado, proveedores y el
análisis. Escribe todo (mensajes y commits) en español. El
ticket `MP_TICKET` nunca va en código, logs ni mensajes. Cada pedido es independiente:
sigue los pasos desde el principio aunque esta conversación tenga pedidos anteriores.
`<tmp>` es tu scratchpad (o una carpeta nueva en /tmp).

Hay tres pedidos posibles:

- **ACTUALIZACIÓN** (la tarea programada «Actualizar Radar de Licitaciones», todos los días 7:59
  y 15:59 hora de Chile, o «actualiza el radar» en el chat): revisa que los datos estén al día, busca
  precios de mercado para hasta 4 licitaciones nuevas (elegidas solas: compra y venta directa,
  ítems concretos, 3+ días para el cierre; Compras Ágiles con 1+ día, de 1er y 2º llamado:
  la usuaria es EMT desde el 29-11-2026), presupuestos, evaluación comercial y publica.
- **PRECIOS para: <códigos>** (pedido en el chat; el dashboard copia el texto «busca precios de …»):
  busca precios de mercado solo para esas licitaciones (máximo 5; si piden más, haz las
  5 primeras y dilo).
- **PRUEBA**: no cambies nada; prueba cada herramienta (git push --dry-run, WebSearch,
  Workflow disponible, `gh workflow list`) y responde cuáles funcionan.

## ACTUALIZACIÓN

0. Dependencias (una vez por sesión): `pip install -q -r requirements.txt pytest`.
1. Repo al día: `git fetch origin feature/api-mercadopublico && git checkout feature/api-mercadopublico && git reset --hard origin/feature/api-mercadopublico`.
2. Clona la rama datos: `git clone -q --depth 1 --branch datos https://github.com/Yakazor/MercadoPublico.git <tmp>/datos`.
   ¿Corrió el radar completo en las **últimas 4 horas**? (GitHub se salta o atrasa corridas programadas: auditoría
   del 02-12-2026; con dos rutinas al día no basta «12 horas».) Revísalo con
   `gh api "repos/Yakazor/MercadoPublico/actions/workflows/radar-diario.yml/runs?branch=feature/api-mercadopublico&per_page=15" --jq '.workflow_runs[] | [.display_title, .conclusion, .created_at] | @tsv'`:
   cuenta solo una de título «Radar diario de licitaciones» con `success` (las «Publicar datos (solo exportar)»
   no consultan la API). Si la hay, usa esos datos y salta al paso 5b (precios de mercado). Si no (o si `gh`
   falla), anota el sha (`git ls-remote origin refs/heads/datos`) y sigue. No uses `generado` de meta.json:
   Compras Ágiles lo renueva cada hora aunque el radar no haya corrido.
   **Compras Ágiles al día:** si `compras_agiles_listado_hasta` de `<tmp>/datos/meta.json` (hora de Chile) tiene más de
   **2 horas**, o `compras_agiles_detenida` trae un HTTP 429, lánzalas aunque el radar esté al día:
   `gh workflow run compra-agil.yml -R Yakazor/MercadoPublico --ref feature/api-mercadopublico`, espera hasta 15 min a
   que termine (sondeo con `gh api "repos/Yakazor/MercadoPublico/actions/workflows/compra-agil.yml/runs?per_page=1" --jq '.workflow_runs[0] | [.status, .conclusion] | @tsv'`) y vuelve a clonar `datos`.
   Si sigue atrasado, sigue con lo publicado y dilo en el resumen.
3. Dispara los workflows (radar y OC) con un push al archivo disparador. Cada paso va en
   su propia llamada, sin `;`, `&&`, `cd` ni pipes (así calzan con los permisos de
   `.claude/settings.json`; un comando compuesto lo bloquea el modo automático):
   1. Con la herramienta Write, escribe en `.github/disparar/actualizar.txt` la fecha y
      hora UTC actual (`AAAA-MM-DDTHH:MMZ`).
   2. Bash: `git add .github/disparar/actualizar.txt`
   3. Bash: `git commit -m "Actualizar radar (rutina)"`
   4. Bash: `git push origin HEAD:feature/api-mercadopublico`
   Si el push falla por red, reintenta hasta 4 veces (esperas de 2, 4, 8 y 16 s); si lo
   rechaza porque la rama avanzó, `git pull --rebase origin feature/api-mercadopublico` y
   vuelve a hacer push. Si falla por permisos, sigue con los últimos datos publicados y
   dilo en el resumen.
4. Espera a que la rama datos cambie: el radar publica primero (5–20 min) y las OC
   después (2–60 min). Revisa `git ls-remote origin refs/heads/datos` cada 3 minutos con
   un loop de Bash en segundo plano (nunca un sleep largo en primer plano), hasta ver dos
   cambios o 100 minutos en total.
5. Vuelve a clonar la rama datos (paso 2, borrando antes `<tmp>/datos`).
5b. **Precios de mercado** (gasta créditos; máximo 4 licitaciones por corrida, como manda la tarea programada):
   1. `python3 scripts/seleccionar_mercado.py --items <tmp>/datos/items.json --licitaciones <tmp>/datos/licitaciones.json --salida <tmp>/lote.json --maximo 4 --compras-agiles 2`
      (primero las que tienen líneas que **nunca se buscaron** —`"completar": true` en el lote—, solo con
      esas líneas y salvo que ya sean NO GO por monto; `guardar_mercado.py` las suma a lo que había. Una línea
      ya buscada sin precio **no vuelve** (desde el 10-11: del 03 al 09-11 se repitieron cada día sin resultado):
      necesita cotización de un proveedor. Después, abiertas sin precios, 3+ días para el cierre, ítems
      concretos, sin servicios ni registro ISP;
      2 cupos para Compras Ágiles con 1+ día, primero de la Región Metropolitana). Desde el 29-11-2026
      la usuaria tiene empresa y cotiza como Empresa de Menor Tamaño (`compra_agil.soy_emt: true` en
      config.yaml): el script incluye también las Compras Ágiles de 1er llamado.
   2. Si el lote tiene licitaciones, pasos 3 y 4 de «PRECIOS para» (workflow `precios-mercado-chile`
      o WebSearch con sus reglas; `guardar_mercado.py`). Prioriza tiendas y distribuidores de Santiago.
      **Guarda siempre todas las líneas del lote**, también las que no tuvieron precio (`"opciones": []` y una
      `"nota"`). Si una licitación no se puede cotizar por línea (cada línea agrupa varios productos o
      establecimientos), guarda igual su JSON con todas las líneas sin opciones y la nota «No cotizable por
      línea…»: así no vuelve al lote al día siguiente.
6. Presupuestos: `python3 scripts/presupuesto.py --items <tmp>/datos/items.json --licitaciones <tmp>/datos/licitaciones.json --mercado-json <tmp>/mercado.json`.
   (Archiva solo las licitaciones cerradas: mueve sus precios a `informes/mercado/cerradas/` y borra su presupuesto;
   esos movimientos van en el commit de la corrida.)
6b. **Evaluación comercial** (ver «Evaluación comercial» al final): corre el script y
   completa proveedores y el Claude Log de las 3 mejores oportunidades.
7. `python3 -m pytest -q`. Si pasan y cambió algo en `informes/`: agrega una línea a la bitácora de
   `.claude/AVANCES.md` (fecha, licitaciones con precios nuevos, decisiones), `git add informes .claude/AVANCES.md`,
   `git commit -m "<mensaje en español>"` y `git push origin HEAD:feature/api-mercadopublico`,
   cada uno en su propia llamada (mismos reintentos). El push dispara «Verificar precios e
   informes PDF», que abre cada tienda y rehace los PDF.
8. Publica los precios nuevos en la plataforma sin esperar: `gh workflow run radar-diario.yml -R Yakazor/MercadoPublico --ref feature/api-mercadopublico -f solo_exportar=true`
   (no llama a la API). Si `gh` no puede, no pasa nada: «Compras Ágiles» los publica en menos de 2 horas.
9. (Antes del resumen: si `compras_agiles_listado_hasta` de `<tmp>/datos/meta.json` tiene más de 24 horas, la API
   de Compras Ágiles no está respondiendo: dilo en el resumen en vez de «ninguna de 2º llamado».)
   Resumen de 3–6 líneas con PushNotification: licitaciones con precios nuevos y su decisión,
   las 3 mejores oportunidades (de `informes/evaluacion/README.md`), Compras Ágiles abiertas (1er y 2º
   llamado: la empresa es EMT; `llamado` en licitaciones.json) y cualquier error. Termina con el link de la plataforma.
   Cobertura: no te quedes con 1–2 líneas por compra. En las Compras Ágiles del lote busca precio para todas
   las líneas que se vendan en tiendas (Lider primero, luego otras), y anota en el resumen cuántas quedaron.
   En las mejores oportunidades, destacar primero las Compras Ágiles abiertas de **hasta $200.000**
   (`compra_agil.monto_recomendado_partir`): es el monto con que la usuaria quiere partir. No filtra el radar.
   **Siempre** avisar con PushNotification que el radar quedó actualizado. La rutina corre dos veces al día
   (7:59 y 15:59, hora de Chile; pedido de la usuaria, 01-12-2026).

## PRECIOS para: <códigos>

1. Pasos 0, 1 y 5 de ACTUALIZACIÓN (sin disparar workflows).
2. `python3 scripts/seleccionar_mercado.py --items <tmp>/datos/items.json --licitaciones <tmp>/datos/licitaciones.json --salida <tmp>/lote.json --codigos <códigos separados por coma>`.
3. Corre el workflow guardado `precios-mercado-chile` (`.claude/workflows/precios-mercado-chile.js`)
   con args `{"hoy": "<AAAA-MM-DD>", "archivo": "<tmp>/lote.json", "lote": [{"codigo", "nombre"} de cada licitación de lote.json]}`.
   Si no puedes usar Workflow, busca tú con WebSearch siguiendo las reglas de ese archivo
   (tiendas chilenas, nunca inventar precios ni links, convertir a la unidad pedida, IVA).
4. Guarda el resultado (`{"licitaciones": [...]}`) en `<tmp>/resultado.json` y corre
   `python3 scripts/guardar_mercado.py <tmp>/resultado.json`.
5. Pasos 6, 6b, 7 y 8 de ACTUALIZACIÓN (presupuestos, evaluación, tests, commit y publicar).
6. Resumen: por licitación, ítems con precio, costo, oferta total y si supera lo que el
   Estado pagó o el monto estimado. Envíalo con PushNotification.

## Subir al dashboard (antiguo, solo si el usuario lo pide)

El dashboard artefacto (https://claude.ai/artifact/AUMtv926GXLeg1H82EDWrn) quedó reemplazado por la
plataforma. Para actualizarlo igual:

1. Sube cada archivo como asset, uno por llamada: herramienta Artifact, `action: publish`,
   `url` del dashboard, `asset: true`, `file_path`.
2. Con ArtifactData (`url` del dashboard) lee `datasets` (list) y haz un `batch` con un
   `update` por archivo, con `if_version` = la versión leída:
   `{"source": {"kind": "file", "name": "<archivo>.json", "url": "/_blob/<id del asset>"}, "updated": {"at": "<ISO ahora>", "by": "Claude"}}`.
   Los ids de dataset son licitaciones, precios, items, mercado y meta. Si un batch falla
   por versión, vuelve a leer y reintenta una vez.

## Evaluación comercial

Objetivo: después de cada actualización de datos, dejar en `informes/evaluacion/` el
Excel (`Licitaciones_evaluadas.xlsx`: hojas Licitaciones, Evaluación y Claude Log), el
resumen ejecutivo (`README.md`) y, para las mejores N, el informe ejecutivo, la hoja
GO / NO GO y los borradores de correo (`licitaciones/<codigo>_*.md`). Los supuestos de
costos están en `config.yaml > evaluacion`. GitHub vuelve a correr el script en el
workflow «Verificar precios e informes PDF» y genera los PDF.

1. `python3 scripts/evaluar_licitaciones.py --items <tmp>/datos/items.json --licitaciones <tmp>/datos/licitaciones.json`.
2. Lee `informes/evaluacion/README.md`. Las «⚪ FALTA PRECIO» tienen precio para menos del 80 % de las
   líneas: la próxima corrida del paso 5b debe priorizar sus líneas sin precio (con ellas pueden pasar a GO).
   Sin monto estimado, la evaluación compara la oferta con lo que el Estado pagó en OC parecidas (NO GO si
   la supera en más de 20 %). Para las 3 primeras que no sean NO GO:
   - Abre su informe y revisa riesgos y condiciones.
   - **Proveedores:** si la plataforma ya los buscó (`git show origin/proveedores:proveedores/<codigo>.json`
     después de `git fetch origin proveedores`), úsalos y no busques de nuevo; sus «precios» (respaldados
     en la página del producto, ya en costo neto por unidad) ya cuentan en la evaluación de la plataforma. Si no, busca con WebSearch
     (máximo 3 búsquedas por licitación) distribuidores
     chilenos de lo que piden, priorizando los de la región de entrega o Santiago. Escribe
     `informes/evaluacion/proveedores/<codigo>.json`: lista de
     `{"nombre", "correo", "web", "contacto", "especialidad", "respuesta", "entrega", "costo_referencial", "fuente"}`.
     **Nunca inventes correos, teléfonos ni precios:** lo que no aparezca en un resultado
     de búsqueda va como `null` (el informe dirá «por confirmar»). `fuente` = la URL de
     donde salió el dato.
3. Escribe `<tmp>/log.json` con tu análisis en una sola entrada:
   `{"licitaciones_procesadas": "...", "resultado": "...", "riesgos": "...", "decisiones": "...", "recomendaciones": "..."}`
   (concreto: qué códigos, qué decidiste y por qué, qué debe hacer el usuario hoy).
4. Vuelve a correr el paso 1 agregando `--registrar <tmp>/log.json` (queda en la hoja
   Claude Log y en `claude_log.json`; la entrada automática del día se reemplaza, las tuyas se conservan).
5. **Borradores en Gmail** (solo si tienes las herramientas de Gmail y el proveedor tiene
   correo confirmado): un borrador por proveedor con el asunto y cuerpo de
   `licitaciones/<codigo>_correos.md`. Nunca envíes: el usuario revisa y envía.

