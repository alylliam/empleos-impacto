"""Pruebas de la revisión diaria de calidad (radar/calidad.py). Correr: python3 -m unittest discover -s radar -p '*_test.py'"""
import unittest
from datetime import date

import calidad
from radar import excluido

HOY = date(2026, 12, 21)


def vac(**kw):
    v = {"id_unica": "hias:1", "prefijo": "hias", "clave": "hias:1", "url": "https://x.org/jobs/1", "url_norm": "x.org/jobs/1",
         "titulo": "Oficial de Protección", "empresa": "HIAS", "paises": ["Panamá"], "deadline": "2027-01-10", "notas": ""}
    v.update(kw)
    return v


LEIDAS = {"hias": {"claves": {"hias:1"}, "urls": {"x.org/jobs/1"}}}


class Motivos(unittest.TestCase):
    def m(self, v, leidas=LEIDAS, repetidas=()):
        return calidad.motivos_de(v, leidas, excluido, set(repetidas), HOY)

    def test_bien(self):
        self.assertEqual(self.m(vac()), [])

    def test_desaparecio(self):
        self.assertIn("desaparecio", self.m(vac(id_unica="hias:2", clave="hias:2", url="https://x.org/jobs/2", url_norm="x.org/jobs/2")))

    def test_fuente_no_leida_no_cuenta(self):
        self.assertNotIn("desaparecio", self.m(vac(prefijo="otra", clave="otra:9"), leidas={}))

    def test_link_postulacion(self):
        self.assertIn("postulacion", self.m(vac(url="https://hias.clearcompany.com/careers/jobs/abc/apply")))
        self.assertFalse(calidad.es_postulacion("https://apply.workable.com/j/F7AEF1EDD3"))

    def test_operativo(self):
        self.assertIn("operativo", self.m(vac(titulo="Conductor(a) y Apoyo Logístico en Terreno")))
        self.assertIn("operativo", self.m(vac(titulo="Casual Labourer (Manœuvre)")))

    def test_sin_cierre_y_marca_ok(self):
        self.assertIn("sin_cierre", self.m(vac(deadline=None)))
        self.assertNotIn("sin_cierre", self.m(vac(deadline=None, notas="Calidad OK 2026-12-20: abierta hasta llenar el cargo")))

    def test_marca_ok_silencia_desaparecio_una_semana(self):
        v = vac(clave="hias:2", url_norm="x.org/jobs/2")
        self.assertNotIn("desaparecio", self.m(dict(v, notas="Calidad OK 2026-12-18: sigue abierta")))
        self.assertIn("desaparecio", self.m(dict(v, notas="Calidad OK 2026-12-10: sigue abierta")))

    def test_repetidas(self):
        a, b, c = vac(id_unica="a"), vac(id_unica="b", prefijo="idealist"), vac(id_unica="c", paises=["Chile"])
        self.assertEqual(calidad.repetidas_de([a, b, c]), {"a", "b"})
        d, e = vac(id_unica="d", titulo="Officer (Legal Affairs)"), vac(id_unica="e", prefijo="idealist", titulo="Officer (Public Policy)")
        self.assertEqual(calidad.repetidas_de([d, e]), set())

    def test_dos_avisos_de_la_misma_fuente_no_son_repetidas(self):
        a = vac(id_unica="onu:289316", prefijo="onu", url_norm="careers.un.org/289316")
        b = vac(id_unica="onu:290719", prefijo="onu", url_norm="careers.un.org/290719")
        self.assertEqual(calidad.repetidas_de([a, b]), set())
        self.assertEqual(calidad.repetidas_de([a, dict(b, url_norm=a["url_norm"])]), {"onu:289316", "onu:290719"})

    def test_repetidas_con_otros_nombres_y_otro_orden(self):
        ficha = [{"nombre": "Oficina de Apoyo de la ONU en Haití (UNSOH)", "publico": "", "estado": "En el radar",
                  "otros": "UN Support Office in Haiti (UNSOH); UNSOH"},
                 {"nombre": "Otra", "publico": "", "estado": "Fuera", "otros": "HIAS"}]
        nombres = calidad.nombres_oficiales(ficha)
        a = vac(id_unica="a", titulo="Casual Labourer (Manœuvre)", empresa="UN Support Office in Haiti (UNSOH)")
        b = vac(id_unica="b", prefijo="unjobs", titulo="Manœuvre/Casual Labourer", empresa="Oficina de Apoyo de la ONU en Haití (UNSOH)")
        c = vac(id_unica="c", titulo="Casual Labourer (Manœuvre)", empresa="HIAS")
        self.assertEqual(calidad.repetidas_de([a, b, c], nombres), {"a", "b"})
        self.assertEqual(calidad.repetidas_de([a, b, c]), set())   # sin ficha, los nombres no se unen
        ficha[0]["otros"] += "; ONU (Haití)"
        self.assertNotIn("onu", calidad.nombres_oficiales(ficha))  # "ONU (Haití)" no se vuelve "ONU"
        self.assertNotIn("hias", nombres)                          # las "Fuera" no cuentan


