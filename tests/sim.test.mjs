import { test } from 'node:test';
import assert from 'node:assert/strict';
import { SCENARIOS, LEVELS } from '../src/scenarios.js';
import { createSim, angleTo, thumbTurn } from '../src/sim.js';
import { seededRandom, makeVariant } from '../src/generator.js';

const U9 = LEVELS.find((l) => l.id === 'U9');
const U11 = LEVELS.find((l) => l.id === 'U11');
const scn = (id) => SCENARIOS.find((s) => s.id === id);
const DT = 1 / 60;

function run(sim, seconds, input = {}) {
  for (let i = 0; i < seconds / DT && !sim.state.over; i++) sim.step(DT, input);
}
function waitPuck(sim, max = 6) {
  for (let i = 0; i < max / DT && sim.state.puck.owner !== sim.state.me && !sim.state.over; i++) sim.step(DT, {});
  assert.equal(sim.state.puck.owner, sim.state.me, 'le joueur doit recevoir la passe');
  sim.state.me.yaw = angleTo(sim.state.me, { x: 0, z: 26 }); // il se tourne vers le but
}
function runUntilOver(sim, max = 8) {
  for (let i = 0; i < max / DT && !sim.state.over; i++) sim.step(DT, {});
  return sim.state.over;
}

test('le joueur reçoit la passe du passeur', () => {
  for (const s of SCENARIOS) {
    const sim = createSim(s, U9, 'R');
    waitPuck(sim);
  }
});

test('passe au coéquipier démarqué : il la reçoit (u9-1)', () => {
  const sim = createSim(scn('u9-1'), U9, 'R', () => 0.5);
  waitPuck(sim);
  const mate = sim.state.actors.find((a) => a.num === 9);
  const info = sim.release(angleTo(sim.blade(sim.state.me), mate), 0.4);
  assert.equal(info.chosen.key, 'pass:9');
  assert.equal(info.grade, 2);
  for (let i = 0; i < 3 / DT && sim.state.puck.owner !== mate && !sim.state.over; i++) sim.step(DT, {});
  assert.equal(sim.state.puck.owner, mate);
});

test('2 contre 1 : la passe au n°19 mène souvent à un but (u11-1)', async () => {
  const { seededRandom } = await import('../src/generator.js');
  let goals = 0;
  for (let seed = 1; seed <= 20; seed++) {
    const sim = createSim(scn('u11-1'), U11, 'R', seededRandom(seed));
    waitPuck(sim);
    run(sim, 0.8); // le défenseur s'approche
    const mate = sim.state.actors.find((a) => a.num === 19);
    sim.release(angleTo(sim.blade(sim.state.me), mate), 0.5);
    if (runUntilOver(sim)?.type === 'goal') goals += 1;
  }
  assert.ok(goals >= 8, `${goals} buts sur 20`);
});

test('tir dans une cible : verte (ouverte) = but, rouge (couverte) = arrêt (u9-3)', async () => {
  const { seededRandom } = await import('../src/generator.js');
  let openGoals = 0;
  let coveredSaves = 0;
  for (let seed = 1; seed <= 10; seed++) {
    for (const wantOpen of [true, false]) {
      const sim = createSim(scn('u9-3'), U9, 'R', seededRandom(seed));
      waitPuck(sim);
      const zones = sim.zones();
      const z = zones.find((x) => x.open === wantOpen);
      if (!z) continue;
      const info = sim.release(0, 0.6, { zone: z.id });
      assert.ok(info.isShot && info.zone === z.id);
      const over = runUntilOver(sim);
      if (wantOpen && over?.type === 'goal') openGoals += 1;
      // Un arrêt peut donner un rebond : le gardien a bien repoussé le tir, le palet est libre.
      const stopped = over?.type === 'save' || sim.state.events.some((e) => e.type === 'rebound');
      if (!wantOpen && stopped) coveredSaves += 1;
    }
  }
  assert.ok(openGoals >= 7, `cibles vertes : ${openGoals} buts sur 10`);
  assert.ok(coveredSaves >= 7, `cibles rouges : ${coveredSaves} arrêts sur 10`);
});

