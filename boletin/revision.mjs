import { COLOR, SANS } from './marca.mjs';
// Revisión de Lily: los primeros días, el boletín solo sale si ella cierra el aviso del día en GitHub.
export const tituloAviso = hoy => `Boletín del ${hoy}: ¿lo envío?`;
// estado.muestra = { dia, urls: vacantes nuevas que traía la muestra, aprobada }
export function queHacer({ hasta, estado, hoy, aprobado }) {
  const m = estado.muestra?.dia === hoy ? estado.muestra : null;
  if (aprobado) return m ? 'enviar' : 'nada';
  if (!hasta || hoy > hasta || m?.aprobada) return 'enviar';
  return m ? 'esperar' : 'muestra';
}
// Lo que se publicó después de la muestra queda para el próximo envío.
export function soloRevisadas(vacantes, estado, hoy) {
  if (estado.muestra?.dia !== hoy) return vacantes;
  const ok = new Set(estado.muestra.urls);
  return vacantes.filter(v => estado.vistas[v.u] || ok.has(v.u));
}
export const conFranja = (html, aviso) => html.replace(/(<body[^>]*>)/, `$1<div style="background:${COLOR.verde};color:${COLOR.blanco};font-family:${SANS};font-size:16px;line-height:1.5;padding:16px;text-align:center">Muestra para revisar: trae todas las vacantes, sin filtrar.<br>El boletín no sale hasta que des tu OK. Aquí, los enlaces de baja no funcionan.<br><a href="${aviso}" style="color:${COLOR.blanco};font-weight:bold">Dar mi OK o frenarlo</a></div>`);
export const textoAviso = `Te mandé la muestra del boletín a tu correo.

- **Para enviarlo:** aprieta **Close issue** (cerrar) aquí abajo.
- **Si hay algo que corregir:** corrígelo en Notion, publica el sitio y después ciérralo.
- **Para no enviarlo hoy:** no hagas nada, o ciérralo con la opción **Close as not planned**.

Tienes hasta las 21:00 de Chile. Si hoy no sale, mañana te llega otra muestra con lo pendiente, también el semanal.`;
