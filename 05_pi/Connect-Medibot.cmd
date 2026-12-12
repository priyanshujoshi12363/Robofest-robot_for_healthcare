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
$checkOnly = $env:MEDIBOT_LAUNCHER_ARG -eq '--check'
$ssh = @("$env:WINDIR\System32\OpenSSH\ssh.exe", "$env:ProgramFiles\Git\usr\bin\ssh.exe") |
    Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (!$ssh) {
    Write-Host 'Install Windows OpenSSH Client from Settings > Optional features, then run this file again.'
    exit 1
}

Write-Host 'Waiting up to 90 seconds for MEDIBOT over USB-C...'
$deadline = [DateTime]::UtcNow.AddSeconds(90)
$address = $null
while (!$address -and [DateTime]::UtcNow -lt $deadline) {
    foreach ($adapter in [Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces()) {
        if ($adapter.Description -notmatch 'UsbNcm|USB.*\bNCM\b' -or $adapter.OperationalStatus -ne 'Up' -or !$adapter.Supports('IPv6')) { continue }
        $scope = $adapter.GetIPProperties().GetIPv6Properties().Index
        $candidate = "fe80::4d45:4449:424f:54%$scope"
        $client = [Net.Sockets.TcpClient]::new([Net.Sockets.AddressFamily]::InterNetworkV6)
        try {
            if ($client.ConnectAsync([Net.IPAddress]::Parse($candidate), 22).Wait(900)) {
                $address = $candidate
                break
            }
        } catch [AggregateException] {
            # The Pi can take a few seconds to start SSH after USB appears.
        } finally {
            $client.Dispose()
        }
    }
    if (!$address) { Start-Sleep -Seconds 2 }
}

if (!$address) {
    Write-Host 'Could not reach MEDIBOT. Use a data-capable USB-C cable and check that Windows shows a UsbNcm Host Device.'
    exit 1
}

$temp = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ('medibot-' + [guid]::NewGuid().ToString('N')))
$exitCode = 1
try {
    $knownHosts = Join-Path $temp.FullName 'known_hosts'
    $config = Join-Path $temp.FullName 'ssh_config'
    Set-Content -LiteralPath $knownHosts -Encoding Ascii -Value 'medibot-usb ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIMcRTyUX5ucFDtYVGAOmUPI7d1blKnaTA7bi6HQYkNP7'
    $knownHostsPath = $knownHosts.Replace('\','/')
    Set-Content -LiteralPath $config -Encoding Ascii -Value @"
Host *
    User ubuntu
    HostKeyAlias medibot-usb
    HostKeyAlgorithms ssh-ed25519
    StrictHostKeyChecking yes
    GlobalKnownHostsFile none
    UserKnownHostsFile "$knownHostsPath"
    PreferredAuthentications password
    PubkeyAuthentication no
    ConnectTimeout 5
"@
    if ($checkOnly) {
        # An authentication refusal after host-key verification is expected without a password.
        $diagnostic = & { $ErrorActionPreference = 'Continue'; & $ssh -F $config -o BatchMode=yes $address 2>&1 } | Out-String
        if ($diagnostic -match 'Permission denied \([^\r\n]*password') {
            Write-Host 'Verified MEDIBOT host key and SSH password login prompt.'
            $exitCode = 0
        } else {
            Write-Host $diagnostic
        }
    } else {
        Write-Host 'Enter the Ubuntu password for the Pi (typing stays hidden).'
        & $ssh -F $config -t $address
        $exitCode = $LASTEXITCODE
    }
} finally {
    Remove-Item -LiteralPath $knownHosts,$config -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $temp.FullName -Force
}
exit $exitCode
