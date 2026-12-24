import { test } from 'node:test';
import assert from 'node:assert/strict';
import { SCENARIOS, LEVELS } from '../src/scenarios.js';
import { createSim } from '../src/sim.js';

const DT = 1 / 60;
const scn = SCENARIOS.find((s) => s.id === 'u9-1');

/** Joueur lancé vers la cage avec le palet, un seul défenseur devant lui ; `turns` = virages successifs. */
function play(level, turns, { gap = 5, z = 5 } = {}) {
  const sim = createSim(scn, level, 'R', () => 0.5);
  const s = sim.state;
  for (let i = 0; i < 400 && s.puck.owner !== s.me; i++) sim.step(DT, {});
  const foe = s.actors.find((a) => a.role === 'presser');
  for (const a of s.actors) if (a !== foe && !a.goalie) Object.assign(a, { x: -11, z: -20, vx: 0, vz: 0 });
  Object.assign(s.me, { x: 0, z, yaw: 0, speed: 4.5, side: 0 });
  Object.assign(foe, { x: 0, z: z + gap, vx: 0, vz: 0 });
  for (const [turn, time] of turns) for (let i = 0; i < time / DT && !s.over; i++) sim.step(DT, { skate: true, turn });
  return { s, foe, feints: s.events.filter((e) => e.type === 'feint') };
}

for (const level of LEVELS) {
  test(`${level.id} : gauche puis droite met le défenseur à contre-pied, dans les deux sens`, () => {
    for (const k of [-1, 1]) {
      const { s, foe, feints } = play(level, [[k, 0.35], [-k, 0.45]]);
      assert.ok(feints.some((e) => !e.goalie), `pas de feinte (sens ${k})`);
      assert.ok(foe.beat > 0);
      // Il part du côté de la feinte (un virage positif va vers x négatif), et ne vole pas le palet.
      assert.ok(foe.beatDir.x * k < 0, 'il doit partir du côté de la feinte');
      assert.equal(s.puck.owner, s.me);
    }
  });
  test(`${level.id} : tout droit, ou un seul virage, n'est pas une feinte`, () => {
    assert.equal(play(level, [[0, 0.9]]).feints.length, 0);
    assert.equal(play(level, [[1, 0.8]]).feints.length, 0);
    assert.equal(play(level, [[0.3, 0.2], [-0.3, 0.2], [0.3, 0.2], [-0.3, 0.2]]).feints.length, 0, 'un pouce qui tremble ne compte pas');
  });
}

test('devant la cage, le gardien part du mauvais côté et ouvre l’autre', () => {
  const level = LEVELS[1];
  const { s, feints } = play(level, [[-1, 0.35], [1, 0.45]], { z: 15, gap: -9 });
  assert.ok(feints.some((e) => e.goalie), 'gardien pas feinté');
  const g = s.goalie;
  assert.equal(g.style.open.length, 2);
  assert.ok(g.beatDir.x > 0, 'le gardien doit partir du côté de la feinte');
});
