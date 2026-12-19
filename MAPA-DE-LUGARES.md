# Mapa de lugares

Dónde vive cada información de Empleos con Impacto LATAM y qué hay que revisar cuando algo cambia.

## La regla

Cada vez que cambie algo (una organización, una regla, una etiqueta, un horario, un texto o un diseño):

1. Buscar en la tabla "Qué revisar según el cambio" qué lugares toca.
2. Buscar el nombre o la palabra en todos esos lugares, no solo en el primero (`grep` en el repo y en la carpeta local, búsqueda en Notion, prompts de las rutinas).
3. Cambiar todos de la misma forma y con las mismas palabras.
4. Avisarle a Lily con una lista corta: qué se cambió, dónde, y qué se dejó igual a propósito (por ejemplo, el historial).
5. Si aparece un lugar que no está en este mapa, sumarlo aquí.

No se cambia el historial: corridas pasadas del Radar, vacantes ya cerradas o descartadas, posts ya publicados. Excepción, solo si Lily lo decide: cuando se junta o renombra una opción de un campo sin perder información, se pueden pasar también las cerradas y borrar la opción vieja (así se hizo con Modalidad el 18/12/2026: 188 vacantes "Remoto – …" pasaron a "Remoto"; la Región guarda desde dónde se postula).

## Lugares

### 1. GitHub (este repositorio)

| Lugar | Qué tiene | Quién lo usa |
|---|---|---|
| `radar/fuentes.py` | Las fuentes que lee el Radar: nombre, prefijo de ID, tipo de organización, verticales, lector | Radar (GitHub) y la rutina Explorador (para no proponer repetidas) |
| `radar/vigilancia.py` | Páginas de texto libre que se vigilan | Radar y Explorador |
| `radar/sitios.py`, `radar/plataformas.py` | Lectores de cada sitio o plataforma | Radar |
| `radar/bloqueadas.py`, `radar/leer_mac.py` | Fuentes que fallan desde GitHub y se leen desde la Mac | Tarea "fuentes-desde-la-mac" |
| `radar/certificados/intermedios.pem` | Certificados intermedios que algunos sitios no envían (AECID); `util.bajar` los usa solo si falla la verificación, y `probar-fuentes.yml` los prueba | Radar (GitHub) |
| `radar/INSTRUCCIONES-CLAUDE.md` | Reglas para cargar vacantes: qué es de impacto, campos, Estado, descartes | Rutina "Radar de empleos (nuevo)" en la nube |
| `radar/GUIA.md`, `README.md` | Cómo funciona todo, horarios, carpetas | Lily y Claude |
| `site/index.html`, `site/privacidad.html` | La página: textos, filtros, etiquetas, mezcla de portada | Público |
| `site/fuentes/` | Letras de la marca (IBM Plex Serif y Familjen Grotesk, licencia OFL), guardadas en el sitio: no se piden a Google | Sitio, privacidad, página de la suscripción y correos |
| `scripts/actualizar.mjs`, `scripts/catalogo.mjs` | Estados de vacantes, publicación, catálogo de organizaciones (sale de la ficha técnica) | `actualizar.yml` |
| `boletin/` | Correos (bienvenida, diario, semanal y confirmación en `correo.mjs`), `marca.mjs` (letras, colores, logo y marco de todos los correos y de la página de la suscripción: la única copia) y `calce.mjs` (qué vacante calza con cada suscriptor; el sitio usa el mismo) | `boletin.yml` y Worker de suscripción |
| `suscripcion/` | `opciones.js` (opciones que elige el suscriptor), Brevo, `pagina.js` (página de confirmar, cambiar lo que recibo y darse de baja); el correo de confirmación lo arma `boletin/correo.mjs` | Worker de Cloudflare |
| `clics/` | Contador de clics | Worker de Cloudflare |
| `marca/` | Logo, colores, imágenes para redes | Sitio, LinkedIn |
| `.github/workflows/` | Horarios y tareas automáticas (Radar, publicación, boletín, vigía, resumen semanal, métricas) | GitHub |

### 2. Notion (página "Empleos con Impacto LATAM")

