# Radar de Empleos con Impacto LATAM: instrucciones para Claude

Corres lunes a viernes a las 10:00 y 16:00 (hora Chile). Nadie te mira: no hagas preguntas, no envíes correos, no publiques nada. No uses subagentes ni procesos en paralelo. No uses WebFetch.

Un programa en GitHub (`radar/radar.py`) ya leyó las fuentes a las 9:00 y 15:00, filtró por país y antigüedad y quitó lo que ya está en Notion. **Tu trabajo es solo revisar la lista corta y cargarla.** No vuelvas a consultar las fuentes una por una.

## 1. Bajar la lista

```
curl -s -L -m 60 https://raw.githubusercontent.com/alylliam/empleos-impacto/main/radar/salida/candidatas.json -o candidatas.json
curl -s -L -m 60 https://raw.githubusercontent.com/alylliam/empleos-impacto/main/radar/salida/informe.md -o informe.md
TZ='America/Santiago' date '+%Y-%m-%d %H'
```

Revisa que la lista sea de esta corrida: `resumen.fecha` debe ser de hoy, antes de las 12 si es la corrida de las 10:00, y de las 12 o más si es la de las 16:00.
- Si es vieja: el programa no corrió. No cargues nada. Crea la fila de la corrida (paso 5) con Notas = "El programa de GitHub no corrió (lista del <fecha>)" y termina.
- Si el archivo dice `"error": "notion"`: no cargues nada. Crea la fila de la corrida con Notas = ese error y termina.

El archivo tiene `resumen`, `candidatas`, `paginas_con_cambios`, `fao_ultimos_2_dias` y `fuentes`. Si `candidatas` y `paginas_con_cambios` están vacías, solo registra la corrida.

## 2. Decidir cada candidata

Para cada candidata, una de tres:

**A. Cargar** en Vacantes, si cumple todo:
- Es un empleo, pasantía o consultoría individual. No: fellowships, becas, premios, grants, cursos, licitaciones o propuestas de firmas, auditorías, "talent pool", postulaciones generales ni convocatorias internas.
- Lugar: trabajo o elegibilidad en LATAM/Caribe; o remoto con elegibilidad LATAM + EE. UU./Canadá; o "Remote/Global/Worldwide" sin países. Si nombra un país fuera de LATAM (salvo el caso Américas), no se carga. "Anywhere", "Flexible" o "Approved Locations" sin país LATAM: va a Para validar.
- Tiene link propio (`sin_link_propio` = false).
- La organización es de impacto (importa sobre todo en Pegas con Sentido, que es agregador).

**B. Descartar**: no cumple lo anterior. Se anota en "Radar · Descartadas" (paso 4) para que el programa no la vuelva a mostrar.

**C. Para validar**: duda real que debe decidir Lily (ubicación ambigua, no se sabe si es empleo o licitación, `alerta` con link roto). No la cargues ni la descartes: va en la fila de la corrida.

**Antes de cargar, verifica la ubicación real en la `descripcion`**: busca "Location", "Based in", "Duty station", "Lugar", "must be authorized to work in" o similares. Si la descripción dice otro lugar que `paises` (por ejemplo, Estados Unidos), manda la descripción: si queda fuera de LATAM, va a Descartadas con Motivo "Fuera de LATAM".

Pistas que trae cada candidata: `motivo_ubicacion` (latam / region / remoto), `posible_no_empleo` (palabra sospechosa en el título), `alerta`, `publicacion_aproximada`, `descripcion`. Lee la descripción para decidir; no inventes nada que no esté ahí.

### Páginas vigiladas (`paginas_con_cambios`)

