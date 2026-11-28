#Requires -Version 5.1
<#
.SYNOPSIS
    ORBIT 53 - Installer for the Wireless Control Center (Network Scanner module).

.DESCRIPTION
    Creates / updates the ORBIT 53 project structure:
        ORBIT 53\
            ORBIT53.ps1              (launcher)
            modules\NetworkScanner.ps1
            backups\                 (timestamped backups of replaced files)
            data\                    (scan reports: CSV + JSON)
            logs\                    (daily log files)

    Safe to re-run: existing files are backed up first, new files are
    syntax-checked before they replace anything, and old backups are pruned.

.PARAMETER ProjectPath
    Target folder. Default: Desktop\ORBIT 53

.PARAMETER KeepBackups
    How many backups to keep per file. Default: 10

.EXAMPLE
    .\Install-ORBIT53.ps1
.EXAMPLE
    .\Install-ORBIT53.ps1 -ProjectPath "D:\Tools\ORBIT 53" -KeepBackups 5
#>
[CmdletBinding()]
param(
    [string]$ProjectPath = (Join-Path $env:USERPROFILE "Desktop\ORBIT 53"),
    [ValidateRange(1, 100)]
    [int]$KeepBackups = 10
)

$ErrorActionPreference = "Stop"
$InstallerVersion = "2.0.0"

# ----------------------------------------------------------------------------
# Embedded module: NetworkScanner.ps1
# ----------------------------------------------------------------------------
$ScannerCode = @'
<#
    ORBIT 53 - Network Scanner module
    Features: network details, device discovery (ping sweep + ARP cache),
    hostname lookup, MAC analysis, new-device detection, scan history,
    CSV/JSON export, logging.
#>
[CmdletBinding()]
param(
    [string]$ProjectRoot = (Split-Path $PSScriptRoot -Parent)
)

$ErrorActionPreference = "Stop"

# ------------------------------- Configuration ------------------------------
$script:AppName    = "ORBIT 53"
$script:AppVersion = "2.0.0"
$script:Config = @{
    PingTimeoutMs = 500      # per-host ping timeout
    BatchSize     = 128      # pings sent in parallel per batch
    MaxScanHosts  = 1022     # largest subnet (/22) that gets an active sweep
    DnsTimeoutMs  = 2500     # reverse-DNS wait time
    KeepScans     = 30       # number of scan reports to keep
}
$script:DataDir = Join-Path $ProjectRoot "data"
$script:LogDir  = Join-Path $ProjectRoot "logs"
$script:OuiFile = Join-Path $script:DataDir "oui.csv"   # optional: Prefix,Vendor

New-Item -ItemType Directory -Force -Path $script:DataDir, $script:LogDir | Out-Null

# --------------------------------- Logging ----------------------------------
function Write-Log {
    param(
        [Parameter(Mandatory)][string]$Message,
        [ValidateSet("INFO", "WARN", "ERROR")][string]$Level = "INFO"
    )
    try {
        $file = Join-Path $script:LogDir ("orbit53-{0}.log" -f (Get-Date -Format "yyyyMMdd"))
        $line = "{0} [{1}] {2}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Level, $Message
        Add-Content -Path $file -Value $line -Encoding UTF8
    }
    catch { }   # logging must never break the app
}

# ------------------------------------ UI ------------------------------------
function Write-Header {
    param([string]$Title)
    Clear-Host
    Write-Host "========================================================" -ForegroundColor Cyan
    Write-Host ("  {0}  v{1}" -f $script:AppName, $script:AppVersion) -ForegroundColor Cyan
    Write-Host ("  {0}" -f $Title)
    Write-Host "========================================================" -ForegroundColor Cyan
    Write-Host ""
}

function Write-KeyValue {
    param([string]$Key, [string]$Value, [string]$Color = "White")
    Write-Host ("  {0,-16}: " -f $Key) -NoNewline
    Write-Host $Value -ForegroundColor $Color
}

function Wait-ForKey {
    Write-Host ""
    [void](Read-Host "Press Enter to continue")
}

# --------------------------- IPv4 helper functions ---------------------------
function ConvertTo-IPv4Number {
    param([Parameter(Mandatory)][string]$Address)
    $b = [System.Net.IPAddress]::Parse($Address).GetAddressBytes()
    return ([int64]$b[0] * 16777216) + ([int64]$b[1] * 65536) + ([int64]$b[2] * 256) + [int64]$b[3]
}

