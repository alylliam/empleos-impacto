// Créditos de las fotos del sitio: la única lista es site/fotos/CREDITOS.md. El pie de la página se arma desde ahí al publicar.
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const lista = l => l.length > 1 ? `${l.slice(0, -1).join(', ')} y ${l.at(-1)}` : l.join('');

// Lee la tabla de CREDITOS.md: archivo, dónde se usa, autor y "Fuente, licencia".
export function leerCreditos(md) {
  return md.split('\n').filter(l => /^\|\s*[^|]+\.(jpe?g|png|webp)\s*\|/i.test(l)).map(l => {
    const [archivo, donde, autor, fuente] = l.split('|').slice(1, 5).map(c => c.trim());
    const [origen, ...resto] = fuente.split(',');
    return { archivo, donde, autor, origen: origen.trim(), licencia: resto.join(',').trim() };
  });
}

// Texto del pie: agrupa por origen (Wikimedia Commons, Unsplash...) y pone la licencia de cada foto cuando la hay.
export function pieDeFotos(creditos) {
  const grupos = new Map();
  for (const c of creditos) {
    const donde = c.donde === 'Portada' ? 'portada' : c.donde.replace(/^Tema /, '');
    (grupos.get(c.origen) || grupos.set(c.origen, []).get(c.origen)).push(`${c.autor} (${[donde, c.licencia].filter(Boolean).join(', ')})`);
  }
  return esc(`Fotos: ${[...grupos].map(([origen, l]) => `${lista(l)}, ${origen}.`).join(' ')}`);
}

// Pone el pie en la página. Falla si la página no tiene el lugar del pie, para no publicar sin créditos.
export function conCreditos(pagina, md) {
  const marca = /<span class="creditos">[\s\S]*?<\/span>/;
  if (!marca.test(pagina)) throw new Error('No encontré <span class="creditos"> en site/index.html para poner los créditos de las fotos.');
  return pagina.replace(marca, `<span class="creditos">${pieDeFotos(leerCreditos(md))}</span>`);
}
