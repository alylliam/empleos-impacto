// Los créditos de las fotos viven solo en site/fotos/CREDITOS.md: el pie se arma desde ahí y cada foto tiene su fila.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile, readdir } from 'node:fs/promises';
import { conCreditos, leerCreditos, pieDeFotos } from './creditos.mjs';

const leer = r => readFile(new URL(r, import.meta.url), 'utf8');
const sitio = await leer('../site/index.html');
const md = await leer('../site/fotos/CREDITOS.md');
const creditos = leerCreditos(md);

test('cada foto de site/fotos tiene su fila en CREDITOS.md, y cada fila su foto', async () => {
  const fotos = (await readdir(new URL('../site/fotos/', import.meta.url))).filter(f => /\.(jpe?g|png|webp)$/i.test(f));
  assert.deepEqual(creditos.map(c => c.archivo).sort(), fotos.sort());
});
test('cada foto que usa el sitio tiene crédito', () => {
  for (const [, f] of sitio.matchAll(/fotos\/([\w.-]+\.(?:jpe?g|png|webp))/gi)) assert.ok(creditos.some(c => c.archivo === f), `${f} no está en CREDITOS.md`);
});
test('el pie no escribe autores a mano: se arma al publicar', () => {
  const pie = sitio.match(/<span class="creditos">([\s\S]*?)<\/span>/)[1];
  for (const c of creditos) assert.equal(pie.includes(c.autor), false, `el pie de index.html escribe a mano "${c.autor}"`);
});
test('el pie publicado nombra a cada autor, y la licencia de las de Wikimedia', () => {
  const pagina = conCreditos(sitio, md), pie = pagina.match(/<span class="creditos">([\s\S]*?)<\/span>/)[1];
  for (const c of creditos) assert.ok(pie.includes(c.autor), `falta ${c.autor}`);
  for (const c of creditos.filter(c => /Wikimedia/.test(c.origen))) assert.ok(c.licencia && pie.includes(`${c.autor} (`) && pie.includes(c.licencia), `falta la licencia de ${c.autor}`);
  assert.match(pieDeFotos(creditos), /^Fotos: /);
});
test('los pies de foto del sitio nombran al mismo autor que CREDITOS.md', () => {
  for (const [, f, autor] of sitio.matchAll(/<img src="fotos\/([^"]+)"[^>]*>\s*<figcaption>[^<]*Foto: ([^<]+)<\/figcaption>/g))
    assert.equal(autor.trim(), creditos.find(c => c.archivo === f)?.autor, `pie de ${f}`);
});
test('actualizar.mjs pone los créditos en la página que publica', async () => {
  assert.match(await leer('./actualizar.mjs'), /conCreditos\(conVersion\(conVersion\(await readFile\('site\/index\.html'/);
});
