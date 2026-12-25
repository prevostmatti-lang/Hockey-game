// Exercices cognitifs courts du programme (voir docs/PROGRAMME.md) :
//   - Lis le jeu       : l'action se fige, on décide selon son rôle (soutien, duel, marquage) — « HEADspeed »
//   - Arrêt sur image  : l'action se fige, il faut décider vite ; parfois un adversaire coupe la ligne au
//                        dernier moment et il faut GARDER le palet (inhibition : retenir la passe prévue)
//   - Mémoire de glace : regarder la scène 1 à 3 s, puis répondre de mémoire (mémoire de travail)
//
// Chaque exercice dure un temps fixe et renvoie ses statistiques à la fin.
import { evaluate, explain, describeOption, finalPos, NET } from './evaluate.js';
import { makeVariant, randomNumbers } from './generator.js';
import { PLAYS, SUPPORT_PLAYS } from './plays.js';
import { angleTo, wrap } from './sim.js';

const $ = (s) => document.querySelector(s);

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

/** Toucher la glace pour choisir. */
function onPick(canvas, world, onTap) {
  let p = null;
  const down = (e) => (p = { x: e.clientX, y: e.clientY });
  const up = (e) => {
    const tap = p && Math.hypot(e.clientX - p.x, e.clientY - p.y) < 14;
    p = null;
    if (!tap) return;
    const r = canvas.getBoundingClientRect();
    onTap(world.pick(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1));
  };
  canvas.addEventListener('pointerdown', down);
  canvas.addEventListener('pointerup', up);
  return () => {
    canvas.removeEventListener('pointerdown', down);
    canvas.removeEventListener('pointerup', up);
  };
}

/** Fait glisser les joueurs de leur départ à leur arrivée (e de 0 à 1) : ils regardent leur course, puis le palet. */
function glide(actors, e, dt, puck) {
  for (const x of actors) {
    if (x.goalie) continue;
    const to = x.to;
    x.a.setPos(x.from.x + (to.x - x.from.x) * e, x.from.z + (to.z - x.from.z) * e);
    const pos = x.a.mesh.position;
    const runs = e < 0.9 && Math.hypot(to.x - x.from.x, to.z - x.from.z) > 0.3;
    const want = x.look ? angleTo(pos, x.look) : runs ? angleTo(x.from, to) : angleTo(pos, puck);
    x.a.mesh.rotation.y += wrap(want - x.a.mesh.rotation.y) * Math.min(1, dt * 7);
  }
}
/** D'où tu arrives avec le palet : `from` du schéma, sinon quelques mètres derrière toi. */
function comeFrom({ me, from }) {
  if (from) return from;
  const yaw = angleTo(me, NET);
  return { x: me.x - Math.sin(yaw) * 3, z: Math.max(-28.2, Math.min(28.2, me.z - Math.cos(yaw) * 3)) };
}
/** Palet sur la palette de ce joueur. */
function carry(world, actor) {
  const m = actor.mesh;
  world.puck.position.set(m.position.x + Math.sin(m.rotation.y) * 0.9, 0.02, m.position.z + Math.cos(m.rotation.y) * 0.9);
}
const OUR_GOALIE = { goalie: true, x: 0, z: -25.2 };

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

/**
 * Caméra au plus près, avec toute l'action à l'écran (sous le bandeau, au-dessus des boutons).
 * frame : { pts, dir } ; dir = 1 : on regarde vers le but adverse, -1 : vers le nôtre. Le cadrage est calculé une seule fois.
 */
