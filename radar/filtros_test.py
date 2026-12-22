"""Pruebas de filtros del Radar y del link de ClearCompany. Correr: python3 -m unittest discover -s radar -p '*_test.py'"""
import unittest
from unittest import mock

import plataformas
from radar import excluido


class PuestosOperativos(unittest.TestCase):
    def test_fuera(self):
        for t in ["Conductor(a) y Apoyo Logístico en Terreno - Zulia.", "Chofer", "Driver - Port-au-Prince",
                  "Motorista", "Guardia de seguridad", "Security Guard", "Personal de limpieza", "Cocinera", "Operario de bodega",
                  "Piloto Guatemala", "Piloto", "Piloto Mensajero", "Piloto/a - Quetzaltenango", "Oficial piloto automovilista"]:
            self.assertTrue(excluido(t), t)

    def test_quedan(self):
        for t in ["Asistente Técnico de Administración y Logística - Maracaibo.", "Oficial de Protección",
                  "Asistente de Protección", "Especialista de Programas", "Coordinador de Logística",
                  "Coordinador de proyecto piloto", "Consultoría: programa piloto de agua", "Piloto de proyecto de carbono", "Piloto de dron"]:
            self.assertFalse(excluido(t), t)


class ClearCompany(unittest.TestCase):
    def test_link_a_la_descripcion(self):
        datos = {"results": [{"id": "e2b83d8e-966a", "positionTitle": "Oficial",
                              "applyLink": "https://hias.clearcompany.com/careers/jobs/e2b83d8e-966a/apply"}]}
        with mock.patch.object(plataformas, "bajar_json", return_value=datos):
            a = plataformas.clearcompany("x")[0]
        self.assertEqual(a["url"], "https://hias.clearcompany.com/careers/jobs/e2b83d8e-966a")


if __name__ == "__main__":
    unittest.main()
