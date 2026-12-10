// Qué vacantes le tocan a cada persona. Mismas reglas que el resumen del cuadro de suscripción.
import { REGIONES } from '../suscripcion/opciones.js';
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
// Evita dos seguidas de la misma organización, mientras se pueda.
export function mezclar(l) {
  l = [...l]; const out = [];
  while (l.length) { const i = l.findIndex(v => v.o !== out.at(-1)?.o); out.push(l.splice(Math.max(i, 0), 1)[0]); }
  return out;
}
// estado.vistas = { url: día en que apareció en un envío }. Nueva para el diario: de hoy. Para el lunes: después del lunes anterior.
export function elegir(vacantes, p, estado, hoy) {
  const mias = vacantes.filter(v => abiertaEl(v, hoy) && calza(v, p));
  const vista = v => estado.vistas[v.u] || hoy;
  const orden = l => mezclar(l.sort((a, b) => vista(b).localeCompare(vista(a)) || (b.fd || '').localeCompare(a.fd || '')));
  if (p.frecuencia === 'diaria') return { pronto: [], nuevas: orden(mias.filter(v => vista(v) === hoy)) };
  const pronto = mias.filter(v => v.dl && dias(v.dl, hoy) <= 7).sort((a, b) => a.dl.localeCompare(b.dl));
  return { pronto, nuevas: orden(mias.filter(v => vista(v) > estado.ultimoLunes && !pronto.includes(v))) };
}
