"""Lectura de Notion para evitar duplicados y para la revisión de calidad (solo lectura).

Lee dos bases:
  - Vacantes (todas las filas)
  - Radar · Descartadas (lo que Claude ya revisó y no cargó)
Necesita la variable NOTION_TOKEN (integración con acceso a ambas bases).
"""
import json
import os
import time
import urllib.error
import urllib.request

VACANTES = "f3819c15afe2437e9245d2cd28e8b622"
FICHA = "e8f09b5197e04ebfb5e2b3e21c0eac96"  # Sitios Web - Auditoría de APIs
DESCARTADAS = os.environ.get("NOTION_DESCARTADAS", "429576618de0819f97d0da98bbd5ad71")


def _token():
    """NOTION_TOKEN desde el entorno o desde el archivo radar/token-notion.txt (solo en el Mac)."""
    t = os.environ.get("NOTION_TOKEN", "").strip()
    if not t:
        ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "token-notion.txt")
        if os.path.exists(ruta):
            t = open(ruta).read().strip()
    return t


def _post(ruta, cuerpo):
    token = _token()
    if not token:
        raise RuntimeError("falta NOTION_TOKEN")
    for intento in range(5):
        req = urllib.request.Request(
            "https://api.notion.com/v1/" + ruta, data=json.dumps(cuerpo).encode(), method="POST",
            headers={"Authorization": "Bearer " + token, "Notion-Version": "2022-06-28", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(2 * (intento + 1))
                continue
            raise RuntimeError("Notion %s: %s" % (e.code, e.read()[:200]))
    raise RuntimeError("Notion no respondió")


def _txt(p):
    if not p:
        return ""
    return "".join(t.get("plain_text", "") for t in (p.get("title") or p.get("rich_text") or []))


def _todas(db):
    filas, cursor = [], None
    while True:
        cuerpo = {"page_size": 100}
        if cursor:
            cuerpo["start_cursor"] = cursor
        r = _post("databases/%s/query" % db, cuerpo)
        filas += r.get("results", [])
        if not r.get("has_more"):
            return filas
        cursor = r.get("next_cursor")


def leer_conocidas():
    out = []
    for pg in _todas(VACANTES):
        P = pg["properties"]
        out.append({
            "id_unica": _txt(P.get("ID única")), "url": (P.get("Fuente") or {}).get("url"),
            "titulo": _txt(P.get("Vacante")), "empresa": _txt(P.get("Empresa/Organización")),
            "paises": [o["name"] for o in (P.get("País") or {}).get("multi_select", [])],
            # para la revisión de calidad (radar/calidad.py)
            "estado": ((P.get("Estado") or {}).get("select") or {}).get("name"),
            "deadline": ((P.get("Deadline") or {}).get("date") or {}).get("start"),
            "notas": _txt(P.get("Notas")), "page_url": pg.get("url"),
        })
    if DESCARTADAS:
        for pg in _todas(DESCARTADAS):
            P = pg["properties"]
            out.append({"id_unica": _txt(P.get("ID única")), "url": (P.get("Link") or {}).get("url"),
                        "titulo": _txt(P.get("Vacante")), "empresa": _txt(P.get("Organización")), "paises": []})
    return out


def leer_ficha():
    """Estado de cada fuente en la ficha técnica: [{nombre, publico, otros, estado, prefijos}]."""
    out = []
    for pg in _todas(FICHA):
        P = pg["properties"]
        pref = _txt(P.get("Company Unique ID"))
        out.append({"nombre": _txt(P.get("Fuente")), "publico": _txt(P.get("Nombre público")),
                    "otros": _txt(P.get("Otros nombres")), "estado": ((P.get("Estado") or {}).get("select") or {}).get("name"),
                    "prefijos": {x.strip().lower() for x in pref.split(",") if x.strip()}})
    return out
