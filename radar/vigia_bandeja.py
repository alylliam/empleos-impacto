"""Vigía de la Bandeja de vacantes (mejora 7, 4/12/2026).

La Bandeja se procesa en el Mac de lunes a viernes a las 9:00 y a las 15:00 Chile (la de las 9:00
desde el 18/12/2026). Si el Mac estaba apagado, los links quedan esperando y nadie se entera.
Este script lo corre vigia.yml en sus dos turnos: a las 11:15 revisa la corrida de las 9:00 (links
guardados antes de las 8:30) y a las 17:15 la de las 15:00 (links guardados antes de las 14:30).
Si quedó alguno en Pendiente (o sin Estado), deja "PROBLEMA: ..." en bandeja.txt y el workflow abre
un aviso (issue) que llega por correo.

Uso: python3 radar/vigia_bandeja.py [--forzar]   (--forzar revisa aunque no sea un turno: usa el último)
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
    forzar = "--forzar" in sys.argv
    if ahora.hour >= 17 or (forzar and ahora.hour >= 15):
        turno, hora_bandeja, corte_h = "tarde", "15:00", 14
    elif ahora.hour >= 11 or forzar:
        turno, hora_bandeja, corte_h = "mañana", "9:00", 8
    else:
        turno = None
    if not forzar and (ahora.weekday() >= 5 or turno is None):
        escribir(["OK", "Fuera de turno: no se revisa la Bandeja."])
        return
    corte = ahora.replace(hour=corte_h, minute=30, second=0, microsecond=0)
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
    escribir(["PROBLEMA: la Bandeja no se procesó hoy (%s, %s)" % (ahora.strftime("%d/%m"), turno), "",
              "Hay %d link(s) esperando desde antes de las %s:" % (len(atrasados), hora_bandeja), ""] + atrasados +
             ["", "Lo más probable es que el Mac estuviera apagado o la app de Claude cerrada a las %s. " % hora_bandeja +
              "Abre la app y pídele a Claude que procese la Bandeja, o se hará sola en el próximo turno."])


if __name__ == "__main__":
    main()
