# Prompt para Claude Code en el PC: activar las descargas sin IA

Copia el bloque de abajo en Claude Code, abierto en la carpeta del repositorio del bot en el PC
(el clon que corre las tareas del bot, en la rama `feature/bot-bases`).

```text
Hay que activar en este PC las descargas sin IA del bot de bases. Ahora los descargadores Haiku gastan el
límite de Claude y quedan parados a la mitad. El cambio ya está hecho y probado con un sitio de prueba, en la
rama claude/epic-pascal-uc2314, que parte de la punta de feature/bot-bases (c2dc892). Todavía no se probó
contra mercadopublico.cl. Lee primero .claude/AVANCES.md (entrada «Bot de bases: descargas sin IA») y la
sección «Descargas sin IA» de bot/OPERACION.md.

Pasos (dime el resultado de cada uno, en español y en pocas líneas):

1. Revisa que no queden cambios sin guardar (git status). Si hay, avísame antes de seguir.
2. Pausa el bot: powershell -ExecutionPolicy Bypass -File bot\windows\reanudar_bot.ps1 -Pausar
3. git fetch origin, luego git checkout feature/bot-bases y git merge --ff-only origin/claude/epic-pascal-uc2314.
   Si no es fast-forward (feature/bot-bases avanzó en el PC), haz un merge normal y muéstrame los conflictos
   antes de resolverlos.
4. Instala las dependencias: .venv\Scripts\python.exe -m pip install -r requirements.txt
   Debe quedar instalado playwright. No corras «playwright install»: usa el Chrome instalado
   (navegador_canal: "chrome").
5. Prueba una licitación:
   .venv\Scripts\python.exe scripts\bot_bases.py elegir
   .venv\Scripts\python.exe scripts\bot_bases.py descargar --equipo licitaciones --agente 1 --una
   Se abre una ventana de Chrome, baja y se cierra. Revisa en RadarBases\licitaciones\agente1\<código>\ que
   estén los anexos, texto.txt y resultado.json. Compara la cantidad de archivos con los anexos que muestra
   la ficha en el sitio.
6. Lo mismo con una Compra Ágil: --equipo compras_agiles. Revisa que ficha.txt tenga los productos y que no
   traiga correos, teléfonos ni RUT.
7. Según el resultado:
   - Si las dos están bien: reanuda el bot con reanudar_bot.ps1 (sin -Pausar). Vuelve a correr
     bot\windows\instalar_tareas.ps1 solo si cambió algo de las tareas. Mira registro.log por 15–20 min: cada
     descarga debe decir «N archivos», sin errores repetidos.
   - Si aparece «captcha» o «bloqueo»: no intentes saltarlo, ni con OCR ni ocultando que el navegador está
     automatizado. Borra RadarBases\DETENER solo si yo lo confirmo, pon motor_descarga: "claude" en
     config.yaml (vuelve a los Haiku) y avísame.
   - Si es otro error (el selector no encuentra «Ver Anexo», la página cambió, algún archivo no llega): lee
     src/radar/bases/navegador.py, corrígelo, agrega una prueba en tests/test_bases_navegador.py, corre
     python -m pytest -q tests/test_bases.py tests/test_bases_navegador.py y repite el paso 5 o 6.
8. Si quedó funcionando: git push origin feature/bot-bases. Anota en .claude/AVANCES.md lo que pasó en la
   prueba real (archivos bajados, tiempos, problemas) y súbelo. Para los commits que solo tocan la bitácora,
   usa [skip actions].

Reglas: nunca subas al repositorio RUT, correos, PDF de las bases ni el .env, porque el repositorio es
público. Nunca toques ni intentes resolver un captcha. No cambies las pausas de config.yaml sin preguntarme
(con pausas más cortas, Mercado Público respondió 403).
```