function ConvertFrom-IPv4Number {
    param([Parameter(Mandatory)][int64]$Number)
    return "{0}.{1}.{2}.{3}" -f (($Number -shr 24) -band 255), (($Number -shr 16) -band 255), (($Number -shr 8) -band 255), ($Number -band 255)
}

function ConvertFrom-PrefixLength {
    param([Parameter(Mandatory)][int]$Prefix)
    if ($Prefix -le 0) { return "0.0.0.0" }
    $mask = ([int64]4294967295 -shl (32 - $Prefix)) -band 4294967295
    return ConvertFrom-IPv4Number $mask
}

# ------------------------------ Network details ------------------------------
function Get-WifiDetails {
    $d = [ordered]@{ SSID = "N/A"; Signal = "N/A"; Radio = "N/A"; Auth = "N/A" }
    try {
        $out = netsh wlan show interfaces 2>$null
        foreach ($l in $out) {
            if     ($l -match '^\s*SSID\s*:\s*(.+)$')           { $d.SSID   = $Matches[1].Trim() }
            elseif ($l -match '^\s*Signal\s*:\s*(.+)$')         { $d.Signal = $Matches[1].Trim() }
            elseif ($l -match '^\s*Radio type\s*:\s*(.+)$')     { $d.Radio  = $Matches[1].Trim() }
            elseif ($l -match '^\s*Authentication\s*:\s*(.+)$') { $d.Auth   = $Matches[1].Trim() }
        }
    }
    catch { Write-Log "Wi-Fi query failed: $($_.Exception.Message)" "WARN" }
    return [pscustomobject]$d
}

function Get-CurrentNetwork {
    $config = Get-NetIPConfiguration -ErrorAction SilentlyContinue |
        Where-Object { $_.IPv4DefaultGateway -and $_.NetAdapter.Status -eq "Up" } |
        Select-Object -First 1

    if (-not $config) {
        throw "No active network with an IPv4 gateway was found. Connect to Wi-Fi or Ethernet and try again."
    }

    $ipInfo = Get-NetIPAddress -InterfaceIndex $config.InterfaceIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object { $_.IPAddress -notlike "169.254.*" -and $_.IPAddress -ne "127.0.0.1" } |
        Select-Object -First 1

    if (-not $ipInfo) {
        throw "The active adapter has no valid IPv4 address."
    }

    $adapter = $config.NetAdapter
    $isWifi  = ($adapter.PhysicalMediaType -match "802\.11") -or ($adapter.InterfaceDescription -match "Wireless|Wi-?Fi|802\.11")
    $wifi    = if ($isWifi) { Get-WifiDetails } else { $null }
    $dns     = @($config.DNSServer | Where-Object { $_.AddressFamily -eq 2 } | ForEach-Object { $_.ServerAddresses }) -join ", "

    $prefix  = [int]$ipInfo.PrefixLength
    $ipNum   = ConvertTo-IPv4Number $ipInfo.IPAddress
    $block   = [int64][math]::Pow(2, 32 - $prefix)
    $netNum  = $ipNum - ($ipNum % $block)

    [pscustomobject]@{
        AdapterName    = $adapter.Name
        AdapterDesc    = $adapter.InterfaceDescription
        ConnectionType = $(if ($isWifi) { "Wi-Fi" } else { "Ethernet / Other" })
        LinkSpeed      = $adapter.LinkSpeed
        AdapterMac     = ([string]$adapter.MacAddress).Replace("-", ":")
        SSID           = $(if ($wifi) { $wifi.SSID } else { "N/A (wired)" })
        Signal         = $(if ($wifi) { $wifi.Signal } else { "N/A" })
        Radio          = $(if ($wifi) { $wifi.Radio } else { "N/A" })
        Auth           = $(if ($wifi) { $wifi.Auth } else { "N/A" })
        IPv4           = $ipInfo.IPAddress
        PrefixLength   = $prefix
        SubnetMask     = ConvertFrom-PrefixLength $prefix
        NetworkAddress = ConvertFrom-IPv4Number $netNum
        Gateway        = [string]$config.IPv4DefaultGateway.NextHop
        Dns            = $dns
        InterfaceIndex = $config.InterfaceIndex
        NetworkNumber  = $netNum
        BlockSize      = $block
    }
}

