"""Revisión diaria de calidad de las vacantes publicadas (decisión de Lily, 21/12/2026; mejora 10.1 del mapa).

La llama radar.py en cada corrida (10:00 y 16:00). Solo arma la lista de sospechosas: no escribe en Notion.
Claude la revisa en el paso 4b de INSTRUCCIONES-CLAUDE.md y decide (corregir un dato claro o pasar a Por revisar).

Qué mira en cada vacante publicada:
  - desaparecio:   su fuente se leyó bien hoy y la vacante ya no está en la lista. Es solo una pista: algunas listas traen
                   una parte (la ONU) y una vacante abierta puede no estar; por eso Claude solo la cierra si la página lo confirma
  - link_muerto:   el link, o el aviso mismo en BambooHR y Greenhouse, responde 404 o 410 (solo en la corrida de la mañana, para las que no se pueden mirar en su lista)
  - postulacion:   el link lleva al formulario para postular, no a la descripción
  - operativo:     el título es de un puesto operativo (lista EXCLUIR de radar.py)
  - sin_cierre:    no tiene Deadline
  - repetida:      mismo título, organización y país que otra publicada. Los distintos nombres de una organización
                   ("Otros nombres" de la ficha técnica) cuentan como uno, y en el título no importa el orden de las palabras.
                   Dos avisos distintos de la misma fuente NO son repetidas: si la organización publica dos, van los dos
                   (decisión de Lily, 21/12/2026: solo informamos)
A cada sospechosa le suma lo que dice su página (código HTTP, fecha de cierre encontrada, aviso de cerrada y un extracto),
porque Claude no abre páginas en la nube.
"""
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from plataformas import aviso_idealist, cierre_en_texto
from util import bajar, estado_http, norm, texto

PUBLICADAS = {"Nueva", "Abierta", "Cierra en 7 días", "Cierra en 2 días"}
MARCA_OK = "Calidad OK"          # Claude la deja en Notas cuando revisó y estaba bien: "Calidad OK AAAA-MM-DD: <motivo>"
DIAS_SILENCIO = 7                # tras un "Calidad OK", la vacante no vuelve a salir por desaparecio en 7 días
TOPE = 40                        # máximo de sospechosas por corrida (las demás salen en la siguiente)

_POSTULACION = re.compile(r"(?i)/apply/?(?:[?#]|$)|/application/?(?:[?#]|$)|/login\b|/signin\b|/sign-in\b")
_CERRADA = re.compile(r"(?i)no longer accepting|no longer available|position (?:has been |is )?(?:closed|filled)|"
                      r"job (?:is |has )?(?:closed|expired)|this (?:job|posting|vacancy) (?:has )?expired|has been filled|"
                      r"vacante (?:cerrada|ya no est)|convocatoria cerrada|proceso (?:de selecci[oó]n )?cerrado|"
                      r"ya no (?:est[aá] disponible|acepta postulaciones)|vaga encerrada|n[aã]o est[aá] mais dispon")


def es_postulacion(url):
    return bool(_POSTULACION.search(url or ""))


def _fecha_ok(notas):
    """Fecha del último 'Calidad OK AAAA-MM-DD' en Notas, o None."""
    m = re.findall(MARCA_OK + r"\s+(\d{4}-\d{2}-\d{2})", notas or "")
    if not m:
        return None
    try:
        return date.fromisoformat(m[-1])
    except ValueError:
        return None


def motivos_de(v, leidas, excluido, repetidas, hoy):
    """Motivos de sospecha de una vacante publicada (sin bajar su página)."""
    out = []
    ok = _fecha_ok(v.get("notas"))
    lista = leidas.get(v.get("prefijo"))
    if lista is not None and v.get("clave") not in lista["claves"] and v.get("url_norm") not in lista["urls"]:
        if not ok or (hoy - ok).days >= DIAS_SILENCIO:
            out.append("desaparecio")
    if es_postulacion(v.get("url")):
        out.append("postulacion")
    if excluido(v.get("titulo")):
        out.append("operativo")
    if not v.get("deadline") and not ok:
        out.append("sin_cierre")
    if v.get("id_unica") in repetidas:
        out.append("repetida")
    return out


