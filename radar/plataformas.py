"""Lectores por plataforma (ATS con API pública).

Cada lector devuelve una lista de avisos (dict) con estas llaves:
  id, titulo, url, ubicacion, publicado, cierre, descripcion
y opcionalmente: paises (lista de nombres Notion), remoto (bool), empresa, detalle (función
que completa el aviso con más datos; se llama solo para los avisos que pasan los filtros).
"""
import http.cookiejar
import json
import re
import urllib.request
import xml.etree.ElementTree as ET

from util import (LARGO, UA, FalloFuente, bajar, bajar_json, cierre_iso, fecha_iso, fecha_sin_anio, fecha_texto, texto, workday_fecha,
                  ISO_A_PAIS, paises_en)


def greenhouse(board):
    d = bajar_json("https://boards-api.greenhouse.io/v1/boards/%s/jobs?content=true" % board)
    out = []
    for j in d.get("jobs", []):
        meta = {m.get("name", "").lower(): m.get("value") for m in j.get("metadata") or []}
        cierre = None
        for k, v in meta.items():
            if "deadline" in k and v:
                cierre = fecha_iso(v)
        out.append({
            "id": str(j["id"]), "titulo": j.get("title"), "url": j.get("absolute_url"),
            "ubicacion": (j.get("location") or {}).get("name", ""),
            "publicado": fecha_iso(j.get("first_published") or j.get("updated_at")),
            "cierre": cierre or fecha_iso(j.get("application_deadline")),
            "descripcion": texto(j.get("content"), LARGO),
        })
    return out


def ashby(tablero):
    d = bajar_json("https://api.ashbyhq.com/posting-api/job-board/%s" % tablero)
    out = []
    for j in d.get("jobs", []):
        if j.get("isListed") is False:
            continue
        lugares = [j.get("location")] + [x.get("location") for x in j.get("secondaryLocations") or []]
        remoto = bool(j.get("isRemote"))
        out.append({
            "id": j["id"], "titulo": j.get("title"), "url": j.get("jobUrl"),
            "ubicacion": " / ".join(filter(None, lugares)) + (" (remote)" if remoto else ""),
            "remoto": remoto,
            "publicado": fecha_iso(j.get("publishedAt")),
            "descripcion": texto(j.get("descriptionHtml"), LARGO),
        })
    return out


def lever(empresa):
    d = bajar_json("https://api.lever.co/v0/postings/%s?mode=json" % empresa)
    out = []
    for j in d:
        cat = j.get("categories") or {}
        ubic = " / ".join(filter(None, [cat.get("location")] + (cat.get("allLocations") or [])))
        desc = j.get("descriptionPlain") or ""
        out.append({
            "id": j["id"], "titulo": j.get("text"), "url": j.get("hostedUrl"),
            "ubicacion": ubic + (" (remote)" if j.get("workplaceType") == "remote" else ""),
            "remoto": j.get("workplaceType") == "remote",
            "publicado": fecha_iso(j.get("createdAt")),
            "cierre": None, "descripcion": texto(desc, LARGO),
        })
    return out


def smartrecruiters(empresa, nombre_url=None):
    nombre_url = nombre_url or empresa
    out, offset, total = [], 0, 1
    while offset < total:
        d = bajar_json("https://api.smartrecruiters.com/v1/companies/%s/postings?limit=100&offset=%d" % (empresa, offset))
        total = d.get("totalFound", 0)
        for j in d.get("content", []):
            loc = j.get("location") or {}
            iso = (loc.get("country") or "").upper()
            aviso = {
                "id": j["id"], "ref": j.get("refNumber"), "titulo": j.get("name"),
                "url": "https://jobs.smartrecruiters.com/%s/%s" % (nombre_url, j["id"]),
                "ubicacion": ", ".join(filter(None, [loc.get("city"), loc.get("region"), iso])) + (" (remote)" if loc.get("remote") else ""),
                "paises": [ISO_A_PAIS[iso]] if iso in ISO_A_PAIS else None,
                "remoto": bool(loc.get("remote")),
                "publicado": fecha_iso(j.get("releasedDate")), "cierre": None, "descripcion": "",
            }
            aviso["detalle"] = _sr_detalle(empresa, j["id"])
            out.append(aviso)
        offset += 100
        if not d.get("content"):
            break
    return out


