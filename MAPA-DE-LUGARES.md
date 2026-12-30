# Mapa de lugares

Dónde vive cada información de Empleos con Impacto LATAM y qué hay que revisar cuando algo cambia.

## La regla

Cada vez que cambie algo (una organización, una regla, una etiqueta, un horario, un texto o un diseño):

1. Buscar en la tabla "Qué revisar según el cambio" qué lugares toca.
2. Buscar el nombre o la palabra en todos esos lugares, no solo en el primero (`grep` en el repo y en la carpeta local, búsqueda en Notion, prompts de las rutinas).
3. Cambiar todos de la misma forma y con las mismas palabras.
4. Si aparece un lugar que no está en este mapa, cambiarlo y sumarlo aquí.
5. Si el cambio crea o mueve un dato que no debe copiarse, sumar o corregir su fila en `claude/unicos.json` (registro de datos únicos).
6. Correr las pruebas del repo (las de `.github/workflows/pruebas.yml`); si alguna falla, arreglarla antes de seguir.
7. Avisarle a Lily con la lista de cierre, corta: **Cambié** (qué y dónde), **Revisé y quedó igual** (lugares mirados que no tocaba cambiar, por ejemplo el historial) y **Pruebas** (pasaron o no). Si un paso no se pudo hacer, decirlo. No decir "listo" si falta algo.

Es el "cierre obligatorio" de `CLAUDE.md` (carpeta local), sumado el 20/12/2026.

No se cambia el historial: corridas pasadas del Radar, vacantes ya cerradas o descartadas, posts ya publicados. Excepción, solo si Lily lo decide: cuando se junta o renombra una opción de un campo sin perder información, se pueden pasar también las cerradas y borrar la opción vieja (así se hizo con Modalidad el 18/12/2026: 188 vacantes "Remoto – …" pasaron a "Remoto"; la Región guarda desde dónde se postula).

## Lugares

### 1. GitHub (este repositorio)