def _completo(s):
    """norm() sin perder lo que va entre paréntesis: "ONU (Haití)" y "ONU (Panamá)" no son lo mismo."""
    return norm(re.sub(r"[()\[\]/]", " ", s or ""))


def nombres_oficiales(ficha):
    """{nombre normalizado: nombre público} según la ficha técnica. Misma regla que scripts/catalogo.mjs (el sitio):
    Nombre público (o Fuente) y Otros nombres separados por ";"; sin las "Fuera"; si un nombre choca, manda la "En el radar"."""
    out = {}
    for f in sorted((x for x in ficha or [] if x.get("nombre") and x.get("estado") != "Fuera"),
                    key=lambda x: x.get("estado") != "En el radar"):
        oficial = (f.get("publico") or f["nombre"]).strip()
        for n in [oficial, f["nombre"]] + (f.get("otros") or "").split(";"):
            if _completo(n):
                out.setdefault(_completo(n), oficial)
    return out


def repetidas_de(publicadas, nombres=None):
    """ID única de las publicadas que son el mismo aviso cargado dos veces: mismo título, organización y país, y además
    llegaron por fuentes distintas o tienen el mismo link. Dos avisos de una misma fuente son dos vacantes."""
    nombres = nombres or {}
    grupos = {}
    for v in publicadas:
        # el título se compara con lo que va entre paréntesis: "(Legal Affairs)" y "(Public Policy)" son cargos distintos
        # y sin importar el orden: "Casual Labourer (Manœuvre)" y "Manœuvre/Casual Labourer" son el mismo
        titulo = " ".join(sorted(_completo(v.get("titulo")).split()))
        empresa = v.get("empresa")
        k = (titulo, norm(nombres.get(_completo(empresa), empresa)), norm(" ".join(sorted(v.get("paises") or []))))
        if k[0]:
            grupos.setdefault(k, []).append(v)
    out = set()
    for g in grupos.values():
        for i, a in enumerate(g):
            for b in g[i + 1:]:
                mismo_link = a.get("url_norm") and a.get("url_norm") == b.get("url_norm")
                if mismo_link or a.get("prefijo") != b.get("prefijo"):
                    out |= {a.get("id_unica"), b.get("id_unica")}
    return out


# Sitios cuya página responde 200 aunque el aviso ya no exista (29/12/2026: 350.org y Generation seguían publicadas).
# Se pregunta por el aviso mismo en la dirección de donde la página saca sus datos.
_AVISO_DIRECTO = (
    (re.compile(r"https?://([\w-]+)\.bamboohr\.com/careers/(\d+)"), r"https://\1.bamboohr.com/careers/\2/detail"),
    (re.compile(r"https?://(?:job-)?boards\.greenhouse\.io/([\w-]+)/jobs/(\d+)"), r"https://boards-api.greenhouse.io/v1/boards/\1/jobs/\2"),
)
# Sitios donde no se puede preguntar por el aviso, pero el lector trae la lista completa: si ya no está ahí, está cerrado.
# No sumar UltiPro (solo se leen las destacadas) ni la ONU (la lista trae una parte).
_LISTA_COMPLETA = re.compile(r"https?://(?:[\w-]+\.clearcompany\.com|apply\.workable\.com)/")


def estado_aviso(url):
    """Código HTTP del aviso. Un 404 o 410 del aviso mismo manda sobre el 200 de la página."""
    for patron, directo in _AVISO_DIRECTO:
        m = patron.match(url or "")
        if m and estado_http(m.expand(directo)) in (404, 410):
            return 404
    return estado_http(url)


def mirar_pagina(url):
    """Lo que dice la página del aviso: código HTTP, cierre encontrado, aviso de cerrada y un extracto."""
    codigo = estado_aviso(url)
    info = {"http": codigo, "cierre_en_pagina": None, "dice_cerrada": None, "extracto": ""}
    if codigo != 200:
        return info
    try:
        pagina = bajar(url, tiempo=30, intentos=1)
        t = texto(pagina)
    except Exception as e:  # noqa: BLE001
        info["extracto"] = "No pude leer la página: %s" % str(e)[:100]
        return info
    info["cierre_en_pagina"] = cierre_en_texto(t[:20000])
    m = _CERRADA.search(t)
    info["dice_cerrada"] = m.group(0) if m else None
    idealist = aviso_idealist(pagina)  # la página puede seguir en línea aunque el aviso donde se postula ya no exista
    if idealist:
        info["cierre_en_pagina"] = idealist["cierre"] or info["cierre_en_pagina"]
        if idealist["activa"] is False:
            info["dice_cerrada"] = "el botón de postular lleva a un aviso que ya no existe"
    info["extracto"] = t[:1200]
    return info


