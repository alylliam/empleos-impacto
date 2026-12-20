"""Pruebas especiales de copias: las que comparan dos cosas y no caben en el registro general.

Las copias simples (una huella fuera de su lugar) las vigila radar/unicos_test.py con claude/unicos.json.

Mejora 9.3.2 del mapa de procesos (20/12/2026). Revisan los textos de las skills y las
tareas (carpeta claude/) y las reglas del Radar. No usan internet ni Notion.
"""
import os
import re
import unittest

import fuentes
import vigilancia

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_LINKEDIN = os.path.join(RAIZ, "claude", "skills", "post-vacante-linkedin", "SKILL.md")


def leer(ruta):
    with open(ruta, encoding="utf-8") as f:
        return f.read()


def textos():
    """Skills, tareas y reglas del Radar: lo que leen Claude y las tareas."""
    rutas = [os.path.join(RAIZ, "radar", "INSTRUCCIONES-CLAUDE.md")]
    for carpeta, _, archivos in os.walk(os.path.join(RAIZ, "claude")):
        rutas += [os.path.join(carpeta, a) for a in archivos if a.endswith((".md", ".py"))]
    return {os.path.relpath(r, RAIZ): leer(r) for r in rutas}


class ListaOnu(unittest.TestCase):
    def lista(self):
        texto = leer(SKILL_LINKEDIN)
        seccion = re.search(r"## Nunca ONU ni BID \(única lista\)(.*?)(\n## |\Z)", texto, re.S)
        self.assertIsNotNone(seccion, "La skill post-vacante-linkedin no tiene la sección 'Nunca ONU ni BID (única lista)'")
        return seccion.group(1)

    def test_nombra_cada_organizacion_onu_del_radar(self):
        """Si el Radar suma una organización de la ONU, la lista tiene que nombrarla."""
        lista = self.lista()
        nombres = [f["empresa"] for f in fuentes.FUENTES if f["tipo"] == fuentes.ONU]
        nombres += [p[0] for p in vigilancia.PAGINAS if p[3] == vigilancia.ONU]
        nombres += ["BID"]
        for nombre in nombres:
            corto = nombre.split("(")[0].split(" – ")[0].strip()
            self.assertIn(corto, lista, f"La lista 'Nunca ONU ni BID' de la skill no nombra '{corto}' (fuente del Radar)")


class SinSql(unittest.TestCase):
    def test_ninguna_tarea_pide_sql(self):
        """La cuota de SQL de Notion se comparte con el Radar: skills y tareas usan modo 'rows', no SQL."""
        for ruta, texto in textos().items():
            for linea in texto.splitlines():
                if "SQL" in linea:
                    self.assertIn("no SQL", linea, f"{ruta} menciona SQL sin decir 'no SQL': {linea.strip()[:120]}")


if __name__ == "__main__":
    unittest.main()
