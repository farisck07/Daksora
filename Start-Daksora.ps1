param(
    [switch]$Setup,
    [switch]$CreateSuperuser,
    [switch]$DemoData,
    [switch]$Lan,
    [int]$Port = 8000
)

$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Test-Path 'Daksora_resort\settings.py')) {
    throw 'The Daksora_resort folder is missing. Extract the complete corrected Daksora project and keep its internal folder names.'
}
$env:DJANGO_SETTINGS_MODULE = 'Daksora_resort.settings'
$PythonExe = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$NeedsInstall = $Setup.IsPresent

if (-not (Test-Path $PythonExe)) {
    Write-Host 'Creating the Python environment...'
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3 -m venv .venv
    } elseif (Get-Command python -ErrorAction SilentlyContinue) {
        & python -m venv .venv
    } else {
        throw 'Install Python 3.12 or later, reopen VS Code, and run this script again.'
    }
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the Python environment.' }
    $NeedsInstall = $true
}

function Invoke-ProjectPython {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$PythonArgs)
    & $PythonExe @PythonArgs
    if ($LASTEXITCODE -ne 0) { throw "Python command failed: $($PythonArgs -join ' ')" }
}

if ($NeedsInstall) {
    Invoke-ProjectPython -m pip install --upgrade pip
    Invoke-ProjectPython -m pip install -r requirements.txt
}
if (-not (Test-Path '.env')) { Copy-Item '.env.example' '.env' }
if (Test-Path 'db.sqlite3') {
    $BackupName = 'db.sqlite3.bak-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
    Copy-Item 'db.sqlite3' $BackupName
    Write-Host "Database backup: $BackupName"
}
Invoke-ProjectPython manage.py migrate --noinput
if ($DemoData) {
    Invoke-ProjectPython manage.py seed_daksora --demo
} else {
    Invoke-ProjectPython manage.py seed_daksora
}
Invoke-ProjectPython manage.py seed_packages
Invoke-ProjectPython manage.py check
if ($CreateSuperuser) { Invoke-ProjectPython manage.py createsuperuser }

$BindAddress = '127.0.0.1'
if ($Lan) {
    $BindAddress = '0.0.0.0'
    $LocalAddresses = @(Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike '169.254.*' } | Select-Object -ExpandProperty IPAddress)
    $env:DJANGO_ALLOWED_HOSTS = (@('localhost', '127.0.0.1', '[::1]') + $LocalAddresses | Select-Object -Unique) -join ','
    Write-Host 'LAN testing enabled. Use your computer Wi-Fi IPv4 address in the mobile API_BASE_URL.'
}
Write-Host "Daksora: http://127.0.0.1:$Port/"
Write-Host "Admin:   http://127.0.0.1:$Port/admin/"
Write-Host 'Press Ctrl+C to stop. This is a local development server.'
Invoke-ProjectPython manage.py runserver "${BindAddress}:$Port"
