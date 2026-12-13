<#
.SYNOPSIS
  Install accentfix for the current user on Windows.

.DESCRIPTION
  - installs the accentfix Python package (pip --user) from this folder
  - writes %APPDATA%\accentfix\accentfix.ini (hotkey, python path)
  - copies windows\accentfix.ahk into your Startup folder and starts it
  Needs Python 3.8+ and AutoHotkey v2.

.PARAMETER Hotkey
  AutoHotkey hotkey, default ^!t (Ctrl+Alt+T). ^ Ctrl, ! Alt, + Shift, # Win.

.PARAMETER Lang
  Language code, default tr. See: python -m accentfix --list-languages

.PARAMETER InstallAutoHotkey
  Install AutoHotkey v2 with winget if it is missing.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\install_windows.ps1
  powershell -ExecutionPolicy Bypass -File .\install_windows.ps1 -Hotkey "^!y"
#>
param(
    [string]$Hotkey = "^!t",
    [string]$Lang = "tr",
    [switch]$InstallAutoHotkey
)
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path

function Find-Python {
    # The py launcher first; then python.exe, skipping the Microsoft Store stub
    # (WindowsApps\python.exe), which only opens the Store.
    $candidates = @()
    if (Get-Command py -ErrorAction SilentlyContinue) { $candidates += ,@("py", "-3") }
    foreach ($c in Get-Command python, python3 -All -ErrorAction SilentlyContinue) {
        if ($c.Source -notlike "*\WindowsApps\*") { $candidates += ,@($c.Source) }
    }
    foreach ($cand in $candidates) {
        try {
            $exe = $cand[0]; $rest = @($cand | Select-Object -Skip 1)
            $out = & $exe @rest -c "import sys; print(sys.executable); print(int(sys.version_info >= (3, 8)))" 2>$null
            if ($LASTEXITCODE -eq 0 -and $out.Count -ge 2 -and $out[1] -eq "1") { return $out[0] }
        } catch { }
    }
    return $null
}

Write-Host "1. Python" -ForegroundColor Cyan
$python = Find-Python
if (-not $python) {
    Write-Host "  Python 3.8+ not found. Install it with:  winget install Python.Python.3.12" -ForegroundColor Red
    Write-Host "  (or from https://www.python.org/downloads/), then run this script again."
    exit 1
}
Write-Host "  [ok] $python"

& $python -m pip install --user --upgrade --quiet "$here"
if ($LASTEXITCODE -ne 0) { throw "pip install failed" }
Write-Host "  [ok] accentfix installed"

# Round-trip test through stdin/stdout, as the AHK script does it.
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = $python
$psi.Arguments = "-X utf8 -m accentfix --lang tr --stdin"
$psi.UseShellExecute = $false
$psi.RedirectStandardInput = $true
$psi.RedirectStandardOutput = $true
$psi.StandardOutputEncoding = [System.Text.UTF8Encoding]::new($false)
$psi.CreateNoWindow = $true
$p = [System.Diagnostics.Process]::Start($psi)
# Non-ASCII built from code points: Windows PowerShell 5.1 reads a .ps1
# without a BOM in the ANSI code page.
function U([int[]]$cps) { -join ($cps | ForEach-Object { [char]$_ }) }
$input_text = "cocuk gunes isigi, zaten do" + (U 0x011F) + "ru"
$bytes = [System.Text.UTF8Encoding]::new($false).GetBytes($input_text)
$p.StandardInput.BaseStream.Write($bytes, 0, $bytes.Length)
$p.StandardInput.Close()
$result = $p.StandardOutput.ReadToEnd()
$p.WaitForExit()
$expected = (U 0xE7) + "ocuk g" + (U 0xFC) + "ne" + (U 0x15F) + " " + (U 0x131,0x15F,0x131,0x11F,0x131) + ", zaten do" + (U 0x11F) + "ru"
if ($result -ceq $expected) {
    Write-Host "  [ok] test: '$result'"
} else {
    Write-Host "  [warn] test gave '$result', expected '$expected'" -ForegroundColor Yellow
}

Write-Host "2. AutoHotkey v2" -ForegroundColor Cyan
$ahkPaths = @(
    "$env:ProgramFiles\AutoHotkey\v2\AutoHotkey64.exe",
    "$env:ProgramFiles\AutoHotkey\v2\AutoHotkey.exe",
    "$env:LOCALAPPDATA\Programs\AutoHotkey\v2\AutoHotkey64.exe"
)
$ahk = $ahkPaths | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $ahk -and $InstallAutoHotkey) {
    winget install --id AutoHotkey.AutoHotkey -e --accept-source-agreements
    $ahk = $ahkPaths | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if ($ahk) {
    Write-Host "  [ok] $ahk"
} else {
    Write-Host "  AutoHotkey v2 not found. Install it with:" -ForegroundColor Yellow
    Write-Host "    winget install AutoHotkey.AutoHotkey"
    Write-Host "  (or rerun this script with -InstallAutoHotkey), then log out and back in."
}

Write-Host "3. Config and Startup" -ForegroundColor Cyan
$configDir = Join-Path $env:APPDATA "accentfix"
New-Item -ItemType Directory -Force -Path $configDir | Out-Null
$ini = Join-Path $configDir "accentfix.ini"
# UTF-16 with BOM: what IniRead reads correctly for any user name / path.
@"
[accentfix]
Hotkey=$Hotkey
Lang=$Lang
Python=$python
CopyTimeout=0.6
PasteDelay=300
"@ | Set-Content -Path $ini -Encoding Unicode
Write-Host "  [ok] $ini"

$startup = [Environment]::GetFolderPath("Startup")
$target = Join-Path $startup "accentfix.ahk"
Copy-Item -Force (Join-Path $here "windows\accentfix.ahk") $target
Write-Host "  [ok] $target"

if ($ahk) {
    Start-Process -FilePath $ahk -ArgumentList "`"$target`""
    Write-Host "  [ok] started; look for the green H icon in the tray"
}

Write-Host ""
Write-Host "Done. Select some text (e.g. 'cocuk gunes isigi') and press $Hotkey."
Write-Host "To change the hotkey: edit Hotkey= in $ini, then right-click the tray icon -> Reload Script."
