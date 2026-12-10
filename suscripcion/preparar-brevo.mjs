// Deja listas las dos listas y los campos en Brevo. Se puede correr varias veces: no repite ni borra nada.
import { brevo, LISTAS } from './brevo.js';
const k = process.env.BREVO_API_KEY;
if (!k) { console.error('Falta BREVO_API_KEY'); process.exit(1); }
try {
  const hay = new Set((await brevo(k, 'GET', '/contacts/attributes')).attributes.map(a => a.name));
  for (const a of ['REGIONES', 'PAISES', 'MODALIDADES', 'TEMAS', 'FRECUENCIA', 'CONFIRMADO', 'ULTIMO_ENVIO', 'MOTIVO_BAJA'])
    if (!hay.has(a)) { await brevo(k, 'POST', '/contacts/attributes/normal/' + a, { type: 'text' }); console.log('Campo creado:', a); }
  const { folders = [] } = await brevo(k, 'GET', '/contacts/folders?limit=50&offset=0');
  const carpeta = folders.find(f => f.name === 'Empleos con Impacto')?.id ?? (await brevo(k, 'POST', '/contacts/folders', { name: 'Empleos con Impacto' })).id;
  const { lists = [] } = await brevo(k, 'GET', '/contacts/lists?limit=50');
  for (const name of Object.values(LISTAS))
    if (!lists.some(l => l.name === name)) { await brevo(k, 'POST', '/contacts/lists', { name, folderId: carpeta }); console.log('Lista creada:', name); }
  console.log('Brevo listo.');
} catch (e) { console.error(e.message, e.cuerpo || ''); process.exit(1); }
