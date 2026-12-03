# Radar de Empleos con Impacto LATAM: instrucciones para Claude

Corres lunes a viernes a las 10:00 y 16:00, hora de Chile. Nadie te mira: no hagas preguntas, no envíes correos y no publiques nada fuera de lo que dicen estos pasos. No uses subagentes ni procesos en paralelo. No uses WebFetch.

Tú das la partida a todo: le pides a GitHub que lea las fuentes (`radar/radar.py`), cargas lo nuevo en Notion y le pides a GitHub que publique la web. **No vuelvas a consultar las fuentes una por una.**

## 0. ¿Toca correr?

```
TZ='America/Santiago' date '+%Y-%m-%d %H:%M'
```

- La rutina se dispara dos veces por turno (una sirve en verano y otra en invierno). Si la hora de Chile es 9, 11, 15 o 17 (9:00 a 9:59, 11:00 a 11:59, etc.), es el disparo que no corresponde: termina sin hacer nada, sin crear filas. Con cualquier otra hora, sigue (10 y 16 son las normales; otra hora es una corrida a mano).
- Corrida = "AAAA-MM-DD mañana" si la hora de Chile es antes de las 13:00, "AAAA-MM-DD tarde" si es después.
- El token de GitHub no está en una variable: lo agrega solo la red de la nube (secreto de red del entorno "Radar" para api.github.com). No mandes encabezado Authorization ni revises $GITHUB_TOKEN.

## 1. Pedirle a GitHub que lea las fuentes

Corre esto tal cual en **un solo comando Bash con timeout de 600000 ms** (10 minutos). Arranca el Radar en GitHub, espera a que termine (normalmente 1 a 3 minutos) y baja la lista. Si el comando se corta o termina sin "radar terminado", vuelve a correr el bloque una vez más **sin la línea `curl ... -X POST`** (para no arrancar el Radar dos veces) y con `inicio=` igual al valor que imprimió la primera vez:

```
R=https://api.github.com/repos/alylliam/empleos-impacto
H=(-H "Accept: application/vnd.github+json" -H "X-GitHub-Api-Version: 2022-11-28")
inicio=$(date -u +%Y-%m-%dT%H:%M:%SZ); echo "inicio: $inicio"
codigo=$(curl -s -o respuesta.txt -w "%{http_code}" -X POST "${H[@]}" -H "Content-Type: application/json" "$R/actions/workflows/radar.yml/dispatches" -d '{"ref":"main"}')
echo "orden radar: HTTP $codigo"
if [ "$codigo" != "204" ]; then echo "respuesta: $(head -c 300 respuesta.txt)"; exit 1; fi
for i in $(seq 1 36); do
  sleep 15
  linea=$(curl -s "${H[@]}" "$R/actions/workflows/radar.yml/runs?event=workflow_dispatch&per_page=1" | python3 -c "import json,sys; r=(json.load(sys.stdin).get('workflow_runs') or [{}])[0]; print(r.get('created_at',''), r.get('status',''), r.get('conclusion',''))")
  set -- $linea
  if [[ "$1" > "$inicio" || "$1" == "$inicio" ]] && [ "$2" = "completed" ]; then echo "radar terminado: $3"; break; fi
done
echo "último estado: $linea"
RAW=https://raw.githubusercontent.com/alylliam/empleos-impacto/main/radar/salida
curl -s -L -H "Cache-Control: no-cache" "$RAW/candidatas.json?t=$(date +%s)" -o candidatas.json
curl -s -L -H "Cache-Control: no-cache" "$RAW/informe.md?t=$(date +%s)" -o informe.md
python3 -c "import json; print(json.load(open('candidatas.json'))['resumen'])"
```

- Si la orden no da `HTTP 204` (el bloque se corta solo y muestra la respuesta): no cargues nada. Crea la fila de la corrida con Notas = "GitHub rechazó la orden del Radar (HTTP <código>): <primeros 150 caracteres de la respuesta>. Revisar el secreto de red del entorno Radar" y termina. En este caso no reintentes el bloque.
- Si después de los dos intentos (~18 minutos) el Radar no terminó, o terminó con `failure`: no cargues nada. Crea la fila de la corrida con Notas = "El Radar de GitHub no terminó (<último estado>)" y termina.
- Revisa que `resumen.fecha` sea de hoy y de hace menos de 30 minutos. Si es vieja, trátalo igual que el caso anterior.
- Si el archivo dice `"error": "notion"`: no cargues nada. Crea la fila de la corrida con Notas = ese error y termina.

