// Lo único que habla con Brevo.
// CAMPOS: la única lista de datos que se guardan de cada suscriptor, con las palabras con que los nombra la política de privacidad.
// Para sumar un campo: agregarlo aquí y nombrarlo en site/privacidad.html (una prueba lo exige). La página "Manejo de datos brevo"
// de Notion no copia esta lista: apunta aquí (ver la fila "Datos de suscriptores" en MAPA-DE-LUGARES.md). brevo() no guarda campos que no estén aquí.
export const CAMPOS = {
  REGIONES: 'lugares', PAISES: 'lugares', MODALIDADES: 'modalidad', TEMAS: 'temas', FRECUENCIA: 'frecuencia',
  CONFIRMADO: 'la fecha en que confirmaste', ULTIMO_ENVIO: 'la del último correo', ORIGEN: 'si llegaste desde un enlace', MOTIVO_BAJA: 'el motivo',
};
export const LISTAS = { diaria: 'Boletín diario', semanal: 'Boletín cada lunes' };
const REMITENTE = { name: 'Empleos con Impacto LATAM', email: 'boletin@empleosconimpacto.com' };
export async function brevo(clave, metodo, ruta, cuerpo) {
  const otro = Object.keys(cuerpo?.attributes || {}).find(k => !(k in CAMPOS));
  if (otro) throw new Error(`Campo ${otro} sin registrar en CAMPOS (brevo.js) ni en la política de privacidad`);
  const r = await fetch('https://api.brevo.com/v3' + ruta, {
    method: metodo,
    headers: { 'api-key': clave, 'content-type': 'application/json', accept: 'application/json' },
    body: cuerpo && JSON.stringify(cuerpo),
  });
  const t = await r.text();
  if (!r.ok) {
    let codigo = ''; try { codigo = JSON.parse(t).code; } catch {}
    // Los registros de GitHub son públicos: el mensaje solo lleva el comienzo de la ruta, nunca el correo.
    throw Object.assign(new Error(`Brevo ${metodo} /${ruta.split(/[/?]/)[1]}: ${r.status} ${codigo}`), { estado: r.status });
  }
  return t ? JSON.parse(t) : null;
}
let listas;
export async function idsListas(clave) {
  if (listas) return listas;
  const { lists = [] } = await brevo(clave, 'GET', '/contacts/lists?limit=50');
  const id = n => lists.find(l => l.name === n)?.id;
  const x = { diaria: id(LISTAS.diaria), semanal: id(LISTAS.semanal) };
  if (!x.diaria || !x.semanal) throw new Error('Faltan las listas en Brevo');
  return (listas = x);
}
const junta = l => l.join('|');
const separa = s => (s ? String(s).split('|') : []);
// confirma = true solo al apretar "Confirmar": ahí se anotan la fecha del consentimiento y de dónde llegó. Al cambiar lo que recibe, no se tocan.
export async function guardar(clave, correo, p, { confirma = false, origen = '' } = {}) {
  const ids = await idsListas(clave), otra = p.frecuencia === 'diaria' ? 'semanal' : 'diaria';
  const attributes = { REGIONES: junta(p.regiones), PAISES: junta(p.paises), MODALIDADES: junta(p.modalidades), TEMAS: junta(p.temas), FRECUENCIA: p.frecuencia };
  if (confirma) Object.assign(attributes, { CONFIRMADO: new Date().toISOString().slice(0, 10), ORIGEN: origen, MOTIVO_BAJA: '' });
  await brevo(clave, 'POST', '/contacts', { email: correo, attributes, listIds: [ids[p.frecuencia]], updateEnabled: true, ...(confirma && { emailBlacklisted: false }) });
  await brevo(clave, 'PUT', '/contacts/' + encodeURIComponent(correo), { unlinkListIds: [ids[otra]] }).catch(e => { if (e.estado !== 400) throw e; });
}
export async function leer(clave, correo) {
  try {
    const c = await brevo(clave, 'GET', '/contacts/' + encodeURIComponent(correo));
    if (!c || c.emailBlacklisted) return null;
    const a = c.attributes || {};
    return { regiones: separa(a.REGIONES), paises: separa(a.PAISES), modalidades: separa(a.MODALIDADES), temas: separa(a.TEMAS), frecuencia: a.FRECUENCIA, confirmado: a.CONFIRMADO || '' };
  } catch (e) { if (e.estado === 404) return null; throw e; }
}
// Baja: deja el correo bloqueado (para no volver a escribirle) y el motivo, si lo dio. Borra todo lo demás.
export async function baja(clave, correo, motivo) {
  const ids = await idsListas(clave);
  const attributes = Object.fromEntries(Object.keys(CAMPOS).filter(k => k !== 'MOTIVO_BAJA').map(k => [k, '']));
  if (motivo) attributes.MOTIVO_BAJA = motivo;
  const ruta = '/contacts/' + encodeURIComponent(correo);
  try {
    await brevo(clave, 'PUT', ruta, { emailBlacklisted: true, attributes });
    for (const id of [ids.diaria, ids.semanal]) await brevo(clave, 'PUT', ruta, { unlinkListIds: [id] }).catch(e => { if (e.estado !== 400) throw e; });
  } catch (e) { if (e.estado !== 404) throw e; }
}
export const enviar = (clave, para, subject, htmlContent, { tag = 'confirmacion', headers } = {}) =>
  brevo(clave, 'POST', '/smtp/email', { sender: REMITENTE, to: [{ email: para }], subject, htmlContent, tags: [tag], ...(headers && { headers }) });
