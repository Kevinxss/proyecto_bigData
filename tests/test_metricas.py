import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from metricas_asociacion import medir
class TestMetricas(unittest.TestCase):
    def test_condicional(self):
        m=medir({('cargador','funda'):30,('cargador',):10,('funda',):20,('mica',):40},['cargador'],['funda'])
        self.assertEqual(m['n'],100)
        self.assertEqual(m['n_ambos'],30)
        self.assertAlmostEqual(m['soporte'],.3)
        self.assertAlmostEqual(m['confianza'],.75)
        self.assertAlmostEqual(m['prob_base'],.5)
        self.assertAlmostEqual(m['lift'],1.5)
    def test_antecedente_ausente(self):
        m=medir({('funda',):10},['cargador'],['funda'])
        self.assertIsNone(m['confianza']); self.assertIsNone(m['lift'])
    def test_consecuente_ausente(self):
        m=medir({('cargador',):10},['cargador'],['funda'])
        self.assertEqual(m['confianza'],0); self.assertIsNone(m['lift'])
    def test_vacio(self):
        m=medir({},['cargador'],['funda'])
        self.assertIsNone(m['soporte']); self.assertIsNone(m['prob_base'])
    def test_antecedente_multiple(self):
        m=medir({('cargador','mica','funda'):2,('cargador','mica'):2,('cargador','funda'):4},['cargador','mica'],['funda'])
        self.assertEqual(m['confianza'],.5)
        self.assertEqual(m['n_antecedente'],4)
if __name__=='__main__': unittest.main()
