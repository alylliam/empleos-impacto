---
name: post-vacante-linkedin
description: Arma las piezas de LinkedIn de Empleos con Impacto LATAM (carrusel de vacantes nuevas, carrusel de vacantes que cierran esta semana, lista en slides, post suelto de una vacante o post mensual de organizaciones poco conocidas), con imágenes 1080x1350 y el texto listo para copiar. Úsala cuando Lily pegue una vacante, un link, una captura o una ficha de Notion, o nombre varias vacantes, y pida "post", "carrusel", "lista", "publicación para LinkedIn", "armar la imagen" o similar; cuando pida "post de organizaciones"; y cuando pregunte qué posts puede hacer o pida ideas o propuestas de posts.
---

# Piezas de LinkedIn de Empleos con Impacto LATAM

Convierte vacantes en piezas listas para publicar. Lily publica; la skill nunca publica.
Todo lo dibuja `generar.py` (en esta carpeta). La skill decide qué datos van y revisa el resultado.

## Diseño (aprobado el 2/12/2026, ya fijado en generar.py)

- Solo dos fondos: **pergamino** #F3ECDD y **verde** #0E6655. **Sin fondo navy** (Lily, 22/12/2026: ya no le gusta); el navy #1B2A41 queda solo como color de la letra, del logo y de la pastilla de la fecha de cierre.
- Títulos en **IBM Plex Serif**; datos en **Familjen Grotesk** (menos la lista en slides, ver abajo). El título se achica solo si es largo.
- **El tema se escribe en una pastilla de color** arriba a la derecha. Los datos (ubicación, modalidad, idioma) usan el mismo color. La fecha de cierre resalta en navy. Los colores de cada tema no se escriben aquí ni en generar.py: generar.py los lee de `ESTILO_TEMA` en `site/index.html` (19/12/2026); para cambiar un color, se cambia solo en el sitio.

- **Una pastilla por país** (desde el 2/12): si la vacante tiene varios países, cada uno va en su propia pastilla, nunca juntos separados por comas. Si no hay país, va la región en una sola pastilla.
- Las slides de vacante siempre van en pergamino.
- **Grupo "nuevas"**: portada y slide final en verde. **Grupo "cierran"** (cierran esta semana): portada y slide final en pergamino, con la segunda parte del título en verde. La lista en slides tiene su propio diseño (ver abajo).
- **Pie fijo en todas las imágenes** (Lily, 22/12/2026): a la izquierda "Todas las vacantes en un solo lugar" y a la derecha "empleosconimpacto.com". Sale de `pie()` en generar.py; sin contador de slides ni "Desliza". Las piezas hechas aparte (boletín, números) usan la misma función.
- El slide final nunca menciona los filtros del sitio (pedido de Lily, 9/12/2026).
- **Lista en slides** (18/12/2026; diseño liviano aprobado por Lily el 23/12/2026): en vez de una slide por vacante, hasta 4 por slide, siempre en **pergamino** (nuevas y cierran), sin banderas, líneas ni nombre del tema. Letra como se ve el boletín en Gmail: Georgia en el título y Helvetica en lo demás. Cada vacante lleva el cargo y una línea con organización, lugar y modalidad; a la izquierda, una franja **continua** con el color del tema de cada una. Slide final: "Aún estás a tiempo" o "Encuentra la tuya", con la franja de los 5 colores y **sin** "Síguenos". Sin PDF: PNG sueltos.
  - **Fechas en "cierran"**: el título es "Vacantes que cierran esta semana" en todas. Si todas las de una slide cierran el mismo día, la fecha va una sola vez arriba ("Hasta el jueves 31 de diciembre"). Si cierran en días distintos, arriba va el rango ("Del martes 29 al jueves 31 de diciembre") y cada vacante lleva su fecha.
  - **Nunca una slide por día** (Lily, 23/12/2026): el número de slides depende solo de cuántas vacantes hay (1 a 4: 1; 5 a 8: 2; 9 a 10: 3). `generar.py` las reparte solo y, si puede, junta las del mismo día.
- Nunca guiones largos (– ni —): el generador los cambia por "-".

## Nunca ONU ni BID (única lista)

