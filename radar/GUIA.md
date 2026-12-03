# Radar nuevo: guía simple

## Cómo funciona (todo en hora de Chile)
1. **10:00 y 16:00, Claude (tarea en la nube, lunes a viernes):** le da la orden a GitHub de leer las fuentes. GitHub corre al instante y en ~1 minuto filtra por país y antigüedad, compara con Notion y deja la lista en `radar/salida/candidatas.json`. También vigila páginas de texto libre y avisa solo si aparece algo nuevo.
2. **~10:03 y ~16:03, Claude:** revisa esa lista corta, completa los campos y carga las vacantes en Notion.
3. **~10:06 y ~16:06, Claude:** le da la orden a GitHub de actualizar estados y publicar la web. La web queda lista cerca de las 10:10 y 16:10.
4. **11:00 y 17:00, GitHub (respaldo programado, todos los días):** vuelve a publicar por si algo falló. GitHub atrasa sus corridas programadas 1 a 2,5 horas.
5. **3:00, GitHub (cierre nocturno, todos los días):** pasa a "Cerrada" las vacantes que vencieron el día anterior y publica la web. También llega con atraso (entre 4:00 y 5:30).

Claude usa un token de GitHub guardado en el entorno de la rutina (`GITHUB_TOKEN`). Si vence, Claude lo anota en Radar · Corridas y no carga nada.

Lo que Claude descarta queda en **Radar · Descartadas**, con el motivo, para que no vuelva a aparecer. Cada corrida deja una fila en **Radar · Corridas**: cuántas creó, fuentes caídas y qué hay que validar.

## La ficha técnica es el panel de control
En "Sitios Web - Auditoría de APIs", la columna **Estado** decide qué se lee:
- **En el radar** o **Solo aviso**: el programa la lee.
- **Fuera**, **Por decidir**, **Aprobada - bloqueada**: no se lee.
- Páginas vigiladas: se vigilan salvo que estén en **Fuera**.

Para **agregar una fuente nueva** sí hay que pedírselo a Claude (hay que escribir su lector). Para **pausar o reactivar** una que ya existe, basta con cambiar el Estado.

## Archivos (carpeta `radar/`)
- `radar.py`: el programa principal.
- `fuentes.py`: las fuentes con lista de vacantes.
- `vigilancia.py`: las páginas de texto libre que se vigilan.
- `INSTRUCCIONES-CLAUDE.md`: lo que hace Claude en cada corrida.
- `salida/informe.md`: resumen de la última corrida, fuente por fuente.

## Si algo falla
- **Una fuente aparece caída 2 veces seguidas**: pídele a Claude "revisa la fuente X del radar".
- **"No pude leer Notion"**: la clave cambió o la integración perdió acceso a Vacantes, Radar · Descartadas o la ficha técnica.
