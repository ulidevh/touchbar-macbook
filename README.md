# Touch Bar en Debian para MacBook Pro 2017 (chip T1)

La Touch Bar dibujada por Linux: botones que cambian según el programa, íconos a color, emojis y
medidores en vivo de CPU, núcleos y disco. Funciona en **Debian 13 + GNOME 48 (Wayland)**.

Es una adaptación de [Seborider/mbp-t1-touchbar](https://github.com/Seborider/mbp-t1-touchbar)
(hecho para Arch + Hyprland) y de [tiny-dfr](https://github.com/WhatAmISupposedToPutHere/tiny-dfr).
El trabajo difícil de hacer hablar al chip T1 es de esos proyectos.

## Qué hace

| Dónde | Botones |
| --- | --- |
| Sin ventana activa | brillo, ⏯, volumen, medidores, terminal, ⋯, 😀 |
| En cada programa | los de ese programa, ⋯ o pestañas, 😀 y ⚙️ controles del sistema |
| Con Fn presionada | siempre F1–F12 |

Tienen barra propia: Firefox, YouTube y videos, Archivos, LibreOffice (Writer, Calc, Impress),
Editor de texto, VSCodium, Evolution, Calendario, PDF, imágenes, música y Terminal. Las demás
aplicaciones usan una barra genérica (nuevo, abrir, guardar, buscar, deshacer…).

## App para cambiar los botones

![La app Touch Bar](docs/app.png)

[Cómo instalarla y usarla](docs/app.md)

## Equipo probado

| | |
| --- | --- |
| Modelo | MacBookPro14,2 (13", 2017), iBridge USB `05ac:8600` |
| Sistema | Debian 13, GNOME 48, Wayland |
| Kernel | `7.2.12+deb13-amd64` (trixie-backports) |

Otros modelos con T1 (MacBookPro13,x y 14,x) deberían ser parecidos, pero no se han probado aquí.
**No es para equipos con chip T2.**

## Cómo funciona

1. `touchbar-t1.service` pasa el chip T1 a su configuración USB 2, la única que tiene pantalla.
2. El driver `appletbdrm` maneja la pantalla de la barra y `hid-multitouch` lee el tacto.
3. `tiny-dfr` dibuja los botones y envía las teclas.
4. Una extensión de GNOME escribe qué ventana está activa en `/run/user/UID/touchbar-ventana`.
5. `touchbar-t1-appmap-gnome` lee ese archivo, busca la regla en `/etc/tiny-dfr/layouts.toml` y
   genera `/etc/tiny-dfr/config.toml`. `tiny-dfr` lo recarga solo.

## Documentación

1. [Debian en el MacBook](docs/debian-en-macbook.md): instalación, arranque, Wi-Fi, kernel y sonido
2. [Instalar la Touch Bar](docs/instalacion.md)
3. [Arreglar la suspensión](docs/suspension.md)
4. [Cambiar los botones](docs/botones.md)
5. [App para cambiar los botones](docs/app.md)
6. [Mantenimiento, problemas y cómo desinstalar](docs/mantenimiento.md)

## Contenido

| Carpeta | Qué hay |
| --- | --- |
| `kernel/` | Driver `appletbdrm` + `hid-appletb-bl` para DKMS, ya adaptado al kernel 7.2 |
| `tiny-dfr/` | Parche con todos los cambios a `tiny-dfr` |
| `sistema/touchbar/` | Scripts, servicios y reglas, con las mismas rutas que en `/` |
| `sistema/suspension/` | Arreglos para suspender y despertar, con las mismas rutas que en `/` |
| `gnome-extension/` | Extensión que informa la ventana activa |
| `botones/` | Generador de botones, resultado (`layouts.toml`), íconos y atajos de GNOME |
| `app/` | App gráfica para cambiar los botones |
| `libreoffice/` | Atajos extra y herramienta para consultar los atajos en español |
| `herramientas/` | Respaldo de la configuración y página para probar teclas |

## Cambios respecto a los proyectos originales

- **Driver:** en el kernel 7.2 `struct drm_atomic_state` pasó a llamarse
  `struct drm_atomic_commit` ([`kernel/kernel-7.2.patch`](kernel/kernel-7.2.patch)).
- **tiny-dfr:** 8 capas de botones, botones que escriben texto o emojis (`Type`) y medidores
  (`Monitor`). Incluye el cambio de una línea del proyecto original para reconocer el tacto del T1.
- **Botones por programa:** versión para GNOME, con soporte para varios usuarios y sin la falla
  que dejaba la barra "un paso atrás".
- **Debian:** hook de `apt` en lugar del de `pacman` y regla de `usbmuxd` que no apaga el T1.

## Lo que no funciona

- **Touch ID:** no está instalado. Existe un proyecto experimental,
  [t1bridge](https://github.com/standardagents/t1bridge).
- **Wi-Fi con el kernel 7.3.4:** ver [mantenimiento](docs/mantenimiento.md#wi-fi-con-el-kernel-73).

> **Antes de reparticionar o reinstalar,** respalda `EFI/APPLE/EMBEDDEDOS/FDRData` de la partición
> EFI. Es único de cada Mac y no se puede recuperar. Tampoco lo publiques.

## Créditos y licencias

Ver [LICENSE](LICENSE). Gracias a Seborider, a los colaboradores de Asahi Linux (`tiny-dfr`), a
Kerem Karabay y los demás autores de `appletbdrm`, y a [t2linux](https://wiki.t2linux.org/).
