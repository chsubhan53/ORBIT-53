#Requires -Version 5.1
$ErrorActionPreference = "Stop"

$Root = $PSScriptRoot
$Dashboard = Join-Path $Root "ORBIT53_Dashboard.py"
$Requirements = Join-Path $Root "requirements.txt"
$Launcher = Join-Path $Root "START-ORBIT53.bat"
$LegacyScrcpy = Join-Path $HOME "Downloads\scrcpy-win64-v5.0.1 (1)2\scrcpy-win64-v5.0.1"
$WingetPackages = Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Packages"

Write-Host "`n====================================" -ForegroundColor Cyan
Write-Host " ORBIT 53 COMPLETE WINDOWS SETUP" -ForegroundColor Cyan
Write-Host "====================================" -ForegroundColor Cyan

foreach ($File in @($Dashboard, $Requirements, $Launcher)) {
    if (!(Test-Path $File)) {
        throw "Required file missing: $File"
    }
}

function Find-OrbitTool {
    param([string]$Name)

    $cmd = Get-Command $Name -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }

    $dirs = @(
        (Join-Path $Root "tools"),
        $LegacyScrcpy,
        (Join-Path $HOME "Downloads"),
        $WingetPackages
    )

    foreach ($dir in $dirs) {
        if (!(Test-Path $dir)) { continue }

        $direct = Join-Path $dir $Name
        if (Test-Path $direct) { return $direct }

        $found = Get-ChildItem -Path $dir -Filter $Name -File -Recurse -ErrorAction SilentlyContinue |
            Select-Object -First 1

        if ($found) { return $found.FullName }
    }

    return $null
}

# Python 3.12 detection
$PythonExe = $null
$PythonPrefix = @()
$PyLauncher = Get-Command py -ErrorAction SilentlyContinue

if ($PyLauncher) {
    & $PyLauncher.Source -3.12 --version
    if ($LASTEXITCODE -eq 0) {
        $PythonExe = $PyLauncher.Source
        $PythonPrefix = @("-3.12")
    }
}

if (!$PythonExe) {
    $Candidates = @(
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
        "$env:ProgramFiles\Python312\python.exe"
    )

    foreach ($Candidate in $Candidates) {
        if (Test-Path $Candidate) {
            $PythonExe = $Candidate
            break
        }
    }
}

if (!$PythonExe) {
    $Winget = Get-Command winget -ErrorAction SilentlyContinue
    if (!$Winget) { throw "Python 3.12 aur winget nahi mile." }

    Write-Host "`nInstalling Python 3.12..." -ForegroundColor Yellow
    & $Winget.Source install --id Python.Python.3.12 --exact --silent --accept-package-agreements --accept-source-agreements

    if ($LASTEXITCODE -ne 0) { throw "Python installation failed." }

    $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" +
                [Environment]::GetEnvironmentVariable("Path","User")

    $PyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($PyLauncher) {
        & $PyLauncher.Source -3.12 --version
        if ($LASTEXITCODE -eq 0) {
            $PythonExe = $PyLauncher.Source
            $PythonPrefix = @("-3.12")
        }
    }

    if (!$PythonExe) { throw "Python install hua, lekin detect nahi hua. Terminal dobara khol kar setup chalayein." }
}

function Invoke-OrbitPython {
    param([string[]]$Arguments)

    & $PythonExe @PythonPrefix @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Python command failed: $($Arguments -join ' ')"
    }
}

Write-Host "`n===== PYTHON DEPENDENCIES =====" -ForegroundColor Cyan
Invoke-OrbitPython @("-m","pip","install","--upgrade","pip")
Invoke-OrbitPython @("-m","pip","install","-r",$Requirements)

# Required ADB and scrcpy
Write-Host "`n===== ANDROID MIRRORING TOOLS =====" -ForegroundColor Cyan

$Adb = Find-OrbitTool "adb.exe"
$Scrcpy = Find-OrbitTool "scrcpy.exe"