test('gardien en papillon près du but : le bas est fermé, les coins hauts sont ouverts', async () => {
  const { zoneStatus } = await import('../src/sim.js');
  const z = Object.fromEntries(zoneStatus({ x: 0, butterfly: true }).map((x) => [x.id, x.open]));
  assert.deepEqual(z, { HG: true, HD: true, BG: false, BD: false, J: false });
  const st = Object.fromEntries(zoneStatus({ x: 0, butterfly: false }).map((x) => [x.id, x.open]));
  assert.equal(st.J, true, 'debout : entre les jambières ouvert');
});

test('passe levée : elle passe au-dessus des crosses', async () => {
  const sim = createSim(scn('u9-1'), U9, 'R', () => 0.5);
  waitPuck(sim);
  const mate = sim.state.actors.find((a) => a.num === 9);
  const info = sim.release(angleTo(sim.blade(sim.state.me), mate), 0.5, { lifted: true });
  assert.ok(info.lifted);
  let maxY = 0;
  for (let i = 0; i < 30; i++) {
    sim.step(DT, {});
    maxY = Math.max(maxY, sim.state.puck.y);
  }
  assert.ok(maxY > 0.35, `hauteur max ${maxY.toFixed(2)} m`);
});

test('rester immobile avec le palet face au défenseur : il le prend (u9-1)', () => {
  const sim = createSim(scn('u9-1'), U9, 'R');
  waitPuck(sim);
  const over = runUntilOver(sim, 15);
  assert.equal(over?.type, 'stolen');
});

test('passe en revers : moins forte que le coup droit', () => {
  const mk = (hand) => {
    const sim = createSim(scn('u9-1'), U9, hand, () => 0.5);
    waitPuck(sim);
    const me = sim.state.me;
    // Passe à 60° sur la droite du joueur
    return sim.release(me.yaw - 1.05, 0.5);
  };
  // Passe vers la droite : revers pour un droitier (palette à droite, coup droit vers la gauche),
  // coup droit pour un gaucher.
  const right = mk('R');
  const left = mk('L');
  assert.equal(right.backhand, true);
  assert.equal(left.backhand, false);
  assert.ok(right.speed < left.speed);
});

test('patiner : le doigt appuyé fait avancer, le glissement fait tourner', () => {
  const sim = createSim(scn('u9-2'), U9, 'R');
  const me = sim.state.me;
  const z0 = me.z;
  const yaw0 = me.yaw;
  run(sim, 1, { skate: true, turn: 0 });
  assert.ok(me.z > z0 + 2, 'le joueur avance vers le but');
  run(sim, 0.5, { skate: true, turn: 1 });
  assert.ok(me.yaw < yaw0 - 0.5, 'glisser à droite tourne à droite');
});

test('autant de joueurs droitiers que gauchers dans chaque équipe et sur la glace', async () => {
  const { DEFENSE_SCENARIOS } = await import('../src/scenarios.js');
  for (const s of [...SCENARIOS, ...DEFENSE_SCENARIOS]) {
    const sim = createSim(s, U9, 'R');
    const skaters = sim.state.actors.filter((a) => !a.goalie);
    const gap = (list) => Math.abs(list.filter((a) => a.hand === 'R').length - list.filter((a) => a.hand === 'L').length);
    for (const team of [true, false]) assert.ok(gap(skaters.filter((a) => a.team === team)) <= 1, `${s.id} équipe ${team}`);
    assert.ok(gap(skaters) <= 1, `${s.id} sur la glace`);
  }
});

test('rotation : douce au début, franche ensuite, demi-tour en moins de 2 s pouce à fond', async () => {
  const { turnRate } = await import('../src/sim.js');
  assert.ok(turnRate(0.3) < 0.5, 'petit écart = rotation douce');
  assert.ok(turnRate(0.6) < turnRate(1) / 2, 'la rotation accélère vers 90°');
  assert.equal(thumbTurn(3, -60), 0, 'pouce presque droit = tout droit');
  assert.ok(Math.abs(thumbTurn(33, -33) - thumbTurn(90, -90)) < 1e-9, 'seule la direction compte au-delà du rond');
  const sim = createSim(scn('u9-2'), U9, 'R');
  const yaw0 = sim.state.me.yaw;
  let t = 0;
  while (Math.abs(Math.atan2(Math.sin(sim.state.me.yaw - yaw0), Math.cos(sim.state.me.yaw - yaw0))) < Math.PI * 0.97 && t < 3) {
    sim.step(DT, { skate: true, turn: 1 });
    t += DT;
  }
  assert.ok(t < 2, `demi-tour en ${t.toFixed(2)} s`);
});

