$ssh = 'C:\Program Files\Git\usr\bin\ssh.exe'
$key = Join-Path $env:USERPROFILE '.ssh\medibot_ed25519'
$common = @('-o', 'BatchMode=yes', '-o', 'ConnectTimeout=3',
    '-o', 'StrictHostKeyChecking=yes', '-o', 'HostKeyAlias=192.168.137.181',
    '-o', 'HostKeyAlgorithms=ssh-ed25519', '-o', 'IdentitiesOnly=yes', '-i', $key)

function Get-MedibotLinks {
    foreach ($adapter in [System.Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces()) {
        if ($adapter.OperationalStatus -ne 'Up' -or -not $adapter.Supports('IPv6')) { continue }
        $scope = $adapter.GetIPProperties().GetIPv6Properties().Index
        if ($adapter.Description -match 'UsbNcm|USB.*\bNCM\b') {
            @{ Name = 'USB'; Address = "fe80::4d45:4449:424f:54%$scope" }
        } elseif ($adapter.Description -like 'Realtek PCIe GbE Family Controller*') {
            @{ Name = 'Ethernet'; Address = "fe80::9afe:54ff:fe84:112a%$scope" }
        }
    }
}

function Open-MedibotTerminal($link) {
    $arguments = @('-t') + $common + @('-o', 'ServerAliveInterval=5',
        '-o', 'ServerAliveCountMax=2', "ubuntu@$($link.Address)")
    $command = '"{0}" {1}' -f $ssh, (($arguments | ForEach-Object { '"{0}"' -f $_ }) -join ' ')
    Start-Process -FilePath $env:ComSpec -WindowStyle Normal -ArgumentList '/d', '/s', '/c', ('"title MEDIBOT Ubuntu - {0} & {1}"' -f $link.Name, $command)
}

$mutex = [System.Threading.Mutex]::new($false, 'Local\MedibotTerminalWatcher')
try { $locked = $mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $locked = $true }
if (-not $locked) { $mutex.Dispose(); exit }
$ping = [System.Net.NetworkInformation.Ping]::new()
try {
    $connected = $null
    while ($true) {
        $links = @(Get-MedibotLinks | Sort-Object @{ Expression = { $_.Name -ne 'USB' } })
        if ($null -ne $connected -and ($links | Where-Object { $_.Address -eq $connected })) {
            try { $reply = $ping.Send([System.Net.IPAddress]::Parse($connected), 750) } catch { $reply = $null }
            if ($reply.Status -eq 'Success') {
                Start-Sleep -Seconds 4
                continue
            }
        }
        $previous = $connected
        $connected = $null
        foreach ($link in $links) {
            $alive = & $ssh -T @common "ubuntu@$($link.Address)" hostname 2>$null
            if ($LASTEXITCODE -ne 0 -or $alive -ne 'medibot') { continue }
            $connected = $link.Address
            if ($connected -ne $previous) { Open-MedibotTerminal $link }
            break
        }
        Start-Sleep -Seconds 4
    }
} finally {
    $ping.Dispose()
    $mutex.ReleaseMutex()
    $mutex.Dispose()
}