| Lugar | Qué tiene | Quién lo usa |
|---|---|---|
| `radar/fuentes.py` | Las fuentes que lee el Radar: nombre, prefijo de ID, tipo de organización, verticales, lector | Radar (GitHub) y la skill `buscar-organizaciones` (tandas) (para no proponer repetidas) |
| `radar/vigilancia.py` | Páginas de texto libre que se vigilan | Radar y la skill `buscar-organizaciones` |
| `radar/sitios.py`, `radar/plataformas.py` | Lectores de cada sitio o plataforma. Idealist (22/12): `aviso_idealist` lo usa solo para comprobar el cierre y si el aviso sigue activo (Compañeros en Salud y la revisión de calidad); su link nunca se publica. Cierre con hora (23/12): en Oracle y Dayforce, si cierra entre las 00:00 y las 05:59 de Chile, vale el día anterior (`cierre_iso` en `radar/util.py`; prueba en `radar/cierre_test.py`). Cierre escrito en el texto (29/12): una sola regla, `cierre_claro` y `cierre_en_texto` en `plataformas.py`; entiende "a más tardar", "8th January" y fechas sin año, y el Radar la usa en toda candidata que llega sin cierre | Radar |
| `radar/calidad.py` | Revisión diaria de calidad de las publicadas (21/12, mejora 10.1): arma las sospechosas (link 404, y desde el 29/12 también el aviso mismo en BambooHR y Greenhouse, porque su página responde aunque ya no exista; desapareció de su fuente, que en ClearCompany y Workable confirma el cierre porque su lista es completa, link de postulación, puesto operativo, sin cierre, repetida; une los "Otros nombres" de la ficha con la misma regla que `scripts/catalogo.mjs`: si cambia una, cambiar la otra) con lo que dice su página. Claude las resuelve en el paso 4b de `INSTRUCCIONES-CLAUDE.md` (dato claro, Cerrada, Por revisar o "Calidad OK" en Notas) | Radar (GitHub y rutina de la nube), 10:00 y 16:00 |
| `radar/bloqueadas.py`, `radar/leer_mac.py` | Fuentes que fallan desde GitHub y se leen desde la Mac. Única lista (registrada en `claude/unicos.json`) | Tarea "fuentes-desde-la-mac"; el Radar (no las cuenta como caídas: van en "Se leen desde la Mac" del informe y de Corridas, mejora 6.8, 21/12); resumen semanal |
| `radar/certificados/intermedios.pem` | Certificados intermedios que algunos sitios no envían (AECID); `util.bajar` los usa solo si falla la verificación, y `probar-fuentes.yml` los prueba | Radar (GitHub) |
| `radar/INSTRUCCIONES-CLAUDE.md` | Reglas para cargar vacantes: qué es de impacto, campos, Estado, descartes. Única copia (19/12). Paso 4b: revisión diaria de calidad (solo el Radar) | Rutina "Radar de empleos (nuevo)" en la nube, la Bandeja y Fuentes desde la Mac |
| `claude/skills/` | Skills `post-vacante-linkedin` (con `generar.py`), `buscar-organizaciones` (20/12: tandas por tema para sumar organizaciones al Radar, de buscar a conectar; reemplaza al Explorador archivado) y `simplificar` (20/12: busca lo que está en dos lados o sin uso y lo propone; sus criterios, en "Qué cuenta como duplicación", son la única copia y `CLAUDE.md` apunta ahí). La skill `agregar-vacantes` se borró el 20/12: su receta pasó a `claude/tareas/bandeja-de-vacantes.md`. En la Mac, `.claude/skills` es un acceso directo aquí | Lily y las tareas de la Mac |
| `claude/unicos.json` | Registro de datos que viven en un solo lugar: dato, lugar y huella o prueba propia | `radar/unicos_test.py` (pruebas de GitHub), el cierre obligatorio de `CLAUDE.md`, y el detector de duplicaciones y `/simplificar` (respetan sus excepciones; el registro cuida lo ya decidido dentro del repo, el detector busca lo nuevo en todos lados) |
| `claude/tareas/` | Lo que hace cada tarea de la Mac (Bandeja, Fuentes desde la Mac, Carruseles del lunes, Mejora continua) | Las tareas de la Mac, que bajan lo último y leen su archivo |
| `radar/GUIA.md`, `README.md` | Cómo funciona todo, horarios, carpetas | Lily y Claude |
| `EMERGENCIAS.md` | Guía corta "si pasa esto, haz esto" (claves, base de Notion borrada, Mac rota, sitio caído, dominio, Lily ausente) y la caja fuerte (20/12, mejora 10.3) | Lily, con link desde la página principal de Notion |
| `site/index.html` | La página principal: textos, filtros, etiquetas, mezcla de portada (ver "Partes del sitio") | Público |
| `site/privacidad.html` | La política de privacidad: qué datos se guardan, para qué, quién más los trata, cuánto tiempo y los derechos. Debe nombrar cada dato de `CAMPOS` en `suscripcion/brevo.js` (lo revisa `suscripcion.test.mjs`) | Público |
| `site/fotos/` | Fotos de la portada, de cada tema y de Acerca de; sus autores y licencias en `site/fotos/CREDITOS.md` | Sitio |
| `site/fuentes/` | Letras de la marca (IBM Plex Serif y Familjen Grotesk, licencia OFL), guardadas en el sitio: no se piden a Google | Sitio, privacidad, página de la suscripción y correos |
| `scripts/actualizar.mjs`, `scripts/catalogo.mjs` | Estados de vacantes, publicación, catálogo de organizaciones (sale de la ficha técnica: "Otros nombres" es la única lista de variantes; al comparar no importan acentos ni guiones). Deja `sin-ficha.json` con los nombres de la ONU que no calzan con la ficha | `actualizar.yml` y `resumen-semanal.yml` (lo avisa los viernes) |
| `boletin/` | `linkedin.mjs`: post diario de LinkedIn "Recién publicadas" (21/12), elige con `recienPublicadas` de `calce.mjs` y deja el texto y la imagen (22/12) en la rama `boletin-estado` (la Mac los copia a Drive); `estado.mjs`: archivos de estado en la rama `boletin-estado` (boletín y LinkedIn). Correos (bienvenida, diario, semanal y confirmación en `correo.mjs`), `marca.mjs` (letras, colores, logo y marco de todos los correos y de la página de la suscripción: la única copia) y `calce.mjs` (qué vacante calza con cada suscriptor; el sitio usa el mismo) | `boletin.yml`, `linkedin.yml` y Worker de suscripción |
| `suscripcion/` | `opciones.js` (opciones que elige el suscriptor), Brevo, `pagina.js` (página de confirmar, cambiar lo que recibo y darse de baja); el correo de confirmación lo arma `boletin/correo.mjs` | Worker de Cloudflare |
| `clics/` | Contador de clics | Worker de Cloudflare |
| `marca/` | Logo, colores, imágenes para redes | Sitio, LinkedIn |
| `.github/workflows/` | Horarios y tareas automáticas (Radar, publicación, boletín, LinkedIn "Recién publicadas", vigía, resumen semanal, métricas) | GitHub |