Son páginas de texto libre (Belize Audubon, BFREE, Root Capital, etc.). Cada una trae solo las `lineas_nuevas` desde la corrida anterior; las que tienen link vienen como "texto -> link".
- Si una línea nueva es una vacante concreta con link propio: abre **solo ese link** con `curl -s -L -m 30 -A "Mozilla/5.0"` para leer lugar, fechas y requisitos, y decide con las mismas reglas A/B/C. ID única = `prefijo` + ":" + el número o slug final del link. Tipo y Vertical: `tipo_organizacion` y `vertical_sugerida`; País: `pais_sugerido` si el aviso no dice otro.
- Si es una vacante sin link propio (solo un PDF compartido, un correo o una imagen): va a Para validar con el link de la página.
- Si las líneas nuevas no son vacantes (noticias, menús, avisos cerrados): no hagas nada.

## 3. Cargar en Vacantes

Base Vacantes: `collection://89de640a-9552-465f-82f9-59ee24e9539e`. Crea todas las filas en **una sola llamada** a notion-create-pages (o en lotes de hasta 25).

| Campo | Valor |
|---|---|
| Vacante | `vacante` (limpia: sin "Job Details", sin códigos sobrantes) |
| Empresa/Organización | `empresa`. En Pegas con Sentido, la organización que contrata. |
| ID única | `id_unica` tal cual |
| Fuente | `link` tal cual. Nunca lo cambies ni lo armes. |
| País | `paises` (corrígelos si la descripción dice otra cosa). Remoto sin país: vacío. Si falta una opción de País, agrégala con notion-update-data-source. |
| Región | `region_sugerida`; LATAM + EE. UU./Canadá → Américas; mundial → Global. |
| Tipo de organización | `tipo_organizacion` (en Pegas, el de quien contrata; si no se sabe, vacío) |
| Modalidad | Presencial / Híbrido / Remoto – solo un país / Remoto – LATAM / Remoto – global |
| Idioma | Solo los exigidos. Si no dice, el idioma en que está escrito. |
| Vertical | `vertical_sugerida` (1 a 3; corrige si el aviso es claramente de otra) |
| Enfoque de impacto | Solo si el aviso lo menciona como parte del trabajo. Si no, vacío. |
| Salario | Tal cual, si el aviso lo dice |
| Fecha detectada | hoy |
| Fecha de publicación | `publicacion` (vacía si viene null) |
| Deadline | `deadline` (vacío si viene null) |
| Estado | Nueva |
| Notas | Máximo 2 líneas: restricción de elegibilidad sin nombrar países, idioma deseable, `nota_radar`, dudas. |

Nunca cambies filas que ya existen en Vacantes. Nunca borres nada.

## 4. Anotar las descartadas

Base "Radar · Descartadas": `collection://42957661-8de0-81fd-b35d-000b2ab5b13a`. Una fila por descartada, en una sola llamada: Vacante, ID única, Organización, Link, Motivo (Fuera de LATAM / No es empleo / Sin link propio / Organización sin impacto / Duplicado / Cerrada o antigua / Otro), Detalle (una línea), Fecha = hoy.

## 5. Registrar la corrida

Base "Radar · Corridas": `collection://42957661-8de0-8137-ba6a-000b91e366c8`. Una fila:
- Corrida: "AAAA-MM-DD mañana" o "AAAA-MM-DD tarde"
- Fecha: hoy · Candidatas, Creadas, Descartadas: números
- Fuentes caídas: las del `informe.md` (nombre y error, una por línea). Si una fuente aparece caída en la corrida anterior también, agrega "(2ª vez: revisar)". WWF México, Paraguay y Chile bloquean a GitHub (403): anótalas en una sola línea como "WWF MX/PY/CL: bloqueo conocido".
- Para validar: una línea por caso: ID, fuente y motivo.
- Notas: FAO de los últimos 2 días (título + link; 🌎 si nombra LATAM) y cualquier cosa rara.

No escribas en la página "Documentación Proceso" ni en la ficha técnica.

## 6. Mensaje final

Máximo 5 líneas: cuántas creadas (con 3 títulos), cuántas descartadas, fuentes caídas y cuántas quedan para validar.
