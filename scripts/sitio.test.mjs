// El cuadro de suscripción del sitio no debe tener su propia copia de las reglas del boletín.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { PAISES, TEMAS } from '../suscripcion/opciones.js';
import { ARCHIVOS, FUENTES } from '../boletin/marca.mjs';
import { access } from 'node:fs/promises';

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
test('los nombres de los temas viven solo en opciones.js; el sitio guarda color y foto de cada uno', () => {
  assert.match(sitio, /const TEMAS = \(reglas\?\.TEMAS \|\| \[\]\)\.map\(/);
  const estilo = [...sitio.match(/const ESTILO_TEMA = \{([\s\S]*?)\n  \};/)[1].matchAll(/'([^']+)': \{ color: '#[0-9A-Fa-f]{6}', foto: 'fotos\/[^']+' \}/g)].map(m => m[1]);
  assert.deepEqual([...estilo].sort(), [...TEMAS].sort(), 'cada tema de opciones.js necesita su color y su foto en ESTILO_TEMA, y nada más');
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

test('letras de la marca: guardadas en nuestro sitio, una sola regla, nada pide letras a Google', async () => {
  for (const [, , , a] of ARCHIVOS) await access(new URL(`../site/fuentes/${a}.woff2`, import.meta.url));
  for (const l of ['OFL-ibm-plex-serif.txt', 'OFL-familjen-grotesk.txt']) await access(new URL(`../site/fuentes/${l}`, import.meta.url));
  assert.ok(FUENTES.includes('https://empleosconimpacto.com/fuentes/plex-serif-600.woff2'));
  assert.ok(actualizar.includes("cp('site/fuentes', 'dist/fuentes'") && actualizar.includes('FUENTES'), 'actualizar.mjs no publica las letras');
  const archivos = ['../site/index.html', '../site/privacidad.html', '../boletin/correo.mjs', '../boletin/revision.mjs', '../boletin/enviar.mjs', '../suscripcion/index.js', '../suscripcion/pagina.js'];
  for (const r of archivos) {
    const t = await leer(r);
    assert.equal(/fonts\.(googleapis|gstatic)\.com/.test(t), false, `${r} pide letras a Google`);
    // Las letras y sus respaldos se escriben solo en boletin/marca.mjs (y en las variables --serif/--grot del sitio).
    if (r.includes('../boletin/') || r.includes('../suscripcion/')) assert.equal(/Georgia|Helvetica|IBM Plex|Familjen/.test(t), false, `${r} tiene su propia letra`);
  }
  for (const r of ['../site/index.html', '../site/privacidad.html']) assert.ok((await leer(r)).includes('href="/fuentes/fuentes.css"'), `${r} no carga /fuentes/fuentes.css`);
  assert.ok((await leer('../suscripcion/pagina.js')).includes('font-src https://empleosconimpacto.com'), 'la página de la suscripción no puede cargar las letras');
});
