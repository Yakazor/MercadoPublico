# Crea (o rehace) las tareas del bot de bases en el Programador de tareas, carpeta \RadarBases\.
# Ejecútalo tú, en PowerShell, desde la raíz del repositorio:
#     powershell -ExecutionPolicy Bypass -File bot\windows\instalar_tareas.ps1
# Vuelve a correrlo cada vez que cambies bases.descargadores o bases.analistas en config.yaml.
# Para quitar todo:  powershell -ExecutionPolicy Bypass -File bot\windows\instalar_tareas.ps1 -Quitar
param([switch]$Quitar)

$ErrorActionPreference = "Stop"
$carpetaTareas = "\RadarBases\"
$lanzador = Join-Path $PSScriptRoot "trabajador.ps1"
$repo = Resolve-Path (Join-Path $PSScriptRoot "..\..")

Get-ScheduledTask -TaskPath $carpetaTareas -ErrorAction SilentlyContinue |
    Unregister-ScheduledTask -Confirm:$false
if ($Quitar) { Write-Host "Tareas del bot quitadas."; exit 0 }

# Cuántos trabajadores habilitar (de config.yaml)
$python = Join-Path $repo ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { $python = "python" }
$cuentas = & $python -c "import yaml;b=yaml.safe_load(open(r'$repo\config.yaml',encoding='utf-8'))['bases'];print(b['descargadores']['licitaciones'],b['descargadores']['compras_agiles'],b.get('analistas',1),int(bool((b.get('analista_jr') or {}).get('activo')))*int((b.get('analista_jr') or {}).get('cantidad',1)))"
$lic, $ca, $ana, $jr = $cuentas -split " " | ForEach-Object { [int]$_ }
if ($lic -gt 3 -or $ca -gt 3) { throw "Más de 3 descargadores por equipo: no permitido sin revisarlo antes." }

$usuario = "$env:USERDOMAIN\$env:USERNAME"
# Interactiva: corre en tu sesión de Windows (Chrome necesita tu escritorio). Sin límite de tiempo.
$principal = New-ScheduledTaskPrincipal -UserId $usuario -LogonType Interactive -RunLevel Limited
$ajustes = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) `
    -MultipleInstances IgnoreNew

function Nueva-Tarea($nombre, $orden, $argumentos, $disparador, [switch]$SinParar) {
    $extra = if ($argumentos) { "-Argumentos " + (($argumentos | ForEach-Object { "'$_'" }) -join ",") } else { "" }
    $sp = if ($SinParar) { "-SinParar" } else { "" }
    $accion = New-ScheduledTaskAction -Execute "powershell.exe" -WorkingDirectory $repo `
        -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command `"& '$lanzador' -Orden $orden $extra $sp`""
    # -Command (no -File): con -File, PowerShell no arma la lista de -Argumentos y llega como un solo texto.
    Register-ScheduledTask -TaskPath $carpetaTareas -TaskName $nombre -Action $accion -Trigger $disparador `
        -Principal $principal -Settings $ajustes | Out-Null
    Write-Host "  $nombre"
}

function Cada($minutos, $desfaseMin = 0) {
    New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1 + $desfaseMin) `
        -RepetitionInterval (New-TimeSpan -Minutes $minutos)
}
$alIniciar = New-ScheduledTaskTrigger -AtLogOn -User $usuario

Write-Host "Creando tareas en $carpetaTareas :"
for ($n = 1; $n -le $lic; $n++) {
    Nueva-Tarea "descargador-licitaciones-$n" "descargar" @("--equipo", "licitaciones", "--agente", "$n") $alIniciar -SinParar
}
for ($n = 1; $n -le $ca; $n++) {
    Nueva-Tarea "descargador-compras_agiles-$n" "descargar" @("--equipo", "compras_agiles", "--agente", "$n") $alIniciar -SinParar
}
# Los analistas parten 15 a 20 minutos después que los descargadores, para que ya haya carpetas llenas.
for ($n = 1; $n -le $ana; $n++) {
    Nueva-Tarea "analista-$n" "analizar" @("--agente", "$n", "--retraso", "$(14 + $n * 2)") $alIniciar -SinParar
}
if ($jr -ge 1) { Nueva-Tarea "analista-jr" "analizar" @("--jr", "--retraso", "5") $alIniciar -SinParar }
for ($n = 2; $n -le $jr; $n++) {
    Nueva-Tarea "analista-jr$n" "analizar" @("--jr", "$n", "--retraso", "$(5 + $n)") $alIniciar -SinParar
}
Nueva-Tarea "elector" "elegir" @() (Cada 30)
Nueva-Tarea "publicador" "publicar" @() (Cada 60 15)
Nueva-Tarea "vigilante" "vigilar" @() (Cada 5 2)
Nueva-Tarea "reanudador" "reanudar" @() (Cada 30 4)
Nueva-Tarea "director" "dirigir" @() (Cada 60 45)
Nueva-Tarea "ordenador" "ordenar" @() (New-ScheduledTaskTrigger -Daily -At "06:30")

Write-Host ""
Write-Host "Listo. Los trabajadores parten al iniciar sesión en Windows. Para partir ahora:"
Write-Host "  Get-ScheduledTask -TaskPath '$carpetaTareas' | Start-ScheduledTask"
Write-Host "Para detener todo de inmediato: crea el archivo DETENER en la carpeta RadarBases."