function Show-NetworkInfo {
    Write-Header "NETWORK DETAILS"
    try {
        $net = Get-CurrentNetwork
        Write-KeyValue "Connection"  $net.ConnectionType
        Write-KeyValue "Network"     $net.SSID "White"
        if ($net.ConnectionType -eq "Wi-Fi") {
            Write-KeyValue "Signal"   $net.Signal
            Write-KeyValue "Radio"    $net.Radio
            Write-KeyValue "Security" $net.Auth
        }
        Write-KeyValue "Adapter"     $net.AdapterName
        Write-KeyValue "Description" $net.AdapterDesc
        Write-KeyValue "Link speed"  $net.LinkSpeed
        Write-KeyValue "MAC address" $net.AdapterMac
        Write-Host ""
        Write-KeyValue "Laptop IPv4" $net.IPv4 "Green"
        Write-KeyValue "Subnet"      ("{0}/{1}  ({2})" -f $net.NetworkAddress, $net.PrefixLength, $net.SubnetMask)
        Write-KeyValue "Gateway"     $net.Gateway "Green"
        Write-KeyValue "DNS servers" $(if ($net.Dns) { $net.Dns } else { "N/A" })
        Write-Log "Network details viewed ($($net.IPv4) via $($net.AdapterName))"
    }
    catch {
        Write-Host ("  ERROR: {0}" -f $_.Exception.Message) -ForegroundColor Red
        Write-Log $_.Exception.Message "ERROR"
    }
}

# ------------------------------ Discovery engine ------------------------------
function Invoke-PingSweep {
    param(
        [Parameter(Mandatory)][string[]]$Addresses,
        [int]$TimeoutMs = 500,
        [int]$BatchSize = 128
    )

    $alive = @{}
    $total = $Addresses.Count

    for ($offset = 0; $offset -lt $total; $offset += $BatchSize) {
        $end   = [Math]::Min($offset + $BatchSize, $total) - 1
        $batch = @($Addresses[$offset..$end])
        $pings = @()
        $tasks = @()

        foreach ($address in $batch) {
            $p = New-Object System.Net.NetworkInformation.Ping
            $pings += $p
            $tasks += $p.SendPingAsync($address, $TimeoutMs)
        }

        try { [void][System.Threading.Tasks.Task]::WaitAll([System.Threading.Tasks.Task[]]$tasks, $TimeoutMs + 1500) } catch { }

        for ($i = 0; $i -lt $tasks.Count; $i++) {
            if ($tasks[$i].Status -eq "RanToCompletion" -and $tasks[$i].Result.Status -eq "Success") {
                $alive[$batch[$i]] = [int]$tasks[$i].Result.RoundtripTime
            }
        }

        foreach ($p in $pings) { try { $p.Dispose() } catch { } }

        $done = [Math]::Min($offset + $BatchSize, $total)
        Write-Progress -Activity "Scanning network" -Status ("{0} / {1} addresses" -f $done, $total) -PercentComplete ([int](($done / $total) * 100))
    }

    Write-Progress -Activity "Scanning network" -Completed
    return $alive
}

function Resolve-Hostnames {
    param([string[]]$Addresses, [int]$TimeoutMs = 2500)

    $map   = @{}
    $items = @()

    foreach ($address in $Addresses) {
        try { $items += [pscustomobject]@{ Address = $address; Task = [System.Net.Dns]::GetHostEntryAsync($address) } } catch { }
    }

    if ($items.Count -gt 0) {
        try { [void][System.Threading.Tasks.Task]::WaitAll([System.Threading.Tasks.Task[]]@($items.Task), $TimeoutMs) } catch { }
    }

    foreach ($item in $items) {
        if ($item.Task.Status -eq "RanToCompletion" -and $item.Task.Result.HostName) {
            $map[$item.Address] = $item.Task.Result.HostName
        }
    }
    return $map
}

function Import-OuiTable {
    $table = @{}
    if (Test-Path -LiteralPath $script:OuiFile) {
        try {
            foreach ($row in (Import-Csv -Path $script:OuiFile)) {
                if ($row.Prefix) { $table[($row.Prefix.ToUpper() -replace "[^0-9A-F]", "")] = $row.Vendor }
            }
        }
        catch { Write-Log "OUI table could not be loaded: $($_.Exception.Message)" "WARN" }
    }
    return $table
}

