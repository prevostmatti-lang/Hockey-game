// Exercices cognitifs courts du programme (voir docs/PROGRAMME.md) :
//   - Lis le jeu       : l'action se fige, on décide selon son rôle (soutien, duel, marquage) — « HEADspeed »
//   - Arrêt sur image  : l'action se fige, il faut décider vite ; parfois un adversaire coupe la ligne au
//                        dernier moment et il faut GARDER le palet (inhibition : retenir la passe prévue)
//   - Mémoire de glace : regarder la scène 1 à 3 s, puis répondre de mémoire (mémoire de travail)
//
// Chaque exercice dure un temps fixe et renvoie ses statistiques à la fin.
import { evaluate, explain, describeOption, finalPos, NET } from './evaluate.js';
import { makeVariant, randomScene } from './generator.js';
import { angleTo, wrap } from './sim.js';

const $ = (s) => document.querySelector(s);
const EYE = 1.38;

/** Interface commune : bandeau, chrono, consigne, retour, boutons. */
function ui(name) {
  $('#drill').hidden = false;
  $('#drill-name').textContent = name;
  $('#drill-buttons').innerHTML = '';
  $('#drill-feedback').textContent = '';
  $('#drill-cover').hidden = true;
  return {
    prompt: (t) => ($('#drill-prompt').textContent = t),
    score: (t) => ($('#drill-score').textContent = t),
    timer: (k) => ($('#drill-timer-fill').style.transform = `scaleX(${Math.max(0, Math.min(1, k))})`),
    rep: (k) => ($('#drill-rep-fill').style.transform = `scaleX(${Math.max(0, Math.min(1, k))})`),
    feedback(t, ok) {
      const f = $('#drill-feedback');
      f.textContent = t;
      f.dataset.ok = ok ? '1' : '0';
    },
    buttons(list) {
      const box = $('#drill-buttons');
      box.innerHTML = '';
      for (const b of list) {
        const el = document.createElement('button');
        el.className = 'btn drill-btn';
        el.textContent = b.label;
        el.addEventListener('click', b.onClick);
        box.appendChild(el);
      }
    },
    cover: (on, text = '') => {
      $('#drill-cover').hidden = !on;
      $('#drill-cover').textContent = text;
    },
  };
}

/** Glisser pour tourner la tête (360°) et toucher pour choisir. */
function lookAndTap(canvas, world, state, onTap) {
  let p = null;
  const down = (e) => {
    p = { x: e.clientX, y: e.clientY, t: performance.now(), look: state.look, moved: 0 };
  };
  const move = (e) => {
    if (!p) return;
    const dx = e.clientX - p.x;
    p.moved = Math.max(p.moved, Math.abs(dx), Math.abs(e.clientY - p.y));
    if (state.canLook) state.look = p.look + (dx / canvas.clientWidth) * world.getHfov() * 1.3;
  };
  const up = (e) => {
    if (!p) return;
    const tap = p.moved < 14 && performance.now() - p.t < 450;
    p = null;
    if (tap) {
      const r = canvas.getBoundingClientRect();
      onTap(world.pick(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1));
    }
  };
  canvas.addEventListener('pointerdown', down);
  canvas.addEventListener('pointermove', move);
  canvas.addEventListener('pointerup', up);
  return () => {
    canvas.removeEventListener('pointerdown', down);
    canvas.removeEventListener('pointermove', move);
    canvas.removeEventListener('pointerup', up);
  };
}

const pick = (arr, rand) => arr[Math.floor(rand() * arr.length)];

