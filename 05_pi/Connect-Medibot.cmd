@echo off
setlocal
set "MEDIBOT_LAUNCHER=%~f0"
set "MEDIBOT_LAUNCHER_ARG=%~1"
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -Command "$source = [IO.File]::ReadAllText($env:MEDIBOT_LAUNCHER); $script = ($source -split '(?m)^:MEDIBOT_POWERSHELL\r?$',2)[1]; & ([scriptblock]::Create($script))"
set "MEDIBOT_EXIT=%ERRORLEVEL%"
if not "%MEDIBOT_EXIT%"=="0" if /I not "%MEDIBOT_LAUNCHER_ARG%"=="--check" pause
exit /b %MEDIBOT_EXIT%

:MEDIBOT_POWERSHELL
$ErrorActionPreference = 'Stop'
$arg = $env:MEDIBOT_LAUNCHER_ARG
$checkOnly = $arg -eq '--check'
$wifiNames = @('medibot.local')
if ($arg -and !$checkOnly) { $wifiNames = @($arg) + $wifiNames }
$key = Join-Path $env:USERPROFILE '.ssh\medibot_ed25519'
$ssh = @("$env:WINDIR\System32\OpenSSH\ssh.exe", "$env:ProgramFiles\Git\usr\bin\ssh.exe") |
    Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (!$ssh) {
    Write-Host 'Install Windows OpenSSH Client from Settings > Optional features, then run this file again.'
    exit 1
}

function Test-MedibotPort($ip) {
    $client = [Net.Sockets.TcpClient]::new($ip.AddressFamily)
    try { return $client.ConnectAsync($ip, 22).Wait(900) }
    catch { return $false }
    finally { $client.Dispose() }
}

Write-Host 'Looking for MEDIBOT over USB-C and Wi-Fi (up to 90 seconds)...'
$deadline = [DateTime]::UtcNow.AddSeconds(90)
$address = $null
$via = $null
while (!$address -and [DateTime]::UtcNow -lt $deadline) {
    foreach ($adapter in [Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces()) {
        if ($adapter.Description -notmatch 'UsbNcm|USB.*\bNCM\b' -or $adapter.OperationalStatus -ne 'Up' -or !$adapter.Supports('IPv6')) { continue }
        $scope = $adapter.GetIPProperties().GetIPv6Properties().Index
        $candidate = "fe80::4d45:4449:424f:54%$scope"
        if (Test-MedibotPort ([Net.IPAddress]::Parse($candidate))) {
            $address = $candidate
            $via = 'USB-C cable'
            break
        }
    }
    if (!$address) {
        foreach ($name in $wifiNames) {
            $ips = @()
            try { $ips = [Net.Dns]::GetHostAddresses($name) | Where-Object { $_.AddressFamily -eq 'InterNetwork' } } catch { }
            foreach ($ip in $ips) {
                if (Test-MedibotPort $ip) {
                    $address = $ip.ToString()
                    $via = "Wi-Fi ($name)"
                    break
                }
            }
            if ($address) { break }
        }
    }
    if (!$address) { Start-Sleep -Seconds 2 }
}

if (!$address) {
    Write-Host 'Could not reach MEDIBOT.'
    Write-Host '  USB-C: use a data-capable cable and check that Windows shows a UsbNcm Host Device.'
    Write-Host '  Wi-Fi: put the PC and the Pi on the same hotspot. For medibot.local the Pi needs avahi-daemon.'
    Write-Host '         Or run: Connect-Medibot.cmd <Pi IP address from the hotspot screen>'
    exit 1
}
Write-Host "Found MEDIBOT via $via at $address"

$temp = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ('medibot-' + [guid]::NewGuid().ToString('N')))
$exitCode = 1
try {
    $knownHosts = Join-Path $temp.FullName 'known_hosts'
    $config = Join-Path $temp.FullName 'ssh_config'
    Set-Content -LiteralPath $knownHosts -Encoding Ascii -Value 'medibot-usb ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIMcRTyUX5ucFDtYVGAOmUPI7d1blKnaTA7bi6HQYkNP7'
    $knownHostsPath = $knownHosts.Replace('\','/')
    if (Test-Path -LiteralPath $key) {
        $auth = "    PreferredAuthentications publickey,password`r`n    PubkeyAuthentication yes`r`n    IdentitiesOnly yes`r`n    IdentityFile `"$($key.Replace('\','/'))`""
    } else {
        $auth = "    PreferredAuthentications password`r`n    PubkeyAuthentication no"
    }
    Set-Content -LiteralPath $config -Encoding Ascii -Value @"
Host *
    User ubuntu
    HostKeyAlias medibot-usb
    HostKeyAlgorithms ssh-ed25519
    StrictHostKeyChecking yes
    GlobalKnownHostsFile none
    UserKnownHostsFile "$knownHostsPath"
$auth
    ConnectTimeout 5
    ServerAliveInterval 10
"@
    if ($checkOnly) {
        $diagnostic = & { $ErrorActionPreference = 'Continue'; & $ssh -F $config -o BatchMode=yes $address true 2>&1 } | Out-String
        if ($LASTEXITCODE -eq 0) {
            Write-Host 'Verified MEDIBOT host key and key login.'
            $exitCode = 0
        } elseif ($diagnostic -match 'Permission denied \([^\r\n]*password') {
            Write-Host 'Verified MEDIBOT host key and SSH password login prompt.'
            $exitCode = 0
        } else {
            Write-Host $diagnostic
        }
    } else {
        if (!(Test-Path -LiteralPath $key)) { Write-Host 'Enter the Ubuntu password for the Pi (typing stays hidden).' }
        & $ssh -F $config -t $address
        $exitCode = $LASTEXITCODE
    }
} finally {
    Remove-Item -LiteralPath $knownHosts,$config -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $temp.FullName -Force
}
exit $exitCode
