import { test } from 'node:test';
import assert from 'node:assert/strict';
import { SCENARIOS, DEFENSE_SCENARIOS, LEVELS } from '../src/scenarios.js';
import { makeVariant, seededRandom } from '../src/generator.js';
import { evaluate } from '../src/evaluate.js';
import { createSim, angleTo, wrap } from '../src/sim.js';

test('les variantes d’attaque gardent la même meilleure option (200 tirages)', () => {
  const rand = seededRandom(42);
  for (let i = 0; i < 200; i++) {
    const base = SCENARIOS[i % SCENARIOS.length];
    const v = makeVariant(base, rand);
    assert.equal(evaluate(v).best.key, v.expect, `${base.id} → ${JSON.stringify(v)}`);
  }
});

test('les variantes changent vraiment la situation (miroir, numéros)', () => {
  const rand = seededRandom(7);
  const base = SCENARIOS[0];
  const seen = new Set();
  for (let i = 0; i < 20; i++) {
    const v = makeVariant(base, rand);
    seen.add(`${Math.sign(v.me.x)}|${v.teammates[0].num}`);
  }
  assert.ok(seen.size >= 4, `trop peu de variété : ${[...seen]}`);
});

test('les variantes de défense restent jouables et cohérentes', () => {
  const rand = seededRandom(3);
  for (const base of DEFENSE_SCENARIOS) {
    const v = makeVariant(base, rand);
    const [kind, num] = v.duty.split(':');
    if (num) assert.ok(v.opponents.some((o) => o.num === Number(num)), `${v.id} : mission vers un joueur absent`);
    for (const t of v.teammates) if (t.mark != null) assert.ok(v.opponents.some((o) => o.num === t.mark), `${v.id} : marquage orphelin`);
    const sim = createSim(v, LEVELS[0], 'R');
    for (let k = 0; k < 600 && !sim.state.over; k++) sim.step(1 / 60, {});
    assert.ok(kind);
  }
});

test('le passeur est toujours devant le joueur, et tous deux regardent dans le bon sens', () => {
  const rand = seededRandom(21);
  for (let i = 0; i < 300; i++) {
    const v = makeVariant(SCENARIOS[i % SCENARIOS.length], rand);
    const { me, actors } = createSim(v, LEVELS.find((l) => l.id === v.level), 'R').state;
    const off = (p) => (Math.abs(wrap(angleTo(me, p) - me.yaw)) * 180) / Math.PI;
    assert.ok(off(actors[0]) < 40 && off({ x: 0, z: 26 }) < 40, `${v.id} : passeur à ${off(actors[0]).toFixed(0)}°`);
  }
});
