# Empleos con Impacto LATAM

Web de empleosconimpacto.com. Las vacantes viven en Notion (base **Vacantes**); el Radar de Claude las agrega dos veces al día.

## Cómo funciona

`scripts/actualizar.mjs` corre en GitHub Actions a las 10:45 y 16:45 (hora de Chile) y a las 00:15 (UTC-6):

1. Lee todas las vacantes de Notion.
2. Calcula el Estado de cada una (no toca "Por revisar" ni "Descartar"):
   - Con deadline: pasado el día de cierre → Cerrada; faltan ≤ 2 días → Cierra en 2 días; faltan ≤ 7 → Cierra en 7 días.
   - Sin deadline: más de 15 días desde la Fecha detectada → Cerrada.
   - Si no: Nueva durante 48 h desde la Fecha detectada, después Abierta.
   - Una vacante Cerrada no se reabre sola.
3. En modo `aplicar`, escribe los cambios en Notion. En modo `simulacion` solo los informa en el registro.
4. Genera la web (`dist/`) con las vacantes no cerradas y la publica en GitHub Pages.

## Archivos

- `site/index.html`: la página (lee `vacantes.json`).
- `scripts/actualizar.mjs`: estados + generación de la web. Sin dependencias, Node 20.
- `.github/workflows/actualizar.yml`: horarios y publicación.
- `prototipo/`: versión de prueba con una muestra de datos fija.

## Configuración en GitHub (una vez)

1. **Settings → Secrets and variables → Actions → New repository secret**: nombre `NOTION_TOKEN`, valor el token de la integración de Notion.
2. En la misma pantalla, pestaña **Variables**: `MODO` = `simulacion`. Cámbiala a `aplicar` cuando el informe de simulación se vea bien.
3. **Settings → Pages → Source: GitHub Actions**. El dominio personalizado se mantiene en esa misma pantalla.
4. En Notion, la integración debe tener acceso a la base Vacantes (••• → Conexiones).

## Suscripción y boletín

- `suscripcion/`: Worker de Cloudflare (suscripcion.empleosconimpacto.com). Recibe el cuadro del sitio, confirma el correo y guarda en Brevo.
- `boletin/`: arma y envía los correos después de la primera publicación de la mañana, de lunes a viernes.

La rama `apertura` trae el cuadro, la política de privacidad y los interruptores encendidos. Para abrir:

1. Poner en `site/index.html` la clave pública de Turnstile.
2. Poner la fecha de vigencia en `site/privacidad.html` y `REVISAR_HASTA` (una semana después) en `boletin.yml`.
3. Unir `apertura` a `main` y correr `actualizar.yml`.
