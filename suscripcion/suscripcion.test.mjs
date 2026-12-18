import test from 'node:test';
import assert from 'node:assert/strict';
import { limpiar, correoValido, origenValido, resumen } from './opciones.js';
import { crear, abrir } from './token.js';
import worker, { Contador } from './index.js';
import { brevo, CAMPOS } from './brevo.js';
import { readFileSync } from 'node:fs';
import { CORREOS_DIA } from './opciones.js';

const K = 'x'.repeat(40), S = 'https://empleosconimpacto.com';
const env = { ABIERTA: 'no', TOKEN_KEY: K, BREVO_API_KEY: 'k', CORREO_PRUEBA: 'prueba@example.com' };
const post = (ruta, b, origin = S, e = env) => worker.fetch(new Request('https://w.test' + ruta, { method: 'POST', headers: { 'content-type': 'application/json', ...(origin && { origin }) }, body: JSON.stringify(b) }), e);
let pedidos = [];
globalThis.fetch = async (u, o) => {
  pedidos.push({ u: String(u), m: o.method, b: o.body && JSON.parse(o.body) });
  if (u.includes('/siteverify')) return Response.json(JSON.parse(o.body).secret === 'mala' ? { success: false, 'error-codes': ['invalid-input-secret'] } : { success: JSON.parse(o.body).response === 'bueno' });
  if (u.includes('/falla/')) return Response.json({ code: 'invalid_parameter', message: 'ana@correo.com' }, { status: 400 });
  if (u.includes('/contacts/lists')) return Response.json({ lists: [{ id: 1, name: 'Boletín diario' }, { id: 2, name: 'Boletín cada lunes' }] });
  return new Response(null, { status: 204 });
};
test.beforeEach(() => { pedidos = []; });

