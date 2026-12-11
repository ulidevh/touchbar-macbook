#!/usr/bin/env python3
"""Genera íconos PNG de 48x48 (emoji centrado, fondo transparente) para tiny-dfr.
Uso: python3 generar-emojis.py CARPETA_SALIDA
Cada emoji se guarda como emoji_<códigos hex>.png
"""
import sys, os
import gi
gi.require_version('Pango', '1.0'); gi.require_version('PangoCairo', '1.0')
from gi.repository import Pango, PangoCairo
import cairo

EMOJIS = "😀 😂 😍 😊 😉 😢 😎 🤔 👍 👏 🙏 ❤️ 🔥 🎉 ✅ 💯".split()
SIZE = 48

def nombre(e):
    return 'emoji_' + '_'.join(f'{ord(c):x}' for c in e if ord(c) != 0xfe0f)

def render(e, path, font_px=38):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, SIZE, SIZE)
    ctx = cairo.Context(surf)
    layout = PangoCairo.create_layout(ctx)
    fd = Pango.FontDescription('Noto Color Emoji')
    fd.set_absolute_size(font_px * Pango.SCALE)
    layout.set_font_description(fd)
    layout.set_text(e, -1)
    ink, _ = layout.get_pixel_extents()
    ctx.move_to((SIZE - ink.width) / 2 - ink.x, (SIZE - ink.height) / 2 - ink.y)
    PangoCairo.show_layout(ctx, layout)
    surf.write_to_png(path)

if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for e in EMOJIS:
        render(e, os.path.join(out, nombre(e) + '.png'))
        print(e, nombre(e))