def smartrecruiters_buscar(empresa, q, nombre_url=None):
    """Como smartrecruiters(), pero solo los avisos que coinciden con la palabra `q` (para empresas muy grandes)."""
    from urllib.parse import quote
    nombre_url = nombre_url or empresa
    d = bajar_json("https://api.smartrecruiters.com/v1/companies/%s/postings?limit=100&q=%s" % (empresa, quote(q)))
    out = []
    for j in d.get("content", []):
        loc = j.get("location") or {}
        iso = (loc.get("country") or "").upper()
        aviso = {
            "id": j["id"], "ref": j.get("refNumber"), "titulo": j.get("name"),
            "url": "https://jobs.smartrecruiters.com/%s/%s" % (nombre_url, j["id"]),
            "ubicacion": ", ".join(filter(None, [loc.get("city"), loc.get("region"), iso])) + (" (remote)" if loc.get("remote") else ""),
            "paises": [ISO_A_PAIS[iso]] if iso in ISO_A_PAIS else None,
            "remoto": bool(loc.get("remote")),
            "publicado": fecha_iso(j.get("releasedDate")), "cierre": None, "descripcion": "",
        }
        aviso["detalle"] = _sr_detalle(empresa, j["id"])
        out.append(aviso)
    return out


def _sr_detalle(empresa, id_):
    def f(a):
        d = bajar_json("https://api.smartrecruiters.com/v1/companies/%s/postings/%s" % (empresa, id_))
        sec = ((d.get("jobAd") or {}).get("sections") or {})
        partes = [((sec.get(k) or {}).get("text") or "") for k in ("jobDescription", "qualifications", "additionalInformation")]
        a["descripcion"] = texto(" ".join(partes), LARGO)
    return f


def recruitee(cuentas):
    """Recruitee: una o varias cuentas (p.ej. MSF tiene una por sección)."""
    out = []
    for c in ([cuentas] if isinstance(cuentas, str) else cuentas):
        d = bajar_json("https://%s.recruitee.com/api/offers/" % c)
        for j in d.get("offers", []):
            out.append({
                "id": str(j["id"]), "titulo": j.get("title"), "url": j.get("careers_url"),
                "ubicacion": j.get("location") or ", ".join(x for x in (j.get("city"), j.get("country")) if x),
                "paises": [ISO_A_PAIS[j["country_code"]]] if ISO_A_PAIS.get(j.get("country_code") or "") else [],
                "remoto": bool(j.get("remote")),
                "publicado": fecha_iso(j.get("published_at") or j.get("created_at")),
                "cierre": fecha_iso(j.get("close_at")), "descripcion": texto(j.get("description"), LARGO),
            })
    return out


def pinpoint(dominio):
    """Pinpoint no dice cuándo se publicó; en las remotas el lugar es la sede."""
    out = []
    for j in bajar_json("https://%s/postings.json" % dominio)["data"]:
        l = j.get("location") or {}
        remoto = j.get("workplace_type") == "remote"
        cuerpo = " ".join(j.get(k) or "" for k in ("description", "key_responsibilities", "skills_knowledge_expertise", "benefits"))
        out.append({
            "id": str(j["id"]), "titulo": j.get("title"), "url": j.get("url"),
            "ubicacion": ", ".join(filter(None, [l.get("city"), l.get("province")])) + (" (remote)" if remoto else ""),
            "remoto": remoto, "publicado": None, "cierre": fecha_iso(j.get("deadline_at")), "descripcion": texto(cuerpo, LARGO),
        })
    return out


