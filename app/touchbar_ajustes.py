#!/usr/bin/env python3
"""Touch Bar: app para ver y cambiar los botones de la barra (GTK 4 + libadwaita)."""
import copy
import os
import shutil
import sys
import tempfile
import time

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('Pango', '1.0')
from gi.repository import Adw, Gdk, Gio, GLib, GObject, Graphene, Gsk, Gtk, Pango  # noqa: E402

import modelo as m  # noqa: E402

APP_ID = 'io.github.ulidevh.TouchBar'
DATOS = os.path.join(GLib.get_user_data_dir(), 'touchbar-ajustes')
ICONOS_NUEVOS = os.path.join(DATOS, 'iconos')           # emojis aún sin instalar
ANTERIORES = os.path.join(DATOS, 'anteriores')
ORIGINALES = next((r for r in (os.path.join(m.AQUI, 'originales.toml'),
                               os.path.join(m.AQUI, '..', 'botones', 'layouts.toml'))
                   if os.path.exists(r)), None)

NOMBRES = {'navegador': 'Navegador', 'video': 'YouTube y videos', 'archivos': 'Archivos',
           'writer': 'LibreOffice Writer', 'calc': 'LibreOffice Calc', 'impress': 'LibreOffice Impress',
           'texto': 'Editor de texto', 'codium': 'VSCodium', 'correo': 'Correo',
           'calendario': 'Calendario', 'generica': 'Otras aplicaciones', 'pdf': 'Documentos PDF',
           'imagenes': 'Imágenes', 'musica': 'Música', 'terminal': 'Terminal'}
TECLAS_ES = {'LeftCtrl': 'Ctrl', 'RightCtrl': 'Ctrl der.', 'LeftShift': 'Mayús', 'RightShift': 'Mayús der.',
             'LeftAlt': 'Alt', 'RightAlt': 'Alt der.', 'LeftMeta': 'Super', 'Left': '←', 'Right': '→',
             'Up': '↑', 'Down': '↓', 'Enter': 'Enter', 'Space': 'Espacio', 'Delete': 'Supr',
             'Backspace': 'Retroceso', 'PageUp': 'Re Pág', 'PageDown': 'Av Pág', 'Home': 'Inicio', 'End': 'Fin',
             'Comma': ',', 'Dot': '.', 'Slash': '/', 'Backslash': '\\', 'Minus': '-', 'Equal': '=',
             'Semicolon': ';', 'Grave': '`', 'LeftBrace': '[', 'RightBrace': ']', 'Apostrophe': "'",
             'KpPlus': '+ (numérico)', 'KpMinus': '- (numérico)'}
ESPECIALES = [('BrightnessDown', 'Bajar brillo'), ('BrightnessUp', 'Subir brillo'),
              ('Mute', 'Silenciar'), ('VolumeDown', 'Bajar volumen'), ('VolumeUp', 'Subir volumen'),
              ('MicMute', 'Silenciar micrófono'), ('PlayPause', 'Reproducir o pausar'),
              ('PreviousSong', 'Canción anterior'), ('NextSong', 'Canción siguiente'),
              ('Print', 'Captura de pantalla'), ('Search', 'Buscar'), ('File', 'Abrir Archivos'),
              ('Calc', 'Abrir Calculadora'), ('IllumDown', 'Bajar luz del teclado'),
              ('IllumUp', 'Subir luz del teclado')]
TIPOS = [('atajo', 'Enviar un atajo'), ('texto', 'Escribir texto o emoji'), ('pagina', 'Abrir o cerrar una página'),
         ('medidor', 'Mostrar un medidor'), ('espacio', 'Espacio vacío')]
TITULO_CAPA = {'MoreLayerKeys': 'Página 1', 'More2LayerKeys': 'Página 2', 'More3LayerKeys': 'Página 3',
               'More4LayerKeys': 'Página 4', 'More5LayerKeys': 'Controles del sistema',
               'EmojiLayerKeys': 'Emojis'}
CSS = """
.barra { background: #000; border-radius: 10px; padding: 8px; }
.barra button { background: #2b2b2b; color: #fff; min-height: 38px; min-width: 24px; padding: 0 2px;
                border-radius: 7px; border: 2px solid transparent; box-shadow: none; }
.barra button:hover { background: #3a3a3a; }
.barra button.espacio { background: transparent; border: 1px dashed #444; }
.barra button.elegido { border: 2px solid @accent_bg_color; }
.barra button.destino { background: @accent_bg_color; }
.iconos { background: #1c1c1c; color: #fff; border-radius: 10px; }
"""


def tecla_es(t):
    return dict(ESPECIALES).get(t) or TECLAS_ES.get(t) or (t[3:] if t[:3] == 'Num' and t[3:].isdigit() else t)


def atajo_es(teclas):
    return ' + '.join(tecla_es(t) for t in teclas) or 'Ninguno'


def nombre_programa(ident):
    return NOMBRES.get(ident) or ident.replace('_', ' ').capitalize()


def tipo_de(b):
    if 'Monitor' in b:
        return 'medidor'
    if 'Type' in b:
        return 'texto'
    if m.pagina_que_abre(b):
        return 'pagina'
    return 'atajo' if m.acciones(b) else 'espacio'


def describir(b):
    tipo = tipo_de(b)
    if tipo == 'medidor':
        return f'Medidor: {m.MEDIDORES.get(b["Monitor"], b["Monitor"])}'
    if tipo == 'texto':
        return f'Escribe: {b["Type"].strip()}'
    if tipo == 'pagina':
        return f'Abre o cierra: {TITULO_CAPA[m.pagina_que_abre(b)]}'
    return atajo_es(m.acciones(b)) if tipo == 'atajo' else 'Espacio vacío'


