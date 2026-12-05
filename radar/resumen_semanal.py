"""Resumen semanal de fuentes que fallaron. Lo corre .github/workflows/resumen-semanal.yml los viernes.

Mira las listas que el Radar guardó en los últimos 7 días (historial de git) y las filas "Mac" de
Radar · Corridas. Deja el resultado en resumen.txt: primera línea "OK" (nada que avisar) o
"PROBLEMA: <título>" y después el detalle. El workflow abre un aviso (issue) solo si hay PROBLEMA.
"""
import datetime
import json
import os
import subprocess
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import notion  # noqa: E402
from bloqueadas import NOMBRES_MAC  # noqa: E402

CORRIDAS = os.environ.get("NOTION_CORRIDAS", "429576618de0811cb404ff09d2192462")
ARCHIVO = "radar/salida/candidatas.json"


def git(*args):
    return subprocess.run(["git"] + list(args), capture_output=True, text=True, check=True).stdout


def fallas_github():
    """(fallas por fuente, veces revisada por fuente, corridas, último error)."""
    fallas, revisadas, ultimo, corridas, paginas = Counter(), Counter(), {}, 0, set()
    for h in git("log", "--since=7 days ago", "--format=%H", "--", ARCHIVO).split():
        try:
            d = json.loads(git("show", "%s:%s" % (h, ARCHIVO)))
            fuentes = d["fuentes"]
        except Exception:
            continue
        corridas += 1
        for f in fuentes:
            revisadas[f["fuente"]] += 1
            if f.get("error"):
                fallas[f["fuente"]] += 1
                ultimo.setdefault(f["fuente"], f["error"])
        for x in d.get("paginas_con_error", []):
            paginas.add(x["fuente"])
            fallas[x["fuente"]] += 1
            ultimo.setdefault(x["fuente"], x["error"])
    for p in paginas:
        revisadas[p] = corridas
    return fallas, revisadas, corridas, ultimo


def corridas_mac():
    desde = (datetime.date.today() - datetime.timedelta(days=6)).isoformat()
    r = notion._post("databases/%s/query" % CORRIDAS,
                     {"filter": {"property": "Corrida", "title": {"contains": "Mac"}}, "page_size": 100})
    out = []
    for pg in r.get("results", []):
        P = pg["properties"]
        titulo = "".join(t.get("plain_text", "") for t in P["Corrida"]["title"])
        if titulo[:10] >= desde:
            caidas = "".join(t.get("plain_text", "") for t in (P.get("Fuentes caídas") or {}).get("rich_text", []))
            out.append((titulo, caidas.strip()))
    return sorted(out)


def dias_mac_sin_corrida(mac, hoy=None):
    """Lunes y jueves de los últimos 7 días (hasta ayer) en que la tarea de la Mac no dejó corrida."""
    hoy = hoy or datetime.date.today()
    hechas = {t[:10] for t, _ in mac}
    nombres = {0: "lunes", 3: "jueves"}
    faltan = []
    for i in range(7, 0, -1):
        d = hoy - datetime.timedelta(days=i)
        if d.weekday() in nombres and d.isoformat() not in hechas:
            faltan.append("%s %s" % (nombres[d.weekday()], d.strftime("%d/%m")))
    return faltan


def main():
    fallas, revisadas, corridas, ultimo = fallas_github()
    lineas = []
    otras = [(n, v) for n, v in fallas.most_common() if n not in NOMBRES_MAC]
    if otras:
        lineas += ["## Fuentes que fallaron en GitHub", ""]
        lineas += ["- **%s**: %d de %d corridas (%s)" % (n, v, revisadas[n], ultimo[n].split(" (")[0]) for n, v in otras]
        lineas.append("")
    try:
        mac = corridas_mac()
        malas = [(t, c) for t, c in mac if c and c.lower() not in ("ninguna", "-")]
        faltan = dias_mac_sin_corrida(mac)
        if faltan:
            lineas += ["## Fuentes que se leen desde tu Mac", "",
                       "No se leyeron el %s: lo más probable es que el Mac estuviera apagado o la app de Claude cerrada (%s)."
                       % (" ni el ".join(faltan), ", ".join(NOMBRES_MAC)), ""]
        if malas:
            lineas += ["## Fallas leyendo desde tu Mac", ""] + ["- %s: %s" % m for m in malas] + [""]
    except Exception as e:
        lineas += ["No pude leer Radar · Corridas: %s" % e, ""]
    if corridas == 0:
        lineas += ["El Radar no guardó ninguna lista en los últimos 7 días.", ""]
    if lineas:
        n = len(otras)
        titulo = "PROBLEMA: Fuentes con fallas, semana al %s" % datetime.date.today().strftime("%d/%m")
        salida = [titulo, "", "Corridas del Radar revisadas: %d." % corridas, ""] + lineas
    else:
        salida = ["OK", "%d corridas revisadas, sin fallas." % corridas]
    open("resumen.txt", "w", encoding="utf-8").write("\n".join(salida) + "\n")
    print("\n".join(salida))


if __name__ == "__main__":
    main()
