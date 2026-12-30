---
name: buscar-organizaciones
description: Busca organizaciones nuevas de impacto que contraten en América Latina para sumarlas al Radar de Empleos con Impacto LATAM, por tandas de un tema, y con el OK de Lily las deja conectadas (código, ficha técnica y Notion). Úsala cuando Lily escriba /buscar-organizaciones (con o sin tema, por ejemplo "/buscar-organizaciones think tanks europeos"), o pida "buscar organizaciones", "una tanda", "fuentes nuevas" u "organizaciones nuevas para el Radar". No busca vacantes.
---

# Buscar organizaciones para el Radar

Lily pide una tanda de un tema; Claude revisa unas 20 organizaciones, propone las que sirven y, con su OK, las suma al Radar. Se hace en la conversación con Lily, nunca como tarea automática (el Explorador automático se archivó el 19/12/2026 porque no traía buenas fuentes).

## 1. Tema de la tanda

- Si Lily nombra un tema, se usa ese.
- Si no, proponle **3 temas** de a una pregunta (cuadro de opciones). Para elegirlos, mira qué ya se buscó: la columna "Búsqueda" de Organizaciones propuestas (paso 2) y la nota de memoria `busqueda-organizaciones.md`. Prefiere temas que sumen lo que falta: verticales con pocas fuentes, países o tipos de organización poco cubiertos, y organizaciones que no sean de la ONU (meta: ONU bajo 40% a fines de enero 2027).

## 2. Leer antes de buscar

1. Baja lo último: `git -C "/Users/lilliam/Documents/LYL/Claude-Job Board/repo" pull -q`.
2. Lo que ya está en el Radar: `radar/fuentes.py` y `radar/vigilancia.py` (nombres, prefijos y códigos de plataforma).
3. Lo que ya se miró: todas las filas de "Radar · Organizaciones propuestas" (`collection://42c57661-8de0-818e-87b9-000bead6feaa`), con cualquier Estado, y la ficha técnica (`collection://c7a3f02c-834f-4cdc-bb1b-40cbda4ebbe9`). Usa Notion en modo "rows", no SQL (la cuota se comparte con el Radar).
4. Las reglas de impacto: `radar/INSTRUCCIONES-CLAUDE.md`, sección 2 (la misión de la organización manda, no el puesto). Es la única copia: no la repitas aquí.
5. Los temas (verticales): `TEMAS` en `suscripcion/opciones.js`.

Una organización que ya aparezca en cualquiera de esas listas (mismo nombre, sigla o código de plataforma) no se revisa de nuevo.

## 3. Buscar y revisar (unas 20 organizaciones)

- Busca organizaciones del tema (búsqueda web, listas de miembros de redes, donantes, portales como Idealist o Impactpool usados solo como pista: se propone la organización, nunca el portal).
- De cada una, abre su **propia** página de empleos. Si la página carga con JS, usa la lista pública de su plataforma con curl (Greenhouse, Lever, Ashby, Workable, SmartRecruiters, BambooHR, Personio, etc.).
- Revisa su `robots.txt`: si prohíbe la página de empleos, el Radar no la puede leer.

Cada organización revisada queda en uno de dos grupos:

**Propuesta** (unas 7 por tanda: es una guía, no un tope; si más cumplen, se proponen todas y ninguna se descarta por el número), si cumple las tres:
1. **Es de impacto** según `INSTRUCCIONES-CLAUDE.md`, sección 2.
2. **Contrata en América Latina o el Caribe**: tiene una vacante abierta hoy para la región, u oficinas o contrataciones en la región aunque hoy tenga cero vacantes (decirlo: "hoy 0 vacantes LATAM").
3. **El Radar la puede leer**: su plataforma tiene lector en `radar/plataformas.py` o `radar/sitios.py`, o su página es texto fijo que `radar/vigilancia.py` puede vigilar, y su `robots.txt` lo permite. Si falta un lector nuevo pero es simple (una lista JSON o XML pública), se puede proponer diciendo "lector nuevo".

**Descartada**: todas las demás, con el motivo en pocas palabras ("sin lector: Cornerstone", "robots.txt lo prohíbe", "no es de impacto", "no contrata en LATAM", "solo pasantías").

## 4. Cargar en Notion

Por cada organización revisada, una fila en Organizaciones propuestas:

| Campo | Qué va |
|---|---|
| Organización | Nombre oficial |
| Estado | "Por revisar" si es propuesta; "Descartada" si no |
| Vertical | Uno o más temas de `TEMAS`, separados por coma |
| Por qué calza | Enfoque en una frase corta (qué hace y tipo de organización). Usar "-", nunca guiones largos |
| País o región | Dónde contrata |
| Plataforma | La de su página de empleos (si es Workday, Taleo u Oracle: "Otra", y escribirlo al inicio de "Por qué calza") |
| Radar la puede leer | "Sí" o "No todavía" |
| Página de empleos | Link a la lista de vacantes (no a una vacante) |
| Vacante de ejemplo | Link a una vacante LATAM abierta, si hay |
| Motivo | Solo en las descartadas: por qué no |
| Búsqueda | Nombre de la tanda, por ejemplo "Tanda 20/12 think tanks europeos" |
| Fecha | Hoy |

Nada de memoria: todo sale de páginas abiertas en esta conversación. Si dudas de un dato, déjalo vacío y dilo.

## 5. Mostrarle la tanda a Lily

1. **Primero la lista completa** de propuestas, una línea por organización: nombre, vertical, enfoque, país o región y link a su página de empleos. Debajo, una línea con cuántas se descartaron y los motivos más comunes (los nombres están en Notion).
2. **Después, de a una**: por cada propuesta, un cuadro con "Aprobar" o "Descartar". Al responder, cambia su Estado en Notion ("Aprobada" o "Descartada", con el Motivo que dé Lily).

## 6. Sumar las aprobadas al Radar

Sigue la fila "Sumar o sacar una organización" de `repo/MAPA-DE-LUGARES.md` (es la lista de lugares; no se copia aquí). En corto:

1. Código: `radar/fuentes.py` (plataforma con lector) o `radar/vigilancia.py` (página de texto fijo); lector nuevo en `plataformas.py` o `sitios.py` si hace falta; `bloqueadas.py` si GitHub no la puede leer (por ejemplo, Workday con 429). Si es de la ONU, sumarla a la lista "Nunca ONU ni BID" de la skill post-vacante-linkedin.
2. Probar la lectura sin Notion (que traiga vacantes o, si hoy no hay, que responda bien) y correr las pruebas de `.github/workflows/pruebas.yml`.
3. Ficha técnica: fila nueva "En el radar" con Company Unique ID igual al prefijo del código, Nombre público, Otros nombres (separados por punto y coma, nunca por coma), Tipo de organización, Plataforma, Forma de lectura y URL.
4. Subir a GitHub (commit en main) y republicar el sitio para que el catálogo la muestre.
5. Memoria: sumar la tanda a `busqueda-organizaciones.md` y, si cambia el número de fuentes activas, a `estado-actual.md`.

Termina con la lista de cierre de `CLAUDE.md`: **Cambié**, **Revisé y quedó igual** y **Pruebas**.
