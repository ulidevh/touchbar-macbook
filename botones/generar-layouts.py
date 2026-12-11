#!/usr/bin/env python3
"""Genera /etc/tiny-dfr/layouts.toml (botones de la Touch Bar por programa).

Uso:  python3 generar-layouts.py SALIDA.toml
Luego: sudo install -m644 SALIDA.toml /etc/tiny-dfr/layouts.toml  (se aplica solo)

Cómo funciona la barra (tiny-dfr con parches propios):
  - En un programa con regla: sus botones + [ventanas ◧ ◨ ⬆ ⬇ _] + [⋯ más] + [emoji] + [controles].
      [⋯ más]     (Action "Macro1")      -> página con más herramientas del programa, con [x].
      [controles] (Action "Fn")         -> botones de sistema, con [x] para regresar.
      [emoji]     (Action "EmojiPicker") -> barra de emojis, con [x] para regresar.
  - En cualquier otra ventana: los botones de sistema + [emoji]; Fn = F1-F12.
  - Botón con Type = "😀": escribe ese texto (Ctrl+Shift+U + código, vía IBus);
    si además tiene Action, primero hace ese atajo. "\n" en Type = Enter.
Íconos: /usr/share/tiny-dfr/*.svg y propios en /etc/tiny-dfr/ (*.svg, emoji_*.png).
Si falta un ícono, tiny-dfr se cae: el script se niega a generar en ese caso.
"""
import json
import os
import sys

ICON_DIRS = ['/usr/share/tiny-dfr', '/etc/tiny-dfr'] + os.environ.get('ICONOS_EXTRA', '').split(':')

# --------------------------------------------------------------- botones
def ic(icon, action, **kw):
    return dict(Icon=icon, Action=action, **kw)

def tx(text, action, **kw):
    return dict(Text=text, Action=action, **kw)

CTRL, SHIFT, ALT = 'LeftCtrl', 'LeftShift', 'LeftAlt'
ABRIR_EMOJIS = ic('emoji_1f600', 'EmojiPicker')
CONTROLES = ic('controles', 'Macro5')   # página propia (capa 7): Fn queda siempre en F1-F12

SISTEMA = [
    ic('captura', 'Print'),
    ic('brightness_low', 'BrightnessDown'), ic('brightness_high', 'BrightnessUp'),
    # (luz del teclado: el usuario la quitó)
    ic('mic_off', 'MicMute'), ic('search', 'Search'),
    ic('fast_rewind', 'PreviousSong'), ic('play_pause', 'PlayPause'), ic('fast_forward', 'NextSong'),
    ic('volume_off', 'Mute'), ic('volume_down', 'VolumeDown'), ic('volume_up', 'VolumeUp'),
    ic('terminal', [CTRL, ALT, 'T']),
]
LANZADORES = [ic('archivos', 'File'), ic('calculadora', 'Calc')]  # sin Configuración: el usuario lo quitó

EMOJIS = "😀 😂 😍 😊 😉 😢 😎 🤔 👍 👏 🙏 ❤️ 🔥 🎉 ✅ 💯".split()

def emoji_icon(e):
    return 'emoji_' + '_'.join(f'{ord(c):x}' for c in e if ord(c) != 0xfe0f)

BARRA_EMOJIS = [ic('cerrar', 'EmojiPicker')] + [dict(Icon=emoji_icon(e), Type=e) for e in EMOJIS]

ZOOM = [ic('zoom_menos', [CTRL, 'KpMinus']), ic('zoom_mas', [CTRL, 'KpPlus'])]
SUPER = 'LeftMeta'
# Manejo de ventanas de GNOME (atajos de fábrica): mitad izq/der, maximizar, restaurar, minimizar.
VENTANA = [
    ic('ventana_izq', [SUPER, 'Left']), ic('ventana_der', [SUPER, 'Right']),
    ic('maximizar', [SUPER, 'Up']), ic('restaurar', [SUPER, 'Down']), ic('minimizar', [SUPER, 'H']),
]
MAS = ic('mas', 'Macro1')                 # abre la página "más" del programa
VOLVER = ic('cerrar', 'Macro1')           # la cierra
DUCKDUCKGO = ic('duckduckgo', [CTRL, 'L'], Type='duckduckgo.com\n')  # barra de direcciones + escribe + Enter
UNDO = [ic('deshacer', [CTRL, 'Z']), ic('rehacer', [CTRL, 'Y'])]
UNDO_GTK = [ic('deshacer', [CTRL, 'Z']), ic('rehacer', [CTRL, SHIFT, 'Z'])]  # apps GTK/GNOME

