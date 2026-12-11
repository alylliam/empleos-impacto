// Lo que frena a los robots que quieran usar el cuadro para mandar correos.
import { CORREOS_DIA } from './opciones.js';
const POR_CORREO = 3; // confirmaciones al día para una misma dirección

// Turnstile (Cloudflare): comprueba el pase que el cuadro recibió al pasar el control.
export async function esPersona(secreto, pase, ip) {
  if (!secreto) throw new Error('Falta TURNSTILE_KEY');
  if (typeof pase !== 'string' || !pase || pase.length > 2048) return false;
  const r = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ secret: secreto, response: pase, remoteip: ip }),
  });
  const x = await r.json();
  if (x['error-codes']?.some(e => e.endsWith('-input-secret'))) throw new Error('TURNSTILE_KEY no sirve'); // que no parezca culpa de la persona
  return x.success === true;
}

// Tope diario: ¿queda cupo para mandarle una confirmación más a este correo?
export async function hayCupo(contador, secreto, correo) {
  const h = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(secreto + correo));
  const quien = [...new Uint8Array(h)].map(x => x.toString(16).padStart(2, '0')).join('');
  const r = await contador.get(contador.idFromName('confirmaciones')).fetch('https://contador/', { method: 'POST', body: JSON.stringify({ dia: new Date().toISOString().slice(0, 10), quien }) });
  return (await r.json()).ok;
}
// Lleva la cuenta del día. Guarda una huella del correo, no el correo, y al día siguiente la borra.
export class Contador {
  constructor(estado) { this.datos = estado.storage; }
  async fetch(req) {
    const { dia, quien } = await req.json();
    if (await this.datos.get('dia') !== dia) { await this.datos.deleteAll(); await this.datos.put('dia', dia); }
    const total = await this.datos.get('total') || 0, suyas = await this.datos.get(quien) || 0;
    const ok = total < CORREOS_DIA.confirmaciones && suyas < POR_CORREO;
    if (ok) { await this.datos.put('total', total + 1); await this.datos.put(quien, suyas + 1); }
    return Response.json({ ok });
  }
}
