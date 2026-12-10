import test from 'node:test';
import assert from 'node:assert/strict';
import { linkValido, revisar, vigentes } from './freno.mjs';

test('detiene si Notion no entrega nada', () => assert.match(revisar({ leidas: 0, publicar: 0, antes: 171 }), /ninguna vacante/));
test('detiene si ninguna se puede publicar', () => assert.ok(revisar({ leidas: 1700, publicar: 0, antes: null })));
test('detiene una caída de más de la mitad', () => assert.match(revisar({ leidas: 100, publicar: 80, antes: 171 }), /171 a 80/));
test('deja pasar un día normal', () => assert.equal(revisar({ leidas: 1700, publicar: 171, antes: 171 }), null));
test('deja pasar justo la mitad', () => assert.equal(revisar({ leidas: 1700, publicar: 50, antes: 100 }), null));
test('con pocas publicadas no compara', () => assert.equal(revisar({ leidas: 1700, publicar: 5, antes: 19 }), null));
test('si no pudo leer lo publicado, no bloquea', () => assert.equal(revisar({ leidas: 1700, publicar: 5, antes: null }), null));
test('los cierres normales no cuentan como caída', () => {
  const v = [{ dl: '2026-12-09' }, { dl: '2026-12-10' }, { fd: '2026-11-25' }, { fd: '2026-11-24' }, {}];
  assert.equal(vigentes(v, '2026-12-10', 15).length, 2);
});
test('una lista rota no pasa como vacía', () => assert.throws(() => vigentes(undefined, '2026-12-10', 15)));
test('solo acepta links web', () => {
  assert.ok(linkValido('https://a.org/x'));
  for (const u of ['javascript:alert(1)', '', null, undefined, 'a.org/x']) assert.equal(linkValido(u), false);
});
