// Variantes de situations : à partir d'une situation de base, on crée une situation « cousine »
// (miroir gauche/droite, positions légèrement décalées, autres numéros de maillot).
// Les enfants ne peuvent donc pas apprendre les réponses par cœur : ils doivent lire le jeu.
// En attaque, chaque variante est vérifiée avec le moteur d'évaluation : la meilleure option
// doit rester la même et se détacher nettement des autres.
import { evaluate, dist, finalPos, NET } from './evaluate.js';

/** Petit générateur pseudo-aléatoire reproductible (pour les tests). */
export function seededRandom(seed = 1) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const NUM_POOL = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15, 17, 18, 19, 21, 22, 23, 24, 27, 28, 31, 44, 55, 71, 77, 88, 91, 93];

function remapRef(ref, map) {
  if (!ref) return ref;
  const [kind, num] = String(ref).split(':');
  return num != null && map.has(Number(num)) ? `${kind}:${map.get(Number(num))}` : ref;
}

function transform(scn, { mirror, dx, dz, jitter, numbers }, rand) {
  const sx = mirror ? -1 : 1;
  const j = () => (rand() - 0.5) * 2 * jitter;
  const pos = (p, isGoalie) => {
    if (isGoalie) return { x: 0, z: p.z };
    return { x: clamp(sx * p.x + dx + j(), -11.5, 11.5), z: clamp(p.z + dz + j(), -24, 23.5) };
  };
  const moved = (p, extra = {}) => {
    const out = { ...p, ...pos(p, p.goalie), ...extra };
    if (p.to) out.to = { x: clamp(sx * p.to.x + dx, -11.5, 11.5), z: clamp(p.to.z + dz, -24, 23.5) };
    if (p.num != null && numbers.has(p.num)) out.num = numbers.get(p.num);
    if (p.cover != null && numbers.has(p.cover)) out.cover = numbers.get(p.cover);
    if (p.mark != null && numbers.has(p.mark)) out.mark = numbers.get(p.mark);
    return out;
  };
  const out = {
    ...scn,
    id: `${scn.id}~v`,
    me: pos(scn.me, false),
    teammates: scn.teammates.map((t) => moved(t)),
    opponents: scn.opponents.map((o) => moved(o)),
  };
  if (scn.passer) out.passer = moved(scn.passer);
  // Pas de hors-jeu : si le porteur est avant la ligne bleue, ses coéquipiers l'attendent à la ligne.
  const B = 7.5;
  const clampZ = (p, lim, side) => {
    const f = (o) => (o ? { ...o, z: side > 0 ? Math.min(o.z, lim) : Math.max(o.z, lim) } : o);
    return { ...f(p), to: p.to ? f(p.to) : undefined };
  };
  // (En défense, c'est la simulation qui fait attendre les attaquants à la ligne : leur course continue ensuite.)
  if ((!scn.mode || scn.mode === 'attack') && out.me.z < B) {
    out.teammates = out.teammates.map((t) => (t.goalie ? t : clampZ(t, B - 0.3, 1)));
  }
  if (scn.expect) out.expect = remapRef(scn.expect, numbers);
  if (scn.duty) out.duty = remapRef(scn.duty, numbers);
  if (scn.mission) out.mission = scn.mission.replace(/n°(\d+)/g, (m, n) => (numbers.has(Number(n)) ? `n°${numbers.get(Number(n))}` : m));
  return out;
}

function randomNumbers(scn, rand) {
  const used = [scn.passer, ...scn.teammates, ...scn.opponents].filter((p) => p && p.num != null).map((p) => p.num);
  const pool = NUM_POOL.slice();
  const map = new Map();
  for (const n of used) {
    const i = Math.floor(rand() * pool.length);
    map.set(n, pool.splice(i, 1)[0]);
  }
  return map;
}

function attackOk(v) {
  const { best, options } = evaluate(v);
  if (best.key !== v.expect) return false;
  const second = options.filter((o) => o !== best).reduce((a, b) => Math.max(a, b.score), 0);
  return best.score - second >= 10;
}

/**
 * Crée une variante d'une situation. En attaque, on réessaie jusqu'à obtenir une variante
 * dont la meilleure option est inchangée ; sinon on renvoie le simple miroir (toujours valide).
 */
