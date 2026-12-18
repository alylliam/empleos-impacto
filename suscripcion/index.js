// Suscripción al boletín de Empleos con Impacto.
//   POST /suscribir → manda el enlace de confirmación (todavía no guarda nada)
//   POST /confirmar → guarda a la persona en Brevo
//   POST /ver, /cambiar, /baja → enlaces del pie de cada correo
//   GET  /p → página de esos enlaces. El código va después de "#": no llega a ningún registro.
import { limpiar, correoValido, origenValido, resumen, MOTIVOS } from './opciones.js';
import { crear, abrir } from './token.js';
import { brevo, guardar, leer, baja, enviar } from './brevo.js';
import { pagina } from './pagina.js';
import { esPersona, hayCupo } from './robots.js';
import { enChile, paraBienvenida, restar } from '../boletin/calce.mjs';
import { armarBienvenida, armarConfirmacion } from '../boletin/correo.mjs';
export { Contador } from './robots.js';

const DIA = 86400000;
const SITIO = 'https://empleosconimpacto.com';

// Correo de bienvenida con las vacantes abiertas que ya calzan. Si falla, la suscripción igual queda confirmada.
async function bienvenida(env, origen, correo, p) {
  try {
    const { vacantes } = await (await fetch(SITIO + '/vacantes.json', { cf: { cacheTtl: 300 } })).json();
    if (!Array.isArray(vacantes) || vacantes.length < 20) throw new Error('vacantes.json con muy pocas vacantes');
    const hoy = enChile().dia, t = await crear(env.TOKEN_KEY, { tipo: 'gestion', correo });
    const c = armarBienvenida(p, paraBienvenida(vacantes, p, hoy), hoy, { cambiar: `${origen}/p#g=${t}`, baja: `${origen}/p#b=${t}` });
    await enviar(env.BREVO_API_KEY, correo, c.asunto, c.html, { tag: 'bienvenida', headers: { 'List-Unsubscribe': `<${origen}/baja-1clic?t=${t}>`, 'List-Unsubscribe-Post': 'List-Unsubscribe=One-Click' } });
    // El boletín parte desde ayer: lo que aparezca desde hoy le llega, sin esperar una semana.
    await brevo(env.BREVO_API_KEY, 'PUT', '/contacts/' + encodeURIComponent(correo), { attributes: { ULTIMO_ENVIO: restar(hoy, 1) } });
  } catch (e) { console.error('Bienvenida: ' + e.message); }
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url), abierta = env.ABIERTA === 'si';
    const origen = req.headers.get('origin') || '';
    const permitidos = [SITIO, url.origin, ...(abierta ? [] : ['http://localhost:8797'])];
    const cors = permitidos.includes(origen) ? { 'access-control-allow-origin': origen, 'access-control-allow-headers': 'content-type', 'access-control-allow-methods': 'POST', vary: 'origin' } : {};
    const json = (d, status = 200) => new Response(JSON.stringify(d), { status, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', ...cors } });

    if (req.method === 'GET' && url.pathname === '/p') return pagina();
    if (req.method === 'GET' && url.pathname === '/baja-1clic') return new Response(null, { status: 302, headers: { location: '/p#b=' + encodeURIComponent(url.searchParams.get('t') || ''), 'referrer-policy': 'no-referrer' } });
    if (req.method === 'OPTIONS') return new Response(null, { status: cors['access-control-allow-origin'] ? 204 : 403, headers: cors });
    if (req.method !== 'POST') return new Response('No encontrado', { status: 404 });

    // Baja de un clic desde Gmail y otros (List-Unsubscribe). Llega sin origen y con el código cifrado en la dirección.
    if (url.pathname === '/baja-1clic') {
      const d = await abrir(env.TOKEN_KEY, url.searchParams.get('t'), 'gestion');
      if (!d) return new Response('Enlace no válido', { status: 400 });
      try { await baja(env.BREVO_API_KEY, d.correo); } catch (e) { console.error(e.message); return new Response('Error', { status: 502 }); }
      return new Response('Listo');
    }
    if (!permitidos.includes(origen)) return json({ error: 'origen' }, 403);
    if (Number(req.headers.get('content-length') || 0) > 10000) return json({ error: 'datos' }, 413);
    const ip = req.headers.get('cf-connecting-ip') || 'x';
    if (env.LIMITE && !(await env.LIMITE.limit({ key: ip })).success) return json({ error: 'espera' }, 429);

    let b; try { b = await req.json(); } catch { return json({ error: 'datos' }, 400); }
    try {
      switch (url.pathname) {
        case '/suscribir': {
          if (b?.web) return json({ ok: true }); // campo trampa: solo lo llenan los robots
          const correo = correoValido(b?.correo);
          if (!correo) return json({ error: 'correo' }, 400);
          if (!abierta && ![env.CORREO_PRUEBA, env.CORREO_PRUEBA_2].map(correoValido).includes(correo)) return json({ error: 'cerrada' }, 403);
          // En modo de prueba, Turnstile es opcional; abierta, sin su clave no se acepta a nadie.
          if ((abierta || env.TURNSTILE_KEY) && !(await esPersona(env.TURNSTILE_KEY, b.pase, ip))) return json({ error: 'robot' }, 403);
          if (env.CONTADOR && !(await hayCupo(env.CONTADOR, env.TOKEN_KEY, correo))) return json({ error: 'tope' }, 429);
          const p = limpiar(b);
          const t = await crear(env.TOKEN_KEY, { tipo: 'confirmar', correo, p, o: origenValido(b.origen), vence: Date.now() + 7 * DIA });
          const c = armarConfirmacion(p, `${url.origin}/p#c=${t}`);
          await enviar(env.BREVO_API_KEY, correo, c.asunto, c.html);
          return json({ ok: true });
        }
        case '/confirmar': {
          const d = await abrir(env.TOKEN_KEY, b?.t, 'confirmar');
          if (!d) return json({ error: 'enlace' }, 400);
          const p = limpiar(d.p);
          // Quien ya estaba confirmado solo actualiza lo que recibe: no cambia su fecha, su origen ni recibe otra bienvenida.
          const nueva = !(await leer(env.BREVO_API_KEY, d.correo))?.confirmado;
          await guardar(env.BREVO_API_KEY, d.correo, p, { confirma: nueva, origen: origenValido(d.o) });
          if (nueva) await bienvenida(env, url.origin, d.correo, p);
          return json({ ok: true, resumen: resumen(p) });
        }
        case '/ver': case '/cambiar': case '/baja': {
          const d = await abrir(env.TOKEN_KEY, b?.t, 'gestion');
          if (!d) return json({ error: 'enlace' }, 400);
          if (url.pathname === '/baja') {
            await baja(env.BREVO_API_KEY, d.correo, MOTIVOS.includes(b.motivo) ? b.motivo : '');
            return json({ ok: true });
          }
          const actual = await leer(env.BREVO_API_KEY, d.correo);
          if (!actual) return json({ error: 'sin-suscripcion' }, 404);
          if (url.pathname === '/ver') return json({ ok: true, p: limpiar(actual) });
          const p = limpiar(b.p);
          await guardar(env.BREVO_API_KEY, d.correo, p);
          return json({ ok: true, resumen: resumen(p) });
        }
      }
      return json({ error: 'no-encontrado' }, 404);
    } catch (e) {
      console.error(e.message); // nunca el correo de la persona
      return json({ error: 'servicio' }, 502);
    }
  },
};
