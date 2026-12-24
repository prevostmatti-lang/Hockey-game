import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createSim } from '../src/sim.js';
import { LEVELS, SCENARIOS } from '../src/scenarios.js';
import { seededRandom, randomScene } from '../src/generator.js';
import { evaluate } from '../src/evaluate.js';

const DT = 1 / 60;
/** Le joueur reçoit le palet à `D` mètres du but, sous l'angle `ang`. */
function shooter(lv, D, ang, seed) {
  const me = { x: Math.sin(ang) * D, z: 26 - Math.cos(ang) * D };
  const sim = createSim({ mode: 'attack', me, passer: { num: 4, x: me.x > 0 ? -8 : 8, z: 9 }, teammates: [], opponents: [{ goalie: true, x: 0, z: 25.2 }] }, lv, 'R', seededRandom(seed));
  for (let i = 0; i < 360 && sim.state.puck.owner !== sim.state.me; i++) sim.step(DT, {});
  for (let i = 0; i < 25; i++) sim.step(DT, {});
  return sim;
}
const openIds = (sim) => sim.zones().filter((z) => z.open).map((z) => z.id);

test('Trous du gardien : partout dans la cage, pas surtout dans les lucarnes', () => {
  for (const lv of LEVELS) {
    const n = { HG: 0, HD: 0, BG: 0, BD: 0, J: 0 };
    let total = 0;
    for (const D of [6, 8, 10, 13]) for (let k = 0; k < 30; k++) for (const id of openIds(shooter(lv, D, (k / 29 - 0.5) * 1.2, k * 7 + D))) (n[id]++, total++);
    assert.ok((n.HG + n.HD) / total < 0.52, `${lv.id} : ${Math.round((100 * (n.HG + n.HD)) / total)} % de lucarnes`);
    for (const id in n) assert.ok(n[id] / total > 0.08, `${lv.id} : ${id} trop rare`);
  }
});

test('Attendre pendant la visée en glissant : les trous du début se referment', () => {
  for (const lv of LEVELS) {
    let before = 0;
    let after = 0;
    for (let k = 0; k < 40; k++) {
      const sim = shooter(lv, 13, (k / 39 - 0.5) * 0.8, k + 1);
      const first = openIds(sim);
      for (let i = 0; i < lv.shotTime * lv.aimSlow * 60 * 0.25; i++) sim.step(DT, { skate: true, throttle: 0.8, load: true });
      const quick = openIds(sim);
      for (let i = 0; i < lv.shotTime * lv.aimSlow * 60 * 0.75; i++) sim.step(DT, { skate: true, throttle: 0.8, load: true });
      const late = openIds(sim);
      before += first.filter((id) => quick.includes(id)).length / Math.max(1, first.length);
      after += first.filter((id) => late.includes(id)).length / Math.max(1, first.length);
    }
    assert.ok(before / 40 > 0.75, `${lv.id} : on a le temps de voir les trous (${(before / 40).toFixed(2)})`);
    assert.ok(after < before - 4, `${lv.id} : ils se referment (${(before / 40).toFixed(2)} → ${(after / 40).toFixed(2)})`);
  }
});

test('Coéquipier marqué : il se démarque en patinant, sans hors-jeu', () => {
  for (const id of ['u9-2', 'u9-3']) {
    let free = 0;
    for (let seed = 1; seed <= 10; seed++) {
      const sim = createSim(SCENARIOS.find((x) => x.id === id), LEVELS[0], 'R', seededRandom(seed));
      const st = sim.state;
      for (let i = 0; i < 360 && st.puck.owner !== st.me; i++) sim.step(DT, {});
      let was = false;
      for (let i = 0; i < 300 && !st.over; i++) {
        sim.step(DT, {});
        was ||= st.actors.some((a) => a.role === 'support' && a.free);
      }
      free += was;
      assert.notEqual(st.over?.type, 'offside');
    }
    assert.ok(free >= 7, `${id} : libre ${free}/10`);
  }
});

test('Situations inventées : bonne réponse nette, pas de hors-jeu, variées', () => {
  const rand = seededRandom(8);
  for (const lv of ['U9', 'U11', 'U13'])
    for (const want of ['skate', 'pass', 'shoot']) {
      const seen = new Set();
      for (let i = 0; i < 25; i++) {
        const s = randomScene(lv, want, rand);
        assert.ok(s, `${lv} ${want}`);
        assert.equal(evaluate(s).best.type, want);
        if (s.me.z < 7.5) for (const m of s.teammates) assert.ok(m.z <= 7.2 && m.to.z <= 7.2, 'hors-jeu');
        seen.add(`${Math.round(s.me.x / 2)},${Math.round(s.me.z / 2)},${Math.round(s.teammates[0].to.x / 3)}`);
      }
      assert.ok(seen.size >= 18, `${lv} ${want} : ${seen.size} situations différentes`);
    }
});