def imagen(nombre, lado=24):
    ruta = m.ruta_icono(nombre, [ICONOS_NUEVOS])
    img = Gtk.Image.new_from_file(ruta) if ruta else Gtk.Image.new_from_icon_name('image-missing-symbolic')
    img.set_pixel_size(lado)
    return img


def crear_icono_emoji(texto):
    """PNG de 48x48, como los de generar-emojis.py. Devuelve el nombre del ícono."""
    nombre = m.nombre_emoji(texto)
    if m.ruta_icono(nombre, [ICONOS_NUEVOS]):
        return nombre
    os.makedirs(ICONOS_NUEVOS, exist_ok=True)
    capa = Gtk.Label().create_pango_layout(None)
    fuente = Pango.FontDescription('Noto Color Emoji')
    fuente.set_absolute_size(38 * Pango.SCALE)
    capa.set_font_description(fuente)
    capa.set_text(texto, -1)
    tinta, _ = capa.get_pixel_extents()
    foto = Gtk.Snapshot.new()
    foto.translate(Graphene.Point().init((48 - tinta.width) / 2 - tinta.x, (48 - tinta.height) / 2 - tinta.y))
    foto.append_layout(capa, Gdk.RGBA(1, 1, 1, 1))
    dibujante = Gsk.CairoRenderer.new()
    dibujante.realize_for_display(Gdk.Display.get_default())
    try:
        textura = dibujante.render_texture(foto.to_node(), Graphene.Rect().init(0, 0, 48, 48))
        textura.save_to_png(os.path.join(ICONOS_NUEVOS, nombre + '.png'))
    finally:
        dibujante.unrealize()
    return nombre


def es_emoji(texto):
    return 0 < len(texto) <= 8 and all(ord(c) > 0x2190 or ord(c) == 0x200d for c in texto)


def lista_vacia(contenedor):
    while (hijo := contenedor.get_first_child()):
        contenedor.remove(hijo)


