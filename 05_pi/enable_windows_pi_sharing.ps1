$ErrorActionPreference = 'Stop'
$statusFile = Join-Path $env:TEMP 'medibot-sharing-status.txt'
try {
    $share = New-Object -ComObject HNetCfg.HNetShare
    $connections = @{}
    foreach ($connection in @($share.EnumEveryConnection())) {
        $name = $share.NetConnectionProps($connection).Name
        $connections[$name] = $share.INetSharingConfigurationForINetConnection($connection)
    }
    $roles = @{ 'Wi-Fi' = 0; 'Ethernet' = 1 }
    foreach ($name in $roles.Keys) {
        if (-not $connections.ContainsKey($name)) { throw "Missing Windows adapter: $name" }
    }
    foreach ($name in $connections.Keys) {
        $config = $connections[$name]
        if ($config.SharingEnabled -and (!$roles.ContainsKey($name) -or $config.SharingConnectionType -ne $roles[$name])) {
            throw "Existing sharing on $name needs to be reviewed before enabling Pi sharing."
        }
    }
    foreach ($name in @('Wi-Fi', 'Ethernet')) {
        if (-not $connections[$name].SharingEnabled) { $connections[$name].EnableSharing($roles[$name]) }
    }
    Set-Content -LiteralPath $statusFile -Value 'Windows sharing enabled from Wi-Fi to Ethernet.'
} catch {
    Set-Content -LiteralPath $statusFile -Value $_.Exception.Message
    exit 1
}
