"""Pruebas de filtros del Radar y del link de ClearCompany. Correr: python3 -m unittest discover -s radar -p '*_test.py'"""
import unittest
from unittest import mock

import plataformas
from radar import excluido, ubicar
from util import acepta_latam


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


class RemotasEnOtroPais(unittest.TestCase):
    """Una remota que figura en otro país se lee antes de descartarla (Lily, 29/12/2026)."""

    def test_se_lee_el_aviso(self):
        a = {"titulo": "Global Curriculum Designer (12-month Fixed-term/Remote)", "ubicacion": "Accra, Ghana", "detalle": print}
        self.assertEqual(ubicar(a), ([], "remoto_fuera"))
        self.assertEqual(ubicar(dict(a, titulo="Analyst", ubicacion="Kenya", remoto=True)), ([], "remoto_fuera"))
        self.assertEqual(ubicar(dict(a, titulo="Global Director")), ([], None))
        self.assertEqual(ubicar(dict(a, detalle=None)), ([], None))

    def test_entran(self):
        for t in ["LOCATION:\nThis role is remote with preference given to candidates located in North American, LatAm, South America, Ghana, Kenya and India",
                  "The role is fully remote and global, on an 18-month fixed-term contract.",
                  "Location: Remote (ideally Africa, Americas or Europe)", "You can work from anywhere in the world.",
                  "Candidates based in Colombia or Kenya are welcome.", "Puedes trabajar desde cualquier país; el puesto es remoto."]:
            self.assertTrue(acepta_latam(t), t)

    def test_quedan_fuera(self):
        for t in ["Location: Remote (UK, Europe, or Africa)", "This role is remote with preference given to candidates based in India",
                  "Remote: work from anywhere in the United States.", "We have offices in Latin America and Africa.",
                  "Generation operates in Brazil, Chile and Colombia. This role is remote.", "Work remotely within a global team.", "",
                  "We have offices in New York, London, Mexico City, and remote team members across the US and Europe.",
                  "Build a pipeline of at least 30 candidate instruments, with attention to Africa and Latin America; remote."]:
            self.assertIsNone(acepta_latam(t), t)


class ClearCompany(unittest.TestCase):
    def test_link_a_la_descripcion(self):
        datos = {"results": [{"id": "e2b83d8e-966a", "positionTitle": "Oficial",
                              "applyLink": "https://hias.clearcompany.com/careers/jobs/e2b83d8e-966a/apply"}]}
        with mock.patch.object(plataformas, "bajar_json", return_value=datos):
            a = plataformas.clearcompany("x")[0]
        self.assertEqual(a["url"], "https://hias.clearcompany.com/careers/jobs/e2b83d8e-966a")


if __name__ == "__main__":
    unittest.main()
