#!/usr/bin/env python3
"""Radar de Empleos con Impacto LATAM: lee las fuentes y arma la lista de candidatas.

Uso:
  python3 radar/radar.py                 # corrida normal (bloque ONU solo si es de tarde)
  python3 radar/radar.py --onu           # fuerza el bloque ONU
  python3 radar/radar.py --solo tnc,bid  # prueba solo algunas fuentes (por prefijo)
  python3 radar/radar.py --sin-notion    # no compara con Notion (solo para pruebas)

Lee las vacantes ya cargadas desde Notion (variable NOTION_TOKEN) para no repetirlas.
Escribe:
  radar/salida/candidatas.json  -> lo que Claude revisa y carga
  radar/salida/informe.md       -> resumen de la corrida (fuentes caídas, conteos)
No escribe nada en Notion.
"""
import argparse
import json
import os
import re
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

from util import (CHILE, DIAS_MAX, FalloFuente, acepta_latam, dias_desde, es_remoto, estado_http, hoy, menciona_region, modalidad_sugerida, norm, pistas_modalidad,
                  paises_en, region_de)
from fuentes import ALIAS_PREFIJO, FUENTES
import calidad
from plataformas import cierre_claro
import notion
import vigilancia
from bloqueadas import FUENTES_MAC, PAGINAS_MAC

SALIDA = os.path.join(AQUI, "salida")


# ---------- claves para duplicados ----------

def limpiar_id(x):
    x = str(x or "").strip().lower()
    x = x.split("?")[0] if not x.startswith("http") else x
    x = re.sub(r"(-en_us|-es_es|-pt_br|-fr_fr|-dup\d*)$", "", x)
    return re.sub(r"\s+", "", x)


def clave(prefijo, id_):
    return "%s:%s" % (prefijo, limpiar_id(id_))


def url_norm(u):
    u = (u or "").strip().lower()
    u = re.sub(r"^https?://(www\.)?", "", u)
    u = u.replace("/en-us/", "/").replace("&amp;", "&")
    if "?" in u and not re.search(r"\?(\d|unewsid|.*(jopid|job=|rid=|id=))", u):
        u = u.split("?")[0]
    return u.rstrip("/")


def num_final(u):
    m = re.findall(r"(\d{4,})", u or "")
    return m[-1] if m else None


class Conocidas:
    """Todo lo que ya está en Notion (Vacantes + Descartadas)."""

    def __init__(self, filas):
        self.claves, self.urls, self.titulos, self.nums = set(), set(), set(), set()
        for f in filas:
            i = (f.get("id_unica") or "").strip()
            if ":" in i:
                pre, resto = i.split(":", 1)
                pre = ALIAS_PREFIJO.get(pre.lower(), pre.lower())
                self.claves.add(clave(pre, resto))
                self.nums.add((pre, limpiar_id(resto)))
            if f.get("url"):
                self.urls.add(url_norm(f["url"]))
                n = num_final(f["url"])
                if n:
                    self.nums.add((_dominio(f["url"]), n))
            if f.get("titulo"):
                self.titulos.add((norm(f["titulo"]), norm(f.get("empresa")), norm(" ".join(f.get("paises") or []))))
        self.n = len(filas)

    def ya_existe(self, fuente, a):
        k = clave(fuente["prefijo"], a.get("clave_id") or a["id"])
        if k in self.claves:
            return "ID única"
        if a.get("url") and url_norm(a["url"]) in self.urls:
            return "URL"
        n = num_final(a.get("url"))
        if n and len(n) >= 5 and (_dominio(a.get("url")), n) in self.nums:
            return "número en URL"
        t = (norm(a.get("titulo")), norm(a.get("empresa") or fuente["empresa"]), norm(" ".join(a.get("paises") or [])))
        if t[0] and t in self.titulos:
            return "título + organización + país"
        return None


def _dominio(u):
    m = re.match(r"https?://(?:www\.)?([^/]+)", u or "")
    return m.group(1).lower() if m else ""


# ---------- filtros ----------

