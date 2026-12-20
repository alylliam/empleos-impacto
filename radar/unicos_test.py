"""Prueba general de datos únicos (mejora 9.3.2, 20/12/2026).

Lee claude/unicos.json y revisa dos cosas:
1. Que ninguna huella aparezca fuera de su lugar en el repo (una copia).
2. Que el registro mismo esté sano: sin datos ni huellas repetidos, con lugares y
   pruebas que existen, y con cada huella todavía en su lugar (si no, la fila quedó vieja).
No usa internet ni Notion.
"""
import json
import os
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRO = "claude/unicos.json"
NO_MIRAR = {".git", "salida", "node_modules", "__pycache__"}
TEXTO = (".md", ".py", ".mjs", ".js", ".html", ".yml", ".json", ".txt", ".css")


def registro():
    with open(os.path.join(RAIZ, REGISTRO), encoding="utf-8") as f:
        return json.load(f)["datos"]


def archivos():
    """Archivos de texto del repo, sin datos generados ni pruebas (las pruebas citan huellas a propósito)."""
    for carpeta, subs, nombres in os.walk(RAIZ):
        subs[:] = [s for s in subs if s not in NO_MIRAR]
        for n in nombres:
            if not n.endswith(TEXTO) or n.endswith(("_test.py", ".test.mjs")):
                continue
            ruta = os.path.relpath(os.path.join(carpeta, n), RAIZ)
            if ruta == REGISTRO:
                continue
            with open(os.path.join(RAIZ, ruta), encoding="utf-8", errors="ignore") as f:
                yield ruta, f.read()


def en_lugar(ruta, lugares):
    return any(ruta == l or ruta.startswith(l.rstrip("/") + "/") for l in lugares)


class RegistroSano(unittest.TestCase):
    def test_cada_fila_completa(self):
        for d in registro():
            self.assertTrue(d.get("dato") and d.get("lugar"), f"Fila sin dato o sin lugar: {d}")
            self.assertTrue(d.get("huellas") or d.get("prueba"), f"'{d['dato']}' necesita una huella o una prueba propia")

    def test_sin_repetidos(self):
        datos = [d["dato"] for d in registro()]
        self.assertEqual(len(datos), len(set(datos)), "Hay dos filas con el mismo dato")
        huellas = [h.upper() for d in registro() for h in d.get("huellas", [])]
        self.assertEqual(len(huellas), len(set(huellas)), "Dos filas usan la misma huella")

    def test_lugares_y_pruebas_existen(self):
        for d in registro():
            for l in d["lugar"] + ([d["prueba"]] if d.get("prueba") else []) + list(d.get("excepciones", {})):
                self.assertTrue(os.path.exists(os.path.join(RAIZ, l)), f"'{d['dato']}': {l} no existe (la fila quedó vieja)")

    def test_cada_huella_sigue_en_su_lugar(self):
        textos = dict(archivos())
        for d in registro():
            for h in d.get("huellas", []):
                ok = any(h.upper() in t.upper() for r, t in textos.items() if en_lugar(r, d["lugar"]))
                self.assertTrue(ok, f"'{d['dato']}': la huella {h!r} ya no está en {d['lugar']} (la fila quedó vieja)")


class SinCopias(unittest.TestCase):
    def test_ninguna_huella_fuera_de_su_lugar(self):
        textos = list(archivos())
        for d in registro():
            permitidos = d["lugar"] + list(d.get("excepciones", {}))
            for h in d.get("huellas", []):
                for ruta, texto in textos:
                    if h.upper() in texto.upper() and not en_lugar(ruta, permitidos):
                        self.fail(f"'{d['dato']}' está copiado en {ruta} (huella {h!r}). Vive solo en {d['lugar']}: léelo de ahí")


if __name__ == "__main__":
    unittest.main()