# ---- LibreOffice EN ESPAÑOL (registry_es.xcd cambia atajos): negrita Ctrl+N, cursiva Ctrl+K,
# subrayado Ctrl+S, guardar Ctrl+G, centrar Ctrl+T, hipervínculo Ctrl+Alt+K; Ctrl+E = seleccionar todo,
# Ctrl+B = barra de búsqueda. Verificar con atajos_es.py antes de cambiar teclas.
# CSA = Ctrl+Shift+Alt: atajos ocultos que agrega
# /usr/lib/libreoffice/share/registry/touchbar.xcd (fuente: libreoffice-atajos.xcd).
CSA = [CTRL, SHIFT, ALT]
LO_FORMATO = [
    ic('negrita', [CTRL, 'N']), ic('cursiva', [CTRL, 'K']), ic('subrayado', [CTRL, 'S']),
    ic('agrandar', [CTRL, 'RightBrace']), ic('achicar', [CTRL, 'LeftBrace']),
    ic('color_letra', CSA + ['A']), ic('resaltado', CSA + ['H']), ic('tachado', CSA + ['T']),
    ic('superindice', [CTRL, SHIFT, 'P']), ic('subindice', [CTRL, SHIFT, 'B']),
    ic('borrar_formato', [CTRL, 'M']), ic('estilos', 'F11'),
]
LO_ALINEAR = [ic('alinear_izq', [CTRL, 'L']), ic('alinear_centro', [CTRL, 'T']),
              ic('alinear_der', [CTRL, 'R']), ic('justificar', [CTRL, 'J'])]
LO_PARRAFO = LO_ALINEAR + [
    ic('vinetas', [SHIFT, 'F12']), ic('numeracion', 'F12'),
    ic('sangria_menos', CSA + ['D']), ic('sangria_mas', CSA + ['I']),
    ic('interlineado', CSA + ['Num1']), ic('interlineado_15', CSA + ['Num5']), ic('interlineado_2', CSA + ['Num2']),
]
LO_TITULOS = [ic('titulo1', [CTRL, 'Num1']), ic('titulo2', [CTRL, 'Num2']), ic('parrafo_cuerpo', [CTRL, 'Num0'])]
LO_INSERTAR = [
    ic('imagen', CSA + ['F']), ic('tabla_color', [CTRL, 'F12']), ic('comentario', [CTRL, ALT, 'C']),
    ic('hipervinculo', [CTRL, ALT, 'K']), ic('simbolo', CSA + ['C']), ic('salto_pagina', [CTRL, 'Enter']),
]
LO_DOCUMENTO = [
    ic('guardar', [CTRL, 'G']), ic('pdf', CSA + ['E']), ic('imprimir', [CTRL, 'P']),
    ic('contar', CSA + ['W']), ic('ortografia_color', 'F7'), ic('reemplazar', [CTRL, 'H']),
    ic('vista_impresion', CSA + ['L']), ic('vista_web', CSA + ['B']),
]
PAGINAS = ['Macro1', 'Macro2', 'Macro3', 'Macro4']   # botones que abren/cierran cada página extra