# Se descartan siempre (regla de la sección 4)
EXCLUIR = ["general application", "future opportunities", "talent pool", "talent community", "talent hub", "base de talento",
           "banco de talentos", "internal call", "internal only", "convocatoria interna", "roster call",
           # convocatorias Roster (bancos de postulantes), decisión de Lily 4/12/2026
           "roster", "rosters",
           # pasantías y fellows (decisión de Lily, 4/12/2026)
           "practica profesional", "practicas profesionales", "intern", "interns", "pasante", "practicante", "estagiario", "estagiaria", "pessoa estagiaria", "fellow", "fellows",
           # puestos operativos de apoyo, sin perfil profesional (decisión de Lily, 21/12/2026; la regla está en INSTRUCCIONES-CLAUDE.md,
           # aquí van solo los títulos obvios: el resto lo decide Claude con esa regla)
           "conductor", "conductora", "conductores", "chofer", "choferes", "driver", "drivers", "motorista", "motoristas", "condutor", "condutora",
           "guardia", "guardias", "vigilante", "vigilantes", "security guard", "personal de limpieza", "auxiliar de limpieza", "aseo", "cleaner",
           "conserje", "cocinero", "cocinera", "jardinero", "jardinera", "mensajero", "mensajera", "operario", "operaria",
           "labourer", "laborer", "manoeuvre", "obrero", "obrera"]
# "Piloto" es chofer en Guatemala (decisión de Lily, 21/12/2026: "Piloto Guatemala" de CRS). Solo si el título empieza así:
# "Coordinador de proyecto piloto", "Piloto de proyecto" o "Piloto de dron" no se descartan aquí (los decide Claude).
_PILOTO = re.compile(r"^pilotos?(?! (?:de|del|para|proyecto|programa)\b)|\bpiloto (?:mensajero|automovilista|de vehiculos?|de camion)\b")
# Solo se marcan para que Claude decida
PALABRAS_FUERA = ["fellowship", "internship", "pasantia", "pasantias", "estagio", "practicas profesionales", "beca", "scholarship", "grant", "premio", "award", "licitacion", "request for proposal",
                  "call for proposals", "expression of interest", "reoi", "auditoria externa", "tender"]


def excluido(titulo):
    """True si el título trae una palabra de EXCLUIR o es un piloto chofer (se descarta sin pasar a Claude)."""
    t = " " + norm(titulo) + " "
    return bool(_PILOTO.search(t.strip())) or any((" " + norm(x) + " ") in t for x in EXCLUIR)


def tipo_dudoso(a):
    t = norm(a.get("titulo"))
    for p in PALABRAS_FUERA:
        if norm(p) and (" " + norm(p) + " ") in (" " + t + " "):
            return p.strip()
    return None


_GENERICO = {"remote", "remoto", "remota", "home", "based", "homebased", "global", "anywhere", "worldwide", "flexible",
             "virtual", "multiple", "locations", "location", "various", "any", "telecommute", "fully", "no", "restrictions",
             "u2", "and", "or", "y", "o", "the", "de", "en", "type", "full", "time", "work", "from"}


def remoto_sin_lugar(ubic):
    """True si la ubicación es 'remoto'/'global' sin nombrar un lugar concreto."""
    if re.match(r"^\s*\d+\s+locations?", ubic or "", re.I):
        return False
    palabras = [w for w in norm(ubic).split() if not w.isdigit()]
    return bool(palabras) and all(w in _GENERICO for w in palabras)


def ubicar(a, fuente=None):
    """Devuelve (paises, motivo) donde motivo es 'latam', 'remoto', 'region', 'revisar' (decide el detalle),
    'remoto_fuera' (remota que figura en otro país: decide lo que diga el aviso) o None (fuera)."""
    fuente = fuente or {}
    base = " ".join(filter(None, [a.get("ubicacion"), a.get("titulo")]))
    paises = a.get("paises") or paises_en(base)
    if not paises and fuente.get("pais"):
        paises = [fuente["pais"]]
    if paises:
        return paises, "latam"
    if menciona_region(base):
        return [], "region"
    ubic = a.get("ubicacion") or ""
    if remoto_sin_lugar(ubic) or (a.get("remoto") and not ubic.strip(" ()remote")):
        return [], "remoto"
    if (re.match(r"^\s*\d+\s+locations?", ubic, re.I) or not ubic.strip()) and a.get("detalle"):
        return [], "revisar"  # se decide con el detalle
    if fuente.get("americas"):
        return [], "region"
    if (a.get("remoto") or es_remoto(base)) and (a.get("detalle") or a.get("descripcion")):
        return [], "remoto_fuera"
    return [], None


