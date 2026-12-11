// Arma el correo de una persona: { asunto, html }, o null si no hay nada que mandarle.
import { dias } from './calce.mjs';
const COL = { 'Desarrollo Social': '#FFB39B', Naturaleza: '#B9E68A', Agro: '#F5C451', Clima: '#8FD3F4', Finanzas: '#CBBEFF' };
const SERIF = "'IBM Plex Serif',Georgia,'Times New Roman',serif", SANS = "'Familjen Grotesk','Helvetica Neue',Arial,sans-serif";
const NAVY = '#1B2A41', VERDE = '#0E6655', SUAVE = '#4A5263', FINA = '#CDBFA3', PAPEL = '#F3ECDD', ROJO = '#9B1C10';
const MES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(' ');
const DIA = 'Domingo Lunes Martes Miércoles Jueves Viernes Sábado'.split(' ');
const MOD = { 'Remoto global': 'Remoto, desde cualquier país', 'Remoto LATAM': 'Remoto, desde América Latina', 'Remoto Américas': 'Remoto, desde América' };
const TOPE_PRONTO = 10, TOPE_NUEVAS = 15;
const e = s => String(s ?? '').replace(/\s*[–—]\s*/g, ' - ').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const y = l => l.length < 2 ? l.join('') : l.slice(0, -1).join(', ') + ' y ' + l.at(-1);
const n = (k, s, p) => `${k} ${k === 1 ? s : p}`;