# Cada programa: 'main' (página principal) y además
#   'mas'     -> una página extra con el botón ⋯, o
#   'paginas' -> hasta 4 páginas con pestañas de texto (LibreOffice).
#   'ventana' -> True: incluye los botones de acomodar ventanas (solo Terminal).
PROGRAMAS = {
    'navegador': dict(
        main=[ic('atras', [ALT, 'Left']), ic('adelante', [ALT, 'Right']), ic('recargar', [CTRL, 'R']),
              ic('url', [CTRL, 'L']), ic('buscar_web', [CTRL, 'K']), ic('nueva_pestana', [CTRL, 'T'])],
        mas=[DUCKDUCKGO, ic('cerrar_pestana', [CTRL, 'W']), ic('reabrir', [CTRL, SHIFT, 'T']),
             ic('pestana_ant', [CTRL, 'PageUp']), ic('pestana_sig', [CTRL, 'PageDown']),
             ic('search', [CTRL, 'F']), ic('marcador', [CTRL, 'D']), ic('historial', [CTRL, 'H']),
             ic('descargas', [CTRL, SHIFT, 'Y']), ic('privado', [CTRL, SHIFT, 'P']),
             ic('nueva_ventana', [CTRL, 'N']), *ZOOM, ic('pantalla_completa', 'F11')]),
    'video': dict(  # teclas de YouTube (Videos/Totem usa casi las mismas)
        main=[ic('atras', 'Left'), ic('play_pause', 'PlayPause'), ic('adelante', 'Right'),
              ic('pantalla_completa', 'F')],
        mas=[ic('subtitulos', 'C'), ic('velocidad_menos', [SHIFT, 'Comma']),
             ic('velocidad_mas', [SHIFT, 'Dot']), ic('volume_off', 'M'),
             ic('fast_forward', [SHIFT, 'N']), ic('primera', 'Num0')]),
    'archivos': dict(
        main=[ic('atras', [ALT, 'Left']), ic('adelante', [ALT, 'Right']), ic('arriba', [ALT, 'Up']),
              ic('carpeta_nueva', [CTRL, SHIFT, 'N']), ic('search', [CTRL, 'F']), ic('eliminar', 'Delete')],
        mas=[ic('renombrar', 'F2'), ic('ocultos', [CTRL, 'H']), ic('vista_lista', [CTRL, 'Num1']),
             ic('vista_cuadricula', [CTRL, 'Num2']), ic('propiedades', [CTRL, 'I']),
             ic('nueva_pestana', [CTRL, 'T']), ic('nueva_ventana', [CTRL, 'N']),
             ic('archivos', [ALT, 'Home']), *ZOOM]),
    # LibreOffice: página principal con pestañas (Formato/Párrafo/Insertar/Documento), como Word en Mac.
    'writer': dict(
        main=[ic('negrita', [CTRL, 'N']), ic('cursiva', [CTRL, 'K']), ic('subrayado', [CTRL, 'S']), *UNDO],
        paginas=[('tab_formato', LO_FORMATO), ('tab_parrafo', LO_PARRAFO + LO_TITULOS),
                 ('tab_insertar', LO_INSERTAR), ('tab_documento', LO_DOCUMENTO)]),
    'calc': dict(
        main=[ic('moneda', [CTRL, SHIFT, 'Num4']), ic('porcentaje', [CTRL, SHIFT, 'Num5']), ic('formato_celdas', [CTRL, 'Num1']),
              ic('autofiltro', [CTRL, SHIFT, 'L']), ic('fecha', [CTRL, 'Semicolon']), *UNDO],
        paginas=[('tab_formato', [b for b in LO_FORMATO if b.get('Icon') not in ('resaltado', 'estilos', 'agrandar', 'achicar')]),  # Calc no tiene atajo para tamaño de letra
                 ('tab_alinear', LO_ALINEAR),
                 ('tab_insertar', [b for b in LO_INSERTAR if b.get('Icon') not in ('tabla_color', 'salto_pagina')]),
                 ('tab_documento', [b for b in LO_DOCUMENTO if b.get('Icon') not in ('vista_web',)])]),
    'impress': dict(
        main=[ic('presentacion', 'F5'), ic('presentacion_aqui', [SHIFT, 'F5']),
              ic('atras', 'PageUp'), ic('adelante', 'PageDown'), *UNDO],
        paginas=[('tab_formato', [b for b in LO_FORMATO if b.get('Icon') not in ('resaltado', 'borrar_formato')]
                  + [ic('borrar_formato', [CTRL, SHIFT, 'M'])]),
                 ('tab_parrafo', LO_ALINEAR + [ic('sangria_menos', CSA + ['D']), ic('sangria_mas', CSA + ['I']),
                             ic('interlineado', [CTRL, 'Num1']), ic('interlineado_15', [CTRL, 'Num5']), ic('interlineado_2', [CTRL, 'Num2'])]),
                 ('tab_insertar', [b for b in LO_INSERTAR if b.get('Icon') not in ('salto_pagina',)]),
                 ('tab_documento', [b for b in LO_DOCUMENTO if b.get('Icon') not in ('vista_web', 'contar')])]),
    'texto': dict(  # Editor de texto de GNOME (bloc de notas)
        main=[ic('nuevo_doc', [CTRL, 'N']), ic('abrir', [CTRL, 'O']), ic('guardar', [CTRL, 'S']),
              ic('search', [CTRL, 'F']), ic('reemplazar', [CTRL, 'H']), *UNDO_GTK],
        mas=[ic('guardar_como', [CTRL, SHIFT, 'S']), ic('ir_linea', [CTRL, 'I']),
             ic('nueva_pestana', [CTRL, 'T']), ic('cerrar_pestana', [CTRL, 'W']),
             ic('pestana_ant', [CTRL, ALT, 'PageUp']), ic('pestana_sig', [CTRL, ALT, 'PageDown']),
             *ZOOM, ic('imprimir', [CTRL, 'P']), ic('pantalla_completa', 'F11')]),
    'codium': dict(  # VSCodium / Code - OSS: atajos de fábrica de VS Code en Linux.
        # Evitados por chocar con GNOME: Ctrl+Alt+↑↓ (multicursor), Ctrl+Shift+Alt+↓ (duplicar línea),
        # Alt+F5..F10. Página principal + 4 pestañas.
        main=[ic('paleta', [CTRL, SHIFT, 'P']), ic('search', [CTRL, 'P']), ic('explorador', [CTRL, SHIFT, 'E']),
              ic('buscar_proyecto', [CTRL, SHIFT, 'F']), ic('git', [CTRL, SHIFT, 'G']),
              ic('terminal_int', [CTRL, 'Grave']), ic('comentar', [CTRL, 'Slash']), ic('guardar', [CTRL, 'S']),
              ic('deshacer', [CTRL, 'Z']), ic('rehacer', [CTRL, SHIFT, 'Z']),
              ic('continuar', 'F5'), ic('definicion', 'F12')],
        paginas=[
            ('tab_edicion', [
                ic('deshacer', [CTRL, 'Z']), ic('rehacer', [CTRL, SHIFT, 'Z']),
                ic('linea_arriba', [ALT, 'Up']), ic('linea_abajo', [ALT, 'Down']),
                ic('borrar_linea', [CTRL, SHIFT, 'K']), ic('siguiente_coincidencia', [CTRL, 'D']),
                ic('todas_coincidencias', [CTRL, SHIFT, 'L']), ic('comentar_bloque', [CTRL, SHIFT, 'A']),
                ic('sangria_menos', [CTRL, 'LeftBrace']), ic('sangria_mas', [CTRL, 'RightBrace']),
                ic('plegar', [CTRL, SHIFT, 'LeftBrace']), ic('desplegar', [CTRL, SHIFT, 'RightBrace']),
                ic('arreglo_rapido', [CTRL, 'Dot']), ic('formatear', [CTRL, SHIFT, 'I'])]),
            ('tab_navegacion', [
                ic('definicion', 'F12'), ic('ver_definicion', [ALT, 'F12']), ic('referencias', [SHIFT, 'F12']),
                ic('simbolo_codigo', [CTRL, SHIFT, 'O']), ic('ir_linea', [CTRL, 'G']),
                ic('atras', [CTRL, ALT, 'Minus']), ic('adelante', [CTRL, SHIFT, 'Minus']),
                ic('problema_ant', [SHIFT, 'F8']), ic('problema_sig', 'F8'), ic('renombrar', 'F2'),
                ic('pestana_ant', [CTRL, 'PageUp']), ic('pestana_sig', [CTRL, 'PageDown']),
                ic('cerrar_pestana', [CTRL, 'W']), ic('reabrir', [CTRL, SHIFT, 'T'])]),
            ('tab_depurar', [
                ic('continuar', 'F5'), ic('detener', [SHIFT, 'F5']), ic('reiniciar_dep', [CTRL, SHIFT, 'F5']),
                ic('paso_encima', 'F10'), ic('paso_dentro', 'F11'), ic('paso_fuera', [SHIFT, 'F11']),
                ic('breakpoint', 'F9'), ic('ejecutar', [CTRL, 'F5']), ic('consola', [CTRL, SHIFT, 'Y']),
                ic('depurar', [CTRL, SHIFT, 'D'])]),
            ('tab_vista', [
                ic('barra_lateral', [CTRL, 'B']), ic('panel_inferior', [CTRL, 'J']),
                ic('terminal_nueva', [CTRL, SHIFT, 'Grave']), ic('dividir', [CTRL, 'Backslash']),
                ic('git', [CTRL, SHIFT, 'G']), ic('extensiones', [CTRL, SHIFT, 'X']),
                ic('problemas', [CTRL, SHIFT, 'M']), ic('vista_previa_md', [CTRL, SHIFT, 'V']),
                ic('ajuste_linea', [ALT, 'Z']), ic('ajustes_codigo', [CTRL, 'Comma']), *ZOOM,
                ic('pantalla_completa', 'F11')]),
        ]),
    'correo': dict(  # Evolution
        main=[ic('redactar', [CTRL, SHIFT, 'M']), ic('responder', [CTRL, 'R']),
              ic('responder_todos', [CTRL, SHIFT, 'R']), ic('reenviar', [CTRL, 'F']),
              ic('enviar_recibir', 'F12'), ic('eliminar', 'Delete')],
        mas=[ic('marcar_leido', [CTRL, 'K']), ic('search', [CTRL, SHIFT, 'F']), ic('imprimir', [CTRL, 'P'])]),
    'calendario': dict(  # Calendario de GNOME
        main=[ic('evento_nuevo', [CTRL, 'N']), ic('hoy', [CTRL, 'T']),
              ic('atras', [ALT, 'Left']), ic('adelante', [ALT, 'Right']), ic('search', [CTRL, 'F'])],
        mas=[]),
    'generica': dict(  # cualquier otra app con ventana: atajos comunes de casi todas las apps
        main=[ic('nuevo_doc', [CTRL, 'N']), ic('abrir', [CTRL, 'O']), ic('guardar', [CTRL, 'S']),
              ic('search', [CTRL, 'F']), *UNDO_GTK],
        mas=[ic('guardar_como', [CTRL, SHIFT, 'S']), ic('imprimir', [CTRL, 'P']), *ZOOM,
             ic('pantalla_completa', 'F11'), *VENTANA]),
    'pdf': dict(
        main=[ic('atras', 'P'), ic('adelante', 'N'), *ZOOM, ic('ajustar_ancho', 'W'), ic('search', [CTRL, 'F'])],
        mas=[ic('primera', [CTRL, 'Home']), ic('ultima', [CTRL, 'End']),
             ic('girar', [CTRL, 'Left']), ic('presentacion', 'F5'), ic('pantalla_completa', 'F11'),
             ic('imprimir', [CTRL, 'P'])]),
    'imagenes': dict(
        main=[ic('atras', 'Left'), ic('adelante', 'Right'), ic('girar', [CTRL, 'R']), *ZOOM,
              ic('eliminar', 'Delete')],
        mas=[ic('pantalla_completa', 'F11'), ic('propiedades', [ALT, 'Enter']),
             ic('primera', 'Home'), ic('ultima', 'End')]),
    'musica': dict(
        main=[ic('fast_rewind', 'PreviousSong'), ic('play_pause', 'PlayPause'), ic('fast_forward', 'NextSong')],
        mas=[]),
    'terminal': dict(  # acomodar ventana (◧ ◨ ⬆ ⬇ _) va en la página ⋯, no en la principal
        # claude_terminal: Super+Alt+C = pestaña nueva con Claude (atajo propio de GNOME)
        main=[ic('claude_terminal', [SUPER, ALT, 'C']),
              ic('nueva_pestana', [CTRL, SHIFT, 'T']), ic('cerrar_pestana', [CTRL, SHIFT, 'W']),
              ic('pestana_ant', [CTRL, 'PageUp']), ic('pestana_sig', [CTRL, 'PageDown']),
              ic('limpiar', [CTRL, 'L']), ic('detener', [CTRL, 'C'])],
        mas=[*VENTANA, ic('search', [CTRL, SHIFT, 'F']), ic('buscar_historial', [CTRL, 'R']), ic('tabulador', 'Tab'),
             ic('historial', 'Up'), ic('nueva_ventana', [CTRL, SHIFT, 'N']),
             ic('zoom_menos', [CTRL, 'Minus']), ic('zoom_mas', [CTRL, SHIFT, 'Equal']),
             ic('pantalla_completa', 'F11')]),
}

