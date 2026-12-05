# Prompt para Claude Code en el PC: analistas con prefiltro y lotes

Copia el bloque de abajo en Claude Code, abierto en la carpeta del repositorio del bot en el PC.

```text
Hay que activar en este PC dos ahorros de créditos para los analistas del bot de bases. Están en la rama
claude/epic-pascal-uc2314, que parte de la punta de feature/bot-bases. Lee primero la entrada «Analistas:
prefiltro sin Claude y Compras Ágiles en lote» de .claude/AVANCES.md y la sección «Analistas: menos créditos»
de bot/OPERACION.md.

1. git status: si hay cambios sin guardar, avísame antes de seguir. Pausa el bot con
   powershell -ExecutionPolicy Bypass -File bot\windows\reanudar_bot.ps1 -Pausar
2. git fetch origin, git checkout feature/bot-bases y git merge --ff-only origin/claude/epic-pascal-uc2314.
   Si no es fast-forward, haz un merge normal y muéstrame los conflictos antes de resolverlos. Conserva lo que
   haya cambiado en config.yaml en el PC (cantidades de analistas, etc.).
3. .venv\Scripts\python.exe -m pytest -q tests\test_bases.py tests\test_bases_navegador.py
4. .venv\Scripts\python.exe scripts\bot_bases.py elegir (vuelve a armar el catálogo con plazo de entrega y
   productos regulados).
5. Antes de reanudar, pregúntame los umbrales del prefiltro en config.yaml → bases.prefiltro: monto mínimo de
   Compras Ágiles, monto máximo de licitaciones, plazo mínimo de entrega fuera de Los Lagos / Los Ríos y regiones
   excluidas. Muéstrame cuántas de las carpetas bajadas y sin analizar descartaría cada regla (cuenta con
   radar.bases.prefiltro.motivo sobre el catálogo, sin escribir nada) para que yo decida.
6. Prueba un lote: .venv\Scripts\python.exe scripts\bot_bases.py analizar --jr --una
   Revisa en registro.log que diga «lote de N: N análisis listos» y abre 2 de esos análisis en
   RadarBases\analisis\compras_agiles\ para ver que cada uno habla de su propia Compra Ágil.
7. Si está bien, reanuda con reanudar_bot.ps1 (sin -Pausar), mira registro.log 15 min y sube feature/bot-bases.
   Anota en .claude/AVANCES.md lo que pasó y los umbrales elegidos ([skip actions] en el commit de bitácora).
   Si los lotes salen mal (análisis mezclados o incompletos), pon analisis_en_lote.tamano: 1 y avísame.
```
