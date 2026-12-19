// Catálogo de organizaciones: sale de la ficha de Notion "Sitios Web - Auditoría de APIs".
// Reglas simples y sin conexión, para poder probarlas (catalogo.test.mjs).
//   - Nombre público (si está vacío, el de Fuente): el que se muestra. Mismo nombre = una sola organización.
//   - Otros nombres (separados por ;): variantes que se unen bajo el nombre público.
//   - Al comparar no importan mayúsculas, acentos ni guiones.
//   - Cuentan como revisadas las que están "En el radar", sin los agregadores.

const REVISADAS = new Set(['En el radar']);
const TIPOS = {
  'ONG / sin fines de lucro': 'ong',
  'Investigación / universidad': 'inv',
  'Empresa': 'emp',
  'Empresa de impacto (B / social / cooperativa)': 'emp',
  'ONU': 'onu',
  'Multilateral / Banco de Desarrollo': 'onu',
  'Fundación / fondo filantrópico': 'fun',
};
const CAIDA_MAXIMA = 0.7; // si el total cae a menos del 70 %, se usa el catálogo anterior

// Para comparar nombres no importan mayúsculas, acentos, espacios ni el tipo de guion ("ONU – Hábitat" = "onu-habitat").
const clave = s => (s || '').normalize('NFD').replace(/\p{M}/gu, '').toLowerCase()
  .replace(/[\u2010-\u2015]/g, '-').replace(/\s*-\s*/g, '-').replace(/\s+/g, ' ').trim();

// filas: [{ fuente, publico, otros, estado, tipo }] → { total, tipos, nombres, otros, avisos }
export function armarCatalogo(filas) {
  const nombres = {}, otros = {}, avisos = [];
  const contadas = new Map();
  const orden = filas.filter(f => f.fuente && f.estado !== 'Fuera')
    .sort((a, b) => REVISADAS.has(b.estado) - REVISADAS.has(a.estado)); // si un nombre choca, mandan las revisadas
  for (const f of orden) {
    const oficial = f.publico || f.fuente;
    const variantes = [f.fuente, ...(f.otros || '').split(';')].map(x => x.trim()).filter(Boolean);
    for (const v of [oficial, ...variantes]) {
      const k = clave(v);
      if (!nombres[k]) nombres[k] = oficial;
      else if (nombres[k] !== oficial) avisos.push(`"${v}" está en dos organizaciones: ${nombres[k]} y ${oficial}. Se usa la primera.`);
    }
    otros[oficial] = [...new Set([...(otros[oficial] || []), ...variantes])].filter(x => x !== oficial);
    if (!REVISADAS.has(f.estado) || f.tipo === 'Agregador / bolsa de empleo') continue;
    if (!TIPOS[f.tipo]) { avisos.push(`${oficial} no tiene un tipo de organización conocido: no se cuenta.`); continue; }
    if (!contadas.has(oficial)) contadas.set(oficial, TIPOS[f.tipo]);
  }
  const tipos = { ong: 0, inv: 0, emp: 0, onu: 0, fun: 0 };
  contadas.forEach(t => { tipos[t]++; });
  return { total: contadas.size, tipos, nombres, otros, avisos };
}

export const nombrePublico = (catalogo, o) => catalogo?.nombres?.[clave(o)] || o;

// Nombres de la ONU que no calzan con ninguna fila de la ficha técnica (hay que sumarlos a "Otros nombres").
// Solo la ONU: toda agencia suya debe tener fila; las demás organizaciones pueden llegar por agregadores o a mano sin fila.
export function onuSinFicha(catalogo, vacantes) {
  if (!catalogo?.nombres) return [];
  const conocidos = new Set(Object.values(catalogo.nombres));
  return [...new Set(vacantes.filter(j => j.to === 'ONU' && !conocidos.has(j.o)).map(j => j.o))].sort();
}

// Si Notion falla o entrega un catálogo incompleto, se usa el último publicado.
export function elegirCatalogo(nuevo, anterior) {
  if (!anterior?.total) return nuevo?.total ? nuevo : null;
  return nuevo?.total >= anterior.total * CAIDA_MAXIMA ? nuevo : anterior;
}
