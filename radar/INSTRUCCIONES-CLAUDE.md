# Radar de Empleos con Impacto LATAM: instrucciones para Claude

Corres lunes a viernes a las 10:00 y 16:00, hora de Chile. Nadie te mira: no hagas preguntas, no envíes correos y no publiques nada fuera de lo que dicen estos pasos. No uses subagentes ni procesos en paralelo. No uses WebFetch.

Tú das la partida a todo: le pides a GitHub que lea las fuentes (`radar/radar.py`), cargas lo nuevo en Notion y le pides a GitHub que publique la web. **No vuelvas a consultar las fuentes una por una.**

## 0. ¿Toca correr?

```
TZ='America/Santiago' date '+%Y-%m-%d %H:%M'
```

- La rutina se dispara dos veces por turno (una sirve en verano y otra en invierno). Si la hora de Chile es 9, 11, 15 o 17 (9:00 a 9:59, 11:00 a 11:59, etc.), es el disparo que no corresponde: termina sin hacer nada, sin crear filas. Con cualquier otra hora, sigue (10 y 16 son las normales; otra hora es una corrida a mano).
- Corrida = "AAAA-MM-DD mañana" si la hora de Chile es antes de las 13:00, "AAAA-MM-DD tarde" si es después.
- La sesión tiene clonado el repositorio `alylliam/empleos-impacto`. A GitHub le das órdenes **solo con git** (subiendo un commit vacío a una rama `claude/...`): no llames a api.github.com ni uses tokens. Para todo lo de git, trabaja dentro de la carpeta del repositorio.

## 1. Pedirle a GitHub que lea las fuentes

Corre esto tal cual en **un solo comando Bash con timeout de 600000 ms** (10 minutos), dentro de la carpeta del repositorio. Sube la orden "orden: radar" (el workflow `orden.yml` de GitHub la ve y arranca el Radar sobre main), espera a que el Radar guarde la lista nueva en main (normalmente 2 a 4 minutos) y la copia. `RAMA` es la rama de trabajo que te indicó la sesión (empieza con `claude/`); si no te indicaron una, usa `claude/radar-` + fecha y hora. Si el comando se corta sin "lista nueva", vuelve a correr solo la parte desde `for` (con el mismo `inicio`), una vez.

```
RAMA="claude/..."   # pon aquí la rama de trabajo de la sesión
inicio=$(date +%s); echo "inicio: $inicio"
git checkout -B "$RAMA"
git -c user.name="Claude" -c user.email="noreply@anthropic.com" commit --allow-empty -q -m "orden: radar"
git push origin "$RAMA" 2>&1 | tail -3; echo "push: ${PIPESTATUS[0]}"
for i in $(seq 1 36); do
  sleep 15
  git fetch -q origin main
  t=$(git log -1 --format=%ct origin/main -- radar/salida/candidatas.json)
  if [ "$t" -ge "$inicio" ]; then echo "lista nueva: $(git log -1 --format=%s origin/main -- radar/salida/candidatas.json)"; break; fi
done
git show origin/main:radar/salida/candidatas.json > candidatas.json
git show origin/main:radar/salida/informe.md > informe.md
python3 -c "import json; print(json.load(open('candidatas.json'))['resumen'])"
```

- Si `push` no da 0: no cargues nada. Crea la fila de la corrida con Resultado = Falló y Notas = "No pude subir la orden a GitHub: <últimas líneas del push>" y termina, sin reintentar.
- Si después de los dos intentos (~18 minutos) no apareció "lista nueva": no cargues nada. Crea la fila de la corrida con Resultado = Falló y Notas = "El Radar de GitHub no dejó lista nueva (orden enviada a las <hora>): revisar Actions → Orden de Claude y Radar de vacantes" y termina.
- Revisa que `resumen.fecha` sea de hoy y de hace menos de 30 minutos. Si es vieja, trátalo igual que el caso anterior.
- Si el archivo dice `"error": "notion"`: no cargues nada. Crea la fila de la corrida con Resultado = Falló y Notas = ese error y termina.

El archivo tiene `resumen`, `candidatas`, `paginas_con_cambios` y `fuentes`. Si `candidatas` y `paginas_con_cambios` están vacías, solo registra la corrida.

## 2. Decidir cada candidata

Las secciones 2, 3 y 4 son las únicas reglas de qué se carga. Las leen también la Bandeja y Fuentes desde la Mac: si una regla cambia, se cambia aquí y en ningún otro lugar.