### 2. Notion (página "Empleos con Impacto LATAM")

| Base o página | Qué tiene |
|---|---|
| Vacantes Nuevas (`collection://89de640a-9552-465f-82f9-59ee24e9539e`) | Cada vacante. Opciones de Estado, País, Región, Tipo de organización, Modalidad, Vertical, Enfoque de impacto, Idioma. Las descripciones de los campos explican cada uno |
| Sitios Web - Auditoría de APIs = ficha técnica (`collection://c7a3f02c-834f-4cdc-bb1b-40cbda4ebbe9`) | Una fila por fuente. Su Estado decide si el Radar la lee ("En el radar") y el sitio arma el catálogo de organizaciones con ella |
| Radar · Organizaciones propuestas (`collection://42c57661-8de0-818e-87b9-000bead6feaa`) | Todas las organizaciones revisadas en las tandas de la skill `buscar-organizaciones`: Por revisar (propuesta), Descartada (con Motivo) o Aprobada; columnas Vertical y Motivo desde el 20/12 |
| Radar · Descartadas | Vacantes revisadas y no cargadas (para no repetirlas) |
| Radar · Corridas | Historial de cada corrida (no se edita) |
| Bandeja de vacantes (`collection://42c57661-8de0-816b-975d-000b1fb81fde`) | Links que Lily guarda para cargar |
| Mejora continua (`collection://43c57661-8de0-81e8-85af-000bd6a38894`) | Una fila por viernes: lo que encontró la tarea mejora-continua (qué está bien, qué revisar, preguntas y la decisión de Lily, % ONU y copias encontradas). Desde el 20/12 no copia suscriptores ni vacantes: viven solo en Métricas semanales |
| Métricas semanales | Números de cada semana: sitio (Cloudflare) y boletín (Brevo, solo lectura), los llena `scripts/metricas.mjs` cada lunes; columnas nuevas = Notion (con "Fuente: …" en su descripción, 19/12) + `metricas.mjs` |
| Manejo de datos brevo (`42d57661-8de0-81ba-9a74-cd059bb2a51c`) | Qué hacer si alguien pide ver, corregir o borrar sus datos. Desde el 19/12 no copia la lista de campos: apunta a la política de privacidad y a `CAMPOS` |
| Página "Empleos con Impacto LATAM" | Ordenada el 20/12 en 6 secciones: 1. Vacantes (Vacantes Nuevas, Bandeja, Descartadas), 2. Organizaciones (ficha técnica, una sola vez, con sus vistas "Por estado" y "Por tipo"; Organizaciones propuestas), 3. Seguimiento (Corridas, Métricas semanales, Mejora continua), 4. Boletín (Manejo de datos brevo), 5. Ideas (Monetización, Impact Jobs LATAM, Benchmark) y 6. Archivo (lo viejo, no se edita). Arriba, el aviso 🆘 con el link a `EMERGENCIAS.md`. Los procesos y la caja fuerte buscan cada base por su número, no por su lugar en la página: una base nueva va dentro de esta página (así la integración la puede leer) y, si debe respaldarse, también en `BASES` de `respaldo.py` (repo `empleos-respaldo`) |

### 3. Carpeta local "Claude-Job Board" (Mac)

