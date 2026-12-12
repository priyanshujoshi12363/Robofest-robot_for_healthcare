#!/usr/bin/env bash
set -euo pipefail

boot_config=/boot/firmware/config.txt
overlay=dtoverlay=dwc2,dr_mode=peripheral
modinfo g_ncm >/dev/null

# Limit the role change to the Pi 5's USB-C controller.
if ! grep -Fxq "$overlay" "$boot_config"; then
    test -e "$boot_config.before-medibot-usb" || cp -a "$boot_config" "$boot_config.before-medibot-usb"
    printf '\n[pi5]\n%s\n[all]\n' "$overlay" >> "$boot_config"
fi

printf 'g_ncm\n' > /etc/modules-load.d/medibot-usb.conf
cat > /etc/systemd/network/15-medibot-usb.network <<'EOF'
[Match]
Name=usb0

[Link]
RequiredForOnline=no

[Network]
Address=fe80::4d45:4449:424f:54/64
LinkLocalAddressing=ipv6
IPv6AcceptRA=no
DHCP=no
EOF
