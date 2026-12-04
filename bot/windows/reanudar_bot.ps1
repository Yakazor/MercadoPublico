# Reanuda el bot de bases después de una pausa: rehace las tareas según config.yaml, quita DETENER y arranca
# los trabajadores. Ejecútalo desde la raíz del repositorio:
#     powershell -ExecutionPolicy Bypass -File bot\windows\reanudar_bot.ps1
# Para pausar todo de nuevo:
#     powershell -ExecutionPolicy Bypass -File bot\windows\reanudar_bot.ps1 -Pausar
param([switch]$Pausar)

$ErrorActionPreference = "Stop"
$carpetaTareas = "\RadarBases\"
$repo = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$raiz = Join-Path $env:USERPROFILE "OneDrive\Desktop\RadarBases"
$detener = Join-Path $raiz "DETENER"
$registro = Join-Path $raiz "registro.log"

function Cerrar-Procesos {
    # Primero los lanzadores (trabajador.ps1 relanza Python al minuto si muere: si quedan vivos, cada
    # trabajador termina corriendo dos veces y las descargas se mezclan; pasó el 03-12 22:14).
    Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" |
        Where-Object { $_.CommandLine -like "*trabajador.ps1*" } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
        Where-Object { $_.CommandLine -like "*bot_bases.py*" } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Get-CimInstance Win32_Process -Filter "Name='claude.exe'" |
        Where-Object { $_.CommandLine -like "*-p --model*" } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}

function Liberar-Tomas {
    foreach ($eq in "licitaciones", "compras_agiles") {
        Get-ChildItem (Join-Path $raiz "$eq\_tomadas") -File -ErrorAction SilentlyContinue | ForEach-Object {
            $c = $_.Name
            if (-not (Get-ChildItem (Join-Path $raiz "$eq\agente*\$c\listo") -ErrorAction SilentlyContinue)) {
                Remove-Item $_.FullName
            }
        }
    }
    Get-ChildItem (Join-Path $raiz "analisis\_tomadas") -File -ErrorAction SilentlyContinue | Remove-Item
}

if ($Pausar) {
    "$(Get-Date -Format s) pausa de la usuaria: se reanuda cuando ella lo diga" | Out-File -Encoding utf8 $detener
    Get-ScheduledTask -TaskPath $carpetaTareas | ForEach-Object {
        if ($_.State -eq "Running") { Stop-ScheduledTask -TaskPath $carpetaTareas -TaskName $_.TaskName }
        Disable-ScheduledTask -TaskPath $carpetaTareas -TaskName $_.TaskName | Out-Null
    }
    Cerrar-Procesos
    Liberar-Tomas
    Add-Content -Encoding utf8 $registro "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') | revision | INFO | Bot pausado por la usuaria"
    Write-Host "Bot pausado. Para seguir: powershell -ExecutionPolicy Bypass -File bot\windows\reanudar_bot.ps1"
    exit 0
}

Cerrar-Procesos
Liberar-Tomas
# Las tareas se rehacen según config.yaml (descargadores, analistas): las que sobran desaparecen.
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "instalar_tareas.ps1") | Out-Null
Remove-Item $detener -ErrorAction SilentlyContinue
# Los que se desactivaron solos al terminar (cierre.py) vuelven a trabajar.
Remove-Item (Join-Path $raiz "terminados.json") -ErrorAction SilentlyContinue
# Los que se desactivaron solos al terminar (cierre.py) vuelven a trabajar.
Remove-Item (Join-Path $raiz "terminados.json") -ErrorAction SilentlyContinue
Add-Content -Encoding utf8 $registro "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') | revision | INFO | Bot reanudado"
Get-ScheduledTask -TaskPath $carpetaTareas |
    Where-Object { $_.TaskName -like "descargador-*" -or $_.TaskName -like "analista-*" } |
    ForEach-Object { Start-ScheduledTask -TaskPath $carpetaTareas -TaskName $_.TaskName; Write-Host "  arrancado: $($_.TaskName)" }
Write-Host "Bot reanudado. Estado: $raiz\ESTADO.md"
