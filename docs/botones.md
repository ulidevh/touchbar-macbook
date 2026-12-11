# Cambiar los botones

Lo más fácil es usar la [app](app.md). Esta página explica cómo hacerlo con el generador; usa solo uno
de los dos, porque escriben el mismo archivo.

No edites `/etc/tiny-dfr/config.toml`: se reescribe cada vez que cambias de ventana. Tampoco
`layouts.toml` a mano. Edita el generador y vuelve a instalar el resultado:

```
nano botones/generar-layouts.py
python3 botones/generar-layouts.py botones/layouts.toml
sudo install -m644 botones/layouts.toml /etc/tiny-dfr/layouts.toml
```

El cambio se aplica solo, sin reiniciar. El generador se detiene si falta un ícono. Si agregaste
uno que aún no está en `/etc/tiny-dfr/`, indícale dónde buscar:

```
ICONOS_EXTRA=botones/iconos python3 botones/generar-layouts.py botones/layouts.toml
```

e instálalo en `/etc/tiny-dfr/` **antes** que `layouts.toml`.

## Agregar un programa

1. Ábrelo y mira su clase y título: `sleep 3; cat /run/user/$(id -u)/touchbar-ventana`
   (cambia a esa ventana durante los 3 segundos).
2. Agrega sus botones en `PROGRAMAS`: `main` es la página principal y `mas` la del botón ⋯.
   En lugar de `mas` se puede usar `paginas`, hasta 4 pestañas.
3. Agrega una línea en `REGLAS`, antes de `generica`. Gana la primera regla que coincide.

Nombres de teclas: [input-linux](https://docs.rs/input-linux/latest/input_linux/enum.Key.html).

## Opciones que agrega el parche de tiny-dfr

| Opción | Efecto |
| --- | --- |
| `Type = "😀"` | Escribe ese texto con Ctrl+Shift+U (necesita IBus). `\n` es Enter. Con `Action`, primero hace el atajo |
| `Action = "EmojiPicker"` | Muestra u oculta la página de emojis (`EmojiLayerKeys`) |
| `Action = "Macro1"` … `"Macro4"` | Páginas extra (`MoreLayerKeys`, `More2LayerKeys`…) |
| `Action = "Macro5"` | Controles del sistema (`More5LayerKeys`) |
| `Monitor = "cpu"` | Gráfica de CPU, porcentaje y barra de RAM |
| `Monitor = "nucleos"` | Una barra por núcleo |
| `Monitor = "disco"` | Uso de `/` |

## Íconos

Están en `botones/iconos/`. Los emojis se generan con la fuente Noto Color Emoji
(`sudo apt install python3-gi python3-gi-cairo gir1.2-pango-1.0 fonts-noto-color-emoji`):

```
python3 botones/generar-emojis.py botones/iconos
```

Para cambiar cuáles aparecen, edita la lista `EMOJIS` en los dos scripts.

## LibreOffice en español

En español cambian muchos atajos: negrita Ctrl+N, cursiva Ctrl+K, subrayado Ctrl+S, **guardar
Ctrl+G**, centrar Ctrl+T, hipervínculo Ctrl+Alt+K. Para consultar el atajo real de un comando (con
`touchbar.xcd` ya instalado):

```
python3 libreoffice/atajos-libreoffice-es.py Bold Save CenterPara
```

Las funciones sin atajo de fábrica (color de letra, resaltado, interlineado, PDF…) usan
Ctrl+Shift+Alt + una tecla, definidos en `libreoffice/touchbar.xcd`.

## YouTube

Los botones envían las teclas de YouTube, que solo responden si el foco está en el video: haz clic
una vez sobre él. ⏯ funciona siempre. Para ver si llegan las teclas, abre
`herramientas/prueba-teclas.html` en Firefox.
