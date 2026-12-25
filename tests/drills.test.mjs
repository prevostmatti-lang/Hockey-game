import { test } from 'node:test';
import assert from 'node:assert/strict';
import { SCENARIOS, DEFENSE_SCENARIOS } from '../src/scenarios.js';
import { PLAYS, SUPPORT_PLAYS } from '../src/plays.js';
import { buildSoutien, buildDuel, buildMarquage, buildArret, judgeArret } from '../src/drills.js';
import { evaluate, finalPos, distToSegment } from '../src/evaluate.js';
import { makeVariant, seededRandom } from '../src/generator.js';
import { rinkEdge } from '../src/physics.js';

const D = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const LEVELS = ['U9', 'U11', 'U13'];

test('schémas de jeu : la réponse attendue est nettement la meilleure, sans hors-jeu, dans toutes les variantes', () => {
  const rand = seededRandom(11);
  for (const p of PLAYS) {
    for (let i = 0; i < 12; i++) {
      const v = i ? makeVariant(p, rand) : p;
      const { best, options } = evaluate(v);
      const list = options.map((o) => `${o.key} ${o.score} ${o.reason}`).join(', ');
      assert.equal(best.key, v.expect, `${p.id} : ${list}`);
      for (const o of options) if (o !== best) assert.ok(best.score - o.score >= 10, `${p.id} : ${list}`);
      const all = [v.me, ...v.teammates, ...v.opponents].flatMap((a) => [a, finalPos(a)]);
      for (const a of all) assert.ok(rinkEdge(a.x, a.z).gap > 0.8, `${p.id} : joueur dans la bande (${a.x.toFixed(1)}, ${a.z.toFixed(1)})`);
      if (v.me.z < 7.5) for (const m of v.teammates) assert.ok(Math.max(m.z, finalPos(m).z) <= 7.5, `${p.id} : hors-jeu`);
    }
  }
  for (const l of LEVELS) assert.ok(PLAYS.filter((p) => p.level === l).length >= 7);
  const themes = PLAYS.filter((p) => p.level === 'U13').map((p) => p.theme);
  for (const t of ['Sortie de zone', 'Contre-attaque', 'Entrée de zone', 'Cyclique', 'Permutation']) assert.ok(themes.includes(t), t);
});

test('« Lis le jeu » : la bonne place est libre et visible du porteur, les mauvaises ont un vrai défaut', () => {
  const rand = seededRandom(5);
  for (const p of SUPPORT_PLAYS) {
    for (let i = 0; i < 10; i++) {
      const s = buildSoutien(rand, p);
      const c = s.carrier.to;
      const opps = s.scn.opponents.filter((o) => !o.goalie).map(finalPos);
      const mates = s.scn.teammates.map(finalPos);
      const name = `${p.level} ${p.theme} ${p.role || ''}`;
      const lane = (q) => Math.min(...opps.map((o) => distToSegment(o, c, q).dist));
      const offside = (q) => c.z < 7.5 && q.z > 7.5;
      const good = s.options.find((o) => o.ok);
      assert.equal(s.options.filter((o) => o.ok).length, 1);
      assert.ok(lane(good) > 1.6, `${name} : bonne passe coupée (${lane(good).toFixed(1)})`);
      assert.ok(Math.min(...opps.map((o) => D(o, good))) > 2.8, `${name} : bonne place marquée`);
      assert.ok(Math.min(99, ...mates.map((m) => D(m, good))) > 4 && !offside(good), `${name} : bonne place occupée`);
      for (const o of s.options) {
        assert.ok(rinkEdge(o.x, o.z).gap > 0.8, `${name} : place hors glace`);
        for (const q of s.options) if (q !== o) assert.ok(D(o, q) > 3, `${name} : deux places trop proches`);
        if (o.ok) continue;
        const flaw = lane(o) < 1.3 || offside(o) || D(o, c) < 3.6 || mates.some((m) => D(m, o) < 2.6);
        assert.ok(flaw, `${name} : « ${o.why} » mais la place est bonne (couloir ${lane(o).toFixed(1)}, porteur ${D(o, c).toFixed(1)})`);
        if (o.why.includes('coupe')) assert.ok(lane(o) < 1.6, `${name} : « ${o.why} » mais la ligne est libre (${lane(o).toFixed(1)})`);
        if (o.why.includes('hors-jeu')) assert.ok(offside(o));
      }
      assert.ok(![...s.scn.teammates, ...s.scn.opponents].some((a) => a.num === s.carrierNum), 'numéro du porteur unique');
    }
  }
});

test('« Arrêt sur image » : une bonne option n’est jamais comptée fausse, une ligne coupée jamais comptée bonne', () => {
  const rand = seededRandom(8);
  for (const base of [...SCENARIOS, ...PLAYS]) {
    for (let i = 0; i < 20; i++) {
      const stop = i % 2 === 1;
      const tr = buildArret(base, rand, stop);
      for (const o of tr.ev.options) assert.equal(judgeArret(tr, o.key).ok, o.score >= 60, `${base.id} ${o.key} ${o.score}`);
      const planned = tr.ev.options.find((o) => o.key === tr.scn.expect);
      assert.equal(judgeArret(tr, tr.scn.expect).ok, !stop, `${base.id} : ${planned.reason}`);
      assert.equal(judgeArret(tr, 'keep').ok, stop, base.id);
    }
  }
});

test('« Lis le jeu » : duel et marquage', () => {
  const rand = seededRandom(5);
  assert.equal(buildDuel(rand).options.filter((o) => o.ok).length, 1);
  const markPool = DEFENSE_SCENARIOS.filter((x) => String(x.duty).startsWith('mark'));
  for (let i = 0; i < 30; i++) {
    const m = buildMarquage(rand, markPool);
    assert.ok(m.opps.some((o) => o.num === m.answerNum), 'le joueur à surveiller existe');
  }
});