| Lugar | Qué tiene |
|---|---|
| `CLAUDE.md` | Esta regla, el detector de duplicaciones (avisar al final en "Para simplificar", sin cambiar; 20/12) y la regla de estado, para que toda sesión la lea |
| `.claude/settings.json`, `.claude/hooks/revisar-memoria.sh` | Aviso al comenzar cada conversación si la memoria se desordena (más de una "LEER PRIMERO", estado viejo, nota fuera del índice) |
| `.claude/launch.json` | Vistas previas locales (vacío desde el 19/12) |
| `.claude/skills` | Acceso directo a `repo/claude/skills/` (desde el 19/12 las skills viven en GitHub). Ojo: la carpeta está en iCloud; si aparece "skills 2", renombrarla a "skills" |
| `posts-linkedin/` | Posts ya hechos (historial) y propuestas de diseño |
| `mapa-procesos/` | Mapa de procesos: la versión vigente es el artifact que nombra `LEEME.txt` (`index.html` es su copia local: si cambia el artifact, cambiarla igual; procesos en la sección 1 y skills en la 2) |
| `propuesta-organizaciones/` | Propuesta de la sección de organizaciones del sitio (9/12; se publicó el 10/12). Historial, no se edita |
| `radar-mac/` | Salida de las fuentes leídas desde la Mac (se regenera sola) |
| `archivo/` | Versiones viejas (historial, no se edita). Desde el 19/12 incluye `vista-previa/` (copia de ensayo del sitio y del boletín) y `explorador-prompt.md`; desde el 21/12, `revision-manual-semanal-propuesta.md` (propuesta del 4/12 que no se hizo); desde el 22/12, la copia vieja del plan GTM |
| `datos-privados/` | Copia en la Mac del repo privado `empleos-respaldo` (la caja fuerte, ver sección 5) y, en `mercado/`, los datos de mercado que se juntan en privado. Nada de aquí va al repo público |
| `revision-sitio-21-12/` | Dos capturas del sitio (temas y créditos) de la revisión del 21/12. Historial, no se edita |

### 4. Tareas que corren solas

| Tarea | Dónde | Qué lee |
|---|---|---|
| Radar de empleos (nuevo), `trig_012Kmt4CcsMkCjKXE87kVEbk` | Nube, lunes a viernes 10:00 y 16:00 | `radar/INSTRUCCIONES-CLAUDE.md` desde el repo |
| Explorador de organizaciones, `trig_01YMtv6z8Rp78g9Y1DWZaDyU` | Nube, ARCHIVADA el 19/12 (no servía; desde el 20/12 las tandas se hacen con Lily con la skill `buscar-organizaciones`). No se reactiva | Su prompt quedó en `archivo/explorador-prompt.md` (carpeta local) |
| bandeja-de-vacantes | Mac, lunes a viernes 15:00 (1 h antes del Radar de las 16:00; la de las 9:00 se quitó el 21/12) | `repo/claude/tareas/bandeja-de-vacantes.md` (baja lo último antes; tiene adentro la receta de carga a mano, única copia) |
| fuentes-desde-la-mac | Mac, lunes y jueves 14:00 Chile | `repo/claude/tareas/fuentes-desde-la-mac.md`, `radar/bloqueadas.py` e INSTRUCCIONES-CLAUDE.md |
| carruseles-del-lunes | Mac, viernes 12:00 Chile | `repo/claude/tareas/carruseles-del-lunes.md` y skill post-vacante-linkedin |
| linkedin-temas | Mac, lunes y miércoles 12:00 Chile (9:00 hora de la Mac), desde el 4/1/2027 | `repo/claude/tareas/linkedin-temas.md` y "Calendario fijo de publicaciones" de la skill post-vacante-linkedin |
| cierran-04-01 | Mac, una vez: jue 31/12 12:00 Chile (prepara el post del lunes 4/1, porque el viernes es feriado) | `repo/claude/tareas/carruseles-del-lunes.md` |
| mejora-continua | Mac, viernes 16:30 Chile (13:30 hora de la Mac); el primer viernes del mes suma la revisión del mes | `repo/claude/tareas/mejora-continua.md`, `claude/unicos.json`, este mapa; escribe en la base Mejora continua |
| lista-cierran-28-12 | Mac, una vez: mié 23/12 17:00 Chile (post del lun 28/12, feriado de Lily) | Skill post-vacante-linkedin |
| revision-boletin-28-12 | Mac, una vez: lun 28/12 11:00 Chile (8:00 hora de la Mac). Preguntó a Lily si sigue aprobando la muestra del boletín: sí, hasta el lunes 4/1/2027 (HECHA) | Su texto vive en la tarea de la Mac; `REVISAR_HASTA` en `boletin.yml` |
| dmarc-cuarentena-07-02 | Mac, una vez: lun 8/2/2027 9:00 Chile (6:00 hora de la Mac). Recuerda a Lily pasar DMARC a cuarentena y pide su OK | Su texto vive en la tarea de la Mac; DNS en Cloudflare |
| LinkedIn - Recién publicadas (`linkedin.yml`) | GitHub, lunes a viernes tras la publicación de la mañana (respaldo 12:30 Chile); arma el post del día hábil siguiente (desde el 1/1/2027) | `boletin/linkedin.mjs`, `vacantes.json` del sitio, lista "Nunca ONU ni BID" de la skill y `generar.py --formato recien --imagen` (dibuja con el Chrome de GitHub); deja `recien/AA-MM-DD.txt` y `.png` en la rama `boletin-estado` |
| Recordatorio "Programar Recién publicadas en LinkedIn" (Google Calendar de Lily, no es tarea de Claude) | Lunes a viernes 12:45 Chile, aviso en el celular y la Mac | Evento repetido con el link a la carpeta LinkedIn de Drive. Si cambia la hora del post, cambiar también este evento |
| Recordatorios "Elegir y programar..." los posts de la tarde de LinkedIn (Google Calendar de Lily, no son tareas de Claude) | Lunes, miércoles y viernes 9:30 de Nicaragua, desde el 4/1/2027 (una vez, jue 31/12/2026), aviso en el celular y la Mac | Tres eventos repetidos. Si cambia el día o la hora de `linkedin-temas` o `carruseles-del-lunes`, o la hora de publicar, cambiarlos también |
| recien-a-drive (launchd, no es tarea de Claude) | Mac, lunes a viernes 11:30, 12:30, 14:00 y 17:00 Chile (si dormía, al despertar) | `scripts/recien-a-drive.sh`: baja el texto y la imagen de hoy y del día hábil siguiente y los deja en Drive, LinkedIn/AA-MM-DD/recien-publicadas/recien-publicadas.txt y .png, y avisa en la pantalla con un botón "Abrir el post" (si no hay post, solo una notificación). macOS no deja a launchd leer Documentos: corre una **copia** en `~/Library/Application Support/empleos-impacto/`; si cambias el script, vuelve a copiarlo. Horario en `~/Library/LaunchAgents/com.empleosconimpacto.recien-a-drive.plist`; registro en `~/Library/Logs/recien-a-drive.log` |
| Workflows de GitHub | GitHub | Ver `.github/workflows/` |

