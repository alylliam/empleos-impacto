"""Vigía del Radar: revisa en Notion si la corrida del turno salió bien.

Lo corre .github/workflows/vigia.yml después de cada turno (lunes a viernes).
Lee la base "Radar · Corridas" y deja el resultado en vigia.txt:
  - primera línea "OK" si la corrida existe y salió bien;
  - si no, primera línea "PROBLEMA: <título del aviso>" y después el detalle.
El workflow abre un aviso (issue) en GitHub solo cuando hay PROBLEMA; GitHub se lo manda a Lily por correo.

Uso: python3 radar/vigia.py [AAAA-MM-DD mañana|tarde]
Sin argumento, mira el turno que ya debió terminar según la hora de Chile.
"""
import datetime
import os
import sys
import zoneinfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import notion  # noqa: E402

CORRIDAS = os.environ.get("NOTION_CORRIDAS", "429576618de0811cb404ff09d2192462")
SALIDA = "vigia.txt"


def turno_a_revisar():
    ahora = datetime.datetime.now(zoneinfo.ZoneInfo("America/Santiago"))
    if ahora.weekday() >= 5:
        return None, ahora
    if ahora.hour >= 17:
        return "%s tarde" % ahora.date(), ahora
    if ahora.hour >= 11:
        return "%s mañana" % ahora.date(), ahora
    return None, ahora


def texto(p):
    return "".join(t.get("plain_text", "") for t in (p.get("title") or p.get("rich_text") or []))


def escribir(lineas):
    with open(SALIDA, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    print("\n".join(lineas))


def main():
    corrida = " ".join(sys.argv[1:]).strip() or None
    if not corrida:
        corrida, ahora = turno_a_revisar()
        if not corrida:
            escribir(["OK", "Fuera de horario (%s): no hay turno que revisar." % ahora.strftime("%a %H:%M")])
            return
    try:
        r = notion._post("databases/%s/query" % CORRIDAS,
                         {"filter": {"property": "Corrida", "title": {"equals": corrida}}, "page_size": 50})
    except Exception as e:  # sin acceso a la base, token vencido, etc.
        escribir(["PROBLEMA: el vigía no pudo leer Radar · Corridas",
                  "Error: %s" % e,
                  "Si dice 404 u object_not_found: en Notion abre la base Radar · Corridas, menú ··· > Conexiones, y agrega la misma integración que usa el Radar."])
        return
    filas = r.get("results", [])
    ok, fallas = [], []
    for pg in filas:
        P = pg["properties"]
        res = ((P.get("Resultado") or {}).get("select") or {}).get("name")
        creadas = (P.get("Creadas") or {}).get("number") or 0
        cand = (P.get("Candidatas") or {}).get("number") or 0
        notas = texto(P.get("Notas") or {})
        if res == "OK" or (not res and (creadas or cand)):
            ok.append((creadas, texto(P.get("Para validar") or {})))
        else:
            fallas.append(notas or "(sin notas)")
    if ok:
        creadas, pv = ok[-1]
        escribir(["OK", "Corrida %s: %d creadas. %s" % (corrida, creadas, pv)])
    elif fallas:
        escribir(["PROBLEMA: el Radar falló en la corrida %s" % corrida, ""]
                 + ["- " + n for n in fallas]
                 + ["", "Detalle en Notion: Radar · Corridas. Si quieres, pídele a Claude que lo revise."])
    else:
        escribir(["PROBLEMA: no apareció la corrida %s" % corrida, "",
                  "El Radar no dejó ninguna fila en Radar · Corridas para este turno.",
                  "Puede que la rutina en la nube no haya arrancado. Pídele a Claude que lo revise."])


if __name__ == "__main__":
    main()
