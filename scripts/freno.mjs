// Freno de seguridad de la publicación: reglas simples y sin conexión, para poder probarlas (freno.test.mjs).

// Si quedan menos de la mitad de las vacantes que hoy muestra el sitio, algo anda mal.
// Con pocas publicadas (menos de 20) no se compara: una baja normal parecería una falla.
const CAIDA_MAXIMA = 0.5;
const MINIMO_PARA_COMPARAR = 20;

export function linkValido(u) {
  try { return ['http:', 'https:'].includes(new URL(u).protocol); } catch { return false; }
}

// De las ya publicadas, las que todavía deberían verse hoy (así los cierres normales no cuentan como caída).
export function vigentes(vacantes, hoy, diasSinCierre) {
  if (!Array.isArray(vacantes)) throw new Error('vacantes.json sin lista de vacantes');
  return vacantes.filter(v => v.dl ? v.dl >= hoy : v.fd && (Date.parse(hoy) - Date.parse(v.fd)) / 864e5 <= diasSinCierre);
}

// Devuelve el motivo para no publicar, o null si todo está bien. antes = null: no se pudo leer lo publicado.
export function revisar({ leidas, publicar, antes }) {
  if (!leidas) return 'Notion no entregó ninguna vacante.';
  if (!publicar) return `Notion entregó ${leidas} vacantes, pero ninguna se puede publicar.`;
  if (antes !== null && antes >= MINIMO_PARA_COMPARAR && publicar < antes * CAIDA_MAXIMA)
    return `Las vacantes por publicar bajaron de ${antes} a ${publicar}. Es una caída demasiado grande para ser normal.`;
  return null;
}