### 5. Fuera de Claude

| Lugar | Qué tiene |
|---|---|
| Google Drive | Imágenes de los posts de LinkedIn y el texto y la imagen diarios de "Recién publicadas" |
| Brevo | Suscriptores y envío del boletín |
| Cloudflare | Workers de suscripción y clics, Web Analytics |
| LinkedIn | Página de empresa y posts publicados |
| GitHub `alylliam/empleos-respaldo` (privado) | Caja fuerte: copia diaria (~4:00 Chile) de las 8 bases de Notion en `bases/` (CSV y JSON), `ULTIMA-COPIA.md` con la fecha; historial en sus commits. Programa `respaldo.py` (lista de bases en `BASES`) y `.github/workflows/respaldo.yml`; secreto propio `NOTION_TOKEN`. La tarea mejora-continua revisa la fecha cada viernes (20/12, mejora 10.3) |
| Memoria de Claude | `estado-actual.md` (lo de hoy y los pendientes, máximo 2 líneas por punto; el detalle en la nota de origen) y una nota por decisión, con su porqué |

## Partes del sitio (empleosconimpacto.com)

Cómo se ve la página, de arriba a abajo, y de dónde saca cada parte lo que muestra. El cuerpo está en `site/index.html`; `scripts/actualizar.mjs` le pone el `<head>` (título, íconos, vista previa al compartir) y lo publica junto con `vacantes.json`.

**De dónde salen los datos:** las vacantes salen de Notion (Vacantes: todas menos las Cerradas, Por revisar y Descartar, y solo si tienen link) y las organizaciones salen de la ficha técnica; `actualizar.mjs` las junta en `vacantes.json` y `catalogo.json`. Las opciones de la suscripción y los plazos ("Nueva", "Cierra pronto") salen de `suscripcion/opciones.js` y `boletin/calce.mjs`, los mismos que usan los correos.

### Página principal (`site/index.html`)

