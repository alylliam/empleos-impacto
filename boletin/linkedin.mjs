// "Recién publicadas": el post diario de LinkedIn (pedido de Lily, 21/12/2026). Lily solo lo copia y lo sube.
// Lo arranca actualizar.yml al terminar de publicar (y linkedin.yml a las 12:30 de Chile, por si acaso).
// Se arma una vez al día, de lunes a viernes, después de la publicación del Radar de la mañana (desde las 10:00 de Chile).
// Desde el 1/1/2027 es para el DÍA HÁBIL SIGUIENTE (Lily, 29/12/2026: ella lo programa el día anterior): la fecha del texto,
// de la imagen y del archivo es la del día en que sale, y no entra ninguna que cierre ese día o antes. El viernes arma el del lunes.
//   1. Elige con boletin/calce.mjs (recienPublicadas): abiertas que la organización publicó hace 2 días o menos (sin fecha
//      de publicación: la Nueva del sitio), hasta el tope del diario. Primero las organizaciones con menos vacantes abiertas
//      en el sitio y máximo una por organización (Lily, 21/12/2026: las famosas salen en muchos lugares).
//   2. Saca ONU y BID (la lista vive solo en la skill post-vacante-linkedin) y las que ya se propusieron otro día.
//   3. Abre cada link en el momento (radar/calidad.py: mirar_pagina) y deja fuera las que no abren o dicen cerrada.
//   4. Arma el texto con generar.py --formato recien y lo deja en recien/AA-MM-DD.txt de la rama boletin-estado.
//      Con las mismas vacantes dibuja la imagen (Lily, 22/12/2026) y la deja en recien/AA-MM-DD.png. Si la imagen falla,
//      el texto sale igual, lo dice al final y la corrida termina en error para que llegue el aviso.
//      La Mac copia los dos a Drive (scripts/recien-a-drive.sh): LinkedIn/AA-MM-DD/recien-publicadas/recien-publicadas.txt y .png.
//   En recien/AA-MM-DD, AA-MM-DD es el día en que sale el post.
//   MODO=auto   → lo normal. MODO=prueba → arma el texto igual, aunque ya haya salido hoy, y no marca nada como propuesto.
import { spawnSync } from 'node:child_process';
import { existsSync, readFileSync, writeFileSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { enChile, recienPublicadas, restar, siguienteHabil } from './calce.mjs';
import { TOPES, leerActualizado } from './correo.mjs';
import { conGithub, guardarArchivo, leerArchivo, shaDe } from './estado.mjs';

const RAIZ = join(dirname(fileURLToPath(import.meta.url)), '..');
const SKILL = join(RAIZ, 'claude', 'skills', 'post-vacante-linkedin');
const ARCHIVO = 'estado-linkedin.json';

// Para qué día es el post que se arma hoy. El 30 y el 31/12/2026 siguen siendo para el mismo día: así no queda ninguno sin post.
export const saleEl = hoy => hoy < '2027-01-01' ? hoy : siguienteHabil(hoy);
// true si la vacante ya no serviría el día que sale el post (cierra ese día o antes). cierre: "AAAA-MM-DD…" o vacío.
export const cierraAntes = (cierre, hoy, sale) => sale > hoy && /^\d{4}-\d{2}-\d{2}/.test(cierre || '') && cierre.slice(0, 10) <= sale;
const enPalabras = f => new Intl.DateTimeFormat('es', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'UTC' }).format(new Date(f + 'T12:00:00Z')).replace(',', '');

// Lee la lista "Nunca ONU ni BID" de la skill (la única copia) y devuelve una función: true si la vacante no va.
export function nuncaOnuNiBid(textoSkill) {
  const sec = /## Nunca ONU ni BID \(única lista\)([\s\S]*?)(\n## |$)/.exec(textoSkill)?.[1];
  if (!sec) throw new Error('La skill post-vacante-linkedin no tiene la sección "Nunca ONU ni BID (única lista)"');
  const lineaTipos = sec.split('\n').find(l => l.includes('Tipo de organización')) || '';
  const tipos = [...lineaTipos.matchAll(/"([^"]+)"/g)].map(m => m[1]);
  const nombres = (/digan:\s*([^\n]+?)\.?\s*$/m.exec(sec)?.[1] || '').split(/,\s*|\s+o\s+/).map(s => s.trim()).filter(Boolean);
  if (!tipos.length || !nombres.length) throw new Error('No pude leer la lista "Nunca ONU ni BID" de la skill');
  const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const re = new RegExp(`(^|[^\\p{L}])(${nombres.map(esc).join('|')})(?=$|[^\\p{L}])`, 'u');
  return v => tipos.includes(v.to) || re.test(v.o || '');
}

