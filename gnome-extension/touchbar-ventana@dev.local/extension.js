// Touch Bar: ventana activa
//
// Escribe en $XDG_RUNTIME_DIR/touchbar-ventana dos líneas:
//   1. la clase de la ventana activa (p. ej. firefox-esr, org.gnome.Nautilus)
//   2. su título
// touchbar-t1-appmap-gnome lee ese archivo y cambia los botones de la Touch Bar.
// No envía nada por red ni lee nada más.

import GLib from 'gi://GLib';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

export default class TouchbarVentana extends Extension {
    enable() {
        this._path = GLib.build_filenamev([GLib.get_user_runtime_dir(), 'touchbar-ventana']);
        this._last = null;
        this._window = null;
        this._titleId = 0;
        this._focusId = global.display.connect('notify::focus-window', () => this._onFocus());
        this._onFocus();
    }

    disable() {
        if (this._focusId) {
            global.display.disconnect(this._focusId);
            this._focusId = 0;
        }
        this._untrack();
        this._write('', '');
    }

    _untrack() {
        if (this._window && this._titleId) {
            try {
                this._window.disconnect(this._titleId);
            } catch (e) {
                // La ventana ya se cerró.
            }
        }
        this._window = null;
        this._titleId = 0;
    }

    _onFocus() {
        this._untrack();
        const win = global.display.focus_window;
        if (win) {
            this._window = win;
            // El título cambia, por ejemplo, al pasar de una pestaña a YouTube.
            this._titleId = win.connect('notify::title', () => this._report());
        }
        this._report();
    }

    _report() {
        const win = this._window;
        this._write(win?.get_wm_class() ?? '', win?.get_title() ?? '');
    }

    _write(windowClass, title) {
        const text = `${windowClass}\n${title.replace(/\n/g, ' ')}\n`;
        if (text === this._last)
            return;
        this._last = text;
        try {
            // Escritura atómica (archivo temporal + renombrar).
            GLib.file_set_contents(this._path, text);
        } catch (e) {
            console.error(`touchbar-ventana: ${e}`);
        }
    }
}