class Ventana(Adw.ApplicationWindow):
    def __init__(self, app, ruta=m.RUTA):
        super().__init__(application=app, title='Touch Bar', default_width=1080, default_height=720)
        self.ruta = ruta
        self.m = m.Modelo(ruta)
        self.programa, self.capa, self.sel = None, 'MediaLayerKeys', 0
        self.recientes = []
        self._cargando = False
        self._construir()
        self.refrescar_lista()
        self.refrescar()
        GLib.timeout_add(1000, self._mirar_ventana)
        self.connect('close-request', self._al_cerrar)

    # ------------------------------------------------------------ interfaz
    def _construir(self):
        self.avisos = Adw.ToastOverlay()
        self.set_content(self.avisos)
        vista = Adw.NavigationSplitView(min_sidebar_width=230, max_sidebar_width=270)
        self.avisos.set_child(vista)

        # barra lateral
        lado = Adw.ToolbarView()
        cab = Adw.HeaderBar()
        mas = Gtk.Button(icon_name='list-add-symbolic', tooltip_text='Agregar un programa')
        mas.connect('clicked', lambda *_: self.dialogo_programa())
        cab.pack_start(mas)
        lado.add_top_bar(cab)
        self.lista = Gtk.ListBox(css_classes=['navigation-sidebar'])
        self.lista.connect('row-selected', self._al_elegir_fila)
        self.lista.set_header_func(self._encabezado)
        lado.set_content(Gtk.ScrolledWindow(child=self.lista, hscrollbar_policy=Gtk.PolicyType.NEVER))
        vista.set_sidebar(Adw.NavigationPage(title='Touch Bar', child=lado))

        # contenido
        cuerpo = Adw.ToolbarView()
        cab = Adw.HeaderBar()
        self.b_deshacer = Gtk.Button(icon_name='edit-undo-symbolic', tooltip_text='Deshacer', action_name='win.deshacer')
        self.b_rehacer = Gtk.Button(icon_name='edit-redo-symbolic', tooltip_text='Rehacer', action_name='win.rehacer')
        cab.pack_start(self.b_deshacer)
        cab.pack_start(self.b_rehacer)
        menu = Gio.Menu()
        menu.append('Recuperar una versión anterior…', 'win.anteriores')
        menu.append('Volver a los botones originales', 'win.originales')
        menu.append('Quitar este programa', 'win.quitar')
        cab.pack_end(Gtk.MenuButton(icon_name='open-menu-symbolic', menu_model=menu, tooltip_text='Menú'))
        self.b_aplicar = Gtk.Button(label='Aplicar', css_classes=['suggested-action'], action_name='win.aplicar')
        cab.pack_end(self.b_aplicar)
        cuerpo.add_top_bar(cab)
        for nombre, funcion, tecla in [('deshacer', self.deshacer, '<Ctrl>z'), ('rehacer', self.rehacer, '<Ctrl><Shift>z'),
                                       ('aplicar', self.aplicar, '<Ctrl>s'), ('anteriores', self.dialogo_anteriores, None),
                                       ('originales', self.originales, None), ('quitar', self.quitar_programa, None)]:
            accion = Gio.SimpleAction.new(nombre, None)
            accion.connect('activate', lambda _a, _p, f=funcion: f())
            self.add_action(accion)
            if tecla:
                self.get_application().set_accels_for_action(f'win.{nombre}', [tecla])

        caja = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16,
                       margin_top=18, margin_bottom=24, margin_start=18, margin_end=18)
        self.paginas = Gtk.Box(css_classes=['linked'], halign=Gtk.Align.CENTER)
        caja.append(self.paginas)
        self.rejilla = Gtk.Grid(column_homogeneous=True, column_spacing=5, css_classes=['barra'])
        caja.append(Gtk.ScrolledWindow(child=self.rejilla, vscrollbar_policy=Gtk.PolicyType.NEVER,
                                       propagate_natural_height=True))
        self.nota = Gtk.Label(css_classes=['dim-label', 'caption'], wrap=True)
        caja.append(self.nota)

        orden = Gtk.Box(spacing=6, halign=Gtk.Align.CENTER)
        for icono, ayuda, f in [('go-previous-symbolic', 'Mover a la izquierda', lambda: self.mover(self.sel, self.sel - 1)),
                                ('go-next-symbolic', 'Mover a la derecha', lambda: self.mover(self.sel, self.sel + 1)),
                                ('list-add-symbolic', 'Agregar un botón después', self.agregar),
                                ('edit-copy-symbolic', 'Duplicar', self.duplicar),
                                ('user-trash-symbolic', 'Quitar el botón', self.quitar)]:
            b = Gtk.Button(icon_name=icono, tooltip_text=ayuda)
            b.connect('clicked', lambda _b, f=f: f())
            orden.append(b)
        caja.append(orden)

        self.grupo = Adw.PreferencesGroup(title='Botón')
        self.f_tipo = Adw.ComboRow(title='Qué hace', model=Gtk.StringList.new([t for _, t in TIPOS]))
        self.f_tipo.connect('notify::selected', self._al_cambiar_tipo)
        self.f_icono = Adw.ActionRow(title='Ícono')
        self.vista_icono = Gtk.Box(css_classes=['iconos'], valign=Gtk.Align.CENTER)
        b = Gtk.Button(label='Cambiar…', valign=Gtk.Align.CENTER)
        b.connect('clicked', lambda *_: self.dialogo_icono())
        self.f_icono.add_suffix(self.vista_icono)
        self.f_icono.add_suffix(b)
        self.f_atajo = Adw.ActionRow(title='Atajo')
        self.b_sin_atajo = Gtk.Button(icon_name='edit-clear-symbolic', valign=Gtk.Align.CENTER,
                                      css_classes=['flat'], tooltip_text='Sin atajo')
        self.b_sin_atajo.connect('clicked', lambda *_: self.cambiar(Action=None))
        b = Gtk.Button(label='Cambiar…', valign=Gtk.Align.CENTER)
        b.connect('clicked', lambda *_: self.dialogo_atajo())
        self.f_atajo.add_suffix(self.b_sin_atajo)
        self.f_atajo.add_suffix(b)
        self.f_texto = Adw.EntryRow(title='Texto que escribe', show_apply_button=True)
        self.f_texto.connect('apply', lambda f: self.poner_texto(f.get_text()))
        selector = Gtk.EmojiChooser()
        selector.connect('emoji-picked', lambda _s, e: self.poner_texto(e))
        self.f_texto.add_suffix(Gtk.MenuButton(icon_name='face-smile-symbolic', popover=selector, css_classes=['flat'],
                                               valign=Gtk.Align.CENTER, tooltip_text='Elegir un emoji'))
        self.f_enter = Adw.SwitchRow(title='Pulsar Enter al final')
        self.f_enter.connect('notify::active', self._al_cambiar_enter)
        self.f_pagina = Adw.ComboRow(title='Página')
        self.f_pagina.connect('notify::selected', self._al_cambiar_pagina)
        self.f_medidor = Adw.ComboRow(title='Medidor', model=Gtk.StringList.new(list(m.MEDIDORES.values())))
        self.f_medidor.connect('notify::selected', self._al_cambiar_medidor)
        self.f_ancho = Adw.SpinRow.new_with_range(1, 16, 1)
        self.f_ancho.set_title('Ancho')
        self.f_ancho.set_subtitle('En espacios de botón')
        self.f_ancho.connect('notify::value', self._al_cambiar_ancho)
        for f in (self.f_tipo, self.f_icono, self.f_atajo, self.f_texto, self.f_enter, self.f_pagina,
                  self.f_medidor, self.f_ancho):
            self.grupo.add(f)
        caja.append(Adw.Clamp(child=self.grupo, maximum_size=640))
        cuerpo.set_content(Gtk.ScrolledWindow(child=caja, hscrollbar_policy=Gtk.PolicyType.NEVER))
        self.pagina = Adw.NavigationPage(title='Barra principal', child=cuerpo)
        vista.set_content(self.pagina)

    def _encabezado(self, fila, antes):
        texto = fila.grupo if antes is None or antes.grupo != fila.grupo else None
        fila.set_header(Gtk.Label(label=texto, xalign=0, css_classes=['heading', 'dim-label'], margin_top=12,
                                  margin_start=12, margin_bottom=4) if texto else None)

    def refrescar_lista(self):
        self._cargando = True
        lista_vacia(self.lista)
        filas = [('General', 'Barra principal', None, 'MediaLayerKeys'),
                 ('General', 'Controles del sistema', '*', 'More5LayerKeys'),
                 ('General', 'Emojis', '*', 'EmojiLayerKeys')]
        filas += [('Programas', nombre_programa(p), p, 'MediaLayerKeys')
                  for p in sorted(self.m.datos['layout'], key=lambda p: (p == 'generica', nombre_programa(p).lower()))]
        elegida = None
        for grupo, titulo, programa, capa in filas:
            fila = Gtk.ListBoxRow(child=Gtk.Label(label=titulo, xalign=0, margin_top=8, margin_bottom=8))
            fila.grupo, fila.titulo, fila.programa, fila.capa = grupo, titulo, programa, capa
            self.lista.append(fila)
            if programa == self.programa and (programa != '*' or capa == self.capa):
                elegida = fila
        self._cargando = False
        self.lista.select_row(elegida or self.lista.get_row_at_index(0))

    def _al_elegir_fila(self, _lista, fila):
        if fila is None or self._cargando:
            return
        if fila.programa != self.programa or fila.programa == '*':
            self.programa, self.capa, self.sel = fila.programa, fila.capa, 0
        self.pagina.set_title(fila.titulo)
        self.refrescar()

    def ver_capa(self, capa):
        self.capa, self.sel = capa, 0
        self.refrescar()

    # ------------------------------------------------------------ dibujar
    @property
    def botones(self):
        return self.m.botones(self.programa, self.capa)

    @property
    def boton(self):
        b = self.botones
        return b[self.sel] if 0 <= self.sel < len(b) else None

    def refrescar(self):
        self._cargando = True
        try:
            self._refrescar()
        finally:
            self._cargando = False

    def _refrescar(self):
        for nombre, valor in [('deshacer', self.m.puede_deshacer), ('rehacer', self.m.puede_rehacer),
                              ('aplicar', self.m.modificado),
                              ('quitar', self.programa not in (None, '*', 'generica')),
                              ('originales', ORIGINALES is not None)]:
            self.lookup_action(nombre).set_enabled(valor)

        # pestañas de páginas
        lista_vacia(self.paginas)
        capas = [] if self.programa == '*' else self.m.capas_de(self.programa)
        self.paginas.set_visible(len(capas) > 1)
        for capa in capas:
            if capa == 'MediaLayerKeys':
                contenido = Gtk.Label(label='Principal')
            else:
                abre = next((b for b in self.m.botones(self.programa, 'MediaLayerKeys')
                             if m.pagina_que_abre(b) == capa and 'Icon' in b), None)
                contenido = Gtk.Label(label=TITULO_CAPA[capa])
                if abre:
                    ayuda = abre['Icon'].removeprefix('tab_').replace('_', ' ').capitalize()
                    ayuda = {'Parrafo': 'Párrafo', 'Edicion': 'Edición', 'Navegacion': 'Navegación'}.get(ayuda, ayuda)
                    contenido.set_label('Más' if abre['Icon'] == 'mas' else ayuda)
            t = Gtk.ToggleButton(child=contenido, active=capa == self.capa)
            t.connect('clicked', lambda _t, c=capa: self.ver_capa(c))
            self.paginas.append(t)

        # vista previa
        lista_vacia(self.rejilla)
        botones = self.botones
        self.sel = max(0, min(self.sel, len(botones) - 1))
        columna = 0
        for i, b in enumerate(botones):
            w = self._dibujar_boton(i, b)
            paso = max(1, b.get('Stretch', 1))
            self.rejilla.attach(w, columna, 0, paso, 1)
            columna += paso
        usados = m.ancho(botones)
        nota = f'{usados} de {m.MAX_ANCHO} espacios. Arrastra los botones para ordenarlos.'
        if self.programa == '*' and self.capa == 'More5LayerKeys':
            nota += ' Estos controles son los mismos en todos los programas.'
        self.nota.set_label(nota)
        self._refrescar_editor()

    def _dibujar_boton(self, i, b):
        w = Gtk.Button(tooltip_text=describir(b), hexpand=True)
        if 'Monitor' in b:
            w.set_child(Gtk.Label(label=m.MEDIDORES.get(b['Monitor'], '?'), ellipsize=Pango.EllipsizeMode.END))
        elif 'Icon' in b:
            w.set_child(imagen(b['Icon']))
        elif 'Text' in b:
            w.set_label(b['Text'])
        else:
            w.add_css_class('espacio')
        if i == self.sel:
            w.add_css_class('elegido')
        w.connect('clicked', lambda _w: self.elegir(i))
        origen = Gtk.DragSource(actions=Gdk.DragAction.MOVE)
        origen.connect('prepare', lambda *_: Gdk.ContentProvider.new_for_value(GObject.Value(GObject.TYPE_INT, i)))
        w.add_controller(origen)
        destino = Gtk.DropTarget.new(GObject.TYPE_INT, Gdk.DragAction.MOVE)
        destino.connect('enter', lambda *_: (w.add_css_class('destino'), Gdk.DragAction.MOVE)[1])
        destino.connect('leave', lambda *_: w.remove_css_class('destino'))
        destino.connect('drop', lambda _d, de, _x, _y: self._soltar(de, i))
        w.add_controller(destino)
        return w

    def _soltar(self, de, a):
        GLib.idle_add(lambda: self.mover(de, a) and False)      # no destruir el widget durante el arrastre
        return True

    def _refrescar_editor(self):
        b = self.boton
        self.grupo.set_visible(b is not None)
        if b is None:
            return
        tipo = tipo_de(b)
        self.grupo.set_description(describir(b))
        self.f_tipo.set_selected([t for t, _ in TIPOS].index(tipo))
        self.f_icono.set_visible(tipo in ('atajo', 'texto', 'pagina'))
        self.f_atajo.set_visible(tipo in ('atajo', 'texto', 'medidor'))
        self.f_texto.set_visible(tipo == 'texto')
        self.f_enter.set_visible(tipo == 'texto')
        self.f_pagina.set_visible(tipo == 'pagina')
        self.f_medidor.set_visible(tipo == 'medidor')
        lista_vacia(self.vista_icono)
        if 'Icon' in b:
            self.vista_icono.append(imagen(b['Icon'], 32))
        self.f_atajo.set_title({'texto': 'Atajo antes de escribir', 'medidor': 'Atajo al tocarlo'}.get(tipo, 'Atajo'))
        self.f_atajo.set_subtitle(GLib.markup_escape_text(atajo_es(m.acciones(b))))
        self.b_sin_atajo.set_visible(tipo != 'atajo' and bool(m.acciones(b)))
        if tipo == 'texto':
            self.f_texto.set_text(b['Type'].removesuffix('\n'))
            self.f_enter.set_active(b['Type'].endswith('\n'))
        if tipo == 'pagina':
            self._opciones = self._paginas_posibles()
            self.f_pagina.set_model(Gtk.StringList.new([TITULO_CAPA[c] for c in self._opciones]))
            self.f_pagina.set_selected(self._opciones.index(m.pagina_que_abre(b)))
        if tipo == 'medidor':
            self.f_medidor.set_selected(list(m.MEDIDORES).index(b['Monitor']) if b['Monitor'] in m.MEDIDORES else 0)
        self.f_ancho.set_value(b.get('Stretch', 1))

    def _paginas_posibles(self):
        if self.programa == '*':
            return [self.capa]
        # La barra principal no tiene página de controles: están en la página 1.
        return [c for c in m.PAGINAS.values() if self.programa is not None or c != 'More5LayerKeys']

    # ------------------------------------------------------------ cambios
    def poner(self, botones, sel=None):
        self.m.poner(self.programa, self.capa, botones)
        if sel is not None:
            self.sel = sel
        self.refrescar()

    def cambiar(self, **campos):
        """Cambia opciones del botón elegido; None quita la opción."""
        botones = copy.deepcopy(self.botones)
        b = botones[self.sel]
        for k, v in campos.items():
            if v is None:
                b.pop(k, None)
            else:
                b[k] = v
        if botones != self.botones:
            self.poner(botones)

    def elegir(self, i):
        self.sel = i
        GLib.idle_add(lambda: self.refrescar() and False)

    def mover(self, de, a):
        botones = copy.deepcopy(self.botones)
        if de != a and 0 <= de < len(botones) and 0 <= a < len(botones):
            botones.insert(a, botones.pop(de))
            self.poner(botones, a)

    def agregar(self):
        botones = copy.deepcopy(self.botones)
        if self.capa == 'EmojiLayerKeys':
            nuevo = {'Icon': crear_icono_emoji('😀'), 'Type': '😀'}
        else:
            nuevo = {'Icon': 'search', 'Action': ['LeftCtrl', 'F']}
        if m.ancho(botones) >= m.MAX_ANCHO:
            return self.avisar('No caben más botones en esta página')
        botones.insert(self.sel + 1, nuevo)
        self.poner(botones, min(self.sel + 1, len(botones) - 1))

    def duplicar(self):
        if self.boton is None:
            return
        if m.ancho(self.botones) + self.boton.get('Stretch', 1) > m.MAX_ANCHO:
            return self.avisar('No caben más botones en esta página')
        botones = copy.deepcopy(self.botones)
        botones.insert(self.sel + 1, copy.deepcopy(self.boton))
        self.poner(botones, self.sel + 1)

    def quitar(self):
        botones = copy.deepcopy(self.botones)
        if len(botones) <= 1:
            return self.avisar('La página necesita al menos un botón')
        del botones[self.sel]
        self.poner(botones)

    def _al_cambiar_tipo(self, fila, _p):
        if self._cargando:
            return
        tipo, b = TIPOS[fila.get_selected()][0], self.boton
        ancho_ = {'Stretch': b['Stretch']} if 'Stretch' in b else {}
        icono = b.get('Icon', 'search')
        if tipo == 'pagina':
            return self._poner_pagina(self._paginas_posibles()[0], {'Icon': b.get('Icon', 'mas'), **ancho_})
        normal = m.acciones(b) if not m.pagina_que_abre(b) else []
        nuevo = {'atajo': {'Icon': icono, 'Action': normal or ['LeftCtrl', 'F'], **ancho_},
                 'medidor': {'Monitor': 'cpu', 'Action': ['LeftMeta', 'LeftAlt', 'M'], 'Stretch': 3},
                 'espacio': {'Stretch': b.get('Stretch', 1)}}.get(tipo)
        if tipo == 'texto':
            nuevo = {'Icon': crear_icono_emoji('😀'), 'Type': '😀', **ancho_}
        botones = copy.deepcopy(self.botones)
        botones[self.sel] = nuevo
        self.poner(botones)

    def _poner_pagina(self, capa, boton):
        """El botón abre esa página; si no existe, la crea con su botón de salida."""
        botones = copy.deepcopy(self.botones)
        botones[self.sel] = {**boton, 'Action': m.TECLA_DE[capa]}
        self.m.poner(self.programa, self.capa, botones)
        seccion = self.m.datos['base'] if self.programa in (None, '*') else self.m.datos['layout'][self.programa]
        if capa not in seccion and capa not in self.m.datos['base']:
            seccion[capa] = [{'Icon': 'cerrar', 'Action': m.TECLA_DE[capa]}]
        elif capa not in seccion and capa.startswith('More'):
            seccion[capa] = [{'Icon': 'cerrar', 'Action': m.TECLA_DE[capa]}]
        self.refrescar()

    def _al_cambiar_pagina(self, fila, _p):
        if not self._cargando and fila.get_selected() < len(self._opciones):
            b = {k: v for k, v in self.boton.items() if k != 'Action'}
            self._poner_pagina(self._opciones[fila.get_selected()], b)

    def _al_cambiar_medidor(self, fila, _p):
        if not self._cargando:
            self.cambiar(Monitor=list(m.MEDIDORES)[fila.get_selected()])

    def _al_cambiar_ancho(self, fila, _p):
        if self._cargando:
            return
        n = int(fila.get_value())
        if m.ancho(self.botones) - self.boton.get('Stretch', 1) + n > m.MAX_ANCHO:
            self.avisar('No cabe en la barra')
            return self.refrescar()
        self.cambiar(Stretch=n if n > 1 else None)

    def poner_texto(self, texto):
        if not texto:
            return self.avisar('Escribe algún texto')
        campos = {'Type': texto + ('\n' if self.f_enter.get_active() else '')}
        if es_emoji(texto):
            campos['Icon'] = crear_icono_emoji(texto)
        self.cambiar(**campos)

    def _al_cambiar_enter(self, fila, _p):
        if not self._cargando:
            self.cambiar(Type=self.boton['Type'].removesuffix('\n') + ('\n' if fila.get_active() else ''))

    def deshacer(self):
        self.m.deshacer()
        self._tras_historial()

    def rehacer(self):
        self.m.rehacer()
        self._tras_historial()

    def _tras_historial(self):
        if self.programa not in (None, '*') and self.programa not in self.m.datos['layout']:
            self.programa, self.capa = None, 'MediaLayerKeys'
        if self.programa != '*' and self.capa not in self.m.capas_de(self.programa):
            self.capa = 'MediaLayerKeys'
        self.refrescar_lista()
        self.refrescar()

    # ------------------------------------------------------------ diálogos
    def avisar(self, texto):
        self.avisos.add_toast(Adw.Toast(title=GLib.markup_escape_text(texto), timeout=4))

    def preguntar(self, titulo, cuerpo, opciones, respuesta):
        d = Adw.AlertDialog(heading=titulo, body=cuerpo)
        for ident, texto, aspecto in opciones:
            d.add_response(ident, texto)
            d.set_response_appearance(ident, aspecto)
        d.set_close_response(opciones[0][0])
        d.connect('response', lambda _d, r: respuesta(r))
        d.present(self)

    def _dialogo(self, titulo, contenido, ancho=560, alto=560):
        vista = Adw.ToolbarView(content=contenido)
        vista.add_top_bar(Adw.HeaderBar())
        d = Adw.Dialog(title=titulo, child=vista, content_width=ancho, content_height=alto)
        d.present(self)
        return d

    def dialogo_icono(self):
        flujo = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=12, css_classes=['iconos'],
                            homogeneous=True, valign=Gtk.Align.START)
        buscar = Gtk.SearchEntry(placeholder_text='Buscar por nombre', margin_start=12, margin_end=12)
        for nombre in m.todos_los_iconos([ICONOS_NUEVOS]):
            b = Gtk.Button(child=imagen(nombre, 32), css_classes=['flat'], tooltip_text=nombre.replace('_', ' '))
            b.connect('clicked', lambda _b, n=nombre: (d.close(), self.cambiar(Icon=n, Text=None)))
            hijo = Gtk.FlowBoxChild(child=b, focusable=False)
            hijo.nombre = nombre.replace('_', ' ')
            flujo.append(hijo)
        flujo.set_filter_func(lambda h: buscar.get_text().lower() in h.nombre)
        buscar.connect('search-changed', lambda *_: flujo.invalidate_filter())
        caja = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        caja.append(buscar)
        caja.append(Gtk.ScrolledWindow(child=flujo, vexpand=True, margin_start=12, margin_end=12, margin_bottom=12))
        d = self._dialogo('Elegir ícono', caja)

    def dialogo_atajo(self):
        estado = Gtk.Label(label='En el teclado de la Mac, por ejemplo Ctrl + S', wrap=True, margin_bottom=12,
                           css_classes=['dim-label'])
        lista = Gtk.ListBox(css_classes=['boxed-list'], selection_mode=Gtk.SelectionMode.NONE)
        for tecla, nombre in ESPECIALES:
            fila = Adw.ActionRow(title=nombre, activatable=True)
            fila.connect('activated', lambda _f, t=tecla: elegir([t]))
            lista.append(fila)
        caja = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_start=18, margin_end=18, margin_bottom=18)
        caja.append(Gtk.Image(icon_name='input-keyboard-symbolic', pixel_size=64, margin_top=12,
                              css_classes=['dim-label']))
        caja.append(Gtk.Label(label='Pulsa el atajo', css_classes=['title-1']))
        caja.append(estado)
        caja.append(Gtk.Label(label='O elige una función', xalign=0, css_classes=['heading']))
        caja.append(lista)
        d = self._dialogo('Cambiar atajo', Gtk.ScrolledWindow(child=caja))

        def elegir(teclas):
            d.close()
            self.cambiar(Action=teclas if len(teclas) > 1 else teclas[0])

        def al_pulsar(_c, keyval, keycode, mods):
            if Gdk.keyval_name(keyval) in MODIFICADORES:
                return True
            tecla = m.POR_CODIGO.get(keycode - 8)           # GTK suma 8 al código del kernel
            if tecla is None or tecla in m.PAGINAS:
                estado.set_label('Esa tecla no se puede usar. Prueba con otra.')
                return True
            elegir([t for mascara, t in MASCARAS if mods & mascara] + [tecla])
            return True

        control = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        control.connect('key-pressed', al_pulsar)
        self.add_controller(control)
        self.captura_teclas = control
        superficie = self.get_surface()
        if isinstance(superficie, Gdk.Toplevel):
            superficie.inhibit_system_shortcuts(None)       # para poder grabar Super + …

        def al_cerrar(*_):
            self.remove_controller(control)
            if isinstance(superficie, Gdk.Toplevel):
                superficie.restore_system_shortcuts()
        d.connect('closed', al_cerrar)

    def _mirar_ventana(self):
        """Recuerda las últimas ventanas usadas, para ofrecerlas al agregar un programa."""
        try:
            with open(os.path.join(GLib.get_user_runtime_dir(), 'touchbar-ventana'), encoding='utf-8') as f:
                clase = f.readline().strip()
        except OSError:
            return True
        if clase and clase not in (APP_ID, 'touchbar_ajustes.py'):
            self.recientes = [clase, *(c for c in self.recientes if c != clase)][:6]
        return True

    def dialogo_programa(self):
        lista = Gtk.ListBox(css_classes=['boxed-list'], selection_mode=Gtk.SelectionMode.NONE, valign=Gtk.Align.START)
        buscar = Gtk.SearchEntry(placeholder_text='Buscar aplicación')
        apps = {}
        for a in Gio.AppInfo.get_all():
            if a.should_show() and a.get_id():
                clases = [a.get_id().removesuffix('.desktop')]
                if isinstance(a, Gio.DesktopAppInfo) if hasattr(Gio, 'DesktopAppInfo') else hasattr(a, 'get_startup_wm_class'):
                    if a.get_startup_wm_class():
                        clases.append(a.get_startup_wm_class())
                apps[a.get_id()] = (a.get_display_name(), clases, a.get_icon())
        conocidas = {c.lower() for _, cs, _ in apps.values() for c in cs}
        filas = [(c, [c], None) for c in self.recientes if c.lower() not in conocidas]
        filas += sorted(apps.values(), key=lambda x: x[0].lower())
        for nombre, clases, icono in filas:
            fila = Adw.ActionRow(title=GLib.markup_escape_text(nombre), activatable=True)
            fila.add_prefix(Gtk.Image(gicon=icono or Gio.ThemedIcon.new('application-x-executable'), pixel_size=32))
            actual = next((r for r in map(self.m.regla_para, clases) if r and r != 'generica'), None)
            if actual:
                fila.set_subtitle(f'Ya usa la barra «{GLib.markup_escape_text(nombre_programa(actual))}»')
            fila.texto = nombre.lower()
            fila.connect('activated', lambda _f, n=nombre, c=clases, x=actual: elegir(n, c, x))
            lista.append(fila)
        lista.set_filter_func(lambda f: buscar.get_text().lower() in f.texto)
        buscar.connect('search-changed', lambda *_: lista.invalidate_filter())
        caja = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_start=12, margin_end=12)
        caja.append(buscar)
        caja.append(Gtk.ScrolledWindow(child=lista, vexpand=True, margin_bottom=12))
        d = self._dialogo('Agregar un programa', caja)

        def elegir(nombre, clases, actual):
            d.close()
            self.programa = actual or self.m.agregar_programa(nombre, clases)
            self.capa, self.sel = 'MediaLayerKeys', 0
            self.refrescar_lista()
            self.avisar('Ese programa ya tenía barra' if actual else
                        'Barra creada a partir de la genérica. Cámbiala y pulsa Aplicar.')

    def quitar_programa(self):
        ident = self.programa
        def respuesta(r):
            if r == 'quitar':
                self.m.quitar_programa(ident)
                self._tras_historial()
        self.preguntar(f'¿Quitar la barra de {nombre_programa(ident)}?',
                       'Ese programa usará la barra de otra regla o la de «Otras aplicaciones».',
                       [('no', 'Cancelar', Adw.ResponseAppearance.DEFAULT),
                        ('quitar', 'Quitar', Adw.ResponseAppearance.DESTRUCTIVE)], respuesta)

    def _cargar_version(self, ruta, aviso):
        try:
            self.m.reemplazar(ruta)
        except (OSError, ValueError) as e:
            return self.avisar(f'No se pudo leer: {e}')
        self._tras_historial()
        self.avisar(aviso)

    def originales(self):
        self._cargar_version(ORIGINALES, 'Botones originales cargados. Pulsa Aplicar para usarlos.')

    def dialogo_anteriores(self):
        archivos = sorted(os.listdir(ANTERIORES), reverse=True) if os.path.isdir(ANTERIORES) else []
        if not archivos:
            return self.avisar('Todavía no hay versiones anteriores')
        lista = Gtk.ListBox(css_classes=['boxed-list'], selection_mode=Gtk.SelectionMode.NONE, valign=Gtk.Align.START,
                            margin_start=12, margin_end=12, margin_bottom=12)
        for a in archivos:
            fila = Adw.ActionRow(title=a.removesuffix('.toml').replace('_', '  '), activatable=True)
            fila.connect('activated', lambda _f, a=a: (d.close(), self._cargar_version(
                os.path.join(ANTERIORES, a), 'Versión anterior cargada. Pulsa Aplicar para usarla.')))
            lista.append(fila)
        d = self._dialogo('Versiones anteriores', Gtk.ScrolledWindow(child=lista), 420, 420)

    # ------------------------------------------------------------ guardar
    def aplicar(self):
        fallos = self.m.errores([ICONOS_NUEVOS])
        if fallos:
            return self.preguntar('Hay algo que corregir', '\n'.join('• ' + f for f in fallos[:8]),
                                  [('ok', 'Entendido', Adw.ResponseAppearance.DEFAULT)], lambda _r: None)
        try:
            if m.Modelo(self.ruta).datos != self.m.guardado:
                return self.preguntar('Los botones cambiaron fuera de la app',
                                      'Otro programa o usuario modificó el archivo. Si continúas, se usará lo que ves aquí.',
                                      [('no', 'Cancelar', Adw.ResponseAppearance.DEFAULT),
                                       ('si', 'Usar lo mío', Adw.ResponseAppearance.DESTRUCTIVE)],
                                      lambda r: r == 'si' and self._instalar())
        except (OSError, ValueError):
            pass
        self._instalar()

    def _instalar(self):
        carpeta = tempfile.mkdtemp(prefix='touchbar-')
        archivo = os.path.join(carpeta, 'layouts.toml')
        with open(archivo, 'w', encoding='utf-8') as f:
            f.write(m.a_toml(self.m.datos))
        # Los íconos nuevos van ANTES que layouts.toml: install copia en orden.
        usados = {b.get('Icon') for s in (self.m.datos['base'], *self.m.datos['layout'].values())
                  for v in s.values() if isinstance(v, list) for b in v}
        nuevos = [os.path.join(ICONOS_NUEVOS, n + '.png') for n in sorted(filter(None, usados))
                  if not m.ruta_icono(n) and os.path.exists(os.path.join(ICONOS_NUEVOS, n + '.png'))]
        destino = os.path.dirname(self.ruta)
        orden = ['/usr/bin/install', '-m644', '-t', destino, *nuevos, archivo]
        if not os.access(destino, os.W_OK):
            orden.insert(0, 'pkexec')
        aplicado = copy.deepcopy(self.m.datos)
        with open(self.ruta, 'rb') as f:
            previo = f.read()
        self.b_aplicar.set_sensitive(False)

        def fin(proceso, resultado):
            self.b_aplicar.set_sensitive(True)
            shutil.rmtree(carpeta, ignore_errors=True)
            _, _, error = proceso.communicate_utf8_finish(resultado)
            codigo = proceso.get_exit_status() if proceso.get_if_exited() else -1
            if codigo == 0:
                os.makedirs(ANTERIORES, exist_ok=True)
                with open(os.path.join(ANTERIORES, time.strftime('%Y-%m-%d_%H.%M.%S') + '.toml'), 'wb') as f:
                    f.write(previo)
                for viejo in sorted(os.listdir(ANTERIORES))[:-30]:
                    os.remove(os.path.join(ANTERIORES, viejo))
                self.m.guardado = aplicado
                self.avisar('Listo: la Touch Bar ya usa estos botones')
            elif codigo in (126, 127) and orden[0] == 'pkexec':
                self.avisar('No se aplicó: faltó autorizar con contraseña')
            else:
                self.avisar(f'No se pudo guardar: {(error or "").strip()[:150]}')
            self.refrescar()

        try:
            p = Gio.Subprocess.new(orden, Gio.SubprocessFlags.STDERR_PIPE)
        except GLib.Error as e:
            self.b_aplicar.set_sensitive(True)
            return self.avisar(f'No se pudo guardar: {e.message}')
        p.communicate_utf8_async(None, None, fin)

    def _al_cerrar(self, *_):
        if not self.m.modificado:
            return False
        def respuesta(r):
            if r == 'salir':
                self.destroy()
        self.preguntar('¿Salir sin aplicar?', 'Se perderán los cambios que hiciste.',
                       [('no', 'Seguir editando', Adw.ResponseAppearance.DEFAULT),
                        ('salir', 'Salir', Adw.ResponseAppearance.DESTRUCTIVE)], respuesta)
        return True


