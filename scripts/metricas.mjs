import { brevo, idsListas } from '../suscripcion/brevo.js';

// Métricas semanales de empleosconimpacto.com → Notion ("Métricas semanales").
// Corre los lunes (GitHub Actions). Mira la semana anterior, de lunes a domingo, hora de Chile.
// Lee: visitas de Cloudflare Web Analytics, clics en vacantes del Worker empleos-clics y el boletín en Brevo
// (suscriptores, nuevos, tasa de clic en correos, bajas, quejas de spam, perfil: temas y lugares elegidos, la alerta de quejas y rebotes, e inactivos de 90 días).
// Si la fila de esa semana ya existe, no hace nada (así puede correr dos veces sin duplicar).
// Uso manual: node scripts/metricas.mjs [AAAA-MM-DD del lunes] [--simular]

const CF_TOKEN = process.env.CLOUDFLARE_API_TOKEN;
const NOTION_TOKEN = process.env.NOTION_TOKEN;
const CUENTA = 'e97560b832e3c28fc32926b4469e1a13';
const SITIO = 'empleosconimpacto.com';
const DB = '42d576618de08170a5e0f565b6f1b1c2';
const BREVO_KEY = process.env.BREVO_API_KEY;
const SIMULAR = process.argv.includes('--simular');

