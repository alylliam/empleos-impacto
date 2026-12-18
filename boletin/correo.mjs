// Arma el correo de una persona: { asunto, html }, o null si no hay nada que mandarle.
import { cierraPronto, delCorreo, dias, paramsSuscripcion, ponerCorreo, restar } from './calce.mjs';
const COL = { 'Desarrollo Social': '#FFB39B', Naturaleza: '#B9E68A', Agro: '#F5C451', Clima: '#8FD3F4', Finanzas: '#CBBEFF' };
const SERIF = "'IBM Plex Serif',Georgia,'Times New Roman',serif", SANS = "'Familjen Grotesk','Helvetica Neue',Arial,sans-serif";
const NAVY = '#1B2A41', VERDE = '#0E6655', SUAVE = '#4A5263', FINA = '#CDBFA3', PAPEL = '#F3ECDD', ROJO = '#9B1C10';
const MES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(' ');
const DIA = 'Domingo Lunes Martes Miércoles Jueves Viernes Sábado'.split(' ');
// Remota sin país: la Región dice desde dónde se puede postular.
const DESDE = { Global: 'Remoto, desde cualquier país', LATAM: 'Remoto, desde América Latina', 'Américas': 'Remoto, desde América' };
// Cuántas vacantes van en el correo (corto para leer en el celular); el resto, con "Y N más en el sitio". Lily, 18/12/2026.
const TOPES = { diaria: { pronto: 3, nuevas: 5 }, semanal: { pronto: 5, nuevas: 7 } };
const e = s => String(s ?? '').replace(/\s*[–—]\s*/g, ' - ').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const y = l => l.length < 2 ? l.join('') : l.slice(0, -1).join(', ') + ' y ' + l.at(-1);
const n = (k, s, p) => `${k} ${k === 1 ? s : p}`;