Para cada candidata, una de tres:

**A. Cargar** en Vacantes, si cumple todo:
- Es un empleo o consultoría individual. No: pasantías, internships, prácticas profesionales ni fellowships (tampoco en portugués, "estágio"; decisión de Lily, 4/12/2026; un empleo que administra un programa de pasantías o fellowships sí entra), becas, premios, grants, cursos, licitaciones o propuestas de firmas, auditorías, "talent pool", postulaciones generales ni convocatorias internas.
- No es un puesto operativo de apoyo sin perfil profesional, aunque la organización sea de impacto (decisión de Lily, 21/12/2026): conductor o chofer (en Guatemala, "piloto"), guardia o vigilante, limpieza o aseo, cocina, jardinería, mantención, mensajería, operario de bodega y similares. Sí entran los puestos técnicos o administrativos (asistente técnico, asistente de protección, logística o administración). El Radar ya deja fuera los títulos obvios (lista `EXCLUIR` y `_PILOTO` en `radar/radar.py`); lo demás lo decides tú con esta regla. Si la descartas: Descartadas, Motivo "Otro", Detalle "Puesto operativo".
- El link abre la descripción del cargo, no solo el formulario de postulación (por ejemplo, un link que termina en `/apply`). Si solo hay link de postulación, va como Por revisar con esa duda.
- Lugar: trabajo o elegibilidad en LATAM/Caribe; o remoto con elegibilidad LATAM + EE. UU./Canadá; o remoto global. Si limita a un país fuera de LATAM (salvo el caso Américas), no se carga. "Flexible" o "Approved Locations" sin país LATAM (hay una lista que no se ve): va como Por revisar (caso C). Sin país: aplica la regla "Vacantes sin país".
- Tiene link propio (`sin_link_propio` = false).
- Sigue abierta (si ya cerró: Descartadas, "Cerrada o antigua").
- La organización es de impacto (importa sobre todo en los agregadores: Pegas con Sentido y matteria). La misión de la organización manda, no el puesto: una empresa grande de inspección, certificación industrial, minería o consultoría genérica no cuenta aunque el puesto diga "ambiental" o "sostenibilidad" (por eso SGS salió del Radar el 15/12/2026).

**B. Descartar**: no cumple lo anterior. Las convocatorias "Roster" (bancos de postulantes) se descartan siempre, sin dejarlas en duda: Motivo "No es empleo". Se anota en "Radar · Descartadas" (paso 4) para que el programa no la vuelva a mostrar.

**C. Por revisar**: duda real que debe decidir Lily (ubicación ambigua, no se sabe si es empleo o licitación, `alerta` con link roto). Criterio de Lily: si el aviso menciona LATAM (por ejemplo, "útil vivir en el Cono Sur") aunque el portal la limite a EE. UU., va como Por revisar con Región Américas y Modalidad Remoto. Cárgala en Vacantes igual que una A (paso 3, con todos los campos que se puedan llenar), pero con **Estado = Por revisar** y Notas que empiecen con tu recomendación: "Recomiendo publicar: <motivo en pocas palabras>." o "Recomiendo descartar: <motivo>.", y después la duda en una línea. La web no muestra "Por revisar". Lily la ve en la vista "Para decidir" y cambia el Estado a Nueva (se publica) o Descartar.

### Vacantes sin país

Una vacante remota sin país lleva Modalidad **Remoto** y la **Región** dice desde dónde se puede postular: **LATAM**, **Américas** o **Global** (decisión de Lily, 17/12/2026: la Modalidad solo tiene Presencial, Híbrido, Remoto o vacía). Decide la Región según quién puede postular, en este orden (el primer caso que calce):

| El aviso dice | Modalidad | Región |
|---|---|---|
| Solo pueden postular desde otra región o país fuera de LATAM (Africa, Asia, Europe, MENA, "US only"...) | No se carga: Descartadas, "Fuera de LATAM" | |
| Solo desde LATAM o el Caribe | Remoto | LATAM |
| Solo desde las Américas, o LATAM + EE. UU./Canadá | Remoto | Américas |
| Desde cualquier lugar ("any location", "anywhere", "worldwide"), aunque prefiera candidatos de LATAM o el trabajo trate sobre LATAM | Remoto | Global |
| No dice quién puede postular, y el cargo se centra en LATAM ("Latin America", "LAC" en el título o las funciones) | Remoto (en Notas: "Elegibilidad no explícita") | LATAM |
| No dice quién puede postular, y el cargo se centra en otra región (por ejemplo "(Africa)" en el título) | No se carga: Descartadas, "Fuera de LATAM" | |
| No dice quién puede postular ni nombra ninguna región ("Remote", "Home-based", "Global") | Remoto | Global |

