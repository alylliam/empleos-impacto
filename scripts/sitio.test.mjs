// El cuadro de suscripción del sitio no debe tener su propia copia de las reglas del boletín.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { PAISES, TEMAS } from '../suscripcion/opciones.js';

const sitio = await readFile(new URL('../site/index.html', import.meta.url), 'utf8');
const actualizar = await readFile(new URL('./actualizar.mjs', import.meta.url), 'utf8');

test('el sitio no repite la lista de países ni la regla de calce', () => {
  // México se salta: también es una región del filtro de vacantes.
  for (const p of PAISES.filter(p => p !== 'México')) assert.equal(sitio.includes(`'${p}'`), false, `el sitio escribe a mano "${p}"`);
  assert.equal(/Remoto \.\*\(LATAM/.test(sitio), false, 'el sitio tiene su propia regla de remotas');
});
test('el sitio carga las reglas compartidas y actualizar.mjs las publica', () => {
  assert.match(sitio, /import\('\.\/suscripcion\/opciones\.js'\)/);
  assert.match(sitio, /import\('\.\/boletin\/calce\.js'\)/);
  assert.match(actualizar, /'suscripcion\/opciones\.js', 'dist\/suscripcion\/opciones\.js'/);
  assert.match(actualizar, /'boletin\/calce\.mjs', 'dist\/boletin\/calce\.js'/);
});
test('los temas del sitio son los mismos del cuadro, en el mismo orden', () => {
  const delSitio = [...sitio.match(/const TEMAS = \[([\s\S]*?)\];/)[1].matchAll(/id: '([^']+)'/g)].map(m => m[1]);
  assert.deepEqual(delSitio, TEMAS);
});
