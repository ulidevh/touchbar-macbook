"""python3 -m unittest discover -s app/pruebas -p 'prueba_*.py'"""
import copy, os, sys, tempfile, tomllib, unittest
AQUI = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
import modelo as m
REPO = os.path.join(AQUI, '..', '..', 'botones')
m.DIR_ICONOS = [os.path.join(REPO, 'iconos'), '/usr/share/tiny-dfr']


class Pruebas(unittest.TestCase):
    def setUp(self):
        self.m = m.Modelo(os.path.join(REPO, 'layouts.toml'))

    def test_original_valido_e_identico(self):
        self.assertEqual(self.m.errores(), [])
        self.assertEqual(tomllib.loads(m.a_toml(self.m.datos)), self.m.datos)
        self.assertFalse(self.m.modificado)

    def test_deshacer_y_rehacer(self):
        antes = copy.deepcopy(self.m.datos)
        b = self.m.botones('terminal', 'MediaLayerKeys')
        self.m.poner('terminal', 'MediaLayerKeys', b[1:])
        despues = copy.deepcopy(self.m.datos)
        self.m.deshacer(); self.assertEqual(self.m.datos, antes)
        self.m.rehacer(); self.assertEqual(self.m.datos, despues)

    def test_detecta_errores(self):
        for malo, texto in [({'Icon': 'no_existe', 'Action': 'A'}, 'falta el ícono'),
                            ({'Icon': 'guardar', 'Action': ['LeftCtrl', 'Ñ']}, 'tecla desconocida'),
                            ({'Action': 'A'}, 'no tiene ícono'), ({'Monitor': 'x'}, 'medidor'),
                            ({'Stretch': 30}, 'no caben'), ({'Icon': 'guardar', 'Type': ''}, 'texto')]:
            self.m.poner('pdf', 'MediaLayerKeys', [malo])
            self.assertTrue(any(texto in e for e in self.m.errores()), (malo, self.m.errores()))
            self.m.deshacer()
        self.m.poner('pdf', 'MediaLayerKeys', [])
        self.assertTrue(self.m.errores())

    def test_pagina_sin_salida(self):
        b = [x for x in self.m.botones('pdf', 'MoreLayerKeys') if not m.pagina_que_abre(x)]
        self.m.poner('pdf', 'MoreLayerKeys', b)
        self.assertTrue(any('salir' in e for e in self.m.errores()))

    def test_controles_en_todos(self):
        b = self.m.botones('*', 'More5LayerKeys')[:3]
        self.m.poner('*', 'More5LayerKeys', b)
        self.assertTrue(all(s['More5LayerKeys'] == b for s in self.m.datos['layout'].values()))

    def test_programa_nuevo(self):
        self.assertEqual(self.m.regla_para('org.gimp.GIMP'), 'generica')
        i = self.m.agregar_programa('GIMP (2.10)', ['org.gimp.GIMP', 'gimp'])
        self.assertEqual(self.m.regla_para('org.gimp.GIMP'), i)
        self.assertEqual(self.m.regla_para('firefox-esr', 'algo - YouTube'), 'video')
        self.assertEqual(self.m.errores(), [])
        self.m.quitar_programa(i)
        self.assertEqual(self.m.regla_para('gimp'), 'generica')

    def test_textos_raros(self):
        for t in ['😀', 'comilla " y \\ barra', 'a\nb\t', "ñ'á"]:
            self.m.poner('pdf', 'MediaLayerKeys', [{'Icon': 'guardar', 'Type': t}])
            self.assertEqual(self.m.errores(), [])


if __name__ == '__main__':
    unittest.main()
