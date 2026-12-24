"""La lista en slides de LinkedIn: cuántas slides salen y cómo se escriben las fechas (Lily, 23/12/2026)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "claude", "skills", "post-vacante-linkedin"))
import generar as g


def vs(*dias):
    return [{"titulo": "Cargo", "organizacion": "Org", "link": "x", "cierre": d} for d in dias]


class Lista(unittest.TestCase):
    def test_nunca_una_slide_por_dia(self):
        semana = ["2026-12-%d" % d for d in (28, 29, 30, 31)] + ["2027-01-01", "2027-01-02", "2027-01-03"]
        for n in range(1, 11):
            dias = sorted((semana * 2)[:n])
            partes = g.repartir(vs(*dias), "cierran")
            self.assertEqual(len(partes), 1 if n <= 4 else 2 if n <= 8 else 3)
            self.assertEqual([v["cierre"] for p in partes for v in p], dias)  # mismo orden, ninguna se pierde
            self.assertLessEqual(max(map(len, partes)), 4)

    def test_junta_las_del_mismo_dia(self):
        partes = g.repartir(vs(*["2026-12-31"] * 4, *["2027-01-03"] * 2), "cierran")
        self.assertEqual([g.dias_de_cierre(p) for p in partes], ["Hasta el jueves 31 de diciembre", "Hasta el domingo 3 de enero"])

    def test_varios_dias_en_una_slide(self):
        self.assertEqual(g.dias_de_cierre(vs("2026-12-29", "2026-12-31")), "Del martes 29 al jueves 31 de diciembre")
        self.assertEqual(g.dias_de_cierre(vs("2026-12-31", "2027-01-03")), "Del jueves 31 de diciembre al domingo 3 de enero")

    def test_texto_corto(self):
        v = [dict(x, pais=p, modalidad=m, region="LATAM") for x, p, m in zip(
            vs("2026-12-31", "2026-12-31", "2027-01-03"), (["Honduras"], ["Perú"], []), ("Presencial", "Híbrido", "Remoto"))]
        self.assertEqual(g.resumen_lista(v, "cierran"), "3 vacantes que cierran esta semana en Honduras y Perú, y una remota.")
        self.assertEqual(g.resumen_lista(v[:1], "cierran"), "Una vacante que cierra esta semana en Honduras.")
        self.assertEqual(g.resumen_lista(v[2:] * 2, "nuevas"), "2 vacantes remotas nuevas.")
        self.assertNotIn("Cargo", g.texto_lista(v, "cierran", g.dt.date(2026, 12, 28)))


if __name__ == "__main__":
    unittest.main()
