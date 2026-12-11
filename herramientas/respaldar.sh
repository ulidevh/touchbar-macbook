#!/bin/sh
# Respaldo de toda la configuración de la Mac (Touch Bar, suspensión, Wi-Fi, sonido, atajos)
# y de los archivos únicos del chip T1 / Touch ID (EFI/APPLE/EMBEDDEDOS).
#
# Uso:   sudo sh ~/src/touchbar-extras/respaldar.sh
# Crea:  ~/respaldos/mac-config-AAAA-MM-DD-HHMM.tar.gz   (solo lo puede leer tu usuario)
#
# IMPORTANTE: el respaldo queda en el mismo disco. Cópialo también a una USB o a la nube.
set -eu
[ "$(id -u)" = 0 ] || { echo "Ejecutar con sudo"; exit 1; }
USUARIO=${SUDO_USER:-dev}
CASA=$(getent passwd "$USUARIO" | cut -d: -f6)
FECHA=$(date +%F-%H%M)
DESTINO="$CASA/respaldos"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$DESTINO"

# Ajustes de GNOME que usa la Touch Bar (atajos, teclado, extensiones), como texto.
sudo -u "$USUARIO" env DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$(id -u "$USUARIO")/bus" sh -c '
  for k in org.gnome.settings-daemon.plugins.media-keys org.gnome.desktop.input-sources; do
    gsettings list-recursively $k; done
  gsettings get org.gnome.shell enabled-extensions
  for p in $(gsettings get org.gnome.settings-daemon.plugins.media-keys custom-keybindings | tr -d "[],'"'"'"); do
    echo "== $p"; gsettings list-recursively org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:$p; done
' > "$TMP/gsettings.txt" 2>&1 || true
uname -r > "$TMP/kernel.txt"
dkms status > "$TMP/dkms-status.txt" 2>&1 || true
dpkg --get-selections > "$TMP/paquetes.txt"

cat > "$TMP/LEEME.txt" <<'EOF'
Respaldo de configuración de MacBookPro14,2 con Debian 13.
La guía completa está en home/dev/Descargas/debian-macbook-pro-2017-pasos.md (dentro de este respaldo).

Restaurar un archivo concreto (ejemplo):
  tar -xzf mac-config-....tar.gz -C /tmp etc/tiny-dfr/layouts.toml
  sudo cp /tmp/etc/tiny-dfr/layouts.toml /etc/tiny-dfr/

Restaurar todo en una instalación nueva: seguir la guía (pasos 1-14) y luego copiar los
archivos de este respaldo a sus rutas (las rutas dentro del .tar son las mismas del sistema).

ARCHIVOS ÚNICOS DE ESTA MAC (no se pueden volver a obtener):
  boot/efi/EFI/APPLE/EMBEDDEDOS/FDRData        (Touch ID / chip T1)
  boot/efi/EFI/APPLE/EMBEDDEDOS/combined.memboot (firmware del T1)
Solo se restauran a la partición EFI si macOS/EFI se perdieron. No borrar nunca la EFI.
EOF

ARCHIVO="$DESTINO/mac-config-$FECHA.tar.gz"
tar -czf "$ARCHIVO" \
  --exclude="${CASA#/}/src/tiny-dfr/target" --exclude="${CASA#/}/src/*/.git" \
  --ignore-failed-read \
  -C "$TMP" LEEME.txt gsettings.txt kernel.txt dkms-status.txt paquetes.txt \
  -C / \
  boot/efi/EFI/APPLE/EMBEDDEDOS \
  etc/tiny-dfr \
  etc/udev/rules.d/39-usbmuxd.rules etc/udev/rules.d/71-seat.rules \
  etc/udev/rules.d/90-apple-nvme-d3cold.rules etc/udev/rules.d/91-ibridge-no-wakeup.rules \
  etc/modprobe.d etc/modules-load.d etc/initramfs-tools/modules \
  etc/apt/apt.conf.d/99touchbar-t1-seat-rules etc/apt/sources.list.d \
  etc/systemd/system/touchbar-t1.service etc/systemd/system/tiny-dfr.service \
  etc/systemd/system/touchbar-t1-appmap-gnome.service \
  usr/lib/systemd/system-sleep \
  usr/local/bin/tiny-dfr usr/local/bin/touchbar-t1-setup usr/local/bin/touchbar-activate \
  usr/local/bin/touchbar-t1-gen-seat-rules usr/local/bin/touchbar-t1-appmap-gnome \
  usr/share/tiny-dfr \
  usr/lib/libreoffice/share/registry/touchbar.xcd \
  usr/src/appletbdrm-t1-1.0 usr/src/appleibridge-0.1 \
  root/touchbar-anterior \
  etc/default/grub etc/default/keyboard etc/fstab \
  etc/NetworkManager/conf.d lib/firmware/brcm/brcmfmac43602-pcie.txt \
  "${CASA#/}/src/touchbar-extras" "${CASA#/}/src/mbp-t1-touchbar" "${CASA#/}/src/tiny-dfr" \
  "${CASA#/}/src/volver-touchbar-anterior.sh" \
  "${CASA#/}/.local/share/gnome-shell/extensions/touchbar-ventana@dev.local" \
  "${CASA#/}/Descargas/debian-macbook-pro-2017-pasos.md"

chown "$USUARIO:" "$DESTINO" "$ARCHIVO"
chmod 700 "$DESTINO"; chmod 600 "$ARCHIVO"
echo "Respaldo creado: $ARCHIVO ($(du -h "$ARCHIVO" | cut -f1))"
echo "Cópialo también a una USB o a la nube: está en el mismo disco que el sistema."