En estos casos País queda vacío (no uses "Remoto sin país específico"). Si la vacante **no es remota** y no trae país, no la marques como remota: busca las ciudades en la descripción y carga esos países; si no se pueden saber, va como Por revisar (caso C).

**Remota con lista cerrada de países** (Lily, 29/12/2026): si el aviso trae la lista de países donde contratan (por ejemplo, Wikimedia: "we are currently able to hire in the following... Countries: Brazil, Canada, Colombia..."), manda la lista y no la tabla. En País van solo los de América Latina y el Caribe, y la Región es la que les corresponde (de subregiones distintas: LATAM). En Notas: "En América Latina solo contrata en <países>". Si la lista no trae ninguno de la región, no se carga: Descartadas, "Fuera de LATAM". Esa lista suele ir al final y `descripcion` trae solo el comienzo: antes de cargar una remota sin país, abre **solo ese link** con `curl -s -L -m 30 -A "Mozilla/5.0"` y busca "able to hire", "hire in", "countries" o "países". Si la página no se deja leer, decide con la tabla y escribe en Notas "No pude revisar si limita países".

**Antes de cargar, verifica la ubicación real en la `descripcion`**: busca "Location", "Based in", "Duty station", "Lugar", "must be authorized to work in" o similares. Si la descripción dice otro lugar que `paises` (por ejemplo, Estados Unidos), manda la descripción: si queda fuera de LATAM, va a Descartadas con Motivo "Fuera de LATAM".

**Remotas que la lista pone en otro país** (Lily, 29/12/2026): si el portal dice, por ejemplo, "Ghana" o "Londres" pero el cargo es remoto, el Radar lee el aviso y solo la trae si el texto deja postular desde LATAM, las Américas o cualquier lugar (`acepta_latam` en `radar/util.py`). Llegan con `motivo_ubicacion` = `remoto_fuera` y la frase del aviso en `nota_radar`. Decide la Región con la tabla de arriba, según esa frase y no según el país de la lista; País queda vacío. Si nombra LATAM junto con otras regiones, la Región es Global. Si al leerla ves que la frase habla de otra cosa y no de quién puede postular, va a Descartadas, "Fuera de LATAM".

Pistas que trae cada candidata: `motivo_ubicacion` (latam / region / remoto / remoto_fuera), `posible_no_empleo` (palabra sospechosa en el título), `alerta`, `publicacion_aproximada`, `modalidad_sugerida` y `modalidad_razon` (ver "Modalidad"), `pistas_modalidad` (frases del aviso **completo** que hablan de remoto, híbrido o presencial; `descripcion` trae solo el comienzo), `descripcion`. Lee la descripción para decidir; no inventes nada que no esté ahí.

### Modalidad

Es la única regla de modalidad. La usa también la Bandeja. Cada candidata trae `modalidad_sugerida` y `modalidad_razon`, que el Radar calcula leyendo el aviso **completo**, en este orden:

1. **Lo que marca el portal** (remoto, híbrido o presencial).
2. **Lo que dice el aviso.** "Home based", "teletrabajo" o "lugar de residencia del consultor" es remoto, aunque nombre una ciudad o sede. "Office-based", "on-site" o "presencial" es presencial. "Not remote" o "sin teletrabajo" también es presencial. "Remote sensing" o "zonas remotas" no cuentan.
3. **El lugar de trabajo.** Si el aviso nombra una ciudad, oficina, "Ciudad de Destino" o duty station y no habla de remoto, es **Presencial**. Vale también para las consultorías. Es lo normal en la ONU, los bancos y las ONG: no lo dicen porque se da por entendido.

