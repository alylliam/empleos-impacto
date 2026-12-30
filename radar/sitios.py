"""Lectores de sitios propios (HTML, sitemaps y APIs particulares)."""
import html as htmlmod
import json
import re
import threading
import time
import urllib.parse
from datetime import timedelta
import xml.etree.ElementTree as ET

from util import (DIAS_MAX, LARGO, FalloFuente, bajar, bajar_json, dias_desde, fecha_iso, fecha_texto, texto, paises_en, menciona_region, hoy)
from plataformas import _json, _sesion, aviso_idealist, cierre_claro, cierre_en_texto

try:
    from zoneinfo import ZoneInfo
    NY = ZoneInfo("America/New_York")
except Exception:  # pragma: no cover
    NY = None


def _anclas(html_txt):
    """(href, texto) de cada <a>."""
    for m in re.finditer(r'<a\b[^>]*?href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', html_txt, re.S | re.I):
        yield htmlmod.unescape(m.group(1)), texto(m.group(2)), m.start()


def _jsonld(html_txt):
    for m in re.finditer(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html_txt, re.S | re.I):
        try:
            d = json.loads(m.group(1).strip())
        except ValueError:
            continue
        for x in (d if isinstance(d, list) else [d]):
            if isinstance(x, dict) and x.get("@type") == "JobPosting":
                return x
            if isinstance(x, dict) and "@graph" in x:
                for y in x["@graph"]:
                    if isinstance(y, dict) and y.get("@type") == "JobPosting":
                        return y
    return {}


# ---------- Sistema ONU ----------

def onu():
    out, pagina, total = [], 0, 1
    while pagina * 100 < total and pagina < 10:
        d = bajar_json("https://careers.un.org/api/public/opening/jo/list/filteredV2/en", metodo="POST",
                       datos={"filterConfig": {"keyword": ""},
                              "pagination": {"page": pagina, "itemPerPage": 100, "sortBy": "startDate", "sortDirection": -1}})
        data = d.get("data") or {}
        total = int(data.get("count") or 0)
        for j in data.get("list", []):
            ds = j.get("dutyStation") or []
            ciudades = ", ".join((x or {}).get("description", "") for x in ds)
            dept = (j.get("dept") or {}).get("name", "")
            out.append({
                "id": str(j["jobId"]), "titulo": j.get("postingTitle") or j.get("jobTitle"),
                "url": "https://careers.un.org/jobSearchDescription/%s?language=en" % j["jobId"],
                "ubicacion": ciudades, "empresa": dept or None,
                "publicado": fecha_iso(j.get("startDate"), NY), "cierre": fecha_iso(j.get("endDate"), NY),
                "descripcion": texto(j.get("jobDescription"), LARGO),
                "extra": "%s · %s" % ((j.get("jc") or {}).get("name", ""), j.get("jobLevel", "")),
            })
        pagina += 1
    return out


def unicef():
    out, vistos = [], set()
    for p in (1, 2, 3):
        t = bajar("https://jobs.unicef.org/jobs/search?query=LACR&page=%d" % p)
        if not t.strip():  # UNICEF frenó la consulta (HTTP 202 vacío)
            if p == 1:
                raise FalloFuente("UNICEF respondió vacío (freno para robots)")
            break  # se quedan las de las páginas anteriores
        anclas = [(h, x, pos) for h, x, pos in _anclas(t)
                  if "/jobs/" in h and "search" not in h and "lacr" in h.lower()]
        for i, (href, txt, pos) in enumerate(anclas):
            url = href if href.startswith("http") else "https://jobs.unicef.org" + href
            if url in vistos:
                continue
            vistos.add(url)
            # La lista trae "Closing at: 5 Jan 2027" en el bloque de cada vacante (hasta el link de la siguiente).
            fin = next((q for h, _, q in anclas[i + 1:] if h != href), len(t))
            slug = url.rstrip("/").rsplit("/", 1)[-1]
            m = re.search(r"(00\d{6})", slug)
            aviso = {"id": m.group(1) if m else slug, "titulo": txt or slug.replace("-", " "), "url": url,
                     "ubicacion": slug.replace("-", " "), "publicado": None,
                     "cierre": cierre_en_texto(texto(t[pos:fin])), "descripcion": ""}
            aviso["detalle"] = _unicef_detalle(url)
            out.append(aviso)
    return out


_UNICEF_UNO_A_LA_VEZ = threading.Lock()


def _unicef_detalle(url):
    """UNICEF frena a los robots: si se le piden varias páginas seguidas responde vacío (HTTP 202)
    y la vacante quedaba sin fecha de cierre (20/12/2026). Se piden de a una, con pausa,
    y si llega vacía se espera y se intenta una vez más. La fecha sale del texto ("Closing at: 5 Jan 2027"):
    su validThrough es el vencimiento del aviso en el portal, no el cierre."""
    base = _detalle_jsonld(url, usar_cierre=False)

    def f(a):
        with _UNICEF_UNO_A_LA_VEZ:
            for espera in (2, 30):
                time.sleep(espera)
                base(a)
                if a.get("descripcion"):
                    return
    return f


def _detalle_jsonld(url, usar_cierre=True, sufijo=""):
    def f(a):
        t = bajar(url + sufijo)
        jp = _jsonld(t)
        if jp:
            a["publicado"] = fecha_iso(jp.get("datePosted")) or a.get("publicado")
            if usar_cierre and jp.get("validThrough"):
                a["cierre"] = fecha_iso(jp["validThrough"])
            if jp.get("title") and not a.get("titulo"):
                a["titulo"] = jp["title"]
            locs = jp.get("jobLocation") or []
            if isinstance(locs, dict):
                locs = [locs]
            partes = []
            for l in locs:
                ad = (l or {}).get("address") or {}
                if isinstance(ad, dict):
                    partes += [ad.get("addressLocality"), ad.get("addressRegion"), ad.get("addressCountry") if isinstance(ad.get("addressCountry"), str) else (ad.get("addressCountry") or {}).get("name")]
            if any(partes):
                a["ubicacion"] = (a.get("ubicacion", "") + " · " + ", ".join(filter(None, partes))).strip(" ·")
                a["lugar"] = a["ubicacion"]
            a["descripcion"] = texto(jp.get("description"), LARGO) or a.get("descripcion", "")
        else:
            a["descripcion"] = a.get("descripcion") or texto(t, LARGO)
        if not a.get("cierre"):
            a["cierre"] = cierre_en_texto(texto(t))
    return f


def sitemap_successfactors(dominio, formato_cierre):
    """BID y UNESCO: un <loc> por vacante; la ciudad va en la URL."""
    raw = bajar("https://%s/sitemap.xml" % dominio)
    out = []
    for m in re.finditer(r"<url>\s*<loc>([^<]+)</loc>(?:\s*<lastmod>([^<]+)</lastmod>)?", raw):
        loc = htmlmod.unescape(m.group(1)).strip()
        num = re.search(r"/(\d+)/?$", loc)
        if not num:
            continue
        slug = loc.split("/job/", 1)[-1].rsplit("/", 2)[0]
        from urllib.parse import unquote
        slug_txt = unquote(slug).replace("-", " ")
        aviso = {"id": num.group(1), "titulo": slug_txt, "url": loc, "ubicacion": slug_txt,
                 "publicado": fecha_iso(m.group(2)), "cierre": None, "descripcion": "", "fecha_aprox": True}
        aviso["detalle"] = _detalle_sf(loc, formato_cierre)
        out.append(aviso)
    return out


def _detalle_sf(url, formato_cierre):
    def f(a):
        t, final = bajar(url, con_url=True)
        # El BID tiene dos links por aviso: el del sitemap (número interno) redirige al oficial
        # ".../3816-en_US/". Se usa el oficial como ID y link para no cargar la misma vacante dos veces.
        n = re.search(r"jobs\.iadb\.org/.*/(\d+)-[a-z]{2}_[A-Z]{2}/?$", final)
        if n:
            a["clave_id"], a["url"] = n.group(1), final
        m = re.search(r'<title>([^<]+)</title>', t)
        if m:
            a["titulo"] = re.sub(r"\s*(Job Details|Detalles del puesto|Détails de l'offre)\s*$", "", htmlmod.unescape(m.group(1)).split("|")[0]).strip()
        m = re.search(r'Posted"\s+content="([^"]+)"', t) or re.search(r'datePosted"\s*:\s*"([^"]+)"', t)
        if m:
            a["publicado"] = fecha_iso(m.group(1))
            a.pop("fecha_aprox", None)
        txt = texto(t)
        m = re.search(r"(Posting End Date|Application deadline[^:]*|Closing date|Fecha de cierre)\s*:?\s*([^\n]{6,40})", txt, re.I)
        if m:
            a["cierre"] = fecha_texto(m.group(2), formato_cierre)
        else:
            # Plan International y CICR la escriben dentro del aviso: "Fecha límite para postulación: Domingo 20 de...",
            # "FECHA LÍMITE DE APLICACIÓN 24 DE DICIEMBRE". A veces con el día partido ("2 2 de diciembre" = 22).
            m = re.search(r"Fecha l[ií]mite[^:\n]{0,30}?:?\s*((?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo)?[\s,]*\d[^\n]{4,38})", txt, re.I)
            if m:
                a["cierre"] = fecha_texto(re.sub(r"^(\D*)(\d) (\d)\b", r"\1\2\3", m.group(1)), formato_cierre)
        m = re.search(r"(Duty Station|City|Location|Lugar de destino)\s*:\s*([^\n]{2,60})", txt)
        if m:
            a["ubicacion"] = m.group(2) + " · " + a["ubicacion"]
        # El aviso parte después de los textos de cookies y del menú (primera marca que aparezca).
        i = next((x for x in (txt.find(k) for k in ("We improve lives", "About this position", "OVERVIEW", "Job Description")) if x > 0), 0)
        a["descripcion"] = txt[i:i + LARGO]
    return f


