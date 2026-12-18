// Envía el boletín después de la publicación del Radar de la mañana (lunes a viernes).
//   MODO=auto    → lo normal. Solo sale si el sitio ya se publicó hoy desde las 10:00 de Chile
//                  (el Radar de las 10:00 publica cerca de las 10:15; la Bandeja de las 9:00 no cuenta; si el Radar falla, sale con el respaldo de las 11:00).
//   MODO=prueba  → manda UN correo a CORREO_PRUEBA, o a CORREO_PRUEBA_2 con PARA=segundo (TIPO=semanal, diaria, bienvenida o confirmacion). No marca nada como enviado.
//   MODO=aprobado → Lily dio su OK a la muestra de hoy (cerró el aviso TITULO).
//   REVISAR_HASTA=AAAA-MM-DD → hasta ese día, primero va una muestra a CORREO_PRUEBA y se espera el OK.
//   ABIERTO=si   → escribe a todas las personas suscritas; con cualquier otro valor, solo a CORREO_PRUEBA y CORREO_PRUEBA_2.
//   AVISAR=si    → si hoy no salió, termina con error para que se abra un aviso.
import { brevo, idsListas } from '../suscripcion/brevo.js';
import { CORREOS_DIA, limpiar } from '../suscripcion/opciones.js';
import { crear } from '../suscripcion/token.js';
import { elegir, enChile, lunesDe, paraBienvenida, restar, leToca, tocaSemanal } from './calce.mjs';
import { armar, armarBienvenida, armarConfirmacion, leerActualizado } from './correo.mjs';
import { conFranja, queHacer, soloRevisadas, textoAviso, tituloAviso } from './revision.mjs';

const { BREVO_API_KEY: CLAVE, TOKEN_KEY, GITHUB_TOKEN, GITHUB_REPOSITORY: REPO, MODO = 'prueba', TIPO = 'semanal', ABIERTO = 'no', AVISAR = 'no', REVISAR_HASTA = '', TITULO = '' } = process.env;
const PRUEBA = (process.env.CORREO_PRUEBA || '').trim().toLowerCase();
const PRUEBA_2 = (process.env.CORREO_PRUEBA_2 || '').trim().toLowerCase();
const PRUEBAS = [PRUEBA, PRUEBA_2].filter(Boolean);
const SERVICIO = 'https://suscripcion.empleosconimpacto.com', RAMA = 'boletin-estado', ARCHIVO = 'estado-boletin.json';
for (const [k, v] of Object.entries({ CLAVE, TOKEN_KEY, PRUEBA })) if (!v) { console.error('Falta', k); process.exit(1); }

const { dia: hoy, hora } = enChile();
const semana = new Date(hoy + 'T12:00:00Z').getUTCDay();
const salir = (txt, error) => { console.log(txt); process.exit(error ? 1 : 0); };

const datos = await (await fetch('https://empleosconimpacto.com/vacantes.json?t=' + Date.now())).json();
if (!Array.isArray(datos.vacantes) || datos.vacantes.length < 20) salir('El sitio tiene muy pocas vacantes: no se envía nada.', true);

