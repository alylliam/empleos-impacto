// La lista de países es una sola: la del Radar (radar/util.py) y la del cuadro, el sitio y el boletín (suscripcion/opciones.js)
// tienen que decir lo mismo. Si se agrega un país en una, esta prueba falla hasta agregarlo en la otra (y en Notion, campo País).
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { execFileSync } from 'node:child_process';
import { FUERA_DE_LATAM, PAISES, REGIONES } from '../suscripcion/opciones.js';
import { calza } from '../boletin/calce.mjs';

const raiz = new URL('..', import.meta.url).pathname;
const radar = JSON.parse(execFileSync('python3', ['-c', "import sys, json; sys.path.insert(0, 'radar'); import util; print(json.dumps({k: v[1] for k, v in util.PAISES.items()}))"], { cwd: raiz }));

test('los países del Radar y los del cuadro son los mismos, con la misma subregión', () => {
  assert.deepEqual([...PAISES].sort(), Object.keys(radar).sort());
  for (const [region, paises] of Object.entries(REGIONES)) for (const p of paises) assert.equal(radar[p], region, `${p}: el Radar dice ${radar[p]}`);
  assert.equal(radar['México'], 'México');
});
test('País nunca es "Remoto" ni "Otro"', () => {
  for (const x of ['Remoto', 'Otro', 'Remoto sin país específico']) assert.ok(![...PAISES, ...FUERA_DE_LATAM].includes(x));
});
test('la publicación saca del País lo que no es un país', async () => {
  const a = await readFile(new URL('./actualizar.mjs', import.meta.url), 'utf8');
  assert.match(a, /p: soloPaises\(multi\(P\['País'\]\)/);
});
test('una remota sin país le llega a quien eligió un país; una de Santa Lucía, a quien eligió el Caribe', () => {
  const P = x => ({ regiones: [], paises: [], modalidades: [], temas: [], ...x });
  assert.ok(calza({ p: [], r: 'LATAM', m: 'Remoto', v: ['Clima'] }, P({ paises: ['Chile'] })));
  assert.ok(calza({ p: ['Santa Lucía'], r: 'Caribe', m: 'Presencial', v: ['Clima'] }, P({ regiones: ['Caribe'] })));
  assert.ok(calza({ p: ['Santa Lucía'], r: 'Caribe', m: 'Presencial', v: ['Clima'] }, P({ paises: ['Santa Lucía'] })));
});
