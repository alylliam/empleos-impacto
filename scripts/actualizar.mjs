// Actualiza el Estado de las vacantes en Notion y genera la web.
// Uso: NOTION_TOKEN=... MODO=simulacion node scripts/actualizar.mjs
//   MODO=simulacion (por defecto): solo informa qué cambiaría; no escribe en Notion.
//   MODO=aplicar: escribe los cambios de Estado en Notion.
// Siempre genera dist/ (la web) con las vacantes publicables.

import { copyFile, cp, mkdir, readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { armarCatalogo, elegirCatalogo, nombrePublico, onuSinFicha } from './catalogo.mjs';
import { linkValido, revisar, vigentes } from './freno.mjs';
import { FUENTES } from '../boletin/marca.mjs'; // letras de la marca: las mismas reglas que los correos
import { estadoEl } from '../boletin/calce.mjs'; // plazos de las vacantes: los mismos del sitio y del boletín
import { FUERA_DE_LATAM, PAISES, TEMAS } from '../suscripcion/opciones.js';
import { conCreditos } from './creditos.mjs'; // créditos de fotos: la única lista es site/fotos/CREDITOS.md

const DB_ID = 'f3819c15afe2437e9245d2cd28e8b622';
const FICHA_ID = 'e8f09b5197e04ebfb5e2b3e21c0eac96'; // Sitios Web - Auditoría de APIs (catálogo de organizaciones)
const TOKEN = process.env.NOTION_TOKEN;
const MODO = (process.env.MODO || 'simulacion').toLowerCase();
const ZONA = 'America/Santiago'; // hora de Chile: una vacante sigue abierta hasta el fin del día de cierre en Chile
const MANUALES = new Set(['Por revisar', 'Descartar']); // el script nunca toca estos

if (!TOKEN) { console.error('Falta NOTION_TOKEN.'); process.exit(1); }

const hoy = new Intl.DateTimeFormat('en-CA', { timeZone: ZONA }).format(new Date()); // AAAA-MM-DD en Chile
const sleep = ms => new Promise(r => setTimeout(r, ms));

async function notion(path, body, method = 'POST') {
  for (let intento = 0; intento < 5; intento++) {
    const res = await fetch(`https://api.notion.com/v1/${path}`, {
      method,
      headers: { Authorization: `Bearer ${TOKEN}`, 'Notion-Version': '2022-06-28', 'Content-Type': 'application/json' },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (res.status === 429 || res.status >= 500) { await sleep(1000 * (intento + 1)); continue; }
    if (!res.ok) throw new Error(`Notion ${res.status}: ${await res.text()}`);
    return res.json();
  }
  throw new Error('Notion no respondió después de 5 intentos.');
}

const txt = p => (p?.title || p?.rich_text || []).map(t => t.plain_text).join('').trim();
const sel = p => p?.select?.name || null;
const multi = p => (p?.multi_select || []).map(o => o.name);
const fecha = p => p?.date?.start?.slice(0, 10) || null;

// Freno de seguridad: detiene todo antes de escribir en Notion o publicar, y deja el motivo para el aviso.
const SITIO_URL = 'https://empleosconimpacto.com';
async function publicadasVigentes() {
  try {
    const r = await fetch(`${SITIO_URL}/vacantes.json`, { signal: AbortSignal.timeout(20000) });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return vigentes((await r.json()).vacantes, hoy).length;
  } catch (e) { console.warn(`Aviso: no pude leer lo publicado (${e.message}); el freno no compara con la versión anterior.`); return null; }
}

async function leerBase(id) {
  const filas = [];
  let cursor;
  do {
    const r = await notion(`databases/${id}/query`, { page_size: 100, ...(cursor && { start_cursor: cursor }) });
    filas.push(...r.results);
    cursor = r.has_more ? r.next_cursor : undefined;
  } while (cursor);
  return filas;
}

// Catálogo de organizaciones. Si algo falla, se usa el último publicado: nunca detiene la publicación.
async function leerCatalogo() {
  let nuevo = null, anterior = null;
  try {
    nuevo = armarCatalogo((await leerBase(FICHA_ID)).map(({ properties: P }) => ({
      fuente: txt(P['Fuente']), publico: txt(P['Nombre público']), otros: txt(P['Otros nombres']),
      estado: sel(P['Estado']), tipo: sel(P['Tipo de organización']),
    })));
    nuevo.avisos.forEach(a => console.warn(`Aviso del catálogo: ${a}`));
    delete nuevo.avisos;
  } catch (e) { console.warn(`Aviso: no pude leer el catálogo de Notion (${e.message}).`); }
  try {
    const r = await fetch(`${SITIO_URL}/catalogo.json`, { signal: AbortSignal.timeout(20000) });
    if (r.ok) anterior = await r.json();
  } catch (e) { console.warn(`Aviso: no pude leer el catálogo publicado (${e.message}).`); }
  const cat = elegirCatalogo(nuevo, anterior);
  console.log(cat ? `Catálogo: ${cat.total} organizaciones revisadas${cat === nuevo ? '' : ' (se usó el último publicado)'}.` : 'Catálogo: no disponible; el sitio se publica sin esa cifra.');
  return cat;
}

// 1. Leer todas las vacantes
const filas = await leerBase(DB_ID);

// Los temas de Notion (campo Vertical) tienen que llamarse igual que en suscripcion/opciones.js, la lista del sitio y del boletín.
// Notion no puede leer GitHub, así que es la única copia: si no calzan, se avisa (no frena la publicación).
try {
  const enNotion = ((await notion(`databases/${DB_ID}`, null, 'GET')).properties?.['Vertical']?.multi_select?.options || []).map(o => o.name);
  const faltan = TEMAS.filter(t => !enNotion.includes(t)), sobran = enNotion.filter(t => !TEMAS.includes(t));
  if (faltan.length || sobran.length) console.warn(`Aviso de temas: Notion (Vertical) y suscripcion/opciones.js no calzan.${sobran.length ? ` Solo en Notion: ${sobran.join(', ')}.` : ''}${faltan.length ? ` Solo en opciones.js: ${faltan.join(', ')}.` : ''} Iguálalos para que los suscriptores reciban sus temas.`);
} catch (e) { console.warn(`Aviso: no pude revisar los temas de Notion (${e.message}).`); }
console.log(`Leídas ${filas.length} vacantes. Hoy (Chile): ${hoy}. Modo: ${MODO}.`);

// País: solo países reales. Una remota sin país va vacía (la Región dice desde dónde se postula).
// Cualquier otro valor ("Remoto", "Otro") se saca y se avisa, para corregirlo en Notion.
const PAISES_OK = new Set([...PAISES, ...FUERA_DE_LATAM]);
const soloPaises = (l, vacante) => l.filter(x => PAISES_OK.has(x) || void console.warn(`Aviso: "${vacante}" tiene País "${x}", que no es un país de la lista: no se publica ese valor.`));

// 2. Calcular estados
const cambios = [];
const publicables = [];
for (const pg of filas) {
  const P = pg.properties;
  const actual = sel(P['Estado']);
  if (MANUALES.has(actual)) continue;
  const fd = fecha(P['Fecha detectada']);
  const dl = fecha(P['Deadline']);
  let nuevo = estadoEl(fd, dl, hoy);
  if (actual === 'Cerrada') nuevo = 'Cerrada'; // una vacante cerrada no se reabre sola
  if (nuevo !== actual) cambios.push({ id: pg.id, vacante: txt(P['Vacante']), de: actual || '(vacío)', a: nuevo });
  if (nuevo !== 'Cerrada') {
    if (!sel(P['Región'])) console.warn(`Aviso: "${txt(P['Vacante'])}" no tiene Región: no le llegará a quien filtra por lugar. Complétala en Notion.`);
    publicables.push({
      t: txt(P['Vacante']), o: txt(P['Empresa/Organización']), to: sel(P['Tipo de organización']),
      u: P['Fuente']?.url || null, fd, dl, fp: fecha(P['Fecha de publicación']), // fp: para "Recién publicadas" de LinkedIn
      p: soloPaises(multi(P['País']), txt(P['Vacante'])), r: sel(P['Región']), m: (sel(P['Modalidad']) || '').startsWith('Remoto') ? 'Remoto' : sel(P['Modalidad']), // las opciones viejas "Remoto – …" valen como Remoto
      v: multi(P['Vertical']), i: multi(P['Idioma']), s: txt(P['Salario']) || null,
    });
  }
}

// 2b. Dejar fuera las que no tienen título, organización o un link que funcione
const sinLink = publicables.filter(j => !j.t || !j.o || !linkValido(j.u));
sinLink.forEach(j => console.warn(`Aviso: no se publica "${j.t || '(sin título)'}" de ${j.o || '(sin organización)'}: le falta título, organización o link.`));
const vistos = new Set();
const unicas = publicables.filter(j => !sinLink.includes(j)).filter(j => { if (vistos.has(j.u)) return false; vistos.add(j.u); return true; });

// 2c. Freno de seguridad
const freno = revisar({ leidas: filas.length, publicar: unicas.length, antes: await publicadasVigentes() });
if (freno) {
  if (process.env.FORZAR === 'true') console.warn(`Freno de seguridad omitido a pedido: ${freno}`);
  else { await writeFile('freno.txt', freno); console.error(`FRENO: ${freno}`); process.exit(1); }
}

// 3. Informe y escritura
const resumen = {};
cambios.forEach(c => { const k = `${c.de} → ${c.a}`; resumen[k] = (resumen[k] || 0) + 1; });
console.log(`\n${cambios.length} cambios de Estado ${MODO === 'aplicar' ? 'a aplicar' : '(simulación, no se escribe nada)'}:`);
Object.entries(resumen).sort((a, b) => b[1] - a[1]).forEach(([k, n]) => console.log(`  ${String(n).padStart(4)}  ${k}`));
cambios.slice(0, 40).forEach(c => console.log(`  · ${c.vacante.slice(0, 70)} — ${c.de} → ${c.a}`));
if (cambios.length > 40) console.log(`  … y ${cambios.length - 40} más`);

if (MODO === 'aplicar') {
  let ok = 0;
  for (const c of cambios) {
    await notion(`pages/${c.id}`, { properties: { Estado: { select: { name: c.a } } } }, 'PATCH');
    ok++; await sleep(350); // límite de Notion: ~3 solicitudes por segundo
  }
  console.log(`Aplicados ${ok} cambios en Notion.`);
}

// 4. Generar la web
const ahora = new Intl.DateTimeFormat('es-CL', { timeZone: 'America/Santiago', dateStyle: 'medium', timeStyle: 'short' }).format(new Date());
await mkdir('dist', { recursive: true });
const catalogo = await leerCatalogo();
unicas.forEach(j => { j.o = nombrePublico(catalogo, j.o); });
const sinFicha = onuSinFicha(catalogo, unicas);
sinFicha.forEach(o => console.warn(`Aviso: "${o}" es de la ONU y no calza con ninguna fila de la ficha técnica: súmalo a "Otros nombres".`));
await writeFile('dist/sin-ficha.json', JSON.stringify({ onu: sinFicha })); // lo lee el resumen de los viernes
const enLista = new Set(unicas.map(j => j.o));
const organizaciones = catalogo && {
  total: catalogo.total, tipos: catalogo.tipos,
  otros: Object.fromEntries(Object.entries(catalogo.otros).filter(([o, l]) => l.length && enLista.has(o))), // para el buscador
};
if (catalogo) await writeFile('dist/catalogo.json', JSON.stringify(catalogo));
await writeFile('dist/vacantes.json', JSON.stringify({ actualizado: `${ahora} (hora de Chile)`, ...(organizaciones && { organizaciones }), vacantes: unicas }));
// Íconos e imagen para compartir (carpeta marca/)
const SITIO = 'https://empleosconimpacto.com';
const TITULO = 'Empleos con Impacto LATAM · Trabajo con propósito';
const DESCRIPCION = 'Encuentra trabajo en ONG, organismos internacionales, fundaciones y empresas de impacto que contratan en Latinoamérica y el Caribe.';
for (const f of ['favicon.svg', 'apple-touch-icon.png', 'imagen-redes.png']) {
  try { await copyFile(`marca/${f}`, `dist/${f}`); }
  catch (e) { console.warn(`Aviso: no encontré marca/${f}; la web se publica sin ese archivo.`); }
}
// Fotos del sitio (carpeta site/fotos/)
try { await cp('site/fotos', 'dist/fotos', { recursive: true }); }
catch (e) { console.warn('Aviso: no encontré site/fotos; la web se publica sin fotos.'); }
// Letras de la marca (carpeta site/fuentes/): guardadas en nuestro sitio, no en Google. fuentes.css sale de boletin/marca.mjs.
await cp('site/fuentes', 'dist/fuentes', { recursive: true });
await writeFile('dist/fuentes/fuentes.css', FUENTES + '\n');
// Reglas del cuadro de suscripción: el sitio usa los mismos archivos que el boletín, no una copia.
await mkdir('dist/suscripcion', { recursive: true }); await mkdir('dist/boletin', { recursive: true });
// Cada publicación les pone su versión (?v=…): así el navegador nunca mezcla una página nueva con reglas viejas
// guardadas en caché (el sitio quedaba en blanco hasta 10 minutos después de publicar).
const opciones = await readFile('suscripcion/opciones.js', 'utf8'), calce = await readFile('boletin/calce.mjs', 'utf8');
const version = createHash('sha1').update(opciones).update(calce).digest('hex').slice(0, 10);
const conVersion = (texto, ruta) => { if (!texto.includes(`'${ruta}'`)) throw new Error(`No encontré ${ruta} para ponerle versión.`); return texto.replace(`'${ruta}'`, `'${ruta}?v=${version}'`); };
await writeFile('dist/suscripcion/opciones.js', opciones);
await writeFile('dist/boletin/calce.js', conVersion(calce, '../suscripcion/opciones.js'));
const pagina = conCreditos(conVersion(conVersion(await readFile('site/index.html', 'utf8'), './suscripcion/opciones.js'), './boletin/calce.js'), await readFile('site/fotos/CREDITOS.md', 'utf8'));
// Política de privacidad (página aparte, ya trae su propio <head>)
await copyFile('site/privacidad.html', 'dist/privacidad.html');
const cabecera = [
  '<meta charset="utf-8">',
  '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
  `<title>${TITULO}</title>`,
  `<meta name="description" content="${DESCRIPCION}">`,
  `<link rel="canonical" href="${SITIO}/">`,
  '<link rel="icon" href="favicon.svg" type="image/svg+xml">',
  '<link rel="apple-touch-icon" href="apple-touch-icon.png">',
  '<meta name="theme-color" content="#0E6655">',
  '<meta property="og:type" content="website">',
  '<meta property="og:site_name" content="Empleos con Impacto LATAM">',
  `<meta property="og:title" content="${TITULO}">`,
  `<meta property="og:description" content="${DESCRIPCION}">`,
  `<meta property="og:url" content="${SITIO}/">`,
  `<meta property="og:image" content="${SITIO}/imagen-redes.png">`,
  '<meta property="og:image:width" content="1200">',
  '<meta property="og:image:height" content="630">',
  '<meta name="twitter:card" content="summary_large_image">',
].join('\n');
await writeFile('dist/index.html', `<!doctype html>\n<html lang="es">\n<head>\n${cabecera}\n</head>\n<body>\n${pagina}\n</body>\n</html>\n`);
console.log(`\nWeb generada en dist/ con ${unicas.length} vacantes publicables.`);
