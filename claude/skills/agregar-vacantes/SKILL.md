---
name: agregar-vacantes
description: Carga en la base Vacantes de Notion las vacantes que Lily encontró a mano (links a portales, PDFs en LinkedIn o Drive, Google Forms) y revisa si cada organización puede sumarse al Radar. Úsala cuando Lily pegue uno o más links de vacantes y diga "agrega estas vacantes", "súmalas a Notion", "cárgalas" o escriba /agregar-vacantes.
---

# Agregar vacantes encontradas a mano

Lily pega links de vacantes. Por cada uno: leer el aviso, revisar duplicados, aplicar las reglas del Radar, cargar en Notion lo que cumple y revisar si la organización sirve como fuente para el Radar. Las dudas se le preguntan a Lily; nunca se inventan datos.

## Bases de Notion

| Base | Dirección |
|---|---|
| Vacantes | `collection://89de640a-9552-465f-82f9-59ee24e9539e` |
| Ficha técnica de fuentes ("Sitios Web - Auditoría de APIs") | `collection://c7a3f02c-834f-4cdc-bb1b-40cbda4ebbe9` |
| Radar · Descartadas | `collection://42957661-8de0-81fd-b35d-000b2ab5b13a` |

Para buscar en Notion usa `notion-query-data-sources` en modo `rows` con filtros, no SQL: la cuota de SQL se comparte con el Radar y se agota.

## 1. Leer cada link

- Si Lily pega el mismo link dos veces, avísale y procésalo una vez.
- **Página web o portal:** bájala con `curl -s -L -m 30 -A "Mozilla/5.0"` a una carpeta nueva del scratchpad. Busca primero el bloque `application/ld+json` de tipo `JobPosting` (título, organización, fecha, `validThrough`, lugar, `applicantLocationRequirements`, salario). Después lee la descripción.
- **PDF en Google Drive:** léelo con el conector de Drive (`read_file_content` con el ID del archivo).
- **PDF de LinkedIn (`media.licdn.com`):** bájalo y léelo con Read. Ese link **vence en pocos días** (el parámetro `e=` es la fecha): no sirve como Fuente. Pídele a Lily el link del post.
- **Post de LinkedIn (`lnkd.in/...` o `linkedin.com/posts/...`):** resuelve el link corto y lee el `ld+json` del post (`datePublished`, autor, texto).
- **Google Forms:** suele pedir iniciar sesión y no se puede leer. Úsalo como Fuente solo si no hay otro link.
- Si una página no se puede leer, dilo y pide a Lily el texto o una captura.

## 2. Revisar duplicados

Antes de crear, busca en Vacantes por Fuente (dominio o ID del aviso), por Empresa/Organización y por parte del título. Si ya existe, no la cargues y dile a Lily cuál es.

## 3. Aplicar las reglas del Radar

Las reglas de qué se carga están en un solo lugar: `repo/radar/INSTRUCCIONES-CLAUDE.md`, secciones 2 y 3 (casos A, B y C, "Vacantes sin país", "Modalidad" y la tabla de campos). **Léelas enteras cada vez**, antes de decidir. No las copies aquí: si una regla cambia, cambia solo allá. Antes de leerlas, actualiza el repo con `git -C "/Users/lilliam/Documents/LYL/Claude-Job Board/repo" pull -q` (si falla, sigue con la copia de la Mac y avísale a Lily).

Lo que cambia en la carga a mano:
- **Caso B (no cumple):** no la cargues. Explícale a Lily en una línea por qué y ella decide. Si dice que no y la organización está en el Radar, anótala en Radar · Descartadas (sección 4 de INSTRUCCIONES-CLAUDE.md) para que no vuelva a aparecer.
- **Caso C (duda):** pregúntale a Lily antes de cargar.
- Las pistas del Radar (`modalidad_sugerida`, `paises`, etc.) no existen aquí: todo sale del aviso que leíste en el paso 1.

## 4. Cargar en Vacantes

Los campos y sus valores son los de la tabla de la sección 3 de INSTRUCCIONES-CLAUDE.md (País, Región, Tipo de organización, Modalidad, Idioma, Vertical, Enfoque de impacto, Salario, fechas). Lo propio de la carga a mano:

