import unittest
from dashboard.app import datos

class TestDashboard(unittest.TestCase):
    def test_csv_completos(self):
        d=datos()
        self.assertEqual(len(d['reglas']),108)
        self.assertEqual(len(d['experimentos']),9)
        self.assertEqual(int(d['resumen'].iloc[0]['resenas']),20576384)
        self.assertEqual(len(d['prob'].query("split == 'test'")),2)

if __name__=='__main__': unittest.main()