function Test-RandomizedMac {
    param([string]$Mac)
    if ($Mac -notmatch "^[0-9A-Fa-f]{2}[:-]") { return $false }
    $firstByte = [Convert]::ToInt32($Mac.Substring(0, 2), 16)
    return (($firstByte -band 2) -eq 2)     # locally administered bit => private/random MAC
}

function Get-DeviceType {
    param([string]$IP, [string]$Hostname, [string]$Mac, [string]$Gateway, [string]$SelfIP)

    if ($IP -eq $SelfIP)  { return "This PC" }
    if ($IP -eq $Gateway) { return "Router / Gateway" }

    if ($Hostname -match "(?i)android|galaxy|redmi|xiaomi|oppo|vivo|realme|pixel|oneplus|infinix|tecno") { return "Android phone (likely)" }
    if ($Hostname -match "(?i)iphone|ipad")                       { return "Apple iPhone/iPad (likely)" }
    if ($Hostname -match "(?i)macbook|imac")                      { return "Apple Mac (likely)" }
    if ($Hostname -match "(?i)^desktop-|^laptop-|^pc-")           { return "Windows PC (likely)" }
    if ($Hostname -match "(?i)printer|epson|laserjet|officejet")  { return "Printer (likely)" }
    if ($Hostname -match "(?i)(^|[-_.])tv([-_.]|$)|roku|chromecast|bravia") { return "TV / Streaming (likely)" }

    if (Test-RandomizedMac $Mac) { return "Phone / tablet (private MAC, likely)" }
    return "Unknown"
}