function fila(v, hoy) {
  const temas = (v.v || []).filter(x => COL[x]).map(x => `<span style="white-space:nowrap;margin-right:12px"><span style="display:inline-block;width:10px;height:10px;background:${COL[x]};margin-right:6px"></span>${x}</span>`).join('');
  const ps = v.p || [];
  const lugar = ps.length > 2 ? `${ps[0]}, ${ps[1]} y ${ps.length - 2} más` : y(ps);
  const m = (v.m || '').startsWith('Remoto') ? 'Remoto' : v.m || '', mod = (m === 'Remoto' && !ps.length && DESDE[v.r]) || m || 'Modalidad no indicada';
  let f = '<div style="font-size:13px;line-height:1.35;padding-top:2px">Sin fecha<br>de cierre</div>';
  if (v.dl) {
    const [, me, d] = v.dl.split('-').map(Number), q = dias(v.dl, hoy);
    f = `<div style="font-family:${SERIF};font-size:17px;line-height:1.28;font-weight:600;color:${cierraPronto(v.dl, hoy) ? ROJO : NAVY}">${d} ${MES[me - 1].slice(0, 3)}</div>` + (q < 2 ? `<div style="font-size:13px;color:${ROJO}">${q < 1 ? 'hoy' : 'mañana'}</div>` : '');
  }
  return `<tr><td width="76" valign="top" style="width:76px;padding:13px 0 14px;border-top:1px solid ${FINA};font-family:${SANS};color:${SUAVE}">${f}</td><td valign="top" style="padding:13px 0 14px;border-top:1px solid ${FINA};font-family:${SANS};font-size:15px;line-height:1.4;color:${SUAVE}"><a href="${e(/^https?:/.test(v.u) ? v.u : '#')}" target="_blank" style="font-family:${SERIF};font-size:17px;line-height:1.28;font-weight:600;color:${NAVY};text-decoration:underline;text-decoration-color:${FINA};text-underline-offset:3px">${e(v.t)}</a><div style="margin-top:3px;color:${NAVY}">${e(v.o)}${lugar ? ', ' + e(lugar) : ''}.${mod ? ' ' + e(mod) + '.' : ''}</div><div style="margin-top:4px;font-size:13px">${temas}</div></td></tr>\n`;
}
// resto = cuántas quedan fuera del correo ("Y N más en el sitio"); por defecto, las que pasan del tope.
function seccion(titulo, color, l, tope, hoy, sitio, resto = l.length - tope) {
  if (!l.length) return '';
  const cab = titulo ? `<tr><td colspan="2" style="border-top:5px solid ${color};padding:9px 0 11px;font-family:${SERIF};font-size:22px;line-height:1.2;font-weight:600;color:${color}">${titulo}</td></tr>` : '';
  const mas = resto > 0 ? `<tr><td></td><td style="padding:13px 0;border-top:1px solid ${FINA};font-family:${SANS};font-size:15px"><a href="${sitio}" style="color:${VERDE};font-weight:600">Y ${resto} más en el sitio</a></td></tr>` : '';
  const c = t => `<td style="padding:0 0 5px;font-family:${SANS};font-size:13px;color:${SUAVE}">${t}</td>`;
  return `<tr><td style="padding:0 0 30px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0">${cab}<tr>${c('Cierre')}${c('Vacante')}</tr>${l.slice(0, tope).map(v => fila(v, hoy)).join('')}${mas}</table></td></tr>`;
}
const L = (u, x) => `<a href="${u}" style="color:${NAVY}">${x}</a>`;
const boton = (sitio, texto) => `<a href="${sitio}" target="_blank" style="display:inline-block;background:${NAVY};color:#FFFDF8;font-family:${SANS};font-size:16px;font-weight:600;text-decoration:none;padding:13px 20px;border-radius:3px">${texto}</a>`;
// Enlaces al sitio. Sin `correo`: todas las abiertas que calzan con la suscripción (misma regla, calza).
// Con `correo` (delCorreo): solo las vacantes de ese correo, las mismas y en el mismo número.
// utm_campaign dice de qué correo vino el clic: diario-26-12-16, semanal-26-12-14 o bienvenida.
const enlaceSitio = (p, campana, correo) => {
  const q = paramsSuscripcion(p);
  if (correo) ponerCorreo(q, correo);
  q.set('utm_source', 'boletin'); q.set('utm_campaign', campana);
  return 'https://empleosconimpacto.com/?' + e(q.toString()) + '#vacantes';
};
const perfil = p => [[...p.regiones, ...p.paises].join(', ') || 'Toda LATAM', p.modalidades.join(', ') || 'Todas las modalidades', p.temas.join(', ') || 'Todos los temas'].join(' · ');
const fechaLarga = hoy => { const [a, m, d] = hoy.split('-').map(Number); return `${DIA[new Date(hoy + 'T12:00:00Z').getUTCDay()]} ${d} de ${MES[m - 1]} de ${a}`; };
const cambiar = (p, enlaces, extra = '') => `<tr><td style="padding:0 0 ${extra ? 22 : 18}px;font-family:${SANS};font-size:15px;line-height:1.55;color:${SUAVE}">Pediste: <b style="color:${NAVY}">${e(perfil(p))}${extra}</b><br><a href="${enlaces.cambiar}" style="color:${VERDE};font-weight:600">Cambiar lo que recibo</a></td></tr>`;
// Lo que comparten todos los correos: cabecera, cuerpo y pie.
const pagina = ({ titulo, previa, fecha, cuerpo, pie }) => `<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><meta name="supported-color-schemes" content="light"><title>${e(titulo)}</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Serif:ital,wght@0,400;0,600;1,400&family=Familjen+Grotesk:wght@400;600;700&display=swap"></head>
<body style="margin:0;padding:0;background:${PAPEL}">${previa ? `<div style="display:none;max-height:0;overflow:hidden">${previa}</div>` : ''}
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:${PAPEL}"><tr><td align="center" style="padding:20px 16px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;text-align:left">
<tr><td align="center" style="font-family:${SERIF};font-size:33px;line-height:1.05;font-weight:600;color:${NAVY};letter-spacing:-.5px;padding:6px 0 14px">Empleos <em style="font-weight:400">con</em> Impacto<div style="font-family:${SANS};font-size:12px;letter-spacing:3px;color:${VERDE};padding-top:7px">LATAM</div></td></tr>
<tr><td style="border-top:3px solid ${NAVY};border-bottom:1px solid ${NAVY};height:4px;line-height:4px;font-size:0">&nbsp;</td></tr>
${fecha ? `<tr><td align="center" style="border-bottom:1px solid ${NAVY};padding:9px 0;font-family:${SANS};font-size:14px;color:${NAVY}">${fecha}</td></tr>\n` : ''}<tr><td style="padding:26px 0 ${fecha ? 16 : 12}px;font-family:${SERIF};font-size:32px;line-height:1.14;font-weight:600;color:${NAVY}">${e(titulo)}</td></tr>
${cuerpo}<tr><td style="padding:22px 0 0"><div style="border-top:3px solid ${NAVY};padding-top:16px;font-family:${SANS};font-size:14px;line-height:1.6;color:${SUAVE}">${pie}</div></td></tr>
</table></td></tr></table></body></html>`;

