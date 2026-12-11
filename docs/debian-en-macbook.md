# Debian 13 en MacBook Pro 13" 2017 (Touch Bar, T1)

Pasos previos a la Touch Bar: instalación, arranque, Wi-Fi, kernel, sonido, swap y teclado.
Equipo: MacBookPro14,2, GNOME 48 (Wayland). Escrito en noviembre de 2026.

Después de esto: [instalar la Touch Bar](instalacion.md) y [arreglar la suspensión](suspension.md).

## 1. Particionar el disco en macOS

| Partición | Tamaño | Uso |
| --- | --- | --- |
| nvme0n1p1 | 314.6 MB | EFI. No se toca: ahí vive el firmware de la Touch Bar |
| nvme0n1p2 | 48.7 GB | macOS. Se conserva |
| nvme0n1p3 | 202 GB | Debian (ext4, montada en `/`) |

macOS quedó con unos 6 GB libres. Sirve para arrancarlo de vez en cuando, no para instalarle cosas.

## 2. Instalar Debian

- Imagen usada: `debian-13.7.0-amd64-DVD-1.iso`, grabada en USB.
- Arranque con Option (⌥) y el icono **naranja** "EFI Boot".
- Sin red durante la instalación, sin réplica de red.
- Partición #3 como ext4 en `/`, sin partición de swap.

## 3. Arranque

Al encender aparece el menú de Debian. Si entra macOS directo, mantener Option (⌥) y elegir el
"EFI Boot" gris. Si aparece la consola `grub>`, entrar a Debian a mano con:

```
search --file --set=root /boot/grub/grub.cfg
configfile /boot/grub/grub.cfg
```

Y ya dentro de Debian, dejarlo permanente:

```
sudo grub-install --target=x86_64-efi --efi-directory=/boot/efi --force-extra-removable
sudo update-grub
echo grub-efi-amd64 grub2/force_efi_extra_removable boolean true | sudo debconf-set-selections
```

## 4. Permisos de sudo

```
su -
usermod -aG sudo TU_USUARIO
exit
```

Después, reiniciar o cerrar sesión.

## 5. Repositorios de internet

```
sudo sed -i '/^deb cdrom/s/^/#/' /etc/apt/sources.list
sudo tee /etc/apt/sources.list.d/debian.list <<EOF
deb http://deb.debian.org/debian trixie main contrib non-free-firmware
deb http://deb.debian.org/debian trixie-updates main contrib non-free-firmware
deb http://security.debian.org/debian-security trixie-security main contrib non-free-firmware
EOF
sudo apt update
sudo apt upgrade
```

Nota: la primera línea sí lleva comillas simples. Si `apt` pide insertar el disco de Debian,
esa línea no se aplicó. No hay actualizaciones automáticas: nada cambia hasta correr `apt upgrade`.

## 6. Wi-Fi

```
wget -O /tmp/brcmfmac43602-pcie.txt https://bugzilla.kernel.org/attachment.cgi?id=290569
head -5 /tmp/brcmfmac43602-pcie.txt
sudo cp /tmp/brcmfmac43602-pcie.txt /lib/firmware/brcm/brcmfmac43602-pcie.txt
echo options cfg80211 ieee80211_regdom=MX | sudo tee /etc/modprobe.d/cfg80211.conf
sudo tee /etc/NetworkManager/conf.d/disable-random-mac.conf <<EOF
[device]
wifi.scan-rand-mac-address=no
EOF
sudo reboot
```

- El archivo trae la MAC genérica `00:90:4c:0d:f4:3e`. Se dejó así.
- El router debe estar en WPA2 (AES); este chip no conecta a WPA3.
- Respaldo de internet: iPhone por cable con "Compartir Internet" activado.

## 7. Kernel de backports

```
echo deb http://deb.debian.org/debian trixie-backports main contrib non-free-firmware | sudo tee /etc/apt/sources.list.d/backports.list
sudo apt update
sudo apt install -t trixie-backports linux-image-amd64 linux-headers-amd64
sudo apt install build-essential dkms git wget patch
echo applespi | sudo tee -a /etc/initramfs-tools/modules
echo spi_pxa2xx_platform | sudo tee -a /etc/initramfs-tools/modules
echo intel_lpss_pci | sudo tee -a /etc/initramfs-tools/modules
sudo update-initramfs -u -k all
sudo reboot
```

Comprobación: `uname -r` muestra `7.2.12+deb13-amd64`. También queda instalado el kernel de
Debian `6.12`, útil para arrancar si algo falla (pero con él la Touch Bar no funciona:
este driver se compila para 7.2 o más nuevo).

## 8. Sonido

```
mkdir -p ~/src && cd ~/src
git clone https://github.com/davidjo/snd_hda_macbookpro.git
cd snd_hda_macbookpro
sed -i /^kernel_version=/s/-f1\)/-f1\ \|\ cut\ -d+\ -f1\)/ install.cirrus.driver.sh
grep -n ^kernel_version= install.cirrus.driver.sh
sudo ./install.cirrus.driver.sh -i
sudo reboot
```

- El `grep` debe mostrar una línea que termina en `| cut -d+ -f1)`.
- No borrar la carpeta `~/src/snd_hda_macbookpro`: DKMS la usa para recompilar.
- No hacer `git pull` ahí sin volver a aplicar la línea de `sed`.


## 9. Archivo de intercambio

```
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo /swapfile none swap sw 0 0 | sudo tee -a /etc/fstab
```

Comprobación: `cat /proc/swaps` lista `/swapfile` (4 GB).

## 10. Teclado en inglés de EE. UU.

- Sistema: en `/etc/default/keyboard`, `XKBLAYOUT="us"` (se aplica al reiniciar).
- Sesión de GNOME: `gsettings set org.gnome.desktop.input-sources sources "[('xkb', 'us')]"`
- Para acentos y ñ sin cambiar de teclado, se puede usar la variante "inglés EE. UU. internacional".

## Fuentes

- [Estado de Linux en MacBook Pro 2016/2017](https://github.com/Dunedan/mbp-2016-linux)
- [Driver de sonido](https://github.com/davidjo/snd_hda_macbookpro)
- [Archivo de calibración del Wi-Fi](https://bugzilla.kernel.org/attachment.cgi?id=290569)