function Invoke-DeviceDiscovery {
    $net = Get-CurrentNetwork
    Write-Header "DEVICE DISCOVERY"
    Write-KeyValue "Network" $net.SSID
    Write-KeyValue "Your IP" $net.IPv4 "Green"
    Write-KeyValue "Subnet"  ("{0}/{1}" -f $net.NetworkAddress, $net.PrefixLength)
    Write-Host ""

    Write-Log ("Scan started on {0}/{1}" -f $net.NetworkAddress, $net.PrefixLength)

    $hostCount     = $net.BlockSize - 2
    $broadcastNum  = $net.NetworkNumber + $net.BlockSize - 1
    $alive         = @{}

    if ($hostCount -gt $script:Config.MaxScanHosts) {
        Write-Host "  Network is large ($hostCount hosts). Active sweep skipped for safety;" -ForegroundColor Yellow
        Write-Host "  showing devices from the system neighbor cache only." -ForegroundColor Yellow
        Write-Host ""
    }
    elseif ($hostCount -gt 0) {
        $addresses = New-Object System.Collections.Generic.List[string]
        for ($n = $net.NetworkNumber + 1; $n -lt $broadcastNum; $n++) {
            $a = ConvertFrom-IPv4Number $n
            if ($a -ne $net.IPv4) { $addresses.Add($a) }
        }
        $alive = Invoke-PingSweep -Addresses $addresses.ToArray() -TimeoutMs $script:Config.PingTimeoutMs -BatchSize $script:Config.BatchSize
    }

    # ARP / neighbor cache (also catches devices that block ping)
    $neighbors = @(Get-NetNeighbor -InterfaceIndex $net.InterfaceIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object {
            $_.State -notin @("Unreachable", "Incomplete") -and
            $_.IPAddress -ne $net.IPv4 -and
            (ConvertTo-IPv4Number $_.IPAddress) -gt $net.NetworkNumber -and
            (ConvertTo-IPv4Number $_.IPAddress) -lt $broadcastNum
        })

    $allAddresses = @($alive.Keys) + @($neighbors | ForEach-Object { $_.IPAddress }) | Sort-Object -Unique
    $names        = Resolve-Hostnames -Addresses @($allAddresses) -TimeoutMs $script:Config.DnsTimeoutMs
    $oui          = Import-OuiTable

    # previous scan for new-device detection
    $previous = Get-ChildItem -Path $script:DataDir -Filter "NetworkScan-*.csv" -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    $prevMacs = @(); $prevIps = @()
    if ($previous) {
        $prevRows = @(Import-Csv -Path $previous.FullName)
        $prevMacs = @($prevRows | Where-Object { $_.MAC -match ":" } | ForEach-Object { $_.MAC })
        $prevIps  = @($prevRows | ForEach-Object { $_.IPAddress })
    }

    $results = New-Object System.Collections.Generic.List[object]

    # this PC first
    $results.Add([pscustomobject]@{
        IPAddress = $net.IPv4; Hostname = $env:COMPUTERNAME; MAC = $net.AdapterMac; Vendor = "-"
        DeviceType = "This PC"; Status = "Local"; LatencyMs = "-"; Notes = ""
    })

    foreach ($address in $allAddresses) {
        $neighbor = $neighbors | Where-Object { $_.IPAddress -eq $address } | Select-Object -First 1
        $mac = "Not available"
        if ($neighbor -and $neighbor.LinkLayerAddress) { $mac = ([string]$neighbor.LinkLayerAddress).Replace("-", ":").ToUpper() }

        $vendor = "Unknown"
        if ($mac -match ":") {
            $key = ($mac -replace ":", "").Substring(0, 6)
            if ($oui.ContainsKey($key)) { $vendor = $oui[$key] }
            elseif (Test-RandomizedMac $mac) { $vendor = "Private/random MAC" }
        }

        $hostname = if ($names.ContainsKey($address)) { $names[$address] } else { "-" }
        $isAlive  = $alive.ContainsKey($address)
        $isNew    = $false
        if ($previous) {
            $isNew = if ($mac -match ":") { $prevMacs -notcontains $mac } else { $prevIps -notcontains $address }
        }

        $results.Add([pscustomobject]@{
            IPAddress  = $address
            Hostname   = $hostname
            MAC        = $mac
            Vendor     = $vendor
            DeviceType = Get-DeviceType -IP $address -Hostname $hostname -Mac $mac -Gateway $net.Gateway -SelfIP $net.IPv4
            Status     = $(if ($isAlive) { "Online" } else { "Seen in ARP cache" })
            LatencyMs  = $(if ($isAlive) { $alive[$address] } else { "-" })
            Notes      = $(if ($isNew) { "NEW" } else { "" })
        })
    }

    $sorted = $results | Sort-Object { ConvertTo-IPv4Number $_.IPAddress }

    Write-Header "SCAN RESULTS"
    Write-KeyValue "Network" $net.SSID
    Write-KeyValue "Your IP" $net.IPv4 "Green"
    Write-Host ""

    $remote = @($sorted | Where-Object { $_.Status -ne "Local" })
    if ($remote.Count -eq 0) {
        Write-Host "  No other devices detected yet." -ForegroundColor Yellow
        Write-Host "  Some devices ignore ping; being undetected does not mean they are offline."
    }
    else {
        $sorted | Format-Table IPAddress, Hostname, MAC, Vendor, DeviceType, Status, LatencyMs, Notes -AutoSize -Wrap

        $stamp   = Get-Date -Format "yyyyMMdd-HHmmss"
        $csvFile = Join-Path $script:DataDir "NetworkScan-$stamp.csv"
        $jsonFile = Join-Path $script:DataDir "NetworkScan-$stamp.json"
        $sorted | Export-Csv -Path $csvFile -NoTypeInformation -Encoding UTF8
        [pscustomobject]@{
            Tool = $script:AppName; Version = $script:AppVersion; ScannedAt = (Get-Date).ToString("o")
            Network = $net.SSID; Subnet = ("{0}/{1}" -f $net.NetworkAddress, $net.PrefixLength)
            Devices = $sorted
        } | ConvertTo-Json -Depth 4 | Set-Content -Path $jsonFile -Encoding UTF8

        $newCount = @($sorted | Where-Object { $_.Notes -eq "NEW" }).Count
        Write-Host ("  Devices found : {0} (+ this PC)" -f $remote.Count) -ForegroundColor Green
        if ($previous) {
            Write-Host ("  New since last scan : {0}" -f $newCount) -ForegroundColor $(if ($newCount -gt 0) { "Yellow" } else { "Green" })
        }
        Write-Host "  Report (CSV)  : $csvFile"
        Write-Host "  Report (JSON) : $jsonFile"
        Write-Log ("Scan finished: {0} devices, {1} new. Report: {2}" -f $remote.Count, $newCount, $csvFile)

        # retention
        Get-ChildItem -Path $script:DataDir -Filter "NetworkScan-*.csv" | Sort-Object LastWriteTime -Descending |
            Select-Object -Skip $script:Config.KeepScans | ForEach-Object {
                Remove-Item $_.FullName -Force -ErrorAction SilentlyContinue
                Remove-Item ($_.FullName -replace "\.csv$", ".json") -Force -ErrorAction SilentlyContinue
            }
    }

    Write-Host ""
    Write-Host "  Note: device types are best-effort guesses from hostname / MAC pattern." -ForegroundColor DarkGray
    Write-Host "  Tip : put an OUI list in data\oui.csv (columns: Prefix,Vendor) for vendor names." -ForegroundColor DarkGray
}