def jobsoid(empresa):
    out = []
    for j in bajar_json("https://%s.jobsoid.com/api/v1/jobs" % empresa):
        l = j.get("location") or {}
        remoto = "remote" in (j.get("type") or "").lower()
        out.append({
            "id": str(j["id"]), "titulo": j.get("title"), "url": j.get("hostedUrl"),
            "ubicacion": ", ".join(dict.fromkeys(filter(None, [l.get("title"), l.get("country")]))) + (" (remote)" if remoto else ""),
            "remoto": remoto, "publicado": fecha_iso(j.get("postedDate")), "cierre": fecha_iso(j.get("closingDate")),
            "descripcion": texto(j.get("description"), LARGO),
        })
    return out


def ultipro(base):
    """UKG (UltiPro): lee solo las vacantes DESTACADAS, que vienen dentro de la página del tablero (decisión de Lily, 21/12/2026).
    La lista completa está en */JobBoardView, que el robots.txt de recruiting.ultipro.com prohíbe: no usarla. */JobBoard/ sí lo permite.
    base: https://recruiting.ultipro.com/<EMPRESA>/JobBoard/<id>"""
    t = bajar(base + "/")
    m = re.search(r"initialFeaturedOpportunities:\s*(?=\[)", t)
    if not m:
        raise FalloFuente("la página ya no trae las vacantes destacadas (%s)" % base[:90])
    out = []
    for o in json.JSONDecoder().raw_decode(t, m.end())[0]:
        lugares, paises = [], []
        for l in o.get("Locations") or []:
            ad = l.get("Address") or {}
            pais, cod = (ad.get("Country") or {}).get("Name") or "", (ad.get("Country") or {}).get("Code") or ""
            lugares.append(", ".join(x for x in (ad.get("City") if ad.get("City") != "N/A" else None, pais) if x) or (l.get("LocalizedDescription") or ""))
            if ISO_A_PAIS.get(cod) and ISO_A_PAIS[cod] not in paises:
                paises.append(ISO_A_PAIS[cod])
        url = base + "/OpportunityDetail?opportunityId=" + o["Id"]
        out.append({"id": o.get("RequisitionNumber") or o["Id"], "titulo": (o.get("Title") or "").strip(), "url": url,
                    "ubicacion": " / ".join(dict.fromkeys(lugares)), "paises": paises,
                    "remoto": o.get("JobLocationType") == 2,
                    "publicado": fecha_iso(o.get("PostedDate")), "cierre": None,
                    "descripcion": texto(o.get("BriefDescription"), LARGO), "detalle": _ultipro_detalle(url)})
    return out


def _ultipro_detalle(url):
    def f(a):
        t = bajar(url)
        m = re.search(r"CandidateOpportunityDetail\((?=\{)", t)
        if m:
            a["descripcion"] = texto(json.JSONDecoder().raw_decode(t, m.end())[0].get("Description"), LARGO) or a["descripcion"]
            a["cierre"] = cierre_en_texto(a["descripcion"], "MDY")
    return f


def _sesion():
    """Descarga que recuerda las cookies, para portales que piden primero su propia página (Dayforce, Oxfam)."""
    abrir = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())).open

    def pedir(url, datos=None, cabeceras=None):
        try:
            with abrir(urllib.request.Request(url, data=datos, headers=dict({"User-Agent": UA}, **(cabeceras or {}))), timeout=40) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            raise FalloFuente("%s (%s)" % (str(e)[:80], url[:90]))
    return pedir


def _json(t, url):
    try:
        return json.loads(t)
    except ValueError:
        raise FalloFuente("respuesta no es JSON (%s)" % url[:90])