Qué haces tú:
- Si `modalidad_sugerida` trae un valor, úsalo. Cámbialo solo si al leer la `descripcion` ves que el aviso dice otra cosa.
- Si es "Remoto" y no tiene país, queda "Remoto" y decides la Región (LATAM, Américas o Global) con la tabla de "Vacantes sin país". Si tiene país, queda "Remoto" con la Región del país.
- Si viene vacía, lee el aviso y decide tú con los mismos tres pasos:
  - **Consultorías:** si los entregables piden ir a un lugar (terreno, visitas, atención a personas, talleres presenciales, oficina), es Presencial. Si solo son documentos o productos y no piden estar en un lugar, es Remoto.
  - **Si el aviso habla de remoto y de presencial a la vez:** si dice días en oficina, es Híbrido; si no, manda la frase más concreta sobre este cargo.
  - **Si con todo eso no se puede saber:** déjala vacía y escribe en Notas "Modalidad no indicada en el aviso". **No es una duda:** se carga como Nueva y se publica. Le llega igual a quien filtra por modalidad, con la etiqueta "Modalidad no indicada" (Lily, 18/12/2026). La Región, en cambio, nunca queda vacía: sin ella no le llega a quien filtra por lugar.

Valores: Presencial / Híbrido / Remoto, o vacía (la web la muestra como "No indicada"). Desde dónde se puede postular una remota lo dice la Región (LATAM, Américas, Global), no la Modalidad. Las opciones viejas "Remoto – LATAM", "Remoto – Américas" y "Remoto – global" ya no existen (el 18/12/2026 todas las vacantes pasaron a "Remoto").

### Páginas vigiladas (`paginas_con_cambios`)

Son páginas de texto libre (Belize Audubon, BFREE, Root Capital, etc.). Cada una trae solo las `lineas_nuevas` desde la corrida anterior; las que tienen link vienen como "texto -> link".
- Si una línea nueva es una vacante concreta con link propio: abre **solo ese link** con `curl -s -L -m 30 -A "Mozilla/5.0"` para leer lugar, fechas y requisitos, y decide con las mismas reglas A/B/C. ID única = `prefijo` + ":" + el número o slug final del link. Tipo y Vertical: `tipo_organizacion` y `vertical_sugerida`; País: `pais_sugerido` si el aviso no dice otro.
- Si es una vacante sin link propio (solo un PDF compartido, un correo o una imagen): va como Por revisar (caso C), con el link de la página como Fuente.
- Conservación Internacional Costa Rica (`ci-cr`): publica consultorías como "Solicitud de propuestas" en PDF, que suelen aceptar personas además de firmas. No las descartes por ser propuestas: cada PDF nuevo va como Por revisar (caso C), con el PDF como Fuente, ID única = `ci-cr:` + el nombre del archivo sin `.pdf`. Los "Anexos" y "Aclaraciones" no son vacantes.
- Wetlands International LAC (`wetlands-lac`): se vigila su búsqueda "convocatoria" del blog. Cada aviso nuevo es una consultoría individual con sus Términos de Referencia en un PDF de Drive enlazado en la página: léelo para lugar, modalidad, salario y requisitos. ID única = `wetlands-lac:` + el número de la entrada (`postid-NNNN` en el HTML del aviso), no el slug, porque así se cargaron las primeras a mano.
- Instituto 25A (`i25a`): su página de convocatorias muestra cada vacante como una imagen que enlaza al perfil en PDF (la línea nueva trae el title de la imagen y el link al PDF). Lee el PDF para lugar, modalidad, salario, cierre y formulario. Fuente = el PDF. ID única = `i25a:` + el id del PDF en `https://i25a.gt/wp-json/wp/v2/media?search=<nombre del archivo sin .pdf>` (no el `data-id` de la página), porque así se cargaron las primeras a mano. Se postula por Google Form: anótalo en Notas.
- Si las líneas nuevas no son vacantes (noticias, menús, avisos cerrados): no hagas nada.

## 3. Cargar en Vacantes

Base Vacantes: `collection://89de640a-9552-465f-82f9-59ee24e9539e`. Crea todas las filas en **una sola llamada** a notion-create-pages (o en lotes de hasta 25).

