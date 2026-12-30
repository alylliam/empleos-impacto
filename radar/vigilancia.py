"""Vigilante de páginas sin lista de vacantes (texto libre).

En cada corrida baja la página, se queda con las líneas y links que hablan de empleo
y las compara con la corrida anterior. Solo avisa lo que apareció de nuevo, para que
Claude lo lea y decida si hay una vacante. La primera vez solo guarda la página (no avisa).

La memoria queda en radar/salida/vigilancia.json (GitHub la guarda en cada corrida).
Solo se vigilan páginas cuyo robots.txt lo permite y sin bloqueo anti-robots.
"""
import hashlib
import json
import os
import re

from util import FalloFuente, bajar, norm, texto

ONG = "ONG / sin fines de lucro"
FUN = "Fundación / fondo filantrópico"
MUL = "Multilateral / Banco de Desarrollo"
ONU = "ONU"
INV = "Investigación / universidad"
EIM = "Empresa de impacto (B / social / cooperativa)"
EMP = "Empresa"

# nombre (igual que en la ficha técnica), prefijo, url, tipo, vertical, país
PAGINAS = [
    ("AMATELA", "amatela", "https://www.amatela.org/unete-amatela", ONG, ["Naturaleza"], None),
    ("BCRC-Caribe (Centro Regional del Convenio de Basilea)", "bcrc", "https://www.bcrc-caribbean.org/category/opportunities/", MUL, ["Clima"], None),
    ("Belize Audubon Society", "bas", "https://belizeaudubon.org/", ONG, ["Naturaleza"], "Belice"),
    ("BFREE (Belize Foundation for Research & Environmental Education)", "bfree", "https://www.bfreebz.org/get-involved/", ONG, ["Naturaleza"], "Belice"),
    ("Caribbean Biodiversity Fund (CBF)", "cbf", "https://caribbeanbiodiversityfund.org/join-our-team/", FUN, ["Naturaleza"], None),
    ("Conservation Strategy Fund (CSF)", "csf", "https://www.conservation-strategy.org/careers", ONG, ["Naturaleza", "Clima"], None),
    ("CCREEE – Centro Caribeño de Energía Renovable y Eficiencia Energética", "ccreee", "https://www.ccreee.org/procurements/tor-me/", MUL, ["Clima"], None),
    ("Fundación EU-LAC", "eu-lac", "https://eulacfoundation.org/es/oportunidades/trabajar-con-nosotros", MUL, ["Desarrollo Social"], None),
    ("FUNDES", "fundes", "https://fundes.org/", EIM, ["Desarrollo Social"], None),
    ("Root Capital", "rootcapital", "https://rootcapital.org/careers/", ONG, ["Finanzas", "Agro"], None),
    ("SOIL Haití", "soil", "https://www.oursoil.org/", ONG, ["Desarrollo Social"], "Haití"),
    ("Southern Voice", "southernvoice", "https://southernvoice.org/career-opportunity/", INV, ["Desarrollo Social"], None),
    ("Vivamos Mejor Guatemala", "vivamosmejor", "https://vivamosmejor.org.gt/involucrate/", ONG, ["Desarrollo Social"], "Guatemala"),
    ("VOICE Network", "voice", "https://voicenetwork.cc/news-updates/hiring-latin-america/", ONG, ["Agro"], None),
    ("WCS Belize (Wildlife Conservation Society)", "wcs-bz", "https://belize.wcs.org/en-us/About-Us/Career-Opportunities.aspx", ONG, ["Naturaleza"], "Belice"),
    ("Ya'axché Conservation Trust", "yaaxche", "https://www.yaaxche.org/careers/", ONG, ["Naturaleza"], "Belice"),
    # Universidades y centros de investigación (4/12/2026, pedido de Lily)
    ("CANARI (Caribbean Natural Resources Institute)", "canari", "https://canari.org/job-openings/", INV, ["Naturaleza"], "Trinidad y Tobago"),
    ("EARTH University", "earth", "https://www.earth.ac.cr/about-earth/jobs/administrative-positions/", INV, ["Agro"], "Costa Rica"),
    ("Fundación Charles Darwin", "darwin", "https://www.darwinfoundation.org/en/get-involved/vacancies", INV, ["Naturaleza"], "Ecuador"),
    ("Fundar", "fundar", "https://fund.ar/busquedas/", INV, ["Desarrollo Social"], "Argentina"),
    ("Instituto Igarapé", "igarape", "https://igarape.org.br/oportunidades/", INV, ["Desarrollo Social"], "Brasil"),
    ("OTS – Organization for Tropical Studies", "ots", "https://tropicalstudies.org/wp_off/careers.php", INV, ["Naturaleza"], "Costa Rica"),
    ("UPEACE – Universidad para la Paz", "upeace", "https://upeace.org/jobs/", INV, ["Desarrollo Social"], "Costa Rica"),
    ("Zamorano – Escuela Agrícola Panamericana", "zamorano", "https://zamorano.edu/trabaja-con-nosotros/", INV, ["Agro"], "Honduras"),
    # ONG de EE.UU. y bienestar animal (4/12/2026, pedido de Lily)
    ("Rainforest Trust", "rainforesttrust", "https://www.rainforesttrust.org/about-us/careers/", ONG, ["Naturaleza"], None),
    ("Animal Equality (Igualdad Animal)", "animalequality", "https://animalequality.org/jobs/", ONG, ["Agro"], None),
    ("Sinergia Animal", "sinergia", "https://sinergiaanimal.org/careers", ONG, ["Agro"], None),
    ("World Animal Protection (Proteção Animal Mundial)", "wap", "https://careers.worldanimalprotection.org/WorldAnimalProtection/", ONG, ["Agro"], None),
    # Consultorías que se publican como "Solicitud de propuestas" en PDF (11/12/2026, pedido de Lily)
    ("Conservación Internacional Costa Rica", "ci-cr", "https://costa-rica.conservation.org/oportunidades", ONG, ["Naturaleza", "Clima"], "Costa Rica"),
    # Avisos en el blog, mezclados con noticias: se vigila la búsqueda "convocatoria" (12/12/2026, pedido de Lily)
    ("Wetlands International LAC", "wetlands-lac", "https://lac.wetlands.org/?s=convocatoria", ONG, ["Clima", "Naturaleza"], "Panamá"),
    # Agencias de cooperación bilateral: personal local en sus oficinas (12/12/2026, pedido de Lily)
    # GIZ publica empleos en giz.de solo para México, Colombia y Brasil (Brasil postula por Reachr)
    ("GIZ", "giz", "https://www.giz.de/en/es-mx/mexico/jobs", MUL, ["Desarrollo Social", "Clima"], "México"),
    ("GIZ", "giz", "https://www.giz.de/en/colombia-espanol/jobs", MUL, ["Desarrollo Social", "Clima"], "Colombia"),
    ("GIZ", "giz", "https://www.giz.de/en/pt-br/brasil/jobs", MUL, ["Desarrollo Social", "Clima"], "Brasil"),
    # AECID: plazas de las Oficinas de Cooperación en el exterior (todos los países; filtrar las de la región)
    ("AECID", "aecid", "https://www.aecid.gob.es/activos", MUL, ["Desarrollo Social"], None),
    # Organizaciones remotas sin lista legible (15/12/2026, pedido de Lily)
    ("Mongabay", "mongabay", "https://mongabay.org/es/oportunidades-en-periodismo/empleos-y-becas/", ONG, ["Naturaleza"], None),
    ("Forest Trends", "foresttrends", "https://www.forest-trends.org/who-we-are/careers/", ONG, ["Naturaleza", "Finanzas"], None),
    ("FRIDA – Fondo de Jóvenes Feministas", "frida", "https://youngfeministfund.org/join-us/", FUN, ["Desarrollo Social"], None),
    # Consultoras de desarrollo (15/12/2026, pedido de Lily)
    ("Creative Associates International", "creative", "https://www.creativeassociatesinternational.com/careers/openings/", EMP, ["Desarrollo Social"], None),
    # Multilaterales y bancos con página fija (16/12/2026, pedido de Lily)
    ("FONPLATA – Banco de Desarrollo", "fonplata", "https://fonplata.org/en/opportunities/staff-recruitment", MUL, ["Finanzas", "Desarrollo Social"], None),
    ("Banco de Desarrollo del Caribe (CDB)", "cdb", "https://www.caribank.org/work-with-us/careers/open-positions", MUL, ["Finanzas", "Desarrollo Social"], "Barbados"),
    ("UICN – Unión Internacional para la Conservación de la Naturaleza", "uicn", "https://www.iucn.org/involved/jobs/", MUL, ["Naturaleza"], None),
    # Finanzas de impacto (28/12/2026, tanda con Lily)
    ("Deetken Impact", "deetken", "https://deetkenimpact.com/job-opportunities/", EMP, ["Finanzas", "Clima"], None),
    ("MCE Social Capital", "mce", "https://www.mcesocap.org/careers", ONG, ["Finanzas", "Agro"], None),
    # Perfiles en PDF como imágenes con link (18/12/2026, pedido de Lily)
    ("Instituto 25A (I25A)", "i25a", "https://i25a.gt/convocatorias/", ONG, ["Desarrollo Social"], "Guatemala"),
    # Marca cada puesto como abierto o cerrado, sin fechas ni links propios (21/12/2026, decisión de Lily)
    ("Aldeas Infantiles SOS Ecuador", "aldeas-ec", "https://aldeasinfantiles.org.ec/aldeas-infantiles-ecuador/contactanos/bolsa-de-empleo/", ONG, ["Desarrollo Social"], "Ecuador"),
    # ONG europeas (29/12/2026, tanda con Lily)
    ("Diakonia", "diakonia", "https://www.diakonia.se/en/about-us/job-opportunities/", ONG, ["Desarrollo Social"], None),
    ("We Effect", "weeffect", "https://www.weeffect.org/jobs-announcements/", ONG, ["Desarrollo Social", "Agro"], None),
    # Organizaciones remotas y con equipo en LATAM (29/12/2026, tanda con Lily)
    ("Tor Project", "torproject", "https://www.torproject.org/about/jobs/", ONG, ["Desarrollo Social"], None),
    ("The Engine Room", "engineroom", "https://www.theengineroom.org/jobs/", ONG, ["Desarrollo Social"], None),
    ("Global Voices", "globalvoices", "https://globalvoices.org/about/jobs/", ONG, ["Desarrollo Social"], None),
    ("Open Earth Foundation", "openearth", "https://www.openearth.org/careers", ONG, ["Clima"], None),
    ("ITDP (Institute for Transportation and Development Policy)", "itdp", "https://itdp.org/careers/", ONG, ["Clima", "Desarrollo Social"], None),
    ("Nia Tero", "niatero", "https://www.niatero.org/careers", ONG, ["Naturaleza", "Desarrollo Social"], None),
]

