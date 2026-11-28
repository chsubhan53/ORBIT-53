#Requires -Version 5.1
[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"

$ProjectRoot = $PSScriptRoot
$Scanner     = Join-Path $ProjectRoot "modules\NetworkScanner.ps1"

try { $Host.UI.RawUI.WindowTitle = "ORBIT 53" } catch { }

try {
    if (-not (Test-Path -LiteralPath $Scanner)) {
        throw "Network Scanner module not found: $Scanner`nRe-run Install-ORBIT53.ps1 to repair the installation."
    }
    & $Scanner -ProjectRoot $ProjectRoot
}
catch {
    Write-Host ""
    Write-Host ("ORBIT 53 error: {0}" -f $_.Exception.Message) -ForegroundColor Red
    Read-Host "Press Enter to exit" | Out-Null
    exit 1
}
