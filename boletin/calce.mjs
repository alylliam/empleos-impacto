// Qué vacantes le tocan a cada persona. Mismas reglas que el resumen del cuadro de suscripción.
import { MODALIDADES, REGIONES, limpiar } from '../suscripcion/opciones.js';
const num = f => Date.parse(f + 'T12:00:00Z') / 86400000;
export const dias = (a, b) => Math.round(num(a) - num(b));

// Plazos de una vacante: la única copia. La usan la publicación (Estado en Notion), su freno, el sitio y los correos.
export const PLAZOS = {
  sinCierre: 15,    // sin fecha de cierre, sigue abierta 15 días desde que la detectamos
  nueva: 2,         // "Nueva" el día que la detectamos y el siguiente (48 h)
  cierraPronto: 7,  // "Cierra en 7 días", "Cierran esta semana", fecha en rojo
  cierraYa: 2,      // "Cierra en 2 días"
  recien: 2,        // "Recién publicadas" de LinkedIn: la organización la publicó hace 2 días o menos (Lily, 21/12/2026)
};
export const abiertaEl = (v, hoy) => v.dl ? v.dl >= hoy : !!v.fd && dias(hoy, v.fd) <= PLAZOS.sinCierre;
export const esNueva = (fd, hoy) => !!fd && dias(hoy, fd) < PLAZOS.nueva;
export const cierraPronto = (dl, hoy) => !!dl && dias(dl, hoy) <= PLAZOS.cierraPronto;
// Estado en Notion. fd = Fecha detectada, dl = fecha de cierre (AAAA-MM-DD o null).
export function estadoEl(fd, dl, hoy) {
  if (!abiertaEl({ fd, dl }, hoy)) return 'Cerrada';
  if (dl && dias(dl, hoy) <= PLAZOS.cierraYa) return 'Cierra en 2 días';
  if (cierraPronto(dl, hoy)) return 'Cierra en 7 días';
  return esNueva(fd, hoy) ? 'Nueva' : 'Abierta';
}
export function calza(v, p) {
  const m = v.m || '', paises = v.p || [];
  // Modalidad no indicada en el aviso: le llega igual a quien filtra por modalidad (decisión de Lily, 18/12/2026).
  const conocida = MODALIDADES.some(x => m.startsWith(x));
  if (p.modalidades.length && conocida && !p.modalidades.some(x => m.startsWith(x))) return false;
  if (p.temas.length && !(v.v || []).some(x => p.temas.includes(x))) return false;
  if (!p.regiones.length && !p.paises.length) return true;
  // Remota sin país: abierta a toda la Región (LATAM, Américas o Global), le sirve a cualquier lugar.
  if ((m.startsWith('Remoto') && !paises.length) || p.regiones.includes(v.r)) return true;
  const mios = [...p.paises, ...p.regiones.flatMap(r => REGIONES[r] || [])];
  return paises.some(x => mios.includes(x)) || (p.paises.includes('México') && v.r === 'México');
}
// Enlace al sitio que muestra las mismas vacantes que el correo: ?suscripcion=1&sr=…&sp=…&sm=…&st=…
const CLAVES = { regiones: 'sr', paises: 'sp', modalidades: 'sm', temas: 'st' };
export function paramsSuscripcion(p) {
  const q = new URLSearchParams({ suscripcion: '1' });
  for (const [k, c] of Object.entries(CLAVES)) (p[k] || []).forEach(x => q.append(c, x));
  return q;
}
// Lo contrario: lee esos parámetros (solo valores del cuadro). null si el enlace no es de una suscripción.
export function leerSuscripcion(q) {
  if (q.get('suscripcion') !== '1') return null;
  return limpiar(Object.fromEntries(Object.entries(CLAVES).map(([k, c]) => [k, q.getAll(c)])));
}
// Código corto de una vacante: sale de su link, así el correo y el sitio la reconocen igual.
export function codigo(u) {
  let h = 0x811c9dc5;
  for (const c of String(u)) h = Math.imul(h ^ c.codePointAt(0), 0x01000193) >>> 0;
  return h.toString(36);
}
// Las vacantes de un correo: desde qué día cuentan como nuevas (el corte, de elegir) y los códigos de sus "nuevas" y sus "cierran pronto".
export const delCorreo = ({ desde, nuevas = [], pronto = [] }) => ({ desde, nuevas: nuevas.map(v => codigo(v.u)), pronto: pronto.map(v => codigo(v.u)) });
// En el enlace: &desde=AAAA-MM-DD&cv=códigos.nuevas&cp=códigos.pronto
export function ponerCorreo(q, c) {
  q.set('desde', c.desde);
  if (c.nuevas.length) q.set('cv', c.nuevas.join('.'));
  if (c.pronto.length) q.set('cp', c.pronto.join('.'));
  return q;
}
// Lo contrario. null si el enlace no trae las vacantes de un correo.
export function leerCorreo(q) {
  const desde = q.get('desde') || '', l = k => (q.get(k) || '').split('.').filter(x => /^[0-9a-z]{1,7}$/.test(x));
  const c = { desde, nuevas: l('cv'), pronto: l('cp') };
  return /^\d{4}-\d{2}-\d{2}$/.test(desde) && (c.nuevas.length || c.pronto.length) ? c : null;
}
// Las vacantes de un post de LinkedIn (Lily, 21/12/2026): ?post=códigos y, si el post es de un país o región, &lugar=México.
// El enlace lo arma generar.py de la skill post-vacante-linkedin. null si el enlace no viene de un post.
export function leerPost(q) {
  const codigos = (q.get('post') || '').split('.').filter(x => /^[0-9a-z]{1,7}$/.test(x));
  return codigos.length ? { codigos, lugar: q.get('lugar') || '' } : null;
}
export function ponerPost(q, p) {
  q.set('post', p.codigos.join('.'));
  if (p.lugar) q.set('lugar', p.lugar);
  return q;
}
// Evita dos seguidas de la misma organización, mientras se pueda.
export function mezclar(l) {
  l = [...l]; const out = [];
  while (l.length) { const i = l.findIndex(v => v.o !== out.at(-1)?.o); out.push(l.splice(Math.max(i, 0), 1)[0]); }
  return out;
}
// Día y hora de Chile ahora: { dia: 'AAAA-MM-DD', hora }.
export function enChile(f = new Date()) {
  const x = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Santiago', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', hourCycle: 'h23' }).formatToParts(f);
  const v = t => x.find(y => y.type === t).value;
  return { dia: `${v('year')}-${v('month')}-${v('day')}`, hora: +v('hour') };
}
// Fechas "AAAA-MM-DD".
export const restar = (f, d) => new Date(Date.parse(f + 'T12:00:00Z') - d * 86400000).toISOString().slice(0, 10);
// El día hábil que sigue (lunes a viernes; no mira feriados). El post "Recién publicadas" se arma hoy y sale ese día.
export const siguienteHabil = f => { const d = new Date(f + 'T12:00:00Z').getUTCDay(); return restar(f, d === 5 ? -3 : d === 6 ? -2 : -1); };
export const lunesDe = f => restar(f, (new Date(f + 'T12:00:00Z').getUTCDay() + 6) % 7);
// El semanal sale el lunes. Si ese día no salió o quedó alguien pendiente, sigue tocando hasta que se complete.
export const tocaSemanal = (estado, hoy) => estado.ultimoLunes < lunesDe(hoy);
// ¿Le toca hoy a esta persona? ultimo = día de su último correo.
export const leToca = (frecuencia, ultimo, estado, hoy) => frecuencia === 'diaria' ? ultimo !== hoy : tocaSemanal(estado, hoy) && !(ultimo >= lunesDe(hoy));
// Lo nuevo para una persona es lo que apareció después de su último correo (hasta 14 días atrás). Si nunca recibió uno: lo de hoy o lo de la semana.
const desdeCuando = (p, estado, hoy, ultimo) => ultimo ? [ultimo, restar(hoy, 14)].sort()[1] : p.frecuencia === 'diaria' ? restar(hoy, 1) : estado.ultimoLunes;
// estado.vistas = { url: día en que apareció en un envío }. abiertas = todas las abiertas que calzan (botón de abajo del correo); desde = el corte ("nuevas desde el 17 dic" en el sitio).
// Corte del diario: lo publicado desde el envío anterior, o sea lo de la tarde de ayer (16:00) más lo de hoy en la mañana (10:00).
export function elegir(vacantes, p, estado, hoy, ultimo) {
  const mias = vacantes.filter(v => abiertaEl(v, hoy) && calza(v, p)), abiertas = mias.length;
  const vista = v => estado.vistas[v.u] || hoy, desde = desdeCuando(p, estado, hoy, ultimo);
  const orden = l => mezclar(l.sort((a, b) => vista(b).localeCompare(vista(a)) || (b.fd || '').localeCompare(a.fd || '')));
  if (p.frecuencia === 'diaria') return { pronto: [], nuevas: orden(mias.filter(v => vista(v) > desde)), abiertas, desde };
  const pronto = mias.filter(v => cierraPronto(v.dl, hoy)).sort((a, b) => a.dl.localeCompare(b.dl));
  return { pronto, nuevas: orden(mias.filter(v => vista(v) > desde && !pronto.includes(v))), abiertas, desde };
}
// "Recién publicadas" (post diario de LinkedIn, 21/12/2026): abiertas que la organización publicó hace PLAZOS.recien días o menos.
// Sin fecha de publicación, cuenta la Nueva del sitio (detectada hoy o ayer).
// Orden (Lily, 21/12/2026): primero las organizaciones con menos vacantes abiertas en el sitio (las famosas salen en muchos
// lugares), después la más reciente. fuera(v) = true para las que no van (ONU y BID, ya propuestas otro día).
export const esRecien = (v, hoy) => v.fp ? dias(hoy, v.fp) <= PLAZOS.recien && v.fp <= hoy : esNueva(v.fd, hoy);
export function recienPublicadas(vacantes, hoy, fuera = () => false) {
  const abiertas = vacantes.filter(v => abiertaEl(v, hoy)), cuantas = {};
  for (const v of abiertas) cuantas[v.o] = (cuantas[v.o] || 0) + 1;
  return abiertas.filter(v => esRecien(v, hoy) && !fuera(v))
    .sort((a, b) => cuantas[a.o] - cuantas[b.o] || (b.fp || b.fd || '').localeCompare(a.fp || a.fd || ''));
}
// Bienvenida: hasta `tope` vacantes abiertas que calzan (5, corto para el celular; el resto, en el sitio). Primero las que cierran en 7 días, después las más recientes.
export function paraBienvenida(vacantes, p, hoy, tope = 5) {
  const mias = vacantes.filter(v => abiertaEl(v, hoy) && calza(v, p));
  const pronto = mias.filter(v => cierraPronto(v.dl, hoy)).sort((a, b) => a.dl.localeCompare(b.dl));
  const resto = mezclar(mias.filter(v => !pronto.includes(v)).sort((a, b) => (b.fd || '').localeCompare(a.fd || '')));
  return { total: mias.length, pronto: pronto.slice(0, tope), mas: resto.slice(0, Math.max(0, tope - pronto.length)) };
}