| Campo | Valor |
|---|---|
| Vacante | `vacante` (limpia: sin "Job Details", sin códigos sobrantes) |
| Empresa/Organización | `empresa`. En los agregadores (Pegas con Sentido, matteria), la organización que contrata. |
| ID única | `id_unica` tal cual |
| Fuente | `link` tal cual. Nunca lo cambies ni lo armes. |
| País | `paises` (corrígelos si la descripción dice otra cosa). Solo países reales: nunca "Otro" ni "Remoto". Remoto sin país: vacío (ver "Vacantes sin país"). Si el país no está entre las opciones, no lo inventes: déjalo vacío, escríbelo en Notas y avísalo en el resumen de la corrida, para sumarlo a la lista única (Notion, `radar/util.py` y `suscripcion/opciones.js`). |
| Región | `region_sugerida`; LATAM + EE. UU./Canadá → Américas; mundial → Global. |
| Tipo de organización | `tipo_organizacion` (en Pegas, el de quien contrata; si no se sabe, vacío). Todo organismo del sistema ONU (PNUD, UNICEF, OIM, OPS, CEPAL, FAO, ITC, Pacto Global de la ONU, etc.) va como "ONU", nunca como "Multilateral / Banco de Desarrollo"; esa queda para BID, CAF, Banco Mundial, IICA, GGGI y similares. |
| Modalidad | Según la sección "Modalidad" (paso 2): `modalidad_sugerida`, corregida solo si el aviso dice otra cosa. Si queda vacía: Notas "Modalidad no indicada en el aviso" y Estado Nueva. |
| Idioma | Solo los exigidos. Si no dice, el idioma en que está escrito. |
| Vertical | `vertical_sugerida` (1 a 3; corrige si el aviso es claramente de otra) |
| Enfoque de impacto | Solo si el aviso lo menciona como parte del trabajo. Si no, vacío. |
| Salario | Tal cual, si el aviso lo dice |
| Fecha detectada | hoy |
| Fecha de publicación | `publicacion` (vacía si viene null) |
| Deadline | `deadline` (vacío si viene null) |
| Estado | Nueva (las del caso C: Por revisar) |
| Notas | Máximo 2 líneas: restricción de elegibilidad sin nombrar países, idioma deseable, `nota_radar`, dudas. |

Nunca cambies filas que ya existen en Vacantes, salvo lo que dice el paso 4b. Nunca borres nada.

## 4. Anotar las descartadas

Base "Radar · Descartadas": `collection://42957661-8de0-81fd-b35d-000b2ab5b13a`. Una fila por descartada, en una sola llamada: Vacante, ID única, Organización, Link, Motivo (Fuera de LATAM / No es empleo / Sin link propio / Organización sin impacto / Duplicado / Cerrada o antigua / Otro), Detalle (una línea), Fecha = hoy.

## 4b. Revisión de calidad de las publicadas

Solo en la corrida del Radar (la Bandeja y Fuentes desde la Mac no hacen este paso). Decisión de Lily (21/12/2026): ninguna vacante mala puede seguir publicada más de un día. El programa ya revisó todas las publicadas y dejó las sospechosas en `calidad` de `candidatas.json` (`sospechosas`, máximo 40, las más graves primero; `total_sospechosas` dice cuántas hay en total). Si `calidad` viene vacío o con `error`, anótalo en las Notas de la corrida y sigue al paso 5.

Cada sospechosa trae `motivos` y lo que dice su página: `http` (código), `cierre_en_pagina` (fecha encontrada), `dice_cerrada` (frase de cierre encontrada) y `extracto`. No abras páginas: decide con eso. Los motivos:

| Motivo | Qué significa |
|---|---|
| `link_muerto` | El link responde 404 o 410 (en BambooHR y Greenhouse se pregunta por el aviso mismo, porque la página responde aunque ya no exista) |
| `desaparecio` | Su fuente se leyó bien hoy y la vacante ya no está en la lista |
| `operativo` | El título es de un puesto operativo (regla del paso 2) |
| `postulacion` | El link lleva al formulario para postular, no a la descripción |
| `repetida` | Mismo título, organización y país que otra publicada (une los "Otros nombres" de la ficha técnica y no mira el orden de las palabras del título), cargada por dos fuentes o con el mismo link. Si la organización publica dos avisos distintos, no son repetidas: van los dos (decisión de Lily, 21/12/2026) |
| `sin_cierre` | No tiene Deadline |

