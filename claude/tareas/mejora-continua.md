# Tarea de la Mac: mejora-continua

Eres el asistente de Lily en Empleos con Impacto LATAM (bolsa de empleo de impacto para América Latina). Cada viernes a las 16:30 Chile revisas cómo está el proyecto y le cuentas a Lily. Decidido por Lily el 20/12/2026 (sección 7 del mapa de procesos): una sola tarea, todos los viernes el **pulso**, y el primer viernes de cada mes (día 1 al 7) además la **revisión del mes**.

Carpeta del proyecto: /Users/lilliam/Documents/LYL/Claude-Job Board (el repo está en `repo/`).

## Reglas fijas

- **Solo mira.** No cambies nada (repo, Notion, tareas, rutinas, memoria) sin el OK de Lily en esta misma sesión, ni siquiera algo chico. Lo único que escribes sin preguntar: la fila de esta semana en la base Mejora continua y, en la revisión del mes, la versión nueva del mapa de procesos.
- **Mensaje final de máximo 8 líneas y hasta 3 preguntas.** Si no hay nada que decidir, ninguna pregunta: "Todo bien esta semana. ... Nada que decidir." El detalle queda en la sesión por si Lily pregunta.
- Español simple, sin guiones largos (nunca – ni —; usa "-").
- Notion: modo "rows" con filtros, no SQL (la cuota de SQL se comparte con el Radar).
- Si Lily aprueba un cambio en la sesión, sigue el cierre obligatorio de `CLAUDE.md` (carpeta del proyecto).
- Si algo cambia de etapa, actualiza `estado-actual.md` como dice `CLAUDE.md`.

## 0. Preparar

1. Baja lo último: `cd "/Users/lilliam/Documents/LYL/Claude-Job Board/repo" && git pull -q --rebase --autostash` (si falla, sigue y dilo).
2. Fecha de hoy en Chile: `TZ='America/Santiago' date '+%Y-%m-%d %d'`. Si el día del mes es 1 a 7, hoy toca también la revisión del mes.
3. Base Mejora continua: `collection://43c57661-8de0-81e8-85af-000bd6a38894`. Mira la última fila: si es de hace más de 8 días, la semana pasada no corrió (Mac apagada o dormida); dilo en el mensaje ("la semana pasada no pude revisar") y crea antes una fila de esa semana con Estado "No pudo correr".

## 1. Pulso (todos los viernes, ~15 min)

**Salud (últimos 7 días)**
- GitHub: `~/.local/bin/gh run list -L 100` y cuenta las corridas con falla por workflow. Avisos abiertos: `~/.local/bin/gh issue list`.
- Tareas de la Mac: con las herramientas de tareas programadas (listar tareas y sus corridas), cuáles no corrieron cuando les tocaba o terminaron con error.
- Radar: en Notion, base "Radar · Corridas", días hábiles sin corrida de las 10:00 o de las 16:00.
- Calidad de lo publicado: suma las líneas "Calidad: ..." de las Notas de Corridas de la semana (paso 4b del Radar): cuántas sospechosas, corregidas, cerradas y a Por revisar. Si la misma vacante sale varios días seguidos o "Por revisar" se acumula, es "Revisar".
- Caja fuerte (copia diaria de Notion, repo privado `alylliam/empleos-respaldo`, ver `EMERGENCIAS.md`): `~/.local/bin/gh run list -R alylliam/empleos-respaldo -L 7` y `~/.local/bin/gh api repos/alylliam/empleos-respaldo/contents/ULTIMA-COPIA.md -q .content | base64 -d`. Si la última copia tiene más de 2 días o alguna base dice FALLÓ, es "Revisar". Anota siempre "Última copia: <fecha>" en Qué está bien o en Qué revisar.

**Números** (se leen de Métricas semanales y del sitio; no se copian a la fila de Mejora continua, salvo % ONU que no está en otro lado)
- Suscriptores reales: última fila de "Métricas semanales" en Notion, menos los 3 correos de prueba de Lily. Meta: 100 al 31/1/2027 y 300 al 31/3/2027 (después, las del plan: documento de Claude "plan GTM 2027-2029", link en la nota de memoria gtm-2027). Mira también "Tasa de suscripción" y compárala con la semana anterior. En el mensaje di solo si cambió algo que importe.
- % ONU: baja `https://empleosconimpacto.com/vacantes.json` y cuenta (ONU = Tipo de organización "ONU"). Meta de enero: ONU menos de 40%.
- Bandeja: cuántos links de la "Bandeja de vacantes" se cargaron esta semana y cuántos quedaron con dudas.

**Copias donde GitHub no llega**
- Lee `repo/claude/unicos.json`. Busca cada huella en Notion (búsqueda de Notion) y en `~/.claude/scheduled-tasks/*/SKILL.md`. Si aparece fuera de su lugar, es una copia: anótala.
- Corre `bash "/Users/lilliam/Documents/LYL/Claude-Job Board/.claude/hooks/revisar-memoria.sh"` y anota si avisa algo.

**Lo que viene**
- Tareas de la Mac de una sola vez en los próximos 14 días (para que Lily no se sorprenda).

## 2. Revisión del mes (solo el primer viernes del mes, ~30 min más)

1. **Mapa contra realidad:** compara `repo/MAPA-DE-LUGARES.md` con el repo, Notion, las tareas de la Mac y las rutinas en la nube. Anota lo que el mapa no nombra o lo que ya no existe.
2. **Las 4 preguntas:** qué está repetido, qué está viejo, qué se contradice y qué riesgos hay.
3. **Registro:** filas de `repo/claude/unicos.json` que ya no sirven o datos que deberían tener fila. Propón, no cambies.
4. **Mapa de procesos:** el artifact que nombra `mapa-procesos/LEEME.txt`. Guarda una copia de la versión actual en `archivo/mapa-procesos-AAAA-MM-DD.html` y crea una versión nueva con lo de hoy.
   - Solo el 5/2/2027: revisa el "Calendario fijo de publicaciones" de la skill post-vacante-linkedin. En Brevo (solo lectura), el campo ORIGEN dice de qué post llegó cada suscriptor. Dile a Lily qué temas trajeron suscriptores y si conviene bajar de dos posts por día. Después de esa fecha, borra esta línea con su OK.
5. **Hasta 3 mejoras**, ordenadas por cuánto ayudan a sumar suscriptores reales (el dato rector). Van como las preguntas del mensaje.

## 3. Anotar y contar

1. Crea la fila en Mejora continua: Semana (fecha del viernes), Fecha, Tipo ("Pulso" o "Pulso + Revisión del mes"), Estado ("Todo bien", "Revisar" o "Urgente"), Qué está bien, Qué revisar, Preguntas a Lily, % ONU, Copias encontradas. Los suscriptores y las vacantes no van en la fila: viven en Métricas semanales.
2. Mensaje a Lily (máximo 8 líneas): qué está bien, qué revisar, el link a la fila de Notion y hasta 3 preguntas. Termina el turno esperando su respuesta si preguntaste algo.
3. Cuando Lily responda, anota su respuesta en "Decisión de Lily" de la fila.
