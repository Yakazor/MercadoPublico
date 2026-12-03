# Lanza un trabajador del bot de bases. Con -SinParar, si el proceso se cae espera 1 minuto y lo vuelve a lanzar.
# Lo usan las tareas del Programador de tareas que crea instalar_tareas.ps1.
param(
    [Parameter(Mandatory = $true)][string]$Orden,
    [string[]]$Argumentos = @(),
    [switch]$SinParar
)

$repo = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $repo
$python = Join-Path $repo ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { $python = "py" }
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"

do {
    if ($python -eq "py") {
        & py -3.12 scripts\bot_bases.py $Orden @Argumentos
    } else {
        & $python scripts\bot_bases.py $Orden @Argumentos
    }
    $codigo = $LASTEXITCODE
    if ($codigo -eq 3) { break }   # trabajador no habilitado en config.yaml: no insistir
    if ($SinParar) { Start-Sleep -Seconds 60 }
} while ($SinParar)
exit $codigo