# Reglas: de arriba hacia abajo, gana la primera. Regex de Python sobre clase y título.
REGLAS = [
    ('video', '(?i)firefox', '(?i)youtube'),
    ('video', '(?i)totem|showtime|vlc|mpv', None),
    ('navegador', '(?i)firefox|chrom|brave', None),
    ('archivos', '(?i)nautilus', None),
    ('writer', '(?i)libreoffice|soffice', '(?i)writer'),
    ('calc', '(?i)libreoffice|soffice', '(?i)calc'),
    ('impress', '(?i)libreoffice|soffice', '(?i)impress'),
    ('texto', '(?i)texteditor|gedit', None),
    ('pdf', '(?i)evince|papers', None),
    ('imagenes', '(?i)loupe|eog|shotwell', None),
    ('musica', '(?i)gnome\\.music|rhythmbox|lollypop', None),
    ('terminal', '(?i)gnome\\.terminal|ptyxis|console', None),
    ('codium', '(?i)codium|code-oss|^code$', None),
    ('correo', '(?i)evolution', None),
    ('calendario', '(?i)gnome\\.calendar', None),
    # Al final: cualquier otra ventana (clase no vacía) -> barra genérica.
    # Sin ventana activa (escritorio, actividades) -> barra principal con medidores.
    ('generica', '.', None),
]