Decisión de Lily (3/12/2026): en LinkedIn nunca van vacantes de la ONU ni del BID. En la web sí aparecen. Esta es la única copia de la lista: las tareas de la Mac la leen aquí y no la copian (una prueba de GitHub, `radar/copias_test.py`, avisa si aparece copiada o si le falta una organización de la ONU que el Radar lee).

- Excluye las vacantes con Tipo de organización "ONU" o "Multilateral / Banco de Desarrollo".
- Por si el tipo viene vacío o mal puesto, excluye también las que en Empresa/Organización digan: ONU, UN, Naciones Unidas, United Nations, PNUD, UNDP, PNUMA, UNEP, UNICEF, UNESCO, OIM, IOM, OMM, WMO, FAO, PMA, WFP, OIT, ILO, OPS, PAHO, OMS, WHO, CEPAL, ECLAC, ONU Mujeres, UN Women, ITC, BID, IDB, BID Invest, BID Lab o IDB Lab.

## Calendario fijo de publicaciones (única copia)

Elegido por Lily el 29/12/2026; empieza el lunes 4/1/2027. Dos posts por día, a las **7:00** y a las **14:00 de Nicaragua**. Lily los deja programados uno o dos días antes; nadie más publica.

| Día | 7:00 | 14:00 | Para qué sirve |
|---|---|---|---|
| Lunes | Recién publicadas | **Cierran esta semana** | Urgencia: razón para entrar hoy |
| Martes | Recién publicadas | **Vacantes por país**: México, Colombia, Perú, Centroamérica, Brasil | La gente lo comparte con su red local |
| Miércoles | Recién publicadas | **Remotas** una semana, **por profesión** la otra | Llega a toda la región |
| Jueves | Recién publicadas | **Conoce el sector**: dato del mes, organizaciones poco conocidas o una pregunta | Conversación y comentarios |
| Viernes | Recién publicadas | **La semana en números** + invitación al boletín | Suscriptores, la meta principal |

- **Quién lo prepara:** Recién publicadas, GitHub cada mañana para el día hábil siguiente. El tema del lunes, la tarea `carruseles-del-lunes` (viernes). Los demás, la tarea `linkedin-temas`: el lunes los del martes y miércoles, y el miércoles los del jueves y viernes.
- **Martes:** 5/1 México; 12/1 **no hay país** (lanzamiento del boletín, desde el perfil de Lily); 19/1 Colombia; 26/1 Perú; 2/2 Centroamérica; 9/2 Brasil (en portugués). Después se repite el orden. Si un país no tiene 4 vacantes buenas sin publicar, pasa el siguiente.
- **Miércoles:** 6/1 por profesión, 13/1 remotas, y se alternan. La profesión es la que tenga más vacantes buenas esa semana, sin repetir la anterior.
- **Jueves de enero:** 7/1 "¿Por qué creé Empleos con Impacto?" (lo escribe Lily, desde su perfil); 14/1 dato del mes; 21/1 pregunta; 28/1 organizaciones poco conocidas. Desde febrero, cada mes: un dato, unas organizaciones y una pregunta; si hay un jueves más, otra pregunta.
- **Dato del mes:** sobre las organizaciones que contratan. A Lily no le gustaron los de plazo para postular, inglés, modalidad ni país (29/12/2026). Idea para enero, sin su OK todavía: cuántas organizaciones tienen una sola vacante abierta (29 de 63 el 29/12, sin ONU ni BID).
- **La semana en números:** los números se calculan ese día con `vacantes.json` y el texto dice "últimos 7 días" y que son de empleosconimpacto.com. Siempre termina con la invitación al boletín.
- Nunca un post dedicado a una sola organización que no pague (Lily, 28/12/2026).
- **Revisión:** viernes 5/2/2027, en la tarea `mejora-continua`: qué posts trajeron suscriptores y si dos por día es demasiado.

## Cuando Lily pide ideas de posts

Si pregunta "qué posts podemos hacer", "propuestas de posts" o algo parecido:
1. Mira primero qué toca en el calendario fijo y qué hay ya preparado para esa fecha en `posts-linkedin/AA-MM-DD/` y revisa que sus vacantes sigan en el sitio.
2. **El post de organizaciones va una vez al mes**, un jueves del calendario (Lily, 29/12/2026). Toca si en `posts-linkedin/` ninguna carpeta del mes (`AA-MM-*`) tiene un `entrada-organizaciones*.json`. Si ya hay uno este mes, no lo propongas; si ella lo pide igual, hazlo. Lo propone la tarea `linkedin-temas`; también inclúyelo si Lily pregunta por ideas.

