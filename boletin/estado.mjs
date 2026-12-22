// Archivos de estado en la rama boletin-estado (boletín y "Recién publicadas"), vía la API de GitHub.
export const RAMA = 'boletin-estado';
export function conGithub(token, repo, agente = 'boletin') {
  return (metodo, ruta, cuerpo) => fetch(`https://api.github.com/repos/${repo}${ruta}`, { method: metodo, headers: { authorization: 'Bearer ' + token, accept: 'application/vnd.github+json', 'user-agent': agente }, body: cuerpo && JSON.stringify(cuerpo) });
}
// { datos, sha }, o null si el archivo todavía no existe.
export async function leerArchivo(gh, archivo) {
  const r = await gh('GET', `/contents/${archivo}?ref=${RAMA}`);
  if (r.status === 404) return null;
  if (!r.ok) throw new Error(`No pude leer ${archivo}: ${r.status}`);
  const j = await r.json();
  return { datos: JSON.parse(Buffer.from(j.content, 'base64').toString()), sha: j.sha };
}
// sha de un archivo de la rama (para reemplazarlo), o undefined si no existe.
export const shaDe = async (gh, archivo) => { const r = await gh('GET', `/contents/${archivo}?ref=${RAMA}`); return r.ok ? (await r.json()).sha : undefined; };
// Guarda y devuelve el sha nuevo (textos e imágenes se guardan tal cual). Si la rama no existe, la crea desde main.
export async function guardarArchivo(gh, archivo, datos, sha, mensaje) {
  if (!sha && (await gh('GET', `/git/ref/heads/${RAMA}`)).status === 404) {
    const main = await (await gh('GET', '/git/ref/heads/main')).json();
    const r = await gh('POST', '/git/refs', { ref: 'refs/heads/' + RAMA, sha: main.object.sha });
    if (!r.ok) throw new Error('No pude crear la rama del estado: ' + r.status);
  }
  const r = await gh('PUT', `/contents/${archivo}`, { message: mensaje, branch: RAMA, sha, content: Buffer.from(typeof datos === 'string' || Buffer.isBuffer(datos) ? datos : JSON.stringify(datos, null, 1)).toString('base64') });
  if (!r.ok) throw new Error(`No pude guardar ${archivo}: ${r.status}`);
  return (await r.json()).content.sha;
}
