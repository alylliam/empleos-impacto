// Recibe un aviso por cada clic en una vacante y lo guarda en Analytics Engine.
// No guarda IP, cookies ni nada que identifique a la persona: solo la vacante y el país.
const ORIGENES = ['https://empleosconimpacto.com', 'https://www.empleosconimpacto.com'];
const corta = (s, n) => String(s || '').slice(0, n);

export default {
  async fetch(req, env) {
    const origen = req.headers.get('Origin') || '';
    const cors = { 'Access-Control-Allow-Origin': ORIGENES.includes(origen) ? origen : ORIGENES[0] };
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: { ...cors, 'Access-Control-Allow-Methods': 'POST', 'Access-Control-Allow-Headers': 'Content-Type' } });
    if (req.method !== 'POST') return new Response('ok', { headers: cors });
    if (origen && !ORIGENES.includes(origen)) return new Response('no', { status: 403 });
    try {
      const d = JSON.parse(await req.text());
      if (!d.u) throw 0;
      env.CLICS.writeDataPoint({
        blobs: [corta(d.t, 200), corta(d.o, 120), corta(d.u, 500), req.cf?.country || ''],
        doubles: [1],
        indexes: [corta(d.o, 90)],
      });
    } catch { return new Response('mal', { status: 400, headers: cors }); }
    return new Response(null, { status: 204, headers: cors });
  },
};