function shuffle(arr, rand) {
  const a = arr.slice();
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

/** Tire au sort sans répétition : tout le sac passe avant de recommencer. */
function bag(items, rand) {
  let left = [];
  return () => {
    if (!left.length) left = shuffle(items, rand);
    return left.pop();
  };
}

/** Cadre large : tous les points sont visibles, vus d'assez haut. */
function frameOf(pts, dir, max = 9) {
  const mid = (k) => (Math.min(...pts.map((p) => p[k])) + Math.max(...pts.map((p) => p[k]))) / 2;
  const cx = mid('x');
  const cz = mid('z');
  return { cx, cz, dir, ext: Math.min(max, Math.max(4, ...pts.map((p) => Math.hypot(p.x - cx, p.z - cz)))) };
}
function frameView(world, f) {
  const c = world.camera;
  c.up.set(0, 1, 0);
  if (c.aspect < 1) {
    // Portrait : l'écran est étroit → on règle la distance pour que la largeur de l'action
    // remplisse l'écran, avec une vue plongeante (55°).
    const hf = Math.min(world.getHfov(), 2 * Math.atan(Math.tan((c.fov * Math.PI) / 360) * c.aspect));
    const d = (1.8 * (f.ext + 2)) / Math.tan(hf / 2); // marge : l’image est déformée sur les bords
    const pitch = 55 * (Math.PI / 180);
    const tz = f.cz + f.dir * f.ext * 0.3; // l'action un peu plus bas : la question occupe le haut
    c.position.set(f.cx, Math.sin(pitch) * d, tz - f.dir * Math.cos(pitch) * d);
    c.lookAt(f.cx, 0, tz);
  } else {
    const back = 3 + f.ext * 0.8;
    const h = 4 + f.ext * 0.95;
    c.position.set(f.cx, h, f.cz - f.dir * back);
    // l'action un peu plus bas : la question occupe le haut de l'écran
    c.lookAt(f.cx, 0, f.cz + f.dir * (1.5 + f.ext * 0.45));
  }
}

/** Caméra au plus près, avec tous les points à l'écran (sous le bandeau, au-dessus du bas). */
function fitView(world, pts) {
  const c = world.camera;
  const tall = c.aspect < 1;
  const pitch = (tall ? 58 : 46) * (Math.PI / 180);
  const f = frameOf(pts, 1, 99);
  const top = tall ? 0.42 : 0.12;
  c.up.set(0, 1, 0);
  for (let d = 7; d < 22; d += 0.8) {
    // le centre de l'action se place entre le bandeau et le bas de l'écran
    for (const shift of [0, 0.08, 0.16, 0.24]) {
      const z = f.cz + d * shift;
      c.position.set(f.cx, Math.sin(pitch) * d, z - Math.cos(pitch) * d);
      c.lookAt(f.cx, 0, z);
      c.updateMatrixWorld(true);
      const inside = pts.every((p) =>
        [0, 1.9].every((y) => {
          const q = c.position.clone().set(p.x, y, p.z).project(c);
          return Math.abs(q.x) < 0.8 && q.y < top && q.y > -0.82;
        }),
      );
      if (inside) return;
    }
  }
}

// =====================================================================
// Lis le jeu (« HEADspeed », Fédération suisse) : l'action se joue 1,5 s puis se fige.
// On lit le jeu selon son rôle et on décide :
//   - SOUTIEN  : un coéquipier a le palet → où te proposer ? (A, B ou C sur la glace)
//   - DUEL     : ton adversaire direct a le palet → où te placer ?
//   - MARQUAGE : l'adversaire a le palet → quel joueur dois-tu surveiller ?
// Chaque réponse est expliquée (ligne de passe, espace libre, côté du but, joueur oublié).
// =====================================================================
const OWN_NET = { x: 0, z: -26 };
const d2 = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
function segD(p, a, b) {
  const dx = b.x - a.x;
  const dz = b.z - a.z;
  const l2 = dx * dx + dz * dz || 1e-9;
  const t = Math.max(0, Math.min(1, ((p.x - a.x) * dx + (p.z - a.z) * dz) / l2));
  return Math.hypot(p.x - (a.x + t * dx), p.z - (a.z + t * dz));
}

function buildSoutien(rand, pool) {
  // Le coéquipier qui a le palet est à la place du joueur de la situation. TOI, tu pars MARQUÉ :
  // un défenseur est collé à toi, entre toi et son but. Il faut te démarquer. On cherche 3 places :
  //   - une bonne : ligne de passe libre, de l'espace, et pas sur un coéquipier ;
  //   - une où un adversaire coupe la ligne de passe ;
  //   - une collée à un coéquipier (vous êtes 2 au même endroit : un seul défenseur vous surveille).
  const GOAL = { x: 0, z: 26 };
  const onside = (carrier, p) => !(carrier.z < 7.5 && p.z > 7.2); // hors-jeu : pas dans la zone avant le palet
  for (let tries = 0; tries < 60; tries++) {
    const scn = makeVariant(pick(pool, rand), rand);
    const carrier = scn.me;
    const mates = scn.teammates.filter((t) => !t.goalie).map(finalPos);
    const opps0 = scn.opponents.filter((o) => !o.goalie).map(finalPos);
    // Ta place de départ (marqué) : ni sur un coéquipier ni sur un adversaire déjà là.
    let me = null;
    for (let k = 0; k < 60 && !me; k++) {
      const a = (rand() - 0.5) * Math.PI * 1.2;
      const r = 4 + rand() * 5;
      const p = { x: carrier.x + Math.sin(a) * r, z: carrier.z + Math.cos(a) * r };
      if (Math.abs(p.x) > 10.5 || p.z > 21 || p.z < -20 || !onside(carrier, p)) continue;
      if (Math.min(99, ...mates.map((m) => d2(m, p))) < 3.5 || Math.min(99, ...opps0.map((o) => d2(o, p))) < 3) continue;
      me = p;
    }
    if (!me) continue;
    // Le défenseur qui te marque : collé à toi, côté de son but.
    const dg = d2(GOAL, me) || 1;
    const used = new Set([...scn.teammates, ...scn.opponents].map((p) => p.num));
    const markerNum = [4, 6, 8, 12, 19, 24, 33, 44, 55].find((n) => !used.has(n)) ?? 2;
    const marker = { num: markerNum, x: me.x + ((GOAL.x - me.x) / dg) * 1.3, z: me.z + ((GOAL.z - me.z) / dg) * 1.3 };
    const opps = [...opps0, marker];
    const cands = [];
    for (let k = 0; k < 200; k++) {
      const a = (rand() - 0.5) * Math.PI * 1.4;
      const r = 5 + rand() * 8;
      const p = { x: carrier.x + Math.sin(a) * r, z: carrier.z + Math.cos(a) * r };
      if (Math.abs(p.x) > 11 || p.z > 23 || p.z < -20 || !onside(carrier, p)) continue;
      const moveFromMe = d2(p, me);
      if (moveFromMe < 3.5 || moveFromMe > 10) continue; // on va quelque part, mais pas à l'autre bout
      const lane = Math.min(...opps.map((o) => segD(o, carrier, p)));
      const space = Math.min(...opps.map((o) => d2(o, p)));
      const mate = Math.min(99, ...mates.map((m) => d2(m, p)));
      cands.push({ ...p, lane, space, mate });
    }
    const good = cands.filter((c) => c.lane > 2 && c.space > 3.5 && c.mate > 4).sort((a, b) => b.z - a.z)[0];
    const cut = cands.filter((c) => c.lane < 0.9 && c.space > 1.8 && c.mate > 3).sort((a, b) => b.z - a.z)[0];
    const crowd = mates.length ? cands.filter((c) => c.mate < 1.8 && c.lane > 1.2).sort((a, b) => a.mate - b.mate)[0] : null;
    if (!good || !cut || !crowd) continue;
    if (d2(good, cut) < 3 || d2(good, crowd) < 3 || d2(cut, crowd) < 3) continue;
    scn.opponents = [...scn.opponents, marker];
    // Numéro du porteur : différent de tous les autres joueurs de la scène.
    const carrierNum = [10, 16, 20, 25, 29].find((n) => !used.has(n) && n !== markerNum);
    return {
      scn,
      role: 'soutien',
      prompt: `Le n°${carrierNum} a le palet. TOI (anneau jaune), tu es marqué : où vas-tu pour recevoir la passe ?`,
      me,
      carrierNum,
      options: shuffle(
        [
          { ...good, ok: true, why: 'tu te démarques : ligne de passe libre, de l’espace, et tu ne gênes pas ton coéquipier.' },
          { ...cut, ok: false, why: 'un adversaire coupe la ligne de passe.' },
          { ...crowd, ok: false, why: 'tu vas sur ton coéquipier : un seul défenseur vous surveille tous les deux. Écarte-toi de lui.' },
        ],
        rand,
      ),
      carrier,
      cam: { at: carrier, toward: { x: carrier.x, z: carrier.z + 10 } },
    };
  }
  return null;
}

function buildDuel(rand) {
  // 1 contre 1 : l'attaquant arrive avec le palet. Bonne place = entre lui et le but.
  const cx = (rand() - 0.5) * 12;
  const cz = -4 - rand() * 8;
  const c = { x: cx, z: cz };
  const d = d2(c, OWN_NET) || 1;
  const ux = (OWN_NET.x - c.x) / d;
  const uz = (OWN_NET.z - c.z) / d;
  const side = rand() < 0.5 ? -1 : 1;
  const scn = {
    mode: 'defense',
    me: { x: c.x + ux * 5.5 + uz * 1.8 * side, z: c.z + uz * 5.5 - ux * 1.8 * side },
    teammates: [{ goalie: true, x: 0, z: -25.2 }],
    opponents: [{ num: pick([9, 17, 22, 88], rand), x: c.x - ux * 2, z: c.z - uz * 2, to: c }],
  };
  return {
    scn,
    role: 'duel',
    prompt: 'Le n°' + scn.opponents[0].num + ' arrive avec le palet. TOI (anneau jaune) : où te places-tu ?',
    me: scn.me,
    options: shuffle(
      [
        { x: c.x + ux * 3, z: c.z + uz * 3, ok: true, why: 'entre l’attaquant et ton but : il doit te passer pour tirer.' },
        { x: c.x - uz * 3.2 * side, z: c.z + ux * 3.2 * side, ok: false, why: 'sur le côté : tu lui ouvres la route du but.' },
        { x: c.x - ux * 2.5 + side * 1.5, z: c.z - uz * 2.5, ok: false, why: 'derrière lui : impossible de reprendre le palet.' },
      ],
      rand,
    ),
    cam: { at: { x: c.x + ux * 9, z: c.z + uz * 9 }, toward: c },
  };
}

function buildMarquage(rand, pool) {
  const scn = makeVariant(pick(pool, rand), rand);
  const target = Number(String(scn.duty).split(':')[1]);
  const opps = scn.opponents.filter((o) => !o.goalie && o.num != null);
  return {
    scn,
    role: 'marquage',
    prompt: 'L’adversaire a le palet. TOI (anneau jaune) : quel joueur dois-tu surveiller ? Touche-le.',
    me: scn.me,
    answerNum: target,
    opps,
    cam: { at: { x: scn.me.x * 0.6, z: Math.max(-24, scn.me.z - 7) }, toward: { x: 0, z: scn.me.z + 6 } },
  };
}

function lisLeJeu(ctx) {
  const { world, canvas, seg, rand, sfx, pool, defPool } = ctx;
  const U = ui('🧠 Lis le jeu');
  const st = { look: 0, canLook: false };
  const stats = { reps: 0, hits: 0, times: [], roles: {} };
  const roles = seg.roles || ['soutien', 'duel', 'marquage'];
  // Marquage : seulement les situations où le palet est déjà dans notre zone (pas de hors-jeu).
  const markPool = defPool.filter((x) => String(x.duty).startsWith('mark') && x.opponents.some((o) => o.carrier && o.z <= -7.5));
  let t = 0;
  let trial = null;
  let pause = 0;
  let roleIdx = Math.floor(rand() * roles.length);
  const ANIM = 1.5;

  function newTrial() {
    let tr = null;
    for (let k = 0; k < roles.length && !tr; k++) {
      const role = roles[roleIdx++ % roles.length];
      if (role === 'soutien') tr = buildSoutien(rand, pool);
      else if (role === 'duel') tr = buildDuel(rand);
      else if (markPool.length) tr = buildMarquage(rand, markPool);
    }
    world.clearActors();
    const actors = [];
    const add = (p, team) => {
      const a = world.addActor({ team, num: p.num, goalie: p.goalie, pickable: tr.role === 'marquage' && !team && !p.goalie, hand: p.num % 2 ? 'L' : 'R' });
      const to = finalPos(p);
      a.setPos(p.x, p.z);
      if (p.goalie) a.face(0, team ? 0 : 0);
      actors.push({ a, from: { x: p.x, z: p.z }, to, goalie: p.goalie });
      if (!team && (p.carrier || tr.role === 'duel') && !p.goalie) puckActor = a;
    };
    let puckActor = null;
    for (const m of tr.scn.teammates) add(m, true);
    for (const o of tr.scn.opponents) add(o, false);
    // Toi : anneau jaune et « TOI » au-dessus de la tête
    const meA = world.addActor({ team: true, me: true, hand: ctx.hand || 'R' });
    meA.setPos(tr.me.x, tr.me.z);
    if (tr.role === 'soutien') meA.face(tr.carrier.x, tr.carrier.z); // tu regardes le porteur
    else meA.face(tr.me.x, tr.me.z + 5 * (tr.role === 'duel' || tr.role === 'marquage' ? 1 : -1));
    if (tr.role === 'soutien') {
      // le porteur (coéquipier) et toi (en jaune, là où tu es)
      const c = world.addActor({ team: true, num: tr.carrierNum, hand: 'R' });
      c.setPos(tr.carrier.x, tr.carrier.z);
      c.face(0, 26);
      puckActor = c;
    }
    trial = { ...tr, actors, puckActor, t: 0, frozen: false, done: false, decideT: 0 };
    // Cadrage : centré sur l'action (joueurs qui comptent + cibles), vu de derrière, assez haut.
    const pts = [];
    for (const x of actors) if (!x.goalie) pts.push(x.to);
    if (tr.carrier) pts.push(tr.carrier);
    pts.push(tr.me);
    if (tr.options) pts.push(...tr.options);
    const cx = pts.reduce((a, p) => a + p.x, 0) / pts.length;
    const cz = pts.reduce((a, p) => a + p.z, 0) / pts.length;
    const ext = Math.min(9, Math.max(4, ...pts.map((p) => Math.hypot(p.x - cx, p.z - cz))));
    const dir = tr.role === 'soutien' || tr.role === 'duel' ? 1 : -1; // attaque : on regarde vers +z ; défense : vers notre but (-z)
    trial.frame = { cx, cz, ext, dir };
    world.puck.visible = true;
    U.prompt('👀 Lis le jeu…');
    U.feedback('', true);
    U.buttons([]);
  }

  function finish(ok, text) {
    trial.done = true;
    stats.reps += 1;
    stats.times.push(trial.decideT);
    const r = (stats.roles[trial.role] = stats.roles[trial.role] || { reps: 0, hits: 0 });
    r.reps += 1;
    if (ok) {
      stats.hits += 1;
      r.hits += 1;
      sfx.good();
    } else sfx.bad();
    U.feedback(text, ok);
    U.score(`✅ ${stats.hits} / ${stats.reps}`);
    pause = 2.2;
  }

  const detach = lookAndTap(canvas, world, st, (hit) => {
    if (!trial || !trial.frozen || trial.done || !hit) return;
    if (trial.role === 'marquage' && hit.type === 'pass') {
      const ok = hit.num === trial.answerNum;
      finish(ok, ok ? `✅ Oui : le n°${trial.answerNum} n’était surveillé par personne.` : `❌ Le n°${hit.num} était déjà marqué. Le joueur oublié : le n°${trial.answerNum}.`);
    } else if (hit.type === 'spot') {
      const o = trial.options.find((x) => x.label === hit.id);
      if (!o) return;
      const good = trial.options.find((x) => x.ok);
      finish(o.ok, o.ok ? `✅ ${o.label} : ${o.why}` : `❌ ${o.label} : ${o.why} Mieux : ${good.label}, ${good.why}`);
    }
  });

  U.score('✅ 0 / 0');
  world.setStickVisible(false);
  world.setHolding(false);
  newTrial();

  return {
    stats,
    update(dt) {
      t += dt;
      U.timer(1 - t / seg.seconds);
      if (pause > 0) {
        pause -= dt;
        if (pause <= 0 && t < seg.seconds) newTrial();
      } else if (trial && !trial.frozen) {
        trial.t += dt;
        const k = Math.min(1, trial.t / ANIM);
        const e = k * k * (3 - 2 * k);
        for (const x of trial.actors) {
          if (x.goalie) continue;
          x.a.setPos(x.from.x + (x.to.x - x.from.x) * e, x.from.z + (x.to.z - x.from.z) * e);
          if (Math.hypot(x.to.x - x.from.x, x.to.z - x.from.z) > 0.3) x.a.face(x.to.x + (x.to.x - x.from.x), x.to.z + (x.to.z - x.from.z));
        }
        if (k >= 1) {
          trial.frozen = true;
          U.prompt(`⏸️ ${trial.prompt}`);
          if (trial.options) trial.options.forEach((o, i) => {
            o.label = 'ABC'[i];
            world.addMarker(o.x, o.z, o.label, '#ffd23f', trial.frame.dir > 0 ? Math.PI : 0);
          });
        }
      } else if (trial && !trial.done) {
        trial.decideT += dt;
        U.rep(1 - trial.decideT / seg.decisionTime);
        if (trial.decideT >= seg.decisionTime) finish(false, '⏱️ Trop tard : lis le jeu pendant que l’action avance, pour décider vite.');
      }
      // Palet chez le porteur
      if (trial) {
        if (trial.puckActor) {
          const m = trial.puckActor.mesh;
          world.puck.position.set(m.position.x + Math.sin(m.rotation.y) * 0.9, 0.02, m.position.z + Math.cos(m.rotation.y) * 0.9);
        }
        frameView(world, trial.frame);
      }
      return t >= seg.seconds && pause <= 0;
    },
    destroy() {
      detach();
      U.buttons([]);
    },
  };
}

// =====================================================================
// Arrêt sur image : l'action avance puis se fige ; décider vite.
// Essais « stop » : un adversaire coupe la ligne au dernier moment → il faut garder le palet.
// =====================================================================
function arretSurImage(ctx) {
  const { world, canvas, seg, rand, sfx, pool } = ctx;
  const U = ui('⏸️ Arrêt sur image');
  const st = { look: 0, canLook: false };
  const stats = { reps: 0, hits: 0, stopReps: 0, stopHits: 0, times: [] };
  let t = 0;
  let trial = null;
  let pause = 0;
  const ANIM = 1.4;
  // On varie la bonne réponse (patiner vers la cage, passer, tirer) et on invente presque toutes les situations.
  const level = pool[0].level;
  const wants = bag(['skate', 'skate', 'pass', 'pass', 'shoot'], rand);
  const base = bag(pool, rand);

  function newTrial() {
    const scn = (rand() < 0.85 && randomScene(level, wants(), rand)) || makeVariant(base(), rand);
    world.clearActors();
    const me = scn.me;
    const yaw = angleTo(me, NET);
    st.look = 0;
    const actors = [];
    const add = (p, team) => {
      const a = world.addActor({ team, num: p.num, goalie: p.goalie, pickable: team && !p.goalie, hand: p.num % 2 ? 'L' : 'R' });
      const from = { x: p.x, z: p.z };
      const to = finalPos(p);
      a.setPos(from.x, from.z);
      if (p.goalie) a.face(0, 0);
      actors.push({ a, from, to, goalie: p.goalie });
      return a;
    };
    for (const m of scn.teammates) add(m, true);
    for (const o of scn.opponents) add(o, false);
    const ev = evaluate(scn);
    const stop = rand() < seg.stopRatio;
    let cutter = null;
    if (stop) {
      // Un adversaire surgit sur la trajectoire de la meilleure option.
      const target = ev.best.type === 'pass' ? ev.best.target : ev.best.type === 'shoot' ? NET : ev.best.target;
      const mid = { x: me.x + (target.x - me.x) * 0.4, z: me.z + (target.z - me.z) * 0.4 };
      const side = rand() < 0.5 ? -1 : 1;
      const a = world.addActor({ team: false, hand: 'R' });
      cutter = { a, from: { x: mid.x + side * 4, z: mid.z + 1 }, to: mid };
      a.setPos(cutter.from.x, cutter.from.z);
    }
    trial = { scn, ev, stop, cutter, go: 0, actors, me, yaw, t: 0, frozen: false, done: false, decideT: 0 };
    world.setStickVisible(true);
    world.setHolding(true);
    U.prompt('Regarde bien…');
    U.feedback('', true);
    U.buttons([]);
  }

  function answer(choice) {
    if (!trial || !trial.frozen || trial.done) return;
    trial.done = true;
    stats.reps += 1;
    stats.times.push(trial.decideT);
    let ok;
    let text;
    if (trial.stop) {
      stats.stopReps += 1;
      ok = choice === 'keep';
      if (ok) stats.stopHits += 1;
      text = ok
        ? '✅ Bien vu ! Un adversaire a coupé la ligne : tu as gardé le palet.'
        : '❌ Attention : un adversaire venait de couper la ligne. Il fallait garder le palet !';
    } else {
      const key = choice;
      const opt = trial.ev.options.find((o) => o.key === key);
      ok = !!opt && opt.score >= trial.ev.best.score - 5;
      if (choice === 'keep') text = `❌ Il y avait une bonne option : ${describeOption(trial.ev.best)}.`;
      else if (ok) text = `✅ ${explain(opt)}`;
      else text = `❌ ${opt ? explain(opt) : ''} Mieux : ${describeOption(trial.ev.best)}.`;
    }
    if (ok && choice === 'skate') trial.go = 1; // bonne lecture : on avance vraiment dans l'espace
    if (ok) {
      stats.hits += 1;
      sfx.good();
    } else sfx.bad();
    U.feedback(text, ok);
    U.score(`✅ ${stats.hits} / ${stats.reps}`);
    U.buttons([]);
    pause = 1.8;
  }

  const detach = lookAndTap(canvas, world, st, (hit) => {
    if (!hit) return;
    answer(hit.type === 'shoot' ? 'shoot' : `pass:${hit.num}`);
  });

  U.score('✅ 0 / 0');
  newTrial();

  return {
    stats,
    update(dt) {
      t += dt;
      U.timer(1 - t / seg.seconds);
      if (pause > 0) {
        pause -= dt;
        if (pause <= 0 && t < seg.seconds) newTrial();
      } else if (trial && !trial.frozen) {
        trial.t += dt;
        const k = Math.min(1, trial.t / ANIM);
        const e = k * k * (3 - 2 * k);
        for (const x of trial.actors) {
          if (x.goalie) continue;
          x.a.setPos(x.from.x + (x.to.x - x.from.x) * e, x.from.z + (x.to.z - x.from.z) * e);
          x.a.face(trial.me.x, trial.me.z);
        }
        if (trial.cutter) {
          const kc = Math.max(0, (trial.t - ANIM * 0.6) / (ANIM * 0.4));
          const c = trial.cutter;
          c.a.setPos(c.from.x + (c.to.x - c.from.x) * Math.min(1, kc), c.from.z + (c.to.z - c.from.z) * Math.min(1, kc));
          c.a.face(trial.me.x, trial.me.z);
        }
        if (k >= 1) {
          trial.frozen = true;
          st.canLook = true;
          U.prompt('⏸️ Décide ! Touche un coéquipier ou le but, patine s’il y a de l’espace, ou garde le palet.');
          U.buttons([
            { label: '🛡️ Garder le palet', onClick: () => answer('keep') },
            { label: '⛸️ Patiner vers la cage', onClick: () => answer('skate') },
          ]);
        }
      } else if (trial && !trial.done) {
        trial.decideT += dt;
        U.rep(1 - trial.decideT / seg.decisionTime);
        if (trial.decideT >= seg.decisionTime) {
          trial.done = true;
          stats.reps += 1;
          if (trial.stop) stats.stopReps += 1;
          sfx.bad();
          U.feedback('⏱️ Trop tard ! Il faut décider plus vite.', false);
          U.score(`✅ ${stats.hits} / ${stats.reps}`);
          U.buttons([]);
          pause = 1.4;
        }
      }
      if (trial && trial.go && Math.hypot(NET.x - trial.me.x, NET.z - trial.me.z) > 8) {
        trial.v = Math.min(5, (trial.v || 0) + dt * 6);
        trial.me = { x: trial.me.x + Math.sin(trial.yaw) * trial.v * dt, z: trial.me.z + Math.cos(trial.yaw) * trial.v * dt };
      }
      if (trial) {
        world.setBody(trial.me.x, trial.me.z, trial.yaw);
        world.setView(trial.me.x, trial.me.z, trial.yaw + st.look, EYE);
      }
      return t >= seg.seconds && pause <= 0;
    },
    destroy() {
      detach();
      U.buttons([]);
    },
  };
}

// =====================================================================
// Mémoire de glace : regarder la scène, puis répondre de mémoire.
// =====================================================================
function memoire(ctx) {
  const { world, seg, rand, sfx, pool } = ctx;
  const U = ui('🧠 Mémoire de glace');
  const SHOW = seg.showTime + 0.8; // l'action bouge : un peu plus de temps pour la suivre
  const stats = { reps: 0, hits: 0 };
  let t = 0;
  let q = null;
  let pause = 0;

  function where(me, yaw, p) {
    const rel = wrap(angleTo(me, p) - yaw);
    const a = Math.abs(rel);
    if (a < Math.PI / 4) return 'devant toi';
    if (a > (3 * Math.PI) / 4) return 'derrière toi';
    return rel > 0 ? 'à ta gauche' : 'à ta droite';
  }

  const level = pool[0].level;
  const kinds = bag(['where', 'where', 'free', 'free', 'count'], rand);

  function newQuestion() {
    // La scène est vivante : tout le monde patine, puis l'image disparaît. On demande où étaient les joueurs à la fin.
    const kind = kinds();
    const scn = randomScene(level, kind === 'free' ? 'pass' : pick(['skate', 'pass'], rand), rand, 2, 7.5) || makeVariant(pick(pool, rand), rand);
    world.clearActors();
    const me = scn.me;
    const yaw = angleTo(me, NET);
    const all = scn.teammates.map((m) => ({ ...m, ...finalPos(m) }));
    const opps = scn.opponents.filter((o) => !o.goalie);
    const actors = [];
    const add = (p, team, extra = {}) => {
      const a = world.addActor({ team, num: p.num, goalie: p.goalie, hand: (p.num || 0) % 2 ? 'L' : 'R', ...extra });
      a.setPos(p.x, p.z);
      if (p.goalie) a.face(0, 0);
      else actors.push({ a, from: { x: p.x, z: p.z }, to: finalPos(p) });
    };
    for (const m of scn.teammates) add(m, true);
    for (const o of scn.opponents) add(o, false);
    add({ x: me.x - Math.sin(yaw) * 3, z: me.z - Math.cos(yaw) * 3, to: { x: me.x, z: me.z } }, true, { me: true, hand: ctx.hand || 'R' });
    // Tout ce qu'on peut demander est à l'image, y compris derrière toi.
    const frame = [me, ...all, ...opps.map(finalPos), ...actors.map((x) => x.from)];

    // Trois types de questions, en alternance.
    let question;
    let answers;
    let correct;
    const ev = evaluate(scn);
    if (kind === 'free' && ev.best.type === 'pass') {
      question = 'Quel coéquipier était le plus libre pour une passe ?';
      correct = `n°${ev.best.num}`;
      answers = shuffle(all.map((m) => `n°${m.num}`), rand);
    } else if (kind === 'count') {
      question = 'Combien d’adversaires y avait-il (sans compter le gardien) ?';
      correct = String(opps.length);
      answers = ['1', '2', '3', '4'];
    } else {
      // on choisit un joueur dont la place est claire (pas entre deux réponses)
      const clear = (m) => Math.abs((Math.abs(wrap(angleTo(me, m) - yaw)) % (Math.PI / 2)) - Math.PI / 4) > 0.21;
      const sure = all.filter(clear);
      const m = pick(sure.length ? sure : all, rand);
      question = `À la fin, où était le n°${m.num} par rapport à TOI (anneau jaune) ?`;
      correct = where(me, yaw, m);
      answers = ['à ta gauche', 'devant toi', 'à ta droite', 'derrière toi'];
    }
    q = { me, yaw, actors, frame, question, answers, correct, t: 0, phase: 'look', done: false };
    U.cover(false);
    U.prompt('👀 Suis bien l’action, puis réponds de mémoire !');
    U.feedback('', true);
    U.buttons([]);
  }

  function answer(a) {
    if (!q || q.done) return;
    q.done = true;
    stats.reps += 1;
    const ok = a === q.correct;
    if (ok) {
      stats.hits += 1;
      sfx.good();
    } else sfx.bad();
    U.feedback(ok ? '✅ Bonne mémoire !' : `❌ La bonne réponse : ${q.correct}.`, ok);
    U.score(`✅ ${stats.hits} / ${stats.reps}`);
    U.buttons([]);
    U.cover(false);
    pause = 1.6;
  }

  world.setStickVisible(false);
  world.setHolding(false);
  world.puck.position.set(0, -5, 0);
  U.score('✅ 0 / 0');
  newQuestion();

  return {
    stats,
    update(dt) {
      t += dt;
      U.timer(1 - t / seg.seconds);
      if (pause > 0) {
        pause -= dt;
        if (pause <= 0 && t < seg.seconds) newQuestion();
      } else if (q && q.phase === 'look') {
        q.t += dt;
        U.rep(1 - q.t / SHOW);
        // ils patinent, puis glissent jusqu'à leur place
        const k = Math.min(1, q.t / (SHOW * 0.8));
        const e = 1 - (1 - k) ** 2;
        for (const x of q.actors) {
          x.a.setPos(x.from.x + (x.to.x - x.from.x) * e, x.from.z + (x.to.z - x.from.z) * e);
          if (k < 0.9 && Math.hypot(x.to.x - x.from.x, x.to.z - x.from.z) > 0.3) x.a.face(x.to.x + (x.to.x - x.from.x) * 2, x.to.z + (x.to.z - x.from.z) * 2);
        }
        if (q.t >= SHOW) {
          q.phase = 'ask';
          U.cover(true, '❓');
          U.prompt(q.question);
          U.buttons(q.answers.map((a) => ({ label: a, onClick: () => answer(a) })));
        }
      }
      if (q) {
        fitView(world, q.frame);
      }
      return t >= seg.seconds && pause <= 0;
    },
    destroy() {
      U.buttons([]);
      U.cover(false);
    },
  };
}

export { buildSoutien, buildDuel, buildMarquage };

export function createDrill(kind, ctx) {
  // « Lis le jeu » : des situations inventées s'ajoutent aux situations de base.
  if (kind === 'lecture' || kind === 'coupdoeil') {
    const extra = ['skate', 'pass', 'shoot', 'pass', 'skate', 'pass', 'shoot', 'pass'].map((w) => randomScene(ctx.pool[0].level, w, ctx.rand));
    ctx = { ...ctx, pool: [...ctx.pool, ...extra.filter(Boolean)] };
  }
  if (kind === 'lecture' || kind === 'coupdoeil') return lisLeJeu(ctx);
  if (kind === 'arret') return arretSurImage(ctx);
  return memoire(ctx);
}

export function closeDrillUI() {
  $('#drill').hidden = true;
}