def dayforce(empresa, tablero="CANDIDATEPORTAL"):
    """Dayforce: su buscador pide un token que entrega el mismo sitio. Trae de a 25 avisos."""
    raiz, pedir = "https://jobs.dayforcehcm.com", _sesion()
    token = _json(pedir(raiz + "/api/auth/csrf"), raiz).get("csrfToken") or ""
    url, out, desde = "%s/api/geo/%s/jobposting/search" % (raiz, empresa), [], 0
    while True:
        d = _json(pedir(url, json.dumps({"clientNamespace": empresa, "jobBoardCode": tablero, "cultureCode": "en-US", "distanceUnit": 0,
                                         "paginationStart": desde}).encode(), {"Content-Type": "application/json", "X-CSRF-TOKEN": token}), url)
        if "jobPostings" not in d:
            raise FalloFuente("Dayforce cambió su respuesta (%s)" % url)
        for j in d["jobPostings"]:
            locs = j.get("postingLocations") or []
            paises = [ISO_A_PAIS[l["isoCountryCode"]] for l in locs if ISO_A_PAIS.get(l.get("isoCountryCode"))]
            desc = texto(j.get("jobDescription"), LARGO)
            out.append({"id": str(j["jobPostingId"]), "titulo": (j.get("jobTitle") or "").strip(),
                        "url": "%s/en-US/%s/%s/jobs/%s" % (raiz, empresa, tablero, j["jobPostingId"]),
                        "ubicacion": " / ".join(filter(None, (l.get("formattedAddress") for l in locs))), "paises": list(dict.fromkeys(paises)),
                        "remoto": bool(j.get("hasVirtualLocation")), "publicado": fecha_iso(j.get("postingStartTimestampUTC")),
                        "cierre": cierre_iso(j.get("postingExpiryTimestampUTC")) or cierre_en_texto(desc, "MDY"), "descripcion": desc})
        desde += len(d["jobPostings"])
        if not d["jobPostings"] or desde >= d.get("maxCount", 0):
            return out


def hibob(empresa):
    """HiBob: la misma lista pública (JSON) que usa su portal de empleos."""
    raiz = "https://%s.careers.hibob.com" % empresa
    d = bajar_json(raiz + "/api/job-ad", cabeceras={"companyidentifier": empresa})
    if "jobAdDetails" not in d:
        raise FalloFuente("HiBob cambió su respuesta (%s)" % raiz)
    out = []
    for j in d["jobAdDetails"]:
        lugares = [", ".join(filter(None, [l.get("city"), l.get("country")])) for l in j.get("postingLocations") or []]
        ubic = " / ".join(dict.fromkeys(filter(None, lugares))) or j.get("country") or ""
        modo = {"remote": " (remote)", "hybrid": " (hybrid)"}.get(j.get("workspaceTypeId"), "")
        desc = texto("<br>".join(filter(None, (j.get(k) for k in ("description", "responsibilities", "requirements", "benefits")))), LARGO)
        out.append({"id": j["id"], "titulo": (j.get("title") or "").strip(), "url": "%s/jobs/%s" % (raiz, j["id"]),
                    "ubicacion": ubic + modo, "remoto": modo == " (remote)",
                    "publicado": fecha_iso(j.get("publishedAt")), "cierre": cierre_en_texto(desc), "descripcion": desc})
    return out


def adp(cid, ccid="19000101_000001"):
    """ADP Workforce Now: la misma lista pública (JSON) que usa su portal de empleos. El texto se lee en cada aviso."""
    raiz = "https://workforcenow.adp.com/mascsr/default/"
    clave = "cid=%s&ccId=%s" % (cid, ccid)
    api = raiz + "careercenter/public/events/staffing/v1/job-requisitions"
    out, total = [], 1
    while len(out) < total:
        d = bajar_json("%s?%s&lang=en_US&locale=en_US&$top=50&$skip=%d" % (api, clave, len(out) + 1))  # ADP cuenta desde 1
        if "jobRequisitions" not in d:
            raise FalloFuente("ADP cambió su respuesta (%s)" % cid)
        total = (d.get("meta") or {}).get("totalNumber") or 0
        for j in d["jobRequisitions"]:
            campos = j.get("customFieldGroup") or {}
            id_ = _adp_campo(campos.get("stringFields"), "ExternalJobID", "stringValue")
            if not id_:
                raise FalloFuente("ADP: un aviso vino sin número (%s)" % cid)
            ubic = " / ".join(filter(None, (((l.get("nameCode") or {}).get("shortName") or "").strip() for l in j.get("requisitionLocations") or [])))
            out.append({"id": id_, "titulo": (j.get("requisitionTitle") or "").strip(),
                        "url": "%smdf/recruitment/recruitment.html?%s&jobId=%s&lang=en_US" % (raiz, clave, id_),
                        "ubicacion": ubic, "remoto": "remote" in ubic.lower(),
                        "publicado": fecha_iso(_adp_campo(campos.get("dateFields"), "PostingDate", "dateValue") or j.get("postDate")),
                        "cierre": None, "descripcion": "",
                        "detalle": _adp_detalle("%s/%s?%s&lang=en_US&locale=en_US" % (api, id_, clave))})
        if not d["jobRequisitions"]:
            break
    return out