MODIFICADORES = {'Control_L', 'Control_R', 'Shift_L', 'Shift_R', 'Alt_L', 'Alt_R', 'Super_L', 'Super_R', 'Meta_L',
                 'Meta_R', 'ISO_Level3_Shift', 'Caps_Lock', 'Hyper_L', 'Hyper_R'}
MASCARAS = [(Gdk.ModifierType.CONTROL_MASK, 'LeftCtrl'), (Gdk.ModifierType.SHIFT_MASK, 'LeftShift'),
            (Gdk.ModifierType.ALT_MASK, 'LeftAlt'), (Gdk.ModifierType.SUPER_MASK, 'LeftMeta')]


class App(Adw.Application):
    def __init__(self, ruta=m.RUTA, **kw):
        super().__init__(application_id=APP_ID, **kw)
        self.ruta = ruta

    def do_startup(self):
        Adw.Application.do_startup(self)
        css = Gtk.CssProvider()
        css.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, 600)

    def do_activate(self):
        if (v := self.get_active_window()):
            return v.present()
        try:
            Ventana(self, self.ruta).present()
        except (OSError, ValueError) as e:
            v = Adw.ApplicationWindow(application=self, title='Touch Bar', default_width=520, default_height=360)
            vista = Adw.ToolbarView(content=Adw.StatusPage(
                icon_name='dialog-warning-symbolic', title='No se pueden leer los botones',
                description=GLib.markup_escape_text(f'{self.ruta}: {e}')))
            vista.add_top_bar(Adw.HeaderBar())
            v.set_content(vista)
            v.present()


if __name__ == '__main__':
    sys.exit(App().run(sys.argv))
