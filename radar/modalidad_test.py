"""Pruebas de la regla de modalidad (util.modalidad_sugerida). Correr: python3 -m unittest discover -s radar -p '*_test.py'"""
import unittest

from util import modalidad_sugerida as m


class Modalidad(unittest.TestCase):
    def es(self, esperado, *args):
        self.assertEqual(m(*args)[0], esperado)

    def test_portal(self):
        self.es("Remoto", "Analyst", "Lima (remote)", "", True, ["Perú"])
        self.es("Híbrido", "Analyst", "Bogotá (hybrid)", "", False, ["Colombia"])
        self.es("Presencial", "Analyst", "Quito (on-site)", "work remotely", False, ["Ecuador"])

    def test_texto(self):
        self.es("Presencial", "Project Manager (Office-Based)", "Port of Spain", "", False, ["Trinidad y Tobago"])
        self.es("Presencial", "Oficial", "Lima", "Trabajo presencial en la oficina.", False, ["Perú"])
        self.es("Presencial", "Officer", "Lima", "This position is not remote.", False, ["Perú"])
        self.es("Híbrido", "Analyst", "", "Hybrid: 3 days in the office, 2 remote.", False, ["Chile"])
        self.es("Remoto", "Consultoría", "Ciudad de Guatemala", "Trabajará desde su lugar de residencia.", False, ["Guatemala"])
        self.es("Remoto", "Consultant", "", "Home-based assignment.", False, [])

    def test_lugar_declarado(self):
        self.es("Remoto", "Consultoría CEPAL", "Mexico City", "Work Location Home based. Participar en reuniones presenciales y/o virtuales.", False, ["México"])
        self.es("Remoto", "Consultor", "", "Lugar de trabajo: El trabajo se realizará en el lugar de residencia del consultor/a.", False, [])
        self.es("Híbrido", "Consultoría", "San José", "Disponibilidad para trabajar de forma remota y presencial.", False, ["Costa Rica"])

    def test_beneficios_onu(self):
        self.es("Presencial", "Team Assistant, G4", "Santiago", "flexible working arrangements such as compressed work week and telecommuting (maximum 80.5 Km from the duty station).", False, ["Chile"])

    def test_no_es_modalidad(self):
        self.es("Presencial", "Officer", "Lima", "Experience with remote sensing and remote communities.", False, ["Perú"])
        self.es("Presencial", "Técnico", "Huancayo", "Ensayos con maíz híbrido.", False, ["Perú"])

    def test_lugar_de_trabajo(self):
        self.es("Presencial", "Economic Affairs Officer, P3", "Santiago", "Duty station: Santiago.", False, ["Chile"])

    def test_consultoria_con_lugar(self):
        self.es("Presencial", "Consultor/a de Gestión de Casos - Sucre", "Venezuela", "Ciudad de Destino: Sucre, Venezuela. Duración: 6 meses.", False, ["Venezuela"])
        self.es("Remoto", "Consultor", "", "Duty station: Home based.", False, [])

    def test_residencia_no_es_remoto(self):
        self.es("Presencial", "Coordinador/a territorial", "", "Lugar de residencia: México. Viajes a Tabasco.", False, ["México"])
        self.es("Presencial", "IT Technician", "", "Work location: Charles Darwin Research Station, Galápagos.", False, [])

    def test_sin_dato(self):
        self.es(None, "Consultor/a de Gestión de Casos - Amazonas", "Caracas", "Elaborar informes mensuales.", False, ["Venezuela"])
        self.es(None, "Scientist", "Bogotá", "Duties are performed in an office or remote-work environment.", False, ["Colombia"])
        self.es(None, "Coordinador", "", "", False, [])


if __name__ == "__main__":
    unittest.main()