test('la cage n’apparaît que pour un swipe vers le but, pas pour une passe', () => {
  for (const id of ['u9-3', 'u13-1', 'u11-1']) {
    const s = scn(id);
    const lv = { U9, U11 }[s.level] || U9;
    const sim = createSim(s, lv, 'R', () => 0.5);
    waitPuck(sim);
    const from = sim.blade(sim.state.me);
    assert.ok(sim.wouldShoot(angleTo(from, { x: 0, z: 26 })), `${id} : swipe vers le but = tir`);
    for (const m of sim.state.actors.filter((a) => a.team && a.role !== 'passer')) {
      assert.ok(!sim.wouldShoot(angleTo(from, m)), `${id} : swipe vers le n°${m.num} = passe`);
    }
    assert.ok(!sim.wouldShoot(angleTo(from, { x: 0, z: 26 }) + 0.6), `${id} : swipe à côté = pas de cage`);
  }
});

test('une-deux : passer puis se démarquer vers le but, le coéquipier rend le palet (u9-1)', () => {
  const sim = createSim(scn('u9-1'), U9, 'R', () => 0.5);
  waitPuck(sim);
  const st = sim.state;
  const mate = st.actors.find((a) => a.num === 9);
  sim.release(angleTo(sim.blade(st.me), mate), 0.4);
  // le joueur fonce vers le but, du côté libre
  let back = false;
  for (let i = 0; i < 6 / DT && !st.over; i++) {
    const tgt = { x: 2, z: 18 };
    const turn = Math.max(-1, Math.min(1, -Math.atan2(Math.sin(angleTo(st.me, tgt) - st.me.yaw), Math.cos(angleTo(st.me, tgt) - st.me.yaw)) * 2));
    sim.step(DT, { skate: true, turn });
    if (st.returned && st.puck.owner === st.me) {
      back = true;
      break;
    }
  }
  assert.ok(back, 'le n°9 a rendu le palet');
});

test('une-deux : si le joueur reste immobile et marqué, le coéquipier ne rend pas le palet', () => {
  const sim = createSim(scn('u9-1'), U9, 'R', () => 0.5);
  waitPuck(sim);
  const st = sim.state;
  const mate = st.actors.find((a) => a.num === 9);
  sim.release(angleTo(sim.blade(st.me), mate), 0.4);
  for (let i = 0; i < 1.5 / DT && !st.over; i++) sim.step(DT, {});
  assert.ok(!st.returned, 'pas de une-deux sans se démarquer');
});

test('changement de sens avant ↔ arrière quasi immédiat', () => {
  const sim = createSim(scn('u9-2'), U9, 'R');
  const me = sim.state.me;
  for (let i = 0; i < 1 / DT; i++) sim.step(DT, { back: true });
  assert.ok(me.speed < -2);
  let t = 0;
  while (me.speed < 0 && t < 2) {
    sim.step(DT, { skate: true });
    t += DT;
  }
  assert.ok(t < 0.3, `repart en avant en ${t.toFixed(2)} s`);
});

test('hors-jeu : les coéquipiers attendent le palet à la ligne bleue, et entrer avant lui est sifflé', async () => {
  const { SCENARIOS: ALL, DEFENSE_SCENARIOS } = await import('../src/scenarios.js');
  // Aucune situation ne démarre en hors-jeu à la décision (positions finales)
  for (const s of ALL) {
    if (s.me.z < 7.5) for (const t of s.teammates) assert.ok((t.to || t).z <= 7.5, `${s.id} : n°${t.num} hors-jeu`);
  }
  // Le joueur qui entre seul dans la zone avant le palet porté par un coéquipier : hors-jeu
  const sim = createSim(scn('u11-3'), U11, 'R', () => 0.5);
  waitPuck(sim);
  const mate = sim.state.actors.find((a) => a.num === 4);
  sim.release(angleTo(sim.blade(sim.state.me), mate), 0.4);
  for (let i = 0; i < 2 / DT && sim.state.puck.owner !== mate; i++) sim.step(DT, {});
  // je fonce dans la zone pendant que le n°4 a le palet en zone neutre
  sim.state.me.x = 0; sim.state.me.z = 10;
  Object.assign(sim.state.puck, { owner: null, x: -11, z: 6.5, vx: 0, vz: 6, team: true, releasedBy: mate, releaseT: sim.state.t, shot: false });
  for (let i = 0; i < 1 / DT && !sim.state.over; i++) sim.step(DT, {});
  assert.equal(sim.state.over?.type, 'offside');
  // En défense, les attaquants attendent que le porteur entre dans la zone
  const d = createSim(DEFENSE_SCENARIOS.find((x) => x.id === 'd-u11-1'), U11, 'R', () => 0.5);
  for (let i = 0; i < 6 / DT && !d.state.over; i++) d.step(DT, {});
  assert.notEqual(d.state.over?.type, 'offside');
});