## Post de organizaciones (mensual)

"Organizaciones de la región que quizás no conoces", diseño aprobado por Lily el 21/12/2026. Una slide por tema (lo normal: 2 temas) con hasta 4 organizaciones cada una, y la slide final verde "Todas sus vacantes en un solo lugar".

1. **Buscar candidatas** en `https://empleosconimpacto.com/vacantes.json` (lo publicado hoy): organizaciones de América Latina y el Caribe, poco conocidas, con vacantes abiertas. Fuera ONU y BID, las grandes internacionales que todos conocen (WWF, Conservation International, TNC, Save the Children…) y las que ya salieron (las de todos los `posts-linkedin/*/entrada-organizaciones*.json`). Fuera también las que cierran antes del día del post.
2. **Mostrarle a Lily unas 12**, agrupadas por tema, con país, número de vacantes y el link de cada vacante. Ella elige 8 (4 por tema). Si no hay suficientes, decirlo; no rellenar con organizaciones conocidas.
3. **`entrada.json`**: todas las vacantes abiertas de cada organización elegida, con los campos de siempre, más `que_hace` en la primera vacante de cada una: qué hace la organización en pocas palabras, en minúscula y sacado de su propia página (nunca de memoria). El primer tema de `vertical` decide en qué slide va. Temas y organizaciones salen en el orden del archivo.
4. **Generar** con `--formato organizaciones --fecha AAAA-MM-DD` y revisar imágenes y texto.
5. **Armarlo el día anterior o el mismo día**: el del 22/12 se preparó el 18 y en tres días 3 de 8 organizaciones se quedaron sin vacantes. Si se armó antes, volver a revisar los números antes de publicar.

Diseño fijo: pergamino; franja con la foto del tema (sale de `ESTILO_TEMA` en `site/index.html`; el crédito, de `site/fotos/CREDITOS.md`) y el crédito en blanco sobre una sombra suave; tema + "Contratando hoy"; líneas finas; número de vacantes en verde a la derecha; el pie fijo. **Sin** pastillas de tema, tarjetas, degradados de color, íconos ni números 01, 02 en la imagen (Lily: "muy IA"). El texto no lleva `[ESCRIBE AQUÍ TU FRASE]`: abre con "¿Cuántas de estas N organizaciones conoces?".

## Formatos

| Pedido de Lily | Comando | Sale |
|---|---|---|
| Carrusel de vacantes nuevas | `--formato carrusel --grupo nuevas` | carrusel-nuevas.pdf, slides-nuevas/, texto-carrusel-nuevas.txt |
| Carrusel de las que cierran esta semana | `--formato carrusel --grupo cierran` | carrusel-cierran.pdf, slides-cierran/, texto-carrusel-cierran.txt |
| Lista en slides (post aparte) | `--formato lista --grupo nuevas` o `cierran` | slides-<grupo>-lista/ (`<grupo>-01.png`…), texto-lista-<grupo>.txt |
| Post mensual de organizaciones | `--formato organizaciones` | slides-organizaciones/ (`organizaciones-01.png`…), texto-organizaciones.txt |
| Post de una sola vacante | `--formato post` | una carpeta por vacante con post.png y texto.txt |
| Post diario "Recién publicadas" | `--formato recien --imagen <ruta>.png` | el texto por la consola y la imagen de una slide en esa ruta (sin `--imagen`, solo el texto) |

**"Recién publicadas"** (21/12/2026): post diario con texto y una imagen de una sola slide (la imagen, desde el 22/12/2026), sin frase de Lily (la primera línea es "Recién publicadas · fecha"). No se arma a mano: cada mañana GitHub lo arma **para el día hábil siguiente** (desde el 1/1/2027; el viernes, el del lunes; sin las que cierran ese día o antes) (`boletin/linkedin.mjs`, que lee la lista "Nunca ONU ni BID" de esta skill) y la Mac lo deja en Drive (LinkedIn/AA-MM-DD/recien-publicadas/recien-publicadas.txt y recien-publicadas.png) para que Lily lo programe. AA-MM-DD es el día en que sale el post.

