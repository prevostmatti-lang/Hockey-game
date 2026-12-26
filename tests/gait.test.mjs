import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { CROSS, GAIT, loop } from '../src/gait.js';

const foot = (leg, u) => ({ x: loop(leg.x, u), y: loop(leg.y, u), z: loop(leg.z, u) });

test('croisé : le patin extérieur passe par-dessus et devant, sans toucher l’autre', () => {
  let crossed = 0;
  for (let i = 0; i < 200; i++) {
    const u = i / 200;
    const o = foot(CROSS.out, u);
    const n = foot(CROSS.in, u + 0.5);
    // un patin : 8 cm de large, 28 cm de long
    assert.ok(Math.abs(o.x - n.x) > 0.08 || Math.abs(o.z - n.z) > 0.28, `les patins se touchent à ${u}`);
    assert.ok(Math.min(o.y, n.y) < 0.02, `aucun patin sur la glace à ${u}`);
    if (o.x > n.x) {
      crossed++;
      assert.ok(o.z > n.z, `il croise par derrière à ${u}`);
    }
  }
  assert.ok(crossed > 60, `jambes croisées trop peu de temps : ${crossed / 2} %`);
});

test('foulée et croisé : mêmes nombres dans l’essai Unity', () => {
  const cs = readFileSync(new URL('../unity/Assets/Scripts/Skater.cs', import.meta.url), 'utf8');
  for (const [name, leg] of [['Stride', GAIT], ['Outer', CROSS.out], ['Inner', CROSS.in]]) {
    const rows = cs.split(`${name} = {`)[1].split('};')[0].match(/\{[^}]+\}/g).map((r) => r.match(/-?[\d.]+(?=f|,|\s)/g).map(Number));
    assert.deepEqual(rows, [leg.x, leg.z, leg.y]);
  }
});