# --------------------------------------------------------------- TOML
def val(v):
    if isinstance(v, list):
        return '[' + ', '.join(val(x) for x in v) + ']'
    if isinstance(v, int):
        return str(v)
    return json.dumps(v, ensure_ascii=False)

def keys(name, lst):
    rows = ''.join('    { ' + ', '.join(f'{k} = {val(v)}' for k, v in b.items()) + ' },\n' for b in lst)
    return f'{name} = [\n{rows}]\n'

def paginas(prog):
    """[(etiqueta, botones)] de las páginas extra del programa (máx. 4)."""
    if prog.get('paginas'):
        return prog['paginas'][:4]
    return [('mas', prog['mas'])] if prog.get('mas') else []

def app_layer(prog):
    """Página principal: acciones | [ventanas] | pestañas o ⋯ | 😀 controles."""
    botones = list(prog['main'])
    if len(botones) <= 3:   # pocos botones (música): más grandes
        botones = [dict(b, Stretch=2) for b in botones]
    pags = paginas(prog)
    if prog.get('paginas'):
        tabs = [ic(nombre, PAGINAS[i]) for i, (nombre, _) in enumerate(pags)]   # pestañas = íconos
    else:
        tabs = [MAS] if pags else []
    ventana = VENTANA if prog.get('ventana') else []
    fin = tabs + [ABRIR_EMOJIS, CONTROLES]
    usados = sum(b.get('Stretch', 1) for b in botones + ventana + fin)
    hueco = [dict(Stretch=16 - usados)] if usados < 16 else []
    return botones + hueco + ventana + fin