test('Aucune première passe dans le dos, même si le joueur patine avant de l’avoir reçue', () => {
  for (const sc of SCENARIOS) {
    for (let k = 0; k < 16; k++) {
      const rand = seededRandom(k + 1);
      const sim = createSim(k ? makeVariant(sc, rand) : sc, LEVELS.find((l) => l.id === sc.level), k % 2 ? 'L' : 'R', rand);
      const st = sim.state;
      for (let i = 0; i < 480 && !st.puck.releasedBy && !st.over; i++) sim.step(DT, { skate: k % 4 > 0, throttle: 0.4 + 0.15 * (k % 5) });
      if (st.over) continue;
      const off = Math.abs(Math.atan2(Math.sin(angleTo(st.me, st.puck) - st.me.yaw), Math.cos(angleTo(st.me, st.puck) - st.me.yaw)));
      assert.ok(off < 1.6, `${sc.id} n°${k} : le palet arrive à ${Math.round(off * 57.3)}°`);
    }
  }
});

test('Pouce : un enfant va où il veut (vue avec 0,2 s de retard, pouce lent et tremblant)', () => {
  for (const [reach, soft] of [[46, false], [62, false], [100, false], [55, true]]) {
    let ok = 0;
    for (let seed = 1; seed <= 20; seed++) {
      const r = seededRandom(seed);
      const sim = createSim({ mode: 'attack', me: { x: 0, z: -8 }, teammates: [], opponents: [{ goalie: true, x: 0, z: 25.2 }] }, U9, 'R', r);
      const me = sim.state.me;
      const goal = { x: (r() - 0.5) * 16, z: -8 + (r() - 0.2) * 14 }; // un endroit devant, à côté ou un peu derrière
      if (Math.hypot(goal.x - me.x, goal.z - me.z) < 5) goal.x = goal.x < 0 ? -7 : 7;
      const seen = [];
      let th = 0;
      for (let i = 0; i < 7 / DT && !sim.state.over; i++) {
        seen.push(Math.atan2(Math.sin(me.yaw - angleTo(me, goal)), Math.cos(me.yaw - angleTo(me, goal))));
        const want = Math.max(-1.6, Math.min(1.6, seen[Math.max(0, i - 13)])) + (r() - 0.5) * 0.25;
        th += Math.max(-7 * DT, Math.min(7 * DT, want - th));
        sim.step(DT, { skate: true, throttle: 1, soft, turn: thumbTurn(Math.sin(th) * reach, -Math.cos(th) * reach) });
        if (Math.hypot(goal.x - me.x, goal.z - me.z) < 1) {
          ok++;
          break;
        }
      }
    }
    assert.ok(ok >= 18, `pouce à ${reach} px${soft ? ' (portrait)' : ''} : ${ok}/20 arrivés`);
  }
});

/** Palet immobile ou lancé, joueur déjà en mouvement, personne d'autre que le gardien. */
function loosePuck(speed, puckAt, r = Math.random) {
  const sim = createSim({ mode: 'attack', me: { x: 0, z: 0 }, teammates: [], opponents: [{ goalie: true, x: 0, z: 25.2 }] }, U9, 'R', r);
  Object.assign(sim.state.me, { yaw: 0, speed });
  Object.assign(sim.state.puck, { owner: null, releasedBy: null, vx: 0, vz: 0, ...puckAt });
  sim.state.received = true;
  return sim;
}

