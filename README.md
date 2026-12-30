# Empleos con Impacto LATAM

Código de [empleosconimpacto.com](https://empleosconimpacto.com): vacantes de impacto en América Latina y el Caribe, reunidas por un Radar y publicadas dos veces al día.
Todos los horarios van en hora de Chile y de lunes a viernes, salvo que se diga otra cosa.

## Cómo funciona

1. **Radar (10:00 y 16:00).** Una tarea de Claude en la nube hace un commit de orden en una rama `claude/...`; `orden.yml` arranca `radar.yml`, que lee las fuentes (`radar/fuentes.py` y las páginas de `radar/vigilancia.py`) y deja la lista corta en `radar/salida/candidatas.json`. Claude la revisa siguiendo `radar/INSTRUCCIONES-CLAUDE.md` y carga las vacantes en Notion (base **Vacantes**).
2. **Publicación.** Al terminar, Claude pide la web y `actualizar.yml` corre `scripts/actualizar.mjs`: calcula el Estado de cada vacante en Notion, arma `dist/` (la página, `vacantes.json`, el catálogo de organizaciones) y la publica en GitHub Pages. Si la publicación falla, reintenta y abre un aviso.
   Respaldos a las 11:00 y 17:00, y un cierre nocturno a las 3:00 (todos los días).
3. **Boletín.** Después de la publicación del Radar de la mañana (la primera desde las 10:00; si el Radar falla, la del respaldo de las 11:00), `boletin.yml` envía a cada suscriptor las vacantes nuevas que calzan con lo que eligió (diario o cada lunes), por Brevo. "Nuevas" = lo publicado desde el envío anterior: en el diario, la tarde de ayer (Bandeja 15:00 y Radar 16:00) más la mañana de hoy (Radar 10:00); el lunes suma lo del fin de semana. El botón de arriba ("Ver mis vacantes nuevas") abre en el sitio exactamente las vacantes del correo (van en el enlace con su código, `calce.mjs`); el de abajo, todas las abiertas que calzan con la suscripción. Los enlaces llevan `utm_source=boletin`. Mientras dure la revisión (`REVISAR_HASTA`), primero llega una muestra y un aviso para aprobar.
3b. **LinkedIn "Recién publicadas" (21/12/2026).** Tras la misma publicación de la mañana, `linkedin.yml` corre `boletin/linkedin.mjs`: elige con `recienPublicadas` en `calce.mjs` (publicadas por la organización hace 2 días o menos; sin esa fecha, las Nuevas del sitio; hasta 5; primero las organizaciones con menos vacantes abiertas en el sitio y máximo una por organización, porque las famosas salen en muchos lugares), saca ONU y BID (lista de la skill post-vacante-linkedin) y las ya propuestas, abre cada link (`radar/calidad.py`) y deja, para el día hábil siguiente (desde el 1/1/2027; Lily lo programa el día anterior), el texto listo para copiar y su imagen de una slide (22/12/2026; `generar.py --formato recien --imagen`) en `recien/AA-MM-DD.txt` y `.png` de la rama `boletin-estado`. En la Mac, `scripts/recien-a-drive.sh` (launchd) los copia a Drive: LinkedIn/AA-MM-DD/recien-publicadas/recien-publicadas.txt y .png, y avisa en la pantalla con un botón que abre los dos; además, un evento de Google Calendar (L-V 12:45) se lo recuerda en el celular. Lily lo programa a mano. El calendario fijo de la semana (qué tema va cada tarde y a qué hora) está en la skill post-vacante-linkedin. Lo propuesto queda en `estado-linkedin.json` de la rama `boletin-estado`. Todos los posts llevan un solo link, al sitio, que abre las vacantes exactas del post (`?post=códigos`); el link de cada organización va debajo del texto, aparte, solo para que Lily las revise.
4. **Vigilancia.** `vigia.yml` (11:15 y 17:15) avisa si el Radar falló o si la Bandeja de vacantes (Mac, lunes a viernes 15:00; se revisa a las 17:15) quedó sin cargar; `resumen-semanal.yml` (viernes) avisa de fuentes caídas y de nombres de la ONU que no calzan con la ficha técnica (`sin-ficha.json`).
5. **Mejora continua (viernes 16:30, Mac).** La tarea `mejora-continua` (instrucciones en `claude/tareas/mejora-continua.md`) revisa salud, números y copias donde GitHub no llega, anota una fila en la base Mejora continua de Notion y le escribe a Lily máximo 8 líneas y hasta 3 preguntas. El primer viernes del mes suma la revisión del mes. Solo mira: no cambia nada sin OK.

Las reglas de Estado: con fecha de cierre, pasado ese día → Cerrada, faltan ≤ 2 días → Cierra en 2 días, ≤ 7 → Cierra en 7 días; sin fecha de cierre, Cerrada a los 15 días de la Fecha detectada; si no, Nueva las primeras 48 h y después Abierta. No se publican "Por revisar" ni "Descartar". Una Cerrada no se reabre sola.

## Carpetas

Para saber qué otros lugares (Notion, rutinas, skills) hay que revisar cuando algo cambia, ver [MAPA-DE-LUGARES.md](MAPA-DE-LUGARES.md).

| Carpeta | Qué tiene |
|---|---|
| `site/` | La página (`index.html`, una sola página), `privacidad.html` y las fotos con sus créditos. |
| `scripts/` | `actualizar.mjs` (estados y web), `freno.mjs` (no publica si Notion devuelve muy pocas vacantes), `catalogo.mjs` (nombres de organizaciones desde la ficha de Notion), `metricas.mjs` (cada lunes a Notion: visitas y clics del sitio, y del boletín en Brevo, solo lectura: suscriptores, nuevos, tasa de clic en correos, bajas, quejas, temas y lugares elegidos, y una alerta de quejas y rebotes que juzga desde 100 correos por semana, e inactivos de 90 días sin clic, solo contados) y sus pruebas. |
| `radar/` | El Radar en Python, sin dependencias. `GUIA.md` lo explica paso a paso. |
| `boletin/` | Arma y envía los correos. `calce.mjs` decide qué vacante le sirve a cada suscriptor; el sitio usa el mismo archivo. |
| `suscripcion/` | Worker de Cloudflare en suscripcion.empleosconimpacto.com: recibe el cuadro del sitio, confirma el correo, guarda en Brevo y maneja cambios y bajas. `opciones.js` tiene las opciones del cuadro; el sitio también lo usa. |
| `clics/` | Worker que cuenta los clics en las vacantes (sin datos personales). |
| `marca/` | Logo, favicon e imágenes para redes. `actualizar.mjs` copia los que usa la web. |
| `.github/workflows/` | Todo lo que corre solo. `pruebas.yml` corre las pruebas con cada cambio. |

## Secretos en GitHub

`NOTION_TOKEN`, `BREVO_API_KEY`, `TOKEN_KEY` (cifra los enlaces de los correos), `TURNSTILE_KEY` (control anti-robots del cuadro), `CLOUDFLARE_API_TOKEN`, `CORREO_PRUEBA` y `CORREO_PRUEBA_2`. Nunca van en el código: el repositorio es público.

## Cosas que conviene saber

- Un push a `main` no publica la web: hay que correr `actualizar.yml` (`gh workflow run actualizar.yml`).
- Si falla la publicación en GitHub Pages, lanzar una corrida nueva; "Re-run failed jobs" falla por el artefacto repetido.
- La rama `boletin-estado` guarda qué se envió a quién: no borrarla.
- En la Mac no hay Node: las pruebas de JavaScript corren en GitHub.

## Suscripción y boletín: estado

- **Abiertos al público desde el 14/12/2026**: `ABIERTA = "si"` en `suscripcion/wrangler.toml` y `BOLETIN_ABIERTO: 'si'` en `.github/workflows/boletin.yml`.
- **Revisión con muestra** hasta `REVISAR_HASTA` en `boletin.yml`: cada día hábil llega primero una muestra a `CORREO_PRUEBA` y un aviso en GitHub; el boletín sale cuando Lily cierra el aviso (hasta las 21:00 de Chile). Después de esa fecha sale solo.
- **Para frenar todo en una emergencia**: poner `"no"` en esos dos interruptores y subir. Solo quedan activos los dos correos de prueba.