# --------------------------------- History -----------------------------------
function Show-ScanHistory {
    Write-Header "SCAN HISTORY"
    $files = @(Get-ChildItem -Path $script:DataDir -Filter "NetworkScan-*.csv" -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending | Select-Object -First 15)

    if ($files.Count -eq 0) {
        Write-Host "  No saved scans yet. Run a device scan first." -ForegroundColor Yellow
        return
    }

    for ($i = 0; $i -lt $files.Count; $i++) {
        $count = @(Import-Csv -Path $files[$i].FullName).Count
        Write-Host ("  {0,2}. {1:yyyy-MM-dd HH:mm:ss}   {2} devices" -f ($i + 1), $files[$i].LastWriteTime, $count)
    }

    Write-Host ""
    $pick = Read-Host "Enter number to view (or press Enter to go back)"
    if ($pick -match "^\d+$" -and [int]$pick -ge 1 -and [int]$pick -le $files.Count) {
        Write-Header ("SCAN: " + $files[[int]$pick - 1].Name)
        Import-Csv -Path $files[[int]$pick - 1].FullName |
            Format-Table IPAddress, Hostname, MAC, Vendor, DeviceType, Status, LatencyMs, Notes -AutoSize -Wrap
    }
}

# ------------------------------------ Main -----------------------------------
function Show-MainMenu {
    Write-Header "WIRELESS CONTROL CENTER"
    Write-Host "  1. Show current Wi-Fi / network details"
    Write-Host "  2. Discover network devices"
    Write-Host "  3. View scan history"
    Write-Host "  4. Open reports folder"
    Write-Host "  5. Open today's log"
    Write-Host "  6. Exit"
    Write-Host ""
}

Write-Log "ORBIT 53 started"
$running = $true

while ($running) {
    Show-MainMenu
    $choice = Read-Host "Select option (1-6)"

    try {
        switch ($choice) {
            "1" { Show-NetworkInfo;      Wait-ForKey }
            "2" { Invoke-DeviceDiscovery; Wait-ForKey }
            "3" { Show-ScanHistory;      Wait-ForKey }
            "4" { Start-Process explorer.exe -ArgumentList ('"{0}"' -f $script:DataDir) }
            "5" {
                $log = Join-Path $script:LogDir ("orbit53-{0}.log" -f (Get-Date -Format "yyyyMMdd"))
                if (Test-Path -LiteralPath $log) { Start-Process notepad.exe -ArgumentList ('"{0}"' -f $log) }
                else { Write-Host "  No log for today yet." -ForegroundColor Yellow; Start-Sleep -Seconds 1 }
            }
            "6" { $running = $false }
            default { Write-Host "  Invalid option." -ForegroundColor Yellow; Start-Sleep -Seconds 1 }
        }
    }
    catch {
        Write-Host ("  ERROR: {0}" -f $_.Exception.Message) -ForegroundColor Red
        Write-Log $_.Exception.Message "ERROR"
        Wait-ForKey
    }
}

Write-Log "ORBIT 53 closed"
Write-Host "Goodbye." -ForegroundColor Cyan
'@

# ----------------------------------------------------------------------------
# Embedded module: Launcher (ORBIT53.ps1)
# ----------------------------------------------------------------------------
$LauncherCode = @'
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
'@

