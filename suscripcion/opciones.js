// Opciones del cuadro de suscripción. Todo lo que no esté aquí se descarta.
// Los países de LATAM son los mismos de radar/util.py y del campo País en Notion (una prueba lo revisa: scripts/paises.test.mjs).
export const REGIONES = {
  'Centroamérica': ['Belice', 'Costa Rica', 'El Salvador', 'Guatemala', 'Honduras', 'Nicaragua', 'Panamá'],
  'Sudamérica': ['Argentina', 'Bolivia', 'Brasil', 'Chile', 'Colombia', 'Ecuador', 'Guyana', 'Paraguay', 'Perú', 'Suriname', 'Uruguay', 'Venezuela'],
  'Caribe': ['Antigua y Barbuda', 'Bahamas', 'Barbados', 'Cuba', 'Curaçao', 'Dominica', 'Granada', 'Haití', 'Jamaica', 'Puerto Rico', 'República Dominicana',
    'San Cristóbal y Nieves', 'San Vicente y las Granadinas', 'Santa Lucía', 'Trinidad y Tobago'],
};
export const PAISES = [...Object.values(REGIONES).flat(), 'México'];
// Países fuera de LATAM que se aceptan en una vacante (sedes, como Washington). No se ofrecen en el cuadro.
export const FUERA_DE_LATAM = ['España', 'Estados Unidos'];
export const MODALIDADES = ['Presencial', 'Híbrido', 'Remoto'];
export const TEMAS = ['Desarrollo Social', 'Naturaleza', 'Agro', 'Clima', 'Finanzas'];
export const FRECUENCIAS = ['diaria', 'semanal'];
// Brevo gratis manda 300 correos al día. Cada confirmación puede traer después su bienvenida (50 + 50),
// el boletín usa 190 y quedan 10 para las muestras y los avisos.
export const CORREOS_DIA = { boletin: 190, confirmaciones: 50 };
export const MOTIVOS = ['trabajo', 'muchos', 'no-calzan', 'otro'];

const solo = (l, ok) => [...new Set(Array.isArray(l) ? l : [])].filter(x => ok.includes(x));
export function limpiar(p) {
  return {
    regiones: solo(p?.regiones, Object.keys(REGIONES)),
    paises: solo(p?.paises, PAISES),
    modalidades: solo(p?.modalidades, MODALIDADES),
    temas: solo(p?.temas, TEMAS),
    frecuencia: FRECUENCIAS.includes(p?.frecuencia) ? p.frecuencia : 'semanal',
  };
}
// De dónde llegó la persona: "linkedin" o "linkedin/26-12-14-cierran" (utm_source/utm_campaign). Cualquier otra cosa se descarta.
export function origenValido(o) {
  const s = typeof o === 'string' ? o.trim().toLowerCase() : '';
  return /^[a-z0-9-]{1,20}(\/[a-z0-9-]{1,40})?$/.test(s) ? s : '';
}
export function correoValido(c) {
  const s = typeof c === 'string' ? c.trim().toLowerCase() : '';
  return s.length <= 254 && /^[^\s@<>"',;:\\()[\]]+@[a-z0-9-]+(\.[a-z0-9-]+)+$/.test(s) ? s : null;
}
export function resumen(p) {
  return [[...p.regiones, ...p.paises].join(', ') || 'Toda LATAM', p.modalidades.join(', ') || 'Todas las modalidades', p.temas.join(', ') || 'Todos los temas',
    p.frecuencia === 'diaria' ? 'Diario' : 'Cada lunes'].join(' · ');
}
