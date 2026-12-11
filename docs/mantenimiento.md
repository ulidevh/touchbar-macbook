# Mantenimiento y problemas

## Estado rápido

```
systemctl status touchbar-t1 tiny-dfr touchbar-t1-appmap-gnome
journalctl -b -u touchbar-t1 -u tiny-dfr -u touchbar-t1-appmap-gnome
sudo dkms status
```

## Después de actualizar el kernel

`sudo dkms status` debe mostrar `appletbdrm-t1` como `installed` para el kernel nuevo. Si falla,
arranca el anterior desde *Opciones avanzadas para Debian* en GRUB. El driver se ha compilado con
7.2.12 y 7.3.4; con kernels anteriores a 7.2 no compila sin revertir `kernel/kernel-7.2.patch`.

### Wi-Fi con el kernel 7.3

Con `7.3.4` la Touch Bar funciona, pero el Wi-Fi (BCM43602, `brcmfmac`) deja de responder segundos
después de cargar:

```
brcmf_msgbuf_query_dcmd: Timeout
Failed to reserve space in commonring
```

Con `7.2.12` y el mismo firmware funciona. No lo arreglaron desactivar ASPM, el ahorro de energía
ni cambios en NetworkManager. La solución, por ahora, es quedarse en 7.2.12: dejarlo como
predeterminado con `GRUB_DEFAULT` en `/etc/default/grub` y evitar que `apt` lo quite:

```
sudo apt-mark manual linux-image-7.2.12+deb13-amd64
```

## Problemas

| Síntoma | Causa probable |
| --- | --- |
| La barra no enciende al arrancar | `usbmuxd` apaga el T1. `grep -c 8600 /etc/udev/rules.d/39-usbmuxd.rules` debe dar `0` |
| `touchbar-t1` falla | Otro driver fuerza la configuración USB 1. Revisa que `lsmod` no muestre `apple_ib*` |
| `tiny-dfr` se reinicia una y otra vez | Falta un ícono de `layouts.toml` |
| Los botones no cambian con el programa | La extensión está apagada: `gnome-extensions info touchbar-ventana@dev.local` |
| Los emojis salen como código | IBus no está activo en esa aplicación |
| Un botón de LibreOffice hace otra cosa | No está en español, o no se reabrió tras instalar `touchbar.xcd` |

**Si el escritorio no arranca:** Ctrl+Alt+F3, entra con tu usuario y ejecuta:

```
sudo systemctl disable --now touchbar-t1-appmap-gnome tiny-dfr touchbar-t1
sudo reboot
```

## Respaldo

```
sudo sh herramientas/respaldar.sh
```

Crea `~/respaldos/mac-config-FECHA.tar.gz` con la configuración y los archivos únicos del T1. El
script usa las rutas del equipo original; revisa la lista antes de usarlo en otro. Copia el
resultado fuera del disco y **nunca lo subas a un repositorio público**.

## Desinstalar

```
sudo systemctl disable --now touchbar-t1-appmap-gnome tiny-dfr touchbar-t1
sudo rm /etc/systemd/system/touchbar-t1-appmap-gnome.service /etc/systemd/system/tiny-dfr.service /etc/systemd/system/touchbar-t1.service
sudo rm /usr/local/bin/tiny-dfr /usr/local/bin/touchbar-activate /usr/local/bin/touchbar-t1-setup /usr/local/bin/touchbar-t1-gen-seat-rules /usr/local/bin/touchbar-t1-appmap-gnome
sudo rm /etc/udev/rules.d/71-seat.rules /etc/apt/apt.conf.d/99touchbar-t1-seat-rules
sudo rm /etc/modprobe.d/blacklist-apple-ib.conf /etc/modules-load.d/uinput.conf
sudo rm /usr/lib/systemd/system-sleep/touchbar-resume
sudo rm -r /etc/tiny-dfr /usr/share/tiny-dfr
sudo rm -f /usr/lib/libreoffice/share/registry/touchbar.xcd
sudo dkms remove appletbdrm-t1/1.0 --all
sudo rm -r /usr/src/appletbdrm-t1-1.0
gnome-extensions disable touchbar-ventana@dev.local
sudo update-initramfs -u -k all
sudo reboot
```

Los demás arreglos de suspensión y la regla de `usbmuxd` no dependen de la barra y pueden quedarse.