def revisar(publicadas, leidas, excluido, hoy, manana, saltar_prefijos=(), hilos=12, ficha=None):
    """Devuelve {"publicadas", "sospechosas", "total_sospechosas", "links_revisados"}.

    publicadas: filas de Vacantes con Estado publicado (ver notion.leer_conocidas), con prefijo, clave y url_norm.
    leidas: {prefijo: {"claves": set, "urls": set}} de las fuentes leídas hoy sin error y con avisos.
    manana: True en la corrida de la mañana (revisa 404 de las que no se pueden mirar en su lista).
    saltar_prefijos: fuentes que GitHub no puede abrir (se leen desde la Mac).
    ficha: filas de notion.leer_ficha(), para unir los distintos nombres de una organización.
    """
    repetidas = repetidas_de(publicadas, nombres_oficiales(ficha))
    # Fuentes cuya lista no sirve para comparar: si menos de la mitad de sus publicadas aparece hoy en la lista,
    # el lector usa otra clave o trae solo una parte (pasa con el BID). Ahí no se usa "desaparecio".
    sin_comparar = []
    for pre in list(leidas):
        suyas = [v for v in publicadas if v.get("prefijo") == pre]
        vistas = [v for v in suyas if v.get("clave") in leidas[pre]["claves"] or v.get("url_norm") in leidas[pre]["urls"]]
        if len(suyas) >= 3 and len(vistas) < len(suyas) / 2:
            sin_comparar.append(pre)
    leidas = {k: v for k, v in leidas.items() if k not in sin_comparar}
    sospechosas = []
    for v in publicadas:
        m = motivos_de(v, leidas, excluido, repetidas, hoy)
        if m:
            sospechosas.append(dict(v, motivos=m))

    # Links de las que no se pueden mirar en su lista (páginas vigiladas, carga a mano, fuente no leída hoy)
    revisados = 0
    if manana:
        ids = {s["id_unica"] for s in sospechosas}
        otras = [v for v in publicadas if v.get("prefijo") not in leidas and v.get("prefijo") not in saltar_prefijos
                 and v.get("url") and v.get("id_unica") not in ids]
        with ThreadPoolExecutor(hilos) as ex:
            codigos = list(ex.map(lambda v: estado_aviso(v["url"]), otras))
        revisados = len(otras)
        for v, c in zip(otras, codigos):
            if c in (404, 410):
                sospechosas.append(dict(v, motivos=["link_muerto"]))

    # Las más graves primero; sin_cierre solo es lo menos urgente
    orden = {"link_muerto": 0, "desaparecio": 1, "operativo": 2, "postulacion": 3, "repetida": 4, "sin_cierre": 5}
    sospechosas.sort(key=lambda s: min(orden[x] for x in s["motivos"]))
    total = len(sospechosas)
    sospechosas = sospechosas[:TOPE]

    with ThreadPoolExecutor(hilos) as ex:
        paginas = list(ex.map(lambda s: mirar_pagina(s["url"]) if s.get("url") and s.get("prefijo") not in saltar_prefijos else {}, sospechosas))
    salida = []
    for s, p in zip(sospechosas, paginas):
        if "desaparecio" in s["motivos"] and p and not p.get("dice_cerrada") and _LISTA_COMPLETA.match(s.get("url") or ""):
            p["dice_cerrada"] = "ya no está en la lista completa de empleos de la organización"
        salida.append({"id_unica": s.get("id_unica"), "vacante": s.get("titulo"), "empresa": s.get("empresa"),
                       "notion": s.get("page_url"), "link": s.get("url"), "estado": s.get("estado"),
                       "deadline": s.get("deadline"), "paises": s.get("paises"), "notas": s.get("notas"),
                       "motivos": s["motivos"], **p})
    return {"publicadas": len(publicadas), "sospechosas": salida, "total_sospechosas": total, "links_revisados": revisados,
            "fuentes_sin_comparar": sorted(sin_comparar)}
