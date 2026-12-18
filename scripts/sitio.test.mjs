// El cuadro de suscripción del sitio no debe tener su propia copia de las reglas del boletín.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { PAISES, TEMAS } from '../suscripcion/opciones.js';

const sitio = await readFile(new URL('../site/index.html', import.meta.url), 'utf8');
const actualizar = await readFile(new URL('./actualizar.mjs', import.meta.url), 'utf8');
const leer = r => readFile(new URL(r, import.meta.url), 'utf8');

test('el sitio no repite la lista de países ni la regla de calce', () => {
  // México se salta: también es una región del filtro de vacantes.
  for (const p of PAISES.filter(p => p !== 'México')) assert.equal(sitio.includes(`'${p}'`), false, `el sitio escribe a mano "${p}"`);
  assert.equal(/Remoto \.\*\(LATAM/.test(sitio), false, 'el sitio tiene su propia regla de remotas');
});
test('el sitio carga las reglas compartidas y actualizar.mjs las publica', () => {
  assert.match(sitio, /import\('\.\/suscripcion\/opciones\.js'\)/);
  assert.match(sitio, /import\('\.\/boletin\/calce\.js'\)/);
  assert.match(actualizar, /'dist\/suscripcion\/opciones\.js', opciones/);
  assert.match(actualizar, /'dist\/boletin\/calce\.js', conVersion\(calce, '\.\.\/suscripcion\/opciones\.js'\)/);
  // con versión: la página y las reglas siempre de la misma publicación
  assert.match(actualizar, /conVersion\(conVersion\(await readFile\('site\/index\.html', 'utf8'\), '\.\/suscripcion\/opciones\.js'\), '\.\/boletin\/calce\.js'\)/);
});
test('los temas del sitio son los mismos del cuadro, en el mismo orden', () => {
  const delSitio = [...sitio.match(/const TEMAS = \[([\s\S]*?)\];/)[1].matchAll(/id: '([^']+)'/g)].map(m => m[1]);
  assert.deepEqual(delSitio, TEMAS);
});
test('los plazos (15 días abierta, Nueva, cierra pronto) viven solo en boletin/calce.mjs', async () => {
  const archivos = { 'site/index.html': sitio, 'scripts/actualizar.mjs': actualizar, 'scripts/freno.mjs': await leer('./freno.mjs'), 'boletin/correo.mjs': await leer('../boletin/correo.mjs') };
  const copias = [/DIAS_SIN_DEADLINE|DIAS_NUEVA/, /<=\s*15\b/, /quedan\s*<=\s*7\b/, /antig\s*<=\s*1\b/, /dias\([^)]*\)\s*<=\s*[27]\b/, /\bq\s*<=\s*7\b/, /'Cierra en [27] días'/];
  for (const [nombre, texto] of Object.entries(archivos)) for (const r of copias) assert.equal(r.test(texto), false, `${nombre} tiene su propia copia de un plazo (${r})`);
  assert.match(sitio, /reglas\.esNueva\(/); assert.match(sitio, /reglas\.cierraPronto\(/);
  assert.match(actualizar, /estadoEl\(/);
});
test('"Ver mis vacantes nuevas" del correo: el sitio usa el mismo código de vacante y la misma lectura del enlace', () => {
  assert.match(sitio, /reglas\.codigo\(v\.u\)/);
  assert.match(sitio, /reglas\.leerCorreo\(ps\)/);
  assert.match(sitio, /reglas\.ponerCorreo\(ps, correo\)/);
  assert.equal(/0x811c9dc5|0x01000193/.test(sitio), false, 'el sitio tiene su propia copia del código de vacante');
});