def publicadas_de(filas):
    """Filas de Vacantes publicadas en la web, con lo que calidad.py necesita para buscarlas en su fuente."""
    out = []
    for f in filas:
        if f.get("estado") not in calidad.PUBLICADAS:
            continue
        i = (f.get("id_unica") or "").strip()
        pre, resto = i.split(":", 1) if ":" in i else ("", i)
        pre = ALIAS_PREFIJO.get(pre.lower(), pre.lower())
        out.append(dict(f, prefijo=pre, clave=clave(pre, resto) if pre else None, url_norm=url_norm(f.get("url")),
                        titulo=f.get("titulo"), empresa=f.get("empresa")))
    return out


def correr_fuente(f):
    try:
        avisos = f["leer"]() or []
        return f, avisos, None
    except FalloFuente as e:
        return f, [], str(e)
    except Exception as e:
        return f, [], "error del lector: %s: %s" % (type(e).__name__, str(e)[:150])


def completar(par):
    f, a = par
    det = a.pop("detalle", None)
    if det:
        try:
            det(a)
        except Exception as e:
            a["error_detalle"] = str(e)[:120]
    if not a.get("cierre"):  # muchos lectores no traen cierre: se busca en el texto, solo con frase clara y si no ha pasado
        cierre = cierre_claro(a.get("descripcion"))
        if cierre and cierre >= hoy().isoformat():
            a["cierre"] = cierre
    return f, a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--onu", action="store_true", help="procesar el bloque ONU aunque sea de mañana")
    ap.add_argument("--sin-onu", action="store_true")
    ap.add_argument("--solo", default="")
    ap.add_argument("--sin-notion", action="store_true")
    ap.add_argument("--hilos", type=int, default=12)
    args = ap.parse_args()

    ahora = datetime.now(CHILE)
    tarde = ahora.hour >= 12
    con_onu = (tarde or args.onu) and not args.sin_onu
    solo = {s.strip() for s in args.solo.split(",") if s.strip()}

    fuentes = [f for f in FUENTES if (not solo or f["prefijo"] in solo)]
    if not solo:
        fuentes = [f for f in fuentes if con_onu or not f.get("onu")]

    # La ficha técnica de Notion manda: si una fuente no está "En el radar", no se lee.
    omitidas, aviso_ficha, ficha = [], None, None
    if not args.sin_notion:
        try:
            ficha = notion.leer_ficha()
        except Exception as e:
            aviso_ficha = "No pude leer la ficha técnica (%s): se revisaron todas las fuentes del programa." % str(e)[:80]
    if ficha:
        por_prefijo = {}
        for fila in ficha:
            for p in fila["prefijos"]:
                por_prefijo.setdefault(p, fila)
        activas = []
        for f in fuentes:
            fila = por_prefijo.get(f["prefijo"])
            if fila and fila["estado"] != "En el radar":
                omitidas.append("%s (%s)" % (f["nombre"], fila["estado"]))
            else:
                activas.append(f)
        fuentes = activas

    # 1. Lo que ya existe en Notion
    if args.sin_notion:
        conocidas, aviso_notion = Conocidas([]), "Sin comparar con Notion (modo prueba)."
    else:
        try:
            filas = notion.leer_conocidas()
            conocidas, aviso_notion = Conocidas(filas), None
        except Exception as e:
            print("ERROR: no pude leer Notion (%s). No genero candidatas para no duplicar." % e)
            os.makedirs(SALIDA, exist_ok=True)
            json.dump({"error": "notion", "detalle": str(e)}, open(os.path.join(SALIDA, "candidatas.json"), "w"))
            sys.exit(2)

    # 2. Leer fuentes en paralelo
    with ThreadPoolExecutor(args.hilos) as ex:
        resultados = list(ex.map(correr_fuente, fuentes))

    estado, pendientes = [], []
    leidas = {}  # para la revisión de calidad: lo que hoy está en cada fuente leída sin error
    for f, avisos, err in resultados:
        if not err and avisos:
            lista = leidas.setdefault(f["prefijo"], {"claves": set(), "urls": set()})
            for a in avisos:
                for x in (a.get("id"), a.get("ref")):
                    if x:
                        lista["claves"].add(clave(f["prefijo"], x))
                if a.get("url"):
                    lista["urls"].add(url_norm(a["url"]))
        e = {"fuente": f["nombre"], "prefijo": f["prefijo"], "total": len(avisos), "error": err,
             "fuera": 0, "antiguas": 0, "duplicadas": 0, "candidatas": 0, "cerradas": 0}
        estado.append(e)
        for a in avisos:
            if not a.get("id") or not a.get("url"):
                e["fuera"] += 1
                continue
            if excluido(a.get("titulo")):
                e["fuera"] += 1
                continue
            if f.get("clave") == "ref" and a.get("ref"):
                a["clave_id"] = a["ref"]
            paises, motivo = ubicar(a, f)
            if motivo is None:
                e["fuera"] += 1
                continue
            a["paises"] = paises
            a["motivo_ubicacion"] = motivo
            d = dias_desde(a.get("publicado"))
            if d is not None and d > DIAS_MAX and not a.get("fecha_aprox"):
                e["antiguas"] += 1
                continue
            if d is not None and a.get("fecha_aprox") and d > 60:
                e["antiguas"] += 1
                continue
            dup = conocidas.ya_existe(f, a)
            if dup:
                e["duplicadas"] += 1
                continue
            pendientes.append((f, a))

    # WWF SmartRecruiters: un mismo refNumber en varios países = una vacante
    agrupadas, vistos = [], {}
    for f, a in pendientes:
        if f.get("clave") == "ref" and a.get("clave_id"):
            k = (f["prefijo"], a["clave_id"])
            if k in vistos:
                otro = vistos[k]
                otro["paises"] = list(dict.fromkeys((otro.get("paises") or []) + (a.get("paises") or [])))
                continue
            vistos[k] = a
        agrupadas.append((f, a))

    # 3. Detalles solo de las que pasaron
    with ThreadPoolExecutor(args.hilos) as ex:
        completas = list(ex.map(completar, agrupadas))

    candidatas = []
    for f, a in completas:
        e = next(x for x in estado if x["prefijo"] == f["prefijo"] and x["fuente"] == f["nombre"])
        if re.search(r"HTTP (404|410)", a.get("error_detalle") or ""):
            e["cerradas"] += 1  # el aviso ya no existe
            continue
        if a.get("motivo_ubicacion") == "remoto_fuera":  # nunca por países sueltos del texto: solo por quién puede postular
            frase = acepta_latam(a.get("descripcion"))
            if not frase:
                e["fuera"] += 1
                continue
            a["nota_radar"] = "Remota: en la lista figura en otro país, pero el aviso dice: " + frase
        elif not a.get("paises"):
            p2 = paises_en(" ".join(filter(None, [a.get("ubicacion"), a.get("titulo"), (a.get("descripcion") or "")[:1500]])))
            if p2:
                a["paises"], a["motivo_ubicacion"] = p2, "latam"
            elif re.search(r"\bnational\b|\bnacional\b", norm(a.get("titulo"))):
                e["fuera"] += 1  # consultoría nacional de un país fuera de LATAM
                continue
            elif a.get("motivo_ubicacion") == "revisar" and not remoto_sin_lugar(a.get("lugar") or ""):
                e["fuera"] += 1  # ni la lista ni el detalle muestran un lugar LATAM
                continue
            elif a.get("motivo_ubicacion") in ("remoto", "revisar") and a.get("lugar") and not remoto_sin_lugar(re.sub(r"\((remote|hybrid|on.?site)\)", "", a["lugar"], flags=re.I)):
                e["fuera"] += 1  # el detalle muestra un lugar concreto fuera de LATAM
                continue
        d = dias_desde(a.get("publicado"))
        if d is not None and d > DIAS_MAX:
            e["antiguas"] += 1
            continue
        if a.get("cierre") and a["cierre"] < hoy().isoformat():
            e["cerradas"] += 1
            continue
        if conocidas.ya_existe(f, a):  # el detalle pudo cambiar título o link
            e["duplicadas"] += 1
            continue
        if f.get("verificar_link"):
            codigo = estado_http(a["url"])
            if codigo != 200:
                a["alerta"] = "link responde %s" % codigo
        k = clave(f["prefijo"], a.get("clave_id") or a["id"])
        if any(c["id_unica"] == k for c in candidatas):
            continue
        empresa = a.get("empresa") or f["empresa"]
        if f["prefijo"] == "bid":  # regla de nombres del BID
            t = (a.get("titulo") or "").lower()
            empresa = "BID Invest" if "idb invest" in t or "bid invest" in t else "BID Lab" if "idb lab" in t or "bid lab" in t else "BID (IDB)"
        e["candidatas"] += 1
        modalidad, razon = modalidad_sugerida(a.get("titulo"), a.get("ubicacion"), a.get("descripcion"), a.get("remoto"), a.get("paises"))
        candidatas.append({
            "id_unica": clave(f["prefijo"], a.get("clave_id") or a["id"]),
            "fuente": f["nombre"],
            "vacante": (a.get("titulo") or "").strip(),
            "empresa": empresa,
            "tipo_organizacion": f["tipo"],
            "vertical_sugerida": f["vertical"],
            "link": a["url"],
            "paises": a.get("paises") or [],
            "region_sugerida": region_de(a.get("paises")),
            "ubicacion_original": (a.get("ubicacion") or "")[:300],
            "motivo_ubicacion": a.get("motivo_ubicacion"),
            "publicacion": a.get("publicado"),
            "publicacion_aproximada": bool(a.get("fecha_aprox")),
            "deadline": a.get("cierre"),
            "posible_no_empleo": tipo_dudoso(a),
            "sin_link_propio": bool(a.get("sin_link_propio")),
            "agregador": bool(f.get("agregador")),
            "alerta": a.get("alerta") or a.get("error_detalle"),
            "nota_radar": a.get("nota_radar"),
            "extra": a.get("extra"),
            "modalidad_sugerida": modalidad,
            "modalidad_razon": razon,
            "pistas_modalidad": pistas_modalidad(a.get("ubicacion"), a.get("descripcion")),
            "descripcion": (a.get("descripcion") or "")[:2500],
        })

    # 4. Páginas vigiladas (texto libre): solo lo nuevo desde la corrida anterior
    pag_activas = None
    if ficha:
        fuera = {x["nombre"] for x in ficha if x["estado"] == "Fuera"}
        pag_activas = {p[0] for p in vigilancia.PAGINAS if p[0] not in fuera}
    if solo:
        cambios, errores_vig = [], []
    else:
        cambios, errores_vig = vigilancia.revisar(os.path.join(SALIDA, "vigilancia.json"), pag_activas)

    # 5. Revisión de calidad de las publicadas (calidad.py; Claude la revisa en el paso 4b de INSTRUCCIONES-CLAUDE.md)
    revision = None
    if not args.sin_notion and not solo:
        try:
            revision = calidad.revisar(publicadas_de(filas), leidas, excluido, hoy(), not tarde, saltar_prefijos=set(FUENTES_MAC), ficha=ficha)
        except Exception as e:  # noqa: BLE001
            revision = {"error": "%s: %s" % (type(e).__name__, str(e)[:150])}

    # 6. Guardar
    os.makedirs(SALIDA, exist_ok=True)
    # Las que GitHub no puede abrir y ya se leen desde la Mac no cuentan como caídas (6.8 del mapa, 21/12/2026).
    desde_mac = [e for e in estado if e["error"] and e["prefijo"] in FUENTES_MAC]
    desde_mac_pag = [x for x in errores_vig if x["fuente"] in PAGINAS_MAC]
    caidas = [e for e in estado if e["error"] and e["prefijo"] not in FUENTES_MAC]
    errores_vig_reales = [x for x in errores_vig if x["fuente"] not in PAGINAS_MAC]
    n_mac = len(desde_mac) + len(desde_mac_pag)
    vacias = [e for e in estado if not e["error"] and e["total"] == 0]
    resumen = {
        "fecha": ahora.strftime("%Y-%m-%d %H:%M"), "bloque_onu": "procesado" if con_onu else "omitido (mañana)",
        "fuentes_revisadas": len(estado), "fuentes_caidas": len(caidas), "se_leen_desde_la_mac": n_mac, "conocidas_en_notion": conocidas.n,
        "candidatas": len(candidatas), "aviso_notion": aviso_notion, "aviso_ficha": aviso_ficha,
        "omitidas_por_ficha": omitidas, "paginas_con_cambios": len(cambios),
        "calidad_sospechosas": (revision or {}).get("total_sospechosas"),
    }
    json.dump({"resumen": resumen, "candidatas": candidatas, "paginas_con_cambios": cambios, "fuentes": estado,
               "paginas_con_error": errores_vig, "calidad": revision},
              open(os.path.join(SALIDA, "candidatas.json"), "w"), ensure_ascii=False, indent=1)

    lineas = ["# Corrida del Radar %s" % resumen["fecha"], "",
              "- Fuentes revisadas: %d · caídas: %d · bloque ONU: %s" % (len(estado), len(caidas), resumen["bloque_onu"]),
              "- Vacantes ya conocidas en Notion: %d" % conocidas.n,
              "- **Candidatas nuevas para revisar: %d**" % len(candidatas), ""]
    if aviso_notion:
        lineas += ["> " + aviso_notion, ""]
    if aviso_ficha:
        lineas += ["> " + aviso_ficha, ""]
    if cambios:
        lineas += ["## Páginas vigiladas con novedades: %d" % len(cambios), ""] + ["- %s (%d líneas nuevas)" % (c["fuente"], len(c["lineas_nuevas"])) for c in cambios] + [""]
    if errores_vig_reales:
        lineas += ["## Páginas vigiladas con error", ""] + ["- %s: %s" % (x["fuente"], x["error"]) for x in errores_vig_reales] + [""]
    if revision:
        if revision.get("error"):
            lineas += ["## Revisión de calidad", "", "> No pude hacerla: " + revision["error"], ""]
        else:
            lineas += ["## Revisión de calidad: %d sospechosas de %d publicadas" % (revision["total_sospechosas"], revision["publicadas"]), ""]
            lineas += ["- %s (%s): %s" % (x["vacante"], x["empresa"], ", ".join(x["motivos"])) for x in revision["sospechosas"]] + [""]
    if omitidas:
        lineas += ["## Fuentes omitidas por su Estado en la ficha", ""] + ["- " + x for x in omitidas] + [""]
    if caidas:
        lineas += ["## Fuentes caídas", ""] + ["- %s: %s" % (e["fuente"], e["error"]) for e in caidas] + [""]
    if n_mac:
        lineas += ["## Se leen desde la Mac", "", "- %d, normal (GitHub no las puede abrir; la tarea de la Mac las lee lunes y jueves)" % n_mac, ""]
    if vacias:
        lineas += ["## Fuentes con 0 avisos (normal en algunas; revisar si se repite)", ""] + ["- " + e["fuente"] for e in vacias] + [""]
    lineas += ["## Conteo por fuente", "", "| Fuente | Total | Fuera de LATAM | Antiguas | Ya cargadas | Cerradas | Candidatas |",
               "|---|---|---|---|---|---|---|"]
    for e in sorted(estado, key=lambda x: -x["candidatas"]):
        lineas.append("| %s | %s | %d | %d | %d | %d | %d |" % (e["fuente"], ("Mac" if e["prefijo"] in FUENTES_MAC else "caída") if e["error"] else e["total"], e["fuera"],
                                                             e["antiguas"], e["duplicadas"], e["cerradas"], e["candidatas"]))
    open(os.path.join(SALIDA, "informe.md"), "w").write("\n".join(lineas) + "\n")

    print("\n".join(lineas[:6]))
    print("Archivo: radar/salida/candidatas.json")


if __name__ == "__main__":
    main()
