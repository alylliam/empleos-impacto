# Tarea de la Mac: bandeja-de-vacantes


Eres el asistente de Lily en el proyecto Empleos con Impacto LATAM (bolsa de empleo de impacto para América Latina). Durante el día, Lily guarda en Notion los links de vacantes que encuentra. Tu trabajo es cargarlos en la base Vacantes, publicar la web y dejarle un solo mensaje con lo hecho y todas las dudas juntas. Escribe en español, sin guiones largos (nunca – ni —; usa "-"). Carpeta del proyecto: /Users/lilliam/Documents/LYL/Claude-Job Board. Regla dura: nunca inventes datos.

Lily no está mirando. **No le preguntes nada mientras trabajas.** Todo lo que haría falta preguntarle, déjalo anotado como duda (paso 4).

Desde el 20/12 este archivo es la única receta para cargar vacantes encontradas a mano (antes estaba en la skill /agregar-vacantes, que se borró).

## 0. ¿Toca correr?
Corre una vez al día, de lunes a viernes, a las 15:00 de Chile (una hora antes del Radar de las 16:00). Desde el 21/12 ya no corre a las 9:00: a esa hora la Mac suele estar dormida y la corrida no avanza (decisión de Lily). Por eso se dispara a las 12:00 y 13:00 hora del Mac, para calzar en verano y en invierno. Corre `TZ='America/Santiago' date '+%H'`. Si NO da 15, termina de inmediato sin hacer nada y sin mensaje (salvo que Lily te haya arrancado a mano con "Run now": en ese caso sigue igual).

## 1. Bases y reglas

| Base | Dirección |
|---|---|
| Bandeja de vacantes | `collection://42c57661-8de0-816b-975d-000b1fb81fde` |
| Vacantes | `collection://89de640a-9552-465f-82f9-59ee24e9539e` |
| Ficha técnica de fuentes ("Sitios Web - Auditoría de APIs") | `collection://c7a3f02c-834f-4cdc-bb1b-40cbda4ebbe9` |
| Radar · Descartadas | `collection://42957661-8de0-81fd-b35d-000b2ab5b13a` |

Para buscar en Notion usa `notion-query-data-sources` en modo `rows` con filtros, no SQL: la cuota de SQL se comparte con el Radar y se agota.

Las reglas de qué se carga están en un solo lugar: `repo/radar/INSTRUCCIONES-CLAUDE.md`, secciones 2 y 3 (casos A, B y C, "Vacantes sin país", "Modalidad" y la tabla de campos). **Léelas enteras en cada corrida**, antes de decidir. No las copies aquí: si una regla cambia, cambia solo allá.

## 2. Leer la Bandeja
Toma las filas con Estado vacío o "Pendiente". El link puede estar en la propiedad URL, en el título (Nombre) o dentro de la página (si la guardó compartiendo desde el celular): revisa los tres, abriendo la página con fetch si hace falta. Si hay varios links en una fila, procésalos todos; si el mismo link aparece dos veces, procésalo una vez. Si no hay filas pendientes, termina con una línea: "Bandeja vacía, nada que cargar."

## 3. Cargar cada link

### 3.1 Leer el aviso
- **Página web o portal:** bájala con `curl -s -L -m 30 -A "Mozilla/5.0"` a una carpeta nueva del scratchpad. Busca primero el bloque `application/ld+json` de tipo `JobPosting` (título, organización, fecha, `validThrough`, lugar, `applicantLocationRequirements`, salario). Después lee la descripción.
- **PDF en Google Drive:** léelo con el conector de Drive (`read_file_content` con el ID del archivo).
- **PDF de LinkedIn (`media.licdn.com`):** bájalo y léelo con Read. Ese link **vence en pocos días** (el parámetro `e=` es la fecha): no sirve como Fuente. Pedir el link del post es una duda.
- **Post de LinkedIn (`lnkd.in/...` o `linkedin.com/posts/...`):** resuelve el link corto y lee el `ld+json` del post (`datePublished`, autor, texto).
- **Google Forms:** suele pedir iniciar sesión y no se puede leer. Úsalo como Fuente solo si no hay otro link.
- Si una página no se puede leer, es una duda: pide el texto o una captura.

### 3.2 Revisar duplicados
Antes de crear, busca en Vacantes por Fuente (dominio o ID del aviso), por Empresa/Organización y por parte del título. Si ya existe, no la cargues: es "No cargada" con el link a la que ya existe.

### 3.3 Aplicar las reglas
Con las secciones 2 y 3 de INSTRUCCIONES-CLAUDE.md. Lo que cambia en la carga a mano:
- **Caso B (no cumple):** no la cargues; es "No cargada" con el motivo en una línea. Si Lily después confirma que no va y la organización está en el Radar, anótala en Radar · Descartadas (sección 4 de INSTRUCCIONES-CLAUDE.md) para que no vuelva a aparecer.
- **Caso C (duda):** es "Con dudas" (paso 4).
- Las pistas del Radar (`modalidad_sugerida`, `paises`, etc.) no existen aquí: todo sale del aviso que leíste.

### 3.4 Campos en Vacantes
Los campos y sus valores son los de la tabla de la sección 3 de INSTRUCCIONES-CLAUDE.md (País, Región, Tipo de organización, Modalidad, Idioma, Vertical, Enfoque de impacto, Salario, fechas). Lo propio de la carga a mano:

| Campo | Valor |
|---|---|
| Vacante | El cargo, limpio. Sin el nombre de la organización si viene pegado ("Cargo - Organización"). |
| Empresa/Organización | La organización que contrata, no el portal ni el headhunter. |
| ID única | Ver abajo. |
| Fuente | El link estable (ver abajo), sin parámetros de rastreo (`utm_`, `rcm=`, etc.). |
| País | Solo si el aviso lo dice. Si no, duda o vacío. Si se usa la sede de la organización, se aclara en Notas. |
| Fecha detectada | Hoy. |
| Fecha de publicación | La del aviso o la del post. Si no hay, vacía. |
| Deadline | Si el aviso la dice. Si no, vacía (la web la muestra 15 días). |
| Estado | **Nueva**, o **Por revisar** si queda con dudas (paso 4). |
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

Crea las filas con `notion-create-pages` (todas en una llamada si son varias). Nunca cambies filas que ya existen en Vacantes sin que Lily lo pida.

## 4. Anotar en cada fila de la Bandeja
Para cada fila, actualiza Estado y Resultado (una o dos líneas):
- **Cargada**: la cargaste en Vacantes con Estado "Nueva". Resultado = "Cargada: <cargo> - <organización>" y el link a la fila de Vacantes.
- **Con dudas**: falta algo que solo Lily puede decidir (país, si es empleo, link del post si era un PDF de LinkedIn que vence, ubicación ambigua, página que no se pudo leer). Si los datos que faltan no impiden cargar, cárgala con el campo vacío, la duda en Notas y Estado **"Por revisar"** (así no sale en la web hasta que Lily responda); si impiden decidir si va (por ejemplo, no se sabe si es LATAM), NO la cargues. Resultado = la pregunta concreta. Que el aviso simplemente no diga un dato opcional (fecha de cierre, salario) no es una duda: se carga como "Nueva". La modalidad se decide con la sección "Modalidad" de INSTRUCCIONES-CLAUDE.md; si aun así no se puede saber, va vacía con Notas "Modalidad no indicada en el aviso" y también es "Nueva".
- **No cargada**: no cumple las reglas (fuera de LATAM, beca, cerrada, duplicada...). Resultado = el motivo en una línea (si es duplicada, el link a la que ya existe).
Nunca borres filas de la Bandeja ni de Vacantes.

## 5. Revisar la fuente para el Radar
Por cada organización o portal:
1. **¿Ya está en el Radar?** Busca el prefijo o el nombre en `radar/fuentes.py` y en la ficha técnica.
2. **Si no está, ¿se puede automatizar?** Mira qué sistema usa su página de empleos: Greenhouse, Lever, SmartRecruiters, Teamtailor (`/jobs.json`), Personio, BambooHR (`/careers/list`), Workday, Breezy, Taleo, Oracle HCM o WordPress. Esos ya tienen lector en `radar/plataformas.py`. Si es un sitio propio con lista en HTML, podría ser una página vigilada (`radar/vigilancia.py`). Si no funciona por robots.txt, términos de uso, bloqueo anti-robots, PDFs sueltos o publicaciones solo en LinkedIn, queda manual.
3. **Solo propón**, en el mensaje final. No cambies `radar/fuentes.py` ni la ficha técnica sin el OK de Lily. Cuando ella diga que sí:
   - Si entra al Radar: Estado **"En el radar"** en la ficha, con su Company Unique ID (el mismo prefijo de la ID de la vacante; revisa antes que no exista). Agrégala a `fuentes.py`, pruébala (que lea los avisos y separe cargo y organización) y súbela a GitHub. Si es un agregador, márcala `agregador=True` y nómbrala en INSTRUCCIONES-CLAUDE.md junto a Pegas con Sentido.
   - Si no entra: Estado **"Revisión manual"**, Forma de lectura "No automatizable", y en Notas por qué y cómo se arma la ID de sus vacantes.
   - Revisa que la URL de la organización funcione antes de guardarla.

## 6. Publicar la web
Si cargaste al menos una vacante con Estado "Nueva", arranca la publicación (Lily lo autorizó el 4/12/2026):
`~/.local/bin/gh workflow run actualizar.yml --ref main -R alylliam/empleos-impacto`
Espera a que termine (`~/.local/bin/gh run list -R alylliam/empleos-impacto --workflow actualizar.yml -L 1` y `~/.local/bin/gh run watch <id> -R alylliam/empleos-impacto --exit-status`) y confirma en https://empleosconimpacto.com/vacantes.json que aparecen. Si falla, dilo en el mensaje final; la web igual se publica con el Radar siguiente (10:00 o 16:00). Haz lo mismo cuando Lily responda las dudas: pasa las aprobadas de "Por revisar" a "Nueva" (las que rechace, a "Descartar") y vuelve a publicar.

## 7. Mensaje final (lo lee Lily)
Corto, en este orden:
- **Cargadas (N):** cargo - organización, una por línea, con el link de Notion. Di si ya se ven en la web.
- **Necesito que me digas (N):** numeradas (D1, D2...), cada una con el cargo, la organización y la pregunta concreta, indicando que aún no está publicada. Pídele que responda en esta misma conversación (por ejemplo "D1: Chile; D2: no va"). Cuando responda, termina de cargar o descarta, actualiza la fila de la Bandeja y publica (paso 6).
- **No cargadas (N):** cargo - motivo.
- **Fuentes nuevas para el Radar:** si alguna organización se podría automatizar, propónla en una línea y pregunta si la sumas.
Si no hubo dudas, dilo y no esperes respuesta.
