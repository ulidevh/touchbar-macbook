"""Abre la app con una copia de los botones, usa sus funciones y guarda capturas.
Uso: python3 app/pruebas/prueba_ventana.py CARPETA_CAPTURAS   (no toca /etc)"""
import os, shutil, sys, tempfile, time, tomllib, traceback
AQUI = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
tmp = tempfile.mkdtemp()
os.environ['XDG_DATA_HOME'] = os.path.join(tmp, 'datos')
import touchbar_ajustes as t
from gi.repository import Gio, GLib, Gtk
salida = sys.argv[1]
ruta = os.path.join(tmp, 'layouts.toml')
shutil.copy(os.path.join(AQUI, '..', '..', 'botones', 'layouts.toml'), ruta)
app = t.App(ruta, flags=Gio.ApplicationFlags.NON_UNIQUE)
fallo = []

def captura(v, nombre):
    p = Gtk.WidgetPaintable.new(v)
    nodo, fin = None, time.time() + 3
    while nodo is None and time.time() < fin:        # esperar a que dibuje el cuadro actual
        GLib.MainContext.default().iteration(False)
        s = Gtk.Snapshot.new()
        p.snapshot(s, v.get_width(), v.get_height())
        nodo = s.to_node()
    assert nodo, 'la ventana no se dibujó'
    v.get_renderer().render_texture(nodo, None).save_to_png(os.path.join(salida, nombre + '.png'))

def pasos(v):
    yield; captura(v, '1-principal')
    v.programa, v.capa = 'writer', 'MediaLayerKeys'; v.refrescar_lista(); v.refrescar()
    yield; captura(v, '2-writer')
    n = len(v.botones); v.elegir(0); yield
    v.agregar(); assert len(v.botones) == n + 1 and v.sel == 1
    v.cambiar(Action=['LeftCtrl', 'G'], Icon='guardar'); v.mover(1, 0); assert v.botones[0]['Icon'] == 'guardar'
    v.f_ancho.set_value(2); assert v.boton['Stretch'] == 2
    v.f_tipo.set_selected(1); assert v.boton['Type'] == '😀'
    v.poner_texto('🚀'); assert v.boton['Icon'] == 'emoji_1f680'
    v.f_enter.set_active(True); assert v.boton['Type'] == '🚀\n'
    yield; captura(v, '3-emoji')
    for i in range(5):
        v.f_tipo.set_selected(i); assert t.tipo_de(v.boton) == t.TIPOS[i][0], (i, v.boton)
        assert v.m.errores([t.ICONOS_NUEVOS]) == [], v.m.errores([t.ICONOS_NUEVOS])
    v.f_tipo.set_selected(1); v.poner_texto('🚀')
    v.dialogo_icono(); yield; yield; captura(v, '4-iconos'); v.get_visible_dialog().close(); yield; yield
    v.recientes = ['mi-app']; v.dialogo_programa(); yield; yield; captura(v, '5-programas'); v.get_visible_dialog().close(); yield; yield
    v.dialogo_atajo(); yield; yield; captura(v, '6-atajo')
    K = t.Gdk.ModifierType
    v.captura_teclas.emit('key-pressed', t.Gdk.KEY_Shift_L, 50, K.CONTROL_MASK); assert v.get_visible_dialog()
    v.captura_teclas.emit('key-pressed', t.Gdk.KEY_S, 39, K.CONTROL_MASK | K.SHIFT_MASK)
    assert v.boton['Action'] == ['LeftCtrl', 'LeftShift', 'S'], v.boton
    yield; yield; assert v.get_visible_dialog() is None
    v.programa = v.m.agregar_programa('Prueba', ['org.prueba']); v.capa = 'MediaLayerKeys'; v.refrescar_lista(); yield
    # página nueva desde un programa que no la tiene
    v.elegir(0); yield
    v._poner_pagina('More3LayerKeys', {'Icon': 'mas'}); assert v.m.errores([t.ICONOS_NUEVOS]) == []
    esperado = v.m.datos
    v.aplicar()
    for _ in range(4): yield
    assert tomllib.load(open(ruta, 'rb')) == esperado and not v.m.modificado
    assert os.path.exists(os.path.join(tmp, 'emoji_1f680.png')), 'ícono nuevo no instalado'
    assert len(os.listdir(t.ANTERIORES)) == 1
    v.originales(); assert v.m.modificado; assert v.programa is None
    v.deshacer(); assert not v.m.modificado
    v.programa, v.capa = '*', 'EmojiLayerKeys'; v.refrescar_lista(); v.refrescar(); yield; captura(v, '7-emojis')
    v.agregar(); v.deshacer()

def arrancar():
    v = app.get_active_window(); g = pasos(v)
    def paso():
        try: next(g); return True
        except StopIteration: pass
        except Exception: traceback.print_exc(); fallo.append(1)
        app.quit(); return False
    GLib.timeout_add(350, paso); return False

GLib.timeout_add(900, arrancar)
app.run([])
shutil.rmtree(tmp)
print('FALLO' if fallo else 'ventana: OK'); sys.exit(bool(fallo))