def oxfam_lac():
    d = bajar_json("https://lac.oxfam.org/wp-json/wp/v2/pages?slug=empleos")
    if not d:
        raise FalloFuente("página empleos vacía")
    html_c = (d[0].get("content") or {}).get("rendered", "")
    contenido = texto(html_c)
    out, vistos = [], set()
    for href, txt, pos in _anclas(html_c):
        if "oxfamintermon.org/jobs/" not in href or href in vistos or "base-de-talento" in href:
            continue
        vistos.add(href)
        bloque_html = html_c[max(0, pos - 6000):pos]
        cabs = re.findall(r"<h[1-6][^>]*>(.*?)</h[1-6]>", bloque_html, re.S)
        if not cabs:
            cabs = re.findall(r"<strong>(.*?)</strong>", bloque_html, re.S)[:1]
        genericos = ("objetivo", "requisito", "funcion", "perfil", "responsab", "como postular", "condicion", "ofrecemos", "sobre")
        cabs = [c for c in cabs if not texto(c).lower().startswith(genericos)] or cabs
        titulo = texto(cabs[-1]) if cabs else ""
        if not titulo or titulo.lower().startswith(genericos):
            titulo = href.rstrip("/").rsplit("/", 1)[-1].replace("-", " ").capitalize()
        corte = bloque_html.rfind(cabs[-1]) if cabs else 0
        antes = texto(bloque_html[corte:])
        out.append({"id": href.rstrip("/").rsplit("/", 1)[-1], "titulo": titulo,
                    "url": href, "ubicacion": antes[-800:], "publicado": fecha_iso(d[0].get("modified")),
                    "cierre": cierre_en_texto(antes), "descripcion": antes[-2500:], "fecha_aprox": True})
    if not out and "no hay procesos" not in contenido.lower():
        out.append({"id": "revisar", "titulo": "(Oxfam: la página cambió, revisar)", "url": "https://lac.oxfam.org/empleos/",
                    "ubicacion": "", "publicado": None, "cierre": None, "descripcion": contenido[:1500], "alerta": True})
    return out


def kiwa():
    out, pagina = [], 1
    while pagina < 20:
        d = bajar_json("https://careers.kiwa.com/api/careersList", metodo="POST", datos={
            "searchRootId": "adb33c5e-0d07-463b-8f26-4be027e99504", "language": "es", "pageNumber": pagina,
            "perPage": 50, "searchQuery": "", "filters": []})
        lista = d.get("results") or d.get("items") or d.get("data") or (d if isinstance(d, list) else [])
        if isinstance(lista, dict):
            lista = lista.get("items") or lista.get("results") or []
        if not lista:
            break
        for j in lista:
            link = j.get("link") or j.get("url") or ""
            if link and not link.startswith("http"):
                link = "https://careers.kiwa.com" + link
            out.append({
                "id": (link.rstrip("/").rsplit("/", 1)[-1] or str(j.get("id"))), "titulo": j.get("title") or j.get("name"),
                "url": link, "ubicacion": ", ".join(filter(None, [str(j.get(k) or "") for k in ("city", "location", "country", "countryName")])),
                "publicado": fecha_iso(j.get("publicationDate") or j.get("date") or j.get("publishedDate")),
                "cierre": fecha_iso(j.get("endDate") or j.get("closingDate")), "descripcion": texto(j.get("jobSummary") or j.get("intro") or j.get("description"), 1500), "extra": j.get("jobType"),
            })
        pagina += 1
        if len(lista) < 50:
            break
    return out


def iica():
    d = bajar_json("https://iica.int/wp-json/wp/v2/job_opportunity?per_page=50")
    out = []
    for j in d:
        cont = texto((j.get("content") or {}).get("rendered"), LARGO)
        url = j.get("link")
        aviso = {"id": str(j["id"]), "titulo": texto((j.get("title") or {}).get("rendered")), "url": url,
                 "ubicacion": cont[:500], "publicado": fecha_iso(j.get("date")),
                 "cierre": cierre_en_texto(cont[:3000]), "descripcion": cont[:LARGO]}
        if len(cont) < 200:
            aviso["detalle"] = _iica_pdf(j["id"])
        out.append(aviso)
    return out


def _iica_pdf(id_):
    def f(a):
        m = bajar_json("https://iica.int/wp-json/wp/v2/media?parent=%s" % id_)
        pdfs = [x for x in m if (x.get("mime_type") or "").endswith("pdf")]
        if pdfs:
            pdfs.sort(key=lambda x: x.get("date") or "")
            a["url"] = pdfs[-1].get("source_url")
            a["nota_radar"] = "Link = PDF del aviso (la página no tiene texto)."
        else:
            a["alerta"] = "IICA sin aviso (sin texto ni PDF)"
    return f


def zoho(url_lista):
    t = bajar(url_lista)
    m = re.search(r'<input[^>]*value="([^"]*)"[^>]*id="jobs"', t) or re.search(r'id="jobs"[^>]*value="([^"]*)"', t)
    if not m:
        raise FalloFuente("no aparece el JSON de avisos (posible cambio de diseño)")
    datos = json.loads(htmlmod.unescape(m.group(1)))
    out = []
    for j in datos:
        if j.get("Publish") is False or j.get("Is_Locked"):
            continue
        desc = texto(j.get("Job_Description"), LARGO)
        out.append({
            "id": str(j["id"]), "titulo": j.get("Posting_Title"), "url": "%s/%s" % (url_lista, j["id"]),
            "ubicacion": ", ".join(filter(None, [j.get("City"), j.get("State"), j.get("Country")])) + (" (remote)" if j.get("Remote_Job") else ""),
            "remoto": bool(j.get("Remote_Job")),  # sin esto se perdían los remotos sin país
            "publicado": fecha_iso(j.get("Date_Opened")), "cierre": cierre_en_texto(desc[:3000]) or fecha_iso(j.get("Target_Date")),
            "descripcion": desc[:LARGO], "extra": j.get("Job_Type") or "",
        })
        if not desc:  # algunos portales (Fundación Capital) dejan el texto y la fecha solo en la página del aviso
            out[-1]["detalle"] = _zoho_detalle
    return out


def _zoho_detalle(a):
    m = re.search(r"var jobs = JSON\.parse\('(.*?)'\);", bajar(a["url"]), re.S)
    if not m:
        raise FalloFuente("Zoho: no aparece el texto del aviso")
    # El JSON viene escrito como texto de JavaScript (\x22 por comilla, \- por guion)
    crudo = re.sub(r"\\(x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|.)", lambda c: chr(int(c.group(1)[1:], 16)) if len(c.group(1)) > 1 else c.group(1), m.group(1), flags=re.S)
    j = json.loads(crudo)[0]
    a["descripcion"] = texto(j.get("Job_Description"), LARGO)
    a["publicado"] = fecha_iso(j.get("Date_Opened"))
    a["cierre"] = cierre_en_texto(a["descripcion"][:3000]) or fecha_iso(j.get("Target_Date"))


def ipa():
    out, vistos = [], set()
    for p in range(0, 8):
        t = bajar("https://poverty-action.org/current-opportunities?page=%d" % p)
        nuevos, pais = 0, ""
        for m in re.finditer(r'<h3>([^<]+)</h3>|<a href="(/[^"]+)" class="link-stnd">(.*?)</a>', t, re.S):
            if m.group(1):
                pais = texto(m.group(1))
                continue
            href, txt = m.group(2), texto(m.group(3))
            url = "https://poverty-action.org" + href
            if url in vistos:
                continue
            vistos.add(url)
            nuevos += 1
            aviso = {"id": href.strip("/"), "titulo": txt, "url": url, "ubicacion": pais,
                     "publicado": None, "cierre": None, "descripcion": ""}
            aviso["detalle"] = _detalle_texto(url)
            out.append(aviso)
        if nuevos == 0:
            break
    return out


def _detalle_texto(url, formato="DMY"):
    def f(a):
        h = re.sub(r"(?is)<(nav|header|footer|aside)[^>]*>.*?</\1>", " ", bajar(url))
        t = texto(h)
        i = t.find(a.get("titulo") or "\x00")
        if i > 0:
            t = t[i:]
        a["cierre"] = a.get("cierre") or cierre_en_texto(t, formato)
        a["descripcion"] = t[:LARGO]
    return f