def _adp_campo(campos, codigo, valor):
    return next((c.get(valor) for c in campos or [] if (c.get("nameCode") or {}).get("codeValue") == codigo), None)


def _adp_detalle(url):
    def f(a):
        desc = texto(bajar_json(url).get("requisitionDescription"))
        a["cierre"] = cierre_en_texto(desc)  # antes de recortar: suele venir al final del aviso
        a["descripcion"] = texto(desc, LARGO)
    return f


def clearcompany(site_id):
    """ClearCompany: el site_id sale del data-site-id de su página de empleos."""
    d = bajar_json("https://careers-api.clearcompany.com/v1/%s" % site_id)
    out = []
    for j in d.get("results") or []:
        lugares = [c.get("customFieldOptionName") for c in j.get("customFieldAnswers") or [] if "Location" in (c.get("customFieldName") or "")]
        # applyLink abre el formulario de postulación; sin "/apply" se ve la descripción del cargo (Lily, 21/12/2026)
        url = re.sub(r"/apply/?$", "", j.get("applyLink") or "")
        out.append({"id": j["id"][:8], "titulo": j.get("positionTitle"), "url": url,
                    "ubicacion": " / ".join(lugares) or j.get("location") or "",
                    "publicado": None, "cierre": None, "descripcion": texto(j.get("description"), LARGO)})
    return out


def teamtailor(url_json):
    d = bajar_json(url_json)
    out = []
    for j in d.get("items", []):
        jp = j.get("_jobposting") or {}
        if isinstance(jp, str):
            try:
                jp = json.loads(jp)
            except ValueError:
                jp = {}
        locs = jp.get("jobLocation") or []
        if isinstance(locs, dict):
            locs = [locs]
        partes = []
        for l in locs:
            ad = (l or {}).get("address") or {}
            partes += [ad.get("addressLocality"), ad.get("addressCountry")]
        req = jp.get("applicantLocationRequirements") or []
        if isinstance(req, dict):
            req = [req]
        partes += [(r or {}).get("name") for r in req]
        remoto = jp.get("jobLocationType") == "TELECOMMUTE"
        out.append({
            "id": str(j.get("id")), "titulo": j.get("title"), "url": j.get("url"),
            "ubicacion": ", ".join(filter(None, partes)) + (" (remote)" if remoto else ""),
            "remoto": remoto,
            "publicado": fecha_iso(j.get("date_published")), "cierre": None,
            "descripcion": texto(j.get("content_html") or jp.get("description"), LARGO),
        })
    return out


def personio(sub):
    raw = bajar("https://%s.jobs.personio.com/xml" % sub)
    raiz = ET.fromstring(raw.encode("utf-8"))
    out = []
    for p in raiz.findall("position"):
        oficinas = [p.findtext("office") or ""] + [o.text or "" for o in p.findall("additionalOffices/office")]
        desc = " ".join((jd.findtext("value") or "") for jd in p.findall("jobDescriptions/jobDescription"))
        id_ = p.findtext("id")
        out.append({
            "id": id_, "titulo": p.findtext("name"), "url": "https://%s.jobs.personio.com/job/%s" % (sub, id_),
            "ubicacion": ", ".join(filter(None, oficinas)),
            "publicado": fecha_iso(p.findtext("createdAt")), "cierre": None, "descripcion": texto(desc, LARGO),
        })
    return out


