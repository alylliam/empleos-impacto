"""Vigía de la Bandeja de vacantes (mejora 7, 4/12/2026).

La Bandeja se procesa en el Mac de lunes a viernes a las 15:00 Chile. Si el Mac estaba apagado,
los links quedan esperando y nadie se entera. Este script lo corre vigia.yml en el turno de la tarde
(17:15 Chile): si hay links en Pendiente (o sin Estado) guardados antes de las 14:30 de hoy, deja
"PROBLEMA: ..." en bandeja.txt y el workflow abre un aviso (issue) que llega por correo.

Uso: python3 radar/vigia_bandeja.py [--forzar]   (--forzar revisa aunque no sea el turno de la tarde)
"""
import datetime
import os
import sys
import zoneinfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import notion  # noqa: E402

BANDEJA = os.environ.get("NOTION_BANDEJA", "42c576618de08174b718ed27fdbd9689")
SALIDA = "bandeja.txt"
CHILE = zoneinfo.ZoneInfo("America/Santiago")


def escribir(lineas):
    with open(SALIDA, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    print("\n".join(lineas))


def main():
    ahora = datetime.datetime.now(CHILE)
    if "--forzar" not in sys.argv and (ahora.weekday() >= 5 or ahora.hour < 17):
        escribir(["OK", "Fuera del turno de la tarde: no se revisa la Bandeja."])
        return
    corte = ahora.replace(hour=14, minute=30, second=0, microsecond=0)
    try:
        r = notion._post("databases/%s/query" % BANDEJA, {
            "filter": {"or": [{"property": "Estado", "select": {"is_empty": True}},
                              {"property": "Estado", "select": {"equals": "Pendiente"}}]},
            "page_size": 100})
    except Exception as e:
        escribir(["PROBLEMA: el vigía no pudo leer la Bandeja de vacantes", "",
                  "Error: %s" % e, "",
                  "Si dice 404 u object_not_found: en Notion abre la Bandeja de vacantes, menú ··· > Conexiones, "
                  "y agrega la misma integración que usa el Radar."])
        return
    atrasados = []
    for pg in r.get("results", []):
        creado = datetime.datetime.fromisoformat(pg["created_time"].replace("Z", "+00:00")).astimezone(CHILE)
        if creado < corte:
            P = pg["properties"]
            nombre = "".join(t.get("plain_text", "") for t in P["Nombre"]["title"]) or "(sin nombre)"
            atrasados.append("- %s (guardado el %s)" % (nombre, creado.strftime("%d/%m %H:%M")))
    if not atrasados:
        escribir(["OK", "La Bandeja no tiene links atrasados."])
        return
    escribir(["PROBLEMA: la Bandeja no se procesó hoy (%s)" % ahora.strftime("%d/%m"), "",
              "Hay %d link(s) esperando desde antes de las 15:00:" % len(atrasados), ""] + atrasados +
             ["", "Lo más probable es que el Mac estuviera apagado o la app de Claude cerrada a las 15:00. "
              "Abre la app y pídele a Claude que procese la Bandeja, o se hará sola en el próximo turno."])


if __name__ == "__main__":
    main()
