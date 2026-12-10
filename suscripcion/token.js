// Enlaces cifrados (AES-GCM): llevan el correo y lo elegido sin que se puedan leer ni alterar.
const b64 = u => btoa(String.fromCharCode(...u)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const deB64 = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
async function llave(secreto) {
  if (!secreto || secreto.length < 32) throw new Error('Falta TOKEN_KEY');
  const h = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(secreto));
  return crypto.subtle.importKey('raw', h, 'AES-GCM', false, ['encrypt', 'decrypt']);
}
export async function crear(secreto, datos) {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const c = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, await llave(secreto), new TextEncoder().encode(JSON.stringify(datos))));
  const t = new Uint8Array(12 + c.length); t.set(iv); t.set(c, 12);
  return b64(t);
}
// Devuelve los datos si el enlace es auténtico, es del tipo pedido y no venció; si no, null.
export async function abrir(secreto, texto, tipo, ahora = Date.now()) {
  const k = await llave(secreto);
  try {
    if (typeof texto !== 'string' || texto.length > 4000) return null;
    const t = deB64(texto);
    const d = JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: t.slice(0, 12) }, k, t.slice(12))));
    return d.tipo === tipo && (!d.vence || d.vence > ahora) ? d : null;
  } catch { return null; }
}
