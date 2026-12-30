import test from 'node:test';
import assert from 'node:assert/strict';
import { calza, elegir, abiertaEl, estadoEl, esNueva, cierraPronto, leToca, lunesDe, mezclar, tocaSemanal, paramsSuscripcion, leerSuscripcion, paraBienvenida, recienPublicadas, enChile, codigo, delCorreo, ponerCorreo, leerCorreo } from './calce.mjs';
import { armar, armarBienvenida, leerActualizado } from './correo.mjs';
import { conFranja, queHacer, soloRevisadas } from './revision.mjs';
const P = (x = {}) => ({ regiones: [], paises: [], modalidades: [], temas: [], frecuencia: 'semanal', ...x });
const V = (x = {}) => ({ t: 'Cargo', o: 'Org', u: 'https://x.org/1', fd: '2026-12-10', dl: '2026-12-30', p: ['Chile'], r: 'Sudamérica', m: 'Presencial', v: ['Clima'], ...x });
const N = { cambiar: 'https://c', baja: 'https://b' };
test('calce por lugar, modalidad y tema', () => {
  assert.ok(calza(V(), P()));
  assert.ok(calza(V(), P({ paises: ['Chile'] })));
  assert.ok(!calza(V(), P({ paises: ['Perú'] })));
  assert.ok(calza(V({ p: ['Panamá', 'Perú'], r: 'LATAM' }), P({ regiones: ['Centroamérica'] })));
  assert.ok(calza(V({ p: [], r: 'Global', m: 'Remoto' }), P({ paises: ['Perú'] })));
  assert.ok(calza(V({ p: [], r: 'LATAM', m: 'Remoto' }), P({ regiones: ['Caribe'] })));
  assert.ok(!calza(V({ m: 'Remoto' }), P({ paises: ['Perú'] })));
  assert.ok(!calza(V(), P({ modalidades: ['Remoto'] })));
  // modalidad no indicada: le llega igual a quien filtra por modalidad (también como la muestra el sitio)
  assert.ok(calza(V({ m: null }), P({ modalidades: ['Remoto'] })) && calza(V({ m: 'No indicada' }), P({ modalidades: ['Presencial'] })));
  assert.ok(!calza(V(), P({ temas: ['Agro'] })));
});
test('abiertas', () => { assert.ok(abiertaEl(V({ dl: '2026-12-14' }), '2026-12-14')); assert.ok(!abiertaEl(V({ dl: '2026-12-13' }), '2026-12-14')); assert.ok(!abiertaEl(V({ dl: null, fd: '2026-11-01' }), '2026-12-14')); });
test('Estado en Notion: los mismos cortes de siempre', () => {
  const h = '2026-12-14';
  const casos = [
    ['2026-12-01', '2026-12-13', 'Cerrada'], ['2026-12-01', '2026-12-14', 'Cierra en 2 días'], ['2026-12-01', '2026-12-16', 'Cierra en 2 días'],
    ['2026-12-01', '2026-12-17', 'Cierra en 7 días'], ['2026-12-01', '2026-12-21', 'Cierra en 7 días'], ['2026-12-01', '2026-12-22', 'Abierta'],
    ['2026-12-14', '2026-12-30', 'Nueva'], ['2026-12-13', null, 'Nueva'], ['2026-12-12', null, 'Abierta'], ['2026-11-29', null, 'Abierta'],
    ['2026-11-28', null, 'Cerrada'], [null, null, 'Cerrada'], [null, '2026-12-30', 'Abierta'], ['2026-12-14', '2026-12-15', 'Cierra en 2 días'],
  ];
  for (const [fd, dl, e] of casos) assert.equal(estadoEl(fd, dl, h), e, `${fd} / ${dl}`);
  assert.ok(esNueva('2026-12-13', h) && !esNueva('2026-12-12', h) && !esNueva(null, h));
  assert.ok(cierraPronto('2026-12-21', h) && !cierraPronto('2026-12-22', h) && !cierraPronto(null, h));
});
test('el diario no repite lo de ayer y el lunes trae lo posterior al lunes pasado', () => {
  const l = [V({ u: 'a' }), V({ u: 'b' }), V({ u: 'c' }), V({ u: 'd', dl: '2026-12-16' })];
  const e = { ultimoLunes: '2026-12-07', vistas: { a: '2026-12-07', b: '2026-12-11', d: '2026-12-01' } };
  assert.deepEqual(elegir(l, P({ frecuencia: 'diaria' }), e, '2026-12-14').nuevas.map(v => v.u), ['c']);
  const s = elegir(l, P(), e, '2026-12-14');
  assert.deepEqual(s.nuevas.map(v => v.u).sort(), ['b', 'c']); assert.deepEqual(s.pronto.map(v => v.u), ['d']);
});
test('quien se quedó sin correo recibe lo acumulado, sin repetir', () => {
  const l = ['a', 'b', 'c', 'vieja'].map(u => V({ u })), e = { ultimoLunes: '2026-12-07', vistas: { a: '2026-12-14', b: '2026-12-15', c: '2026-12-16', vieja: '2026-11-20' } };
  const ve = (frecuencia, ultimo) => elegir(l, P({ frecuencia }), e, '2026-12-16', ultimo).nuevas.map(v => v.u).sort();
  assert.deepEqual(ve('diaria', '2026-12-15'), ['c']);
  assert.deepEqual(ve('diaria', '2026-12-14'), ['b', 'c']);
  assert.deepEqual(ve('diaria', '2026-10-01'), ['a', 'b', 'c']);
  assert.deepEqual(ve('diaria'), ['c']);
  assert.deepEqual(ve('semanal', '2026-12-07'), ['a', 'b', 'c']);
});
test('el semanal sale el lunes y, si no se completó, sigue tocando', () => {
  const antes = { ultimoLunes: '2026-12-07' }, listo = { ultimoLunes: '2026-12-14' };
  assert.deepEqual(['2026-12-14', '2026-12-18', '2026-12-20'].map(lunesDe), ['2026-12-14', '2026-12-14', '2026-12-14']);
  assert.deepEqual([tocaSemanal(antes, '2026-12-11'), tocaSemanal(antes, '2026-12-14'), tocaSemanal(antes, '2026-12-15'), tocaSemanal(listo, '2026-12-15')], [false, true, true, false]);
  assert.ok(leToca('semanal', '2026-12-07', antes, '2026-12-15') && leToca('semanal', undefined, antes, '2026-12-15'));
  assert.ok(!leToca('semanal', '2026-12-14', antes, '2026-12-15') && !leToca('semanal', '2026-12-07', listo, '2026-12-15'));
  assert.ok(leToca('diaria', '2026-12-14', listo, '2026-12-15') && !leToca('diaria', '2026-12-15', listo, '2026-12-15'));
});
test('sin vacantes no hay correo', () => assert.equal(armar(P(), { pronto: [], nuevas: [] }, '2026-12-14', N), null));
test('el correo', () => {
  const c = armar(P({ regiones: ['Centroamérica'] }), { pronto: [V({ t: '<b>X</b> – Y' })], nuevas: Array.from({ length: 20 }, () => V()), abiertas: 30 }, '2026-12-14', N);
  assert.equal(c.asunto, '21 vacantes en esta semana para ti');
  assert.ok(c.html.includes('Lunes 14 de diciembre de 2026') && c.html.includes('&lt;b&gt;X&lt;/b&gt; - Y') && c.html.includes('Y 13 más en el sitio'));
  assert.ok(!/[–—]/.test(c.html));
  // Topes: el semanal lleva hasta 5 que cierran pronto y 7 nuevas; el diario, hasta 5 nuevas.
  const s = armar(P(), { pronto: Array.from({ length: 8 }, () => V({ dl: '2026-12-16' })), nuevas: [V()], abiertas: 9 }, '2026-12-14', N);
  assert.ok(s.html.includes('Y 3 más en el sitio'));
  const d = armar(P({ frecuencia: 'diaria' }), { pronto: [], nuevas: Array.from({ length: 20 }, () => V()), abiertas: 20 }, '2026-12-15', N);
  assert.ok(d.html.includes('Y 15 más en el sitio'));
  assert.equal(d.asunto, '20 vacantes nuevas para ti');
  assert.ok(/<a [^>]*style="font-family:'Familjen Grotesk','Helvetica Neue'[^>]*font-size:17px/.test(d.html)); // título de vacante en Helvetica, no Georgia (Gmail)
  assert.ok(d.html.includes('Recibes este correo porque te suscribiste') && s.html.includes('Recibes este correo cada lunes porque'));
});
test('el enlace de la suscripción se lee igual en el sitio', () => {
  const p = P({ regiones: ['Centroamérica'], paises: ['Chile'], modalidades: ['Remoto'], temas: ['Clima', 'Naturaleza'] });
  assert.deepEqual(leerSuscripcion(new URLSearchParams(paramsSuscripcion(p).toString())), p);
  assert.equal(leerSuscripcion(new URLSearchParams('region=Caribe')), null);
  assert.deepEqual(leerSuscripcion(new URLSearchParams('suscripcion=1&sr=<b>&st=Clima')).temas, ['Clima']);
});
test('el código de una vacante: corto, fijo y distinto para cada link', () => {
  const us = Array.from({ length: 2000 }, (_, i) => 'https://jobs.undp.org/cj_view_job.cfm?cur_job_id=' + (90000 + i));
  const cs = us.map(codigo);
  assert.equal(new Set(cs).size, us.length);
  assert.ok(cs.every(c => /^[0-9a-z]{1,7}$/.test(c)));
  assert.equal(codigo('https://x.org/á'), codigo('https://x.org/á'));
});
test('el botón de arriba lleva exactamente las vacantes del correo; el de abajo, todas las abiertas', () => {
  const p = P({ paises: ['Chile'], frecuencia: 'diaria' }), estado = { vistas: { 'https://x.org/vieja': '2026-12-15' }, ultimoLunes: '2026-12-14' };
  const l = [V({ u: 'https://x.org/vieja' }), ...Array.from({ length: 21 }, (_, i) => V({ u: 'https://x.org/n' + i, o: 'O' + i })), V({ u: 'https://x.org/peru', p: ['Perú'] })];
  const b = elegir(l, p, estado, '2026-12-16', '2026-12-15');
  assert.equal(b.nuevas.length, 21); assert.equal(b.abiertas, 22);
  const html = armar(p, b, '2026-12-16', N).html.replace(/&amp;/g, '&');
  assert.ok(html.includes('Ver mis vacantes nuevas (21)') && html.includes('Ver todas mis vacantes abiertas (22)') && html.includes('Y 16 más en el sitio'));
  const enlaces = [...html.matchAll(/href="(https:\/\/empleosconimpacto\.com\/\?[^"]+)"/g)].map(m => new URL(m[1]));
  const arriba = enlaces[0].searchParams, abajo = enlaces.at(-1).searchParams;
  const c = leerCorreo(arriba);
  assert.equal(c.desde, '2026-12-15'); // el sitio dice "nuevas desde el 15 dic": el día del correo anterior
  assert.deepEqual(new Set(c.nuevas), new Set(b.nuevas.map(v => codigo(v.u)))); // las 21, también las que no caben en el correo
  assert.deepEqual(leerSuscripcion(arriba).paises, ['Chile']);
  assert.equal(arriba.get('utm_source'), 'boletin'); assert.equal(arriba.get('utm_campaign'), 'diario-26-12-16');
  assert.equal(leerCorreo(abajo), null); assert.deepEqual(leerSuscripcion(abajo).paises, ['Chile']);
  // "Y 16 más" lleva a las mismas del correo
  assert.ok(enlaces.filter(u => leerCorreo(u.searchParams)).length >= 2);
});
test('semanal: el botón dice cuántas trae el correo y separa cierran pronto de nuevas', () => {
  const b = { pronto: [V({ u: 'https://x.org/p', dl: '2026-12-16' })], nuevas: [V({ u: 'https://x.org/n' })], abiertas: 9, desde: '2026-12-07' };
  const html = armar(P(), b, '2026-12-14', N).html.replace(/&amp;/g, '&');
  assert.ok(html.includes('Ver las 2 vacantes de este correo') && html.includes('Ver todas mis vacantes abiertas (9)'));
  const c = leerCorreo(new URL(html.match(/href="(https:\/\/empleosconimpacto\.com\/\?[^"]+)"/)[1]).searchParams);
  assert.deepEqual(c, { desde: '2026-12-07', nuevas: [codigo('https://x.org/n')], pronto: [codigo('https://x.org/p')] });
  assert.ok(html.includes('utm_campaign=semanal-26-12-14'));
});
test('el sitio no acepta cualquier cosa como vacantes del correo', () => {
  assert.equal(leerCorreo(new URLSearchParams('desde=2026-12-16')), null);
  assert.equal(leerCorreo(new URLSearchParams('cv=abc')), null);
  assert.deepEqual(leerCorreo(new URLSearchParams('desde=2026-12-16&cv=abc.<b>.zz')).nuevas, ['abc', 'zz']);
  const c = delCorreo({ desde: '2026-12-16', nuevas: [V({ u: 'a' })] });
  assert.deepEqual(leerCorreo(ponerCorreo(new URLSearchParams(), c)), c);
});
test('bienvenida: hasta 5, primero las que cierran pronto, y el mismo total que el sitio', () => {
  const pronto = Array.from({ length: 3 }, (_, i) => V({ u: 'p' + i, dl: '2026-12-1' + (6 + i), o: 'O' + i }));
  const otras = Array.from({ length: 12 }, (_, i) => V({ u: 'o' + i, dl: '2027-01-20', o: 'Q' + i }));
  const b = paraBienvenida([...otras, ...pronto, V({ u: 'cerrada', dl: '2026-12-01' }), V({ u: 'peru', p: ['Perú'] })], P({ paises: ['Chile'] }), '2026-12-14');
  assert.equal(b.total, 15);
  assert.deepEqual(b.pronto.map(v => v.u), ['p0', 'p1', 'p2']);
  assert.equal(b.mas.length, 2);
  const c = armarBienvenida(P({ paises: ['Chile'] }), b, '2026-12-14', N);
  assert.equal(c.asunto, 'Te damos la bienvenida a Empleos con Impacto LATAM');
  assert.ok(c.html.includes('Hoy hay 15 vacantes abiertas para ti') && c.html.includes('Ver las 15 en el sitio') && c.html.includes('Más vacantes para ti') && c.html.includes('Y 10 más en el sitio'));
  // Si todas caben, no dice "más en el sitio"; si solo hay de las que cierran pronto, el aviso va bajo esa lista.
  assert.ok(!armarBienvenida(P(), paraBienvenida(pronto, P(), '2026-12-14'), '2026-12-14', N).html.includes('más en el sitio'));
  const solo = paraBienvenida(Array.from({ length: 7 }, (_, i) => V({ u: 'x' + i, dl: '2026-12-16', o: 'X' + i })), P(), '2026-12-14');
  assert.ok(armarBienvenida(P(), solo, '2026-12-14', N).html.includes('Y 2 más en el sitio'));
  assert.ok(c.html.includes('¿Qué tipo de trabajo con impacto buscas?</b> Responde este correo y cuéntanos.')); // voz del usuario (10.5)
  assert.ok(c.html.includes('Tu primer boletín llega el lunes 21 de diciembre') && c.html.includes('?suscripcion=1&amp;sp=Chile&amp;utm_source=boletin&amp;utm_campaign=bienvenida#vacantes'));
  assert.ok(!/[–—]/.test(c.html));
});
test('bienvenida sin vacantes y cuándo llega el primer diario', () => {
  const vacia = armarBienvenida(P({ frecuencia: 'diaria' }), { total: 0, pronto: [], mas: [] }, '2026-12-18', N).html;
  assert.ok(vacia.includes('Hoy no hay vacantes abiertas así') && !vacia.includes('Ver las 0'));
  assert.ok(vacia.includes('Tu primer boletín llega el lunes. Desde ahí, de lunes a viernes.')); // viernes 18
  assert.ok(vacia.includes('Recibirás solo las vacantes nuevas') && !vacia.includes('Cierran pronto')); // el diario no trae «Cierran pronto»
  assert.ok(armarBienvenida(P(), { total: 0, pronto: [], mas: [] }, '2026-12-18', N).html.includes('las que cierran en los próximos 7 días'));
  assert.ok(armarBienvenida(P({ frecuencia: 'diaria' }), { total: 0, pronto: [], mas: [] }, '2026-12-15', N).html.includes('llega mañana'));
});
test('hora de Chile', () => assert.deepEqual(enChile(new Date('2026-12-14T13:30:00Z')), { dia: '2026-12-14', hora: 10 }));
test('mezclar', () => assert.deepEqual(mezclar([{ o: 1 }, { o: 1 }, { o: 2 }]).map(x => x.o), [1, 2, 1]));
test('hora de publicación', () => {
  assert.deepEqual(leerActualizado('10-12-2026, 1:30 a. m. (hora de Chile)'), { dia: '2026-12-10', hora: 1 });
  assert.deepEqual(leerActualizado('9-12-2026, 12:05 p. m.'), { dia: '2026-12-09', hora: 12 });
  assert.equal(leerActualizado(''), null);
});
test('revisión: muestra, espera, OK y después automático', () => {
  const hoy = '2026-12-14', hasta = '2026-12-18', q = (muestra, x = {}) => queHacer({ hasta, estado: { muestra }, hoy, aprobado: false, ...x });
  const m = { dia: hoy, urls: [] };
  assert.equal(q(undefined), 'muestra');
  assert.equal(q({ dia: '2026-12-11', urls: [], aprobada: true }), 'muestra');
  assert.equal(q(m), 'esperar');
  assert.equal(q(m, { aprobado: true }), 'enviar');
  assert.equal(q({ ...m, aprobada: true }), 'enviar');
  assert.equal(q({ dia: '2026-12-11', urls: [] }, { aprobado: true }), 'nada');
  assert.equal(q(undefined, { hasta }), 'muestra');
  assert.equal(queHacer({ hasta, estado: {}, hoy: '2026-12-19', aprobado: false }), 'enviar');
  assert.equal(queHacer({ hasta: '', estado: {}, hoy, aprobado: false }), 'enviar');
});
test('lo publicado después de la muestra espera al próximo envío', () => {
  const l = [V({ u: 'vieja' }), V({ u: 'revisada' }), V({ u: 'despues' })], e = { vistas: { vieja: '2026-12-01' }, muestra: { dia: '2026-12-14', urls: ['revisada'] } };
  assert.deepEqual(soloRevisadas(l, e, '2026-12-14').map(v => v.u), ['vieja', 'revisada']);
  assert.equal(soloRevisadas(l, e, '2026-12-15').length, 3);
});
test('la muestra trae todas las vacantes y la franja', () => {
  const c = armar(P(), { pronto: [], nuevas: Array.from({ length: 20 }, () => V()) }, '2026-12-14', N, true);
  assert.ok(!c.html.includes('más en el sitio'));
  assert.ok(conFranja(c.html, 'https://aviso').includes('href="https://aviso"'));
});
test('Recién publicadas: publicada hace 2 días o menos; sin fecha de publicación, la Nueva del sitio', () => {
  const h = '2026-12-21';
  const l = [V({ u: 'a', fp: '2026-12-19' }), V({ u: 'b', fp: '2026-12-18' }), V({ u: 'c', fd: '2026-12-20' }), V({ u: 'd', fd: '2026-12-19' }),
    V({ u: 'e', fp: '2026-12-21', dl: '2026-12-20' }), V({ u: 'f', fp: '2026-12-21', o: 'UNICEF' })];
  assert.deepEqual(recienPublicadas(l, h, v => v.o === 'UNICEF').map(v => v.u).sort(), ['a', 'c']);
  // primero las organizaciones con menos vacantes abiertas en el sitio
  const g = [V({ u: 'g1', o: 'Grande', fp: '2026-12-21' }), V({ u: 'g2', o: 'Grande', fp: '2026-12-21' }), V({ u: 'g3', o: 'Grande', fd: '2026-12-01' }), V({ u: 'c1', o: 'Chica', fp: '2026-12-19' })];
  assert.deepEqual(recienPublicadas(g, h).map(v => v.u), ['c1', 'g1', 'g2']);
});
test('Recién publicadas: se arma para el día hábil siguiente y sin las que cierran ese día o antes', async () => {
  const { saleEl, cierraAntes } = await import('./linkedin.mjs');
  assert.equal(saleEl('2026-12-31'), '2026-12-31'); // hasta el 31/12/2026, para el mismo día
  assert.equal(saleEl('2027-01-01'), '2027-01-04'); // viernes: el lunes
  assert.equal(saleEl('2027-01-04'), '2027-01-05');
  assert.ok(cierraAntes('2027-01-05', '2027-01-04', '2027-01-05') && cierraAntes('2027-01-04', '2027-01-04', '2027-01-05'));
  assert.ok(!cierraAntes('2027-01-06', '2027-01-04', '2027-01-05') && !cierraAntes(null, '2027-01-04', '2027-01-05'));
  assert.ok(!cierraAntes('2026-12-30', '2026-12-30', '2026-12-30'));
});
test('Recién publicadas: lee la lista "Nunca ONU ni BID" de la skill y revisa los links', async () => {
  const { nuncaOnuNiBid, problema, muerto } = await import('./linkedin.mjs');
  const { readFileSync } = await import('node:fs');
  const fuera = nuncaOnuNiBid(readFileSync(new URL('../claude/skills/post-vacante-linkedin/SKILL.md', import.meta.url), 'utf8'));
  assert.ok(fuera(V({ to: 'ONU', o: 'Otra' })) && fuera(V({ to: 'Multilateral / Banco de Desarrollo' })));
  assert.ok(fuera(V({ to: 'ONG', o: 'UNICEF' })) && fuera(V({ o: 'BID Invest' })) && fuera(V({ o: 'ONU Mujeres' })));
  assert.ok(!fuera(V({ to: 'ONG', o: 'Fundación Unidos' })) && !fuera(V({ o: 'WWF' })));
  const h = '2026-12-21';
  assert.equal(problema({ http: '200', cierre_en_pagina: null, dice_cerrada: null }, h), null);
  assert.ok(problema({ http: '404' }, h) && problema({ http: '0' }, h));
  assert.ok(muerto({ http: '404' }, h) && !muerto({ http: '429' }, h) && muerto({ http: '200', dice_cerrada: 'closed' }, h));
  assert.ok(problema({ http: '200', dice_cerrada: 'no longer accepting' }, h));
  assert.ok(problema({ http: '200', cierre_en_pagina: '2026-12-20' }, h) && !problema({ http: '200', cierre_en_pagina: '2026-12-21' }, h));
});
test('imagen de Recién publicadas: lleva cada vacante, su modalidad y el color de su tema', async () => {
  const { spawnSync } = await import('node:child_process');
  const py = `import sys, datetime as dt
sys.path.insert(0, sys.argv[1])
import generar as g
v = dict(titulo='Cargo <1>', organizacion='Org', pais=['Perú'], modalidad='Híbrido', vertical=['Agro'], cierre=None, link='x')
print(g.PASTILLA['Agro']); print(g.recien([v, {**v, 'vertical': [], 'modalidad': None}], dt.date(2026, 12, 22)))`;
  const r = spawnSync('python3', ['-B', '-c', py, new URL('../claude/skills/post-vacante-linkedin', import.meta.url).pathname], { encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
  const [color, ...html] = r.stdout.split('\n'), h = html.join('\n');
  assert.ok(h.includes('Cargo &lt;1&gt;') && h.includes('Perú · Híbrido') && h.includes('2 vacantes') && h.includes('background:' + color));
});
test('link de los posts de LinkedIn: generar.py y el sitio reconocen las mismas vacantes', async () => {
  const { spawnSync } = await import('node:child_process');
  const { mkdtempSync, writeFileSync } = await import('node:fs');
  const { tmpdir } = await import('node:os');
  const { leerPost, ponerPost } = await import('./calce.mjs');
  const us = ['https://x.org/a?b=1', 'https://x.org/á%20ñ', 'https://careers.org/job/123'];
  const f = mkdtempSync(tmpdir() + '/post-') + '/e.json';
  writeFileSync(f, JSON.stringify(us.map((link, i) => ({ titulo: 'Cargo ' + i, organizacion: 'Org', link }))));
  const r = spawnSync('python3', [new URL('../claude/skills/post-vacante-linkedin/generar.py', import.meta.url).pathname, f, '--formato', 'recien', '--fecha', '2026-12-21'], { encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
  const links = r.stdout.match(/https?:\S+/g);
  assert.equal(links.length, 1, 'el post lleva un solo link, al sitio');
  const q = new URL(links[0]).searchParams;
  assert.deepEqual(leerPost(q), { codigos: us.map(codigo), lugar: '' });
  assert.equal(q.get('utm_campaign'), '26-12-21-recien');
  const p = { codigos: ['abc'], lugar: 'México' };
  assert.deepEqual(leerPost(ponerPost(new URLSearchParams(), p)), p);
  assert.equal(leerPost(new URLSearchParams('post=<b>')), null);
});