def jpal():
    out, vistos = [], set()
    for p in range(0, 10):
        t = bajar("https://www.povertyactionlab.org/careers?page=%d" % p)
        filas = t.split('class="views-row"')[1:]
        nuevos = 0
        for f in filas:
            m = re.search(r'href="(/careers/[^"]+)"[^>]*>(.*?)</a>', f, re.S)
            if not m or m.group(1) in vistos:
                continue
            vistos.add(m.group(1))
            nuevos += 1
            paises = re.findall(r"<li>([^<]+)</li>", f.split("job-teaser-country", 1)[-1][:600]) if "job-teaser-country" in f else []
            slug = m.group(1).rsplit("/", 1)[-1]
            n = re.search(r"-job-(\d+)$", slug)
            url = "https://www.povertyactionlab.org" + m.group(1)
            aviso = {"id": n.group(1) if n else slug, "titulo": texto(m.group(2)), "url": url,
                     "ubicacion": ", ".join(texto(x) for x in paises), "publicado": None, "cierre": None,
                     "descripcion": "", "sin_fechas": True}
            aviso["detalle"] = _detalle_texto(url)
            out.append(aviso)
        if nuevos == 0:
            break
    return out


def workable(cuenta):
    d = bajar_json("https://apply.workable.com/api/v1/widget/accounts/%s" % cuenta)
    out = []
    for j in d.get("jobs", []):
        locs = ", ".join(filter(None, [(l.get("city") or "") + " " + (l.get("country") or "") for l in j.get("locations") or []]))
        out.append({"id": j.get("shortcode"), "titulo": j.get("title"), "url": j.get("url"),
                    "ubicacion": locs + (" (remote)" if j.get("telecommuting") else ""), "remoto": bool(j.get("telecommuting")),
                    "publicado": fecha_iso(j.get("published_on") or j.get("created_at")), "cierre": None, "descripcion": ""})
    vistos = {}
    for a in out:
        if a.get("id") in vistos:  # mismo aviso en varias ciudades: se baja una vez
            a["cierre"], a["descripcion"] = vistos[a["id"]]
            continue
        _workable_detalle(cuenta, a)
        vistos[a.get("id")] = (a["cierre"], a["descripcion"])
    return out


def _workable_detalle(cuenta, a):
    """Workable no trae cierre en un campo: se baja el aviso y se busca la fecha en el texto
    (ej. HI "Fecha máxima de postulación: 03 de enero de 2027"). Solo avisos de LATAM o remotos.
    Solo con frase clara (cierre_claro), para no tomar "contrato hasta el 30 de septiembre" como cierre."""
    if not a.get("id") or not (a.get("remoto") or paises_en((a.get("ubicacion") or "") + " " + (a.get("titulo") or ""))):
        return
    try:
        d = bajar_json("https://apply.workable.com/api/v2/accounts/%s/jobs/%s" % (cuenta, a["id"]))
    except Exception:
        return
    cuerpo = texto(" ".join(d.get(k) or "" for k in ("description", "requirements", "benefits")), 20000)
    a["cierre"] = a.get("cierre") or cierre_claro(cuerpo)
    if not a.get("descripcion"):
        a["descripcion"] = cuerpo[:LARGO]


def sig():
    t = bajar("https://sig-gis.com/careers/")
    partes = re.split(r'<h2 class="elementor-heading-title[^"]*">', t)[1:]
    out, vistos = [], set()
    for p in partes:
        titulo = texto(p.split("</h2>", 1)[0])
        cuerpo = texto(p.split("</h2>", 1)[-1], LARGO)
        if not titulo or titulo in vistos or titulo.endswith(":") or re.match(
                r"(?i)(applications?|responsibilit|key responsibilit|about the role|qualifications|requirements|who we are|benefits|how to apply)", titulo):
            continue
        if not re.search(r"(?i)we are (seeking|looking)|is seeking|this role|responsibilit|qualifications|google form", cuerpo[:2500]):
            continue
        vistos.add(titulo)
        links = [h for h, _, _ in _anclas(p.split("<h2", 1)[0]) if "sig-gis.com" in h and "careers" not in h]
        slug = re.sub(r"[^a-z0-9]+", "-", titulo.lower()).strip("-")
        out.append({"id": slug, "titulo": titulo, "url": links[0] if links else "https://sig-gis.com/careers/",
                    "sin_link_propio": not links, "ubicacion": cuerpo[:600], "publicado": None, "cierre": None,
                    "descripcion": cuerpo, "sin_fechas": True})
    return out


def cosecha():
    t = bajar("https://cosechapartners.com/careers/")
    out = []
    for m in re.finditer(r'href="(https://[^"]*supabase[^"]*\.pdf)"', t):
        pdf = m.group(1)
        antes = t[max(0, m.start() - 8000):m.start()]
        antes = antes[antes.rfind('class="card-title"'):] if 'class="card-title"' in antes else antes
        cab = re.findall(r'class="card-title"[^>]*>(.*?)</', antes, re.S)
        titulo = texto(cab[-1]) if cab else ""
        bloque = texto(antes[-1200:])
        nombre = pdf.rsplit("/", 1)[-1]
        if "talent" in (titulo + nombre).lower() and "pool" in (titulo + nombre).lower():
            continue
        out.append({"id": nombre.lower(), "titulo": titulo, "url": pdf, "ubicacion": bloque[-300:] + " " + nombre,
                    "publicado": None, "cierre": None, "descripcion": bloque, "sin_fechas": True})
    return out


def jobvite(cuenta):
    t = bajar("https://jobs.jobvite.com/%s/jobs" % cuenta)
    out = []
    for m in re.finditer(r'<a href="(/%s/job/([A-Za-z0-9]+))"[^>]*>(.*?)</a>' % cuenta, t, re.S):
        nombre = re.search(r'jv-job-list-name">(.*?)</div>', m.group(3), re.S)
        lugar = re.search(r'jv-job-list-location">(.*?)</div>', m.group(3), re.S)
        url = "https://jobs.jobvite.com" + m.group(1)
        aviso = {"id": m.group(2), "titulo": texto(nombre.group(1) if nombre else m.group(3)), "url": url,
                 "ubicacion": texto(lugar.group(1)) if lugar else "", "publicado": None, "cierre": None, "descripcion": ""}
        aviso["detalle"] = _detalle_jsonld(url, usar_cierre=False)
        out.append(aviso)
    return out


def rare():
    t = bajar("https://rare.org/careers/")
    out, vistos = [], set()
    for tabla in re.findall(r"<table.*?</table>", t, re.S):
        cab = re.search(r"<th>(.*?)</th>", tabla, re.S)
        region = texto(cab.group(1)) if cab else ""
        for fila in re.findall(r"<tr>(.*?)</tr>", tabla, re.S):
            celdas = re.findall(r"<td>(.*?)</td>", fila, re.S)
            m = re.search(r'href="(https://careers-rare\.icims\.com/jobs/(\d+)/[^"?]+/job)', fila)
            if not m or m.group(2) in vistos:
                continue
            titulo = texto(celdas[0]) if celdas else ""
            if not titulo:
                continue
            vistos.add(m.group(2))
            url = m.group(1) + "?mode=view"
            aviso = {"id": m.group(2), "titulo": titulo, "url": url,
                     "ubicacion": (texto(celdas[1]) if len(celdas) > 1 else "") + " · " + region,
                     "publicado": None, "cierre": None, "descripcion": ""}
            aviso["detalle"] = _detalle_jsonld(url, usar_cierre=False, sufijo="&in_iframe=1")
            out.append(aviso)
    return out