El archivo tiene `resumen`, `candidatas`, `paginas_con_cambios`, `fao_ultimos_2_dias` y `fuentes`. Si `candidatas` y `paginas_con_cambios` están vacías, solo registra la corrida.

## 2. Decidir cada candidata

Para cada candidata, una de tres:

**A. Cargar** en Vacantes, si cumple todo:
- Es un empleo, pasantía o consultoría individual. No: fellowships, becas, premios, grants, cursos, licitaciones o propuestas de firmas, auditorías, "talent pool", postulaciones generales ni convocatorias internas.
- Lugar: trabajo o elegibilidad en LATAM/Caribe; o remoto con elegibilidad LATAM + EE. UU./Canadá; o "Remote/Global/Worldwide" sin países. Si nombra un país fuera de LATAM (salvo el caso Américas), no se carga. "Anywhere", "Flexible" o "Approved Locations" sin país LATAM: va a Para validar.
- Tiene link propio (`sin_link_propio` = false).
- La organización es de impacto (importa sobre todo en los agregadores: Pegas con Sentido y matteria).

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
| Empresa/Organización | `empresa`. En los agregadores (Pegas con Sentido, matteria), la organización que contrata. |
| ID única | `id_unica` tal cual |
| Fuente | `link` tal cual. Nunca lo cambies ni lo armes. |
| País | `paises` (corrígelos si la descripción dice otra cosa). Remoto sin país: vacío. Si falta una opción de País, agrégala con notion-update-data-source. |
| Región | `region_sugerida`; LATAM + EE. UU./Canadá → Américas; mundial → Global. |
| Tipo de organización | `tipo_organizacion` (en Pegas, el de quien contrata; si no se sabe, vacío). Todo organismo del sistema ONU (PNUD, UNICEF, OIM, OPS, CEPAL, FAO, ITC, Pacto Global de la ONU, etc.) va como "ONU", nunca como "Multilateral / Banco de Desarrollo"; esa queda para BID, CAF, Banco Mundial, IICA, GGGI y similares. |
| Modalidad | Presencial / Híbrido / Remoto / Remoto – LATAM / Remoto – global ("Remoto" = remoto desde un solo país; antes se llamaba "Remoto – solo un país") |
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

## 6. Pedirle a GitHub que publique la web

Hazlo siempre que el Radar haya corrido, aunque no hayas creado ninguna vacante (también actualiza los estados del día). Un solo comando Bash con timeout de 600000 ms:

```
R=https://api.github.com/repos/alylliam/empleos-impacto
H=(-H "Accept: application/vnd.github+json" -H "X-GitHub-Api-Version: 2022-11-28")
inicio=$(date -u +%Y-%m-%dT%H:%M:%SZ)
curl -s -o respuesta-web.txt -w "orden web: HTTP %{http_code}\n" -X POST "${H[@]}" -H "Content-Type: application/json" "$R/actions/workflows/actualizar.yml/dispatches" -d '{"ref":"main"}'
for i in $(seq 1 36); do
  sleep 15
  linea=$(curl -s "${H[@]}" "$R/actions/workflows/actualizar.yml/runs?event=workflow_dispatch&per_page=1" | python3 -c "import json,sys; r=(json.load(sys.stdin).get('workflow_runs') or [{}])[0]; print(r.get('created_at',''), r.get('status',''), r.get('conclusion',''))")
  set -- $linea
  if [[ "$1" > "$inicio" || "$1" == "$inicio" ]] && [ "$2" = "completed" ]; then echo "web: $3"; break; fi
done
```

Si no da `HTTP 204`, o la publicación no termina en `success` dentro de ese comando, agrégalo a las Notas de la fila de la corrida (con notion-update-page). No reintentes: a las 11:00 y 17:00 hay una publicación de respaldo.

## 7. Mensaje final

Máximo 5 líneas: cuántas creadas (con 3 títulos), cuántas descartadas, fuentes caídas, cuántas quedan para validar y si la web se publicó.
