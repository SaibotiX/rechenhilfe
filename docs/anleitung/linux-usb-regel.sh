#!/usr/bin/env bash
# One-time setup on Linux: allow Google Chrome (WebTILP) to access the calculator over USB.
# Same commands as in the user guide (ANLEITUNG.pdf), section 2.2.  Usage:  bash linux-usb-regel.sh
#
# The rule marks the calculator as a "PDA"; systemd's default rule (70-uaccess.rules)
# then grants access to the logged-in user.  The file name must therefore sort before "70-".
# USB ids: 0451:e012 = first-generation calculator (OS up to 4.5),
#          0451:e022 = second-generation calculator (OS 5.x/6.x).
# The messages below are German because end users run this script.
set -euo pipefail
echo "Lege /etc/udev/rules.d/69-rechner-usb.rules an (dein Passwort wird abgefragt) ..."
sudo tee /etc/udev/rules.d/69-rechner-usb.rules >/dev/null <<'EOF'
# Rechner 1. Generation
SUBSYSTEM=="usb", ATTR{idVendor}=="0451", ATTR{idProduct}=="e012", ENV{ID_PDA}="1"
# Rechner 2. Generation
SUBSYSTEM=="usb", ATTR{idVendor}=="0451", ATTR{idProduct}=="e022", ENV{ID_PDA}="1"
EOF
sudo udevadm control --reload-rules && sudo udevadm trigger
echo "Fertig. Jetzt den Rechner abstecken und wieder anstecken."
echo "Kontrolle (Rechner eingeschaltet und angesteckt):  lsusb | grep -i 0451"
