import test from 'node:test';
import assert from 'node:assert/strict';
import { armarCatalogo, elegirCatalogo, nombrePublico, onuSinFicha } from './catalogo.mjs';

const f = (fuente, estado, tipo, publico = '', otros = '') => ({ fuente, estado, tipo, publico, otros });
const ONG = 'ONG / sin fines de lucro';
const cat = armarCatalogo([
  f('WWF (SmartRecruiters)', 'En el radar', ONG, 'WWF', 'WWF Ecuador'),
  f('WWF-Brasil (Gupy)', 'En el radar', ONG, 'WWF', 'WWF-Brasil'),
  f('FAO', 'En el radar', 'ONU'),
  f('BID (IDB)', 'En el radar', 'Multilateral / Banco de Desarrollo', 'BID'),
  f('matteria', 'En el radar', 'Agregador / bolsa de empleo'),
  f('PNUMA', 'Llega por otra fuente', 'ONU', 'PNUMA', 'UNEP; United Nations Environment Programme'),
  f('CEPAL', 'Revisión manual', 'ONU', 'CEPAL', 'CEPAL (ECLAC)'),
  f('Vieja', 'Fuera', ONG, 'Otra', 'UNEP'),
  f('Sin tipo', 'En el radar', null),
]);

test('cuenta organizaciones, no filas, y solo las revisadas', () => {
  assert.equal(cat.total, 3);
  assert.deepEqual(cat.tipos, { ong: 1, inv: 0, emp: 0, onu: 2, fun: 0 });
});
test('une las variantes bajo el nombre público', () => {
  assert.equal(nombrePublico(cat, 'WWF Ecuador'), 'WWF');
  assert.equal(nombrePublico(cat, 'WWF (SmartRecruiters)'), 'WWF');
  assert.equal(nombrePublico(cat, 'united nations  environment programme'), 'PNUMA');
  assert.equal(nombrePublico(cat, 'CEPAL (ECLAC)'), 'CEPAL');
});
test('no le importan acentos ni guiones', () => {
  const c = armarCatalogo([f('ONU-Habitat', 'Llega por otra fuente', 'ONU', '', 'UN – Habitat')]);
  assert.equal(nombrePublico(c, 'ONU-Hábitat'), 'ONU-Habitat');
  assert.equal(nombrePublico(c, 'ONU - Habitat'), 'ONU-Habitat');
  assert.equal(nombrePublico(c, 'UN-Habitat'), 'ONU-Habitat');
});
test('lista los nombres de la ONU que no calzan con la ficha', () => {
  const v = [{ o: 'PNUMA', to: 'ONU' }, { o: 'UNCTAD', to: 'ONU' }, { o: 'UNCTAD', to: 'ONU' }, { o: 'Fundación X', to: ONG }];
  assert.deepEqual(onuSinFicha(cat, v), ['UNCTAD']);
  assert.deepEqual(onuSinFicha(null, v), []);
});
test('deja igual los nombres que no están en el catálogo', () => assert.equal(nombrePublico(cat, 'Fundación X'), 'Fundación X'));
test('sin catálogo no rompe', () => assert.equal(nombrePublico(null, 'UNEP'), 'UNEP'));
test('guarda los otros nombres para el buscador', () => assert.deepEqual(cat.otros.PNUMA, ['UNEP', 'United Nations Environment Programme']));
test('avisa si falta el tipo', () => assert.match(cat.avisos.join(), /Sin tipo/));
test('avisa si un nombre choca', () => {
  const c = armarCatalogo([f('A', 'En el radar', ONG, '', 'ISA'), f('B', 'En el radar', ONG, '', 'ISA')]);
  assert.equal(nombrePublico(c, 'ISA'), 'A');
  assert.match(c.avisos.join(), /dos organizaciones/);
});
test('si el nuevo viene vacío o incompleto, usa el anterior', () => {
  const viejo = { total: 121 };
  assert.equal(elegirCatalogo(null, viejo), viejo);
  assert.equal(elegirCatalogo({ total: 40 }, viejo), viejo);
  assert.equal(elegirCatalogo({ total: 118 }, viejo).total, 118);
  assert.equal(elegirCatalogo({ total: 121 }, null).total, 121);
  assert.equal(elegirCatalogo({ total: 0 }, null), null);
});
