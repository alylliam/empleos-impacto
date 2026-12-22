"""Prueba las fuentes que fallan en GitHub, de forma normal y "con calma".
No usa Notion ni guarda nada: solo imprime qué respondió. Lo corre .github/workflows/probar-fuentes.yml."""
import json
import subprocess
import time

from util import UA

CALMA = ["Accept-Language: es-ES,es;q=0.9,en;q=0.8",
         "Accept: text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8"]
CUERPO = json.dumps({"limit": 20, "offset": 0, "searchText": "", "appliedFacets": {}})

PRUEBAS = [
    ("TNC", "https://nature.wd108.myworkdayjobs.com/wday/cxs/nature/ExternalCareers/jobs", CUERPO),
    ("Pew", "https://pewtrusts.wd5.myworkdayjobs.com/wday/cxs/pewtrusts/TrustsExternal/jobs", CUERPO),
    ("WRI", "https://wri.wd501.myworkdayjobs.com/wday/cxs/wri/WRI/jobs", CUERPO),
    ("WWF México", "https://www.wwf.org.mx/el_panda/convocatorias_y_bolsa_de_trabajo/", None),
    ("WWF Paraguay", "https://www.wwf.org.py/informate/convocatorias/", None),
    ("WWF Chile", "https://www.wwf.cl/quienes_somos/trabaja_con_nosotros/", None),
    ("CBF", "https://caribbeanbiodiversityfund.org/join-our-team/", None),
    # Sumadas el 19/12/2026: las de Workday pueden recibir 429 desde GitHub
    ("IRC", "https://theirc.wd1.myworkdayjobs.com/wday/cxs/theirc/External_Careers/jobs", CUERPO),
    ("PATH", "https://path.wd1.myworkdayjobs.com/wday/cxs/path/External/jobs", CUERPO),
    ("Habitat", "https://habitat.wd12.myworkdayjobs.com/wday/cxs/habitat/External/jobs", CUERPO),
    ("Plan International", "https://jobs.plan-international.org/sitemap.xml", None),
    ("CICR", "https://careers.icrc.org/sitemap.xml", None),
    ("NRC", "https://ekum.fa.em2.oraclecloud.com/hcmRestApi/resources/latest/recruitingCEJobRequisitions?onlyData=true&finder=findReqs;siteNumber=CX_2019,limit=5", None),
    ("MSF", "https://msf.recruitee.com/api/offers/", None),
    ("TECHO", "https://techo.org/wp-json/wp/v2/talento-techo?per_page=20", None),
    ("HIAS", "https://careers-api.clearcompany.com/v1/3fc09a8a-81c3-bc36-68b7-85c7db454e52", None),
    ("Save the Children", "https://hcri.fa.em2.oraclecloud.com/hcmRestApi/resources/latest/recruitingCEJobRequisitions?onlyData=true&finder=findReqs;siteNumber=CX_1,limit=5", None),
    ("CRS", "https://eipn.fa.us2.oraclecloud.com/hcmRestApi/resources/latest/recruitingCEJobRequisitions?onlyData=true&finder=findReqs;siteNumber=CX_1,limit=5", None),
]


def pedir(url, cuerpo, calma):
    cmd = ["curl", "-s", "-L", "--compressed", "-m", "40", "-o", "/dev/null", "-w", "%{http_code}", "-A", UA]
    for c in (CALMA if calma else []):
        cmd += ["-H", c]
    if cuerpo:
        cmd += ["-H", "Content-Type: application/json", "--data-binary", cuerpo]
    return subprocess.run(cmd + [url], capture_output=True, text=True).stdout or "sin respuesta"


for modo, calma, pausa in (("normal", False, 0), ("con calma", True, 30)):
    for nombre, url, cuerpo in PRUEBAS:
        time.sleep(pausa)
        print("%-10s %-13s %s" % (modo, nombre, pedir(url, cuerpo, calma)), flush=True)

# Lectura completa de Workday con el lector real del Radar (en paralelo, como en una corrida)
from concurrent.futures import ThreadPoolExecutor

import fuentes


def leer(f):
    t = time.time()
    try:
        avisos = f["leer"]()
        det = 0
        for a in avisos[:8]:  # algunos detalles, como en una corrida
            a["detalle"](a)
            det += 1
        return "lector     %-13s OK: %d avisos, %d detalles (%ds)" % (f["prefijo"], len(avisos), det, time.time() - t)
    except Exception as e:
        return "lector     %-13s FALLA: %s (%ds)" % (f["prefijo"], str(e)[:60], time.time() - t)


with ThreadPoolExecutor(3) as ex:
    for linea in ex.map(leer, [f for f in fuentes.FUENTES if f["prefijo"] in ("tnc", "pew", "wri")]):
        print(linea, flush=True)

# Sitios que no envían su certificado intermedio: se leen con radar/certificados/intermedios.pem (util.bajar).
from util import FalloFuente, bajar

for nombre, url in (("AECID", "https://www.aecid.gob.es/activos"),):
    t = time.time()
    try:
        print("certific.  %-13s OK: %d caracteres (%ds)" % (nombre, len(bajar(url)), time.time() - t), flush=True)
    except FalloFuente as e:
        print("certific.  %-13s FALLA: %s" % (nombre, str(e)[:80]), flush=True)

# Idealist: el Radar lo abre solo para comprobar los avisos de Compañeros en Salud (plataformas.aviso_idealist).
t = time.time()
try:
    avisos = next(f for f in fuentes.FUENTES if f["prefijo"] == "ces")["leer"]()
    print("idealist   %-13s %d activos, %d sin poder comprobar (%ds)" % (
        "ces", len(avisos), sum(1 for a in avisos if a.get("nota_radar")), time.time() - t), flush=True)
except FalloFuente as e:
    print("idealist   %-13s FALLA: %s" % ("ces", str(e)[:80]), flush=True)