_EMPLEO = re.compile(
    r"vacan|vaga|empleo|trabaj|consultor|consultan|cargo|puesto|position|\bjobs?\b|hiring|career|oportunidad|opportunit|"
    r"convocatoria|deadline|fecha limite|cierre|apply|postul|recruit|officer|manager|coordinat|specialist|especialista|"
    r"solicitud de propuestas|assistant|asistente|ranger|guardaparque|intern|pasant|\btdr\b|terms of reference|terminos de referencia|analyst|analista|director")


def _huellas(html):
    """Líneas y links que hablan de empleo, normalizados."""
    html = re.sub(r"(?is)<(script|style|nav|footer|header)[^>]*>.*?</\1>", " ", html)
    out = {}
    for linea in texto(html).split("\n"):
        l = linea.strip()
        if 8 <= len(l) <= 300 and _EMPLEO.search(norm(l)):
            out[norm(l)] = l
    for m in re.finditer(r'<a\b([^>]*)href=["\']([^"\'#]+)["\']([^>]*)>(.*?)</a>', html, re.S | re.I):
        t = texto(m.group(4))
        if not t:  # link que es solo una imagen (p. ej. Instituto 25A): usar su title
            tit = re.search(r'\btitle=["\']([^"\']+)["\']', m.group(1) + m.group(3), re.I)
            t = texto(tit.group(1)) if tit else ""
        href = m.group(2)
        if t and (_EMPLEO.search(norm(t)) or _EMPLEO.search(norm(href))) and len(t) <= 200:
            out[norm(t) + " -> " + href] = "%s -> %s" % (t, href)
    return out


