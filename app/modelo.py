"""Lee, valida y guarda los botones de la Touch Bar (layouts.toml). Sin interfaz gráfica."""
import copy
import json
import os
import re
import tomllib

RUTA = '/etc/tiny-dfr/layouts.toml'
DIR_ICONOS = ['/etc/tiny-dfr', '/usr/share/tiny-dfr']
AQUI = os.path.dirname(os.path.realpath(__file__))

with open(os.path.join(AQUI, 'teclas.json'), encoding='utf-8') as _f:
    TECLAS = json.load(_f)                      # nombre de tiny-dfr -> código del kernel
POR_CODIGO = {}
for _n, _c in TECLAS.items():
    POR_CODIGO.setdefault(_c, _n)

# Teclas que tiny-dfr usa para cambiar de página en vez de enviarlas.
PAGINAS = {'Macro1': 'MoreLayerKeys', 'Macro2': 'More2LayerKeys', 'Macro3': 'More3LayerKeys',
           'Macro4': 'More4LayerKeys', 'Macro5': 'More5LayerKeys', 'EmojiPicker': 'EmojiLayerKeys'}
TECLA_DE = {capa: tecla for tecla, capa in PAGINAS.items()}
CAPAS = ['MediaLayerKeys', *PAGINAS.values()]
MEDIDORES = {'cpu': 'CPU y memoria', 'nucleos': 'Núcleos', 'disco': 'Disco'}
CAMPOS = {'Icon', 'Text', 'Theme', 'Time', 'Battery', 'Monitor', 'Locale', 'Action', 'Stretch',
          'IconWidth', 'IconHeight', 'Type'}
MAX_ANCHO = 24                                  # tiny-dfr dibuja mal con más


def ruta_icono(nombre, extra=()):
    for carpeta in [*extra, *DIR_ICONOS]:
        for ext in ('svg', 'png'):
            ruta = os.path.join(carpeta, f'{nombre}.{ext}')
            if os.path.exists(ruta):
                return ruta
    return None


def todos_los_iconos(extra=()):
    nombres = set()
    for carpeta in [*extra, *DIR_ICONOS]:
        if os.path.isdir(carpeta):
            nombres |= {os.path.splitext(f)[0] for f in os.listdir(carpeta)
                        if f.endswith(('.svg', '.png'))}
    return sorted(nombres)


def nombre_emoji(texto):
    return 'emoji_' + '_'.join(f'{ord(c):x}' for c in texto if ord(c) != 0xfe0f)


def acciones(boton):
    a = boton.get('Action', [])
    return [a] if isinstance(a, str) else list(a)


def pagina_que_abre(boton):
    """Capa que abre el botón, o None si es un botón normal."""
    a = acciones(boton)
    return PAGINAS.get(a[0]) if len(a) == 1 else None


def ancho(botones):
    return sum(b.get('Stretch', 1) for b in botones)


# ------------------------------------------------------------------ TOML
def _valor(v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, list):
        if v and isinstance(v[0], dict):
            return '[\n' + ''.join('    { ' + ', '.join(f'{k} = {_valor(x)}' for k, x in b.items())
                                   + ' },\n' for b in v) + ']'
        return '[' + ', '.join(_valor(x) for x in v) + ']'
    return json.dumps(v, ensure_ascii=False).replace('\x7f', '\\u007f')


def a_toml(datos):
    partes = ['# Botones de la Touch Bar. Guardado por la app "Touch Bar".\n']
    partes.append('[base]\n' + ''.join(f'{k} = {_valor(v)}\n' for k, v in datos['base'].items()))
    for regla in datos['rule']:
        partes.append('[[rule]]\n' + ''.join(f'{k} = {_valor(v)}\n' for k, v in regla.items()))
    for nombre, capas in datos['layout'].items():
        partes.append(f'[layout.{_valor(nombre)}]\n'
                      + ''.join(f'{k} = {_valor(v)}\n' for k, v in capas.items()))
    return '\n'.join(partes)