def volcafe():
    t = bajar("https://www.volcafe.com/pages/careers")
    out = []
    for m in re.finditer(r'<li>\s*<a href="(https?://(?:www\.)?edfman\.com/jobs/[^"]+)"[^>]*>(.*?)</a>(.*?)</li>', t, re.S):
        partes = [x.strip() for x in texto(m.group(2)).split("|")]
        pub = re.search(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", m.group(3))
        publicado = None
        if pub:
            y = int(pub.group(3)); y = y + 2000 if y < 100 else y
            publicado = fecha_texto("%s/%s/%d" % (pub.group(1), pub.group(2), y), "DMY")
        slug = m.group(1).rstrip("/").rsplit("/", 1)[-1]
        out.append({"id": slug, "titulo": partes[0], "empresa": partes[1] if len(partes) > 1 else None,
                    "url": m.group(1), "ubicacion": " ".join(partes[2:]) or slug.replace("-", " "),
                    "publicado": publicado, "cierre": None, "descripcion": ""})
    return out


def control_union():
    t = bajar("https://chile.controlunion.com/vacantes-chile/")
    out = []
    for m in re.finditer(r'href="(https://chile\.controlunion\.com/vacancy/([^"/]+)/?)"[^>]*title="([^"]*)"', t):
        out.append({"id": m.group(2), "titulo": htmlmod.unescape(m.group(3)), "url": m.group(1), "ubicacion": "Chile",
                    "publicado": None, "cierre": None, "descripcion": ""})
    return out


def pegas():
    t = bajar("https://www.pegasconsentido.cl/ofertas-laborales")
    out = []
    for c in t.split('<li class="job-list__item')[1:]:
        m = re.search(r'href="(/ofertas-laborales/(\d+)-[^"]+)"', c)
        if not m:
            continue
        fecha = re.search(r'job-card__date"[^>]*datetime="([^"]+)"', c)
        tit = re.search(r'<h[23][^>]*>(.*?)</h[23]>', c, re.S)
        emp = re.search(r'job-card__(?:company|org|employer)[^"]*"[^>]*>(.*?)</', c, re.S)
        data_text = re.search(r'data-text="([^"]*)"', c)
        out.append({"id": m.group(2), "titulo": texto(tit.group(1)) if tit else "",
                    "empresa": texto(emp.group(1)) if emp else None,
                    "url": "https://www.pegasconsentido.cl" + m.group(1), "ubicacion": "Chile",
                    "publicado": fecha_iso(fecha.group(1)) if fecha else None, "cierre": None,
                    "descripcion": htmlmod.unescape(data_text.group(1))[:1500] if data_text else texto(c, 800)})
    return out


def ecocert():
    out = []
    for pais, cod in (("Chile", "es-CL"), ("Argentina", "es-AR"), ("Colombia", "es-CO"), ("México", "es-MX"), ("Perú", "es-PE")):
        t = bajar("https://www.ecocert.com/%s/carrera" % cod)
        for href, txt, _ in _anclas(t):
            if "/job-offer/" not in href:
                continue
            url = href if href.startswith("http") else "https://www.ecocert.com" + href
            out.append({"id": url.rstrip("/").rsplit("/", 1)[-1], "titulo": txt, "url": url, "ubicacion": pais,
                        "publicado": None, "cierre": None, "descripcion": "", "detalle": _detalle_texto(url)})
    return out


def ccsa():
    t = bajar("https://caribbeanaccelerator.org/get-involved/careers")
    if "currently no open vacancies" in t:
        return []
    if "Vacancies" not in t:
        raise FalloFuente("no aparece el bloque de vacantes (posible cambio de diseño)")
    zona = t.split("Vacancies", 1)[-1]
    return [{"id": "revisar", "titulo": "(CCSA publicó vacantes: revisar la página)", "url": "https://caribbeanaccelerator.org/get-involved/careers",
             "ubicacion": "Caribe", "publicado": None, "cierre": None, "descripcion": texto(zona, 2000), "alerta": True}]


def rss(url):
    raw = bajar(url)
    raiz = ET.fromstring(raw.encode("utf-8"))
    out = []
    for it in raiz.iter("item"):
        link = (it.findtext("link") or "").strip()
        desc = texto(it.findtext("{http://purl.org/rss/1.0/modules/content/}encoded") or it.findtext("description") or "", LARGO)
        out.append({"id": link.rstrip("/").rsplit("/", 1)[-1], "titulo": texto(it.findtext("title")), "url": link,
                    "ubicacion": desc[:500], "publicado": fecha_iso(it.findtext("pubDate")),
                    "cierre": cierre_en_texto(desc[:3000]), "descripcion": desc[:LARGO]})
    return out


def gaia():
    """Su RSS de vacantes trae el lugar aparte. La ID es el número de la entrada: el link cambia de forma."""
    raiz = ET.fromstring(bajar("https://www.no-burn.org/?feed=job_feed").encode("utf-8"))
    out = []
    for it in raiz.iter("item"):
        num = re.search(r"[?&]p=(\d+)", it.findtext("guid") or "")
        desc = texto(it.findtext("{http://purl.org/rss/1.0/modules/content/}encoded") or it.findtext("description"), LARGO)
        lugar = texto(it.findtext("{https://www.no-burn.org}location"))
        out.append({"id": num.group(1) if num else None, "titulo": texto(it.findtext("title")), "url": (it.findtext("link") or "").strip(),
                    "ubicacion": lugar, "remoto": "remote" in lugar.lower(), "publicado": fecha_iso(it.findtext("pubDate")),
                    "cierre": None, "descripcion": desc})
    return out


def gupy(sub):
    t = bajar("https://%s.gupy.io/" % sub)
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
    if not m:
        raise FalloFuente("no aparece __NEXT_DATA__")
    jobs = ((json.loads(m.group(1)).get("props") or {}).get("pageProps") or {}).get("jobs") or []
    hrefs = {h for h, _, _ in _anclas(t) if "/jobs/" in h}
    out = []
    for j in jobs:
        propio = [h for h in hrefs if str(j["id"]) in h]
        ad = ((j.get("workplace") or {}).get("address") or {})
        url = propio[0] if propio else None
        if url and url.startswith("/"):
            url = "https://%s.gupy.io%s" % (sub, url)
        out.append({"id": str(j["id"]), "titulo": j.get("title"), "url": url or "https://%s.gupy.io/" % sub,
                    "sin_link_propio": not propio,
                    "ubicacion": ", ".join(filter(None, [ad.get("city"), ad.get("state"), ad.get("country"), (j.get("workplace") or {}).get("workplaceType")])),
                    "publicado": fecha_iso(j.get("publishedDate")), "cierre": fecha_iso(j.get("applicationDeadline")),
                    "descripcion": j.get("type") or "",
                    "detalle": _gupy_detalle if propio else None})
    return out


def _gupy_detalle(a):
    """La lista de Gupy no trae fechas: salen de la página de cada aviso."""
    t = bajar(a["url"])
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
    if not m:
        return
    j = ((json.loads(m.group(1)).get("props") or {}).get("pageProps") or {}).get("job") or {}
    a["publicado"] = a.get("publicado") or fecha_iso(j.get("publishedAt"))
    a["cierre"] = a.get("cierre") or fecha_iso(j.get("registerEndDate"))
    cuerpo = texto(" ".join(filter(None, [j.get("description"), j.get("responsibilities"), j.get("prerequisites")])), LARGO)
    if cuerpo:
        a["descripcion"] = cuerpo


def fondo_accion():
    """Fondo Acción (Colombia): sus convocatorias son entradas de WordPress de la categoría 20."""
    posts = bajar_json("https://fondoaccion.org/wp-json/wp/v2/posts?categories=20&per_page=30&_fields=id,date,link,title,content")
    out = []
    for j in posts:
        cuerpo = texto((j.get("content") or {}).get("rendered"))
        plano = " ".join(cuerpo.split())
        m = re.search(r"(?i)(?:fecha l[ií]mite[^:]{0,60}:|cierre[^:]{0,60}:|\bdel \d{1,2} de [a-z]+(?: de \d{4})? al)\s*(.{0,50})", plano)
        out.append({"id": str(j["id"]), "titulo": texto((j.get("title") or {}).get("rendered")), "url": j.get("link"),
                    "ubicacion": "Colombia", "publicado": fecha_iso(j.get("date")),
                    "cierre": fecha_texto(m.group(1)) if m else None,
                    "nota_radar": 'La página dice "Convocatoria cerrada": confirmar.' if "convocatoria cerrada" in plano.lower() else None,
                    "descripcion": texto((j.get("content") or {}).get("rendered"), LARGO)})
    return out


def ids_brasil():
    """IDS Brasil: tipo de contenido "vagas" de WordPress; marcan en el título las cerradas."""
    posts = bajar_json("https://www.idsbrasil.org/wp-json/wp/v2/vagas?per_page=20&_fields=id,date,link,title,content")
    out = []
    for j in posts:
        titulo = texto((j.get("title") or {}).get("rendered"))
        if "encerrad" in titulo.lower():
            continue
        out.append({"id": str(j["id"]), "titulo": titulo, "url": j.get("link"),
                    "ubicacion": "Brasil", "publicado": fecha_iso(j.get("date")),
                    "descripcion": texto((j.get("content") or {}).get("rendered"), LARGO)})
    return out


_PLAZO = re.compile(r"(?i)(?:fecha l[ií]mite[^:.]{0,60}:?|fecha de cierre:?|plazo[^.]{0,60}?hasta el|hasta el d[ií]a|"
                    r"at[eé] o dia|prazo[^:.]{0,40}:|inscri[çc][õo]es at[eé]:?)\s*(.{0,45})")


def _plazo(t):
    m = _PLAZO.search(" ".join((t or "").split()))
    return fecha_texto(m.group(1)) if m else None


def wp_convocatorias(url, ubicacion):
    """Convocatorias publicadas como entradas de WordPress (API pública /wp-json)."""
    out = []
    for j in bajar_json(url):
        titulo = texto((j.get("title") or {}).get("rendered"))
        cuerpo = texto((j.get("content") or {}).get("rendered"))
        out.append({"id": str(j["id"]), "titulo": titulo, "url": j.get("link"), "ubicacion": ubicacion,
                    "publicado": fecha_iso(j.get("date")), "cierre": _plazo(titulo) or _plazo(cuerpo),
                    "descripcion": cuerpo[:LARGO]})
    return out


def catie():
    """CATIE (Costa Rica): avisos en la categoría Empleos (86) de WordPress. La fecha límite va en el título
    ("Fecha límite 02 de octubre 2026"), a veces con "setiembre"."""
    import plataformas as P
    out = wp_convocatorias("https://www.catie.ac.cr/wp-json/wp/v2/posts?categories=86&per_page=20", "")
    for a in out:
        if not a["cierre"]:
            t = re.sub(r"(?i)setiembre", "septiembre", a["titulo"] + " " + a["descripcion"][:1500])
            a["cierre"] = P.cierre_en_texto(t)
    return out


def workable_v3(cuenta):
    """Workable, lista paginada (api/v3). Sirve cuando la entrada /widget responde 429."""
    out, token = [], None
    for _ in range(10):
        d = bajar_json("https://apply.workable.com/api/v3/accounts/%s/jobs" % cuenta, metodo="POST",
                       datos={"token": token} if token else {})
        for j in d.get("results", []):
            locs = ", ".join(filter(None, [((l.get("city") or "") + " " + (l.get("country") or "")).strip() for l in j.get("locations") or []]))
            out.append({"id": j.get("shortcode"), "titulo": j.get("title"),
                        "url": "https://apply.workable.com/%s/j/%s/" % (cuenta, j.get("shortcode")),
                        "ubicacion": locs + (" (remote)" if j.get("remote") else ""), "remoto": bool(j.get("remote")),
                        "publicado": fecha_iso(j.get("published")), "cierre": None, "descripcion": ""})
        token = d.get("nextPage")
        if not token:
            break
    return out


def cuso():
    """Cuso International (Workable): se dejan fuera los voluntariados (casi todo lo que publica)."""
    out = []
    for a in workable_v3("cuso-international"):
        if re.search(r"(?i)volunt|volontari|b[ée]n[ée]vol|talent pool", a["titulo"] or ""):
            continue
        if not paises_en(a["ubicacion"] + " " + (a["titulo"] or "")):
            continue  # fuera de LATAM: no vale la pena bajar el detalle
        d = bajar_json("https://apply.workable.com/api/v2/accounts/cuso-international/jobs/%s" % a["id"])
        cuerpo = texto(" ".join(d.get(k) or "" for k in ("description", "requirements", "benefits")), 6000)
        # Casi todos los "Advisor" son voluntariados solo para personas de Canadá: esos no van
        if re.search(r"(?i)volunteer placement|as a volunteer|canadian citizens|permanent residents? of canada", cuerpo):
            continue
        a["descripcion"] = cuerpo[:LARGO]
        a["cierre"] = cierre_en_texto(cuerpo)
        out.append(a)
    return out


def fcds():
    """FCDS (Colombia): la API trae título y fecha; el cierre y el objeto solo salen en la página de la lista."""
    out = wp_convocatorias("https://fcds.org.co/wp-json/wp/v2/oportunidad?per_page=20&_fields=id,date,link,title", "Colombia")
    pagina = " ".join(texto(bajar("https://fcds.org.co/oportunidades-laborales/")).split())
    for a in out:
        i = pagina.find(" ".join(a["titulo"].split())[:60])
        if i < 0:
            continue
        trozo = pagina[i:i + 6000]
        m = re.search(r"Fecha de Cierre:\s*(.{0,45})", trozo)
        a["cierre"] = fecha_texto(m.group(1)) if m else None
        a["descripcion"] = trozo[:LARGO]
    return out


def _periodo(t):
    """'Período de inscrição: De 30 de novembro a 10 de dezembro de 2026' o '11/11 a 26/11/2026' -> (inicio, fin).
    Si hay prórroga, el fin es la última fecha."""
    m = re.search(r"(?i)per[ií]odo de inscri[çc][ãa]o:?(.{0,220})", t)
    if not m:
        return None, None
    trozo = re.split(r"(?i)errata|loca(?:l|is) |h[ií]brido|presencial", m.group(1))[0]
    trozo = re.sub(r"(?i)\b(\d{1,2}) (janeiro|fevereiro|mar[çc]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)\b", r"\1 de \2", trozo)
    trozo = re.sub(r"(?i)\b(\d{1,2}) (a|at[eé]) (\d{1,2})( de [a-zç]+)", r"\1\4 \2 \3\4", trozo)
    hallazgos = re.findall(r"(?i)\b(\d{1,2}/\d{1,2}(?:/\d{4})?|\d{1,2} de [a-zç]+(?: de \d{4})?)", trozo)
    if not hallazgos:
        return None, None
    con_anio = [re.search(r"\d{4}", h).group(0) for h in hallazgos if re.search(r"\d{4}", h)]
    anio = con_anio[-1] if con_anio else str(hoy().year)
    fechas = []
    for h in hallazgos:
        if not re.search(r"\d{4}", h):
            h += ("/" if "/" in h else " de ") + anio
        fechas.append(fecha_texto(h))
    ini, fin = fechas[0], fechas[-1]
    if len(fechas) < 2:
        return None, fin
    if ini and fin and ini > fin:
        ini = "%d%s" % (int(ini[:4]) - 1, ini[4:])
    return ini, fin


def factorial(base):
    """Bolsas de Factorial (factorialhr): la lista viene en la página; las fechas, en el texto de cada aviso."""
    t = bajar(base)
    out, vistos = [], set()
    for m in re.finditer(r"<li class='job-offer-item.*?</li>", t, re.S):
        li = m.group(0)
        u = re.search(r"data-job-postings-url='([^']+)'", li)
        titulo = re.search(r'<div class="[^"]*font-bold[^"]*">(.*?)</div>', li, re.S)
        if not u or not titulo or u.group(1) in vistos:
            continue
        vistos.add(u.group(1))
        ciudad = re.search(r"data-location-key='city:([^']*)'", li)
        n = re.search(r"-(\d+)$", u.group(1))
        out.append({"id": n.group(1) if n else u.group(1), "titulo": texto(titulo.group(1)), "url": u.group(1),
                    "ubicacion": ", ".join(filter(None, [ciudad.group(1).title() if ciudad else None, "Brasil"])),
                    "remoto": "data-is-remote='true'" in li, "descripcion": "", "detalle": _factorial_detalle})
    return out


def _factorial_detalle(a):
    t = " ".join(texto(bajar(a["url"])).split())
    ini, fin = _periodo(t)
    if fin:
        a["publicado"], a["cierre"] = ini, fin
    a["cierre"] = a.get("cierre") or _plazo(t)
    i = t.find("Ofertas de trabalho >")
    a["descripcion"] = t[i if i > 0 else 0:][:LARGO]


def isa():
    """Instituto Socioambiental: lista de enlaces; el plazo suele venir en el título. No publican fecha de publicación."""
    t = bajar("https://www.socioambiental.org/vagas-e-editais")
    out, vistos = [], set()
    for m in re.finditer(r'<a href="\s*(https://www\.socioambiental\.org/o-isa/vagas-editais/[^"]+?)\s*">(.*?)</a>', t, re.S):
        url, titulo = m.group(1), texto(m.group(2))
        if url in vistos or not titulo or "banco de vagas" in titulo.lower():
            continue
        vistos.add(url)
        p = re.search(r"(?i)prazo\s*:?\s*(\d{1,2}/\d{1,2}/\d{4})", titulo)
        out.append({"id": url.rsplit("/", 1)[1], "titulo": titulo, "url": url, "ubicacion": "Brasil",
                    "cierre": fecha_texto(p.group(1)) if p else None, "descripcion": ""})
    return out


def humboldt():
    """Instituto Humboldt (Colombia): convocatorias abiertas en una sola página, sin link propio por aviso."""
    pagina = "https://www.humboldt.org.co/trabaja-con-nosotros-instituto-humboldt"
    t = bajar(pagina)
    if "trabaja-convocatorias" not in t:
        raise FalloFuente("cambió el diseño de la página de convocatorias")
    t = t[t.index("trabaja-convocatorias"):]
    corte = re.search(r"(?i)>\s*publicaciones anteriores", t)
    t = t[:corte.start()] if corte else t
    out = []
    for bloque in t.split('class="div-convocatorias"')[1:]:
        plano = " ".join(texto(bloque).split())
        titulo = re.search(r'class="body-text bold">(.*?)</div>', bloque, re.S)
        titulo = texto(titulo.group(1)) if titulo else ""
        if not titulo or re.search(r"(?i)\bacta\b|adenda|comunicaci[oó]n no|informe|respuesta|resultado", titulo):
            continue
        ini = re.search(r"Fecha de apertura:\s*(\d{1,2}/\d{1,2}/\d{4})", plano)
        fin = re.search(r"Fecha de finalizaci[oó]n:\s*(\d{1,2}/\d{1,2}/\d{4})", plano)
        n = re.search(r"\d{2}\s*-\s*\d{3}", titulo)
        clave_id = n.group(0).replace(" ", "") if n else re.sub(r"\W+", "-", titulo.lower())[:60]
        out.append({"id": clave_id, "titulo": titulo, "url": "%s#tdr-%s" % (pagina, clave_id), "sin_link_propio": True,
                    "ubicacion": "Colombia", "publicado": fecha_texto(ini.group(1)) if ini else None,
                    "cierre": fecha_texto(fin.group(1)) if fin else None, "descripcion": plano[:LARGO]})
    return out


def panda(url, raiz, pais):
    """Páginas de oficinas WWF (CMS de panda.org)."""
    t = bajar(url)
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", t)
    out, vistos = [], set()
    for href, txt, pos in _anclas(t):
        m = re.match(r"^\?(?:uNewsID=)?(\d+)", href)
        if not m or not txt or m.group(1) in vistos:
            continue
        vistos.add(m.group(1))
        antes = texto(t[max(0, pos - 700):pos])
        fecha = None
        fechas = re.findall(r"\b(\d{1,2} (?:[A-Za-z]{3,10})\.? \d{4})\b", antes)
        if fechas:
            fecha = fecha_texto(fechas[-1])
        else:
            despues = texto(t[pos:pos + 400])
            f2 = re.findall(r"\b(\d{1,2} (?:[A-Za-z]{3,10})\.? \d{4})\b", despues)
            fecha = fecha_texto(f2[0]) if f2 else None
        mf = re.match(r"^(\d{1,2} [A-Za-z]{3,10}\.? \d{4})\s+(.*)$", txt)
        if mf:
            fecha, txt = fecha_texto(mf.group(1)), mf.group(2)
        out.append({"id": m.group(1), "titulo": txt, "url": raiz + href, "ubicacion": pais, "paises": [pais],
                    "publicado": fecha, "cierre": None, "descripcion": "", "detalle": _detalle_texto(raiz + href)})
    return out


# ---------- ONG europeas con portal propio (29/12/2026, tanda con Lily) ----------

def _detalle_h1(a):
    """El aviso va desde su título (h1) hasta el pie de la página."""
    t = bajar(a["url"])
    i = t.find("<h1")
    if i < 0:
        raise FalloFuente("no aparece el texto del aviso")
    a["descripcion"] = texto(re.split(r"</main>|<footer", t[i:])[0], LARGO)
    a["cierre"] = a.get("cierre") or cierre_en_texto(a["descripcion"])


# Cada oficina publica en su propia página; la de Suiza no trae las vacantes de los países.
HELVETAS = {"Bolivia": "bolivia/empleos", "Guatemala": "guatemala/quienes-somos/Empleos%2C%20Consultor%C3%ADas%20y%20Licitaciones",
            "Honduras": "honduras/empleos", "Perú": "peru/quienes-somos/novedades/empleos"}


def helvetas():
    out = []
    for pais, ruta in HELVETAS.items():
        t = bajar("https://www.helvetas.org/es/" + ruta)
        if not re.search(r"js-filter-form|no hay vacantes", t):
            raise FalloFuente("Helvetas cambió su página de empleos (%s)" % pais)
        for b in t.split("listteaser--job")[1:]:
            m = re.search(r'<a href="([^"]+_job_(\d+))"[^>]*>(.*?)</a>', b, re.S)
            if not m:
                continue
            fecha = re.search(r"(\d{1,2})\. ([a-zé]+ \d{4})", b[:m.start()])
            lugar = re.search(r'text-primary">(.*?)</span>', b[:m.start()], re.S)
            out.append({"id": m.group(2), "titulo": texto(m.group(3)), "url": "https://www.helvetas.org" + htmlmod.unescape(m.group(1)),
                        "ubicacion": texto(lugar.group(1)) if lugar else pais, "paises": [pais],
                        "publicado": fecha_texto(" ".join(fecha.groups())) if fecha else None, "cierre": None,
                        "descripcion": "", "detalle": _detalle_h1})
    return out


def helpage():
    t = bajar("https://www.helpage.org/work-with-us/vacancies/")
    if "card-listing" not in t:
        raise FalloFuente("HelpAge cambió su página de vacantes")
    out = []
    for b in t.split("<article")[1:]:
        m = re.search(r'<a href="(https://www\.helpage\.org/vacancy/([^"/]+)/?)"[^>]*>(.*?)</a>', b, re.S)
        if not m:
            continue
        dato = dict((texto(k), texto(v)) for k, v in re.findall(r"<li[^>]*><span>(.*?)</span>(.*?)</li>", b, re.S))
        out.append({"id": m.group(2), "titulo": texto(m.group(3)), "url": m.group(1), "ubicacion": dato.get("Location", ""),
                    "publicado": None, "cierre": fecha_texto(dato.get("Closing date")), "descripcion": "",
                    "sin_fechas": True, "detalle": _detalle_h1})
    return out


def malteser():
    raiz = "https://jobs.malteser-international.org/"
    t = bajar(raiz + "de/?lang=en")
    if "job-offer-list" not in t:
        raise FalloFuente("Malteser cambió su lista de vacantes")
    out = []
    for b in t.split('<tr role="row">')[1:]:
        m = re.search(r'<a href="(de/job-offer-list/job-detail/[^"]+-(\d+)\.html)"[^>]*>(.*?)</a>', b, re.S)
        if m:
            celdas = [texto(c) for c in re.findall(r"<p>(.*?)</p>", b.split("</tr>")[0], re.S)]
            out.append({"id": m.group(2), "titulo": texto(m.group(3)), "url": raiz + m.group(1), "ubicacion": ", ".join(celdas[1:]),
                        "publicado": None, "cierre": None, "descripcion": "", "sin_fechas": True, "detalle": _detalle_h1})
    return out


def swisscontact():
    """La lista que usa su página de empleos, solo con los países donde trabaja en LATAM. Muchos avisos son un PDF."""
    d = bajar_json("https://www.swisscontact.org/es?" + urllib.parse.urlencode({
        "ajaxDestination[identifier]": "jobs", "ajaxDestination[search]": "", "ajaxDestination[countries]": "bo,co,gt,hn,pe,sv",
        "ajaxDestination[page]": 1, "ajaxDestination[deviceType]": "desktop"}))
    if "results" not in d or d.get("pageCount", 0) > 1:
        raise FalloFuente("Swisscontact cambió su lista de empleos")
    out = []
    for href, b in re.findall(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', d["results"], re.S):
        url = urllib.parse.urljoin("https://www.swisscontact.org", htmlmod.unescape(href))
        campo = lambda c: texto((re.search(c + r'">(.*?)</(?:span|div)>', b, re.S) or [0, ""])[1])
        a = {"id": urllib.parse.unquote(url.rstrip("/").rsplit("/", 1)[-1]), "titulo": campo("item--title"), "url": url,
             "ubicacion": campo("item--location"), "publicado": None, "cierre": None, "descripcion": "", "sin_fechas": True}
        if url.lower().endswith(".pdf"):
            a["nota_radar"] = "Link = PDF del aviso (la página no tiene texto)."
        else:
            a["detalle"] = _detalle_h1
        out.append(a)
    return out


_TALENTCLUE_TURNO = threading.Lock()
PAUSA_TALENTCLUE = 10  # segundos entre avisos: lo pide su robots.txt y responde 429 si se va más rápido


def talentclue(empresa):
    """Bolsas de Talent Clue. La lista no trae fechas: están dentro de cada aviso, que se lee de a uno y con pausa.
    Los números de aviso van en orden: cuando uno ya pasó los días del Radar, los de número menor no se piden."""
    t = bajar("https://careers.talentclue.com/es/company/%s/jsoffers/modal?op=1" % empresa)
    if "company-jobs-widget-table" not in t:
        raise FalloFuente("Talent Clue cambió su lista de avisos")
    corte = {"id": 0, "fecha": None}

    def detalle(a):
        with _TALENTCLUE_TURNO:
            if int(a["id"]) < corte["id"]:
                a["publicado"] = corte["fecha"]
                return
            time.sleep(PAUSA_TALENTCLUE)
            d = bajar(a["url"])
        m = re.search(r'"datePosted"\s*:\s*"(\d{4}-\d\d-\d\d)', d)
        a["publicado"] = m.group(1) if m else None
        i = d.find("Descripción de la oferta")
        a["descripcion"] = texto(d[max(i, 0):], LARGO)
        a["cierre"] = cierre_en_texto(a["descripcion"])
        if not m:
            a["nota_radar"] = "El aviso no dice cuándo se publicó: revisar en el texto que siga abierto."
        elif dias_desde(m.group(1)) > DIAS_MAX and int(a["id"]) > corte["id"]:
            corte.update(id=int(a["id"]), fecha=m.group(1))

    out = []
    for fila in re.findall(r'<tr class="(?:odd|even)">(.*?)</tr>', t, re.S):
        c = re.findall(r"<td[^>]*>(.*?)</td>", fila, re.S)
        m = re.search(r'href="([^"]+/node/(\d+)/[^"]*)"', fila)
        if m and len(c) > 4:
            lugar = [x for x in (texto(c[2]), texto(c[4])) if x and x != "-"]
            out.append({"id": m.group(2), "titulo": texto(c[0]), "url": m.group(1), "ubicacion": ", ".join(lugar),
                        "publicado": None, "cierre": None, "descripcion": "", "detalle": detalle})
    return sorted(out, key=lambda a: -int(a["id"]))


def proforest():
    raiz = "https://www.proforest.net"
    t = bajar(raiz + "/es/quienes-somos/unete-a-nuestro-equipo/")
    if "unete-a-nuestro-equipo" not in t or "Ofertas de empleo" not in t:
        raise FalloFuente("Proforest cambió su página de vacantes")
    out = []
    for b in t.split('<div class="record">')[1:]:
        m = re.search(r'<h3><a href="([^"]+/article/([^"/]+)/?)"[^>]*>(.*?)</a>', b, re.S)
        lugar = re.search(r"<strong>(.*?)</strong>", b, re.S)
        if m:
            out.append({"id": m.group(2), "titulo": texto(m.group(3)), "url": raiz + m.group(1), "ubicacion": texto(lugar.group(1)) if lugar else "",
                        "publicado": None, "cierre": None, "descripcion": "", "sin_fechas": True, "detalle": _detalle_h1})
    return out


def pbi():
    """Peace Brigades International. El voluntariado y los puestos del consejo (sin sueldo) quedan fuera."""
    t = bajar("https://peacebrigades.org/en/get-involved/opportunities")
    if "view-publications-listing" not in t:
        raise FalloFuente("PBI cambió su página de oportunidades")
    out = []
    for b in t.split('<div class="views-row">')[1:]:
        m = re.search(r'<h4[^>]*><a href="([^"]+/publications/([^"/]+))"[^>]*>(.*?)</a>', b, re.S)
        if not m or re.search(r"(?i)volunt|international council", texto(m.group(3))):
            continue
        fecha = re.search(r'<time datetime="([^"]+)"', b)
        resumen = texto(b[m.end():])
        # El lugar solo sale en el resumen: "based in PBI's Office in CDMX"
        out.append({"id": m.group(2), "titulo": re.sub(r"(?i)^vacancy:\s*", "", texto(m.group(3))), "url": urllib.parse.urljoin("https://peacebrigades.org", m.group(1)),
                    "ubicacion": resumen.replace("CDMX", "Ciudad de México, México")[:200], "publicado": fecha_iso(fecha.group(1)) if fecha else None,
                    "cierre": None, "descripcion": resumen, "detalle": _detalle_h1})
    return out


def entreculturas():
    """Todos los avisos están en la misma página; los que ya vencieron siguen en el código, escondidos."""
    pagina = "https://www.entreculturas.org/unete-al-equipo/"
    t = bajar(pagina)
    if "Ofertas de empleo" not in t:
        raise FalloFuente("Entreculturas cambió su página de empleo")
    out = []
    for b in re.split(r'<div class="wp-block-theme-blocks-accordion"', t)[1:]:
        titulo = re.search(r'accordion-toggle">(.*?)</h4>', b, re.S)
        vence = re.search(r'data-expiration-date="(\d{4}-\d\d-\d\d)', b)
        link = re.search(r'https://entreculturas\.factorial\.es/[^"]+?(\d+)"', b)
        if not titulo or not link or (vence and vence.group(1) < hoy().isoformat()):
            continue
        antes = re.search(r'accordion-pretitle">(.*?)</span>', b, re.S)
        cuerpo = texto("<div" + b, LARGO)
        lugar = re.search(r"Lugar de trabajo:\s*([^\n]+)", cuerpo)
        out.append({"id": link.group(1), "titulo": texto(titulo.group(1)), "url": link.group(0)[:-1],
                    "ubicacion": lugar.group(1)[:120] if lugar else (texto(antes.group(1)) if antes else ""), "publicado": None,
                    "cierre": vence.group(1) if vence else None, "descripcion": cuerpo, "sin_fechas": True})
    return out


# FAO: se lee la búsqueda del portal Taleo (la misma que usa su página), que trae todas las vacantes
# abiertas con país, tipo de contrato y cierre. El RSS que se usaba antes traía solo las 11 últimas,
# sin país ni cierre; por eso la FAO estuvo en "Solo aviso" hasta el 16/12/2026.
FAO_PORTAL = "https://jobs.fao.org/careersection"
# Programas que no son empleos: pasantías y fellows (regla del 4/12/2026) y voluntariado
# (decisión de Lily, 16/12/2026).
FAO_FUERA = ("Internship", "Fellows Programme", "Volunteer Programme")


def fao():
    out, pagina, total = [], 1, 1
    while (pagina - 1) * 25 < total and pagina <= 10:
        d = bajar_json(FAO_PORTAL + "/rest/jobboard/searchjobs?lang=en&portal=8105120163", metodo="POST",
                       cabeceras={"tz": "GMT-04:00"},
                       datos={"multilineEnabled": True, "pageNo": pagina,
                              "sortingSelection": {"sortBySelectionParam": "3", "ascendingSortingOrder": "false"},
                              "fieldData": {"fields": {"KEYWORD": "", "LOCATION": ""}, "valid": True},
                              "filterSelectionParam": {"searchFilterSelections": []},
                              "advancedSearchFiltersSelectionParam": {"searchFilterSelections": []}})
        total = int((d.get("pagingData") or {}).get("totalCount") or 0)
        lista = d.get("requisitionList") or []
        for r in lista:
            # columnas: título, n.º de aviso, categoría, tipo de contrato, lugares, publicación, cierre
            c = r.get("column") or []
            if len(c) < 7:
                raise FalloFuente("la FAO cambió las columnas de su búsqueda")
            numero, categoria, contrato = r.get("contestNo") or c[1], c[2] or "", c[3] or ""
            if any(x in categoria or x in contrato for x in FAO_FUERA):
                continue
            try:
                lugares = ", ".join(json.loads(c[4] or "[]"))
            except ValueError:
                lugares = c[4] or ""
            out.append({"id": numero, "titulo": re.sub(r"\s+", " ", c[0] or "").strip(),
                        "url": FAO_PORTAL + "/fao_external/jobdetail.ftl?lang=en&job=" + numero,
                        "ubicacion": lugares, "remoto": "home-based" in lugares.lower(),
                        "publicado": fecha_texto(c[5]), "cierre": fecha_texto((c[6] or "").split(",")[0]),
                        "descripcion": "", "extra": "%s · %s" % (categoria, contrato), "detalle": _fao_detalle(numero)})
        if not lista:
            break
        pagina += 1
    return out


def _fao_detalle(numero):
    """La ficha de la vacante trae sus datos en un campo oculto (initialHistory), separados por !|!."""
    def f(a):
        t = bajar(FAO_PORTAL + "/fao_external/jobdetail.ftl?lang=en&job=" + numero)
        m = re.search(r'id="initialHistory"[^>]*value="([^"]*)"', t)
        if not m:
            raise FalloFuente("ficha de la FAO sin datos")
        partes = [urllib.parse.unquote(x).replace("\\:", ":") for x in htmlmod.unescape(m.group(1)).split("!|!")]
        a["descripcion"] = texto(" ".join(x[3:] for x in partes if x.startswith("!*!")), LARGO)
        unidad = next((x for x in partes if re.match(r"^[A-Z]{2,8} - \S", x)), "")  # p. ej. "FRBOT - FAO Representation in Botswana"
        a["ubicacion"] = " · ".join(filter(None, [a["ubicacion"], unidad]))
        # "Home-Based" o "Various Locations" de una oficina de país o subregional fuera de LATAM no es
        # remoto abierto: el Radar la deja fuera si esa oficina no está en LATAM.
        if re.search(r"Representation in|Office (in|for)\b|Liaison Office", unidad) and not menciona_region(unidad):
            a["lugar"] = unidad
    return f


# EEAS: cada delegación de la UE tiene una dirección /delegations/<slug>/. Solo las de LATAM y el Caribe.
_EEAS_DELEGACIONES = {
    "argentina": "Argentina", "bolivia": "Bolivia", "brazil": "Brasil", "chile": "Chile", "colombia": "Colombia",
    "costa-rica": "Costa Rica", "cuba": "Cuba", "dominican-republic": "República Dominicana", "ecuador": "Ecuador",
    "el-salvador": "El Salvador", "guatemala": "Guatemala", "guyana": "Guyana", "haiti": "Haití",
    "honduras": "Honduras", "jamaica": "Jamaica", "mexico": "México", "nicaragua": "Nicaragua", "panama": "Panamá",
    "paraguay": "Paraguay", "peru": "Perú", "uruguay": "Uruguay", "venezuela": "Venezuela", "barbados": "Barbados",
    "trinidad-and-tobago": "Trinidad y Tobago", "belize": "Belice",
}


def eeas():
    """Delegaciones de la UE en LATAM (EEAS). La lista general trae todas las delegaciones del mundo; robots.txt
    no deja usar sus filtros (?f[...]) ni /vacancies/*, así que se leen las 2 primeras páginas sin filtro (cerca
    de un mes) y se filtra aquí. El sitio responde 429 si se piden muchas páginas seguidas: pausa entre páginas.
    Las pasantías ("Trainee") quedan fuera."""
    import time
    out, vistos = [], set()
    for p in range(2):
        if p:
            time.sleep(6)
        t = bajar("https://www.eeas.europa.eu/filter-page/vacancies_en?page=%d" % p)
        for b in t.split("node--type-vacancy node--view-mode")[1:]:
            m = re.search(r'card-title">\s*<a\s+href="?(/delegations/([a-z-]+)/([^" >]+?)_en)"?\s*>(.*?)</a>', b, re.S)
            if not m or m.group(1) in vistos:
                continue
            vistos.add(m.group(1))
            pais = _EEAS_DELEGACIONES.get(m.group(2))
            cat = re.search(r'field--name-field-category.*?field__item">(.*?)<', b, re.S)
            categoria = texto(cat.group(1)) if cat else ""
            if not pais or re.search(r"(?i)trainee", categoria):
                continue
            cierre = re.search(r'field--name-field-deadline.*?datetime="([^"]+)"', b, re.S)
            cierre = fecha_iso(cierre.group(1)) if cierre else None
            if cierre and cierre < hoy().isoformat():
                continue
            lugar = re.search(r'field--name-field-location-text.*?field__item">(.*?)<', b, re.S)
            url = "https://www.eeas.europa.eu" + m.group(1)
            a = {"id": m.group(3), "titulo": texto(m.group(4)), "url": url,
                 "empresa": "Delegación de la Unión Europea en " + pais,
                 "ubicacion": ", ".join(filter(None, [texto(lugar.group(1)) if lugar else "", pais])),
                 "publicado": None, "cierre": cierre, "descripcion": ""}
            a["detalle"] = _detalle_texto(url)
            out.append(a)
    return out


# ---------- Sumadas el 21/12/2026 (decisión de Lily) ----------

def oxfam_int():
    """Oxfam Internacional (Secretariado): su buscador responde solo si se le manda el mismo formulario que arma su página."""
    raiz, pedir = "https://oxfam.current-vacancies.com", _sesion()
    pagina = raiz + "/Careers/Oxfam-Vacancies-3360"
    t = pedir(pagina)
    m = re.search(r'id="formVacancySearch".*?name="__RequestVerificationToken"[^>]*value="([^"]+)"', t, re.S)
    pag = re.search(r"InitialiseVacancySearch\([^)]*,\s*(-?\d+)\)", t)
    if not m or not pag:
        raise FalloFuente("Oxfam cambió su buscador")
    criterio = {"ClientID": 3360, "OnboardingPageID": int(pag.group(1)), "DynamicFields": [], "SearchResultFields": [], "CurrentPage": 1,
                "PageSearchResults": True, "SearchResultPageSize": 100, "keywords": "",
                "Locations_All Locations": ["0"], "Salary_All Salaries": ["0"]}
    datos = urllib.parse.urlencode({"__RequestVerificationToken": m.group(1), "data": json.dumps(criterio), "hdnNewWorld": "True"}).encode()
    cab = {"X-Requested-With": "XMLHttpRequest", "__RequestVerificationToken": m.group(1), "Referer": pagina}
    # Con 0 vacantes la lista responde OK: false, igual que ante un error: el conteo dice cuál de las dos es.
    n = _json(pedir(raiz + "/Careers/SearchVacanciesCount", datos, cab), raiz)
    if not n.get("OK"):
        raise FalloFuente("Oxfam cambió su buscador (conteo sin OK)")
    if not n.get("Count"):
        return []
    out = []
    for j in _json(pedir(raiz + "/Careers/SearchVacancies", datos, cab), raiz).get("Data") or []:
        lugar = (j.get("Location") or "").strip()
        if re.match(r"(?i)any\b.*(location|country|oxfam)", lugar):
            lugar = "Global"  # "Any location where Oxfam International is registered": lo decide Claude
        out.append({"id": j["VacancyID"], "titulo": (j.get("VacancyTitle") or "").strip(), "url": j.get("ApplyLink"), "ubicacion": lugar,
                    "publicado": fecha_texto(j.get("StartDate")), "cierre": fecha_texto(j.get("ExpiryDate")),
                    "descripcion": texto(j.get("JobDescription"), LARGO)})
    return out


def companeros_salud():
    """Compañeros en Salud (Chiapas, México; organización hermana de Partners In Health). Sin fechas de publicación.
    Su página deja puestos ya cerrados: el cierre y si sigue activo se comprueban en Idealist, donde lleva el botón de postular."""
    raiz = "https://companerosensalud.mx"
    out = []
    for m in re.finditer(r'<a class="arrow-link" href="([^"]+)"[^>]*>(.*?)</a>', bajar(raiz + "/es/vacantes"), re.S):
        url = urllib.parse.urljoin(raiz, htmlmod.unescape(m.group(1)))
        aviso = {"id": url.rstrip("/").rsplit("/", 1)[-1], "titulo": texto(m.group(2)).strip(), "url": url, "ubicacion": "México",
                 "publicado": None, "cierre": None, "descripcion": "", "sin_fechas": True}
        try:
            idealist = aviso_idealist(bajar(url)) or {"activa": None, "cierre": None}
        except FalloFuente:
            idealist = {"activa": None, "cierre": None}
        if idealist["activa"] is False:
            continue
        aviso["cierre"] = idealist["cierre"]
        if idealist["activa"] is None:
            aviso["nota_radar"] = "No se pudo comprobar en Idealist si sigue activa ni cuándo cierra."
        aviso["detalle"] = _detalle_texto(url)
        out.append(aviso)
    return out


def aldeas_colombia():
    """Aldeas Infantiles SOS Colombia: todos los avisos en una página, uno por <h2>, con su PDF de condiciones."""
    pagina = "https://www.aldeasinfantiles.org.co/nosotros/convocatorias-laborales"
    t = bajar(pagina)
    if "convocatorias activas" not in t:
        raise FalloFuente("la página de Aldeas Colombia cambió de diseño")
    out = []
    for bloque in re.split(r"<h2[^>]*>", t.split("convocatorias activas", 1)[1])[1:]:
        titulo, _, cuerpo = bloque.partition("</h2>")
        plano = " ".join(texto(cuerpo).split())
        lugar = re.search(r"Lugar de trabajo:\s*(.{2,60}?)\s*(?:Fecha|Tipo|Salario|C[óo]mo)", plano)
        pdf = re.search(r'href="(/getmedia/([0-9a-f-]{36})/[^"]+)"', cuerpo)
        cierre = re.search(r"Fecha l[íi]mite de aplicaci[óo]n:\s*(.{0,60})", plano)
        if not texto(titulo).strip() or not pdf or not cierre:
            continue
        out.append({"id": pdf.group(2), "titulo": texto(titulo).strip(), "url": urllib.parse.urljoin(pagina, htmlmod.unescape(pdf.group(1))),
                    "ubicacion": (lugar.group(1) + ", " if lugar else "") + "Colombia", "publicado": None,
                    "cierre": fecha_texto(cierre.group(1)), "descripcion": plano[:LARGO], "sin_fechas": True})
    return out


def aldeas_mexico():
    """Aldeas Infantiles SOS México: lista corta de PDF bajo "Vacantes disponibles"."""
    pagina = "https://www.aldeasinfantiles.org.mx/conocenos/bolsa-de-trabajo"
    t = bajar(pagina)
    if "Vacantes disponibles" not in t:
        raise FalloFuente("la página de Aldeas México cambió de diseño")
    lista = t.split("Vacantes disponibles", 1)[1].split("</ul>", 1)[0]
    return [{"id": m.group(2), "titulo": " ".join(texto(m.group(3)).split()), "url": urllib.parse.urljoin(pagina, htmlmod.unescape(m.group(1))),
             "ubicacion": "México", "publicado": None, "cierre": None, "descripcion": "", "sin_fechas": True}
            for m in re.finditer(r'<a href="(/getmedia/([0-9a-f-]{36})/[^"]+)"[^>]*>(.*?)</a>', lista, re.S)]


def hiringroom(empresa, pais):
    """HiringRoom: lista en HTML con la antigüedad escrita ("Hace 4 días"), así que la fecha es aproximada."""
    raiz = "https://%s.hiringroom.com" % empresa
    out = []
    for m in re.finditer(r'<a href="(/jobs/get_vacancy/([0-9a-f]{24}))"[^>]*>(.*?)</a>', bajar(raiz + "/jobs"), re.S):
        titulo = re.search(r"name__vacancy[^>]*>(.*?)</h4>", m.group(3), re.S)
        lugar = re.search(r"hr-Location-pin[^>]*></i>(.*?)</span>", m.group(3), re.S)
        hace = re.search(r"Hace (\d+) (hora|d[íi]a|mes|año)", texto(m.group(3)))
        dias = int(hace.group(1)) * {"h": 0, "d": 1, "m": 30, "a": 365}[hace.group(2)[0]] if hace else None
        if not titulo:
            continue
        aviso = {"id": m.group(2), "titulo": " ".join(texto(titulo.group(1)).split()), "url": raiz + m.group(1),
                 "ubicacion": " ".join(texto(lugar.group(1)).split()) if lugar else pais,
                 "publicado": (hoy() - timedelta(days=dias)).isoformat() if hace else None, "cierre": None, "descripcion": ""}
        aviso["detalle"] = _detalle_texto(raiz + m.group(1))
        out.append(aviso)
    return out
