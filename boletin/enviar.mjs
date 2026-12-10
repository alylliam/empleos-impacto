// Envía el boletín después de la primera publicación de la mañana (lunes a viernes).
//   MODO=auto    → lo normal. Solo sale si el sitio ya se publicó hoy después de las 9:00 de Chile.
//   MODO=prueba  → manda UN correo a CORREO_PRUEBA, o a CORREO_PRUEBA_2 con PARA=segundo (TIPO=semanal o diaria). No marca nada como enviado.
//   ABIERTO=si   → escribe a todas las personas suscritas; con cualquier otro valor, solo a CORREO_PRUEBA y CORREO_PRUEBA_2.
//   AVISAR=si    → si hoy no salió, termina con error para que se abra un aviso.
import { brevo, idsListas } from '../suscripcion/brevo.js';
import { limpiar } from '../suscripcion/opciones.js';
import { crear } from '../suscripcion/token.js';
import { elegir } from './calce.mjs';
import { armar, leerActualizado } from './correo.mjs';

const { BREVO_API_KEY: CLAVE, TOKEN_KEY, GITHUB_TOKEN, GITHUB_REPOSITORY: REPO, MODO = 'prueba', TIPO = 'semanal', ABIERTO = 'no', AVISAR = 'no' } = process.env;
const PRUEBA = (process.env.CORREO_PRUEBA || '').trim().toLowerCase();
const PRUEBA_2 = (process.env.CORREO_PRUEBA_2 || '').trim().toLowerCase();
const PRUEBAS = [PRUEBA, PRUEBA_2].filter(Boolean);
const SERVICIO = 'https://empleos-suscripcion.alylliam.workers.dev', RAMA = 'boletin-estado', ARCHIVO = 'estado-boletin.json';
const LIMITE = 280; // Brevo gratis: 300 correos al día; se dejan 20 para confirmaciones
for (const [k, v] of Object.entries({ CLAVE, TOKEN_KEY, PRUEBA })) if (!v) { console.error('Falta', k); process.exit(1); }

const chile = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Santiago', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', hourCycle: 'h23' }).formatToParts(new Date());
const parte = t => chile.find(x => x.type === t).value;
const hoy = `${parte('year')}-${parte('month')}-${parte('day')}`, hora = +parte('hour');
const semana = new Date(hoy + 'T12:00:00Z').getUTCDay(), esLunes = semana === 1;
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
}
async function mandar(correo, p, estado, prefijo = '') {
  const t = await crear(TOKEN_KEY, { tipo: 'gestion', correo });
  const c = armar(p, elegir(datos.vacantes, p, estado, hoy), hoy, { cambiar: `${SERVICIO}/p#g=${t}`, baja: `${SERVICIO}/p#b=${t}` });
  if (!c) return false;
  await brevo(CLAVE, 'POST', '/smtp/email', {
    sender: { name: 'Empleos con Impacto LATAM', email: 'boletin@empleosconimpacto.com' }, replyTo: { email: 'contacto@empleosconimpacto.com' },
    to: [{ email: correo }], subject: prefijo + c.asunto, htmlContent: c.html, tags: ['boletin-' + p.frecuencia],
    headers: { 'List-Unsubscribe': `<${SERVICIO}/baja-1clic?t=${t}>`, 'List-Unsubscribe-Post': 'List-Unsubscribe=One-Click' },
  });
  return true;
}
const separa = s => (s ? String(s).split('|') : []);
const perfil = a => limpiar({ regiones: separa(a.REGIONES), paises: separa(a.PAISES), modalidades: separa(a.MODALIDADES), temas: separa(a.TEMAS), frecuencia: a.FRECUENCIA });

if (MODO === 'prueba') {
  const para = process.env.PARA === 'segundo' ? PRUEBA_2 : PRUEBA;
  if (!para) salir('Falta CORREO_PRUEBA_2.', true);
  const c = await brevo(CLAVE, 'GET', '/contacts/' + encodeURIComponent(para));
  const p = { ...perfil(c.attributes || {}), frecuencia: TIPO === 'diaria' ? 'diaria' : 'semanal' };
  const estado = await leerEstado();
  salir(await mandar(para, p, estado, '[Prueba] ') ? 'Correo de prueba enviado.' : 'No hay vacantes que calcen hoy: no se envió.');
}

if (semana === 0 || semana === 6) salir('Fin de semana: no hay envío.');
const pub = leerActualizado(datos.actualizado);
const estado = await leerEstado();
if (estado.ultimoEnvio === hoy) salir('El boletín de hoy ya salió.');
if (hora < 9 || hora >= 16) salir('Fuera del horario de envío.');
if (!pub || pub.dia !== hoy || pub.hora < 9) salir('El sitio todavía no se publica hoy en la mañana.', AVISAR === 'si');

for (const v of datos.vacantes) estado.vistas[v.u] ??= hoy;
const ids = await idsListas(CLAVE);
const personas = [];
for (const id of esLunes ? [ids.semanal, ids.diaria] : [ids.diaria])
  for (let offset = 0; ; offset += 500) {
    const { contacts = [] } = await brevo(CLAVE, 'GET', `/contacts/lists/${id}/contacts?limit=500&offset=${offset}`);
    personas.push(...contacts);
    if (contacts.length < 500) break;
  }
let enviados = 0, sinVacantes = 0, fallas = 0, pendientes = 0;
const ya = new Set();
for (const c of personas) {
  const correo = String(c.email).toLowerCase(), a = c.attributes || {};
  if (ya.has(correo) || c.emailBlacklisted || !a.CONFIRMADO || a.ULTIMO_ENVIO === hoy || (ABIERTO !== 'si' && !PRUEBAS.includes(correo))) continue;
  ya.add(correo);
  const p = perfil(a);
  if (p.frecuencia === 'semanal' && !esLunes) continue;
  if (enviados >= LIMITE) { pendientes++; continue; }
  try {
    if (!await mandar(correo, p, estado)) { sinVacantes++; continue; }
    enviados++;
    await brevo(CLAVE, 'PUT', '/contacts/' + encodeURIComponent(correo), { attributes: { ULTIMO_ENVIO: hoy } });
  } catch (e) { fallas++; console.error(e.message); }
}
console.log(`Enviados: ${enviados}. Sin vacantes que calcen: ${sinVacantes}. Fallas: ${fallas}. Pendientes por el límite: ${pendientes}.`);
if (fallas) salir('Hubo fallas: se reintenta en la próxima corrida, sin repetir a quienes ya recibieron.', true);
if (esLunes) estado.ultimoLunes = hoy;
estado.ultimoEnvio = hoy;
const vigentes = new Set(datos.vacantes.map(v => v.u)), viejo = new Date(Date.parse(hoy) - 90 * 86400000).toISOString().slice(0, 10);
for (const u in estado.vistas) if (!vigentes.has(u) && estado.vistas[u] < viejo) delete estado.vistas[u];
await guardarEstado(estado);
if (pendientes) salir('Se llegó al límite diario de Brevo.', true);