export function fitView(world, frame) {
  const c = world.camera;
  if (frame.aspect !== c.aspect) {
    frame.aspect = c.aspect;
    c.fov = 40; // objectif long : peu de déformation, les joueurs du fond restent grands
    const tall = c.aspect < 1;
    const pitch = (tall ? 62 : 48) * (Math.PI / 180);
    const [sin, cos, tan] = [Math.sin(pitch), Math.cos(pitch), Math.tan((c.fov * Math.PI) / 360)];
    const box = tall ? { x: 0.84, y0: -0.56, y1: 0.52 } : { x: 0.82, y0: -0.58, y1: 0.3 };
    const mid = (k) => frame.pts.reduce((n, p) => n + p[k], 0) / frame.pts.length;
    const q = c.position.clone();
    c.up.set(0, 1, 0);
    for (let d = 14; d < 90; d *= 1.05) {
      const at = { x: mid('x'), z: mid('z') };
      let b;
      for (let i = 0; i < 5; i++) {
        c.position.set(at.x, sin * d, at.z - frame.dir * cos * d);
        c.near = 2;
        c.far = d + 90;
        c.lookAt(at.x, 0, at.z);
        c.updateProjectionMatrix();
        c.updateMatrixWorld(true);
        b = { x0: 9, x1: -9, y0: 9, y1: -9 };
        for (const p of frame.pts) {
          for (const y of [0, 1.9]) {
            q.set(p.x, y, p.z).project(c);
            if (q.z > 1) q.x = NaN; // derrière la caméra : trop près, on recule
            b = { x0: Math.min(b.x0, q.x), x1: Math.max(b.x1, q.x), y0: Math.min(b.y0, q.y), y1: Math.max(b.y1, q.y) };
          }
        }
        at.x -= (frame.dir * ((b.x0 + b.x1) / 2)) * d * tan * c.aspect;
        at.z += (frame.dir * ((b.y0 + b.y1 - box.y0 - box.y1) / 2) * d * tan) / sin;
      }
      if (b.x0 > -box.x && b.x1 < box.x && b.y0 > box.y0 && b.y1 < box.y1) break;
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

/** « Soutien » : un schéma de jeu (plays.js), en miroir une fois sur deux, avec d'autres numéros. */
function buildSoutien(rand, play) {
  const sx = rand() < 0.5 ? -1 : 1;
  const j = () => (rand() - 0.5) * 0.5;
  const flip = (p, k = 0) => ({ ...p, x: sx * p.x + k * j(), z: p.z + k * j(), ...(p.to ? { to: { x: sx * p.to.x + k * j(), z: p.to.z + k * j() } } : {}) });
  const nums = randomNumbers({ teammates: [{ num: 0 }, ...play.mates] }, rand);
  const carrier = flip(play.carrier);
  const end = finalPos(carrier);
  const carrierNum = nums.get(0);
  return {
    scn: {
      teammates: play.mates.map((m) => ({ ...flip(m), num: nums.get(m.num) })),
      opponents: [...play.opps.map((o) => flip(o, 1)), { goalie: true, x: 0, z: 25.2 }],
    },
    role: 'soutien',
    theme: play.theme,
    prompt: `${play.theme}. ${play.role ? `${play.role}. ` : ''}Le n°${carrierNum} a le palet : où vas-tu (anneau jaune) ?`,
    me: flip(play.me),
    carrierNum,
    carrier: { x: carrier.x, z: carrier.z, to: end },
    options: shuffle([{ ...flip(play.ok), ok: true }, ...play.ko.map((o) => ({ ...flip(o), ok: false }))], rand),
  };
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
  const stats = { reps: 0, hits: 0, times: [], roles: {} };
  const roles = seg.roles || ['soutien', 'duel', 'marquage'];
  // Marquage : seulement les situations où le palet est déjà dans notre zone (pas de hors-jeu).
  const markPool = defPool.filter((x) => String(x.duty).startsWith('mark') && x.opponents.some((o) => o.carrier && o.z <= -7.5));
  const nextPlay = bag(SUPPORT_PLAYS.filter((x) => x.level === pool[0].level), rand);
  let t = 0;
  let trial = null;
  let pause = 0;
  let roleIdx = Math.floor(rand() * roles.length);
  const ANIM = 1.5;

  function newTrial() {
    let tr = null;
    for (let k = 0; k < roles.length && !tr; k++) {
      const role = roles[roleIdx++ % roles.length];
      if (role === 'soutien') tr = buildSoutien(rand, nextPlay());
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
    if (tr.role === 'soutien' && tr.me.z < 0) add(OUR_GOALIE, true);
    // Toi : anneau jaune et « TOI » au-dessus de la tête
    const meA = world.addActor({ team: true, me: true, hand: ctx.hand || 'R' });
    meA.setPos(tr.me.x, tr.me.z);
    if (tr.role === 'soutien') meA.face(tr.carrier.to.x, tr.carrier.to.z); // tu regardes le porteur
    else meA.face(tr.me.x, tr.me.z + 5 * (tr.role === 'duel' || tr.role === 'marquage' ? 1 : -1));
    if (tr.role === 'soutien') {
      // le porteur (coéquipier) et toi (en jaune, là où tu es)
      const c = world.addActor({ team: true, num: tr.carrierNum, hand: 'R' });
      c.setPos(tr.carrier.x, tr.carrier.z);
      c.face(0, 26);
      actors.push({ a: c, from: tr.carrier, to: tr.carrier.to, look: d2(tr.carrier, tr.carrier.to) < 0.3 ? NET : null });
      puckActor = c;
    }
    trial = { ...tr, actors, puckActor, t: 0, frozen: false, done: false, decideT: 0 };
    // Tout ce qui compte est à l'image : joueurs, places proposées, et le porteur du départ à l'arrivée.
    const pts = [tr.me, ...actors.filter((x) => !x.goalie).map((x) => x.to), ...(tr.options || [])];
    if (tr.carrier) pts.push(tr.carrier);
    trial.frame = { pts, dir: tr.role === 'marquage' ? -1 : 1 }; // attaque et duel : vers +z ; marquage : vers notre but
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
    pause = 3; // le temps de lire l'explication
  }

  const detach = onPick(canvas, world, (hit) => {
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
        glide(trial.actors, e, dt, trial.puckActor ? trial.puckActor.mesh.position : NET);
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
        if (trial.puckActor) carry(world, trial.puckActor);
        fitView(world, trial.frame);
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
// Arrêt sur image : un vrai schéma de jeu avance puis se fige ; décider vite.
// Essais « stop » : un adversaire coupe la ligne au dernier moment → on renonce à la passe prévue (on garde le palet,
// ou on joue une autre option qui est restée bonne).
// =====================================================================
const GOOD = 60; // note à partir de laquelle une option est un bon choix de jeu (voir evaluate.js)

/** Prépare un essai. Avec `stop`, un adversaire surgit sur la ligne de la meilleure option, et tout est réévalué avec lui. */
function buildArret(base, rand, stop) {
  const scn = makeVariant(base, rand);
  const plan = evaluate(scn).best;
  if (!stop) return { scn, ev: evaluate(scn), cutter: null };
  const mid = { x: scn.me.x + (plan.target.x - scn.me.x) * 0.4, z: scn.me.z + (plan.target.z - scn.me.z) * 0.4 };
  const cutter = { x: mid.x + (rand() < 0.5 ? -4 : 4), z: mid.z + 1, to: mid };
  return { scn, ev: evaluate({ ...scn, opponents: [...scn.opponents, cutter] }), cutter, plan };
}

/** Juge une réponse : 'keep', 'skate', 'shoot' ou 'pass:n°'. Toute bonne option est acceptée, pas seulement la meilleure. */
function judgeArret({ scn, ev, cutter }, choice) {
  const { best } = ev;
  const top = best.score >= GOOD ? describeOption(best) : 'garder le palet';
  if (choice === 'keep') {
    if (cutter) return { ok: true, text: '✅ Bien vu ! Un adversaire a coupé la ligne : tu gardes le palet.' };
    return best.score >= GOOD ? { ok: false, text: `❌ Tu pouvais jouer : ${top}. ${scn.lesson}` } : { ok: true, text: '✅ Oui : rien n’était ouvert, tu protèges le palet.' };
  }
  const opt = ev.options.find((o) => o.key === choice);
  if (!opt) return { ok: false, text: `❌ Mieux : ${top}.` };
  if (opt.score < GOOD) return { ok: false, text: `❌ ${explain(opt)} Mieux : ${top}.` };
  if (!cutter && opt.key === scn.expect) return { ok: true, text: `✅ ${scn.lesson}` };
  return { ok: true, text: `✅ Bon choix ! ${explain(opt)}${opt.score < best.score - 5 ? ` Encore mieux : ${top}.` : ''}` };
}

function arretSurImage(ctx) {
  const { world, canvas, seg, rand, sfx, pool } = ctx;
  const U = ui('⏸️ Arrêt sur image');
  const stats = { reps: 0, hits: 0, stopReps: 0, stopHits: 0, times: [] };
  let t = 0;
  let trial = null;
  let pause = 0;
  const ANIM = 1.6;
  const nextPlay = bag([...pool, ...PLAYS.filter((x) => x.level === pool[0].level)], rand);

  function newTrial() {
    const tr = buildArret(nextPlay(), rand, rand() < seg.stopRatio);
    const { scn } = tr;
    world.clearActors();
    const actors = [];
    const add = (p, team, extra = {}) => {
      const a = world.addActor({ team, num: p.num, goalie: p.goalie, pickable: team && !p.goalie && !extra.me, hand: p.num % 2 ? 'L' : 'R', ...extra });
      a.setPos(p.x, p.z);
      if (p.goalie) a.face(0, 0);
      else a.face(finalPos(p).x, finalPos(p).z);
      actors.push({ a, from: { x: p.x, z: p.z }, to: finalPos(p), goalie: p.goalie });
      return a;
    };
    for (const m of scn.teammates) add(m, true);
    for (const o of scn.opponents) add(o, false);
    if (scn.me.z < 0) add(OUR_GOALIE, true);
    const meA = add({ ...comeFrom(scn), to: scn.me }, true, { me: true, hand: ctx.hand || 'R' });
    actors.at(-1).look = scn.me.z < NET.z ? NET : { x: scn.me.x * 3, z: scn.me.z }; // tu regardes le jeu (derrière le but : ta course)
    let cutter = null;
    if (tr.cutter) {
      add(tr.cutter, false);
      cutter = actors.pop(); // il surgit au dernier moment
    }
    // Tout ce qu'on peut choisir est à l'image : coéquipiers, adversaires, et le but s'il est à portée.
    const pts = [scn.me, ...actors.filter((x) => !x.goalie).map((x) => x.to)];
    if (tr.cutter) pts.push(tr.cutter);
    if (scn.me.z > 9) pts.push(NET);
    trial = { ...tr, meA, cutter, actors, frame: { pts, dir: 1 }, t: 0, frozen: false, done: false, decideT: 0, go: false };
    U.prompt('👀 Regarde bien…');
    U.feedback('', true);
    U.buttons([]);
  }

  function finish(ok, text) {
    trial.done = true;
    stats.reps += 1;
    if (trial.cutter) stats.stopReps += 1;
    if (ok) {
      stats.hits += 1;
      if (trial.cutter) stats.stopHits += 1;
      sfx.good();
    } else sfx.bad();
    U.feedback(text, ok);
    U.score(`✅ ${stats.hits} / ${stats.reps}`);
    U.buttons([]);
    pause = 3;
  }

  function answer(choice) {
    if (!trial || !trial.frozen || trial.done) return;
    stats.times.push(trial.decideT);
    const { ok, text } = judgeArret(trial, choice);
    trial.go = ok && choice === 'skate'; // bonne lecture : on avance vraiment dans l'espace
    finish(ok, text);
  }

  const detach = onPick(canvas, world, (hit) => {
    if (hit) answer(hit.type === 'shoot' ? 'shoot' : `pass:${hit.num}`);
  });

  world.setStickVisible(false);
  world.setHolding(false);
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
      } else if (!trial.frozen) {
        trial.t += dt;
        const k = Math.min(1, trial.t / ANIM);
        glide(trial.actors, k * k * (3 - 2 * k), dt, trial.meA.mesh.position);
        if (trial.cutter) glide([trial.cutter], Math.max(0, (k - 0.6) / 0.4), dt, trial.meA.mesh.position);
        if (k >= 1) {
          trial.frozen = true;
          U.prompt(`⏸️ ${trial.scn.theme ? `${trial.scn.theme} : à toi` : 'À toi'} ! Touche un coéquipier ou le but, ou choisis en bas.`);
          U.buttons([
            { label: '🛡️ Garder le palet', onClick: () => answer('keep') },
            { label: '⛸️ Avancer avec le palet', onClick: () => answer('skate') },
          ]);
        }
      } else if (!trial.done) {
        trial.decideT += dt;
        U.rep(1 - trial.decideT / seg.decisionTime);
        if (trial.decideT >= seg.decisionTime) finish(false, `⏱️ Trop tard ! ${trial.cutter ? 'La ligne était coupée : garde le palet.' : trial.scn.lesson}`);
      }
      if (trial.go && Math.hypot(NET.x - trial.meA.mesh.position.x, NET.z - trial.meA.mesh.position.z) > 8) {
        trial.v = Math.min(5, (trial.v || 0) + dt * 6);
        const { x, z } = trial.meA.mesh.position;
        const yaw = angleTo({ x, z }, NET);
        trial.meA.setPos(x + Math.sin(yaw) * trial.v * dt, z + Math.cos(yaw) * trial.v * dt);
      }
      carry(world, trial.meA);
      fitView(world, trial.frame);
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
  const plays = [...pool, ...PLAYS.filter((x) => x.level === level)];
  const themes = [...new Set(PLAYS.filter((x) => x.level === level).map((x) => x.theme))];
  const kinds = bag(['where', 'where', 'free', 'free', 'count', 'theme'], rand);
  // Chaque question a son sac : « qui était libre ? » seulement si la passe était la bonne solution.
  const all0 = bag(plays, rand);
  const passes = bag(plays.filter((x) => x.expect.startsWith('pass') && x.teammates.length > 1), rand);
  const named = bag(plays.filter((x) => x.theme), rand);

  function newQuestion() {
    // La scène est vivante : tout le monde patine, puis l'image disparaît. On demande où étaient les joueurs à la fin.
    const kind = kinds();
    const scn = makeVariant((kind === 'free' ? passes : kind === 'theme' ? named : all0)(), rand);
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
    if (me.z < 0) add(OUR_GOALIE, true);
    add({ ...comeFrom(scn), to: { x: me.x, z: me.z } }, true, { me: true, hand: ctx.hand || 'R' });
    const meA = actors.at(-1);
    meA.look = me.z < NET.z ? NET : { x: me.x * 3, z: me.z };
    // Tout ce qu'on peut demander est à l'image, y compris derrière toi.
    const frame = { pts: [me, ...all, ...opps.map(finalPos), ...actors.map((x) => x.from)], dir: 1 };

    // Trois types de questions, en alternance.
    let question;
    let answers;
    let correct;
    const ev = evaluate(scn);
    if (kind === 'theme') {
      question = 'Quelle action viens-tu de voir ?';
      correct = scn.theme;
      answers = shuffle([correct, ...shuffle(themes.filter((x) => x !== correct), rand).slice(0, 3)], rand);
    } else if (kind === 'free') {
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
    q = { scn, meA, me, yaw, actors, frame, question, answers, correct, t: 0, phase: 'look', done: false };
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
    U.feedback(`${ok ? '✅ Bonne mémoire !' : `❌ La bonne réponse : ${q.correct}.`} ${q.scn.theme ? `${q.scn.theme} : ` : ''}${q.scn.lesson}`, ok);
    U.score(`✅ ${stats.hits} / ${stats.reps}`);
    U.buttons([]);
    U.cover(false);
    pause = 3;
  }

  world.setStickVisible(false);
  world.setHolding(false);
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
        glide(q.actors, e, dt, q.meA.a.mesh.position);
        if (q.t >= SHOW) {
          q.phase = 'ask';
          U.cover(true, '❓');
          U.prompt(q.question);
          U.buttons(q.answers.map((a) => ({ label: a, onClick: () => answer(a) })));
        }
      }
      carry(world, q.meA.a);
      fitView(world, q.frame);
      return t >= seg.seconds && pause <= 0;
    },
    destroy() {
      U.buttons([]);
      U.cover(false);
    },
  };
}

export { buildSoutien, buildDuel, buildMarquage, buildArret, judgeArret };

export function createDrill(kind, ctx) {
  if (kind === 'lecture' || kind === 'coupdoeil') return lisLeJeu(ctx);
  if (kind === 'arret') return arretSurImage(ctx);
  return memoire(ctx);
}

export function closeDrillUI() {
  $('#drill').hidden = true;
}