function fila(v, hoy) {
  const temas = (v.v || []).filter(x => COL[x]).map(x => `<span style="white-space:nowrap;margin-right:12px"><span style="display:inline-block;width:10px;height:10px;background:${COL[x]};margin-right:6px"></span>${x}</span>`).join('');
  const ps = (v.p || []).filter(x => !['Remoto', 'Otro', 'Remoto sin país específico'].includes(x));
  const lugar = ps.length > 2 ? `${ps[0]}, ${ps[1]} y ${ps.length - 2} más` : y(ps);
  const m = (v.m || '').replace(/ [–-] /, ' '), mod = MOD[m] || m;
  let f = '<div style="font-size:13px;line-height:1.35;padding-top:2px">Sin fecha<br>de cierre</div>';
  if (v.dl) {
    const [, me, d] = v.dl.split('-').map(Number), q = dias(v.dl, hoy);
    f = `<div style="font-family:${SERIF};font-size:17px;line-height:1.28;font-weight:600;color:${q <= 7 ? ROJO : NAVY}">${d} ${MES[me - 1].slice(0, 3)}</div>` + (q < 2 ? `<div style="font-size:13px;color:${ROJO}">${q < 1 ? 'hoy' : 'mañana'}</div>` : '');
  }
  return `<tr><td width="76" valign="top" style="width:76px;padding:13px 0 14px;border-top:1px solid ${FINA};font-family:${SANS};color:${SUAVE}">${f}</td><td valign="top" style="padding:13px 0 14px;border-top:1px solid ${FINA};font-family:${SANS};font-size:15px;line-height:1.4;color:${SUAVE}"><a href="${e(/^https?:/.test(v.u) ? v.u : '#')}" target="_blank" style="font-family:${SERIF};font-size:17px;line-height:1.28;font-weight:600;color:${NAVY};text-decoration:underline;text-decoration-color:${FINA};text-underline-offset:3px">${e(v.t)}</a><div style="margin-top:3px;color:${NAVY}">${e(v.o)}${lugar ? ', ' + e(lugar) : ''}.${mod ? ' ' + e(mod) + '.' : ''}</div><div style="margin-top:4px;font-size:13px">${temas}</div></td></tr>\n`;
}
function seccion(titulo, color, l, tope, hoy, sitio) {
  if (!l.length) return '';
  const cab = titulo ? `<tr><td colspan="2" style="border-top:5px solid ${color};padding:9px 0 11px;font-family:${SERIF};font-size:22px;line-height:1.2;font-weight:600;color:${color}">${titulo}</td></tr>` : '';
  const resto = l.length - tope;
  const mas = resto > 0 ? `<tr><td></td><td style="padding:13px 0;border-top:1px solid ${FINA};font-family:${SANS};font-size:15px"><a href="${sitio}" style="color:${VERDE};font-weight:600">Y ${resto} más en el sitio</a></td></tr>` : '';
  const c = t => `<td style="padding:0 0 5px;font-family:${SANS};font-size:13px;color:${SUAVE}">${t}</td>`;
  return `<tr><td style="padding:0 0 30px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0">${cab}<tr>${c('Cierre')}${c('Vacante')}</tr>${l.slice(0, tope).map(v => fila(v, hoy)).join('')}${mas}</table></td></tr>`;
}
// completo = sin tope de vacantes (para la muestra que revisa Lily).
export function armar(p, { pronto, nuevas }, hoy, enlaces, completo = false) {
  const total = pronto.length + nuevas.length, lunes = p.frecuencia !== 'diaria';
  if (!total) return null;
  const lugares = [...p.regiones.map(x => x === 'Caribe' ? 'el Caribe' : x), ...p.paises], t = p.temas;
  let titulo = lunes ? n(total, 'vacante', 'vacantes') : n(total, 'vacante nueva', 'vacantes nuevas');
  if (!lugares.length && !t.length) titulo += ' en toda la región';
  else if (lugares.length > 2 || t.length > 2) titulo += ' para ti';
  else titulo += (t.length ? ' de ' + y(t) : '') + (lugares.length ? ' en ' + y(lugares) : '') + (lugares.length && (!p.modalidades.length || p.modalidades.includes('Remoto')) ? ' y remotas' : '');
  const perfil = [[...p.regiones, ...p.paises].join(', ') || 'Toda LATAM', p.modalidades.join(', ') || 'Todas las modalidades', t.join(', ') || 'Todos los temas'].join(' · ');
  // El sitio cruzaría región y país: si hay de los dos, va sin filtro de lugar.
  const q = new URLSearchParams();
  if (p.regiones.length && !p.paises.length) p.regiones.forEach(x => q.append('region', x));
  if (p.paises.length && !p.regiones.length) p.paises.forEach(x => q.append('pais', x));
  t.forEach(x => q.append('vertical', x));
  const sitio = 'https://empleosconimpacto.com/' + (q.size ? '?' + e(q.toString()) : '') + '#vacantes';
  const boton = `<a href="${sitio}" target="_blank" style="display:inline-block;background:${NAVY};color:#FFFDF8;font-family:${SANS};font-size:16px;font-weight:600;text-decoration:none;padding:13px 20px;border-radius:3px">Ver mis vacantes en el sitio</a>`;
  const L = (u, x) => `<a href="${u}" style="color:${NAVY}">${x}</a>`;
  const [a, m, d] = hoy.split('-').map(Number), primera = pronto[0] || nuevas[0];
  const fecha = `${DIA[new Date(hoy + 'T12:00:00Z').getUTCDay()]} ${d} de ${MES[m - 1]} de ${a}`;
  const html = `<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><meta name="supported-color-schemes" content="light"><title>${e(titulo)}</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Serif:ital,wght@0,400;0,600;1,400&family=Familjen+Grotesk:wght@400;600;700&display=swap"></head>
<body style="margin:0;padding:0;background:${PAPEL}"><div style="display:none;max-height:0;overflow:hidden">${e(primera.t)}, ${e(primera.o)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:${PAPEL}"><tr><td align="center" style="padding:20px 16px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;text-align:left">
<tr><td align="center" style="font-family:${SERIF};font-size:33px;line-height:1.05;font-weight:600;color:${NAVY};letter-spacing:-.5px;padding:6px 0 14px">Empleos <em style="font-weight:400">con</em> Impacto<div style="font-family:${SANS};font-size:12px;letter-spacing:3px;color:${VERDE};padding-top:7px">LATAM</div></td></tr>
<tr><td style="border-top:3px solid ${NAVY};border-bottom:1px solid ${NAVY};height:4px;line-height:4px;font-size:0">&nbsp;</td></tr>
<tr><td align="center" style="border-bottom:1px solid ${NAVY};padding:9px 0;font-family:${SANS};font-size:14px;color:${NAVY}">${fecha}</td></tr>
<tr><td style="padding:26px 0 16px;font-family:${SERIF};font-size:32px;line-height:1.14;font-weight:600;color:${NAVY}">${e(titulo)}</td></tr>
<tr><td style="padding:0 0 18px;font-family:${SANS};font-size:15px;line-height:1.55;color:${SUAVE}">Pediste: <b style="color:${NAVY}">${e(perfil)}</b><br><a href="${enlaces.cambiar}" style="color:${VERDE};font-weight:600">Cambiar lo que recibo</a></td></tr>
<tr><td style="padding:0 0 30px">${boton}</td></tr>
${seccion('Cierran pronto', ROJO, pronto, completo ? Infinity : TOPE_PRONTO, hoy, sitio)}${seccion(lunes ? 'Nuevas desde el lunes pasado' : '', VERDE, nuevas, completo ? Infinity : TOPE_NUEVAS, hoy, sitio)}<tr><td style="padding:6px 0 10px">${boton}</td></tr>
<tr><td style="padding:22px 0 0"><div style="border-top:3px solid ${NAVY};padding-top:16px;font-family:${SANS};font-size:14px;line-height:1.6;color:${SUAVE}">Recibes este correo ${lunes ? 'cada lunes' : 'a diario'} porque te suscribiste en ${L('https://empleosconimpacto.com', 'empleosconimpacto.com')}.<br><br>¿Encontraste trabajo? ${L(enlaces.baja, 'Cuéntanos y date de baja')}<br>${L(enlaces.baja, 'Darme de baja')} &nbsp;·&nbsp; ${L('https://empleosconimpacto.com/privacidad.html', 'Política de privacidad')}</div></td></tr>
</table></td></tr></table></body></html>`;
  return { asunto: titulo, html };
}
// "10-12-2026, 1:30 a. m. (hora de Chile)" → { dia: '2026-12-10', hora: 1 }
export function leerActualizado(s) {
  const x = /(\d{1,2})-(\d{1,2})-(\d{4}),?\s+(\d{1,2}):\d{2}\s*([ap])?/i.exec(s || '');
  if (!x) return null;
  let h = +x[4]; if (x[5]) h = h % 12 + (x[5].toLowerCase() === 'p' ? 12 : 0);
  return { dia: `${x[3]}-${x[2].padStart(2, '0')}-${x[1].padStart(2, '0')}`, hora: h };
}
