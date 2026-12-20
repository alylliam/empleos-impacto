---
name: simplificar
description: Revisa un proceso o todo el proyecto Empleos con Impacto LATAM y busca cosas que están en dos lados sin necesidad, que ya no se usan o que se pueden juntar, y propone cómo simplificarlas sin cambiar nada hasta el OK de Lily. Úsala cuando Lily escriba /simplificar (con o sin un tema, por ejemplo "/simplificar Bandeja"), o pida "optimizar", "simplificar", "juntar" o "buscar duplicados" en los procesos.
---

# Simplificar procesos

Lily quiere un proyecto simple: cada cosa en un solo lugar y nada que no se use. Esta skill busca lo que sobra y lo propone. **No cambia nada sin el OK de Lily.**

## 1. Alcance

- Si Lily nombra un tema ("Bandeja", "LinkedIn", "boletín"), revisa solo los lugares de ese tema.
- Si no nombra nada, revisa todo, pero muestra primero los 5 hallazgos que más ahorran.

## 2. Leer antes de buscar

1. `repo/MAPA-DE-LUGARES.md`: qué lugares existen y quién usa cada uno.
2. `repo/claude/unicos.json`: lo que ya vive en un solo lugar y las **excepciones** que Lily decidió.
3. La memoria (`MEMORY.md` y las notas del tema): decisiones con su porqué. Lo que Lily ya decidió dejar así no se propone de nuevo.
4. Actualiza el repo antes: `git -C "/Users/lilliam/Documents/LYL/Claude-Job Board/repo" pull -q`.

## 3. Dónde buscar

Repo, carpeta local, Notion (páginas y descripciones de campos), tareas de la Mac (`list_scheduled_tasks`), rutinas en la nube, skills y memoria. Si un lugar no responde, dilo en el resultado.

## Qué cuenta como duplicación

| Tipo | Ejemplo |
|---|---|
| **En dos lados** | La misma regla, lista, dato o receta escrita en dos archivos, o en un archivo y en Notion. |
| **Repartido** | Un proceso cuyas instrucciones están partidas entre dos lugares sin necesidad (por ejemplo, una tarea que solo dice "lee la skill X" y una skill que nadie más usa). |
| **Sin uso** | Una skill, tarea, rutina, archivo o paso que ya nadie usa o que otro proceso reemplazó. |
| **Se pisan** | Dos tareas o rutinas que hacen lo mismo o se cruzan en horario o en datos. |
| **Pasos de más** | Un paso a mano que ya hace otra cosa sola, o una vuelta que se puede acortar. |

No cuenta como duplicación:
- Lo que está en `unicos.json` como excepción.
- Una copia que el registro ya vigila dentro del repo: si existe, la prueba `radar/unicos_test.py` falla sola y se arregla ahí.
- El historial (`archivo/`, corridas, posts publicados, notas HISTORIAL).

Sí cuenta: un dato anotado en `unicos.json` que aparece copiado **fuera del repo** (Notion, tareas, rutinas, memoria), porque la prueba no lo ve.

## 4. Revisar cada hallazgo

Antes de proponer, confirma que es real: lee los dos lugares enteros y mira quién usa cada uno (el mapa de lugares, `grep`, las tareas). Si algo parece sin uso, confirma que ninguna tarea, rutina o skill lo lea.

## 5. Mostrar a Lily

Una lista corta y numerada (S1, S2...). Cada hallazgo en tres líneas:
- **Qué hay:** dónde está y quién lo usa.
- **Qué propongo:** juntar, borrar o acortar, y dónde queda la única copia.
- **Qué se pierde:** lo que deja de funcionar o de poder hacerse (si nada, dilo).

Después decide **de a una pregunta**: pregunta por S1, espera la respuesta y sigue con S2.

## 6. Aplicar lo aprobado

Solo lo que Lily aprobó, uno por uno:
1. Deja la única copia en su lugar y cambia los demás para que la lean o apunten a ella.
2. Borrar archivos, skills, tareas o rutinas pide el OK explícito de Lily para ese borrado.
3. Sigue el cierre obligatorio de `CLAUDE.md`: buscar en todos lados, actualizar `MAPA-DE-LUGARES.md`, correr las pruebas y darle la lista de cierre.
4. Si quedó un dato, una lista o una regla que no debe copiarse, suma su fila a `repo/claude/unicos.json` con una huella (un texto que solo esté en su lugar) o una prueba propia.
5. Si Lily decide dejar una copia a propósito y es un dato del registro, anótala como excepción en `unicos.json` con la fecha y el porqué. Si no es un dato del registro, anota la decisión en la memoria, para no proponerla otra vez.