def capas_extra(prog):
    """{'MoreLayerKeys': [...], 'More2LayerKeys': [...], ...}: cada página con su × al inicio."""
    nombres = ['MoreLayerKeys', 'More2LayerKeys', 'More3LayerKeys', 'More4LayerKeys']
    return {nombres[i]: [ic('cerrar', PAGINAS[i])] + botones for i, (_, botones) in enumerate(paginas(prog))}

def todos_los_iconos():
    capas = [SISTEMA, LANZADORES, BARRA_EMOJIS, VENTANA,
             [ABRIR_EMOJIS, CONTROLES, ic('cerrar', 'Fn'), MAS, VOLVER]]
    for p in PROGRAMAS.values():
        capas.append(p['main'])
        capas += [b for _, b in paginas(p)]
        capas.append([ic(n, 'Fn') for n, _ in paginas(p)])   # íconos de las pestañas
    return sorted({b['Icon'] for capa in capas for b in capa if 'Icon' in b})

def falta(icon):
    return not any(os.path.exists(f'{d}/{icon}.{ext}') for d in ICON_DIRS if d for ext in ('svg', 'png'))

# Barra fuera de los programas: solo lo esencial; el resto en ⋯ (Fn sigue siendo F1-F12).
def _sis(nombre):
    return next(b for b in SISTEMA if b['Icon'] == nombre)