| Base o página | Qué tiene |
|---|---|
| Vacantes Nuevas (`collection://89de640a-9552-465f-82f9-59ee24e9539e`) | Cada vacante. Opciones de Estado, País, Región, Tipo de organización, Modalidad, Vertical, Enfoque de impacto, Idioma. Las descripciones de los campos explican cada uno |
| Sitios Web - Auditoría de APIs = ficha técnica (`collection://c7a3f02c-834f-4cdc-bb1b-40cbda4ebbe9`) | Una fila por fuente. Su Estado decide si el Radar la lee ("En el radar") y el sitio arma el catálogo de organizaciones con ella |
| Radar · Organizaciones propuestas (`collection://42c57661-8de0-818e-87b9-000bead6feaa`) | Organizaciones propuestas por el Explorador y su decisión |
| Radar · Descartadas | Vacantes revisadas y no cargadas (para no repetirlas) |
| Radar · Corridas | Historial de cada corrida (no se edita) |
| Bandeja de vacantes (`collection://42c57661-8de0-816b-975d-000b1fb81fde`) | Links que Lily guarda para cargar |
| Métricas semanales | Números de cada semana |
| Manejo de datos brevo (`42d57661-8de0-81ba-9a74-cd059bb2a51c`) | Qué datos guarda Brevo de cada suscriptor y qué hacer si alguien pide verlos, corregirlos o borrarlos |
| Página "Empleos con Impacto LATAM" y "3. Documentación" | Resumen del proyecto y documentos de trabajo |

### 3. Carpeta local "Claude-Job Board" (Mac)

| Lugar | Qué tiene |
|---|---|
| `CLAUDE.md` | Esta regla, para que toda sesión la lea |
| `.claude/settings.json`, `.claude/hooks/revisar-memoria.sh` | Aviso al comenzar cada conversación si la memoria se desordena (más de una "LEER PRIMERO", estado viejo, nota fuera del índice) |
| `.claude/launch.json` | Vista previa local (`vista-previa/`) |
| `explorador-prompt.md` | Copia de las instrucciones de la rutina Explorador. Si cambia, cambiar también la rutina en la nube |
| `.claude/skills/agregar-vacantes/` | Reglas para cargar vacantes a mano (deben decir lo mismo que `radar/INSTRUCCIONES-CLAUDE.md`) |
| `.claude/skills/post-vacante-linkedin/` | Diseño y textos de los posts de LinkedIn |
| `posts-linkedin/` | Posts ya hechos (historial) y propuestas de diseño |
| `mapa-procesos/` | Mapa de procesos: la versión vigente es el artifact que nombra `LEEME.txt`; `revision-manual-semanal-propuesta.md` es una propuesta del 4/12 que no se hizo (las fuentes manuales quedaron en pausa), es historial |
| `propuesta-organizaciones/` | Propuesta de la sección de organizaciones del sitio (9/12; se publicó el 10/12). Historial, no se edita |
| `radar-mac/` | Salida de las fuentes leídas desde la Mac (se regenera sola) |
| `vista-previa/` | Copia de ensayo del sitio y del boletín (no la usa nadie en producción) |
| `archivo/` | Versiones viejas (historial, no se edita) |
| `plan-1-ano.md` | Plan a un año |

### 4. Tareas que corren solas

| Tarea | Dónde | Qué lee |
|---|---|---|
| Radar de empleos (nuevo), `trig_012Kmt4CcsMkCjKXE87kVEbk` | Nube, lunes a viernes 10:00 y 16:00 | `radar/INSTRUCCIONES-CLAUDE.md` desde el repo |
| Explorador de organizaciones, `trig_01YMtv6z8Rp78g9Y1DWZaDyU` | Nube, martes (apagada desde el 8/12) | Su propio prompt (copia en `explorador-prompt.md`) |
| bandeja-de-vacantes | Mac, lunes a viernes 9:00 y 15:00 (1 h antes de cada Radar) | Skill agregar-vacantes |
| fuentes-desde-la-mac | Mac | `radar/bloqueadas.py` y skill agregar-vacantes |
| carruseles-del-lunes | Mac, viernes | Skill post-vacante-linkedin |
| lista-cierran-28-12 | Mac, una vez: mié 23/12 17:00 Chile (post del lun 28/12, feriado de Lily) | Skill post-vacante-linkedin |
| Workflows de GitHub | GitHub | Ver `.github/workflows/` |