| # | Parte | Qué muestra | De dónde sale |
|---|---|---|---|
| 1 | Encabezado y menú | Logo, menú (Vacantes, Acerca de, Recibir vacantes) y LinkedIn | Texto fijo en `index.html`; logo y colores de `marca/` |
| 2 | Franja de resumen | Vacantes abiertas, sumadas en los últimos 7 días, organizaciones revisadas y hora de actualización | `vacantes.json` y el catálogo (ficha técnica) |
| 3 | Portada | Lema, buscador (cargo u organización) y filtros rápidos: país o región, tema y modalidad | Lema en `index.html`; opciones según las vacantes abiertas; foto `amazonia-ciat.jpg` |
| 4 | Temas ("¿En qué quieres trabajar?") | Una tarjeta por tema con su foto y cuántas vacantes tiene | Nombres de `TEMAS` en `suscripcion/opciones.js`; color y foto en `ESTILO_TEMA` de `index.html`; el campo Vertical de cada vacante |
| 5 | Barra de vacantes | Botón Filtros, filtros elegidos y orden (más recientes o cierran antes) | `index.html` |
| 6 | Panel de filtros | Fecha (siempre a la vista, se elige una: Todas, Publicadas hoy y ayer, Publicadas esta semana, Cierran esta semana) y, cerrados en una línea: Región, País, Modalidad, Tema, Tipo de organización, Organización, Idioma. Las opciones sin vacantes no se muestran | Los campos de las vacantes en Notion; cada filtro queda en el link (`?pais=…`, `?fecha=…`). Los links de antes con `?publicada=` o `?cierre=` siguen abriendo lo más parecido |
| 7 | Vacantes | En la portada: bloques Nuevas (hoy y ayer), Cierran esta semana y uno por tema, 5 por bloque, mezclando organizaciones. Al filtrar o buscar: lista con páginas de 10, 20, 50 o 100 | `vacantes.json`; plazos de `boletin/calce.mjs`; la mezcla, en `index.html` |
| 8 | Acerca de | Qué es el proyecto, cuántas organizaciones se revisan por tipo, horario de actualización y contacto | Texto en `index.html`; cifras del catálogo (ficha técnica); foto `guatemala.jpg` |
| 9 | Suscripción | ¿Dónde?, ¿Qué modalidad?, ¿Qué temas?, frecuencia (diaria o semanal) y correo | Opciones de `suscripcion/opciones.js`; envía al Worker de suscripción, que guarda en Brevo y manda el correo de confirmación (`boletin/correo.mjs`) |
| 10 | Pie | Nombre, LinkedIn, Política de privacidad y créditos de fotos | Texto en `index.html`; los créditos de fotos se arman al publicar desde `site/fotos/CREDITOS.md` |
| - | Botón volver arriba | Flecha flotante | `index.html` |

**Lo que no se ve:** cada clic en una vacante avisa al Worker de clics (`clics/`, sin cookies). El link de un post de LinkedIn (`?post=códigos`, 21/12: lo arma `generar.py` y lo lee `leerPost` de `calce.mjs`) abre solo las vacantes de ese post, con una invitación a suscribirse; si ya no queda ninguna, lo dice y muestra las demás. El código de una vacante se calcula en `calce.mjs` y, porque es Python, también en `generar.py`: `boletin.test.mjs` revisa que den igual. Los links con `utm_source` (posts de LinkedIn y boletín) guardan de dónde llegó la persona, sin cambiar lo que se ve. Cloudflare Web Analytics cuenta las visitas.

### Otras páginas

| Página | Qué tiene | Dónde vive |
|---|---|---|
| Política de privacidad (`/privacidad.html`) | Responsable, qué datos se recogen, para qué, base legal, quién más los trata, cuánto tiempo, derechos y cambios | `site/privacidad.html` (debe nombrar cada campo de `CAMPOS` en `suscripcion/brevo.js`) |
| Confirmar suscripción, cambiar lo que recibo y darse de baja | Se abren desde los links de los correos | `suscripcion/pagina.js` (Worker), con el diseño de `boletin/marca.mjs` |

**Copias que hay que cuidar:** los nombres de los temas viven solo en `TEMAS` de `suscripcion/opciones.js` (19/12). Notion (opciones de Vertical) es la única copia que no se puede evitar: cada publicación avisa si no calzan ("Aviso de temas" en actualizar.yml). `ESTILO_TEMA` en `index.html` guarda solo color y foto, y una prueba exige uno por tema. Los colores de los temas viven en `ESTILO_TEMA`: `claude/skills/post-vacante-linkedin/generar.py` los lee de ahí al armar cada pieza (19/12) y se detiene si no los encuentra. **Copia conocida:** `boletin/correo.mjs` tiene su propia lista (`COL`) para la pastilla de tema de los correos; si cambia un color, cambiarlo también ahí (Lily decidió dejarla así el 20/12; está anotada como excepción en `claude/unicos.json`). La lista "Nunca ONU ni BID" de LinkedIn vive solo en la sección de ese nombre de la skill `post-vacante-linkedin` (20/12): las tareas de la Mac la leen ahí. Skills y tareas usan Notion en modo "rows", no SQL (la cuota se comparte con el Radar). `claude/unicos.json` es el registro de datos que viven en un solo lugar (20/12): `radar/unicos_test.py` avisa si la huella de uno aparece fuera de su lugar o si una fila quedó vieja. `radar/copias_test.py` guarda las dos pruebas que no caben ahí: a la lista ONU no le puede faltar una organización de la ONU que el Radar lee, y ningún texto pide SQL. `pruebas.yml` corre también cuando cambia `claude/`. Los créditos de fotos viven solo en `site/fotos/CREDITOS.md` (19/12): el pie se arma al publicar (`scripts/creditos.mjs`) y `creditos.test.mjs` revisa que cada foto tenga su fila y que los pies de foto nombren al mismo autor.

