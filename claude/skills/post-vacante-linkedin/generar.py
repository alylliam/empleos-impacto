#!/usr/bin/env python3
"""Genera las piezas de LinkedIn de Empleos con Impacto LATAM (diseño aprobado el 2/12/2026).

Uso:
  python3 generar.py entrada.json --formato carrusel|lista|post|organizaciones [--grupo nuevas|cierran]
                     [--fecha AAAA-MM-DD] [--salida carpeta] [--lugar "Brasil"] [--idioma es|pt]

entrada.json es una lista de vacantes con los campos de Notion, copiados tal cual:
  titulo, organizacion, pais (lista), region, modalidad, vertical (lista),
  idiomas (lista), cierre (AAAA-MM-DD o null), link
Opcionales: complemento (el final del titulo que va en cursiva, con las mismas
palabras), salario (solo si la vacante lo publica).

Formatos:
  carrusel -> portada + una slide por vacante + slide final, en PDF y PNG, y el texto del post
  lista    -> lista en slides (hasta 4 vacantes por slide, fondo pergamino, sin banderas) + slide final
              para que nos sigan, en PNG sueltos, y su texto (Lily, 18/12/2026)
  post     -> una imagen suelta por vacante con su texto (una carpeta por vacante)
  organizaciones -> "Organizaciones de la región que quizás no conoces": una slide por tema con la foto
              del tema en el sitio y hasta 4 organizaciones, + slide final, y su texto (Lily, 21/12/2026).
              Cada vacante lleva además que_hace: qué hace la organización, en pocas palabras
  recien   -> post diario "Recién publicadas": el texto por la consola y, con --imagen ruta.png, su imagen
              de una sola slide (Lily, 22/12/2026)
Grupos (carrusel y lista):
  nuevas   -> portada y cierre en verde
  cierran  -> portada y cierre en pergamino ("cierran esta semana")

Diseño: fondos pergamino y verde (sin fondo navy desde el 22/12/2026, Lily); títulos en IBM Plex Serif y datos en
Familjen Grotesk; el tema va en una pastilla de color y los datos toman ese
color; la fecha de cierre resalta en navy.
"""
import argparse, datetime as dt, html, itertools, json, os, re, shutil, subprocess, sys, tempfile, unicodedata
from urllib.parse import quote

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
if not os.path.exists(CHROME):  # en GitHub (Linux), donde se dibuja la imagen diaria de "Recién publicadas"
    CHROME = shutil.which("google-chrome") or shutil.which("chromium") or CHROME
AQUI = os.path.dirname(os.path.abspath(__file__))
# generar.py vive en repo/claude/skills/post-vacante-linkedin (GitHub); el proyecto es la carpeta que contiene repo/.
PROYECTO = os.path.abspath(os.path.join(os.path.realpath(AQUI), "..", "..", "..", ".."))

NAVY, VERDE, PERG = "#1B2A41", "#0E6655", "#F3ECDD"
def leer_colores_del_sitio():
    """Color de la pastilla de cada tema (texto siempre navy). No hay copia aquí:
    se leen de ESTILO_TEMA en site/index.html, el único lugar de los colores (19/12/2026)."""
    sitio = os.path.join(os.path.realpath(AQUI), "..", "..", "..", "site", "index.html")
    try:
        with open(sitio, encoding="utf-8") as f:
            bloque = re.search(r"const ESTILO_TEMA = \{(.*?)\n\s*\};", f.read(), re.S).group(1)
        colores = dict(re.findall(r"'([^']+)':\s*\{\s*color:\s*'(#[0-9A-Fa-f]{6})'", bloque))
        if not colores:
            raise ValueError("sin colores")
        return colores
    except (OSError, AttributeError, ValueError):
        sys.exit(f"No encontré los colores de los temas en {os.path.abspath(sitio)} (ESTILO_TEMA). "
                 "Revisa que la carpeta repo esté completa; no se armaron imágenes.")

PASTILLA = leer_colores_del_sitio()
NEUTRA = "#E2D9C6"  # si la vacante no tiene un tema conocido
MESES = {"es": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
                 "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
         "pt": ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
                "agosto", "setembro", "outubro", "novembro", "dezembro"]}
