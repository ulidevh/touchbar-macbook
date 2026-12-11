# Suspensión

Con estos ajustes la Mac se suspende con la tapa o desde el menú, se queda dormida, y al abrirla
vuelven la pantalla, la Touch Bar y el Wi-Fi. Probado en MacBookPro14,2.

| Problema | Arreglo | Archivo |
| --- | --- | --- |
| Pantalla negra al abrir: se colgaba en suspensión profunda | Suspensión ligera `s2idle` y `pcie_port_pm=off` | `/etc/default/grub` |
| El disco NVMe no despertaba | No dejar que se apague del todo | `90-apple-nvme-d3cold.rules` |
| El Wi-Fi cancelaba la suspensión en bucle | Quitar su driver al dormir y cargarlo al despertar | `brcmfmac-sleep` |
| El T1 y su controlador USB la despertaban al instante | Quitarles el permiso de despertar | `91-ibridge-no-wakeup.rules` |
| La Touch Bar no volvía | Detener `tiny-dfr` antes y reiniciar la barra después | `touchbar-resume` |
| La luz del teclado se quedaba encendida | Apagarla al dormir y restaurarla al despertar | `teclado-luz` |
| A veces ignoraba la tapa y seguía encendida | Suspenderla si pasa más de un minuto así | `tapa-vigilante` |

## Instalar

Son ajustes para este modelo. En otro, revisa antes que coincidan el disco (`106b:2003`), el
Wi-Fi (`brcmfmac`) y el controlador USB (`0000:00:14.0`) con `lspci -nnk`.

```
sudo cp -r sistema/suspension/. /
sudo udevadm control --reload
sudo cp /etc/default/grub /etc/default/grub.bak
sudo nano /etc/default/grub
```

La línea debe quedar así:

```
GRUB_CMDLINE_LINUX_DEFAULT="quiet pcie_port_pm=off mem_sleep_default=s2idle"
```

```
sudo update-grub
sudo systemctl enable tapa-vigilante
sudo reboot
```

## Si sigue encendida con la tapa cerrada o gasta mucha batería

`tapa-vigilante` suspende la Mac aunque un programa lo bloquee, salvo con una pantalla externa
conectada. También interrumpe lo que dejes trabajando con la tapa cerrada, como Docker. Para ver
cuándo actuó y qué bloqueos había:

```
sudo journalctl -t tapa-vigilante
```

Para permitir una vez que siga trabajando con la tapa cerrada: `sudo systemctl stop tapa-vigilante`
(vuelve al reiniciar).

`bateria-registro` anota la batería al dormir y al despertar. Si a una línea «duerme» no le sigue
«despierta», la Mac no volvió de esa suspensión:

```
cat /var/log/bateria-suspension.log
```

## Qué la despierta

La tapa, el botón de encendido, el teclado y el trackpad. **No** la despiertan la Touch Bar ni un
teclado o mouse USB externo.

Si vuelve a fallar, se puede hacer que la tapa solo bloquee la pantalla, con `HandleLidSwitch=lock`
bajo `[Login]` en un archivo `.conf` dentro de `/etc/systemd/logind.conf.d/`.
