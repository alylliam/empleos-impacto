"""Pruebas del lector de la FAO, sin conexión (se reemplaza la descarga por datos de ejemplo)."""
import unittest
from unittest import mock

import sitios as S
from radar import ubicar


def fila(numero, titulo, categoria, contrato, lugar):
    return {"contestNo": numero, "column": [titulo, numero, categoria, contrato, '["%s"]' % lugar, "02/Dec/2026", "16/Dec/2026, 7:59:00 PM"]}


BUSQUEDA = {"pagingData": {"totalCount": 4}, "requisitionList": [
    fila("1", "Cocoa  Value Chain Specialist", "Non-staff opportunities", "NPP (National Project Personnel)", "Brazil-Porto Velho"),
    fila("2", "Agronomist", "Non-staff opportunities", "NPP (National Project Personnel)", "Various Locations"),
    fila("3", "Junior Intern", "Internship", "Internship Programme", "Italy-Rome"),
    fila("4", "Volunteer", "Non-staff opportunities", "Volunteer Programme", "Chile-Santiago"),
]}

FICHA = ('<input id="initialHistory" value="x!|!2!|!FEGEO - FAO Representation in Georgia!|!'
         '!*!%3Cp%3EOrganizational Setting%3C/p%3E!|!fin">')


class FaoTest(unittest.TestCase):
    def setUp(self):
        with mock.patch.object(S, "bajar_json", return_value=BUSQUEDA):
            self.avisos = S.fao()

    def test_deja_fuera_pasantias_y_voluntariado(self):
        self.assertEqual([a["id"] for a in self.avisos], ["1", "2"])

    def test_trae_pais_fechas_y_link(self):
        a = self.avisos[0]
        self.assertEqual(a["titulo"], "Cocoa Value Chain Specialist")
        self.assertEqual(ubicar(a)[0], ["Brasil"])
        self.assertEqual((a["publicado"], a["cierre"]), ("2026-12-02", "2026-12-16"))
        self.assertTrue(a["url"].endswith("jobdetail.ftl?lang=en&job=1"))

    def test_la_ficha_da_descripcion_y_oficina(self):
        a = self.avisos[1]
        with mock.patch.object(S, "bajar", return_value=FICHA):
            a.pop("detalle")(a)
        self.assertIn("Organizational Setting", a["descripcion"])
        self.assertEqual(a["lugar"], "FEGEO - FAO Representation in Georgia")  # oficina fuera de LATAM: no es remoto abierto


if __name__ == "__main__":
    unittest.main()