class SinComparar(unittest.TestCase):
    def test_lista_que_no_calza_no_se_usa(self):
        pubs = [vac(id_unica="bid:%d" % i, titulo="Cargo %d" % i, prefijo="bid", clave="bid:%d" % i, url="https://b.org/%d" % i, url_norm="b.org/%d" % i)
                for i in range(4)]
        leidas = {"bid": {"claves": {"bid:999"}, "urls": set()}}
        r = calidad.revisar(pubs, leidas, excluido, HOY, manana=False, hilos=1)
        self.assertEqual(r["fuentes_sin_comparar"], ["bid"])
        self.assertEqual(r["total_sospechosas"], 0)


class AvisoDirecto(unittest.TestCase):
    """29/12/2026: la página responde 200 aunque el aviso ya no exista."""

    def codigos(self, tabla):
        original = calidad.estado_http
        self.addCleanup(setattr, calidad, "estado_http", original)
        calidad.estado_http = lambda u: tabla.get(u, 200)

    def test_bamboohr_y_greenhouse(self):
        self.codigos({"https://350.bamboohr.com/careers/71/detail": 404,
                      "https://boards-api.greenhouse.io/v1/boards/kivaorg/jobs/9": 404,
                      "https://generation.bamboohr.com/careers/184/detail": 0})
        self.assertEqual(calidad.estado_aviso("https://350.bamboohr.com/careers/71"), 404)
        self.assertEqual(calidad.estado_aviso("https://boards.greenhouse.io/kivaorg/jobs/9?gh_jid=9"), 404)
        self.assertEqual(calidad.estado_aviso("https://generation.bamboohr.com/careers/184"), 200)  # sin respuesta no es cerrada

    def test_lista_completa_confirma_el_cierre(self):
        original = calidad.mirar_pagina
        self.addCleanup(setattr, calidad, "mirar_pagina", original)
        calidad.mirar_pagina = lambda u: {"http": 200, "dice_cerrada": None}
        for url, cerrada in (("https://hias.clearcompany.com/careers/jobs/2", True), ("https://recruiting.ultipro.com/x/2", False)):
            v = vac(id_unica="hias:2", clave="hias:2", url=url, url_norm=url)
            r = calidad.revisar([v], LEIDAS, excluido, HOY, manana=False, hilos=1)
            self.assertEqual(bool(r["sospechosas"][0]["dice_cerrada"]), cerrada, url)


class Pagina(unittest.TestCase):
    def test_dice_cerrada(self):
        self.assertTrue(calidad._CERRADA.search("Sorry, this position has been filled."))
        self.assertTrue(calidad._CERRADA.search("Esta convocatoria cerrada el 3 de enero"))
        self.assertFalse(calidad._CERRADA.search("Applications close on 5 January 2027"))


if __name__ == "__main__":
    unittest.main()