## Qué revisar según el cambio

| Cambio | Lugares |
|---|---|
| Sumar o sacar una organización | La skill `buscar-organizaciones` sigue esta fila al sumar las aprobadas de una tanda. Lugares: `radar/fuentes.py` o `radar/vigilancia.py` con su lector en `sitios.py` (el código queda limpio: lo que sale se borra, no se comenta); ficha técnica (Estado y Notas, es el interruptor del Radar y del catálogo del sitio); Organizaciones propuestas (decisión y porqué); vacantes vigentes en Vacantes (a Descartar si sale). Pasos: `bloqueadas.py` solo si se lee desde la Mac; si es de la ONU, sumarla a la lista "Nunca ONU ni BID" de la skill post-vacante-linkedin (`copias_test.py` lo exige); republicar el sitio; memoria; el número total de fuentes, siempre en los dos lugares: `estado-actual.md` y el mapa de procesos (el artifact y su copia `mapa-procesos/index.html`, en el recuadro y en la fila 1.1; decisión de Lily, 29/12/2026) |
| Regla de qué se carga (impacto, país, pasantías, puestos operativos, link a la descripción, modalidad) | `radar/INSTRUCCIONES-CLAUDE.md` (única copia; las tareas solo la leen); lista `EXCLUIR` y `_PILOTO` ("piloto" como chofer) de `radar/radar.py` (solo los títulos obvios que se descartan solos: pasantías y puestos operativos), con su prueba `radar/filtros_test.py`; remotas que la lista pone en otro país: `acepta_latam` de `radar/util.py` y `ubicar` de `radar/radar.py`, con la misma prueba; descripciones de campos en Vacantes; memoria |
| Etiquetas o campos (tipo de organización, vertical, país, estado) | Opciones en Vacantes y en la ficha técnica; `radar/fuentes.py`; `radar/INSTRUCCIONES-CLAUDE.md`; `claude/tareas/bandeja-de-vacantes.md`; `site/index.html` (filtros); `boletin/calce.mjs`; `suscripcion/opciones.js`; skill post-vacante-linkedin; memoria |
| Horarios | Workflows de GitHub; rutinas en la nube; tareas de la Mac; `README.md`; `radar/GUIA.md`; textos del sitio o del boletín que nombren la hora; memoria |
| Lista de países (sumar o sacar un país) | Opción de País en Vacantes (Notion); `radar/util.py` (PAISES y sus alias); `suscripcion/opciones.js` (REGIONES; la prueba `scripts/paises.test.mjs` exige que sea igual a la del Radar); republicar el sitio; memoria. País nunca lleva "Otro" ni "Remoto" |
| Calendario de LinkedIn (qué tema va cada día, hora, rotación) | Sección "Calendario fijo de publicaciones" de la skill post-vacante-linkedin (única copia); tablero "Mi plan de un vistazo" (ritmo fijo y próximos posts); tareas `linkedin-temas` y `carruseles-del-lunes`; `saleEl` en `boletin/linkedin.mjs` si cambia para qué día se arma Recién publicadas; evento de Google Calendar; mapa de procesos; memoria (linkedin-calendario-fijo) |
| Post mensual de organizaciones (21/12) | Sección "Post de organizaciones" de la skill post-vacante-linkedin y `--formato organizaciones` de `generar.py`; fotos de `ESTILO_TEMA` (`site/index.html`) y créditos de `site/fotos/CREDITOS.md` (cambiar la foto de un tema en el sitio cambia también este post). Lo propone la tarea `linkedin-temas`, un jueves al mes. Las ya usadas: `posts-linkedin/*/entrada-organizaciones*.json`; memoria (linkedin-post-organizaciones) |
| Textos o link de los posts de LinkedIn | `generar.py` y `SKILL.md` de la skill post-vacante-linkedin; `boletin/linkedin.mjs` ("Recién publicadas"); `boletin/calce.mjs` (`leerPost`) y `site/index.html` (lo que ve quien llega del post); `claude/tareas/carruseles-del-lunes.md`; tareas de la Mac de una sola vez con textos de posts; memoria (linkedin-posts-identidad) |
| Textos públicos (nombre, lema, promesas) | `site/index.html`; `site/privacidad.html`; `boletin/`; `suscripcion/`; `marca/`; página de LinkedIn; memoria |
| Asunto y título de los correos | `boletin/correo.mjs` (`armar`: diario y semanal, el asunto es el mismo título; `armarBienvenida` y `armarConfirmacion`: los suyos), con sus pruebas `boletin.test.mjs` y `suscripcion.test.mjs`; la muestra y las pruebas los toman de ahí; memoria (boletin-frecuencia-y-plataforma) |
| Una parte del sitio (sumar, sacar o mover una sección, un filtro o un texto fijo) | `site/index.html`; la sección "Partes del sitio" de este mapa; si nombra horarios, plazos o temas, revisar también esas filas; republicar el sitio |
| Una foto del sitio | `site/fotos/`; `site/fotos/CREDITOS.md`; pies de foto (figcaption) en `site/index.html` si la foto los tiene; `ESTILO_TEMA` en `index.html` si es la foto de un tema |
| Diseño o marca | `marca/`; `site/index.html` y `site/privacidad.html`; color de un tema: `ESTILO_TEMA` en `index.html` y `COL` en `boletin/correo.mjs`; letras en `site/fuentes/`; fecha y título de cada vacante en los correos: `fila` de `boletin/correo.mjs` (22/12: `SANS`, porque Gmail no carga la letra de la marca); `boletin/marca.mjs` (correos y página de la suscripción; con eso cambian solos la bienvenida, el diario, el semanal, la confirmación y la página de confirmar o darse de baja); skill post-vacante-linkedin (23/12: la lista en slides usa Georgia y Helvetica, las que Gmail muestra en el boletín, en las reglas `.lista` de `generar.py`; las demás piezas siguen con las letras de la marca; `radar/lista_linkedin_test.py` cuida que no salga una slide por día); memoria. Una letra nueva: sumar su archivo a `site/fuentes/` y a `ARCHIVOS` en `marca.mjs` |
| Datos de suscriptores (un campo nuevo en Brevo, otro plazo, otra herramienta que reciba datos) | `CAMPOS` en `suscripcion/brevo.js` (la única lista; `brevo()` no guarda campos que no estén ahí); `site/privacidad.html` (la prueba `suscripcion.test.mjs` exige que nombre cada campo); `README.md` si cambia una herramienta; memoria |
| Metas o plan (suscriptores, trimestres, ventas) | El documento de Claude "Empleos con Impacto LATAM: plan GTM 2027-2029" (única copia del plan desde el 22/12) y el tablero de Claude "Mi plan de un vistazo" (resumen visual: metas, fechas, posts de LinkedIn, pruebas y suscriptores; no se actualiza solo); los links de los dos están en la nota de memoria gtm-2027; la meta de suscriptores en `claude/tareas/mejora-continua.md`; memoria (gtm-2027 y estado-actual) |
| Cambio de etapa o pendiente resuelto (algo se abre, se cierra o se decide) | Memoria: `estado-actual.md` (la única "LEER PRIMERO"), HECHO en la nota de origen, HISTORIAL e índice `MEMORY.md` si una nota queda vieja; `README.md` si nombra la etapa; `CLAUDE.md` tiene la regla y `.claude/hooks/revisar-memoria.sh` avisa si se desordena |
| Servicio o herramienta nueva | Workflows y secretos de GitHub; `README.md`; `EMERGENCIAS.md` (si puede fallar o vence); este mapa; memoria |
| Base nueva de Notion (o se borra una) | `BASES` en `respaldo.py` del repo `empleos-respaldo` (si no, la caja fuerte no la copia; la integración "Empleos Impacto" debe estar conectada a la base); la lista de Notion de este mapa |
| Clave de Notion (`NOTION_TOKEN`) cambia | **Copia conocida:** el secreto vive en dos repos, `empleos-impacto` y `empleos-respaldo` (aceptado por Lily con la propuesta 10.3 el 20/12: así la caja fuerte no depende del repo público); cambiarla en los dos. Ver `EMERGENCIAS.md` |