test('Palet libre : un enfant qui pousse vers lui l’attrape toujours, sans tourner autour', () => {
  for (let seed = 1; seed <= 60; seed++) {
    const r = seededRandom(seed);
    const a = (r() - 0.5) * 5; // devant, à côté ou presque derrière
    const d = 2 + r() * 7;
    const sim = loosePuck(4.5, { x: Math.sin(a) * d, z: Math.cos(a) * d }, r);
    const { me, puck } = sim.state;
    const seen = [];
    let th = 0;
    let t = 0;
    for (; t < 6 && puck.owner !== me; t += DT) {
      seen.push(Math.atan2(Math.sin(me.yaw - angleTo(me, puck)), Math.cos(me.yaw - angleTo(me, puck))));
      const want = Math.max(-1.6, Math.min(1.6, seen[Math.max(0, seen.length - 14)])) + (r() - 0.5) * 0.3;
      th += Math.max(-7 * DT, Math.min(7 * DT, want - th));
      sim.step(DT, { skate: true, throttle: 1, turn: thumbTurn(Math.sin(th) * 55, -Math.cos(th) * 55) });
    }
    assert.ok(t < 6, `palet à ${d.toFixed(1)} m, angle ${a.toFixed(1)} : jamais attrapé`);
  }
});

test('Palet libre : on peut toujours partir de l’autre côté, et une passe en vol n’attire pas le joueur', () => {
  const heading = (puckAt, turn) => {
    const sim = loosePuck(3, puckAt);
    for (let i = 0; i < 20; i++) sim.step(DT, { skate: true, throttle: 1, turn });
    return sim.state.me.yaw;
  };
  assert.ok(heading({ x: 5, z: 6 }, 1) < -0.4, 'pouce à droite, palet à gauche : il va à droite');
  assert.ok(Math.abs(heading({ x: 3, z: 6, vz: 12 }, 0)) < 0.01, 'passe en vol : il garde son cap');
});

test('Portrait : virages bien plus doux qu’en paysage, même pouce à fond', () => {
  const run = (soft) => {
    const sim = createSim(scn('u9-2'), U9, 'R');
    const yaw0 = sim.state.me.yaw;
    for (let i = 0; i < 40; i++) sim.step(DT, { skate: true, turn: 1, soft });
    return Math.abs(Math.atan2(Math.sin(sim.state.me.yaw - yaw0), Math.cos(sim.state.me.yaw - yaw0)));
  };
  assert.ok(run(true) < run(false) * 0.65, `${run(true).toFixed(2)} contre ${run(false).toFixed(2)} rad`);
  assert.ok(run(true) > 0.6, 'il tourne quand même franchement');
});

/** Un tir repoussé par le gardien, face à la cage : rend la simulation à l'instant du rebond. */
function reboundSim(from = 1) {
  for (let seed = from; seed < from + 200; seed++) {
    const sim = createSim({ mode: 'attack', me: { x: 1, z: 20 }, teammates: [], opponents: [{ goalie: true, x: 0, z: 25.2 }] }, U9, 'R', seededRandom(seed));
    Object.assign(sim.state, { received: true });
    sim.state.puck.owner = sim.state.me;
    for (let i = 0; i < 5; i++) sim.step(DT); // le gardien prend sa position
    const red = sim.zones().find((z) => !z.open);
    if (!red) continue;
    sim.release(0, 0.9, { zone: red.id });
    for (let i = 0; i < 120 && !sim.state.over && !sim.state.rebound; i++) sim.step(DT);
    // jamais de palet libre à l'écran quand l'action est finie par un arrêt
    if (sim.state.over?.type === 'save') assert.ok(sim.state.puck.owner?.goalie, `arrêt « ${sim.state.over.part} » : le gardien tient le palet`);
    if (sim.state.rebound) return sim;
  }
  assert.fail('aucun rebond');
}

test('Rebond : le palet reste jouable, même loin et longtemps après', () => {
  for (const seed of [1, 40, 80]) {
    const sim = reboundSim(seed);
    const s = sim.state;
    Object.assign(s.puck, { x: 4, z: 20, vx: 0, vz: 0 }); // loin du gardien, personne n'y va
    for (let i = 0; i < 300; i++) sim.step(DT);
    assert.equal(s.over, null, 'le jeu ne s’arrête pas tout seul');
    // le joueur le reprend, le garde, puis tire à côté du gardien : le vieux rebond est oublié
    Object.assign(s.me, { x: 4, z: 19, yaw: 0, speed: 0 });
    for (let i = 0; i < 90; i++) sim.step(DT);
    assert.equal(s.puck.owner, s.me);
    sim.release(Math.PI, 0.5);
    for (let i = 0; i < 30; i++) sim.step(DT);
    assert.equal(s.over, null, 'le jeu continue après avoir rejoué le palet');
  }
});