// Lo que dice la página de cada link, con la misma revisión que usa el Radar.
function mirar(urls) {
  const py = 'import sys, json\nfrom concurrent.futures import ThreadPoolExecutor\nfrom calidad import mirar_pagina\n'
    + 'r = list(ThreadPoolExecutor(8).map(mirar_pagina, sys.argv[1:]))\n'
    + 'print(json.dumps([{k: str(x[k]) if x[k] is not None else None for k in ("http", "cierre_en_pagina", "dice_cerrada")} for x in r]))';
  const r = spawnSync('python3', ['-c', py, ...urls], { cwd: join(RAIZ, 'radar'), encoding: 'utf8', timeout: 300000 });
  if (r.status !== 0) throw new Error('No pude revisar los links: ' + (r.stderr || '').slice(-300));
  return JSON.parse(r.stdout.trim().split('\n').at(-1));
}

// Por qué un link no sirve hoy, o null si está bien. 'muerto' = la vacante ya no está (404/410, dice cerrada o cerró):
// Lily la revisa. Otro código (0, 403, 429, 5xx) es el sitio que no deja entrar a GitHub: no va hoy, pero no es error.
export const muerto = (m, hoy) => ['404', '410'].includes(m.http) || (m.http === '200' && !!problema(m, hoy));
export function problema(m, hoy) {
  if (m.http !== '200') return m.http === '0' ? 'no abre' : `responde ${m.http}`;
  if (m.dice_cerrada) return `la página dice "${m.dice_cerrada}"`;
  if (m.cierre_en_pagina && /^\d{4}-\d{2}-\d{2}/.test(m.cierre_en_pagina) && m.cierre_en_pagina.slice(0, 10) < hoy) return `la página dice que cerró el ${m.cierre_en_pagina.slice(0, 10)}`;
  return null;
}

const comoEntrada = v => ({ titulo: v.t, organizacion: v.o, pais: v.p || [], region: v.r, modalidad: v.m, vertical: v.v || [], idiomas: v.i || [], cierre: v.dl || null, link: v.u });