export function makeVariant(scn, rand = Math.random) {
  const defense = scn.mode === 'defense';
  for (let tries = 0; tries < 25; tries++) {
    const v = transform(
      scn,
      {
        mirror: rand() < 0.5,
        dx: defense ? (rand() - 0.5) * 1 : (rand() - 0.5) * 3,
        dz: defense ? (rand() - 0.5) * 1 : (rand() - 0.5) * 3,
        jitter: defense ? 0.3 : 0.6,
        numbers: randomNumbers(scn, rand),
      },
      rand,
    );
    if (defense || attackOk(v)) return v;
  }
  return transform(scn, { mirror: true, dx: 0, dz: 0, jitter: 0, numbers: new Map() }, rand);
}

/**
 * Invente une situation d'attaque : joueurs placés au hasard, puis vérifiée. On ne la garde que si la meilleure
 * option est celle voulue (`want` : 'skate', 'pass' ou 'shoot') et se détache nettement. Les joueurs arrivent en
 * patinant (`spread` : distance maximale des coéquipiers) : ils partent de (x, z) et vont à `to`. Renvoie null si rien ne convient.
 */
export function randomScene(level, want, rand = Math.random, minMates = 1, spread = 12) {
  const [m0, m1, o0, o1] = { U9: [1, 2, 1, 2], U11: [2, 2, 2, 3], U13: [2, 3, 3, 4] }[level] || [2, 2, 2, 3];
  const between = (a, b) => a + rand() * (b - a);
  const int = (a, b) => Math.floor(between(a, b + 1));
  for (let tries = 0; tries < 400; tries++) {
    const nums = NUM_POOL.slice();
    const num = () => nums.splice(Math.floor(rand() * nums.length), 1)[0];
    const me = want === 'shoot' ? { x: between(-5, 5), z: between(16, 21) } : { x: between(-9, 9), z: want === 'skate' ? between(-10, 13) : between(-8, 20) };
    const zMax = me.z < 7.5 ? 7.2 : 23; // pas de hors-jeu
    const inside = (p) => Math.abs(p.x) < 11 && p.z > -20 && p.z < zMax;
    // chacun arrive de quelques mètres plus loin
    const arrive = (to, lim) => {
      const a = rand() * Math.PI * 2;
      const r = between(2, 4.5);
      return { x: clamp(to.x + Math.sin(a) * r, -11.5, 11.5), z: Math.min(lim, clamp(to.z + Math.cos(a) * r, -22, 23.5)), to };
    };
    const mates = [];
    const far = (p, list, d) => list.every((q) => dist(finalPos(q), p) >= d);
    const n = Math.max(minMates, int(m0, m1));
    for (let k = 0; k < 40 && mates.length < n; k++) {
      const a = rand() * Math.PI * 2;
      const r = between(Math.min(5, spread * 0.55), spread);
      const p = { x: me.x + Math.sin(a) * r, z: me.z + Math.cos(a) * r };
      if (inside(p) && far(p, mates, 4.5)) mates.push({ num: num(), ...arrive(p, zMax) });
    }
    if (mates.length < n) continue;
    const opponents = [];
    const no = int(o0, o1);
    for (let k = 0; k < 40 && opponents.length < no; k++) {
      const role = rand();
      let p;
      let from = null;
      if (role < 0.45) {
        const m = mates[Math.floor(rand() * mates.length)]; // il marque un coéquipier, côté but
        const d = dist(m.to, NET) || 1;
        p = { x: m.to.x + ((NET.x - m.to.x) / d) * 1.4, z: m.to.z + ((NET.z - m.to.z) / d) * 1.4 };
        from = { x: clamp(m.x + 1, -11.5, 11.5), z: m.z + 1 };
      } else if (role < 0.7) {
        const d = dist(me, NET) || 1; // il vient sur toi
        const r = between(2.5, 6);
        p = { x: me.x + ((NET.x - me.x) / d) * r + between(-1.5, 1.5), z: me.z + ((NET.z - me.z) / d) * r };
      } else p = spread < 12 ? { x: me.x + between(-spread, spread), z: me.z + between(-spread, spread) } : { x: between(-10, 10), z: clamp(me.z + between(-8, 12), -18, 22) };
      if (Math.abs(p.x) > 11.5 || p.z > 23 || dist(p, me) < 2 || !far(p, opponents, 2.5) || !far(p, mates, 1.2)) continue;
      opponents.push(from ? { ...from, to: p } : arrive(p, 23.5));
    }
    if (!opponents.length) continue;
    const scn = { id: 'alea', level, title: 'Situation surprise', me, teammates: mates, opponents: [...opponents, { goalie: true, x: 0, z: 25.2 }] };
    const { best, options } = evaluate(scn);
    if (best.type !== want) continue;
    const second = options.filter((o) => o !== best).reduce((a, b) => Math.max(a, b.score), 0);
    if (best.score - second < 10) continue;
    return { ...scn, expect: best.key };
  }
  return null;
}
