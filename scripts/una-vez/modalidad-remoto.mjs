// Una sola vez (18/12/2026, decisión de Lily): pasa a "Remoto" las vacantes con "Remoto – LATAM/Américas/global".
// Solo cambia Modalidad. Se borra junto con su workflow después de correr.
const DB_ID = 'f3819c15afe2437e9245d2cd28e8b622';
const TOKEN = process.env.NOTION_TOKEN;
const VIEJAS = ['Remoto – LATAM', 'Remoto – Américas', 'Remoto – global'];
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function notion(path, body, method = 'POST') {
  for (let i = 0; i < 5; i++) {
    const res = await fetch(`https://api.notion.com/v1/${path}`, { method,
      headers: { Authorization: `Bearer ${TOKEN}`, 'Notion-Version': '2022-06-28', 'Content-Type': 'application/json' },
      body: JSON.stringify(body) });
    if (res.status === 429 || res.status >= 500) { await sleep(1000 * (i + 1)); continue; }
    if (!res.ok) throw new Error(`Notion ${res.status}: ${await res.text()}`);
    return res.json();
  }
  throw new Error('Notion no respondió');
}
const paginas = [];
let cursor;
do {
  const r = await notion(`databases/${DB_ID}/query`, { page_size: 100, start_cursor: cursor,
    filter: { or: VIEJAS.map(v => ({ property: 'Modalidad', select: { equals: v } })) } });
  paginas.push(...r.results); cursor = r.has_more ? r.next_cursor : undefined;
} while (cursor);
console.log(`Encontradas: ${paginas.length}`);
const MODO = process.env.MODO || 'simulacion';
let hechas = 0;
for (const p of paginas) {
  if (MODO === 'aplicar') { await notion(`pages/${p.id}`, { properties: { Modalidad: { select: { name: 'Remoto' } } } }, 'PATCH'); await sleep(350); }
  hechas++;
}
console.log(`${MODO === 'aplicar' ? 'Cambiadas' : 'Se cambiarían'}: ${hechas}`);