async function main() {
  const { GITHUB_TOKEN, GITHUB_REPOSITORY: REPO, MODO = 'auto' } = process.env;
  for (const [k, v] of Object.entries({ GITHUB_TOKEN, REPO })) if (!v) { console.error('Falta', k); process.exit(1); }
  const salir = (txt, error) => { console.log(txt); process.exit(error ? 1 : 0); };
  const prueba = MODO === 'prueba';
  const { dia: hoy, hora } = enChile();
  const sale = saleEl(hoy);
  const semana = new Date(hoy + 'T12:00:00Z').getUTCDay();
  if (!prueba && (semana === 0 || semana === 6)) salir('Fin de semana: no hay post.');

  const datos = await (await fetch('https://empleosconimpacto.com/vacantes.json?t=' + Date.now())).json();
  if (!Array.isArray(datos.vacantes) || datos.vacantes.length < 20) salir('El sitio tiene muy pocas vacantes: no se arma el post.', true);
  const pub = leerActualizado(datos.actualizado);
  if (!prueba && (!pub || pub.dia !== hoy || pub.hora < 10)) salir('El Radar de la mañana todavía no publica el sitio.');

  const gh = conGithub(GITHUB_TOKEN, REPO, 'linkedin');
  const guardado = await leerArchivo(gh, ARCHIVO);
  const estado = guardado?.datos || { ultimo: '', propuestas: {} };
  if (!prueba && estado.ultimo === hoy) salir('El post de hoy ya se armó.');
  if (!prueba && hora >= 19) salir('Fuera del horario: el post de hoy no salió.', true);

  const onu = nuncaOnuNiBid(readFileSync(join(SKILL, 'SKILL.md'), 'utf8'));
  const candidatas = recienPublicadas(datos.vacantes, hoy, v => onu(v) || !!estado.propuestas[v.u] || cierraAntes(v.dl, hoy, sale));
  const tope = TOPES.diaria.nuevas, elegidas = [], fuera = [], sinMirar = [];
  for (let i = 0; i < candidatas.length && elegidas.length < tope; i += tope * 2) {
    const tanda = candidatas.slice(i, i + tope * 2);
    mirar(tanda.map(v => v.u)).forEach((m, k) => {
      const p = problema(m, hoy);
      if (p) (muerto(m, hoy) ? fuera : sinMirar).push(`${tanda[k].t} - ${tanda[k].o}: ${p}. ${tanda[k].u}`);
      else if (cierraAntes(m.cierre_en_pagina, hoy, sale)) return;
      else if (elegidas.length < tope && !elegidas.some(e => e.o === tanda[k].o)) elegidas.push(tanda[k]);
    });
  }

  let cuerpo, imagen = null;
  if (!elegidas.length) {
    cuerpo = `Hoy no hay vacantes recién publicadas que pasen la revisión (sin ONU ni BID, publicadas hace 2 días o menos y con el link abierto).`;
  } else {
    const dir = mkdtempSync(join(tmpdir(), 'recien-')), entrada = join(dir, 'entrada.json'), png = join(dir, 'recien.png');
    writeFileSync(entrada, JSON.stringify(elegidas.map(comoEntrada)));
    const r = spawnSync('python3', [join(SKILL, 'generar.py'), entrada, '--formato', 'recien', '--fecha', sale], { encoding: 'utf8' });
    if (r.status !== 0) salir('generar.py falló: ' + r.stderr, true);
    const d = spawnSync('python3', [join(SKILL, 'generar.py'), entrada, '--formato', 'recien', '--fecha', sale, '--imagen', png], { encoding: 'utf8', timeout: 180000 });
    if (d.status === 0 && existsSync(png)) imagen = readFileSync(png);
    else console.error('La imagen no salió: ' + (d.stderr || d.error || ''));
    cuerpo = `Es para el ${enPalabras(sale)}: copia desde la línea "Recién publicadas" hasta los hashtags y ${sale > hoy ? 'prográmalo para la mañana de ese día' : 'súbelo a LinkedIn'}.\n\n` + r.stdout.trim()
      + '\n\n---\nPara que las revises (no va en el post), el aviso de cada una:\n' + elegidas.map(v => `- ${v.t} - ${v.o}: ${v.u}`).join('\n');
  }
  if (fuera.length) cuerpo += '\n\n---\nQuedaron fuera porque el link ya no sirve (revísalas en Notion):\n' + fuera.map(x => '- ' + x).join('\n');
  if (sinMirar.length) cuerpo += '\n\n---\nQuedaron fuera porque su sitio no dejó revisarlas hoy (no es un error, no hay que hacer nada):\n' + sinMirar.map(x => '- ' + x).join('\n');
  const sinImagen = elegidas.length > 0 && !imagen;
  if (sinImagen) cuerpo += '\n\n---\nLa imagen de hoy no salió. El texto sí sirve; pídele a Claude la imagen.';
  // La imagen va primero: cuando la Mac encuentra el texto, la imagen ya está.
  const archivo = `recien/${sale.slice(2)}.txt`, archivoPng = `recien/${sale.slice(2)}.png`;
  if (imagen) await guardarArchivo(gh, archivoPng, imagen, await shaDe(gh, archivoPng), 'Recién publicadas (imagen) ' + sale);
  await guardarArchivo(gh, archivo, cuerpo + '\n', await shaDe(gh, archivo), 'Recién publicadas ' + sale);
  console.log(cuerpo);
  if (prueba) salir(`Prueba: texto ${imagen ? 'e imagen guardados' : 'guardado (sin imagen)'} en ${archivo}, no se marcó nada como propuesto.`, sinImagen);

  estado.ultimo = hoy;
  for (const v of elegidas) estado.propuestas[v.u] = hoy;
  const viejo = restar(hoy, 30);
  for (const u in estado.propuestas) if (estado.propuestas[u] < viejo) delete estado.propuestas[u];
  await guardarArchivo(gh, ARCHIVO, estado, guardado?.sha, 'Recién publicadas ' + hoy);
  salir(`Texto ${imagen ? 'e imagen guardados' : 'guardado (sin imagen)'} en ${archivo} con ${elegidas.length} vacantes.`, sinImagen);
}

if (import.meta.url === pathToFileURL(process.argv[1] || '').href) await main();
