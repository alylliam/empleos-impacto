# Emergencias: si pasa esto, haz esto

Guía corta para cuando algo grande falla. En casi todos los casos el primer paso es el mismo: **abrir una conversación con Claude en la carpeta Claude-Job Board y decirle qué pasó**. Esta guía sirve para saber qué es grave, qué puede esperar y qué te toca a ti.

## La caja fuerte

Todos los días, cerca de las 4:00 de Chile, GitHub copia las 8 bases de Notion en un repo privado: `alylliam/empleos-respaldo` (solo tú lo ves). Cada base queda como planilla (`.csv`) y como archivo completo (`.json`), y las copias de días anteriores quedan en el historial. `ULTIMA-COPIA.md`, en ese repo, dice la fecha de la última. La tarea de mejora continua de los viernes revisa que no tenga más de 2 días.

No se copian los suscriptores (viven solo en Brevo) ni el texto de las páginas de Notion.

## Qué hacer

| Si pasa esto | Lo vas a notar así | Qué hacer | ¿Urgente? |
|---|---|---|---|
| Se borró o se dañó una base o unas filas de Notion | Faltan vacantes en Notion o en el sitio, o la ficha técnica está vacía | 1) Mira la papelera de Notion: guarda lo borrado 30 días. 2) Si no está ahí, pídele a Claude que lo devuelva desde la caja fuerte (dile qué base y desde qué día). **No borres ni rehagas nada a mano antes.** | Sí: el sitio se publica varias veces al día con lo que haya en Notion |
| Cambiaste o venció la clave de Notion | El Radar, la publicación o las métricas fallan con "401" o "unauthorized"; Corridas deja de sumar filas | Pon la clave nueva en **dos** lugares: el secreto `NOTION_TOKEN` del repo `empleos-impacto` y el del repo `empleos-respaldo` (en GitHub: el repo → Settings → Secrets and variables → Actions). Claude te guía; la clave la pegas tú | Sí |
| Se venció la clave de Brevo (vence dic 2027) | El boletín no sale; la suscripción no guarda a nadie | Crea una clave nueva en Brevo y ponla en el secreto `BREVO_API_KEY` de `empleos-impacto`; Claude vuelve a publicar la suscripción | Sí, mientras haya suscriptores |
| Venció el dominio (27/11/2027) | El sitio no abre y los correos rebotan | Renovarlo en Cloudflare (Domain Registration) | Sí |
| Se venció la clave de Cloudflare | Las métricas no traen visitas o la suscripción no se publica | Clave nueva en Cloudflare → secreto `CLOUDFLARE_API_TOKEN` | No: puede esperar unos días |
| El Radar de la nube deja de cargar | Corridas sin filas nuevas, o filas con "Falló" | Pídele a Claude que revise la rutina en claude.ai y Actions en GitHub. La Bandeja sigue funcionando mientras tanto | Medio |
| La Mac se rompe, se pierde o queda dormida | No corren la Bandeja, Fuentes desde la Mac, Carruseles ni Mejora continua | Lo importante sigue solo en la nube y GitHub: Radar, sitio, boletín y caja fuerte. Las tareas de la Mac viven en GitHub (`claude/tareas/`): en una Mac nueva, Claude las vuelve a crear | No |
| El sitio no carga | empleosconimpacto.com da error o muestra algo viejo | Pídele a Claude que revise "Actualizar el sitio" en GitHub y que vuelva a publicar | Sí |
| Llega un correo raro de GitHub, Brevo o Cloudflare | Un aviso que no entiendes | No hagas clic en nada. Pégaselo a Claude y pregunta qué es | Según lo que sea |
| Tú no estás (viaje, enfermedad) | - | Solo siguen el Radar (lun a vie), el sitio, el boletín y la caja fuerte. Se detienen la Bandeja (nadie sube links), los posts de LinkedIn y todo lo que pide tu OK | No |

## Dónde vive cada cosa importante

- **Vacantes y bases:** Notion (copia diaria en `empleos-respaldo`).
- **Sitio, reglas, textos de las tareas:** GitHub, `empleos-impacto`.
- **Suscriptores:** solo Brevo.
- **Claves:** secretos de GitHub en cada repo. Nunca en archivos ni en Notion.
- **Dominio empleosconimpacto.com:** comprado en Cloudflare; vence el 27/11/2027. Revisa en Cloudflare que tenga renovación automática: si vence, el sitio y los correos dejan de funcionar.
