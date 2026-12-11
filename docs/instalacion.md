# Instalar la Touch Bar

Antes hace falta tener Debian con el kernel 7.2 de backports y sus headers:
[Debian en el MacBook](debian-en-macbook.md), pasos 1 a 7.

> Estos pasos se escribieron a partir de una instalación que ya funciona; no se han repetido de
> principio a fin en un equipo limpio. Haz un respaldo y ten a mano la consola de texto
> (Ctrl+Alt+F3) por si el escritorio no arranca.

Todos los comandos se ejecutan desde la carpeta del repositorio, salvo donde hay un `cd`.

## 1. Paquetes y código

```
sudo apt install build-essential dkms git patch python3 rustup pkg-config libcairo2-dev libinput-dev libudev-dev librsvg2-dev libfreetype-dev libfontconfig-dev libpango1.0-dev libgdk-pixbuf-2.0-dev libxml2-dev
rustup default stable
mkdir -p ~/src && cd ~/src
git clone https://github.com/ulidevh/touchbar-macbook.git
cd touchbar-macbook
lsusb -d 05ac:8600
```

El último comando debe mostrar `Apple, Inc. iBridge`. El Rust que trae Debian (1.85) es muy viejo:
hace falta 1.92 o más nuevo, por eso se usa `rustup`.

## 2. Driver de la pantalla (DKMS)

```
sudo mkdir -p /usr/src/appletbdrm-t1-1.0
sudo cp kernel/appletbdrm.c kernel/hid-appletb-bl.c kernel/Makefile kernel/dkms.conf /usr/src/appletbdrm-t1-1.0/
sudo dkms add appletbdrm-t1/1.0
sudo dkms install --force appletbdrm-t1/1.0
sudo dkms status
```

Debe aparecer `appletbdrm-t1/1.0 ... installed`.

## 3. tiny-dfr con el parche

El parche corresponde exactamente al commit indicado (versión 0.3.8).

```
cd ~/src
git clone https://github.com/WhatAmISupposedToPutHere/tiny-dfr.git
cd tiny-dfr
git checkout a79f2f43e6c6a9b855968e54eb243c20642ebc89
git apply ../touchbar-macbook/tiny-dfr/touchbar-t1.patch
cargo +stable build --release
sudo install -m755 target/release/tiny-dfr /usr/local/bin/tiny-dfr
sudo mkdir -p /usr/share/tiny-dfr
sudo cp -r share/tiny-dfr/. /usr/share/tiny-dfr/
cd ~/src/touchbar-macbook
```

## 4. Servicios, reglas, botones e íconos

```
sudo cp -r sistema/touchbar/. /
sudo install -m644 botones/iconos/* /etc/tiny-dfr/
sudo install -m644 botones/layouts.toml /etc/tiny-dfr/layouts.toml
sudo /usr/local/bin/touchbar-t1-gen-seat-rules
sudo udevadm control --reload
sudo systemctl daemon-reload
sudo update-initramfs -u -k all
```

- `touchbar-t1-gen-seat-rules` crea `/etc/udev/rules.d/71-seat.rules` para que GNOME **no use la
  barra como si fuera un monitor**. Debe terminar en `OK`. Si no, no sigas: el escritorio podría
  no arrancar. El hook de `apt` la regenera cuando se actualiza systemd.
- `39-usbmuxd.rules` es la regla del paquete `usbmuxd` sin el T1: la original lo confunde con un
  iPhone y lo apaga al arrancar. El iPhone por cable sigue funcionando.
- Todos los íconos deben existir: si falta uno, `tiny-dfr` se cae.

## 5. Probar antes de dejarlo permanente

```
sudo systemctl start touchbar-t1 tiny-dfr
systemctl status touchbar-t1 tiny-dfr
loginctl list-seats
```

La barra debe encender y responder al tacto, y `loginctl` debe mostrar solo `seat0`. Entonces:

```
sudo systemctl enable touchbar-t1 tiny-dfr
```

## 6. Botones según el programa (GNOME)

```
mkdir -p ~/.local/share/gnome-shell/extensions
cp -r gnome-extension/touchbar-ventana@dev.local ~/.local/share/gnome-shell/extensions/
```

Cierra sesión y vuelve a entrar. Después:

```
gnome-extensions enable touchbar-ventana@dev.local
sudo systemctl enable --now touchbar-t1-appmap-gnome
cat /run/user/$(id -u)/touchbar-ventana
```

El último comando muestra la clase y el título de la ventana activa. La extensión solo escribe ese
archivo local; no envía nada por red. Está declarada para GNOME 48.

**Varios usuarios:** copia la extensión a `/usr/share/gnome-shell/extensions/` y habilítala en la
sesión de cada usuario. Quien no la tenga verá la barra principal.

## 7. Atajos que usan algunos botones

| Atajo | Abre | Necesita |
| --- | --- | --- |
| Ctrl+Alt+T | Terminal | `gnome-terminal` |
| Super+Alt+C | Pestaña nueva con Claude Code | `claude` |
| Super+Alt+M | Monitor del sistema | `gnome-system-monitor` |
| Super+Alt+D | Uso de disco | `baobab` |

```
dconf load /org/gnome/settings-daemon/plugins/media-keys/ < botones/atajos-gnome.dconf
```

**Esto reemplaza la lista de atajos personalizados.** Si ya tienes propios, agrégalos a mano en
Configuración → Teclado.

## 8. LibreOffice (opcional)

```
sudo install -m644 libreoffice/touchbar.xcd /usr/lib/libreoffice/share/registry/touchbar.xcd
```

Cierra y vuelve a abrir LibreOffice. Los botones suponen que está **en español**
([detalles](botones.md#libreoffice-en-español)).

## 9. Suspensión

Sin los arreglos de [suspensión](suspension.md), la Mac puede despertar sola o la barra no volver.