# ----------------------------------------------------------------------------
# Installer helpers
# ----------------------------------------------------------------------------
function Write-Step {
    param([string]$Text, [string]$Color = "Cyan")
    Write-Host ("[ORBIT 53] {0}" -f $Text) -ForegroundColor $Color
}

function Test-PowerShellSyntax {
    param([Parameter(Mandatory)][string]$Path)
    $tokens = $null
    $errors = $null
    [void][System.Management.Automation.Language.Parser]::ParseFile($Path, [ref]$tokens, [ref]$errors)
    return @($errors)
}

function Backup-ExistingFile {
    param([string]$Path, [string]$BackupFolder, [string]$Label, [string]$Stamp)
    if (Test-Path -LiteralPath $Path) {
        $dest = Join-Path $BackupFolder ("{0}-{1}.ps1" -f $Label, $Stamp)
        Copy-Item -LiteralPath $Path -Destination $dest -Force
        Write-Step "Backup created: $dest" "DarkGray"

        Get-ChildItem -Path $BackupFolder -Filter "$Label-*.ps1" |
            Sort-Object LastWriteTime -Descending |
            Select-Object -Skip $KeepBackups |
            Remove-Item -Force -ErrorAction SilentlyContinue
    }
}

function Install-ScriptFile {
    param([string]$Path, [string]$Content, [string]$Label)

    $temp = "$Path.new"
    Set-Content -Path $temp -Value $Content -Encoding UTF8

    $syntaxErrors = Test-PowerShellSyntax -Path $temp
    if ($syntaxErrors.Count -gt 0) {
        Remove-Item -LiteralPath $temp -Force -ErrorAction SilentlyContinue
        throw ("Syntax check failed for {0}: {1}" -f $Label, $syntaxErrors[0].Message)
    }

    Move-Item -LiteralPath $temp -Destination $Path -Force
    Write-Step "Installed $Label" "Green"
}

# ----------------------------------------------------------------------------
# Main install flow
# ----------------------------------------------------------------------------
try {
    Write-Host ""
    Write-Step ("Installer v{0}" -f $InstallerVersion)

    if (-not (Test-Path -LiteralPath $ProjectPath)) {
        Write-Step "Project folder not found. Creating: $ProjectPath" "Yellow"
    }

    $Modules = Join-Path $ProjectPath "modules"
    $Backups = Join-Path $ProjectPath "backups"
    $Data    = Join-Path $ProjectPath "data"
    $Logs    = Join-Path $ProjectPath "logs"
    $Launcher = Join-Path $ProjectPath "ORBIT53.ps1"
    $Scanner  = Join-Path $Modules "NetworkScanner.ps1"

    New-Item -ItemType Directory -Force -Path $ProjectPath, $Modules, $Backups, $Data, $Logs | Out-Null

    $Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
    Backup-ExistingFile -Path $Launcher -BackupFolder $Backups -Label "ORBIT53-launcher" -Stamp $Stamp
    Backup-ExistingFile -Path $Scanner  -BackupFolder $Backups -Label "NetworkScanner"   -Stamp $Stamp

    Install-ScriptFile -Path $Scanner  -Content $ScannerCode  -Label "modules\NetworkScanner.ps1"
    Install-ScriptFile -Path $Launcher -Content $LauncherCode -Label "ORBIT53.ps1"

    Write-Host ""
    Write-Host "ORBIT 53 NETWORK SCANNER INSTALLED SUCCESSFULLY!" -ForegroundColor Green
    Write-Host ("  Project  : {0}" -f $ProjectPath)
    Write-Host ("  Module   : {0}" -f $Scanner)
    Write-Host ("  Launcher : {0}" -f $Launcher)
    Write-Host ""
    Write-Host "Start ORBIT 53 with:" -ForegroundColor White
    Write-Host ("  & '{0}'" -f $Launcher) -ForegroundColor Cyan
    Write-Host ""
    Write-Host "If scripts are blocked, run once:" -ForegroundColor DarkGray
    Write-Host "  Set-ExecutionPolicy -Scope CurrentUser RemoteSigned" -ForegroundColor DarkGray
}
catch {
    Write-Host ""
    Write-Host ("INSTALL FAILED: {0}" -f $_.Exception.Message) -ForegroundColor Red
    Write-Host "Existing files were not replaced unless they passed the syntax check." -ForegroundColor Yellow
    exit 1
}