def bamboohr(sub):
    d = bajar_json("https://%s.bamboohr.com/careers/list" % sub)
    out = []
    for j in d.get("result", []):
        loc = j.get("location") or {}
        ats = j.get("atsLocation") or {}
        ubic = ", ".join(filter(None, [loc.get("city"), loc.get("state"), ats.get("city"), ats.get("state"), ats.get("country")]))
        remoto = bool(j.get("isRemote")) or str(j.get("locationType")) == "1"  # 1 = remoto; isRemote suele venir vacío
        aviso = {
            "id": str(j["id"]), "titulo": j.get("jobOpeningName"),
            "url": "https://%s.bamboohr.com/careers/%s" % (sub, j["id"]),
            "ubicacion": ubic + (" (remote)" if remoto else ""), "remoto": remoto,
            "publicado": None, "cierre": None, "descripcion": "",
        }
        aviso["detalle"] = _bamboo_detalle(sub, j["id"])
        out.append(aviso)
    return out


def _bamboo_detalle(sub, id_):
    def f(a):
        d = bajar_json("https://%s.bamboohr.com/careers/%s/detail" % (sub, id_))
        j = (d.get("result") or {}).get("jobOpening") or {}
        a["publicado"] = fecha_iso(j.get("datePosted"))
        a["descripcion"] = texto(j.get("description"), LARGO)
        loc = j.get("location") or {}
        extra = ", ".join(filter(None, [loc.get("city"), loc.get("state"), loc.get("addressCountry")]))
        if extra:
            a["ubicacion"] = (a["ubicacion"] + ", " + extra).strip(", ")
    return f


def breezy(url_json):
    d = bajar_json(url_json)
    out = []
    for j in d:
        loc = j.get("location") or {}
        pais = (loc.get("country") or {}).get("name", "")
        remoto = bool(loc.get("is_remote"))
        detalle_rem = ((loc.get("remote_details") or {}).get("label") or "")
        out.append({
            "id": j.get("id"), "titulo": j.get("name"), "url": j.get("url"),
            "ubicacion": ", ".join(filter(None, [loc.get("name"), pais, detalle_rem])),
            "remoto": remoto, "publicado": fecha_iso(j.get("published_date")), "cierre": None, "descripcion": "",
        })
    return out


def workday(host, tenant, sitio):
    """host p.ej. 'nature.wd108.myworkdayjobs.com'."""
    base = "https://%s/wday/cxs/%s/%s" % (host, tenant, sitio)
    out, offset, total = [], 0, 1
    while offset < total and offset < 2000:
        d = bajar_json(base + "/jobs", metodo="POST", datos={"limit": 20, "offset": offset, "searchText": "", "appliedFacets": {}})
        if offset == 0:
            total = d.get("total", 0)
        for j in d.get("jobPostings", []):
            ext = j.get("externalPath", "")
            jr = (j.get("bulletFields") or [""])[0]
            if not re.match(r"^[A-Z]{1,3}\d+", jr or ""):
                m = re.search(r"(JR\d+)", ext) or re.search(r"_([A-Z]{0,3}\d{4,})(?:-\d+)?$", ext)
                jr = m.group(1) if m else ext.rsplit("/", 1)[-1]
            aviso = {
                "id": jr, "titulo": j.get("title"), "url": "https://%s/%s%s" % (host, sitio, ext),
                "ubicacion": j.get("locationsText") or "", "publicado": workday_fecha(j.get("postedOn")),
                "cierre": None, "descripcion": "",
            }
            aviso["detalle"] = _wd_detalle(base, ext)
            out.append(aviso)
        offset += 20
        if not d.get("jobPostings"):
            break
    return out


def _wd_detalle(base, ext):
    def f(a):
        d = bajar_json(base + ext)
        j = d.get("jobPostingInfo") or {}
        if j.get("startDate"):
            a["publicado"] = fecha_iso(j["startDate"])
        a["cierre"] = fecha_iso(j.get("endDate"))
        locs = [j.get("location")] + (j.get("additionalLocations") or [])
        pais = (j.get("country") or {}).get("descriptor")
        a["ubicacion"] = " / ".join(filter(None, locs + [pais]))
        a["lugar"] = a["ubicacion"]
        a["descripcion"] = texto(j.get("jobDescription"), LARGO)
        if j.get("remoteType"):
            a["ubicacion"] += " (%s)" % j["remoteType"]
    return f


