// Qué vacantes le tocan a cada persona. Mismas reglas que el resumen del cuadro de suscripción.
import { REGIONES, limpiar } from '../suscripcion/opciones.js';
const num = f => Date.parse(f + 'T12:00:00Z') / 86400000;
export const dias = (a, b) => Math.round(num(a) - num(b));
export const abiertaEl = (v, hoy) => v.dl ? v.dl >= hoy : !!v.fd && dias(hoy, v.fd) <= 15;
export function calza(v, p) {
  const m = v.m || '', paises = v.p || [];
  if (p.modalidades.length && !p.modalidades.some(x => m.startsWith(x))) return false;
  if (p.temas.length && !(v.v || []).some(x => p.temas.includes(x))) return false;
  if (!p.regiones.length && !p.paises.length) return true;
  if (/^Remoto .*(LATAM|Américas|global)/.test(m) || p.regiones.includes(v.r)) return true;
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
export const lunesDe = f => restar(f, (new Date(f + 'T12:00:00Z').getUTCDay() + 6) % 7);
// El semanal sale el lunes. Si ese día no salió o quedó alguien pendiente, sigue tocando hasta que se complete.
export const tocaSemanal = (estado, hoy) => estado.ultimoLunes < lunesDe(hoy);
// ¿Le toca hoy a esta persona? ultimo = día de su último correo.
export const leToca = (frecuencia, ultimo, estado, hoy) => frecuencia === 'diaria' ? ultimo !== hoy : tocaSemanal(estado, hoy) && !(ultimo >= lunesDe(hoy));
// Lo nuevo para una persona es lo que apareció después de su último correo (hasta 14 días atrás). Si nunca recibió uno: lo de hoy o lo de la semana.
const desdeCuando = (p, estado, hoy, ultimo) => ultimo ? [ultimo, restar(hoy, 14)].sort()[1] : p.frecuencia === 'diaria' ? restar(hoy, 1) : estado.ultimoLunes;
// estado.vistas = { url: día en que apareció en un envío }.
export function elegir(vacantes, p, estado, hoy, ultimo) {
  const mias = vacantes.filter(v => abiertaEl(v, hoy) && calza(v, p));
  const vista = v => estado.vistas[v.u] || hoy, desde = desdeCuando(p, estado, hoy, ultimo);
  const orden = l => mezclar(l.sort((a, b) => vista(b).localeCompare(vista(a)) || (b.fd || '').localeCompare(a.fd || '')));
  if (p.frecuencia === 'diaria') return { pronto: [], nuevas: orden(mias.filter(v => vista(v) > desde)) };
  const pronto = mias.filter(v => v.dl && dias(v.dl, hoy) <= 7).sort((a, b) => a.dl.localeCompare(b.dl));
  return { pronto, nuevas: orden(mias.filter(v => vista(v) > desde && !pronto.includes(v))) };
}
// Bienvenida: hasta `tope` vacantes abiertas que calzan. Primero las que cierran en 7 días, después las más recientes.
export function paraBienvenida(vacantes, p, hoy, tope = 10) {
  const mias = vacantes.filter(v => abiertaEl(v, hoy) && calza(v, p));
  const pronto = mias.filter(v => v.dl && dias(v.dl, hoy) <= 7).sort((a, b) => a.dl.localeCompare(b.dl));
  const resto = mezclar(mias.filter(v => !pronto.includes(v)).sort((a, b) => (b.fd || '').localeCompare(a.fd || '')));
  return { total: mias.length, pronto: pronto.slice(0, tope), mas: resto.slice(0, Math.max(0, tope - pronto.length)) };
}