Diseño de la imagen (aprobado por Lily el 22/12/2026): pergamino, líneas finas, el tema escrito en verde a la derecha y su color en una franja lisa pegada al borde izquierdo; cada vacante lleva organización, lugar, modalidad y cierre. **Sin** foto, pastillas, cuadros ni degradados (Lily: "se ve muy IA"). Si los títulos son largos, la letra se achica sola.

Si Lily pide cambiar una vacante del post del día: corregir el texto y la imagen en Drive y sumar el link de la nueva a `propuestas` en `estado-linkedin.json` (rama `boletin-estado`), para que no se repita.

Opciones extra (8/12/2026):
- `--lugar "México"`: carrusel por país o región. La portada dice "N vacantes en México", los archivos llevan el lugar en el nombre (`slides-nuevas-mexico/`). La línea del link dice "Las N vacantes en México, en un solo lugar" y, cuando ya no quede ninguna, el sitio muestra primero las de México.
- **Un solo link, a nuestro sitio** (Lily, 21/12/2026): los textos no llevan el link de cada organización. Arriba va "Las N vacantes, en un solo lugar: [link]" (en el post de una sola: "Esta vacante y muchas más, en un solo lugar: [link]"), y ese link abre el sitio con las vacantes exactas del post (`?post=códigos`, lo lee `leerPost` de `boletin/calce.mjs`). El sitio las muestra con el título "Las vacantes de nuestro post", sin número (Lily, 22/12/2026): las vacantes se cierran y el post no cambia. Si alguna ya no está, el sitio lo dice; si no queda ninguna, dice "Las vacantes ya no están disponibles" y muestra las demás. Nunca escribir "postula aquí" ni parecido: daría la impresión de que somos el sitio oficial de la organización.
- Solo se ven las vacantes publicadas en el sitio con el mismo link (Fuente). Si falta una, generar.py avisa: díselo a Lily antes de entregar.
- Junto al texto queda `entrada-*.json` con los datos y el link de cada vacante: sirve para no repetir vacantes ya publicadas.
- Enlace medible (12/12/2026): el link lleva `utm_source=linkedin&utm_campaign=AA-MM-DD-grupo` (más el lugar o la organización). Así Brevo guarda en ORIGEN desde qué post llegó cada suscriptor. No lo quites al copiar el texto.
- **Banderas** (15/12/2026): cada pastilla de país lleva su bandera (las regiones no), y con `--lugar` de un país la portada muestra la bandera grande sobre el título. Se dibujan con la fuente de emoji del Mac; el texto del post sigue sin emojis. Los códigos están en `ISO` dentro de generar.py. La lista en slides no lleva banderas (Lily, 18/12/2026).
- `--foto <ruta> --credito "Autor, licencia"` (15/12/2026): portada con foto arriba a la derecha, borde curvo y el crédito encima (formato que eligió Lily). Fotos ya usadas, de `repo/site/fotos/`: Perú `uros.jpg`, Colombia `agro-cafe.jpg`, Brasil `amazonia-ciat.jpg`. El `--credito` sale de la fila de la foto en `repo/site/fotos/CREDITOS.md` (la única lista de créditos): "Autor, licencia" para Wikimedia (exige la licencia) y "Autor, Unsplash". Para otro país, pedir a Lily OK antes de descargar una foto nueva.
- **Orden de las vacantes** (pedido de Lily, 15/12/2026): de la fecha de cierre más cercana a la más lejana; las que no tienen fecha van al final.
- `--tema "remotas desde LATAM"`: carrusel temático (9/12/2026). La portada dice "N vacantes / remotas desde LATAM" y los archivos llevan el tema en el nombre.
- `--idioma pt`: piezas en portugués (para Brasil). Se traducen fecha, pastillas de tema, idioma y país, frases fijas y texto del post. **El título de la vacante y la organización nunca se traducen.** Las etiquetas están en `VALORES_PT` dentro de generar.py.

Carrusel y lista van a `posts-linkedin/AA-MM-DD/`. Los posts sueltos van a `posts-linkedin/AAAA-MM-DD-organizacion-cargo/`.

## Pasos