test('descarta lo que no está en el cuadro', () => {
  const p = limpiar({ regiones: ['Caribe', '<b>'], paises: 'Chile', temas: ['Clima', 'Clima'], frecuencia: 'x' });
  assert.deepEqual(p, { regiones: ['Caribe'], paises: [], modalidades: [], temas: ['Clima'], frecuencia: 'semanal' });
  assert.equal(resumen(p), 'Caribe · Todas las modalidades · Clima · Cada lunes');
});
test('correos', () => {
  assert.equal(correoValido(' Ana@Correo.com '), 'ana@correo.com');
  for (const c of ['', 'a@b', 'a b@c.cl', null, 'a@c.cl,d@e.cl', 'x'.repeat(260) + '@a.cl']) assert.equal(correoValido(c), null);
});
test('origen: solo "fuente" o "fuente/campaña" simples', () => {
  assert.equal(origenValido(' LinkedIn/26-12-14-Cierran '), 'linkedin/26-12-14-cierran');
  assert.equal(origenValido('linkedin'), 'linkedin');
  for (const o of ['', null, 5, '<b>', 'a/b/c', 'linkedin/', 'x'.repeat(21), 'linkedin/' + 'x'.repeat(41), 'a b']) assert.equal(origenValido(o), '');
});
test('enlaces: auténticos, del tipo correcto y sin vencer', async () => {
  const t = await crear(K, { tipo: 'confirmar', correo: 'a@b.cl', vence: 1000 });
  assert.equal((await abrir(K, t, 'confirmar', 999)).correo, 'a@b.cl');
  assert.equal(await abrir(K, t, 'confirmar', 1001), null);
  assert.equal(await abrir(K, t, 'gestion', 999), null);
  assert.equal(await abrir('y'.repeat(40), t, 'confirmar', 999), null);
  assert.equal(await abrir(K, 'AAAA' + t.slice(4), 'confirmar', 999), null);
  assert.equal(await abrir(K, '!!', 'confirmar'), null);
});
test('en modo de prueba solo acepta el correo de prueba', async () => {
  assert.equal((await post('/suscribir', { correo: 'otra@example.com' })).status, 403);
  assert.equal(pedidos.length, 0);
  assert.equal((await post('/suscribir', { correo: 'Prueba@example.com' })).status, 200);
  assert.equal(pedidos.length, 1); // solo el correo de confirmación: aún no guarda
  assert.match(pedidos[0].u, /smtp\/email/);
  // Mismo marco y letras de la marca que la bienvenida, guardadas en nuestro sitio.
  const c = pedidos[0].b;
  assert.ok(c.subject.startsWith('Confirma tu suscripción') && c.htmlContent.includes('Confirmar mi suscripción') && c.htmlContent.includes('empleosconimpacto.com/fuentes/') && c.htmlContent.includes('IBM Plex Serif'));
});
test('otro sitio no puede usarla', async () => assert.equal((await post('/suscribir', { correo: 'prueba@example.com' }, 'https://malo.test')).status, 403));
test('robots: el campo trampa no manda nada', async () => { await post('/suscribir', { correo: 'prueba@example.com', web: 'x' }); assert.equal(pedidos.length, 0); });
test('confirmar guarda en la lista elegida', async () => {
  const t = await crear(K, { tipo: 'confirmar', correo: 'prueba@example.com', p: { frecuencia: 'diaria', temas: ['Clima'] }, vence: Date.now() + 9999 });
  assert.equal((await post('/confirmar', { t })).status, 200);
  const g = pedidos.find(x => x.m === 'POST');
  assert.deepEqual([g.b.listIds, g.b.attributes.TEMAS, g.b.emailBlacklisted], [[1], 'Clima', false]);
  assert.match(g.b.attributes.CONFIRMADO, /^\d{4}-\d{2}-\d{2}$/);
  assert.equal(g.b.attributes.ORIGEN, ''); // llegó directo
  assert.deepEqual(pedidos.find(x => x.m === 'PUT').b.unlinkListIds, [2]);
});
test('el origen viaja en el enlace de confirmación y se guarda al confirmar', async () => {
  assert.equal((await post('/suscribir', { correo: 'prueba@example.com', origen: 'linkedin/26-12-14-cierran' })).status, 200);
  const t = decodeURIComponent(pedidos[0].b.htmlContent.match(/#c=([^"]+)/)[1]);
  pedidos = [];
  assert.equal((await post('/confirmar', { t })).status, 200);
  assert.equal(pedidos.find(x => x.m === 'POST' && x.u.endsWith('/contacts')).b.attributes.ORIGEN, 'linkedin/26-12-14-cierran');
  // Un origen raro no rompe la suscripción: se guarda vacío.
  pedidos = [];
  await post('/suscribir', { correo: 'prueba@example.com', origen: '<script>' });
  const t2 = decodeURIComponent(pedidos[0].b.htmlContent.match(/#c=([^"]+)/)[1]);
  pedidos = [];
  await post('/confirmar', { t: t2 });
  assert.equal(pedidos.find(x => x.m === 'POST' && x.u.endsWith('/contacts')).b.attributes.ORIGEN, '');
});
test('cambiar lo que recibe no toca la fecha de confirmación', async () => {
  const t = await crear(K, { tipo: 'gestion', correo: 'prueba@example.com' });
  const antes = globalThis.fetch;
  globalThis.fetch = async (u, o) => /contacts\/prueba/.test(u) && o.method === 'GET' ? Response.json({ attributes: { FRECUENCIA: 'semanal', CONFIRMADO: '2026-12-16' } }) : antes(u, o);
  try { assert.equal((await post('/cambiar', { t, p: { frecuencia: 'diaria' } })).status, 200); } finally { globalThis.fetch = antes; }
  const g = pedidos.find(x => x.m === 'POST');
  assert.equal(g.b.attributes.FRECUENCIA, 'diaria');
  assert.equal('CONFIRMADO' in g.b.attributes, false);
  assert.equal('ORIGEN' in g.b.attributes, false);
  assert.equal('emailBlacklisted' in g.b, false);
});
test('al confirmar llega la bienvenida, una sola vez', async () => {
  const antes = globalThis.fetch;
  const vacantes = Array.from({ length: 25 }, (_, i) => ({ t: 'Cargo ' + i, o: 'Org', u: 'https://x.org/' + i, fd: '2026-12-01', dl: '2099-01-01', p: ['Chile'], r: 'Sudamérica', m: 'Presencial', v: ['Clima'] }));
  let confirmado = '';
  globalThis.fetch = async (u, o) => {
    if (String(u).endsWith('/vacantes.json')) return Response.json({ vacantes });
    if (/contacts\/prueba/.test(u) && o.method === 'GET') return Response.json({ attributes: { CONFIRMADO: confirmado } });
    return antes(u, o);
  };
  try {
    const t = await crear(K, { tipo: 'confirmar', correo: 'prueba@example.com', p: { paises: ['Chile'], frecuencia: 'semanal' }, vence: Date.now() + 9999 });
    assert.equal((await post('/confirmar', { t })).status, 200);
    const b = pedidos.find(x => x.b?.tags?.[0] === 'bienvenida');
    assert.ok(b && b.b.subject.includes('bienvenida') && b.b.htmlContent.includes('Hoy hay 25 vacantes abiertas para ti') && b.b.headers['List-Unsubscribe']);
    assert.match(pedidos.find(x => x.b?.attributes?.ULTIMO_ENVIO)?.b.attributes.ULTIMO_ENVIO, /^\d{4}-\d{2}-\d{2}$/);
    // Segundo clic en el mismo enlace: ya estaba confirmada, no hay otra bienvenida ni fecha nueva.
    pedidos = []; confirmado = '2026-12-14';
    assert.equal((await post('/confirmar', { t })).status, 200);
    assert.equal(pedidos.some(x => x.b?.tags?.[0] === 'bienvenida'), false);
    assert.equal('CONFIRMADO' in pedidos.find(x => x.m === 'POST').b.attributes, false);
  } finally { globalThis.fetch = antes; }
});
test('si la bienvenida falla, la suscripción igual queda confirmada', async () => {
  const t = await crear(K, { tipo: 'confirmar', correo: 'prueba@example.com', p: {}, vence: Date.now() + 9999 });
  assert.equal((await post('/confirmar', { t })).status, 200); // vacantes.json no responde en esta prueba
  assert.ok(pedidos.some(x => x.b?.attributes?.CONFIRMADO));
});
test('la baja bloquea y borra lo elegido', async () => {
  const t = await crear(K, { tipo: 'gestion', correo: 'prueba@example.com' });
  assert.equal((await post('/baja', { t, motivo: 'trabajo' })).status, 200);
  const b = pedidos.find(x => x.b?.emailBlacklisted);
  assert.deepEqual([b.b.attributes.TEMAS, b.b.attributes.MOTIVO_BAJA], ['', 'trabajo']);
  assert.deepEqual([b.b.attributes.CONFIRMADO, b.b.attributes.ULTIMO_ENVIO, b.b.attributes.ORIGEN], ['', '', '']);
  pedidos = [];
  const r = await worker.fetch(new Request('https://w.test/baja-1clic?t=' + t, { method: 'POST' }), env);
  assert.equal(r.status, 200); assert.ok(pedidos.some(x => x.b?.emailBlacklisted));
});
test('un enlace falso no hace nada', async () => { assert.equal((await post('/baja', { t: 'falso' })).status, 400); assert.equal(pedidos.length, 0); });
test('abierta: sin pasar Turnstile no se manda nada', async () => {
  const e = { ...env, ABIERTA: 'si', TURNSTILE_KEY: 't' }, va = pase => post('/suscribir', { correo: 'ana@example.com', pase }, S, e);
  for (const pase of [undefined, '', 5, 'malo', 'x'.repeat(3000)]) assert.equal((await va(pase)).status, 403);
  assert.ok(!pedidos.some(x => /smtp/.test(x.u)));
  assert.equal((await va('bueno')).status, 200);
  assert.ok(pedidos.some(x => /smtp/.test(x.u)));
});
test('abierta sin la clave de Turnstile: no acepta a nadie', async () => assert.equal((await post('/suscribir', { correo: 'ana@example.com', pase: 'bueno' }, S, { ...env, ABIERTA: 'si' })).status, 502));
test('si la clave de Turnstile está mala, es un error del servicio', async () => assert.equal((await post('/suscribir', { correo: 'ana@example.com', pase: 'bueno' }, S, { ...env, ABIERTA: 'si', TURNSTILE_KEY: 'mala' })).status, 502));
test('tope diario de confirmaciones', async () => {
  const m = new Map(), c = new Contador({ storage: { get: async k => m.get(k), put: async (k, v) => { m.set(k, v); }, deleteAll: async () => m.clear() } });
  const pide = async (dia, quien) => (await (await c.fetch(new Request('https://x/', { method: 'POST', body: JSON.stringify({ dia, quien }) }))).json()).ok;
  assert.deepEqual([await pide('1', 'a'), await pide('1', 'a'), await pide('1', 'a'), await pide('1', 'a')], [true, true, true, false]);
  for (let i = 3; i < CORREOS_DIA.confirmaciones; i++) assert.ok(await pide('1', 'p' + i));
  assert.equal(await pide('1', 'z'), false);
  assert.equal(await pide('2', 'a'), true);
  const e = { ...env, CONTADOR: { idFromName: x => x, get: () => ({ fetch: async () => Response.json({ ok: false }) }) } };
  assert.equal((await post('/suscribir', { correo: 'prueba@example.com' }, S, e)).status, 429);
  assert.equal(pedidos.length, 0);
});
test('los errores de Brevo nunca muestran el correo', async () => {
  const error = await brevo('k', 'PUT', '/falla/ana%40correo.com').catch(x => x);
  assert.equal(error.message, 'Brevo PUT /falla: 400 invalid_parameter');
  assert.ok(!JSON.stringify({ ...error }).includes('ana'));
});

test('cada dato que se guarda en Brevo está en la política de privacidad', async () => {
  const pol = readFileSync(new URL('../site/privacidad.html', import.meta.url), 'utf8').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ');
  for (const [k, palabras] of Object.entries(CAMPOS)) assert.ok(pol.includes(palabras), `${k}: privacidad.html no dice "${palabras}"`);
  // Un campo sin registrar no se guarda.
  await assert.rejects(brevo('k', 'PUT', '/contacts/a', { attributes: { NOMBRE: 'Ana' } }), /sin registrar/);
  // preparar-brevo.mjs crea los campos desde la misma lista.
  assert.ok(readFileSync(new URL('./preparar-brevo.mjs', import.meta.url), 'utf8').includes('Object.keys(CAMPOS)'));
});
