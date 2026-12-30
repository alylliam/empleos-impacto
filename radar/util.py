"""Herramientas comunes: descargar, limpiar texto, fechas y países."""
import gzip
import html as htmlmod
import json
import re
import threading
import time
import unicodedata
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
    CHILE = ZoneInfo("America/Santiago")
except Exception:  # pragma: no cover
    CHILE = timezone(timedelta(hours=-3))

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"


class FalloFuente(Exception):
    """La fuente no respondió o cambió de formato."""


# Workday (TNC, Pew, WRI) responde "429: demasiadas consultas" si le llegan varias juntas desde GitHub:
# a esos sitios se les pide de a una, con pausa, y ante un 429 se espera bastante más antes de reintentar.
_TURNO_WORKDAY = threading.Lock()
PAUSA_WORKDAY = 2
ESPERAS_429 = (30, 60)


# Largo máximo del texto de un aviso al leerlo. El Radar lo revisa completo (modalidad) y después
# le pasa a Claude solo el comienzo.
DIAS_MAX = 15  # antigüedad máxima de publicación de una vacante
LARGO = 20000


def hoy():
    return datetime.now(CHILE).date()


def bajar(url, metodo="GET", datos=None, cabeceras=None, tiempo=40, intentos=2, con_url=False):
    """Descarga una URL y devuelve el texto. Reintenta una vez tras 5 segundos.
    Con con_url=True devuelve (texto, link final después de las redirecciones)."""
    cab = {"User-Agent": UA, "Accept-Encoding": "gzip", "Accept": "*/*"}
    if cabeceras:
        cab.update(cabeceras)
    cuerpo = None
    if datos is not None:
        cuerpo = json.dumps(datos).encode() if not isinstance(datos, bytes) else datos
        cab.setdefault("Content-Type", "application/json")
    ultimo = None
    calma = "myworkdayjobs.com" in url
    if calma:
        intentos = max(intentos, len(ESPERAS_429) + 1)
    for i in range(intentos):
        espera = 5
        try:
            req = urllib.request.Request(url, data=cuerpo, headers=cab, method=metodo)
            with _abrir(req, tiempo, calma) as r:
                raw = r.read()
                if r.headers.get("Content-Encoding") == "gzip" or raw[:2] == b"\x1f\x8b":
                    raw = gzip.decompress(raw)
                cs = r.headers.get_content_charset() or "utf-8"
                t = raw.decode(cs, errors="replace")
                return (t, r.geturl()) if con_url else t
        except urllib.error.HTTPError as e:
            ultimo = "HTTP %s" % e.code
            if e.code in (404, 410):
                break
            if e.code == 429 and calma:
                espera = ESPERAS_429[min(i, len(ESPERAS_429) - 1)]
        except Exception as e:  # timeout, DNS, SSL
            ultimo = type(e).__name__ + ": " + str(e)[:80]
            if "CERTIFICATE_VERIFY_FAILED" in str(e):
                r = _con_intermedios(req, tiempo)
                if r is not None:
                    return (r, url) if con_url else r
            if "SSL" in str(e) or "TLS" in str(e):
                r = _con_curl(url, metodo, cuerpo, cab, tiempo)
                if r is not None:
                    return (r, url) if con_url else r
        if i + 1 < intentos:
            time.sleep(espera)
    raise FalloFuente("%s (%s)" % (ultimo, url[:90]))


def _abrir(req, tiempo, calma):
    if not calma:
        return urllib.request.urlopen(req, timeout=tiempo)
    with _TURNO_WORKDAY:
        time.sleep(PAUSA_WORKDAY)
        return urllib.request.urlopen(req, timeout=tiempo)


def _con_intermedios(req, tiempo):
    """Respaldo para sitios que no envían su certificado intermedio (AECID): reintenta sumando
    los de radar/certificados/intermedios.pem a los de siempre. La verificación sigue igual de estricta."""
    import os
    import ssl
    try:
        ctx = ssl.create_default_context()
        ctx.load_verify_locations(os.path.join(os.path.dirname(os.path.abspath(__file__)), "certificados", "intermedios.pem"))
        with urllib.request.urlopen(req, timeout=tiempo, context=ctx) as r:
            raw = r.read()
            if r.headers.get("Content-Encoding") == "gzip" or raw[:2] == b"\x1f\x8b":
                raw = gzip.decompress(raw)
            return raw.decode(r.headers.get_content_charset() or "utf-8", errors="replace")
    except Exception:
        return None


