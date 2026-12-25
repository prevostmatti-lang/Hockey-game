import { test } from 'node:test';
import assert from 'node:assert/strict';
import { SCENARIOS, LEVELS } from '../src/scenarios.js';
import { createSim } from '../src/sim.js';

const DT = 1 / 60;
const scn = SCENARIOS.find((s) => s.id === 'u9-1');

/** Joueur lancé vers la cage avec le palet, un seul défenseur devant lui ; `turns` = virages successifs. */
function play(level, turns, { gap = 5, z = 5, luck = 0, yaw = 0 } = {}) {
  const sim = createSim(scn, level, 'R', () => luck); // luck = 0 : l'adversaire mord toujours, 0,99 : jamais
  const s = sim.state;
  for (let i = 0; i < 400 && s.puck.owner !== s.me; i++) sim.step(DT, {});
  const foe = s.actors.find((a) => a.role === 'presser');
  for (const a of s.actors) if (a !== foe && !a.goalie) Object.assign(a, { x: -11, z: -20, vx: 0, vz: 0 });
  Object.assign(s.me, { x: 0, z, yaw, turnV: 0, speed: 4.5, side: 0 });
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
    for (const k of [-1, 1]) assert.equal(play(level, [[k, 3]], { yaw: k * 3 }).feints.length, 0, 'tourner en rond devant lui non plus');
  });
}

test('devant la cage, le gardien part du mauvais côté et ouvre l’autre', () => {
  const level = LEVELS[1];
  const { s, feints } = play(level, [[-1, 0.35], [1, 0.45]], { z: 15, gap: -9 });
  assert.ok(feints.some((e) => e.goalie), 'gardien pas feinté');
  const g = s.goalie;
  assert.ok(g.style.now.push && g.style.now.shade * g.beatDir.x > 0, 'il pousse du mauvais côté : l’autre s’ouvre');
  assert.ok(g.beatDir.x > 0, 'le gardien doit partir du côté de la feinte');
});

test('une feinte ne marche pas à tous les coups', () => {
  const sharp = [[1, 0.35], [-1, 0.45]];
  const rate = (level, turns) => {
    let ok = 0;
    for (let i = 0; i < 20; i++) ok += play(level, turns, { luck: (i + 0.5) / 20 }).feints.length ? 1 : 0;
    return ok / 20;
  };
  const [u9, u11, u13] = LEVELS.map((l) => rate(l, sharp));
  assert.ok(u9 > u11 && u11 > u13, `plus dur en grandissant : ${u9} ${u11} ${u13}`);
  assert.ok(u9 <= 0.9 && u13 >= 0.25, `${u9} ${u13}`);
});

test('en répétant, l’adversaire se méfie', () => {
  // La même chance suffit la première fois, plus la deuxième.
  const level = LEVELS[1];
  const luck = 0.45;
  assert.equal(play(level, [[1, 0.35], [-1, 0.45]], { luck }).feints.length, 1);
  const { foe } = play(level, [[1, 0.35], [-1, 0.45], [0, 1.2]], { luck });
  assert.equal(foe.tricks, 1);
  assert.ok(level.bite * 1.2 * 0.6 < luck, 'une feinte parfaite répétée ne passe plus avec cette chance');
});