def revisar(ruta_estado, activas=None):
    """Devuelve (cambios, errores). `activas`: nombres a vigilar (None = todas)."""
    try:
        estado = json.load(open(ruta_estado))
    except Exception:
        estado = {}
    cambios, errores = [], []
    for nombre, prefijo, url, tipo, vertical, pais in PAGINAS:
        if activas is not None and nombre not in activas:
            continue
        try:
            h = _huellas(bajar(url))
        except FalloFuente as e:
            errores.append({"fuente": nombre, "error": str(e)})
            continue
        if not h:
            errores.append({"fuente": nombre, "error": "la página no tiene texto de empleo (¿cambió el diseño?)"})
            continue
        claves = {hashlib.sha1(k.encode()).hexdigest()[:12]: v for k, v in h.items()}
        previas = estado.get(url)
        estado[url] = sorted(claves)
        if previas is None:
            continue  # primera vez: solo se guarda
        nuevas = [v for k, v in claves.items() if k not in set(previas)]
        if nuevas:
            cambios.append({"fuente": nombre, "prefijo": prefijo, "pagina": url, "tipo_organizacion": tipo,
                            "vertical_sugerida": vertical, "pais_sugerido": pais, "lineas_nuevas": nuevas[:40]})
    os.makedirs(os.path.dirname(ruta_estado), exist_ok=True)
    json.dump(estado, open(ruta_estado, "w"), indent=0)
    return cambios, errores