### 5. Fuera de Claude

| Lugar | Qué tiene |
|---|---|
| Google Drive | Imágenes de los posts de LinkedIn |
| Brevo | Suscriptores y envío del boletín |
| Cloudflare | Workers de suscripción y clics, Web Analytics |
| LinkedIn | Página de empresa y posts publicados |
| Memoria de Claude | `estado-actual.md` (lo de hoy y los pendientes) y una nota por decisión, con su porqué |

## Qué revisar según el cambio

| Cambio | Lugares |
|---|---|
| Sumar o sacar una organización | Lugares: `radar/fuentes.py` o `radar/vigilancia.py` con su lector en `sitios.py` (el código queda limpio: lo que sale se borra, no se comenta); ficha técnica (Estado y Notas, es el interruptor del Radar y del catálogo del sitio); Organizaciones propuestas (decisión y porqué); vacantes vigentes en Vacantes (a Descartar si sale). Pasos: `bloqueadas.py` solo si se lee desde la Mac; republicar el sitio; memoria |
| Regla de qué se carga (impacto, país, pasantías, modalidad) | `radar/INSTRUCCIONES-CLAUDE.md`; skill agregar-vacantes; `explorador-prompt.md` y rutina Explorador si toca el criterio de impacto; descripciones de campos en Vacantes; memoria |
| Etiquetas o campos (tipo de organización, vertical, país, estado) | Opciones en Vacantes y en la ficha técnica; `radar/fuentes.py`; `radar/INSTRUCCIONES-CLAUDE.md`; skill agregar-vacantes; `site/index.html` (filtros); `boletin/calce.mjs`; `suscripcion/opciones.js`; skill post-vacante-linkedin; memoria |
| Horarios | Workflows de GitHub; rutinas en la nube; tareas de la Mac; `README.md`; `radar/GUIA.md`; textos del sitio o del boletín que nombren la hora; memoria |
| Lista de países (sumar o sacar un país) | Opción de País en Vacantes (Notion); `radar/util.py` (PAISES y sus alias); `suscripcion/opciones.js` (REGIONES; la prueba `scripts/paises.test.mjs` exige que sea igual a la del Radar); republicar el sitio; memoria. País nunca lleva "Otro" ni "Remoto" |
| Textos públicos (nombre, lema, promesas) | `site/index.html`; `site/privacidad.html`; `boletin/`; `suscripcion/`; `marca/`; página de LinkedIn; memoria |
| Diseño o marca | `marca/`; `site/index.html` y `site/privacidad.html`; letras en `site/fuentes/`; `boletin/marca.mjs` (correos y página de la suscripción; con eso cambian solos la bienvenida, el diario, el semanal, la confirmación y la página de confirmar o darse de baja); skill post-vacante-linkedin; memoria. Una letra nueva: sumar su archivo a `site/fuentes/` y a `ARCHIVOS` en `marca.mjs` |
| Datos de suscriptores (un campo nuevo en Brevo, otro plazo, otra herramienta que reciba datos) | `CAMPOS` en `suscripcion/brevo.js` (la única lista; `brevo()` no guarda campos que no estén ahí); `site/privacidad.html` (la prueba `suscripcion.test.mjs` exige que nombre cada campo); página "Manejo de datos brevo" en Notion; `README.md` si cambia una herramienta; memoria |
| Cambio de etapa o pendiente resuelto (algo se abre, se cierra o se decide) | Memoria: `estado-actual.md` (la única "LEER PRIMERO"), HECHO en la nota de origen, HISTORIAL e índice `MEMORY.md` si una nota queda vieja; `README.md` si nombra la etapa; `CLAUDE.md` tiene la regla y `.claude/hooks/revisar-memoria.sh` avisa si se desordena |
| Servicio o herramienta nueva | Workflows y secretos de GitHub; `README.md`; este mapa; memoria |
