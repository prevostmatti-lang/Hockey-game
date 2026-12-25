import { test } from 'node:test';
import assert from 'node:assert/strict';
import { stepPuckFree, collideBodies, rinkEdge, PUCK, POST_X, GOAL_LINE, CAGE, netSkin } from '../src/physics.js';
import { createSim } from '../src/sim.js';
import { SCENARIOS, DEFENSE_SCENARIOS, LEVELS } from '../src/scenarios.js';
import { seededRandom } from '../src/generator.js';

const puck = (o) => ({ x: 0, y: 0.02, z: 0, vx: 0, vz: 0, vy: 0, ...o });
const run = (p, sec, dt = 1 / 60, hits = []) => {
  for (let i = 0; i < sec / dt; i++) stepPuckFree(p, dt, null, (kind, v) => hits.push({ kind, v }));
  return hits;
};
const level = (s) => LEVELS.find((l) => l.id === s.level);

test('palet : il glisse loin sur la glace et ralentit doucement', () => {
  const p = puck({ z: -20, vz: 10 });
  run(p, 2);
  assert.ok(p.z > -2.5 && p.z < 0, `z = ${p.z.toFixed(1)}`);
  assert.ok(p.vz > 7 && p.vz < 9);
});

test('palet : rebond sur la bande, il perd de la vitesse et repart de l’autre côté', () => {
  const p = puck({ x: 10, vx: 10, vz: 5 });
  const hits = run(p, 0.6);
  assert.ok(hits.some((h) => h.kind === 'board'));
  assert.ok(p.vx < -4 && p.vx > -6.5, `vx = ${p.vx.toFixed(1)}`);
  assert.ok(p.vz > 3 && p.vz < 5, 'il garde l’essentiel de sa vitesse le long de la bande');
});

test('palet : jamais hors de la patinoire, même à 110 km/h et avec une image lente', () => {
  const rand = seededRandom(4);
  for (let i = 0; i < 300; i++) {
    const a = rand() * Math.PI * 2;
    const p = puck({ x: (rand() - 0.5) * 20, z: (rand() - 0.5) * 50, vx: Math.sin(a) * 30, vz: Math.cos(a) * 30, vy: rand() * 4 });
    for (let k = 0; k < 60; k++) {
      stepPuckFree(p, 0.05);
      assert.ok(rinkEdge(p.x, p.z).gap > 0 && p.y >= 0.02 && Number.isFinite(p.x + p.y + p.z));
    }
  }
});

test('palet : le poteau le renvoie, la barre aussi', () => {
  const p = puck({ x: POST_X + 0.03, z: 20, vz: 20 });
  const hits = run(p, 0.5);
  assert.ok(hits.some((h) => h.kind === 'post'), 'poteau touché');
  assert.ok(p.vz < 0 && !p.inNet);
  const b = puck({ y: 1.25, z: 25, vz: 20 });
  assert.ok(run(b, 0.1).some((h) => h.kind === 'post'), 'barre touchée');
});

test('palet : dans la cage, le filet l’arrête', () => {
  const p = puck({ x: 0.3, z: 22, vz: 22 });
  run(p, 1.5);
  assert.equal(p.inNet, 1);
  assert.ok(p.z > GOAL_LINE && p.z < GOAL_LINE + CAGE.deep);
  assert.ok(Math.hypot(p.vx, p.vz) < 1.5);
});

test('choc entre deux joueurs : la quantité de mouvement est conservée, l’élan est partagé', () => {
  const a = { x: 0, z: 0, vx: 0, vz: 4 };
  const b = { x: 0.1, z: 0.7, vx: 0, vz: 0 };
  const hit = collideBodies(a, b, 0.8);
  assert.ok(hit > 3);
  assert.ok(Math.abs(a.vz + b.vz - 4) < 1e-9 && Math.abs(a.vx + b.vx) < 1e-9);
  assert.ok(b.vz > 1.5 && a.vz < 2.5, 'celui qui est touché est emporté, l’autre est freiné');
});