def _con_curl(url, metodo, cuerpo, cab, tiempo):
    """Respaldo para sitios cuyo cifrado no acepta el Python del sistema."""
    import subprocess
    cmd = ["curl", "-s", "-L", "--compressed", "-m", str(tiempo), "-X", metodo, "-A", UA, url]
    for k, v in cab.items():
        if k not in ("User-Agent", "Accept-Encoding"):
            cmd[1:1] = ["-H", "%s: %s" % (k, v)]
    if cuerpo:
        cmd[1:1] = ["--data-binary", cuerpo.decode()]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=tiempo + 5)
        return r.stdout.decode("utf-8", "replace") if r.returncode == 0 and r.stdout else None
    except Exception:
        return None


def bajar_json(url, **kw):
    t = bajar(url, **kw)
    try:
        return json.loads(t)
    except ValueError:
        raise FalloFuente("respuesta no es JSON (%s)" % url[:90])


def estado_http(url):
    """Código HTTP de un link (para verificar que existe)."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA}, method="GET")
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return 0


def texto(s, maximo=None):
    """HTML a texto plano."""
    if not s:
        return ""
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", s)
    s = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</h\d>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = htmlmod.unescape(htmlmod.unescape(s))
    s = re.sub(r"[ \t\r\f\v ]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n", s).strip()
    if maximo and len(s) > maximo:
        s = s[:maximo].rsplit(" ", 1)[0] + " …"
    return s


def norm(s):
    """Minúsculas, sin acentos, sin puntuación ni texto entre paréntesis."""
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return s.strip()


# ---------- Fechas ----------
MESES = {
    "jan": 1, "january": 1, "ene": 1, "enero": 1, "janeiro": 1,
    "feb": 2, "february": 2, "febrero": 2, "fev": 2, "fevereiro": 2,
    "mar": 3, "march": 3, "marzo": 3, "marco": 3,
    "apr": 4, "april": 4, "abr": 4, "abril": 4,
    "may": 5, "mayo": 5, "mai": 5, "maio": 5,
    "jun": 6, "june": 6, "junio": 6, "junho": 6,
    "jul": 7, "july": 7, "julio": 7, "julho": 7,
    "aug": 8, "august": 8, "ago": 8, "agosto": 8,
    "sep": 9, "sept": 9, "september": 9, "septiembre": 9, "set": 9, "setembro": 9,
    "oct": 10, "october": 10, "octubre": 10, "out": 10, "outubro": 10,
    "nov": 11, "november": 11, "noviembre": 11, "novembro": 11,
    "dec": 12, "december": 12, "dic": 12, "diciembre": 12, "dez": 12, "dezembro": 12,
}


def fecha_iso(valor, zona=None):
    """Convierte varios formatos a 'AAAA-MM-DD'. Regla del Radar: si trae hora en UTC
    distinta de medianoche, se convierte a la zona de la fuente (Chile por defecto)."""
    if valor in (None, ""):
        return None
    if isinstance(valor, (int, float)):  # milisegundos (Lever)
        return datetime.fromtimestamp(valor / 1000, CHILE).date().isoformat()
    v = str(valor).strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::(\d{2}))?(?:\.\d+)?\s*(Z|[+-]\d{2}:?\d{2})?)?", v)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if m.group(4) and m.group(7) in ("Z", "+00:00", "+0000"):
            hh, mm = int(m.group(4)), int(m.group(5))
            if hh or mm:
                dt = datetime(y, mo, d, hh, mm, tzinfo=timezone.utc).astimezone(zona or CHILE)
                return dt.date().isoformat()
        return "%04d-%02d-%02d" % (y, mo, d)
    # RFC 822: "Thu, 26 Nov 2026 10:49:17 EST"
    m = re.match(r"^(?:\w{3},\s*)?(\d{1,2})\s+([A-Za-z]{3,})\.?\s+(\d{4})", v)
    if m and m.group(2).lower()[:3] in MESES:
        return "%s-%02d-%02d" % (m.group(3), MESES[m.group(2).lower()[:3]], int(m.group(1)))
    # "Wed Nov 25 00:00:00 UTC 2026"
    m = re.match(r"^\w{3}\s+([A-Za-z]{3})\s+(\d{1,2})\s+[\d:]+\s+\w+\s+(\d{4})", v)
    if m and m.group(1).lower() in MESES:
        return "%s-%02d-%02d" % (m.group(3), MESES[m.group(1).lower()], int(m.group(2)))
    return fecha_texto(v)


def cierre_iso(valor):
    """Último día para postular, cuando la fuente da la hora exacta del cierre en UTC (Oracle, Dayforce).
    Muchos avisos cierran a las 23:59 de Nueva York o de Centroamérica, que en Chile ya es la madrugada
    siguiente: si cierra entre las 00:00 y las 05:59 de Chile, el último día es el anterior (23/12/2026)."""
    m = re.match(r"^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})(?::\d{2})?(?:\.\d+)?\s*(?:Z|\+00:?00)$", str(valor or "").strip())
    if not m:
        return fecha_iso(valor)
    dt = datetime.strptime(" ".join(m.groups()), "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc).astimezone(CHILE)
    return (dt.date() - timedelta(days=1 if dt.hour < 6 else 0)).isoformat()


def fecha_texto(s, formato_num="DMY"):
    """Busca una fecha escrita en un texto: '5 de diciembre de 2026', 'December 5, 2026',
    '05/12/2026' (DMY o MDY según formato_num)."""
    if not s:
        return None
    t = norm(s)
    m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th|ro|o)? (?:de |of )?([a-z]{3,10})\.? (?:de |del )?(\d{4})\b", t)
    if m and m.group(2) in MESES:
        return _ok(int(m.group(3)), MESES[m.group(2)], int(m.group(1)))
    m = re.search(r"\b([a-z]{3,10})\.? (\d{1,2})(?:st|nd|rd|th)? (\d{4})\b", t)
    if m and m.group(1) in MESES:
        return _ok(int(m.group(3)), MESES[m.group(1)], int(m.group(2)))
    m = re.search(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\b", s)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return _ok(y, b, a) if formato_num == "DMY" else _ok(y, a, b)
    m = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", s)
    if m:
        return _ok(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return None


def fecha_sin_anio(s, hasta=70):
    """Primera fecha del texto cuando no dice el año ("a más tardar el día 17 de enero"): la próxima vez que llega ese día, o la
    última si faltan más de 120 días (un aviso viejo, no uno que cierra en medio año). Tiene que empezar en los primeros `hasta` caracteres.
    None si no hay fecha o si la primera sí trae año (esa la lee fecha_texto)."""
    t = norm(s)
    hallados = []
    for patron, dia, mes in ((r"\b(\d{1,2})(?:st|nd|rd|th|ro|o)? (?:de |of )?([a-z]{3,10})\b(?! (?:de |del )?\d{4}\b)", 1, 2),
                             (r"\b([a-z]{3,10}) (\d{1,2})(?:st|nd|rd|th)?\b(?! \d{4}\b)", 2, 1)):
        for m in re.finditer(patron, t):
            if m.group(mes) in MESES:
                hallados.append((m.start(), MESES[m.group(mes)], int(m.group(dia))))
                break
    if not hallados:
        return None
    pos, mes, dia = min(hallados)
    if pos > hasta:
        return None
    con_anio = re.search(r"\b(?:\d{1,2}(?:st|nd|rd|th|ro|o)? (?:de |of )?[a-z]{3,10}|[a-z]{3,10} \d{1,2}(?:st|nd|rd|th)?) (?:de |del )?\d{4}\b", t)
    if con_anio and con_anio.start() < pos:
        return None
    opciones = [f for f in (_ok(hoy().year + n, mes, dia) for n in (-1, 0, 1)) if f and (date.fromisoformat(f) - hoy()).days <= 120]
    return max(opciones) if opciones else None


def _ok(y, mo, d):
    try:
        return date(y, mo, d).isoformat()
    except ValueError:
        return None


def dias_desde(iso):
    if not iso:
        return None
    return (hoy() - date.fromisoformat(iso)).days


def workday_fecha(posted_on):
    """'Posted Today' / 'Posted Yesterday' / 'Posted 5 Days Ago' / 'Posted 30+ Days Ago'."""
    if not posted_on:
        return None
    p = posted_on.lower()
    if "today" in p:
        return hoy().isoformat()
    if "yesterday" in p:
        return (hoy() - timedelta(days=1)).isoformat()
    if "30+" in p:
        return (hoy() - timedelta(days=31)).isoformat()
    m = re.search(r"(\d+)\s+days?", p)
    if m:
        return (hoy() - timedelta(days=int(m.group(1)))).isoformat()
    return fecha_iso(posted_on)


# ---------- Países ----------
# Nombre en Notion -> (código ISO, subregión)
PAISES = {
    "Argentina": ("AR", "Sudamérica"), "Bolivia": ("BO", "Sudamérica"), "Brasil": ("BR", "Sudamérica"),
    "Chile": ("CL", "Sudamérica"), "Colombia": ("CO", "Sudamérica"), "Ecuador": ("EC", "Sudamérica"),
    "Guyana": ("GY", "Sudamérica"), "Paraguay": ("PY", "Sudamérica"), "Perú": ("PE", "Sudamérica"),
    "Suriname": ("SR", "Sudamérica"), "Uruguay": ("UY", "Sudamérica"), "Venezuela": ("VE", "Sudamérica"),
    "Belice": ("BZ", "Centroamérica"), "Costa Rica": ("CR", "Centroamérica"), "El Salvador": ("SV", "Centroamérica"),
    "Guatemala": ("GT", "Centroamérica"), "Honduras": ("HN", "Centroamérica"), "Nicaragua": ("NI", "Centroamérica"),
    "Panamá": ("PA", "Centroamérica"), "México": ("MX", "México"),
    "Cuba": ("CU", "Caribe"), "República Dominicana": ("DO", "Caribe"), "Haití": ("HT", "Caribe"),
    "Jamaica": ("JM", "Caribe"), "Trinidad y Tobago": ("TT", "Caribe"), "Barbados": ("BB", "Caribe"),
    "Bahamas": ("BS", "Caribe"), "Santa Lucía": ("LC", "Caribe"), "San Vicente y las Granadinas": ("VC", "Caribe"),
    "Granada": ("GD", "Caribe"), "Antigua y Barbuda": ("AG", "Caribe"), "Dominica": ("DM", "Caribe"),
    "San Cristóbal y Nieves": ("KN", "Caribe"), "Puerto Rico": ("PR", "Caribe"), "Curaçao": ("CW", "Caribe"),
}
ISO_A_PAIS = {v[0]: k for k, v in PAISES.items()}

# Palabras (normalizadas) que indican cada país: nombres en ES/EN/PT, capitales y ciudades frecuentes.
_ALIAS = {
    "Argentina": ["argentina", "buenos aires"],
    "Bolivia": ["bolivia", "la paz", "santa cruz de la sierra", "cochabamba"],
    "Brasil": ["brasil", "brazil", "sao paulo", "rio de janeiro", "brasilia", "belem", "manaus", "recife", "salvador bahia", "pantanal"],
    "Chile": ["chile", "santiago de chile", "santiago", "valparaiso", "concepcion chile", "temuco", "antofagasta", "valdivia"],
    "Colombia": ["colombia", "bogota", "medellin", "cali colombia", "barranquilla", "cartagena", "popayan", "antioquia"],
    "Ecuador": ["ecuador", "quito", "guayaquil"],
    "Guyana": ["guyana", "georgetown"],
    "Paraguay": ["paraguay", "asuncion"],
    "Perú": ["peru", "lima", "cusco", "cuzco", "arequipa", "puno", "piura", "junin", "madre de dios"],
    "Suriname": ["suriname", "surinam", "paramaribo"],
    "Uruguay": ["uruguay", "montevideo"],
    "Venezuela": ["venezuela", "caracas", "maracaibo"],
    "Belice": ["belize", "belice", "belmopan"],
    "Costa Rica": ["costa rica", "san jose"],
    "El Salvador": ["el salvador", "san salvador"],
    "Guatemala": ["guatemala"],
    "Honduras": ["honduras", "tegucigalpa", "san pedro sula"],
    "Nicaragua": ["nicaragua", "managua"],
    "Panamá": ["panama"],
    "México": ["mexico", "cdmx", "ciudad de mexico", "guadalajara", "monterrey", "oaxaca", "chiapas", "yucatan", "merida mexico"],
    "Cuba": ["cuba", "havana", "la habana"],
    "República Dominicana": ["dominican republic", "republica dominicana", "santo domingo"],
    "Haití": ["haiti", "port au prince"],
    "Jamaica": ["jamaica", "kingston"],
    "Trinidad y Tobago": ["trinidad", "tobago", "port of spain"],
    "Barbados": ["barbados", "bridgetown"],
    "Bahamas": ["bahamas", "nassau"],
    "Santa Lucía": ["saint lucia", "st lucia", "santa lucia"],
    "San Vicente y las Granadinas": ["saint vincent", "st vincent"],
    "Granada": ["grenada"],
    "Antigua y Barbuda": ["antigua"],
    "Dominica": ["dominica"],
    "San Cristóbal y Nieves": ["saint kitts", "st kitts", "nevis"],
    "Puerto Rico": ["puerto rico", "san juan pr"],
    "Curaçao": ["curacao", "willemstad"],
}
_REGION_TXT = ["latin america", "latam", "america latina", "latinoamerica", "lac region", "caribbean", "caribe",
               "central america", "centroamerica", "south america", "sudamerica", "americas", "mesoamerica", "amazon", "amazonia"]
_REMOTO_TXT = ["remote", "remoto", "remota", "home based", "homebased", "anywhere", "worldwide", "telework", "teletrabajo"]


def paises_en(texto_libre):
    """Países LATAM mencionados en un texto (nombres de Notion), en orden de aparición."""
    t = " " + norm(texto_libre) + " "
    hallados = []
    for pais, alias in _ALIAS.items():
        for a in alias:
            i = t.find(" " + a + " ")
            if i >= 0:
                hallados.append((i, pais))
                break
    # "dominica" aparece dentro de "dominican republic"
    nombres = [p for _, p in sorted(hallados)]
    if "República Dominicana" in nombres and "Dominica" in nombres and " dominica " not in t.replace("dominican republic", ""):
        nombres.remove("Dominica")
    if "Guatemala" in nombres and "Panamá" in nombres and "panama city" in t and "guatemala" not in t:
        pass
    return list(dict.fromkeys(nombres))


def menciona_region(texto_libre):
    t = " " + norm(texto_libre) + " "
    return any(" " + r + " " in t for r in _REGION_TXT)


def _sin_parentesis(s):
    """norm() borra lo que va entre paréntesis, y ahí suele decir "(Remote)" o desde dónde se postula."""
    return re.sub(r"[()\[\]]", " ", s or "")


def es_remoto(texto_libre):
    t = " " + norm(_sin_parentesis(texto_libre)) + " "
    return any(" " + r + " " in t for r in _REMOTO_TXT)


# Desde dónde se puede postular a una remota que en la lista figura en otro país (Lily, 29/12/2026).
# Solo cuentan frases sobre quién postula o dónde se trabaja: "tenemos oficinas en América Latina" no alcanza.
_QUIEN_POSTULA = re.compile(
    r"(?i)\b(?:remote(?:ly)?|remot[oa]|home.?based|telework|teletrabajo|candidat[eo]s|applicants?|postulantes?|eligible|"
    r"based (?:in|anywhere)|located (?:in|anywhere)|reside\w*|work(?:ing)? from|trabaj\w+ desde|postul\w+ desde|location|ubicaci[oó]n)\b")
_CUALQUIER_LUGAR = re.compile(
    r"(?i)\b(?:(?:fully |100% )?remote (?:and|&) global|global(?:ly)?(?: and|,)? (?:fully )?remote|remote[ (,:-]+(?:global|worldwide|anywhere)|"
    r"(?:from|based|located|reside|live|work) anywhere|anywhere in the world|any (?:country|location)|worldwide|"
    r"desde cualquier (?:lugar|pa[ií]s)|cualquier parte del mundo)\b"
    r"(?! (?:in|within|across|en|dentro de) (?!the world|the globe|el mundo))")


def acepta_latam(descripcion):
    """Frase del aviso que deja postular desde LATAM, las Américas o cualquier lugar; None si no hay."""
    for frase in re.split(r"(?<=[.!?;])\s+|\n+", _sin_parentesis(descripcion)):
        if not _QUIEN_POSTULA.search(frase) or re.search(r"(?i)\b(?:offices?|oficinas?) (?:in|en)\b", frase):
            continue
        if _CUALQUIER_LUGAR.search(frase) or (es_remoto(frase) or re.search(r"(?i)candidat[eo]s|applicant|postulante|eligible|location:", frase)) and (
                menciona_region(frase) or paises_en(frase)):
            return " ".join(frase.split())[:300]
    return None


def region_de(paises):
    if not paises:
        return None
    subs = {PAISES[p][1] for p in paises if p in PAISES}
    if len(subs) == 1:
        return subs.pop()
    return "LATAM"


_MODALIDAD = re.compile(
    r"(?i)\b(?:home.?based|work(?:ing)? (?:from home|remotely)|tele(?:work\w*|commut\w*|trabaj\w*)|teletrabalho|on.?site\b|in.?person\b|"
    r"hybrid\w*|h[íi]brid[oa]s?|remot(?:e|o|a|amente|ely)?\b|presencial\w*|a distancia|(?:desde|en) (?:su|el) lugar de residencia|office.?based|in.?office)")
_NO_ES_MODALIDAD = re.compile(
    r"(?i)(?:remote(?:ly)?[- ](?:sens\w*|areas?|communit\w*|locations?|villages?|regions?|rural|sites?|field|control\w*|monitoring)|"
    r"(?:percepci[oó]n|teledetecci[oó]n|zonas?|[áa]reas?|comunidades|lugares|regiones|sensores|sensoriamento|sensor) (?:m[áa]s )?remot\w+|"
    r"hybrid (?:seeds?|varieties|maize|corn|rice|vehicles?|energy|warfare)|(?:ma[íi]z|semillas?|variedades) h[íi]brid\w+)")


def pistas_modalidad(*textos):
    """Frases del aviso completo que hablan de la modalidad (hasta 5, sin repetir). No decide: solo muestra."""
    out = []
    for t in textos:
        t = re.sub(r"\s+", " ", t or "")
        fuera = [m.span() for m in _NO_ES_MODALIDAD.finditer(t)]
        fin = -1
        for m in _MODALIDAD.finditer(t):
            if m.start() < fin or any(a <= m.start() < b or a < m.end() <= b for a, b in fuera):
                continue
            fin = m.end() + 100
            frase = t[max(0, m.start() - 80):fin].strip()
            if frase not in out:
                out.append(frase)
            if len(out) >= 5:
                return out
    return out


# Modalidad: una sola regla para el Radar, la Bandeja y las vacantes a mano (ver INSTRUCCIONES-CLAUDE.md, "Modalidad").
_HIBRIDO = re.compile(r"(?i)hybrid|h[íi]brid")
_PRESENCIAL = re.compile(r"(?i)on.?site|in.?person|presencial|office.?based|in.?office")
_NIEGA = re.compile(r"(?i)\b(?:not|no|non|sin|não|nem|cannot be|is not|isn't)\W+(?:\w+\W+)?$")
_AMBAS = re.compile(r"(?i)office or remote|remote or (?:in.)?office|oficina o (?:de forma )?remot|remot\w* o (?:en )?(?:la )?oficina")
# El aviso dice en una línea dónde se trabaja: manda sobre lo demás.
_LUGAR_EN_CASA = re.compile(r"(?i)(?:work location|lugar de trabajo|location|ubicaci[oó]n|modalidad)\s*[:\-]?\s*(?:el trabajo se realizar[áa] en el\s+)?"
                            r"(?:home.?based|remote|remoto|teletrabajo|lugar de residencia)")
# No hablan de la modalidad del cargo: beneficios de la ONU y reuniones.
_NO_ES_DEL_CARGO = re.compile(r"(?i)flexible work|compressed work|staggered working|horario flexible|"
                              r"(?:reuni[oó]n\w*|meetings?|talleres|workshops?|eventos)\W+(?:\w+\W+){0,3}$")
_MIXTO = re.compile(r"(?i)remot\w* y presencial|presencial\w* y remot|presencial\w* (?:y/?o|e/?ou) (?:virtual|remot)|(?:virtual|remot)\w* (?:y/?o|e/?ou) presencial")
# El aviso nombra el lugar donde se trabaja (vale también para consultorías).
_LUGAR_FIJO = re.compile(r"(?i)(?:ciudad de destino|lugar de destino|duty station|location of assignment|local de trabalho|"
                         r"work location|tiene como base|(?:position|role|puesto|cargo) (?:is|will be|estar[áa]|ser[áa]) based in|based in|con sede en|basad[oa] en)\s*[:\-]?\s*(?!home|remot|casa)\w")
_CONSULTORIA = re.compile(r"(?i)\bconsult|\bTdR\b|t[ée]rminos de referencia|terms of reference|individual contractor|\bIC\b|"
                          r"\bSSA\b|pessoa f[íi]sica|\bservicios? de\b|request for proposals|\bRFP\b|licitaci")


def _tipos_en(texto):
    """Qué modalidades nombra el texto: 'Remoto', 'Híbrido' o 'Presencial'. "No remoto" cuenta como presencial."""
    t = re.sub(r"\s+", " ", texto or "")
    fuera = [m.span() for m in _NO_ES_MODALIDAD.finditer(t)]
    tipos = {"Remoto", "Presencial"} if _AMBAS.search(t) else set()
    for m in _MODALIDAD.finditer(t):
        if any(a <= m.start() < b for a, b in fuera) or _NO_ES_DEL_CARGO.search(t[max(0, m.start() - 200):m.start()]):
            continue
        palabra = m.group(0)
        if _HIBRIDO.match(palabra):
            tipos.add("Híbrido")
        elif _PRESENCIAL.match(palabra):
            tipos.add("Presencial")
        elif _NIEGA.search(t[max(0, m.start() - 25):m.start()]):
            tipos.add("Presencial")  # "not remote", "no es remoto", "sin teletrabajo"
        else:
            tipos.add("Remoto")
    return tipos


def modalidad_sugerida(titulo, ubicacion, descripcion, remoto=False, paises=None):
    """(modalidad o None, razón). En orden: lo que marca el portal, lo que dice el aviso, y el lugar de trabajo.
    "Remoto" sin más: si no tiene país, Claude decide la Región (LATAM, Américas o Global) con la tabla de elegibilidad."""
    ubic = ubicacion or ""
    if remoto or re.search(r"\((?:remote|fully remote)\)", ubic, re.I):
        return "Remoto", "el portal la marca como remota"
    if re.search(r"\(hybrid\)", ubic, re.I):
        return "Híbrido", "el portal la marca como híbrida"
    if re.search(r"\(on.?site\)", ubic, re.I):
        return "Presencial", "el portal la marca como presencial"
    texto = " ".join(filter(None, [titulo, ubic, descripcion]))
    if _LUGAR_EN_CASA.search(texto):
        return "Remoto", "el aviso dice que se trabaja desde casa"
    if _MIXTO.search(texto):
        return "Híbrido", "el aviso dice remoto y presencial"
    tipos = _tipos_en(texto)
    if "Híbrido" in tipos:
        return "Híbrido", "el aviso dice híbrido"
    if len(tipos) == 1:
        t = tipos.pop()
        return t, "el aviso dice " + t.lower()
    if tipos:
        return None, "el aviso habla de remoto y de presencial: leerlo"
    if _LUGAR_FIJO.search(texto):
        return "Presencial", "el aviso dice en qué lugar se trabaja y no habla de remoto"
    if _CONSULTORIA.search(titulo or ""):
        return None, "consultoría y el aviso no dice dónde se trabaja: decidir por los entregables"
    if paises:
        return "Presencial", "tiene lugar de trabajo y el aviso no habla de remoto"
    return None, "el aviso no dice la modalidad ni el lugar"