def taleo_rss(url):
    raw = bajar(url)
    raw = re.sub(r"&(?!amp;|lt;|gt;|quot;|apos;|#)", "&amp;", raw)
    raiz = ET.fromstring(raw.encode("utf-8"))
    out = []
    for it in raiz.iter("item"):
        campos = {}
        for c in it:
            campos[c.tag.split("}")[-1]] = (c.text or "").strip()
        link = campos.get("link", "")
        m = re.search(r"rid=(\d+)", link)
        desc = campos.get("description", "")
        out.append({
            "id": m.group(1) if m else link, "titulo": campos.get("title"), "url": link,
            "ubicacion": ", ".join(filter(None, [campos.get("location"), campos.get("locationCity"), campos.get("locationState"), campos.get("locationCountry")])),
            "publicado": fecha_iso(campos.get("pubDate")),
            "cierre": _cierre_en_texto(texto(desc)), "descripcion": texto(desc, LARGO),
        })
    return out


def oracle_hcm(servidor, sitio):
    base = "https://%s/hcmRestApi/resources/latest/" % servidor
    out, offset, total = [], 0, 1
    while offset < total and offset < 1000:
        url = (base + "recruitingCEJobRequisitions?onlyData=true&expand=requisitionList&finder=findReqs;"
               "siteNumber=%s,limit=200,offset=%d,sortBy=POSTING_DATES_DESC" % (sitio, offset))
        d = bajar_json(url, tiempo=60)
        it = (d.get("items") or [{}])[0]
        total = it.get("TotalJobsCount") or 0
        lista = it.get("requisitionList") or []
        for r in lista:
            iso = r.get("PrimaryLocationCountry") or ""
            aviso = {
                "id": str(r["Id"]), "titulo": r.get("Title"),
                "url": "https://%s/hcmUI/CandidateExperience/en/sites/%s/job/%s" % (servidor, sitio, r["Id"]),
                "ubicacion": "%s (%s)" % (r.get("PrimaryLocation") or "", iso),
                "paises": [ISO_A_PAIS[iso]] if iso in ISO_A_PAIS else None,
                "remoto": iso == "U2" or "home" in (r.get("PrimaryLocation") or "").lower(),
                "publicado": fecha_iso(r.get("PostedDate")), "cierre": cierre_iso(r.get("PostingEndDate")),
                "descripcion": texto(r.get("ShortDescriptionStr"), 800),
            }
            aviso["detalle"] = _oracle_detalle(base, sitio, r["Id"])
            out.append(aviso)
        offset += 200
        if not lista:
            break
    return out


def _oracle_detalle(base, sitio, id_):
    def f(a):
        url = (base + 'recruitingCEJobRequisitionDetails?expand=all&onlyData=true&finder=ById;Id=%%22%s%%22,siteNumber=%s' % (id_, sitio))
        d = bajar_json(url)
        it = (d.get("items") or [{}])[0]
        a["cierre"] = cierre_iso(it.get("ExternalPostedEndDate")) or a.get("cierre")
        partes = [it.get(k) or "" for k in ("ExternalDescriptionStr", "ExternalResponsibilitiesStr", "ExternalQualificationsStr")]
        a["descripcion"] = texto(" ".join(partes), LARGO)
        a["lugar"] = it.get("PrimaryLocation") or a["ubicacion"]
        extra = [it.get("RequisitionType"), it.get("JobSchedule"), it.get("PrimaryLocation")]
        a["ubicacion"] = " · ".join(filter(None, [a["ubicacion"]] + extra))
    return f