1. **Elegir las vacantes.** Lily dice cuáles van; nunca las elijas por ella. **Nunca ONU ni BID** en LinkedIn (ver la sección "Nunca ONU ni BID" más abajo). Para "cierran esta semana", busca en la base Vacantes de Notion las publicadas con cierre entre hoy y el domingo, sin ONU ni BID, y muéstraselas antes de generar. Cada vez que le muestres candidatas, pon siempre el link de cada vacante para que ella la revise (pedido de Lily, 17/12/2026). Máximo 10 vacantes en Cierran y 8 en Nuevas.

2. **Leer los datos de Notion** con el conector. Si Lily trae un link, captura o texto de una vacante que no está en Notion, usa esos datos tal cual.

3. **Escribir `entrada.json`** en el scratchpad: una lista con los campos copiados **tal cual** de Notion, sin resumir ni traducir:

   | Campo | Qué va |
   |---|---|
   | `titulo` | Nombre del cargo tal cual, en su idioma original. |
   | `organizacion` | Organización. |
   | `pais` | Lista de países (vacía si no hay). |
   | `region` | Se muestra solo si no hay país. |
   | `modalidad` | Presencial, Híbrido, Remoto… |
   | `vertical` | Lista de temas; manda el primero conocido. |
   | `idiomas` | Lista de idiomas. |
   | `cierre` | AAAA-MM-DD, o `null` si Notion no tiene fecha. Nunca inventes una. |
   | `link` | Link oficial (campo Fuente), idéntico: de ahí sale el código con que el sitio la reconoce. No aparece en el texto. |
   | `complemento` | Opcional: el final del título que va en cursiva, copiado igual ("(sede en Perú)", "en el marco del ProREST del SERFOR"). El script se detiene si no coincide con el final del título. |
   | `que_hace` | Solo en el post de organizaciones: ver esa sección. |
   | `salario` | **No se usa** (decisión de Lily, 4/12/2026): nunca pongas el salario en las piezas de LinkedIn, aunque Notion lo tenga. |

   `ejemplo.json` muestra el formato.

4. **Generar:**
   ```bash
   python3 "<carpeta de esta skill>/generar.py" entrada.json --formato carrusel --grupo nuevas --fecha AAAA-MM-DD
   ```
   Muestra la carpeta de salida. Si una vacante ya cerró, avisa por la consola: díselo a Lily.

5. **Revisar las imágenes** con Read: que el título se lea completo, que nada choque y que los datos coincidan con Notion. Si algo falla, corrige el JSON y genera de nuevo.

6. **Revisar el texto.** El generador ya lo escribe:
   - Lista en slides, texto corto (Lily, 23/12/2026): `[ESCRIBE AQUÍ TU FRASE] · fecha`, una línea con cuántas vacantes y en qué países ("6 vacantes que cierran esta semana en Honduras, Bolivia y Perú, y una remota."), "Revísalas en un solo lugar" con el único link, la invitación al correo, el aviso y los hashtags. No repite las vacantes: ya van en las imágenes.
   - Carrusel: la primera línea es `[ESCRIBE AQUÍ TU FRASE] · fecha` y Lily la reemplaza. Luego la línea "en un solo lugar" con el único link, cada vacante numerada (sin link), la invitación a recibirlas por correo y el aviso de que el proceso lo lleva cada organización.
   - Post suelto: "[Organización] busca [cargo]…", los datos, la línea "en un solo lugar" con el link a nuestro sitio, la invitación al correo y el cierre fijo.
   - Sin emojis, sin íconos y sin descripción del puesto.

7. **Entregar:** manda las imágenes con SendUserFile y el texto en un bloque para copiar. Si Lily lo pide, sube a Drive: Empleos con Impacto LATAM / LinkedIn / AA-MM-DD (id de la carpeta LinkedIn: 15DcOZcrj1CyIku5c20r_TU6dI-oHBcnb). Lily arma el carrusel en LinkedIn subiendo **las imágenes una por una** (el PDF no le funcionó): sube cada slide como PNG suelto en una subcarpeta por grupo, con nombres en orden (`cierran-01.png`, `cierran-02.png`…), más el texto. No subas el PDF. Señala lo que Lily debería revisar.

Para cambiar el diseño, edita el CSS o las funciones de `generar.py` y prueba con:
`python3 generar.py ejemplo.json --formato carrusel --salida <scratchpad>`.
Los diseños anteriores están en `posts-linkedin/archivo-disenos-anteriores/`.