const gh = (metodo, ruta, cuerpo) => fetch(`https://api.github.com/repos/${REPO}${ruta}`, { method: metodo, headers: { authorization: 'Bearer ' + GITHUB_TOKEN, accept: 'application/vnd.github+json', 'user-agent': 'boletin' }, body: cuerpo && JSON.stringify(cuerpo) });
async function leerEstado() {
  const r = await gh('GET', `/contents/${ARCHIVO}?ref=${RAMA}`);
  if (r.status === 404) { // primera vez: lo ya publicado cuenta desde el día en que se detectó
    return { ultimoLunes: '2026-12-07', vistas: Object.fromEntries(datos.vacantes.map(v => [v.u, v.fd || hoy])) };
  }
  if (!r.ok) throw new Error('No pude leer el estado: ' + r.status);
  const j = await r.json();
  return { ...JSON.parse(Buffer.from(j.content, 'base64').toString()), sha: j.sha };
}
async function guardarEstado({ sha, ...estado }) {
  if (!sha && (await gh('GET', `/git/ref/heads/${RAMA}`)).status === 404) {
    const main = await (await gh('GET', '/git/ref/heads/main')).json();
    const r = await gh('POST', '/git/refs', { ref: 'refs/heads/' + RAMA, sha: main.object.sha });
    if (!r.ok) throw new Error('No pude crear la rama del estado: ' + r.status);
  }
  const r = await gh('PUT', `/contents/${ARCHIVO}`, { message: 'Boletín ' + hoy, branch: RAMA, sha, content: Buffer.from(JSON.stringify(estado, null, 1)).toString('base64') });
  if (!r.ok) throw new Error('No pude guardar el estado: ' + r.status);
  return (await r.json()).content.sha;
}
async function mandar(correo, p, estado, { ultimo, prefijo = '' } = {}) {
  const t = await crear(TOKEN_KEY, { tipo: 'gestion', correo });
  const c = armar(p, elegir(datos.vacantes, p, estado, hoy, ultimo), hoy, { cambiar: `${SERVICIO}/p#g=${t}`, baja: `${SERVICIO}/p#b=${t}` });
  if (!c) return false;
  await brevo(CLAVE, 'POST', '/smtp/email', {
    sender: { name: 'Empleos con Impacto LATAM', email: 'boletin@empleosconimpacto.com' }, replyTo: { email: 'contacto@empleosconimpacto.com' },
    to: [{ email: correo }], subject: prefijo + c.asunto, htmlContent: c.html, tags: ['boletin-' + p.frecuencia],
    headers: { 'List-Unsubscribe': `<${SERVICIO}/baja-1clic?t=${t}>`, 'List-Unsubscribe-Post': 'List-Unsubscribe=One-Click' },
  });
  return true;
}
// Manda a Lily el boletín del día con todas las vacantes y abre el aviso para su OK. Devuelve false si no hay nada que mandar.
async function mandarMuestra() {
  // "Cambiar lo que recibo" abre la página real de Lily; la baja no hace nada, para que no se desuscriba sin querer.
  const enlaces = { cambiar: `${SERVICIO}/p#g=${await crear(TOKEN_KEY, { tipo: 'gestion', correo: PRUEBA })}`, baja: '#' }, piezas = [];
  for (const frecuencia of tocaSemanal(estado, hoy) ? ['semanal', 'diaria'] : ['diaria']) {
    const p = limpiar({ frecuencia }), c = armar(p, elegir(datos.vacantes, p, estado, hoy), hoy, enlaces, true);
    if (c) piezas.push({ ...c, frecuencia });
  }
  if (!piezas.length) return false;
  const pide = async (metodo, ruta, cuerpo) => { const r = await gh(metodo, ruta, cuerpo); if (!r.ok) throw new Error(`GitHub ${metodo} avisos: ${r.status}`); return r.json(); };
  const titulo = tituloAviso(hoy), abiertos = (await pide('GET', '/issues?state=open&per_page=100')).filter(i => i.user.login === 'github-actions[bot]');
  for (const i of abiertos) if (i.title.startsWith('Boletín del ') && i.title !== titulo) await pide('PATCH', '/issues/' + i.number, { state: 'closed', state_reason: 'not_planned' });
  const aviso = abiertos.find(i => i.title === titulo) || await pide('POST', '/issues', { title: titulo, body: textoAviso, assignees: [REPO.split('/')[0]] });
  estado.muestra = { dia: hoy, urls: datos.vacantes.map(v => v.u).filter(u => !estado.vistas[u]), aviso: aviso.number };
  for (const c of piezas) await brevo(CLAVE, 'POST', '/smtp/email', {
    sender: { name: 'Empleos con Impacto LATAM', email: 'boletin@empleosconimpacto.com' }, to: [{ email: PRUEBA }],
    subject: `[Para revisar] ${c.frecuencia === 'semanal' ? 'Semanal' : 'Diario'}: ${c.asunto}`, htmlContent: conFranja(c.html, aviso.html_url), tags: ['boletin-muestra'],
  });
  estado.sha = await guardarEstado(estado);
  return true;
}
const separa = s => (s ? String(s).split('|') : []);
const perfil = a => limpiar({ regiones: separa(a.REGIONES), paises: separa(a.PAISES), modalidades: separa(a.MODALIDADES), temas: separa(a.TEMAS), frecuencia: a.FRECUENCIA });

if (MODO === 'prueba') {
  const para = process.env.PARA === 'segundo' ? PRUEBA_2 : PRUEBA;
  if (!para) salir('Falta CORREO_PRUEBA_2.', true);
  const c = await brevo(CLAVE, 'GET', '/contacts/' + encodeURIComponent(para));
  if (TIPO === 'confirmacion') { // el mismo correo que manda el Worker al llenar el cuadro; su botón no confirma nada
    const k = armarConfirmacion(perfil(c.attributes || {}), `${SERVICIO}/p`);
    await brevo(CLAVE, 'POST', '/smtp/email', { sender: { name: 'Empleos con Impacto LATAM', email: 'boletin@empleosconimpacto.com' }, to: [{ email: para }], subject: '[Prueba] ' + k.asunto, htmlContent: k.html, tags: ['confirmacion-prueba'] });
    salir('Confirmación de prueba enviada.');
  }
  if (TIPO === 'bienvenida') { // la misma bienvenida que manda el Worker al confirmar, con lo que esa persona eligió
    const p = perfil(c.attributes || {}), t = await crear(TOKEN_KEY, { tipo: 'gestion', correo: para });
    const b = armarBienvenida(p, paraBienvenida(datos.vacantes, p, hoy), hoy, { cambiar: `${SERVICIO}/p#g=${t}`, baja: '#' });
    await brevo(CLAVE, 'POST', '/smtp/email', { sender: { name: 'Empleos con Impacto LATAM', email: 'boletin@empleosconimpacto.com' }, to: [{ email: para }], subject: '[Prueba] ' + b.asunto, htmlContent: b.html, tags: ['bienvenida-prueba'] });
    salir('Bienvenida de prueba enviada.');
  }
  const p = { ...perfil(c.attributes || {}), frecuencia: TIPO === 'diaria' ? 'diaria' : 'semanal' };
  const estado = await leerEstado();
  salir(await mandar(para, p, estado, { prefijo: '[Prueba] ' }) ? 'Correo de prueba enviado.' : 'No hay vacantes que calcen hoy: no se envió.');
}