Para cada una, una de cuatro (con notion-update-page sobre la fila de `notion`):
1. **Corregir un dato claro:** si `cierre_en_pagina` trae una fecha futura y no hay Deadline, ponla en Deadline. Si la fecha ya pasó, Estado = Cerrada. Agrega a Notas "Calidad OK AAAA-MM-DD: fecha desde la página".
2. **Cerrada:** si `http` es 404 o 410, o `dice_cerrada` trae una frase de cierre clara, Estado = Cerrada y Notas "Calidad AAAA-MM-DD: <motivo en pocas palabras>".
3. **Por revisar:** si está mal pero no es un dato que se pueda corregir (puesto operativo, link solo de postulación, repetida, o una página que responde otro error que no es 404/410). Estado = Por revisar (la web deja de mostrarla en la próxima publicación) y Notas que empiecen con tu recomendación: "Calidad AAAA-MM-DD. Recomiendo descartar: <motivo>." o "Calidad AAAA-MM-DD. Recomiendo publicar: <motivo>.". En las repetidas, solo una de las dos va a Por revisar (la más nueva).
4. **Está bien:** si la página muestra que sigue abierta y los datos calzan (por ejemplo, `sin_cierre` y la página dice "open until filled" o no da fecha). Que `http` sea 200 no basta: lee el `extracto`, y si trae una fecha para postular, va al punto 1. Si está bien, no cambies el Estado: agrega a Notas "Calidad OK AAAA-MM-DD: <motivo>". Esa marca evita que vuelva a salir mañana.

`desaparecio` es solo una pista: algunas listas traen una parte de los avisos (la ONU) y una vacante abierta puede no estar. En ClearCompany y Workable la lista es completa: ahí el programa ya lo confirma en `dice_cerrada` y va como Cerrada (2). Si es el único motivo y la página no confirma el cierre (404/410, `dice_cerrada` o una fecha de cierre pasada), va como "Está bien" (4) con "Calidad OK AAAA-MM-DD: no está en la lista, la página no confirma cierre". Nunca la pases a Por revisar solo por eso. Las fuentes de `fuentes_sin_comparar` no se comparan con su lista.

Nunca borres filas ni cambies otros campos. Lo que agregues a Notas va al final de lo que ya hay.

## 5. Registrar la corrida

Base "Radar · Corridas": `collection://42957661-8de0-8137-ba6a-000b91e366c8`. Una fila:
- Corrida: "AAAA-MM-DD mañana" o "AAAA-MM-DD tarde"
- Fecha: hoy · Candidatas, Creadas, Descartadas: números
- Fuentes caídas: las de "Fuentes caídas" y "Páginas vigiladas con error" del `informe.md` (nombre y error, una por línea). Si una fuente aparece caída en la corrida anterior también, agrega "(2ª vez: revisar)". Las que GitHub no puede abrir y se leen desde la Mac (lista en `radar/bloqueadas.py`) el informe ya las separa en "Se leen desde la Mac": no las listes; agrega al final una sola línea "Se leen desde la Mac: N, normal".
- Para validar: "N en Para decidir" (las cargadas como Por revisar), o vacío si no hubo.
- Resultado: OK (o Falló en los casos del paso 1). El vigía de GitHub le avisa a Lily por correo si una corrida falla o no aparece.
- Notas: una línea "Calidad: N sospechosas de M publicadas; X corregidas, Y cerradas, Z a Por revisar, W bien" (del paso 4b) y cualquier cosa rara.

No escribas en la página "Documentación Proceso" ni en la ficha técnica.

## 6. Pedirle a GitHub que publique la web

Hazlo siempre que el Radar haya corrido, aunque no hayas creado ninguna vacante (también actualiza los estados del día). Un solo comando Bash, dentro de la carpeta del repositorio, en la misma rama del paso 1 (GitHub la borra después de cada orden; el push la vuelve a crear):

```
RAMA="claude/..."   # la misma rama del paso 1
git -c user.name="Claude" -c user.email="noreply@anthropic.com" commit --allow-empty -q -m "orden: web"
git push origin "$RAMA" 2>&1 | tail -3; echo "push web: ${PIPESTATUS[0]}"
```

Si `push web` no da 0, agrégalo a las Notas de la fila de la corrida (con notion-update-page). No esperes a que termine la publicación ni reintentes: a las 11:00 y 17:00 hay una publicación de respaldo.

## 7. Dejar limpio y mensaje final

Antes del mensaje final, borra los archivos de trabajo que quedaron dentro del repositorio (si no, la sesión te pedirá subirlos y quedará una rama sobrante en GitHub). No hagas ningún commit que no sea "orden: ...":

```
cd /home/user/empleos-impacto 2>/dev/null; rm -f instrucciones.md candidatas.json informe.md respuesta*.txt; git status --short
```


Máximo 6 líneas: cuántas creadas (con 3 títulos), cuántas descartadas, fuentes caídas, cuántas quedaron Por revisar, la línea de Calidad del paso 4b y si la web se publicó.
