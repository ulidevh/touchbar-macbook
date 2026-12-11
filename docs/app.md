# App para cambiar los botones

![La app Touch Bar](app.png)

Necesita la Touch Bar ya [instalada](instalacion.md).

```
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 fonts-noto-color-emoji
./app/instalar.sh
```

Aparece como **Touch Bar** entre las aplicaciones. Se instala solo para tu usuario; para quitarla,
`./app/instalar.sh --quitar`.

- **Elegir qué cambiar:** barra principal, controles del sistema, emojis o un programa.
- **Botones:** arrástralos para ordenarlos; toca uno para cambiar ícono, atajo, texto o ancho.
- **Agregar un programa:** con **+**. Su barra empieza como copia de «Otras aplicaciones».
- **Aplicar:** pide la contraseña y la barra cambia al momento. Los botones son los mismos para
  todos los usuarios de la Mac.
- **Volver atrás:** Ctrl+Z, o en el menú una versión anterior (guarda 30) o los originales.

Antes de aplicar comprueba íconos, teclas y que cada página tenga botón de salida, porque un ícono
faltante tumba la barra.

La app escribe `/etc/tiny-dfr/layouts.toml`, el mismo archivo que instala
`botones/generar-layouts.py`. **Usa solo uno de los dos:** instalar el resultado del generador
borra lo hecho en la app.

## Pruebas

```
python3 app/pruebas/prueba_modelo.py
python3 app/pruebas/prueba_ventana.py /tmp
```

La segunda abre la ventana unos segundos con una copia de los botones; no toca `/etc`.
