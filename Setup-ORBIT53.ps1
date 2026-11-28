#Requires -Version 5.1
$ErrorActionPreference = "Stop"

$Root = $PSScriptRoot
$Dashboard = Join-Path $Root "ORBIT53_Dashboard.py"
$Requirements = Join-Path $Root "requirements.txt"
$Launcher = Join-Path $Root "START-ORBIT53.bat"

Write-Host "`n====================================" -ForegroundColor Cyan
Write-Host "       ORBIT 53 AUTOMATIC SETUP" -ForegroundColor Cyan
Write-Host "====================================" -ForegroundColor Cyan

foreach ($File in @($Dashboard, $Requirements, $Launcher)) {
    if (!(Test-Path $File)) {
        throw "Required file missing: $File"
    }
}

# Find Python 3.12
$PythonMode = $null
$PythonExe = $null
$PyCommand = Get-Command py -ErrorAction SilentlyContinue

if ($PyCommand) {
    & $PyCommand.Source -3.12 --version
    if ($LASTEXITCODE -eq 0) {
        $PythonMode = "launcher"
    }
}

# If Python is missing, try installing it with winget
if (!$PythonMode) {
    $Winget = Get-Command winget -ErrorAction SilentlyContinue

    if (!$Winget) {
        throw "Python 3.12 aur winget nahi mila. Python 3.12 install karein, phir installer dobara chalayein."
    }

    Write-Host "`nPython 3.12 nahi mila. winget se install kar rahe hain..." -ForegroundColor Yellow

    & $Winget.Source install --id Python.Python.3.12 --exact --silent --accept-package-agreements --accept-source-agreements

    if ($LASTEXITCODE -ne 0) {
        throw "Python installation unsuccessful. Python 3.12 manually install karke installer dobara chalayein."
    }

    # Refresh PATH for this PowerShell process
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" +
                [Environment]::GetEnvironmentVariable("Path", "User")

    $PyCommand = Get-Command py -ErrorAction SilentlyContinue
    if ($PyCommand) {
        & $PyCommand.Source -3.12 --version
        if ($LASTEXITCODE -eq 0) {
            $PythonMode = "launcher"
        }
    }

    # Check common per-user Python installation location
    if (!$PythonMode) {
        $Candidates = @(
            "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
            "$env:ProgramFiles\Python312\python.exe"
        )

        foreach ($Candidate in $Candidates) {
            if (Test-Path $Candidate) {
                $PythonExe = $Candidate
                $PythonMode = "direct"
                break
            }
        }
    }
}

if (!$PythonMode) {
    throw "Python install hua ho sakta hai, lekin current session mein detect nahi hua. PowerShell band karke installer dobara chalayein."
}

function Invoke-OrbitPython {
    param([string[]]$Arguments)

    if ($PythonMode -eq "launcher") {
        & $PyCommand.Source -3.12 @Arguments
    } else {
        & $PythonExe @Arguments
    }

    if ($LASTEXITCODE -ne 0) {
        throw "Python command failed: $($Arguments -join ' ')"
    }
}

Write-Host "`nPython ready. Installing dependencies..." -ForegroundColor Cyan

Invoke-OrbitPython @("-m", "pip", "install", "--upgrade", "pip")
Invoke-OrbitPython @("-m", "pip", "install", "-r", $Requirements)

Write-Host "`nChecking dashboard syntax..." -ForegroundColor Cyan
Invoke-OrbitPython @("-m", "py_compile", $Dashboard)

# Create Desktop shortcut
$Desktop = [Environment]::GetFolderPath("Desktop")
$ShortcutPath = Join-Path $Desktop "ORBIT 53.lnk"

$Shell = New-Object -ComObject WScript.Shell
$Shortcut = $Shell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $Launcher
$Shortcut.WorkingDirectory = $Root
$Shortcut.Description = "Launch ORBIT 53 Desktop Dashboard"
$Shortcut.Save()

Write-Host "`n====================================" -ForegroundColor Green
Write-Host "ORBIT 53 SETUP COMPLETED!" -ForegroundColor Green
Write-Host "Desktop shortcut created." -ForegroundColor Green
Write-Host "====================================" -ForegroundColor Green

$Answer = Read-Host "ORBIT 53 abhi launch karna hai? (Y/N)"
if ($Answer -match '^(Y|YES)$') {
    Start-Process -FilePath $Launcher -WorkingDirectory $Root
}