BASE_PRINCIPAL = [_sis(n) for n in ('brightness_low', 'brightness_high', 'play_pause',
                                    'volume_off', 'volume_down', 'volume_up', 'terminal')]
BASE_MAS = [b for b in SISTEMA if b not in BASE_PRINCIPAL] + LANZADORES

# Monitor de rendimiento (parche propio de tiny-dfr): gráfica de CPU en vivo + % + barra de RAM.
# Al tocarlo: Super+Alt+M = Monitor del sistema (atajo propio de GNOME).
# Medidores (parche propio de tiny-dfr): CPU (gráfica + % + RAM), núcleos (barra por núcleo)
# y disco (barra + %). Tocar CPU/núcleos: Super+Alt+M = Monitor del sistema;
# tocar disco: Super+Alt+D = Analizador de uso de disco (atajos propios de GNOME).
MEDIDORES = [
    dict(Monitor='cpu', Action=[SUPER, ALT, 'M'], Stretch=3),
    dict(Monitor='nucleos', Action=[SUPER, ALT, 'M'], Stretch=2),
    dict(Monitor='disco', Action=[SUPER, ALT, 'D'], Stretch=2),
]

def base_principal():
    fin = [MAS, ABRIR_EMOJIS]
    usados = len(BASE_PRINCIPAL) + len(fin) + sum(m['Stretch'] for m in MEDIDORES)
    hueco = [dict(Stretch=16 - usados)] if usados < 16 else []
    return BASE_PRINCIPAL[:6] + hueco + MEDIDORES + BASE_PRINCIPAL[6:] + fin


def main(salida):
    faltan = [i for i in todos_los_iconos() if falta(i)]
    if faltan:
        sys.exit(f'Faltan íconos (tiny-dfr se caería): {faltan}')
    out = [__doc__.replace('"""', '').strip().replace('\n', '\n# ').join(['# ', '\n']),
           '# GENERADO por ~/src/touchbar-extras/generar-layouts.py; edita ese script.\n',
           '[base]\nMediaLayerDefault = true\n',
           keys('MediaLayerKeys', base_principal()),
           keys('MoreLayerKeys', [VOLVER] + BASE_MAS),
           keys('EmojiLayerKeys', BARRA_EMOJIS)]
    for nombre, clase, titulo in REGLAS:
        out.append(f'\n[[rule]]\nlayout = "{nombre}"\nclass = {val(clase)}\n'
                   + (f'title = {val(titulo)}\n' if titulo else ''))
    for nombre, prog in PROGRAMAS.items():
        out.append(f'\n[layout.{nombre}]\n' + keys('MediaLayerKeys', app_layer(prog))
                   + keys('More5LayerKeys', [ic('cerrar', 'Macro5')] + SISTEMA + LANZADORES)
                   + ''.join(keys(n, b) for n, b in capas_extra(prog).items()))
    with open(salida, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out))
    print(f'{salida}: {len(PROGRAMAS)} programas, {len(REGLAS)} reglas, {len(todos_los_iconos())} íconos verificados')

if __name__ == '__main__':
    main(sys.argv[1])