// completo = sin tope de vacantes (para la muestra que revisa Lily).
// abiertas = todas las abiertas que calzan con la persona; desde = el corte de las nuevas (elegir).
export function armar(p, { pronto, nuevas, abiertas, desde }, hoy, enlaces, completo = false) {
  const total = pronto.length + nuevas.length, lunes = p.frecuencia !== 'diaria';
  const tope = TOPES[lunes ? 'semanal' : 'diaria'];
  if (!total) return null;
  const lugares = [...p.regiones.map(x => x === 'Caribe' ? 'el Caribe' : x), ...p.paises], t = p.temas;
  let titulo = lunes ? n(total, 'vacante', 'vacantes') : n(total, 'vacante nueva', 'vacantes nuevas');
  if (!lugares.length && !t.length) titulo += ' en toda la región';
  else if (lugares.length > 2 || t.length > 2) titulo += ' para ti';
  else titulo += (t.length ? ' de ' + y(t) : '') + (lugares.length ? ' en ' + y(lugares) : '') + (lugares.length && (!p.modalidades.length || p.modalidades.includes('Remoto')) ? ' y remotas' : '');
  const campana = (lunes ? 'semanal-' : 'diario-') + hoy.slice(2);
  const sitio = enlaceSitio(p, campana, delCorreo({ desde, pronto, nuevas })), primera = pronto[0] || nuevas[0];
  const arriba = boton(sitio, lunes ? (total === 1 ? 'Ver la vacante de este correo' : `Ver las ${total} vacantes de este correo`) : `Ver mis vacantes nuevas (${total})`);
  const abajo = boton(enlaceSitio(p, campana), `Ver todas mis vacantes abiertas (${abiertas})`);
  const html = pagina({ titulo, previa: `${e(primera.t)}, ${e(primera.o)}`, fecha: fechaLarga(hoy),
    cuerpo: `${cambiar(p, enlaces)}
<tr><td style="padding:0 0 30px">${arriba}</td></tr>
${seccion('Cierran pronto', ROJO, pronto, completo ? Infinity : tope.pronto, hoy, sitio)}${seccion(lunes ? 'Nuevas desde el lunes pasado' : '', VERDE, nuevas, completo ? Infinity : tope.nuevas, hoy, sitio)}<tr><td style="padding:6px 0 10px">${abajo}</td></tr>\n`,
    pie: `Recibes este correo ${lunes ? 'cada lunes' : 'a diario'} porque te suscribiste en ${L('https://empleosconimpacto.com', 'empleosconimpacto.com')}.<br><br>¿Encontraste trabajo? ${L(enlaces.baja, 'Cuéntanos y date de baja')}<br>${L(enlaces.baja, 'Darme de baja')} &nbsp;·&nbsp; ${L('https://empleosconimpacto.com/privacidad.html', 'Política de privacidad')}` });
  return { asunto: titulo, html };
}