const dia = d => d.toISOString().slice(0, 10);
const sumar = (s, n) => { const d = new Date(s + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return dia(d); };
const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
const corta = s => { const [, m, d] = s.split('-'); return `${+d} ${MESES[m - 1]}`; };
const PAISES = new Intl.DisplayNames(['es'], { type: 'region' });
const pais = c => { try { return c && c.length === 2 ? PAISES.of(c) : (c || '¿?'); } catch { return c; } };

// Lunes de la semana anterior, en hora de Chile.
function lunesAnterior() {
  const hoy = new Date(new Date().toLocaleString('en-US', { timeZone: 'America/Santiago' }));
  const s = dia(new Date(Date.UTC(hoy.getFullYear(), hoy.getMonth(), hoy.getDate())));
  const dow = (new Date(s + 'T12:00:00Z').getUTCDay() + 6) % 7; // 0 = lunes
  return sumar(s, -dow - 7);
}

async function graphql(query, variables) {
  const r = await fetch('https://api.cloudflare.com/client/v4/graphql', {
    method: 'POST', headers: { Authorization: `Bearer ${CF_TOKEN}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, variables }),
  });
  const j = await r.json();
  if (j.errors?.length) throw new Error('Cloudflare GraphQL: ' + JSON.stringify(j.errors));
  return j.data.viewer.accounts[0];
}

async function sql(q) {
  const r = await fetch(`https://api.cloudflare.com/client/v4/accounts/${CUENTA}/analytics_engine/sql`, {
    method: 'POST', headers: { Authorization: `Bearer ${CF_TOKEN}` }, body: q,
  });
  const t = await r.text();
  if (!r.ok) {
    if (/unable to find table|does not exist/i.test(t)) return []; // aún no hay clics guardados
    throw new Error('Analytics Engine: ' + t);
  }
  return JSON.parse(t).data;
}

async function notion(ruta, cuerpo, metodo = 'POST') {
  const r = await fetch(`https://api.notion.com/v1/${ruta}`, {
    method: metodo,
    headers: { Authorization: `Bearer ${NOTION_TOKEN}`, 'Notion-Version': '2022-06-28', 'Content-Type': 'application/json' },
    body: JSON.stringify(cuerpo),
  });
  const j = await r.json();
  if (!r.ok) throw new Error('Notion: ' + JSON.stringify(j));
  return j;
}

// Visitas (sin robots) entre dos fechas UTC [desde, hasta).
async function visitas(desde, hasta) {
  const f = { requestHost: SITIO, bot: 0, datetime_geq: desde, datetime_lt: hasta };
  const q = `query($c:String!,$f:AccountRumPageloadEventsAdaptiveGroupsFilter_InputObject){viewer{accounts(filter:{accountTag:$c}){
    total: rumPageloadEventsAdaptiveGroups(limit:1, filter:$f){count sum{visits}}
    paises: rumPageloadEventsAdaptiveGroups(limit:5, filter:$f, orderBy:[sum_visits_DESC]){sum{visits} dimensions{countryName}}
    fuentes: rumPageloadEventsAdaptiveGroups(limit:6, filter:$f, orderBy:[sum_visits_DESC]){sum{visits} dimensions{refererHost}}
  }}}`;
  const a = await graphql(q, { c: CUENTA, f });
  const t = a.total[0] || { count: 0, sum: { visits: 0 } };
  const fuente = h => !h ? 'Directo' : /linkedin|lnkd/.test(h) ? 'LinkedIn' : /google/.test(h) ? 'Google' : h.replace(/^www\./, '');
  const fuentes = new Map();
  for (const x of a.fuentes) {
    const h = x.dimensions.refererHost || '';
    if (h.endsWith(SITIO)) continue; // navegación dentro del mismo sitio
    const k = fuente(h); fuentes.set(k, (fuentes.get(k) || 0) + x.sum.visits);
  }
  return {
    visitas: t.sum.visits, paginas: t.count,
    paises: a.paises.map(x => `${pais(x.dimensions.countryName)} ${x.sum.visits}`).join(', '),
    fuentes: [...fuentes].sort((a, b) => b[1] - a[1]).slice(0, 5).map(([k, n]) => `${k} ${n}`).join(', '),
  };
}

async function clics(desde, hasta) {
  const donde = `FROM clics_postular WHERE timestamp >= toDateTime('${desde.replace('T', ' ').slice(0, 19)}') AND timestamp < toDateTime('${hasta.replace('T', ' ').slice(0, 19)}') AND blob2 != 'PRUEBA'`;
  const [total] = await sql(`SELECT SUM(_sample_interval) AS n ${donde} FORMAT JSON`);
  const vac = await sql(`SELECT blob1 AS t, blob2 AS o, SUM(_sample_interval) AS n ${donde} GROUP BY t, o ORDER BY n DESC LIMIT 5 FORMAT JSON`);
  const pai = await sql(`SELECT blob4 AS p, SUM(_sample_interval) AS n ${donde} GROUP BY p ORDER BY n DESC LIMIT 5 FORMAT JSON`);
  return {
    total: Number(total?.n || 0),
    vacantes: vac.map((x, i) => `${i + 1}. ${x.t} (${x.o}) - ${x.n}`).join('\n'),
    paises: pai.map(x => `${pais(x.p)} ${x.n}`).join(', '),
  };
}

// Boletín (Brevo): solo lee, nunca cambia nada en Brevo. Los registros de GitHub son públicos: aquí solo salen números, nunca correos.
// Cuenta a todas las personas confirmadas, también los correos de prueba de Lily (decisión del 19/12: son 3 y ella lo sabe).
const ENVIOS = ['boletin-diaria', 'boletin-semanal', 'bienvenida']; // correos con vacantes; fuera muestras, pruebas y confirmación
const separa = s => (s ? String(s).split('|').filter(Boolean) : []);
function reparto(personas, elegir, todo) {
  const n = new Map();
  for (const p of personas) for (const x of (elegir(p).length ? elegir(p) : [todo])) n.set(x, (n.get(x) || 0) + 1);
  return [...n].sort((a, b) => b[1] - a[1]).slice(0, 8)
    .map(([k, c]) => `${k} ${c} (${Math.round((c / personas.length) * 100)}%)`).join(', ');
}

// Alerta del boletín: Gmail manda a spam si las quejas pasan de 0,1%; Brevo puede frenar la cuenta si los rebotes pasan de 2%.
// Con menos de 100 correos en la semana no se juzga (Lily, 19/12). Ojo: desde 100, una sola queja ya pasa el 0,1%.
const MINIMO_ALERTA = 100, TOPE_QUEJAS = 0.001, TOPE_REBOTES = 0.02;
// Brevo gratis manda hasta 300 correos al día y el boletín se topa en 190 (CORREOS_DIA): con 150 suscriptores, pasar al plan pagado (Lily, 19/12).
// Cuando Lily ya pague el plan, sacar este aviso.
const PLAN_PAGADO_DESDE = 150;
const pct = x => (Math.round(x * 1000) / 10).toLocaleString('es-CL') + '%';
function alerta(enviados, quejas, rebotes, inactivos, suscriptores) {
  let extra = inactivos ? ` ${inactivos} inactivos hace 90 días o más: revisar con Claude.` : '';
  if (suscriptores >= PLAN_PAGADO_DESDE) extra += ` ${suscriptores} suscriptores: hora de pasar al plan pagado de Brevo. Revisar con Claude.`;
  if (enviados < MINIMO_ALERTA) return `Muy pocos correos para juzgar (${enviados}; se juzga desde ${MINIMO_ALERTA}).` + extra;
  const avisos = [];
  if (quejas / enviados >= TOPE_QUEJAS) avisos.push(`Quejas de spam ${pct(quejas / enviados)} (lo seguro es menos de 0,1%).`);
  if (rebotes / enviados >= TOPE_REBOTES) avisos.push(`Rebotes ${pct(rebotes / enviados)} (lo seguro es menos de 2%).`);
  return (avisos.length ? avisos.join(' ') + ' Revisar con Claude antes del próximo envío.' : 'Todo bien.') + extra;
}

async function boletin(lunes, domingo, desde, hasta) {
  const ids = await idsListas(BREVO_KEY);
  const porCorreo = new Map();
  for (const id of [ids.diaria, ids.semanal])
    for (let offset = 0; ; offset += 500) {
      const { contacts = [] } = await brevo(BREVO_KEY, 'GET', `/contacts/lists/${id}/contacts?limit=500&offset=${offset}`);
      for (const c of contacts) porCorreo.set(String(c.email).toLowerCase(), c);
      if (contacts.length < 500) break;
    }
  const confirmadas = [...porCorreo.values()].filter(c => !c.emailBlacklisted && c.attributes?.CONFIRMADO && c.attributes.CONFIRMADO <= domingo);
  const nuevas = confirmadas.filter(c => c.attributes.CONFIRMADO >= lunes).length;

  // Bajas: quienes quedaron en la lista de bajas durante la semana (el enlace de baja los marca así).
  let bajas = 0;
  for (let offset = 0; ; offset += 1000) {
    const { contacts = [] } = await brevo(BREVO_KEY, 'GET', `/contacts?limit=1000&offset=${offset}&modifiedSince=${encodeURIComponent(desde.replace('Z', '.000Z'))}`);
    bajas += contacts.filter(c => c.emailBlacklisted && new Date(c.modifiedAt) < new Date(hasta)).length;
    if (contacts.length < 1000) break;
  }

  let enviados = 0, entregados = 0, clics = 0, quejas = 0, rebotes = 0;
  const hoyChile = new Date().toLocaleDateString('en-CA', { timeZone: 'America/Santiago' });
  const fin = domingo < hoyChile ? domingo : hoyChile; // Brevo no acepta días futuros
  for (const tag of ENVIOS) {
    const r = await brevo(BREVO_KEY, 'GET', `/smtp/statistics/aggregatedReport?startDate=${lunes}&endDate=${fin}&tag=${tag}`);
    enviados += r.requests || 0; entregados += r.delivered || 0; clics += r.uniqueClicks || 0; quejas += r.spamReports || 0;
    rebotes += r.hardBounces || 0; // solo los definitivos (dirección que no existe); los temporales no cuentan
  }
  // Inactivos: suscritos hace 90 días o más que no hicieron clic en ningún correo en los últimos 90 días (Brevo guarda 90 días de eventos).
  // Solo cuenta: sacar a alguien del boletín siempre lo decide Lily.
  const conClic = new Set();
  for (let offset = 0; ; offset += 2500) {
    const { events = [] } = await brevo(BREVO_KEY, 'GET', `/smtp/statistics/events?event=clicks&days=90&limit=2500&offset=${offset}`);
    for (const e of events) conClic.add(String(e.email).toLowerCase());
    if (events.length < 2500) break;
  }
  const hace90 = new Date(Date.now() - 90 * 864e5).toISOString().slice(0, 10);
  const inactivos = confirmadas.filter(c => c.attributes.CONFIRMADO <= hace90 && !conClic.has(String(c.email).toLowerCase())).length;
  const a = c => c.attributes;
  return {
    suscriptores: confirmadas.length, nuevas, bajas, quejas, rebotes, enviados, entregados, clics,
    inactivos,
    alerta: alerta(enviados, quejas, rebotes, inactivos, confirmadas.length),
    tasa: entregados ? Math.round((clics / entregados) * 1000) / 1000 : null,
    temas: confirmadas.length ? reparto(confirmadas, c => separa(a(c).TEMAS), 'Todos los temas') : '',
    lugares: confirmadas.length ? reparto(confirmadas, c => [...separa(a(c).REGIONES), ...separa(a(c).PAISES)], 'Toda la región') : '',
  };
}

const texto = s => ({ rich_text: s ? [{ text: { content: s.slice(0, 1900) } }] : [] });

async function main() {
  const lunes = process.argv.slice(2).find(a => /^\d{4}-\d{2}-\d{2}$/.test(a)) || lunesAnterior();
  const domingo = sumar(lunes, 6);
  // Chile en verano es UTC-3 y en invierno UTC-4: usamos 03:00 UTC (diferencia de una hora como máximo).
  const desde = `${lunes}T03:00:00Z`, hasta = `${sumar(lunes, 7)}T03:00:00Z`;
  const titulo = `${corta(lunes)} - ${corta(domingo)} ${domingo.slice(0, 4)}`;
  console.log('Semana:', titulo);

  if (!SIMULAR) {
    const ya = await notion(`databases/${DB}/query`, { filter: { property: 'Inicio', date: { equals: lunes } } });
    if (ya.results.length) { console.log('Ya existe la fila de esta semana. Nada que hacer.'); return; }
  }

  const v = await visitas(desde, hasta);
  const antes = await visitas(`${sumar(lunes, -7)}T03:00:00Z`, desde);
  const c = await clics(desde, hasta);
  const b = await boletin(lunes, domingo, desde, hasta);
  let abiertas = null;
  try { abiertas = (await (await fetch(`https://${SITIO}/vacantes.json`)).json()).vacantes.length; } catch {}

  const fila = {
    Semana: { title: [{ text: { content: titulo } }] },
    Inicio: { date: { start: lunes } },
    Visitas: { number: v.visitas },
    'Cambio visitas': { number: antes.visitas ? Math.round((v.visitas / antes.visitas - 1) * 1000) / 1000 : null },
    'Páginas vistas': { number: v.paginas },
    'Clics en Postular': { number: c.total },
    'Tasa de clic': { number: v.visitas ? Math.round((c.total / v.visitas) * 1000) / 1000 : null },
    'Vacantes abiertas': { number: abiertas },
    'Top países': texto(v.paises),
    'Top fuentes': texto(v.fuentes),
    'Top vacantes': texto(c.vacantes),
    'Países de los clics': texto(c.paises),
    Suscriptores: { number: b.suscriptores },
    'Nuevos suscriptores': { number: b.nuevas },
    'Tasa de clic en correos': { number: b.tasa },
    Bajas: { number: b.bajas },
    'Quejas de spam': { number: b.quejas },
    'Temas de los suscriptores': texto(b.temas),
    'Lugares de los suscriptores': texto(b.lugares),
    'Alerta del boletín': texto(b.alerta),
    'Inactivos (90 días sin clic)': { number: b.inactivos },
  };
  console.log(JSON.stringify({ visitas: v, semanaAnterior: antes.visitas, clics: c, abiertas, boletin: b }, null, 2));
  if (SIMULAR) { console.log('Simulación: no se escribió en Notion.'); return; }
  await notion('pages', { parent: { database_id: DB }, properties: fila });
  console.log('Fila creada en Notion.');
}

main().catch(e => { console.error(e.message || e); process.exit(1); });