# ---------------------------------------------------------------- modelo
class Modelo:
    def __init__(self, ruta=RUTA):
        self.cargar(ruta)

    def cargar(self, ruta):
        with open(ruta, 'rb') as f:
            datos = tomllib.load(f)
        datos.setdefault('base', {})
        datos.setdefault('rule', [])
        datos.setdefault('layout', {})
        self.datos = datos
        self.guardado = copy.deepcopy(datos)
        self._atras, self._adelante = [], []

    # ---- cambios y deshacer
    def marcar(self):
        """Llamar ANTES de cada cambio."""
        self._atras.append(copy.deepcopy(self.datos))
        del self._atras[:-100]
        self._adelante.clear()

    def deshacer(self):
        if self._atras:
            self._adelante.append(self.datos)
            self.datos = self._atras.pop()

    def rehacer(self):
        if self._adelante:
            self._atras.append(self.datos)
            self.datos = self._adelante.pop()

    puede_deshacer = property(lambda s: bool(s._atras))
    puede_rehacer = property(lambda s: bool(s._adelante))
    modificado = property(lambda s: s.datos != s.guardado)

    def reemplazar(self, ruta):
        """Carga otro archivo como un cambio que se puede deshacer."""
        nuevo = Modelo(ruta).datos
        self.marcar()
        self.datos = nuevo

    # ---- botones
    def capas_de(self, programa):
        """Páginas propias de un programa (None = barra principal)."""
        seccion = self.datos['base'] if programa is None else self.datos['layout'][programa]
        return [c for c in CAPAS if c in seccion and c not in ('EmojiLayerKeys', 'More5LayerKeys')]

    def botones(self, programa, capa):
        """Lista que se puede modificar. programa='*' es lo común a todos los programas."""
        if programa == '*':
            if capa == 'EmojiLayerKeys':
                return self.datos['base'].setdefault(capa, [])
            primero = next(iter(self.datos['layout'].values()), {})
            return primero.setdefault(capa, [])
        seccion = self.datos['base'] if programa is None else self.datos['layout'][programa]
        return seccion.setdefault(capa, [])

    def poner(self, programa, capa, botones):
        self.marcar()
        botones = copy.deepcopy(botones)
        if programa == '*' and capa != 'EmojiLayerKeys':     # controles: iguales en todos
            for seccion in self.datos['layout'].values():
                seccion[capa] = copy.deepcopy(botones)
        else:
            donde = '*' if programa == '*' else programa
            seccion = self.datos['base'] if donde in (None, '*') else self.datos['layout'][donde]
            seccion[capa] = botones

    # ---- programas
    def regla_para(self, clase, titulo=''):
        for regla in self.datos['rule']:
            try:
                if (re.search(regla.get('class', ''), clase)
                        and re.search(regla.get('title', ''), titulo)):
                    return regla['layout']
            except re.error:
                continue
        return None

    def agregar_programa(self, nombre, clases):
        """Barra nueva, copiada de la genérica. Devuelve su identificador."""
        base = re.sub(r'[^a-z0-9]+', '_', nombre.lower()).strip('_') or 'programa'
        ident, n = base, 2
        while ident in self.datos['layout']:
            ident, n = f'{base}_{n}', n + 1
        self.marcar()
        plantilla = self.datos['layout'].get('generica') or next(iter(self.datos['layout'].values()))
        self.datos['layout'][ident] = copy.deepcopy(plantilla)
        patron = '(?i)^(' + '|'.join(re.escape(c) for c in dict.fromkeys(clases)) + ')$'
        self.datos['rule'].insert(0, {'layout': ident, 'class': patron})
        return ident

    def quitar_programa(self, ident):
        self.marcar()
        del self.datos['layout'][ident]
        self.datos['rule'] = [r for r in self.datos['rule'] if r['layout'] != ident]

    # ---- validación: un error aquí podría tumbar la barra
    def errores(self, extra=()):
        fallos = []
        secciones = {'Barra principal': self.datos['base'], **self.datos['layout']}
        for nombre, seccion in secciones.items():
            if nombre != 'Barra principal' and not seccion.get('MediaLayerKeys'):
                fallos.append(f'{nombre}: la página principal está vacía')
            for capa, botones in seccion.items():
                if not capa.endswith('LayerKeys'):
                    continue
                donde = f'{nombre}, {capa}'
                if not botones:
                    fallos.append(f'{donde}: la página está vacía')
                    continue
                if ancho(botones) > MAX_ANCHO:
                    fallos.append(f'{donde}: no caben tantos botones ({ancho(botones)} de {MAX_ANCHO})')
                propia = TECLA_DE.get(capa)
                if propia and not any(pagina_que_abre(b) == capa for b in botones):
                    fallos.append(f'{donde}: falta el botón para salir de la página')
                for i, b in enumerate(botones, 1):
                    fallos += [f'{donde}, botón {i}: {e}' for e in self._error_boton(b, extra)]
                    abre = pagina_que_abre(b)
                    if abre and abre not in seccion and abre not in self.datos['base']:
                        fallos.append(f'{donde}, botón {i}: abre una página que no existe')
        for r in self.datos['rule']:
            if r.get('layout') not in self.datos['layout']:
                fallos.append(f'regla hacia un programa que no existe: {r.get("layout")}')
            for campo in ('class', 'title'):
                try:
                    re.compile(r.get(campo, ''))
                except re.error as e:
                    fallos.append(f'regla de {r.get("layout")}: {e}')
        if not fallos and tomllib.loads(a_toml(self.datos)) != self.datos:
            fallos.append('el archivo generado no coincide con los cambios')
        return fallos

    @staticmethod
    def _error_boton(b, extra):
        if set(b) - CAMPOS:
            yield f'opciones desconocidas: {", ".join(sorted(set(b) - CAMPOS))}'
        s = b.get('Stretch', 1)
        if not isinstance(s, int) or isinstance(s, bool) or s < 1:
            yield 'ancho inválido'
        if 'Icon' in b and 'Theme' not in b and not ruta_icono(b['Icon'], extra):
            yield f'falta el ícono "{b["Icon"]}"'
        for t in acciones(b):
            if t not in TECLAS:
                yield f'tecla desconocida "{t}"'
        if 'Monitor' in b and b['Monitor'] not in MEDIDORES:
            yield f'medidor desconocido "{b["Monitor"]}"'
        if (b.get('Action') or b.get('Type')) and not set(b) & {'Icon', 'Text', 'Time', 'Battery', 'Monitor'}:
            yield 'tiene acción pero no tiene ícono'
        if 'Type' in b and not b['Type']:
            yield 'no tiene texto para escribir'