// Cuándo llega el primer boletín, contado desde hoy.
function primerBoletin(p, hoy) {
  const s = new Date(hoy + 'T12:00:00Z').getUTCDay();
  if (p.frecuencia === 'diaria') return `Tu primer boletín llega ${s >= 1 && s <= 4 || s === 0 ? 'mañana' : 'el lunes'}. Desde ahí, de lunes a viernes.`;
  const [, m, d] = restar(hoy, -((8 - s) % 7 || 7)).split('-').map(Number);
  return `Tu primer boletín llega el lunes ${d} de ${MES[m - 1]}. Desde ahí, cada lunes.`;
}
// Correo de bienvenida, apenas la persona confirma. b = paraBienvenida(...). Siempre sale, aunque hoy no haya vacantes.
export function armarBienvenida(p, b, hoy, enlaces) {
  const sitio = enlaceSitio(p, 'bienvenida'), ver = boton(sitio, `Ver las ${b.total} en el sitio`);
  const fuera = b.total - b.pronto.length - b.mas.length; // las que no caben en el correo: van al sitio
  const punto = t => `<tr><td style="padding:0 0 12px;font-family:${SANS};font-size:15px;line-height:1.5;color:${SUAVE}">${t}</td></tr>`;
  const vacantes = b.total
    ? `<tr><td style="padding:0 0 14px;font-family:${SERIF};font-size:24px;line-height:1.2;font-weight:600;color:${NAVY}">Hoy hay ${n(b.total, 'vacante abierta', 'vacantes abiertas')} para ti</td></tr>
<tr><td style="padding:0 0 28px">${ver}</td></tr>
${seccion('Cierran pronto', ROJO, b.pronto, Infinity, hoy, sitio, b.mas.length ? 0 : fuera)}${seccion('Más vacantes para ti', VERDE, b.mas, Infinity, hoy, sitio, fuera)}<tr><td style="padding:0 0 34px">${ver}</td></tr>\n`
    : `<tr><td style="padding:0 0 30px;font-family:${SANS};font-size:16px;line-height:1.55;color:${NAVY}">Hoy no hay vacantes abiertas así. Te escribiremos apenas aparezca una. Si quieres recibir más, <a href="${enlaces.cambiar}" style="color:${VERDE};font-weight:600">amplía lo que elegiste</a>.</td></tr>\n`;
  const html = pagina({ titulo: 'Te damos la bienvenida', previa: 'Confirmamos tu suscripción a Empleos con Impacto LATAM.',
    cuerpo: `<tr><td style="padding:0 0 18px;font-family:${SANS};font-size:16px;line-height:1.55;color:${NAVY}">Confirmamos tu suscripción.${b.total ? ' A continuación, te presentamos las vacantes de tu preferencia abiertas actualmente.' : ''}</td></tr>
${cambiar(p, enlaces, p.frecuencia === 'diaria' ? ' · Diario' : ' · Cada lunes')}
${vacantes}<tr><td style="border-top:5px solid ${NAVY};padding:9px 0 14px;font-family:${SERIF};font-size:22px;line-height:1.2;font-weight:600;color:${NAVY}">Qué esperar</td></tr>
${punto(`<b style="color:${NAVY}">${primerBoletin(p, hoy)}</b>`)}${punto(p.frecuencia === 'diaria'
  ? 'Cada día recibirás solo las vacantes nuevas que calcen contigo. Si no hay nada nuevo, ese día no te escribimos.'
  : 'Cada lunes recibirás las vacantes nuevas de la semana y las que cierran en los próximos 7 días, para que no se te pasen. Si no hay nada que calce, esa semana no te escribimos.')}${punto(`Agrega <b style="color:${NAVY}">boletin@empleosconimpacto.com</b> a tus contactos, para no caer en spam.`)}`,
    pie: `Recibes este correo porque confirmaste tu suscripción en ${L('https://empleosconimpacto.com', 'empleosconimpacto.com')}.<br><br>${L(enlaces.baja, 'Darme de baja')} &nbsp;·&nbsp; ${L('https://empleosconimpacto.com/privacidad.html', 'Política de privacidad')}` });
  return { asunto: 'Te damos la bienvenida a Empleos con Impacto LATAM', html };
}
// "10-12-2026, 1:30 a. m. (hora de Chile)" → { dia: '2026-12-10', hora: 1 }
export function leerActualizado(s) {
  const x = /(\d{1,2})-(\d{1,2})-(\d{4}),?\s+(\d{1,2}):\d{2}\s*([ap])?/i.exec(s || '');
  if (!x) return null;
  let h = +x[4]; if (x[5]) h = h % 12 + (x[5].toLowerCase() === 'p' ? 12 : 0);
  return { dia: `${x[3]}-${x[2].padStart(2, '0')}-${x[1].padStart(2, '0')}`, hora: h };
}
