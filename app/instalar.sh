#!/bin/sh
# Instala la app "Touch Bar" para tu usuario (sin sudo). Para quitarla: ./instalar.sh --quitar
set -eu
cd "$(dirname "$0")"
D=${XDG_DATA_HOME:-$HOME/.local/share}
ID=io.github.ulidevh.TouchBar
if [ "${1:-}" = --quitar ]; then
    rm -rf "$D/touchbar-ajustes/app"
    rm -f "$D/applications/$ID.desktop" "$D/icons/hicolor/scalable/apps/$ID.svg"
    echo "App quitada. Los botones de la barra no cambian."
    exit 0
fi
[ "$(id -u)" != 0 ] || { echo "Ejecútalo sin sudo"; exit 1; }
python3 -c "import gi; gi.require_version('Gtk','4.0'); gi.require_version('Adw','1')" 2>/dev/null ||
    { echo "Falta: sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1"; exit 1; }
mkdir -p "$D/touchbar-ajustes/app" "$D/applications" "$D/icons/hicolor/scalable/apps"
install -m644 modelo.py teclas.json "$D/touchbar-ajustes/app/"
install -m755 touchbar_ajustes.py "$D/touchbar-ajustes/app/"
install -m644 ../botones/layouts.toml "$D/touchbar-ajustes/app/originales.toml"
install -m644 icono.svg "$D/icons/hicolor/scalable/apps/$ID.svg"
cat > "$D/applications/$ID.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Touch Bar
Comment=Cambiar los botones de la Touch Bar
Exec=python3 "$D/touchbar-ajustes/app/touchbar_ajustes.py"
Icon=$ID
Categories=Settings;GTK;GNOME;
Keywords=touchbar;botones;atajos;barra;
StartupWMClass=$ID
EOF
update-desktop-database "$D/applications" 2>/dev/null || true
echo "Lista. Búscala como «Touch Bar» en las aplicaciones."