if (semana === 0 || semana === 6) salir('Fin de semana: no hay envío.');
const pub = leerActualizado(datos.actualizado);
const estado = await leerEstado();
if (estado.ultimoEnvio === hoy) salir('El boletín de hoy ya salió.');
const aprobado = MODO === 'aprobado';
if (aprobado && TITULO !== tituloAviso(hoy)) salir('Ese aviso es de otro día: no se envía.');
// GitHub puede atrasar horas la corrida de las 14:00: si hoy no hubo ni muestra ni boletín, avisa igual.
if (hora < 9 || hora >= (aprobado ? 21 : 16)) salir('Fuera del horario de envío.', AVISAR === 'si' && estado.muestra?.dia !== hoy);
if (!pub || pub.dia !== hoy || pub.hora < 10) salir('El Radar de la mañana todavía no publica el sitio.', AVISAR === 'si');

const paso = queHacer({ hasta: REVISAR_HASTA, estado, hoy, aprobado });
if (paso === 'nada') salir('Hoy no hay una muestra que aprobar.');
if (paso === 'esperar') salir('La muestra de hoy ya se envió: falta el OK de Lily.');
if (paso === 'muestra' && await mandarMuestra()) salir('Muestra enviada a Lily: falta su OK.');
if (aprobado) { estado.muestra.aprobada = true; estado.sha = await guardarEstado(estado); }
datos.vacantes = soloRevisadas(datos.vacantes, estado, hoy);

for (const v of datos.vacantes) estado.vistas[v.u] ??= hoy;
const ids = await idsListas(CLAVE);
const personas = [];
const semanal = tocaSemanal(estado, hoy);
for (const id of semanal ? [ids.semanal, ids.diaria] : [ids.diaria])
  for (let offset = 0; ; offset += 500) {
    const { contacts = [] } = await brevo(CLAVE, 'GET', `/contacts/lists/${id}/contacts?limit=500&offset=${offset}`);
    personas.push(...contacts);
    if (contacts.length < 500) break;
  }
// Primero quienes llevan más tiempo sin correo: así el límite diario no deja siempre fuera a los mismos.
personas.sort((a, b) => (a.attributes?.ULTIMO_ENVIO || '').localeCompare(b.attributes?.ULTIMO_ENVIO || ''));
let enviados = 0, sinVacantes = 0, fallas = 0, pendientes = 0;
const ya = new Set();
for (const c of personas) {
  const correo = String(c.email).toLowerCase(), a = c.attributes || {};
  if (ya.has(correo) || c.emailBlacklisted || !a.CONFIRMADO || (ABIERTO !== 'si' && !PRUEBAS.includes(correo))) continue;
  ya.add(correo);
  const p = perfil(a);
  if (!leToca(p.frecuencia, a.ULTIMO_ENVIO, estado, hoy)) continue;
  if (enviados >= CORREOS_DIA.boletin) { pendientes++; continue; }
  try {
    if (!await mandar(correo, p, estado, { ultimo: a.ULTIMO_ENVIO })) { sinVacantes++; continue; }
    enviados++;
    await brevo(CLAVE, 'PUT', '/contacts/' + encodeURIComponent(correo), { attributes: { ULTIMO_ENVIO: hoy } });
  } catch (e) { fallas++; console.error(e.message); }
}
console.log(`Enviados: ${enviados}. Sin vacantes que calcen: ${sinVacantes}. Fallas: ${fallas}. Pendientes por el límite: ${pendientes}.`);
// Con fallas, el día queda abierto y se reintenta. Con fallas o pendientes, también queda abierto el semanal.
if (!fallas) estado.ultimoEnvio = hoy;
if (semanal && !fallas && !pendientes) estado.ultimoLunes = lunesDe(hoy);
const vigentes = new Set(datos.vacantes.map(v => v.u)), viejo = restar(hoy, 90);
for (const u in estado.vistas) if (!vigentes.has(u) && estado.vistas[u] < viejo) delete estado.vistas[u];
await guardarEstado(estado);
if (fallas) salir('Hubo fallas: se reintenta en la próxima corrida, sin repetir a quienes ya recibieron.', true);
if (pendientes) salir('Se llegó al límite diario: los pendientes reciben el suyo el próximo día de envío.', true);