def wordpress(url, campo_titulo="title"):
    d = bajar_json(url)
    out = []
    for j in d:
        contenido = texto((j.get("content") or {}).get("rendered"), LARGO)
        out.append({
            "id": str(j["id"]), "titulo": texto((j.get(campo_titulo) or {}).get("rendered")), "url": j.get("link"),
            "ubicacion": contenido[:600], "publicado": fecha_iso(j.get("date")),
            "cierre": _cierre_en_texto(contenido[:3000]), "descripcion": contenido[:LARGO],
        })
    return out


_PAL_CIERRE = r"(deadline|closing date|closing at|close[sd]? on|apply by|applications? (?:will )?close|fecha l[ií]mite|fecha m[aá]xima|plazo|cierre|hasta el|prazo|data limite|date limite|until)"


_IDEALIST = re.compile(r"""href=["']\s*(https?://(?:ideali\.st/\w+|(?:www\.)?idealist\.org/[^"'\s]*(?:ong-empleo|nonprofit-job)/[^"'\s]+))""", re.I)


def aviso_idealist(html_txt):
    """Si el botón de postular lleva a un aviso de Idealist, mira ahí si sigue activo y cuándo cierra. Solo para comprobar:
    el link de Idealist nunca se publica (decisión de Lily, 22/12/2026).
    Devuelve None si la página no lleva a un solo aviso, o {"activa": True, False o None (no se pudo leer), "cierre": fecha o None}."""
    links = set(_IDEALIST.findall(html_txt or ""))
    if len(links) != 1:
        return None
    try:
        t = bajar(links.pop().replace("&amp;", "&"))
    except FalloFuente as e:
        return {"activa": False if re.match(r"HTTP (404|410)\b", str(e)) else None, "cierre": None}
    m = re.search(r'"validThrough"\s*:\s*"(\d{4}-\d{2}-\d{2})', t)
    return {"activa": True if m or '"JobPosting"' in t else None, "cierre": m.group(1) if m else None}


# Frases que solo se usan para el último día de postulación. Con ellas se acepta también una fecha sin año.
_CIERRE_CLARO = re.compile(r"fecha m[aá]xima|fecha l[ií]mit[ea]|fecha (?:de )?cierre|cierre de (?:la )?(?:convocatoria|postulaci|recepci)|"
                           r"\bdeadline\b|closing date|closing at|apply by|date limite|data limite|"
                           r"a m[aá]s tard(?:ar|es?)\b|no later than|recepci[oó]n de (?:propuestas|postulaciones|ofertas|candidaturas|cv)", re.I)
_TARDAR = re.compile(r"a m[aá]s tard|no later than", re.I)
_POSTULAR = re.compile(r"postul|candidat|curr[ií]cul|\bcvs?\b|\bapply|applica|solicitud|expresi[oó]n de inter|"
                       r"(?:enviar|env[ií]e|remitir|presentar)[^.]{0,60}propuesta", re.I)


def cierre_claro(t, formato_num="DMY"):
    """Fecha de cierre solo si el aviso la dice con una frase clara. "A más tardar" también se usa para los entregables
    de una consultoría: cuenta solo si justo antes habla de postular (29/12/2026)."""
    for m in _CIERRE_CLARO.finditer(t or ""):
        if _TARDAR.match(m.group(0)) and not _POSTULAR.search(t[max(0, m.start() - 250):m.start()]):
            continue
        ventana = t[m.start():m.start() + 130]
        rango = re.match(r"recepci[^:]{0,40}:?\s*del?\b.{5,40}?\bal\b", ventana, re.I | re.S)
        if rango:  # "recepción de propuestas: del 17 de diciembre al 6 de enero": vale la segunda
            ventana = t[m.start() + rango.end():m.start() + rango.end() + 60]
        f = fecha_sin_anio(ventana) or fecha_texto(ventana, formato_num)
        if f:
            return f
    return None


def _cierre_en_texto(t, formato_num="DMY"):
    if not t:
        return None
    claro = cierre_claro(t, formato_num)
    if claro:
        return claro
    for m in re.finditer(_PAL_CIERRE, t, re.I):
        f = fecha_texto(t[m.start():m.start() + 120], formato_num)
        if f:
            return f
    return None


cierre_en_texto = _cierre_en_texto
