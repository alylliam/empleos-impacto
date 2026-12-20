"""Fechas de cierre que se leen del texto del aviso (20/12/2026: UNICEF escribe "Closing at: 5 Jan 2027")."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plataformas import cierre_en_texto


class Cierre(unittest.TestCase):
    def test_unicef_closing_at(self):
        self.assertEqual(cierre_en_texto("Fixed Term Appointment\n Closing at: 5 Jan 2027 - 23:55 -04\n UNICEF works"), "2027-01-05")

    def test_formas_de_siempre(self):
        self.assertEqual(cierre_en_texto("Application deadline: December 5, 2026"), "2026-12-05")
        self.assertEqual(cierre_en_texto("Fecha límite de postulación: 3 de enero de 2027"), "2027-01-03")

    def test_abierta_hasta_llenarse_no_tiene_fecha(self):
        self.assertIsNone(cierre_en_texto("This position will remain open until filled."))


class UnicefLista(unittest.TestCase):
    """La fecha sale de la lista de búsqueda (la página de cada vacante suele llegar vacía por el freno para robots)."""

    def test_cierre_desde_la_lista(self):
        import sitios
        bloque = ('<a href="/jobs/officer-00137317-santo-domingo-lacr-dominican-republic">Officer</a>'
                  '<span>Fixed Term Appointment</span><span> Closing at: 5 Jan 2027 - 23:55 -04 </span>'
                  '<a href="/jobs/assistant-00139977-quito-ecuador-lacr-ecuador">Assistant</a>'
                  '<span> Closing at: 10 Jan 2027 - 23:55 -05 </span>')
        original = sitios.bajar
        sitios.bajar = lambda url, **k: bloque if "page=1" in url else ""
        try:
            avisos = sitios.unicef()
        finally:
            sitios.bajar = original
        self.assertEqual([(a["id"], a["cierre"]) for a in avisos], [("00137317", "2027-01-05"), ("00139977", "2027-01-10")])


if __name__ == "__main__":
    unittest.main()