test('patineurs : jamais de changement de vitesse instantané (hors choc)', () => {
  for (const s of [...SCENARIOS, ...DEFENSE_SCENARIOS]) {
    const sim = createSim(s, level(s), 'R', seededRandom(2));
    const st = sim.state;
    sim.step(1 / 60, {});
    let prev = st.actors.map((a) => ({ vx: a.vx, vz: a.vz, started: a.launched }));
    for (let i = 0; i < 300 && !st.over; i++) {
      const n = st.events.length;
      sim.step(1 / 60, {});
      const all = [st.me, ...st.actors];
      const alone = (a) => all.every((o) => o === a || Math.hypot(o.x - a.x, o.z - a.z) > 1) && rinkEdge(a.x, a.z).gap > 0.8;
      st.actors.forEach((a, k) => {
        const acc = Math.hypot(a.vx - prev[k].vx, a.vz - prev[k].vz) * 60;
        if (!a.goalie && prev[k].started && alone(a) && st.events.length === n) assert.ok(acc < 13, `${s.id} n°${a.num} : ${acc.toFixed(0)} m/s²`);
      });
      prev = st.actors.map((a) => ({ vx: a.vx, vz: a.vz, started: a.launched }));
    }
  }
});

test('virage à pleine vitesse : l’élan dérape un peu, puis les carres accrochent', () => {
  const s = SCENARIOS.find((x) => x.id === 'u9-2');
  const sim = createSim(s, level(s), 'R', seededRandom(1));
  const me = sim.state.me;
  sim.state.passDone = true; // sans palet : on tourne plus serré
  for (let i = 0; i < 90; i++) sim.step(1 / 60, { skate: true });
  let slip = 0;
  for (let i = 0; i < 30; i++) {
    sim.step(1 / 60, { skate: true, turn: 1 });
    slip = Math.max(slip, Math.abs(me.side));
  }
  assert.ok(slip > 0.2 && slip < 2, `dérapage ${slip.toFixed(2)} m/s`);
  assert.ok(me.speed > 3.8, `un virage sur les carres garde la vitesse (${me.speed.toFixed(1)})`);
  for (let i = 0; i < 20; i++) sim.step(1 / 60, { skate: true });
  assert.ok(Math.abs(me.side) < 0.05);
});

test('même résultat sur un téléphone lent (20 images/s) et rapide (60 images/s)', () => {
  const s = SCENARIOS.find((x) => x.id === 'u9-2');
  const go = (dt) => {
    const sim = createSim(s, level(s), 'R', seededRandom(1));
    for (let i = 0; i < Math.round(3 / dt); i++) sim.step(dt, { skate: true, turn: 0.4 });
    return sim.state;
  };
  const a = go(1 / 60);
  const b = go(1 / 20);
  assert.ok(Math.hypot(a.me.x - b.me.x, a.me.z - b.me.z) < 0.01);
  assert.ok(Math.hypot(a.puck.x - b.puck.x, a.puck.z - b.puck.z) < 0.01);
});

test('un but reste un but : le palet s’arrête dans la cage dessinée, le filet plie sans craquer', () => {
  const rand = seededRandom(9);
  let goals = 0;
  for (let i = 0; i < 700; i++) {
    const v = 8 + rand() * 24;
    const p = puck({ x: (rand() - 0.5) * 16, z: GOAL_LINE - 3 - rand() * 12 });
    const [tx, ty] = [(rand() - 0.5) * 1.8, rand() * 1.2];
    const t = Math.hypot(tx - p.x, GOAL_LINE - p.z) / v;
    Object.assign(p, { vx: (tx - p.x) / t, vz: (GOAL_LINE - p.z) / t, vy: ty < 0.2 ? 0 : ty / t + 4.9 * t });
    for (let k = 0; k < 150; k++) {
      stepPuckFree(p, 1 / 60);
      if (!p.inNet) continue;
      assert.ok(p.z > GOAL_LINE - 0.01, 'jamais ressorti par devant');
      const d = netSkin(p.x, p.y, p.z - GOAL_LINE).d;
      assert.ok(d < 0.3, `filet étiré de ${d.toFixed(2)} m`);
      if (k > 140) assert.ok(d < 0.01, `posé hors du filet (${d.toFixed(2)} m)`);
    }
    goals += p.inNet ? 1 : 0;
  }
  assert.ok(goals > 300, `${goals} buts`);
});