| Campo | Valor |
|---|---|
| Vacante | El cargo, limpio. Sin el nombre de la organización si viene pegado ("Cargo - Organización"). |
| Empresa/Organización | La organización que contrata, no el portal ni el headhunter. |
| ID única | Ver abajo. |
| Fuente | El link estable (ver abajo), sin parámetros de rastreo (`utm_`, `rcm=`, etc.). |
| País | Solo si el aviso lo dice. Si no lo dice, pregúntale a Lily o déjalo vacío. Si se usa la sede de la organización, se aclara en Notas. |
| Fecha detectada | Hoy. |
| Fecha de publicación | La del aviso o la del post. Si no hay, vacía. |
| Deadline | Si el aviso la dice. Si no, vacía (la web la muestra 15 días). |
| Estado | **Nueva** (las dudas que Lily resolvió: según lo que dijo). |
| Notas | Empieza con **"Agregada a mano."** Después, en máximo 2 líneas: restricciones de elegibilidad sin nombrar países, idioma exigido, cómo se postula ("se postula por correo", "postulación por formulario") y cualquier duda. |

**ID única: la misma que generaría el Radar**, para que no se duplique si la fuente entra después al Radar. Nunca uses "manual:".
- Si la fuente ya está en `repo/radar/fuentes.py`, usa su `prefijo` + ":" + el ID del aviso tal como lo trae la plataforma (por ejemplo, Teamtailor usa el UUID del aviso en `jobs.json`, no el número de la URL).
- Si llega por un portal o headhunter, usa el prefijo del portal: `matteria:<id>`, `idealist:<id>`.
- Si no, usa el prefijo de la organización + el ID del archivo, aviso o post: `ilga-lac:<id de Drive>`, `ruuts:<número del post>`.

**Qué link va en Fuente:**
- Página del aviso en el portal o en el sitio de la organización. Si el portal tiene versión por idioma (`/es/`), usa la URL que trae su feed.
- PDF en Drive publicado por la propia organización: sirve, porque no vence.
- PDF de LinkedIn: el link del **post**, nunca `media.licdn.com`.
- Google Form: solo si no hay otro link.

Crea las filas con `notion-create-pages` (todas en una llamada si son varias) y pásale a Lily el link de cada una.

## 5. Revisar la fuente para el Radar

Por cada organización o portal:
1. **¿Ya está en el Radar?** Busca el prefijo o el nombre en `radar/fuentes.py` y en la ficha técnica.
2. **Si no está, ¿se puede automatizar?** Mira qué sistema usa su página de empleos: Greenhouse, Lever, SmartRecruiters, Teamtailor (`/jobs.json`), Personio, BambooHR (`/careers/list`), Workday, Breezy, Taleo, Oracle HCM o WordPress. Esos ya tienen lector en `radar/plataformas.py`. Si es un sitio propio con lista en HTML, podría ser una página vigilada (`radar/vigilancia.py`). Si no funciona por robots.txt, términos de uso, bloqueo anti-robots, PDFs sueltos o publicaciones solo en LinkedIn, queda manual.
3. **Propón y espera el OK de Lily** antes de tocar `fuentes.py` o la ficha.
4. **Registra siempre la organización en la ficha técnica** con su Company Unique ID (el mismo prefijo de la ID de la vacante). Antes, revisa que no exista.
   - Si entra al Radar: Estado **"En el radar"**. Agrégala a `fuentes.py`, pruébala (que lea los avisos y separe cargo y organización) y dile a Lily qué archivos tiene que subir a GitHub (`radar/fuentes.py` y, si cambió, `radar/INSTRUCCIONES-CLAUDE.md`). Si es un agregador, márcala `agregador=True` y nómbrala en INSTRUCCIONES-CLAUDE.md junto a Pegas con Sentido.
   - Si no entra: Estado **"Revisión manual"**, Forma de lectura "No automatizable", y en Notas por qué y cómo se arma la ID de sus vacantes.
   - Revisa que la URL de la organización funcione antes de guardarla.

## 6. Resumen final

Cierra con un resumen corto:
- **Cargadas:** título, organización y link de Notion.
- **Pendientes o dudosas:** qué falta y qué necesitas de Lily.
- **Fuentes:** cuáles se agregaron a la ficha y con qué Estado, y si hay archivos que Lily debe subir a GitHub.

Nunca cambies filas que ya existen en Vacantes sin que Lily lo pida. Nunca borres nada.