test('Rebond : le gardien ne couvre le palet que si aucun attaquant n’arrive', () => {
  const run = (meX) => {
    const sim = reboundSim();
    const s = sim.state;
    for (let i = 0; i < 90 && !s.over && s.puck.owner !== s.me; i++) {
      if (i < 40) Object.assign(s.puck, { x: 0, z: 24.2, y: 0.02, vx: 0, vz: 0 });
      Object.assign(s.me, { x: meX, z: 22.3 });
      sim.step(DT);
    }
    return s.over?.part;
  };
  assert.equal(run(10), 'cover');
  assert.notEqual(run(0), 'cover');
});

test('Tir bloqué par un adversaire : le palet reste en jeu et on peut le reprendre', () => {
  let blocked = 0;
  let again = 0;
  for (let seed = 1; seed <= 20; seed++) {
    const at = { x: ((seed % 5) - 2) * 0.35, z: 15 }; // sur la ligne du tir : son corps, ou seulement sa crosse
    const sim = createSim({ mode: 'attack', me: { x: 0, z: 10 }, teammates: [], opponents: [{ goalie: true, x: 0, z: 25.2 }, { num: 4, ...at }] }, U9, 'R', seededRandom(seed));
    const s = sim.state;
    s.received = true;
    s.puck.owner = s.me;
    sim.release(0, 0.9, {});
    let t = 0;
    for (; t < 1 && !s.over && !s.events.some((e) => e.type === 'blocked'); t += DT) {
      Object.assign(s.actors.find((a) => !a.goalie), at);
      sim.step(DT);
    }
    if (!s.events.some((e) => e.type === 'blocked')) continue;
    blocked += 1;
    assert.equal(s.over, null, 'le jeu continue');
    assert.equal(s.puck.owner, null, 'personne ne tient le palet');
    // le joueur est tout près : il le reprend avant la défense
    Object.assign(s.me, { x: s.puck.x, z: s.puck.z - 1.5, yaw: 0, speed: 3 });
    for (let i = 0; i < 60 && s.puck.owner !== s.me; i++) sim.step(DT, { skate: true, throttle: 1, turn: 0 });
    again += s.puck.owner === s.me;
  }
  assert.ok(blocked >= 10, `tirs bloqués : ${blocked}/20`);
  assert.ok(again >= blocked * 0.6, `repris : ${again}/${blocked}`);
});

test('passe et tir : la crosse emmène le palet jusqu’à sa vitesse, sans saut, et le tir part de la palette', () => {
  for (const [id, opts] of [['pass', {}], ['shot', { zone: 'HG' }]]) for (const hand of ['R', 'L']) for (const off of [-1, 0, 1]) {
    const sim = createSim(scn('u9-3'), U9, hand, () => 0.5);
    waitPuck(sim);
    const { me, puck } = sim.state;
    const n = sim.state.events.length;
    const info = sim.release(me.yaw + off, 0.6, opts);
    assert.ok(info && puck.owner === me && sim.state.events.length === n, 'le palet ne part pas avant la fin du geste');
    let last = { x: puck.x, z: puck.z };
    let v = 0;
    let steps = 0;
    while (puck.owner === me) {
      sim.step(DT);
      steps++;
      const d = Math.hypot(puck.x - last.x, puck.z - last.z);
      assert.ok(d < 0.35, `${id} ${hand} ${off} : le palet saute de ${d.toFixed(2)} m`);
      if (puck.owner === me) v = d / DT;
      last = { x: puck.x, z: puck.z };
    }
    assert.ok(steps <= 22, `geste trop long : ${steps} images`);
    assert.ok(v > 0.45 * info.speed, `${id} ${hand} ${off} : la crosse ne pousse le palet qu'à ${v.toFixed(1)} m/s pour un lancer à ${info.speed.toFixed(1)}`);
    assert.equal(sim.state.events.slice(n).filter((e) => e.type === (info.isShot ? 'shot' : 'pass')).length, 1);
  }
});
