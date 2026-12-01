# Radar nuevo: guía simple

## Cómo funciona
1. **9:00 y 15:00 (Chile), en GitHub:** un programa lee 57 fuentes en menos de 1 minuto. Filtra por país y antigüedad, compara con Notion para no repetir y deja la lista en `radar/salida/candidatas.json`. También vigila 14 páginas de texto libre y avisa solo si aparece algo nuevo.
2. **10:00 y 16:00, Claude (tarea en la nube):** revisa solo esa lista corta (normalmente entre 0 y 15 avisos), completa los campos y carga las vacantes.
3. **10:45 y 16:45, GitHub:** la tarea que ya tenías actualiza estados y publica la web.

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
