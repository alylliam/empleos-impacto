"""Pasa a "ONU" el Tipo de organización de las vacantes de organismos del sistema ONU.

Uso (desde la carpeta empleos-impacto):
  python3 radar/reclasificar_onu.py                  # simulación: no escribe nada
  python3 radar/reclasificar_onu.py --solo-vigentes  # simula solo las vacantes publicadas
  python3 radar/reclasificar_onu.py --aplicar        # escribe en Notion

Solo cambia filas cuyo tipo es "Multilateral / Banco de Desarrollo" o está vacío.
No toca ningún otro campo. Deja la lista en radar/salida/reclasificar-onu.csv.
"""
import csv
import json
import os
import re
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import notion as N

ONU = "ONU"
MUL = "Multilateral / Banco de Desarrollo"
VIGENTES = {"Nueva", "Abierta", "Cierra en 7 días", "Cierra en 2 días"}

# Organismos del sistema ONU (decisión 2a: incluye OIM, OPS, ITC y Pacto Global)
SI = re.compile(r"""
  \bONU\b | \bUN\b | \bUN[-\s] | United\ Nations | Naciones\ Unidas | \bPNUD\b | \bUNDP\b | \bUNICEF\b |
  \bOIM\b | \bIOM\b | \bCEPAL\b | \bECLAC\b | Economic\ Commission | \bCESPAP\b | \bESCAP\b | \bUNESCO\b | \bFAO\b |
  \bOMM\b | \bWMO\b | \bPNUMA\b | \bUNEP\b | \bUNFPA\b | \bUNOPS\b | \bUNIDO\b | \bONUDI\b | \bACNUR\b | \bUNHCR\b |
  \bOCHA\b | Humanitarian\ Affairs | \bOHCHR\b | \bO?ACNUDH\b | High\ Commissioner\ for\ Human\ Rights | Alto\ Comisionado |
  Resident\ Coordinator | Coordinador(?:es|/a)?\ Residente | (?:ONU|UN)[-\ ]H[aá]bitat | Human\ Settlements | \bPAHO\b | \bOPS\b | Pan\ American\ Health |
  International\ Trade\ Centre | \(ITC\) | Global\ Compact | Pacto\ (?:Global|Mundial) | \bUNCTAD\b | \bUNCCD\b |
  \bUNDRR\b | Disaster\ Risk\ Reduction | \bUNODC\b | Drugs\ and\ Crime | \bUNSOH\b | Support\ Office\ in\ Haiti |
  Verification\ Mission | Misión\ de\ Verificación | \bUNV\b | \bUNDSS\b | \bUNCDF\b | \bOIT\b | \bILO\b | \bIFAD\b | \bFIDA\b |
  \bWFP\b | World\ Food\ Programme | \bUNAIDS\b | \bONUSIDA\b | \bIPCC\b |
  ^Department\ of\ (?:Global\ Communications|Safety\ and\ Security|Operational\ Support|Political) |
  ^Office\ of\ (?:Administration\ of\ Justice|Internal\ Oversight) | Secretar[ií]a\ ONU | ^DOS\b
""", re.X)  # sin ignorar mayúsculas: "un", "dos" u "ops" en minúscula no son siglas
# Quedan fuera aunque el nombre se parezca (decisión 2a)
NO = re.compile(r"Seabed|Fondos\ Marinos|\bISA\b|Rescue\ Committee|\bBID\b|\bIDB\b|\bCAF\b|\bIICA\b|GGGI|World\ Bank|Banco\ Mundial|Humanity", re.X | re.I)


def es_onu(org):
    return bool(org) and bool(SI.search(org)) and not NO.search(org)


def _patch(page_id):
    req = urllib.request.Request(
        "https://api.notion.com/v1/pages/" + page_id, method="PATCH",
        data=json.dumps({"properties": {"Tipo de organización": {"select": {"name": ONU}}}}).encode(),
        headers={"Authorization": "Bearer " + N._token(), "Notion-Version": "2022-06-28", "Content-Type": "application/json"})
    for intento in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60):
                return
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(2 * (intento + 1))
                continue
            raise
    raise RuntimeError("Notion no respondió")


def main():
    aplicar = "--aplicar" in sys.argv
    solo_vigentes = "--solo-vigentes" in sys.argv
    cambios, por_org = [], {}
    for pg in N._todas(N.VACANTES):
        P = pg["properties"]
        org = N._txt(P.get("Empresa/Organización"))
        tipo = (P.get("Tipo de organización", {}).get("select") or {}).get("name") or ""
        estado = (P.get("Estado", {}).get("select") or {}).get("name") or ""
        if tipo not in ("", MUL) or not es_onu(org):
            continue
        if solo_vigentes and estado not in VIGENTES:
            continue
        cambios.append((pg["id"], org, tipo or "(vacío)", estado))
        por_org[org] = por_org.get(org, 0) + 1

    os.makedirs(os.path.join(os.path.dirname(__file__), "salida"), exist_ok=True)
    ruta = os.path.join(os.path.dirname(__file__), "salida", "reclasificar-onu.csv")
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["organizacion", "tipo_actual", "estado", "page_id"])
        for c in sorted(cambios, key=lambda c: c[1]):
            w.writerow([c[1], c[2], c[3], c[0]])
    vig = sum(1 for c in cambios if c[3] in VIGENTES)
    print("%d vacantes pasan a ONU (%d vigentes, %d cerradas u otras). Lista: %s" % (len(cambios), vig, len(cambios) - vig, ruta))
    for org, n in sorted(por_org.items(), key=lambda x: -x[1]):
        print("  %4d  %s" % (n, org))
    if not aplicar:
        print("\nSimulación: no se escribió nada. Para aplicar: --aplicar")
        return
    for i, c in enumerate(cambios, 1):
        _patch(c[0])
        time.sleep(0.35)  # ~3 por segundo, el límite de Notion
        if i % 50 == 0:
            print("  %d/%d" % (i, len(cambios)))
    print("Aplicados %d cambios." % len(cambios))


if __name__ == "__main__":
    main()
