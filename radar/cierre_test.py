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


class FrasesClaras(unittest.TestCase):
    """29/12/2026: 12 avisos publicados tenían la fecha escrita de formas que el lector no reconocía."""

    def setUp(self):
        import util
        from datetime import date
        self.util, self.hoy = util, util.hoy
        util.hoy = lambda: date(2026, 12, 29)

    def tearDown(self):
        self.util.hoy = self.hoy

    def test_avisos_reales(self):
        for t, dia in (("The deadline for submitting applications is Friday, 8th January 2027.", "2027-01-08"),
                       ("subir su CV actualizado a más tardar el 31 de diciembre del 2026.", "2026-12-31"),
                       ("una carta de expresión de interés mediante el enlace a más tardes el <strong>31 de diciembre del 2026", "2026-12-31"),
                       ("Los postulantes deberán enviar un correo a más tardar el día 17 de enero. La postulación debe incluir", "2027-01-17"),
                       ("Fecha límita de postulación: 10 de enero de 2027", "2027-01-10"),
                       ("Fecha cierre Convocatoria: 04 de enero de 2027", "2027-01-04"),
                       ("Convocatoria y recepción de propuestas: Del 17 de diciembre del 2026 al de 06 de enero del 2027 Preselección: 08 de enero del 2027", "2027-01-06")):
            self.assertEqual(cierre_en_texto(t), dia, t)

    def test_el_anio_escrito_manda(self):
        self.assertEqual(cierre_en_texto("La fecha límite para recepción de propuestas es el lunes 18 de junio de 2026 a las 18:00 horas"), "2026-06-18")

    def test_sin_anio(self):
        self.assertEqual(cierre_en_texto("Fecha Límite: Recibiremos postulaciones hasta el 25 de mayo."), "2026-05-25")  # aviso viejo
        self.assertEqual(cierre_en_texto("Fecha límite: 15 de diciembre"), "2026-12-15")
        self.assertEqual(cierre_en_texto("Apply by January 9. Start date: March 1, 2027"), "2027-01-09")

    def test_lo_que_no_es_cierre(self):
        for t in ("El consultor entregará el informe final a más tardar el 30 de junio de 2027",
                  "Ability to meet deadlines. Founded on 5 May by volunteers",
                  "Consultancy Duration: 25 working days. Contract period: 01 February 2027 – 31 March 2027"):
            self.assertIsNone(cierre_en_texto(t), t)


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


class CierreConHora(unittest.TestCase):
    """23/12/2026: Oracle y Dayforce dan la hora en UTC; de madrugada en Chile, el último día es el anterior."""

    def test_el_salvador_en_el_lector_de_oracle(self):
        import plataformas
        original = plataformas.bajar_json
        plataformas.bajar_json = lambda url, **k: {"items": [{"ExternalPostedEndDate": "2027-01-01T05:55:00+00:00"}]}
        try:
            aviso = {"ubicacion": "San Salvador (SV)", "publicado": "2026-12-20"}
            plataformas._oracle_detalle("https://x/", "CX_1", "18468")(aviso)
        finally:
            plataformas.bajar_json = original
        self.assertEqual((aviso["cierre"], aviso["publicado"]), ("2026-12-31", "2026-12-20"))

    def test_horas_de_cierre(self):
        from util import cierre_iso
        for valor, dia in (("2027-01-02T04:59:00+00:00", "2027-01-01"),   # PNUD: 23:59 de Nueva York
                           ("2027-01-09T06:00:00+00:00", "2027-01-08"),   # medianoche de Costa Rica
                           ("2027-01-01T00:00:00+00:00", "2026-12-31"),   # 21:00 en Chile del 31
                           ("2027-07-02T05:59:00Z", "2027-07-01"),        # invierno en Chile
                           ("2027-01-06T23:00:00+00:00", "2027-01-06"),   # de día o de noche: el mismo día
                           ("2027-01-31T13:26:00+00:00", "2027-01-31"),
                           ("2027-01-06", "2027-01-06"), (None, None)):
            self.assertEqual(cierre_iso(valor), dia, valor)

    def test_la_publicacion_no_cambia(self):
        from util import fecha_iso
        self.assertEqual(fecha_iso("2027-01-01T05:55:00+00:00"), "2027-01-01")


if __name__ == "__main__":
    unittest.main()