if (!$Adb -or !$Scrcpy) {
    $Winget = Get-Command winget -ErrorAction SilentlyContinue
    if (!$Winget) {
        throw "ADB/scrcpy missing hain aur winget available nahi. Required tools install nahi ho sake."
    }

    Write-Host "Installing official scrcpy package (includes ADB dependencies)..." -ForegroundColor Yellow

    & $Winget.Source install --exact --id Genymobile.scrcpy --silent --accept-package-agreements --accept-source-agreements

    if ($LASTEXITCODE -ne 0) {
        throw "scrcpy/ADB installation failed. Error check karein aur installer dobara chalayein."
    }

    $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" +
                [Environment]::GetEnvironmentVariable("Path","User")

    $Adb = Find-OrbitTool "adb.exe"
    $Scrcpy = Find-OrbitTool "scrcpy.exe"
}

if (!$Adb) { throw "ADB executable verify nahi hua. Setup incomplete." }
if (!$Scrcpy) { throw "scrcpy executable verify nahi hua. Setup incomplete." }

Write-Host "ADB: $Adb" -ForegroundColor Green
Write-Host "scrcpy: $Scrcpy" -ForegroundColor Green

Write-Host "`n===== TOOL VERSION CHECK =====" -ForegroundColor Cyan

& $Adb version
if ($LASTEXITCODE -ne 0) { throw "ADB version check failed." }

& $Scrcpy --version
if ($LASTEXITCODE -ne 0) { throw "scrcpy version check failed." }

Write-Host "`n===== DASHBOARD SYNTAX =====" -ForegroundColor Cyan
Invoke-OrbitPython @("-m","py_compile",$Dashboard)

# Resolve the actual Python executable and its hidden-window version
$ResolveArgs = @()
$ResolveArgs += $PythonPrefix
$ResolveArgs += "-c"
$ResolveArgs += "import sys; print(sys.executable)"

$ActualPython = (& $PythonExe @ResolveArgs | Select-Object -Last 1).Trim()
if ($LASTEXITCODE -ne 0 -or !(Test-Path $ActualPython)) {
    throw "Actual Python executable resolve nahi hua."
}

$Pythonw = Join-Path (Split-Path $ActualPython) "pythonw.exe"
if (!(Test-Path $Pythonw)) {
    throw "pythonw.exe nahi mila: $Pythonw"
}

# Create hidden GUI launcher
$VbsPath = Join-Path $Root "START-ORBIT53.vbs"

$VbsContent = @"
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = "$($Root.Replace('"','""'))"
python = "$($Pythonw.Replace('"','""'))"
script = "$($Dashboard.Replace('"','""'))"
cmd = Chr(34) & python & Chr(34) & " " & Chr(34) & script & Chr(34)
sh.Run cmd, 0, False
"@

Set-Content -Path $VbsPath -Value $VbsContent -Encoding ASCII

# Desktop shortcut opens the hidden launcher
$Desktop = [Environment]::GetFolderPath("Desktop")
$ShortcutPath = Join-Path $Desktop "ORBIT 53.lnk"
$WScript = Join-Path $env:WINDIR "System32\wscript.exe"

$Shell = New-Object -ComObject WScript.Shell
$Shortcut = $Shell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $WScript
$Shortcut.Arguments = "`"$VbsPath`""
$Shortcut.WorkingDirectory = $Root
$Shortcut.Description = "ORBIT 53 Android Control and Screen Mirroring"
$Shortcut.Save()

Write-Host "Hidden GUI launcher created: $VbsPath" -ForegroundColor Green
Write-Host "Desktop shortcut updated." -ForegroundColor Green

Write-Host "`n====================================" -ForegroundColor Green
Write-Host "ORBIT 53 COMPLETE SETUP SUCCESSFUL" -ForegroundColor Green
Write-Host "Python: READY" -ForegroundColor Green
Write-Host "ADB: READY" -ForegroundColor Green
Write-Host "scrcpy: READY" -ForegroundColor Green
Write-Host "Screen mirroring dependencies: READY" -ForegroundColor Green
Write-Host "====================================" -ForegroundColor Green

$Answer = Read-Host "ORBIT 53 abhi launch karna hai? (Y/N)"
if ($Answer -match '^(Y|YES)$') {
    Start-Process -FilePath (Join-Path $env:WINDIR "System32\wscript.exe") -ArgumentList "`"$VbsPath`"" -WorkingDirectory $Root
}