DIAS = {"es": ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"],
        "pt": ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado", "Domingo"]}

# Idioma de las piezas (--idioma). Solo se traducen las etiquetas: el título de la
# vacante y la organización se copian siempre tal cual.
IDIOMA = "es"
VALORES_PT = {  # etiquetas que vienen de Notion en español
    "Naturaleza": "Natureza", "Desarrollo Social": "Desenvolvimento Social", "Finanzas": "Finanças",
    "Español": "Espanhol", "Inglés": "Inglês", "Portugués": "Português", "Francés": "Francês",
    "Árabe": "Árabe", "Otro": "Outro",
    "Colombia": "Colômbia", "Perú": "Peru", "España": "Espanha", "Panamá": "Panamá",
    "República Dominicana": "República Dominicana", "Haití": "Haiti", "Belice": "Belize",
    "Trinidad y Tobago": "Trinidad e Tobago", "Granada": "Granada",
    "Centroamérica": "América Central", "Sudamérica": "América do Sul", "Caribe": "Caribe",
    "LATAM": "América Latina", "Américas": "Américas", "Global": "Global",
}
PREP_PT = {  # "5 vagas no Brasil", "na Colômbia"…
    "Brasil": "no", "México": "no", "Peru": "no", "Chile": "no", "Equador": "no", "Paraguai": "no",
    "Uruguai": "no", "Panamá": "no", "Haiti": "no", "Caribe": "no",
    "Colômbia": "na", "Argentina": "na", "Bolívia": "na", "Venezuela": "na", "Guatemala": "na",
    "Costa Rica": "na", "Nicarágua": "na", "América Central": "na", "América do Sul": "na",
    "América Latina": "na", "Jamaica": "na",
}


# Banderas (Lily, 15/12/2026): van en la portada de los carruseles por país y en
# cada pastilla de país. Se dibujan con la fuente de emoji del Mac (no van en el texto del post).
ISO = {
    "Argentina": "AR", "Belice": "BZ", "Bolivia": "BO", "Brasil": "BR", "Chile": "CL", "Colombia": "CO",
    "Costa Rica": "CR", "Cuba": "CU", "Ecuador": "EC", "El Salvador": "SV", "Guatemala": "GT",
    "Guyana": "GY", "Suriname": "SR", "Haití": "HT", "Honduras": "HN", "Jamaica": "JM", "México": "MX", "Nicaragua": "NI",
    "Panamá": "PA", "Paraguay": "PY", "Perú": "PE", "República Dominicana": "DO", "Surinam": "SR", "Curaçao": "CW",
    "Trinidad y Tobago": "TT", "Uruguay": "UY", "Venezuela": "VE", "Barbados": "BB", "Bahamas": "BS",
    "Granada": "GD", "Dominica": "DM", "Santa Lucía": "LC", "San Vicente y las Granadinas": "VC",
    "Antigua y Barbuda": "AG", "San Cristóbal y Nieves": "KN", "Puerto Rico": "PR", "España": "ES",
    "Estados Unidos": "US", "Canadá": "CA",
}


def bandera(pais, clase="flag"):
    c = ISO.get(pais or "")
    if not c:
        return ""
    return f'<span class="{clase}">{"".join(chr(0x1F1E6 + ord(x) - 65) for x in c)}</span>'


def L(es, pt):
    """Texto fijo según el idioma elegido."""
    return pt if IDIOMA == "pt" else es


def tr(x):
    """Traduce una etiqueta de Notion (tema, idioma, país, región). Nunca títulos ni organizaciones."""
    if IDIOMA == "pt" and x:
        return VALORES_PT.get(x, x)
    return x


def limpio(t):
    """Única transformación permitida: los guiones largos pasan a '-'."""
    return re.sub(r"\s*[–—]\s*", " - ", t or "").strip()


def e(t):
    return html.escape(limpio(t))


def fecha_txt(d, con_dia=False, anio_ref=None):
    s = f"{d.day} de {MESES[IDIOMA][d.month - 1]}"
    if anio_ref and d.year != anio_ref:
        s += f" de {d.year}"
    return f"{DIAS[IDIOMA][d.weekday()]}, {s}" if (con_dia and IDIOMA == "pt") else (
        f"{DIAS[IDIOMA][d.weekday()]} {s}" if con_dia else s)


def cierra_txt(d, anio_ref):
    return L("Cierra ", "Encerra em ") + fecha_txt(d, anio_ref=anio_ref)


def tema(v):
    for x in v.get("vertical") or []:
        if x in PASTILLA:
            return x
    return None


def ubicacion(v):
    return ", ".join(tr(p) for p in (v.get("pais") or [])) or tr(v.get("region") or "")


def palabras(t):
    return re.findall(r"\w+", (t or "").lower())


def partes_titulo(v):
    """Devuelve (principal, complemento). El complemento debe ser el final exacto del título."""
    t, c = limpio(v["titulo"]), limpio(v.get("complemento"))
    if not c:
        return t, ""
    pt, pc = palabras(t), palabras(c)
    if not pc or pt[-len(pc):] != pc:
        sys.exit(f"Error: 'complemento' no es el final del título.\n  titulo: {t}\n  complemento: {c}")
    # corta el título justo donde empieza el complemento (sin tocar las palabras)
    i = t.lower().rfind(c.lower())
    if i < 0:
        sys.exit(f"Error: 'complemento' debe copiarse tal cual del título.\n  titulo: {t}\n  complemento: {c}")
    return t[:i].rstrip(), t[i:]


def logo(fg, bg):
    return (f'<svg width="56" height="56" viewBox="0 0 48 48"><rect width="48" height="48" rx="12" fill="{bg}"/>'
            f'<path d="M14 31a10 10 0 0 1 20 0z" fill="{fg}"/>'
            f'<path d="M24 17V13M32 19.5L34.3 16.3M16 19.5L13.7 16.3M37.2 26.2L40.9 24.8M10.8 26.2L7.1 24.8M8 36h32" '
            f'stroke="{fg}" stroke-width="2.8" stroke-linecap="round"/></svg>')


CSS = f"""
@page{{size:1080px 1350px;margin:0}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:'Familjen Grotesk',sans-serif}}
.s{{width:1080px;height:1350px;position:relative;overflow:hidden;background:var(--bg);color:var(--fg);
   padding:92px 92px 84px;display:flex;flex-direction:column;page-break-after:always;break-after:page}}
.s:last-child{{page-break-after:auto;break-after:auto}}
.perg{{--bg:{PERG};--fg:{NAVY};--sub:#55607a;--line:rgba(27,42,65,.25)}}
.verde{{--bg:{VERDE};--fg:{PERG};--sub:#bcd8cf;--line:rgba(255,255,255,.25)}}
.top{{display:flex;justify-content:space-between;align-items:center;font-size:30px;font-weight:500}}
.marca{{display:flex;align-items:center;gap:16px}}
.pill{{border-radius:40px;padding:10px 28px;font-size:28px;font-weight:600;color:{NAVY};background:var(--p)}}
h1,.big,h3{{font-family:'IBM Plex Serif',serif}}
h1{{font-weight:600;line-height:1.08;letter-spacing:-.012em;margin-top:auto}}
h1 em{{font-style:italic;font-weight:400;color:var(--sub)}}
.org{{font-size:46px;margin-top:38px;font-weight:500}}
.datos{{margin-top:60px;display:flex;flex-wrap:wrap;gap:16px}}
.datos b{{background:var(--p);color:{NAVY};border-radius:16px;padding:18px 30px;font-size:40px;font-weight:500}}
.datos b.cierra{{background:{NAVY};color:{PERG};font-weight:600;box-shadow:0 0 0 4px var(--bg),0 0 0 7px {NAVY}}}
.pie{{margin-top:60px;padding-top:30px;border-top:2px solid var(--line);display:flex;justify-content:space-between;font-size:28px}}
.big{{font-size:150px;line-height:1;font-weight:600;letter-spacing:-.025em;margin-top:auto}}
.big em{{font-style:italic;font-weight:400}}
.perg .big em{{color:{VERDE}}}
.bajada{{font-size:42px;line-height:1.3;margin-top:40px;max-width:840px;color:var(--sub)}}
.url{{font-size:60px;font-weight:600;margin-top:40px}}
.flag{{font-family:'Apple Color Emoji';font-size:.95em;margin-right:12px;vertical-align:-.06em}}
.flag-big{{font-family:'Apple Color Emoji';font-size:150px;line-height:1;display:block;margin:auto 0 28px}}
.flag-big+.big{{margin-top:0}}
.foto{{position:absolute;top:0;right:0;width:780px;height:640px;object-fit:cover;
   clip-path:path('M 330 0 L 780 0 L 780 590 C 620 560 500 600 420 560 C 320 510 285 400 275 290 C 266 190 285 80 330 0 Z')}}
.credito{{position:absolute;top:22px;right:36px;font-size:20px;color:#fff;text-shadow:0 1px 4px rgba(0,0,0,.7)}}
.s>.top{{position:relative;z-index:1}}
.pills{{display:flex;flex-wrap:wrap;gap:12px;margin-top:56px}}
.pills .pill{{font-size:30px}}
.orgs{{padding:60px 80px 56px}}
.franja{{position:relative;margin:36px -80px 0;height:330px;flex:none}}
.franja img{{width:100%;height:100%;object-fit:cover;display:block}}
.sombra{{position:absolute;bottom:0;right:0;width:620px;height:150px;display:flex;align-items:flex-end;justify-content:flex-end;
   padding:0 24px 14px;color:#fff;font-size:21px;font-weight:500;text-shadow:0 1px 3px rgba(27,42,65,.6);
   background:radial-gradient(ellipse 100% 100% at 100% 100%,rgba(27,42,65,.88) 0%,rgba(27,42,65,.74) 35%,rgba(27,42,65,.3) 70%,rgba(27,42,65,0) 100%)}}
.orgs .titulo{{font-family:'IBM Plex Serif',serif;font-weight:600;font-size:62px;line-height:1.08;letter-spacing:-.02em;margin-top:34px}}
.orgs .titulo em{{font-weight:400;color:{VERDE}}}
.orgs .sub{{font-size:30px;margin-top:14px;color:var(--sub)}}
.orgs .sub b{{font-weight:600;color:{NAVY}}}
.orgs .filas{{margin-top:auto}}
.orgs .fila{{border-top:2px solid rgba(27,42,65,.22);padding:15px 0 16px;display:flex;justify-content:space-between;gap:30px;align-items:baseline}}
.orgs .nombre{{font-family:'IBM Plex Serif',serif;font-weight:600;font-size:34px;line-height:1.15}}
.orgs .que{{font-size:26px;line-height:1.3;margin-top:5px;color:var(--sub)}}
.orgs .cuantas{{font-size:27px;font-weight:600;color:{VERDE};white-space:nowrap}}
.orgs .pie{{margin-top:14px;padding-top:22px;font-size:26px}}
.recien{{--k:1;padding-top:70px}}
.recien .titulo{{font-size:80px;margin-top:36px}}
.recien .titulo em{{white-space:nowrap}}
.recien .sub{{font-size:32px}}
.recien .cuerpo{{margin:auto 0}}
.recien .fila{{position:relative;padding:calc(16px*var(--k)) 0 calc(18px*var(--k));gap:36px}}
.recien .franja-tema{{position:absolute;left:-80px;top:0;bottom:0;width:44px}}
.recien .nombre{{font-size:calc(34px*var(--k));text-wrap:balance}}
.recien .que{{font-size:calc(25px*var(--k))}}
.recien .que b{{font-weight:600;color:{NAVY}}}
.recien .cuantas{{font-size:25px}}
.lista{{--k:1;padding:70px 80px 56px;font-family:'Helvetica Neue',Arial,sans-serif}}
.lista .big{{font-family:Georgia,serif}}
.lista .titulo{{font-size:88px;line-height:1.06;margin-top:64px}}
.lista .dia{{font-size:36px;margin-top:26px;color:{VERDE};font-weight:500}}
.lista .cuerpo{{margin:auto 0}}
.lista .fila{{position:relative;padding:calc(29px*var(--k)) 0}}
.lista .fila i{{position:absolute;left:-80px;top:0;bottom:0;width:44px}}
.lista .nombre{{font-size:calc(42px*var(--k));line-height:1.2;font-weight:500;text-wrap:balance}}
.lista .datos-fila{{font-size:calc(30px*var(--k));margin-top:calc(12px*var(--k));color:var(--sub)}}
.barra{{position:absolute;left:0;top:0;bottom:0;width:44px;display:flex;flex-direction:column;gap:2px}}
.barra i{{flex:1}}
"""

FIT = """<script>
document.fonts.ready.then(()=>{document.querySelectorAll("h1.fit").forEach(h=>{
 const n=h.textContent.length;let fs=n<=40?116:n<=70?100:n<=100?86:n<=140?74:64;h.style.fontSize=fs+"px";
 while((h.scrollHeight>560||h.scrollWidth>h.clientWidth)&&fs>48){fs-=4;h.style.fontSize=fs+"px";}});});
</script>"""


def pagina(cuerpo):
    return (f'<!doctype html><html lang="{IDIOMA}"><meta charset="utf-8">'
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Serif:ital,wght@'
            '0,400;0,500;0,600;1,400&family=Familjen+Grotesk:wght@400;500;600&display=block">'
            f'<style>{CSS}</style><body>{cuerpo}{FIT}</body></html>')


def cabeza(fondo, derecha=""):
    fg, bg = (PERG, NAVY) if fondo == "perg" else (VERDE, PERG)
    return f'<div class="top"><div class="marca">{logo(fg, bg)}Empleos con Impacto LATAM</div>{derecha}</div>'


def pie():
    """Pie fijo de todas las imágenes (Lily, 22/12/2026): la frase a la izquierda y el sitio a la derecha."""
    frase = L("Todas las vacantes en un solo lugar", "Todas as vagas em um só lugar")
    return f'<div class="pie"><span>{frase}</span><span>empleosconimpacto.com</span></div>'


def pills(vs):
    temas = []
    for v in vs:
        t = tema(v)
        if t and t not in temas:
            temas.append(t)
    return '<div class="pills">' + "".join(
        f'<span class="pill" style="--p:{PASTILLA[t]}">{tr(t)}</span>' for t in temas) + "</div>"


def slide_vacante(v, anio):
    t = tema(v)
    p = PASTILLA.get(t, NEUTRA)
    pastilla = f'<div class="pill">{tr(t)}</div>' if t else ""
    principal, comp = partes_titulo(v)
    h1 = html.escape(principal) + (f" <em>{html.escape(comp)}</em>" if comp else "")
    # Una pastilla por país (o la región si no hay país).
    # Cada país lleva su bandera (Lily, 15/12/2026); la región, no.
    paises = list(v.get("pais") or [])
    chips = "".join(f"<b>{bandera(x)}{e(tr(x))}</b>" for x in paises) or (
        f"<b>{e(tr(v['region']))}</b>" if v.get("region") else "")
    datos = [v.get("modalidad"), " · ".join(tr(x) for x in (v.get("idiomas") or [])), v.get("salario")]
    chips += "".join(f"<b>{e(x)}</b>" for x in datos if x)
    if v.get("cierre"):
        chips += f'<b class="cierra">{cierra_txt(dt.date.fromisoformat(v["cierre"]), anio)}</b>'
    return (f'<div class="s perg" style="--p:{p}">{cabeza("perg", pastilla)}'
            f'<h1 class="fit">{h1}</h1><div class="org">{e(v["organizacion"])}</div>'
            f'<div class="datos">{chips}</div>{pie()}</div>')


def fin_semana(vs, fecha):
    cierres = [dt.date.fromisoformat(v["cierre"]) for v in vs if v.get("cierre")]
    return max(cierres) if cierres else fecha + dt.timedelta(days=6 - fecha.weekday())


def portada(vs, grupo, fecha, lugar=None, tema_portada=None, foto=None, credito=None):
    n = len(vs)
    uno = n == 1
    vacantes = L("vacante" if uno else "vacantes", "vaga" if uno else "vagas")
    if tema_portada:  # carrusel temático: "5 vacantes / remotas desde LATAM"
        titulo = f"{n} {vacantes}<br><em>{e(tema_portada)}</em>"
        bajada = fecha_txt(fecha, con_dia=True)
        fondo = "perg" if grupo == "cierran" else "verde"
    elif lugar:
        lug = tr(lugar)
        prep = L("en", PREP_PT.get(lug, "em"))
        titulo = f"{n} {vacantes}<br><em>{prep} {e(lug)}</em>"
        bajada = fecha_txt(fecha, con_dia=True)
        fondo = "perg" if grupo == "cierran" else "verde"
    elif grupo == "cierran":
        verbo = L("cierra" if uno else "cierran", "encerra" if uno else "encerram")
        titulo = f"{n} {vacantes}<br><em>{verbo} {L('esta semana', 'esta semana')}</em>"
        fin = fin_semana(vs, fecha)
        if fin == fecha:
            bajada = fecha_txt(fecha, con_dia=True)
        elif fin.month == fecha.month and fin.year == fecha.year:
            bajada = L(f"Del {fecha.day} al {fecha_txt(fin)}", f"De {fecha.day} a {fecha_txt(fin)}")
        else:
            bajada = L(f"Del {fecha_txt(fecha)} al {fecha_txt(fin)}", f"De {fecha_txt(fecha)} a {fecha_txt(fin)}")
        fondo = "perg"
    else:
        nuevas = L("nueva" if uno else "nuevas", "nova" if uno else "novas")
        titulo = f"{n} {vacantes}<br><em>{nuevas}</em>"
        bajada = fecha_txt(fecha, con_dia=True)
        fondo = "verde"
    flag = bandera(lugar, "flag-big") if lugar else ""
    # Foto de la portada (Lily, 15/12/2026): arriba a la derecha con borde curvo y su crédito.
    if foto:
        flag = (f'<img class="foto" src="file://{html.escape(os.path.abspath(foto))}">'
                + (f'<div class="credito">{L("Foto", "Foto")}: {e(credito)}</div>' if credito else "") + flag)
    return (f'<div class="s {fondo}">{cabeza(fondo)}{flag}<div class="big">{titulo}</div>'
            f'<div class="bajada">{bajada}</div>{pills(vs)}{pie()}</div>')


def final(grupo):
    # Lily, 12/12/2026: sin "Revisa la fecha de cierre..." y con "vacante" al final
    siguenos = L("Síguenos para no perderte ninguna vacante.", "Siga-nos para não perder nenhuma vaga.")
    if grupo == "cierran":
        titulo = L("Aún estás<br><em>a tiempo</em>", "Ainda dá<br><em>tempo</em>")
        bajada = siguenos
    else:
        titulo = L("Encuentra<br><em>la tuya</em>", "Encontre<br><em>a sua</em>")
        bajada = siguenos  # sin la frase de los filtros en ningún carrusel (Lily, 9/12/2026)
    fondo = "perg" if grupo == "cierran" else "verde"
    return (f'<div class="s {fondo}">{cabeza(fondo)}<div class="big">{titulo}</div>'
            f'<div class="url">empleosconimpacto.com</div><div class="bajada">{bajada}</div>'
            f'{pie()}</div>')


# ---------- lista en slides (Lily, 23/12/2026) ----------
AJUSTE_LISTA = """<script>
document.fonts.ready.then(()=>{const s=document.querySelector(".lista"),f=s.querySelector(".cuerpo"),d=s.querySelector(".dia");let k=1;
 while((s.scrollHeight>1350||f.offsetTop-d.offsetTop-d.offsetHeight<44)&&k>.6){k-=.02;s.style.setProperty("--k",k);}});
</script>"""


def cierre(v):
    return dt.date.fromisoformat(v["cierre"]) if v.get("cierre") else None


def un_solo_dia(vs):
    """La fecha de cierre si todas cierran el mismo día; si no, None."""
    dias = {cierre(v) for v in vs}
    return dias.pop() if len(dias) == 1 else None


def repartir(vs, grupo):
    """Reparte las vacantes en slides sin cambiar el orden. El número de slides depende solo de cuántas vacantes hay
    (1 a 4: 1; 5 a 8: 2; 9 a 10: 3), nunca de cuántos días de cierre. En "cierran", entre los repartos posibles
    se elige el que deja más slides con un solo día; después, el más parejo. Ninguna slide queda con una sola vacante."""
    n = len(vs)
    partes = -(-n // 4)
    opciones = []
    for cortes in itertools.combinations(range(1, n), partes - 1):
        bordes = [0, *cortes, n]
        grupos = [vs[a:b] for a, b in zip(bordes, bordes[1:])]
        tamanos = [len(x) for x in grupos]
        if max(tamanos) <= 4 and (min(tamanos) > 1 or n == 1):
            mezcladas = sum(un_solo_dia(x) is None for x in grupos) if grupo == "cierran" else 0
            opciones.append((mezcladas, max(tamanos) - min(tamanos), [-t for t in tamanos], grupos))
    return min(opciones, key=lambda o: o[:3])[3]


def dias_de_cierre(vs):
    """La línea bajo el título: "Hasta el jueves 31 de diciembre" o, si hay varios días, "Del martes 29 al jueves 31 de diciembre"."""
    dias = sorted({cierre(v) for v in vs if cierre(v)})
    if not dias:
        return ""
    a, b = dias[0], dias[-1]
    nombre = lambda d: DIAS[IDIOMA][d.weekday()].lower()
    fin = f"{nombre(b)} {fecha_txt(b)}"
    if a == b:
        return L("Hasta el ", "Até ") + fin
    ini = f"{nombre(a)} {a.day}" if (a.month, a.year) == (b.month, b.year) else f"{nombre(a)} {fecha_txt(a)}"
    return L(f"Del {ini} al {fin}", f"De {ini} a {fin}")


def lista(vs, grupo, fecha):
    """Lista en slides (Lily, 18/12/2026; diseño liviano desde el 23/12/2026): hasta 4 vacantes por slide, en pergamino,
    con la letra que se ve en el boletín (Georgia y Helvetica) y una franja continua con el color del tema.
    En "cierran", si todas las de la slide cierran el mismo día, la fecha va una sola vez arriba; si no, arriba van
    los días que abarca y cada vacante lleva su fecha. Al final, una slide de cierre. Devuelve la lista de slides."""
    uno = len(vs) == 1
    if grupo == "cierran":
        titulo = L("Vacante que<br><em>cierra esta semana</em>" if uno else "Vacantes que<br><em>cierran esta semana</em>",
                   "Vaga que<br><em>encerra esta semana</em>" if uno else "Vagas que<br><em>encerram esta semana</em>")
        ultimo = L("Aún estás<br><em>a tiempo</em>", "Ainda dá<br><em>tempo</em>")
    else:
        titulo = L("Vacante<br><em>nueva</em>" if uno else "Vacantes<br><em>nuevas</em>", "Vaga<br><em>nova</em>" if uno else "Vagas<br><em>novas</em>")
        ultimo = L("Encuentra<br><em>la tuya</em>", "Encontre<br><em>a sua</em>")
    slides = []
    for parte in repartir(vs, grupo):
        dia = dias_de_cierre(parte) if grupo == "cierran" else fecha_txt(fecha, con_dia=True)
        fecha_por_fila = grupo != "cierran" or un_solo_dia(parte) is None
        filas = []
        for v in parte:
            datos = [e(v["organizacion"]), e(ubicacion(v)), e(tr(v.get("modalidad") or ""))]
            if fecha_por_fila and cierre(v):
                datos.append(cierra_txt(cierre(v), None if grupo == "cierran" else fecha.year))
            filas.append(f'<div class="fila"><i style="background:{PASTILLA.get(tema(v), NEUTRA)}"></i>'
                         f'<div class="nombre">{e(v["titulo"])}</div>'
                         f'<div class="datos-fila">{" · ".join(x for x in datos if x)}</div></div>')
        slides.append(f'<div class="s perg lista">{cabeza("perg")}<div class="big titulo">{titulo}</div>'
                      f'<div class="dia">{dia}</div><div class="cuerpo">{"".join(filas)}</div>{pie()}</div>{AJUSTE_LISTA}')
    barra = "".join(f'<i style="background:{c}"></i>' for c in PASTILLA.values())
    slides.append(f'<div class="s perg lista"><div class="barra">{barra}</div>{cabeza("perg")}<div class="big">{ultimo}</div>'
                  f'<div class="url" style="margin-bottom:auto">empleosconimpacto.com</div>{pie()}</div>')
    return slides


# ---------- recién publicadas (Lily, 22/12/2026) ----------
AJUSTE_RECIEN = """<script>
document.fonts.ready.then(()=>{const s=document.querySelector(".recien"),f=s.querySelector(".cuerpo");let k=1;s.style.setProperty("--k",k);
 while((s.scrollHeight>1350||f.offsetTop-s.querySelector(".sub").offsetTop<70)&&k>.6){k-=.02;s.style.setProperty("--k",k);}});
</script>"""


def filas_vacantes(vs, fecha):
    """Una fila por vacante, con el tema a la derecha y su color en la franja izquierda ("Recién publicadas")."""
    filas = []
    for v in vs:
        t = tema(v)
        lugar = ", ".join(e(tr(p)) for p in (v.get("pais") or [])) or e(tr(v.get("region") or ""))
        meta = [lugar, e(tr(v.get("modalidad") or ""))]
        if v.get("cierre"):
            meta.append(cierra_txt(dt.date.fromisoformat(v["cierre"]), fecha.year))
        filas.append(
            f'<div class="fila"><div class="franja-tema" style="background:{PASTILLA.get(t, NEUTRA)}"></div>'
            f'<div><div class="nombre">{e(v["titulo"])}</div><div class="que"><b>{e(v["organizacion"])}</b><br>'
            f'{" · ".join(x for x in meta if x)}</div></div><div class="cuantas">{tr(t) if t else ""}</div></div>')
    return "".join(filas)


def recien(vs, fecha):
    """La imagen del post diario: una sola slide en pergamino, con líneas finas, el tema escrito a la derecha y su color
    en una franja lisa pegada al borde izquierdo. Sin pastillas, cuadros ni degradados (Lily: "se ve muy IA").
    Si los títulos son largos, la letra de la lista se achica sola hasta que todo entre."""
    n = len(vs)
    cuantas = f'{n} {L("vacante" if n == 1 else "vacantes", "vaga" if n == 1 else "vagas")}'
    return (f'<div class="s perg orgs recien">{cabeza("perg")}'
            f'<div class="titulo">{L("Recién <em>publicadas</em>", "Recém <em>publicadas</em>")}</div>'
            f'<div class="sub"><b>{fecha_txt(fecha, con_dia=True)}</b> · {cuantas}</div>'
            f'<div class="cuerpo">{filas_vacantes(vs, fecha)}</div>'
            f'{pie()}</div>{AJUSTE_RECIEN}')


# ---------- organizaciones que quizás no conoces (Lily, 21/12/2026) ----------
ENCUADRE = {"naturaleza-momoto.jpg": "center 35%", "uros.jpg": "center 55%"}  # qué franja de la foto se ve; si no está, el centro


def foto_del_tema(t):
    """(ruta, crédito) de la foto del tema. No hay copia aquí: la foto sale de ESTILO_TEMA y el crédito de CREDITOS.md."""
    sitio = os.path.join(os.path.realpath(AQUI), "..", "..", "..", "site")
    with open(os.path.join(sitio, "index.html"), encoding="utf-8") as f:
        m = re.search(r"'" + re.escape(t) + r"':\s*\{[^}]*foto:\s*'([^']+)'", f.read())
    if not m:
        sys.exit(f"Error: el tema '{t}' no tiene foto en ESTILO_TEMA (site/index.html).")
    ruta = os.path.abspath(os.path.join(sitio, m.group(1)))
    with open(os.path.join(sitio, "fotos", "CREDITOS.md"), encoding="utf-8") as f:
        for fila in f:
            c = [x.strip() for x in fila.strip().strip("|").split("|")]
            if len(c) == 4 and c[0] == os.path.basename(ruta):
                return ruta, f"Foto: {c[2]}, {c[3].replace('Wikimedia Commons, ', '')}"
    sys.exit(f"Error: {os.path.basename(ruta)} no tiene fila en site/fotos/CREDITOS.md.")


def por_organizacion(vs):
    """[(tema, [(organización, sus vacantes)])]: temas y organizaciones en el orden de entrada.json.
    El tema de una organización es el de su primera vacante."""
    orgs, temas = {}, {}
    for v in vs:
        orgs.setdefault(limpio(v["organizacion"]), []).append(v)
    for o, xs in orgs.items():
        t = tema(xs[0])
        if not t:
            sys.exit(f"Error: '{o}' no tiene un tema conocido en 'vertical'.")
        if not xs[0].get("que_hace"):
            sys.exit(f"Error: a '{o}' le falta 'que_hace' en su primera vacante.")
        temas.setdefault(t, []).append((o, xs))
    for t, lista_ in temas.items():
        if len(lista_) > 4:
            sys.exit(f"Error: {t} tiene {len(lista_)} organizaciones; caben hasta 4 por tema.")
    return list(temas.items())


def paises_org(xs):
    ps = list(dict.fromkeys(tr(p) for v in xs for p in (v.get("pais") or [v.get("region")]) if p))
    return ", ".join(ps[:3]) + (f" y {len(ps) - 3} más" if len(ps) > 3 else "")


def organizaciones(vs):
    grupos = por_organizacion(vs)
    slides = []
    for t, orgs in grupos:
        ruta, credito = foto_del_tema(t)
        filas = "".join(
            '<div class="fila"><div>'
            f'<div class="nombre">{e(o)}</div><div class="que">{e(paises_org(xs))} · {e(xs[0]["que_hace"])}</div></div>'
            f'<div class="cuantas">{len(xs)} vacante{"s" if len(xs) != 1 else ""}</div></div>' for o, xs in orgs)
        slides.append(
            f'<div class="s perg orgs">{cabeza("perg")}'
            f'<div class="franja" style="height:{330 + 105 * (4 - len(orgs))}px"><img src="file://{html.escape(ruta)}" '
            f'style="object-position:{ENCUADRE.get(os.path.basename(ruta), "center")}"><div class="sombra">{e(credito)}</div></div>'
            '<div class="titulo">Organizaciones de la región<br><em>que quizás no conoces</em></div>'
            f'<div class="sub"><b>{e(t[0] + t[1:].lower())}</b> · Contratando hoy</div>'
            f'<div class="filas">{filas}</div>{pie()}</div>')
    slides.append(
        f'<div class="s verde">{cabeza("verde")}<div class="big">Todas sus vacantes <em>en un solo lugar</em></div>'
        '<div class="bajada">Síguenos para descubrir más organizaciones como estas.</div>'
        f'{pie()}</div>')
    return slides


# ---------- textos ----------
def hashtags(vs):
    tags = ["#EmpleosConImpacto", L("#TrabajoConPropósito", "#TrabalhoComPropósito"), "#LATAM"]
    for v in vs:
        for x in v.get("vertical") or []:
            t = "#" + tr(x).replace(" ", "")
            if t not in tags:
                tags.append(t)
    return " ".join(tags[:6])


def codigo(u):
    """Código corto de una vacante: el mismo que codigo() de boletin/calce.mjs (boletin.test.mjs revisa que den igual)."""
    h = 0x811c9dc5
    for c in str(u):
        h = ((h ^ ord(c)) * 0x01000193) & 0xffffffff
    s = ""
    while h:
        s, h = "0123456789abcdefghijklmnopqrstuvwxyz"[h % 36] + s, h // 36
    return s or "0"


def web(campana, vs, lugar=None):
    """El único link del post (Lily, 21/12/2026): abre el sitio con las vacantes exactas de este post (?post=códigos;
    lo lee leerPost de boletin/calce.mjs). Con lugar (&lugar=), si ya no queda ninguna, el sitio muestra primero las de ahí.
    utm: el sitio la recuerda durante la visita y, si la persona se suscribe, Brevo guarda el origen (linkedin/<campaña>)."""
    ps = ["post=" + ".".join(codigo(v["link"]) for v in vs)]
    if lugar:
        ps.append("lugar=" + quote(lugar))
    ps += ["utm_source=linkedin", f"utm_campaign={campana}"]
    return "https://empleosconimpacto.com/?" + "&".join(ps) + "#vacantes"


def campana(fecha, nombre):
    """26-12-14-cierran, 26-12-09-nuevas-mexico, 26-12-10-post-wwf: corta y solo con letras, números y guiones."""
    return re.sub(r"-+", "-", f"{fecha.strftime('%y-%m-%d')}-{slug(nombre, 30)}").strip("-")[:40]


def invitacion(n):
    return (L("¿Quieres recibir vacantes como estas en tu correo? Suscríbete gratis en el mismo link.",
              "Quer receber vagas como estas no seu e-mail? Inscreva-se grátis no mesmo link.") if n > 1 else
            L("¿Quieres recibir vacantes como esta en tu correo? Suscríbete gratis en el mismo link.",
              "Quer receber vagas como esta no seu e-mail? Inscreva-se grátis no mesmo link."))


def aviso_proceso():
    return L("Empleos con Impacto LATAM solo difunde estas vacantes, el proceso lo lleva cada organización.",
             "Empleos con Impacto LATAM apenas divulga estas vagas, o processo seletivo é conduzido por cada organização.")


def unir(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + L(" y ", " e ") + xs[-1]


def resumen_lista(vs, grupo):
    """"6 vacantes que cierran esta semana en Honduras, Bolivia y Perú, y una remota." Con más de 6 países, solo cuántos son."""
    n, uno = len(vs), len(vs) == 1
    sin_pais = [v for v in vs if not v.get("pais")]
    remotas = [v for v in sin_pais if v.get("modalidad") == "Remoto"]
    paises = list(dict.fromkeys(p for v in vs for p in v.get("pais") or []))
    regiones = list(dict.fromkeys(v["region"] for v in sin_pais if v not in remotas and v.get("region") not in (None, "Global")))
    todas_remotas = len(remotas) == n
    que = L("vacante" if uno else "vacantes", "vaga" if uno else "vagas")
    if todas_remotas:
        que += L(" remota" if uno else " remotas", " remota" if uno else " remotas")
    if grupo == "cierran":
        que += L(" que cierra esta semana" if uno else " que cierran esta semana", " que encerra esta semana" if uno else " que encerram esta semana")
    else:
        que += L(" nueva" if uno else " nuevas", " nova" if uno else " novas")
    frase = f"{L('Una', 'Uma') if uno else n} {que}"
    if len(paises) > 6:
        lugares = [f"{len(paises)} países"]
    else:
        lugares = [tr(p) for p in paises]
    articulo = {"Caribe": "el Caribe", "Américas": "las Américas"}
    lugares += [L(articulo.get(r, r), tr(r)) for r in regiones]
    if lugares:
        frase += L(" en " + unir(lugares), " " + unir([f"{PREP_PT.get(x, 'em')} {x}" for x in lugares]))
        if remotas:
            frase += L(", y ", ", e ") + (L("una remota", "uma remota") if len(remotas) == 1 else f"{len(remotas)} remotas")
    return frase + "."


def texto_lista(vs, grupo, fecha):
    """Texto corto de la lista en slides (Lily, 23/12/2026): las vacantes ya van en las imágenes, no se repiten aquí."""
    return "\n\n".join([
        f"{L('[ESCRIBE AQUÍ TU FRASE]', '[ESCRIBE AQUÍ TU FRASE EN PORTUGUÉS]')} · {fecha_txt(fecha, con_dia=True).lower()}",
        resumen_lista(vs, grupo),
        L("Revísalas" if len(vs) > 1 else "Revísala", "Veja" ) + L(" en un solo lugar: ", " em um só lugar: ") + web(campana(fecha, grupo + "-lista"), vs),
        invitacion(len(vs)), aviso_proceso(), hashtags(vs)])


def texto_grupo(vs, grupo, fecha, lugar=None, cabeza=None):
    """cabeza: primera línea fija en vez de la frase de Lily (post diario "Recién publicadas", 21/12/2026)."""
    enlace = web(campana(fecha, grupo + (f"-{lugar}" if lugar else "")), vs, lugar)
    n, lug = len(vs), tr(lugar) if lugar else ""
    en = L(f" en {lugar}", f" {PREP_PT.get(lug, 'em')} {lug}") if lugar else ""
    lema = (L(f"Las {n} vacantes{en}, en un solo lugar: ", f"As {n} vagas{en}, em um só lugar: ") if n > 1 else
            L("Esta vacante y muchas más, en un solo lugar: ", "Esta vaga e muitas mais, em um só lugar: "))
    cuando = fecha_txt(fecha, con_dia=True).lower()
    partes = [f"{cabeza or L('[ESCRIBE AQUÍ TU FRASE]', '[ESCRIBE AQUÍ TU FRASE EN PORTUGUÉS]')} · {cuando}", "", lema + enlace, ""]
    for i, v in enumerate(vs, 1):
        partes.append(f"{i:02d} · {limpio(v['titulo'])}")
        linea = [limpio(v["organizacion"]), ubicacion(v)]
        if v.get("cierre"):
            linea.append(cierra_txt(dt.date.fromisoformat(v["cierre"]), fecha.year))
        partes.append(" · ".join(x for x in linea if x))
        partes.append("")
    partes += [invitacion(n), ""]
    partes += [aviso_proceso(), ""]
    partes.append(hashtags(vs))
    return "\n".join(partes)


def texto_organizaciones(vs, fecha):
    grupos = por_organizacion(vs)
    vs = [v for _, orgs in grupos for _, xs in orgs for v in xs]
    orgs = [x for _, os_ in grupos for x in os_]
    partes = [f"¿Cuántas de estas {len(orgs)} organizaciones conoces?", "",
              "No siempre son las primeras que se nos ocurren cuando buscamos trabajo con impacto. Pero están en la región, "
              "hacen un trabajo valioso y hoy tienen vacantes abiertas.", "",
              f"Sus {len(vs)} vacantes, en un solo lugar: {web(campana(fecha, 'organizaciones'), vs)}", ""]
    for i, (o, xs) in enumerate(orgs, 1):
        partes += [f"{i:02d} · {o}", f"{paises_org(xs)} · {limpio(xs[0]['que_hace'])}", ""]
    partes += ["¿Qué otra organización de la región debería conocer más gente? Cuéntanos en los comentarios.", "",
               invitacion(len(vs)), "",
               "Empleos con Impacto LATAM solo difunde estas vacantes, el proceso lo lleva cada organización.", "", hashtags(vs)]
    return "\n".join(partes)


def texto_post(v, anio, fecha=None):
    enlace = web(campana(fecha or dt.date.today(), "post-" + slug(v["organizacion"], 20)), [v])
    lugar = ubicacion(v)
    mod = limpio(v.get("modalidad"))
    paises = ", ".join(tr(p) for p in (v.get("pais") or []))
    lineas = [f"{limpio(v['organizacion'])} {L('busca', 'procura')} {limpio(v['titulo'])}"
              + (f" {L('en', 'em')} {paises}." if paises else "."), ""]
    dato = " · ".join(x for x in [lugar, mod] if x)
    if dato:
        lineas.append(f"{L('Ubicación', 'Localização')}: {dato}")
    if v.get("idiomas"):
        lineas.append("Idioma: " + ", ".join(tr(x) for x in v["idiomas"]))
    if v.get("salario"):
        lineas.append(L("Salario: ", "Salário: ") + limpio(v["salario"]))
    if v.get("cierre"):
        lineas.append(L("Cierra el ", "Encerra em ") + fecha_txt(dt.date.fromisoformat(v["cierre"]), anio_ref=anio))
    lineas += ["", L("Esta vacante y muchas más, en un solo lugar: ", "Esta vaga e muitas mais, em um só lugar: ") + enlace, "",
               invitacion(1), "",
               L("Empleos con Impacto LATAM solo difunde esta vacante, el proceso lo lleva la organización.",
                 "Empleos con Impacto LATAM apenas divulga esta vaga, o processo seletivo é conduzido pela organização."), "",
               hashtags([v])]
    return "\n".join(lineas)


# ---------- render ----------
def chrome(args):
    if not os.path.exists(CHROME):
        sys.exit("No encontré Google Chrome, que se usa para dibujar las imágenes.")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=1", "--virtual-time-budget=10000", *args],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)


def png(slide, ruta, tmp):
    f = os.path.join(tmp, "s.html")
    open(f, "w", encoding="utf-8").write(pagina(slide))
    chrome(["--window-size=1080,1350", f"--screenshot={ruta}", "file://" + f])


def avisar_si_no_esta(vs):
    """El link del post solo muestra vacantes publicadas en el sitio: avisa si alguna no está (Lily, 21/12/2026)."""
    r = subprocess.run(["curl", "-sfm", "20", "https://empleosconimpacto.com/vacantes.json"], capture_output=True)
    try:
        en_sitio = {x["u"] for x in json.loads(r.stdout)["vacantes"]}
    except (ValueError, KeyError):
        print("Aviso: no pude abrir el sitio para revisar que las vacantes estén publicadas.", file=sys.stderr)
        return
    for v in vs:
        if v["link"] not in en_sitio:
            print(f"Aviso: '{limpio(v['titulo'])}' no está en el sitio con ese link: el link del post no la mostrará.", file=sys.stderr)


def guardar_entrada(vs, ruta):
    """Datos y links de lo que se publicó: el texto ya no lleva el link de cada vacante, y con esto no se repiten."""
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(vs, f, ensure_ascii=False, indent=1)


def slug(t, n=40):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:n].strip("-")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entrada")
    ap.add_argument("--formato", choices=["carrusel", "lista", "post", "recien", "organizaciones"], default="carrusel",
                    help="recien: el texto del post diario 'Recién publicadas' y, con --imagen, su imagen")
    ap.add_argument("--imagen", help="Solo con --formato recien: ruta del PNG de la imagen diaria")
    ap.add_argument("--grupo", choices=["nuevas", "cierran"], default="nuevas")
    ap.add_argument("--fecha", default=dt.date.today().isoformat())
    ap.add_argument("--salida")
    ap.add_argument("--lugar", help="País o región del carrusel; va en la portada y en el nombre de los archivos")
    ap.add_argument("--tema", help="Carrusel temático: frase de la portada tras 'N vacantes' (ej. 'remotas desde LATAM')")
    ap.add_argument("--foto", help="Foto para la portada (arriba a la derecha, borde curvo)")
    ap.add_argument("--credito", help="Crédito de la foto: autor y licencia, va sobre la foto")
    ap.add_argument("--idioma", choices=["es", "pt"], default="es",
                    help="Idioma de las etiquetas y textos fijos (los títulos nunca se traducen)")
    a = ap.parse_args()
    global IDIOMA
    IDIOMA = a.idioma

    vs = json.load(open(a.entrada, encoding="utf-8"))
    if isinstance(vs, dict):
        vs = [vs]
    for v in vs:
        for campo in ("titulo", "organizacion", "link"):
            if not v.get(campo):
                sys.exit(f"Error: a una vacante le falta '{campo}'.")
        partes_titulo(v)  # valida el complemento antes de dibujar nada
    fecha = dt.date.fromisoformat(a.fecha)
    for v in vs:
        if v.get("cierre") and dt.date.fromisoformat(v["cierre"]) < fecha:
            print(f"Aviso: '{limpio(v['titulo'])}' ya cerró ({v['cierre']}).", file=sys.stderr)
    base = os.path.join(PROYECTO, "posts-linkedin")
    hechos = []
    if a.formato == "recien":  # 21/12/2026: lo arma GitHub cada mañana (boletin/linkedin.mjs). Con --imagen dibuja también el PNG (22/12/2026)
        print(texto_grupo(vs, "recien", fecha, cabeza="Recién publicadas"), flush=True)
        if a.imagen:
            with tempfile.TemporaryDirectory() as tmp:
                png(recien(vs, fecha), os.path.abspath(a.imagen), tmp)
        return

    avisar_si_no_esta(vs)
    with tempfile.TemporaryDirectory() as tmp:
        if a.formato == "post":
            for v in vs:
                salida = a.salida if (a.salida and len(vs) == 1) else os.path.join(
                    a.salida or base,
                    re.sub(r"-+", "-", f"{fecha.isoformat()}-{slug(v['organizacion'], 20)}-{slug(v['titulo'])}"))
                os.makedirs(salida, exist_ok=True)
                png(slide_vacante(v, fecha.year), os.path.join(salida, "post.png"), tmp)
                open(os.path.join(salida, "texto.txt"), "w", encoding="utf-8").write(texto_post(v, fecha.year, fecha))
                guardar_entrada([v], os.path.join(salida, "entrada.json"))
                hechos.append(salida)
        else:
            salida = a.salida or os.path.join(base, fecha.strftime("%y-%m-%d"))
            os.makedirs(salida, exist_ok=True)
            if a.formato == "organizaciones":
                if IDIOMA != "es":
                    sys.exit("Error: el formato organizaciones solo está en español.")
                carpeta = os.path.join(salida, "slides-organizaciones")
                slides = organizaciones(vs)
                os.makedirs(carpeta, exist_ok=True)
                for i, s_ in enumerate(slides, 1):
                    png(s_, os.path.join(carpeta, f"organizaciones-{i:02d}.png"), tmp)
                open(os.path.join(salida, "texto-organizaciones.txt"), "w", encoding="utf-8").write(texto_organizaciones(vs, fecha))
                guardar_entrada(vs, os.path.join(salida, "entrada-organizaciones.json"))
            elif a.formato == "lista":
                carpeta = os.path.join(salida, f"slides-{a.grupo}-lista")
                os.makedirs(carpeta, exist_ok=True)
                for i, s_ in enumerate(lista(vs, a.grupo, fecha), 1):
                    png(s_, os.path.join(carpeta, f"{a.grupo}-{i:02d}.png"), tmp)
                open(os.path.join(salida, f"texto-lista-{a.grupo}.txt"), "w", encoding="utf-8").write(
                    texto_lista(vs, a.grupo, fecha))
                guardar_entrada(vs, os.path.join(salida, f"entrada-lista-{a.grupo}.json"))
            else:
                nombre = a.grupo + (f"-{slug(a.tema or a.lugar, 30)}" if (a.tema or a.lugar) else "")
                slides = ([portada(vs, a.grupo, fecha, a.lugar, a.tema, a.foto, a.credito)]
                          + [slide_vacante(v, fecha.year) for v in vs]
                          + [final(a.grupo)])
                doc = os.path.join(tmp, "carrusel.html")
                open(doc, "w", encoding="utf-8").write(pagina("".join(slides)))
                chrome(["--no-pdf-header-footer",
                        f"--print-to-pdf={os.path.join(salida, f'carrusel-{nombre}.pdf')}", "file://" + doc])
                carpeta = os.path.join(salida, f"slides-{nombre}")
                os.makedirs(carpeta, exist_ok=True)
                for i, s_ in enumerate(slides, 1):
                    png(s_, os.path.join(carpeta, f"{i:02d}.png"), tmp)
                open(os.path.join(salida, f"texto-carrusel-{nombre}.txt"), "w", encoding="utf-8").write(
                    texto_grupo(vs, a.grupo, fecha, lugar=a.lugar))
                guardar_entrada(vs, os.path.join(salida, f"entrada-carrusel-{nombre}.json"))
            hechos.append(salida)
    print("\n".join(hechos))


if __name__ == "__main__":
    main()
