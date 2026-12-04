"""Lee desde la Mac las fuentes que bloquean a GitHub (403). La usa la tarea local "fuentes-desde-la-mac".

Uso: python3 radar/leer_mac.py CARPETA
Deja en CARPETA candidatas.json e informe.md (mismo formato que el Radar) y la memoria de la página vigilada.
No usa Notion: quien carga debe revisar que las candidatas no estén ya en Vacantes ni en Descartadas.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import radar  # noqa: E402
import vigilancia  # noqa: E402
from bloqueadas import FUENTES_MAC, PAGINAS_MAC  # noqa: E402


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    carpeta = os.path.abspath(sys.argv[1])
    radar.SALIDA = carpeta
    sys.argv = ["radar.py", "--solo", ",".join(FUENTES_MAC), "--sin-notion"]
    radar.main()
    cambios, errores = vigilancia.revisar(os.path.join(carpeta, "vigilancia.json"), set(PAGINAS_MAC))
    ruta = os.path.join(carpeta, "candidatas.json")
    d = json.load(open(ruta))
    d["paginas_con_cambios"], d["paginas_con_error"] = cambios, errores
    d["resumen"]["paginas_con_cambios"] = len(cambios)
    json.dump(d, open(ruta, "w"), ensure_ascii=False, indent=1)
    caidas = ["%s: %s" % (f["fuente"], f["error"]) for f in d["fuentes"] if f["error"]]
    caidas += ["%s: %s" % (x["fuente"], x["error"]) for x in errores]
    print("Candidatas: %d · páginas con novedades: %d" % (len(d["candidatas"]), len(cambios)))
    print("Fuentes caídas: %s" % ("; ".join(caidas) or "ninguna"))


if __name__ == "__main__":
    main()
