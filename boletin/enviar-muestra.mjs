// Envía las dos muestras del boletín a UNA sola dirección: la del secreto CORREO_PRUEBA.
import { readFile } from 'node:fs/promises';
const { BREVO_API_KEY: clave, CORREO_PRUEBA: para } = process.env;
if (!clave || !para) { console.error('Falta BREVO_API_KEY o CORREO_PRUEBA.'); process.exit(1); }
for (const tipo of ['lunes', 'diario']) {
  const htmlContent = await readFile(new URL(`muestras/${tipo}.html`, import.meta.url), 'utf8');
  const titulo = htmlContent.match(/<title>([^<]*)<\/title>/)[1];
  const r = await fetch('https://api.brevo.com/v3/smtp/email', {
    method: 'POST',
    headers: { 'api-key': clave, 'content-type': 'application/json', accept: 'application/json' },
    body: JSON.stringify({
      sender: { name: 'Empleos con Impacto LATAM', email: 'boletin@empleosconimpacto.com' },
      to: [{ email: para }],
      subject: `[Muestra] ${titulo}${tipo === 'lunes' ? ' esta semana' : ''}`,
      htmlContent, tags: ['muestra'],
    }),
  });
  if (!r.ok) { console.error(`${tipo}: Brevo respondió ${r.status}`, await r.text()); process.exit(1); }
  console.log(`${tipo}: aceptado por Brevo`);
}
