// Simulation en temps réel d'une situation de jeu : patinage, palet, gardien, coéquipiers et adversaires.
// Aucun rendu ici : le module est testable avec Node (voir tests/sim.test.mjs).
//
// Repère : x = largeur (-13..13), z = longueur (-30..30), le but adverse est en z = +26.
// Orientation (yaw) : la direction avant est (sin yaw, cos yaw) ; augmenter yaw tourne vers la gauche.
//
// Deux modes :
//   - attaque (par défaut) : le joueur reçoit le palet et attaque le but en z = +26 ;
//   - défense (scn.mode === 'defense') : un adversaire a le palet et attaque notre but en z = -26.
//     Le joueur doit tenir sa mission (scn.duty) et récupérer le palet sans encaisser de but.

import { evaluate, gradeDecision, NET } from './evaluate.js';
import { CAGE, GRAVITY, PUCK, netSkin, rinkEdge, stepPuckFree, deflect, steerVelocity, collideBodies, confineSkater } from './physics.js';

export const GOAL_Z = 26;
const OWN_NET = { x: 0, z: -26 };

/** Distance d'un point à la bande (m), coins arrondis compris. */
export const boardDist = (o) => rinkEdge(o.x, o.z).gap;

/**
 * Cibles de tir dans la cage, vues par le tireur qui attaque le but en z = +26
 * (sa gauche à l'écran = x positif). La cible « entre les jambières » suit le gardien.
 */
export const SHOT_ZONES = [
  { id: 'HG', label: 'haut gauche', x: 0.72, y: 1.04 },
  { id: 'HD', label: 'haut droite', x: -0.72, y: 1.04 },
  { id: 'BG', label: 'bas gauche', x: 0.72, y: 0.14 },
  { id: 'BD', label: 'bas droite', x: -0.72, y: 0.14 },
  { id: 'J', label: 'entre les jambières', x: 0, y: 0.1, five: true },
];

/**
 * Style du gardien, tiré au hasard à chaque nouvelle possession (il se replace) : les espaces
 * ouverts changent d'une action à l'autre, on ne peut pas les apprendre par cœur.
 *   glove   : côté de la mitaine dans la cage (x du tireur ; -1 = gardien « normal » qui attrape
 *             de la main gauche, vu de face c'est à droite du tireur)
 *   gloveHigh / blockerHigh : bras hauts (coin haut fermé) ou à mi-hauteur (coin haut ouvert)
 *   five    : jambières écartées (entre les jambières ouvert)
 *   stick   : crosse bien au sol, côté bouclier (coin bas côté bouclier fermé)
 *   padWide : jambière côté mitaine très ouverte (coin bas côté mitaine fermé)
 *   cheat   : collé au poteau proche (> 0 : le côté éloigné s'ouvre) ou trop au centre (< 0)
 */
export function rollGoalieStyle(rand = Math.random) {
  const st = {
    glove: -1, // le gardien dessiné attrape de la main gauche
    gloveHigh: rand() < 0.5,
    blockerHigh: rand() < 0.4,
    five: rand() < 0.5,
    stick: rand() < 0.4,
    padWide: rand() < 0.3,
    cheat: rand() * 0.42,
  };
  // Debout, face au but : au moins un coin reste ouvert (le gardien n'est pas un mur).
  const corners = [
    [0.6, 0.92],
    [-0.6, 0.92],
    [0.6, 0.13],
    [-0.6, 0.13],
  ];
  if (corners.every(([x, y]) => goalieCovers({ x: 0, style: st }, x, y))) {
    const k = Math.floor(rand() * 4);
    if (k === 0 || k === 1) (corners[k][0] * st.glove > 0 ? (st.gloveHigh = false) : (st.blockerHigh = false));
    else corners[k][0] * st.glove > 0 ? (st.padWide = false) : (st.stick = false);
  }
  return st;
}

/**
 * Gardien adverse « vivant » : il prend des attitudes entières, comme un vrai, et ce sont elles qui laissent des trous.
 * Position de base : les coins bas. Papillon trop tôt : les coins hauts. Décalé vers un poteau (`shade`) : tout l'autre
 * côté. En pleine poussée : entre les jambes et derrière lui. Aucune ne dure (voir liveKeeper).
 * Valeurs de 0 à 1 : gloveHigh, blockerHigh, stick, padWide = fermé à 1 ; five = ouvert à 1.
 */
const LIMBS = ['gloveHigh', 'blockerHigh', 'five', 'stick', 'padWide'];
const OPEN = { gloveHigh: 0, blockerHigh: 0, five: 1, stick: 0, padWide: 0 };
const SHADE = 0.2; // décalage du corps (m)
function stances(g) {
  const hi = (s) => (s === g ? 'gloveHigh' : 'blockerHigh');
  const lo = (s) => (s === g ? 'padWide' : 'stick');
  return [
    { shade: 0, open: [lo(1), lo(-1)] },
    { shade: 0, down: true, open: [hi(1), hi(-1)] },
    ...[1, -1].flatMap((s) => [
      { shade: s, open: [hi(-s), lo(-s)] },
      { shade: s, down: true, open: [hi(-s)] },
      { shade: s, push: true, open: ['five', lo(-s)] },
    ]),
  ];
}
/** L'attitude suivante : jamais la même ; de côté, il protège plutôt son poteau proche. */
function pickStance(from, x, rand) {
  const w = from.map((k) => (Math.abs(x) > 2.5 && k.shade * x < 0 ? 0.3 : 1));
  let r = rand() * w.reduce((a, b) => a + b, 0);
  for (let i = 0; i < from.length; i++) if ((r -= w[i]) <= 0) return from[i];
  return from[from.length - 1];
}

/**
 * Silhouette du gardien vue de face : rectangles [x0, x1, y0, y1], x relatif au gardien
 * (dans le repère du tireur : x positif = à gauche à l'écran). Sert au calcul ET au dessin.
 * Debout : corps et jambières au milieu, bras selon le style. Papillon (palet tout près) :
 * tout le bas fermé. Palet sur le côté, tout près : il colle le poteau proche (tout ce côté fermé,
 * le haut du côté éloigné ouvert).
 */
export function goalieShape(keeper) {
  const st = keeper.style || { glove: -1, gloveHigh: false, blockerHigh: false, five: true, stick: false, padWide: false };
  const g = st.glove;
  const side = (a, b, sgn) => (sgn > 0 ? [a, b] : [-b, -a]);
  const R = [];
  if (keeper.post) {
    const n = keeper.post; // côté du poteau proche
    R.push([...side(-0.15, 1.0, n), 0, 1.2]); // collé au poteau : tout le côté proche
    const far = st.live ? (-n === g ? st.padWide : st.stick) : 1;
    const arm = st.live ? (-n === g ? st.gloveHigh : st.blockerHigh) : 0;
    R.push([...side(0, 0.75 + 0.85 * far, -n), 0, 0.3]); // jambière au sol vers le poteau éloigné
    R.push([...side(0, 0.38, -n), 0, 0.9]); // corps
    R.push([...side(0.38, 0.6 + arm, -n), 0.4, 0.8 + 0.42 * arm]); // bras côté éloigné
    return R;
  }
  if (keeper.butterfly) {
    if (st.live) {
      // à genoux, les jambières ne ferment pas toujours tout : un coin bas ou l'entre-jambes peut rester ouvert
      const gap = 0.085 * st.five;
      R.push([...side(gap, 0.46 + 0.4 * st.padWide, g), 0, 0.36], [...side(gap, 0.46 + 0.4 * st.stick, -g), 0, 0.36]);
    } else R.push([-0.86, 0.86, 0, 0.36]); // jambières au sol
    R.push([-0.36, 0.36, st.live ? 0.3 : 0, 0.86]); // corps
    R.push([-0.26, 0.26, 0.86, 0.98], [-0.15, 0.15, 0.98, 1.2]); // épaules, masque
    // Bras : l'un des deux peut fermer son coin haut, jamais les deux (en papillon, on tire haut).
    const gHigh = +st.gloveHigh;
    const bHigh = st.live ? st.blockerHigh : +(st.blockerHigh && !st.gloveHigh);
    R.push([...side(0.36, 0.56 + 0.16 * gHigh, g), 0.4 + 0.1 * gHigh, 0.85 + 0.3 * gHigh]); // mitaine
    R.push([...side(0.36, 0.56 + 0.14 * bHigh, -g), 0.4 + 0.1 * bHigh, 0.85 + 0.27 * bHigh]); // bouclier
    return R;
  }
  const gap = st.live ? 0.085 * st.five : st.five || keeper.moving ? 0.08 : 0; // en déplacement latéral, les jambières s'écartent
  R.push([-0.42, -gap, 0, 0.24], [gap, 0.42, 0, 0.24]); // jambières
  R.push([-0.42, 0.42, 0.22, 0.98], [-0.3, 0.3, 0.98, 1.1], [-0.15, 0.15, 1.1, 1.25]); // corps, épaules, masque
  R.push([...side(0.42, 0.74, g), 0.4 + 0.2 * st.gloveHigh, 0.88 + 0.34 * st.gloveHigh]); // mitaine
  R.push([...side(0.42, 0.64, -g), 0.32 + 0.23 * st.blockerHigh, 0.8 + 0.34 * st.blockerHigh]); // bouclier
  if (st.stick) R.push([...side(0.4, 0.4 + 0.4 * st.stick, -g), 0, 0.2]); // crosse au sol
  if (st.padWide) R.push([...side(0.4, 0.4 + 0.38 * st.padWide, g), 0, 0.24]); // jambière tendue
  return R;
}

/** Le tir est-il pour la mitaine ou le plastron (il garde le palet), ou pour les jambières, la crosse, le bouclier (rebond) ? */
function saveKind(keeper, x, y) {
  const rx = x - keeper.x;
  const g = keeper.style ? keeper.style.glove : -1;
  if (y > 0.34 && Math.abs(rx) > 0.36) return rx * g > 0 ? 'glove' : 'blocker';
  return y > 0.34 ? 'body' : 'pad';
}

/** Le gardien couvre-t-il le point (x, y) de sa cage ? */
export function goalieCovers(keeper, x, y, scale = 1) {
  const rx = (x - keeper.x) / scale;
  return goalieShape(keeper).some(([x0, x1, y0, y1]) => rx >= x0 && rx <= x1 && y >= y0 && y <= y1);
}

/**
 * État des cibles de tir face à un gardien : position dans la cage et ouverture.
 * Le gardien se tient devant sa ligne : on regarde où la trajectoire du tireur (`from`)
 * croise la position du gardien, pas seulement la ligne de but.
 */
export function zoneStatus(keeper, from = null, reach = 0, skaters = [], size = 1, speed = 18, body = null) {
  const netZ = keeper.z > 0 ? GOAL_Z : -GOAL_Z;
  return SHOT_ZONES.map((z) => {
    const x = z.five ? keeper.x : z.x;
    let xAt = x;
    let yAt = z.y;
    // Collé au poteau, le gardien est sur sa ligne de but : pas de projection.
    if (from && !keeper.post && Math.abs(netZ - from.z) > 0.5) {
      const k = (keeper.z - from.z) / (netZ - from.z);
      xAt = from.x + (x - from.x) * k;
// Le palet suit un arc (gravité) : il passe devant le gardien un peu plus haut que la ligne droite,
      // surtout si le tir est lent ou lointain.
      const d = Math.hypot(x - from.x, netZ - from.z);
      const vy = liftFor(d, speed, z.y);
      const t = flightTime(d * k, speed);
      yAt = Math.max(0.03, 0.03 + vy * t - 0.5 * GRAVITY * t * t);
    }
    // Le gardien a le temps de glisser de `reach` mètres vers le tir avant que le palet arrive.
    const k2 = z.five ? keeper : { ...keeper, x: Math.max(-0.8, Math.min(0.8, keeper.x + Math.max(-reach, Math.min(reach, xAt - keeper.x)))) };
    // Un défenseur sur la trajectoire bloque les tirs bas (un tir haut passe au-dessus de sa crosse).
    let blocked = false;
    if (from) {
      for (const sk of skaters) {
        const r = segDist(sk, from, { x, z: netZ });
        const yy = 0.03 + (z.y - 0.03) * r.t;
        if (r.t > 0.05 && r.t < 0.95 && r.d < 0.9 && yy < 0.4) blocked = true;
        if (r.t > 0.05 && r.t < 0.95 && r.d < 0.36 && yy < 1.5) blocked = true; // son corps arrête aussi un tir haut
      }
    }
    // La cible « entre les jambières » se vise sur le gardien lui-même.
    const px = z.five ? keeper.x : xAt;
    let open = !blocked && !goalieCovers(k2, px, yAt, size);
    // Place autour de la cible (0 : fermée, 1 : grand trou) : elle rétrécit quand le gardien la referme.
    let room = 0;
    if (open) {
      const rx = (px - k2.x) / size;
      let gapTo = 1;
      for (const [x0, x1, y0, y1] of goalieShape(k2)) gapTo = Math.min(gapTo, Math.hypot(Math.max(x0 - rx, 0, rx - x1), Math.max(y0 - yAt, 0, yAt - y1)));
      room = Math.min(1, gapTo / (z.five ? 0.085 : 0.16));
    }
    // (Jamais à moins de 40 cm des cibles du bas : deux cibles superposées ne veulent rien dire.)
    // Entre les jambières : on vise le passage sous le gardien, qui est devant la ligne (de côté, ce n'est pas le même point).
    const kz = from && !keeper.post && Math.abs(netZ - from.z) > 0.5 ? (keeper.z - from.z) / (netZ - from.z) : 1;
    const aimX = z.five && from ? Math.max(-0.3, Math.min(0.3, from.x + (keeper.x - from.x) / Math.max(0.3, kz))) : x;
    // En jeu, c'est le corps dessiné qui décide : la cible est ouverte si un palet passe vraiment.
    const gap = body && from ? clearance(body, keeper, from, { x: aimX, y: z.y, z: netZ }, speed) : null;
    if (gap !== null) {
      open = !blocked && gap > PUCK_HIT;
      room = open ? Math.min(1, (gap - PUCK_HIT) / 0.1) : 0;
    }
    return { ...z, x, aimX, blocked, open, room };
  });
}

// Les cibles montrent ce qui est ouvert MAINTENANT (ce que l'enfant voit). Si le gardien a le
// temps de glisser (tir de loin, tir lent), c'est la simulation qui le montre : arrêt.

const LOW = 0.25; // en dessous de cette hauteur visée, le tir part au ras de la glace
const LOFT = 0.36; // pente maximale d'un tir levé (≈ 20°) : de trop loin, il retombe avant le but
/** Temps de vol sur une distance d, avec le frottement de l'air. */
const flightTime = (d, speed) => (Math.exp(PUCK.airDrag * d) - 1) / (PUCK.airDrag * Math.max(4, speed));

/** Vitesse verticale pour que le palet arrive à la hauteur h après une distance d. Un tir bas glisse sur la glace. */
function liftFor(d, speed, h, y0 = 0.03) {
  if (h < LOW) return 0;
  const t = flightTime(d, speed);
  return Math.min(LOFT * speed, (h - y0) / t + 0.5 * GRAVITY * t);
}
/** Place (m) entre la trajectoire d'un tir et le corps du gardien ; null si son corps n'est pas encore chargé. */
function clearance(body, keeper, from, to, speed) {
  const len = to.z - from.z;
  if (Math.abs(len) < 0.5) return null;
  const d = Math.hypot(to.x - from.x, len);
  const vy = liftFor(d, speed, to.y);
  let gap = 9;
  for (let back = 1.9; back >= 0; back -= 0.05) {
    const k = 1 - back / Math.abs(len);
    if (k < 0) continue;
    const t = flightTime(d * k, speed);
    const h = body(keeper, from.x + (to.x - from.x) * k, Math.max(0.03, 0.03 + vy * t - 0.5 * GRAVITY * t * t), from.z + len * k);
    if (!h) return null;
    gap = Math.min(gap, h.d);
  }
  return gap;
}
const PUCK_HIT = 0.035; // rayon du palet
const PASS_MAX = 24; // une passe longue et tendue (m/s)
const POST = 0.915;
const GOALIE_Z = 25.2;
const ME_MAX = 4.8; // vitesse de patinage max (m/s)
const ME_MAX_PUCK = 4.2; // un peu moins vite avec le palet
const ME_BACK = 3.2; // patinage à reculons
const ME_ACCEL = 7; // poussée au départ (m/s²) ; elle faiblit à mesure qu'on prend de la vitesse
const ME_REVERSE = 16; // changement de sens avant ↔ arrière (m/s²) : quasi immédiat
// Rythme général des autres patineurs : ralenti dans la même proportion que le joueur (4,8 / 6,5)
// pour garder l'équilibre des situations.
const PACE = 0.75;
const GLIDE = 1.2; // on glisse longtemps sans pousser (m/s²) : ~4 s pour s'arrêter ; double tap pour freiner
const ME_GRIP = 9; // force latérale que les carres peuvent tenir (m/s²) : au-delà, on dérape
const TOUCH = 0.86; // distance entre deux joueurs qui se touchent (m)
const FACE_RATE = 7; // vitesse à laquelle un patineur pivote (rad/s)
const TURN_MAX = 2.2; // vitesse de rotation au maximum (rad/s, ≈125°/s) : demi-tour en 1,5 s environ
// Écran en portrait (`input.soft`) : l'image est étroite, un virage y paraît bien plus violent. Il est plus lent, démarre
// plus doucement, et le patineur ralentit en tournant pour garder des cercles assez serrés.
const SOFT = { turn: 0.6, lag: 9, slow: 0.45 };
const TURN_CURVE = 1; // courbure de la réponse au pouce : douce près du centre, franche ensuite
export const RING = 46; // px : rayon du rond affiché sous le pouce

/**
 * Pouce → virage (-1 à 1). Au bord du rond, on a tout le virage que demande la DIRECTION du pouce ; aller plus loin ne
 * change rien (un grand geste ne fait pas tourner en toupie). Un léger décalage, quand on croit aller tout droit, est ignoré.
 */
export function thumbTurn(dx, dy) {
  const k = dx / Math.max(RING, Math.hypot(dx, dy));
  return (Math.sign(k) * Math.max(0, Math.abs(k) - 0.06)) / 0.94;
}
/** Réponse exponentielle : petit écart du pouce = rotation douce ; pouce à 90° = rotation très rapide. */
export function turnRate(k) {
  const a = Math.min(1, Math.abs(k));
  return Math.sign(k) * TURN_MAX * (Math.exp(TURN_CURVE * a) - 1) / (Math.exp(TURN_CURVE) - 1);
}
const BRAKE = 10; // arrêt « chasse-neige » après un double tap (m/s²)
const MATE_SPEED = 4.2;

export const fwd = (yaw) => ({ x: Math.sin(yaw), z: Math.cos(yaw) });
/** Vecteur « à droite » du joueur (la droite de l'écran). */
export const rightOf = (yaw) => ({ x: -Math.cos(yaw), z: Math.sin(yaw) });
export const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
export const angleTo = (a, b) => Math.atan2(b.x - a.x, b.z - a.z);
const dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

function segDist(p, a, b) {
  const dx = b.x - a.x;
  const dz = b.z - a.z;
  const l2 = dx * dx + dz * dz || 1e-9;
  const t = ((p.x - a.x) * dx + (p.z - a.z) * dz) / l2;
  const c = clamp(t, 0, 1);
  return { d: Math.hypot(p.x - (a.x + c * dx), p.z - (a.z + c * dz)), t };
}

/** Départ : on regarde le porteur (défense), le but, ou entre le but et le passeur pour les voir tous les deux. */
function startYaw(scn) {
  if (scn.mode === 'defense') return angleTo(scn.me, scn.opponents.find((o) => o.carrier));
  const net = angleTo(scn.me, NET);
  return scn.passer ? wrap(net + wrap(angleTo(scn.me, scn.passer) - net) * 0.5) : net;
}

// Au-delà, une passe arriverait dans le dos : le joueur ne verrait pas le palet (radians).
const SEEN = 1.4; // première passe : bien devant
const SEEN_LATE = 1.75; // ensuite, en patinant : de côté au plus

/**
 * @param scn   situation (voir scenarios.js) ; sans `passer`, le joueur a déjà le palet
 * @param level réglages de la catégorie (voir LEVELS)
 * @param hand  'R' (palette à droite) ou 'L' (palette à gauche)
 */
export function createSim(scn, level, hand = 'R', rand = Math.random) {
  const defense = scn.mode === 'defense';
  const zoneSpeed = 8 + 0.7 * ((level.shotMax ?? 22) - 8); // vitesse d'un tir appuyé, pour dire si une cible est ouverte
  const me = {
    id: 'me',
    isMe: true,
    team: true,
    x: scn.me.x,
    z: scn.me.z,
    yaw: startYaw(scn),
    head: 0,
    speed: 0, // vitesse vers l'avant du corps (négative à reculons)
    side: 0, // vitesse de dérapage, vers sa droite
    vx: 0,
    vz: 0,
  };
  me.face = me.yaw;

  const actors = [];
  const mk = (data, extra) => {
    const a = {
      id: actors.length,
      num: data.num,
      x: data.x,
      z: data.z,
      vx: 0,
      vz: 0,
      start: { x: data.x, z: data.z },
      to: data.to ? { ...data.to } : { x: data.x, z: data.z },
      face: 0,
      hasT: 0,
      hand: data.hand || null, // complété plus bas pour équilibrer droitiers et gauchers
      ...extra,
    };
    a.face = angleTo(a, me);
    actors.push(a);
    return a;
  };
  const passer = !scn.passer ? null : mk(scn.passer, { team: true, role: 'passer' });
  for (const t of scn.teammates) {
    const role = t.goalie ? 'goalie' : t.mark != null ? 'mark' : 'support';
    const a = mk(t, { team: true, goalie: !!t.goalie, role, mark: t.mark });
    if (a.goalie) a.face = 0;
  }
  let carrier = null;
  for (const o of scn.opponents) {
    let role = o.goalie ? 'goalie' : o.presser ? 'presser' : o.cover != null ? 'cover' : 'zone';
    if (defense && !o.goalie) role = 'attacker';
    const a = mk(o, { team: false, goalie: !!o.goalie, role, cover: o.cover });
    if (a.goalie) a.face = Math.PI;
    if (o.carrier) carrier = a;
  }
  // Autant de droitiers que de gauchers dans chaque équipe (à un joueur près si le nombre est impair).
  // On alterne ; les adversaires commencent par un gaucher pour équilibrer aussi l'ensemble de la glace.
  // Une main donnée dans la situation (champ `hand`) est respectée.
  for (const team of [true, false]) {
    const skaters = actors.filter((a) => a.team === team && !a.goalie);
    let right = skaters.filter((a) => a.hand === 'R').length;
    let left = skaters.filter((a) => a.hand === 'L').length;
    const preferLeftFirst = !team;
    for (const a of skaters) {
      if (a.hand) continue;
      if (right < left || (right === left && !preferLeftFirst)) {
        a.hand = 'R';
        right++;
      } else {
        a.hand = 'L';
        left++;
      }
    }
    for (const a of actors) if (a.goalie && !a.hand) a.hand = 'R';
  }
  let body = null; // corps dessiné des gardiens (setBody) : body(gardien, x, y, z) → { d, part }
  const goalie = actors.find((a) => a.goalie && !a.team);
  const ourGoalie = actors.find((a) => a.goalie && a.team);

  const s = {
    t: 0,
    scn,
    level,
    hand,
    me,
    actors,
    passer,
    goalie,
    ourGoalie,
    defense,
    puck: { x: 0, z: 0, y: 0.02, vx: 0, vz: 0, owner: defense ? carrier : passer || me, releasedBy: null, releaseT: -9, shot: false, team: !defense },
    pokeT: 0,
    dutyT: 0,
    dutyOkT: 0,
    dutyNow: null,
    keyMoment: null,
    over: null,
    overT: 0,
    passDone: false,
    received: !defense && !passer, // le palet est déjà sur ta crosse…
    receiveT: passer ? 0 : 0.5 * level.passDelay, // …mais on te laisse le temps de lire le jeu
    releases: [],
    stealT: 0,
    tooHard: false,
    lastPassFromMe: null,
    returned: false, // une-deux : le coéquipier a rendu le palet
    trailMe: [],
    trailPuck: [],
    trailT: 0,
    events: [],
  };

  // ---------- positions de la palette ----------
  const sideOf = (p) => ((p.isMe ? hand : p.hand) === 'L' ? -1 : 1);
  function blade(p) {
    const yaw = p.isMe ? p.yaw : p.face;
    const f = fwd(yaw);
    const side = sideOf(p);
    const r = rightOf(yaw);
    // Côté coup droit, à l'extérieur du patin : vu de dos, le corps ne cache pas le palet. La crosse dessinée le suit.
    return { x: p.x + f.x * 0.85 + r.x * 0.55 * side, z: p.z + f.z * 0.85 + r.z * 0.55 * side };
  }

  function emit(type, data = {}) {
    s.events.push({ type, t: s.t, ...data });
  }

  function end(type, extra = {}) {
    if (s.over) return;
    if (defense && !s.keyMoment) s.keyMoment = { t: s.t, me: { x: me.x, z: me.z }, ideal: s.dutyNow ? s.dutyNow.ideal : null };
    s.over = { type, t: s.t, x: s.puck.x, z: s.puck.z, ...extra };
    emit('over', { over: s.over });
  }

  /** De combien le joueur devrait tourner la tête pour voir ce coéquipier (radians). */
  const outOfSight = (a) => Math.abs(wrap(angleTo(me, a) - me.yaw - me.head));

  /** Trajet du palet poussé par la crosse, de `a` à `b`, dans le repère du joueur (r : côté de la palette, f : devant) : à portée de crosse, jamais dans les patins. */
  function sweep(from, aim, shot) {
    const rel = wrap(aim - (from.isMe ? from.yaw : from.face));
    const sd = sideOf(from);
    const d = { r: -Math.sin(rel) * sd, f: Math.cos(rel) };
    // Les bras ont une longueur : à côté du corps le palet passe au large des patins, devant il reste à portée.
    const near = (r, f) => {
      const x = r > 0.15 && f < 0.6 ? Math.max(0.75, r) : r;
      const y = clamp(f, x > 0.15 ? 0.15 : 0.6, 1.1) - 0.2;
      const k = Math.min(1, 1.12 / Math.hypot(x + 0.12, y));
      return { r: -0.12 + (x + 0.12) * k, f: 0.2 + y * k };
    };
    const b = near(0.55 + d.r * 0.35, 0.85 + d.f * 0.35);
    const L = shot ? 0.95 : 0.7;
    return { a: near(b.r - d.r * L, b.f - d.f * L), b, d, sd };
  }
  /** D'où partira mon tir : le bout du geste, un instant plus tard (c'est de là que les cibles sont ouvertes ou non). */
  function shotFrom() {
    const { b, sd } = sweep(me, angleTo(blade(me), NET), true);
    const [r, f] = [rightOf(me.yaw), fwd(me.yaw)];
    return { x: me.x + r.x * b.r * sd + f.x * b.f + me.vx * 0.15, z: me.z + r.z * b.r * sd + f.z * b.f + me.vz * 0.15 };
  }

  /**
   * Lancer : la crosse ramène le palet, puis le pousse vers la cible jusqu'à la vitesse voulue ; il ne la quitte qu'à la fin (fire).
   *   o.mate : passe dans la course de ce joueur ; o.to : point de la cage visé { x, y, z } (tir) ; o.err : erreur de visée (rad) ;
   *   o.vy : passe levée ; o.ev : événement à annoncer quand le palet part, [type, données].
   */
  function launch(from, aim, speed, shot, o = {}) {
    if (from.stroke) return;
    const { a, b, d, sd } = sweep(from, aim, shot);
    const p = s.puck;
    const yaw = from.isMe ? from.yaw : from.face;
    const [r, f] = [rightOf(yaw), fwd(yaw)];
    const x = p.x - from.x;
    const z = p.z - from.z;
    const at = { r: (x * r.x + z * r.z) * sd, f: x * f.x + z * f.z };
    from.stroke = {
      ...o, aim, speed, shot, at, a, b, t: 0,
      back: d.r > 0.35, // en revers
      t1: Math.min(0.2, 0.2 * Math.hypot(at.r - a.r, at.f - a.f)),
      t2: clamp((2 * Math.hypot(b.r - a.r, b.f - a.f)) / speed, 0.05, 0.14), // en accélérant régulièrement, il finit à la vitesse du lancer
    };
  }

  /** La crosse pousse le palet ; à la fin du geste il part. */
  function stepStroke(o, dt) {
    const k = o.stroke;
    const p = s.puck;
    k.t += dt;
    const u = k.t < k.t1 ? Math.sin((k.t / k.t1) * Math.PI / 2) ** 2 : clamp((k.t - k.t1) / k.t2, 0, 1) ** 2;
    const [a, b] = k.t < k.t1 ? [k.at, k.a] : [k.a, k.b];
    const lr = (a.r + (b.r - a.r) * u) * sideOf(o);
    const lf = a.f + (b.f - a.f) * u;
    const yaw = o.isMe ? o.yaw : o.face;
    const [r, f] = [rightOf(yaw), fwd(yaw)];
    p.x = o.x + r.x * lr + f.x * lf;
    p.z = o.z + r.z * lr + f.z * lf;
    p.y = 0.02;
    const blocked = [goalie, ourGoalie].some((g) => g && dist(g, p) < 0.85); // collé au gardien : le palet part tout de suite
    if (k.t >= k.t1 + k.t2 || (blocked && k.t >= k.t1)) fire(o);
  }

  function fire(from) {
    const { shot, mate, to, err = 0, ev, back, ...k } = from.stroke;
    from.stroke = null;
    const p = s.puck;
    let { aim, vy = 0 } = k;
    // Tout a un peu bougé pendant le geste : on vise d'après la place réelle du palet.
    if (mate) aim = angleTo(p, lead(p, mate.isMe ? { ...blade(me), vx: me.vx, vz: me.vz } : mate, k.speed)) + err;
    if (to) {
      aim = angleTo(p, to) + err;
      vy = liftFor(dist(p, to), k.speed, to.y);
    }
    const f = fwd(aim);
    p.owner = null;
    p.y = 0.03;
    p.vy = vy;
    p.vx = f.x * k.speed;
    p.vz = f.z * k.speed;
    p.releasedBy = from;
    p.releaseT = s.t;
    p.shot = shot;
    p.team = from.team;
    p.speed0 = k.speed;
    p.inNet = 0;
    p.rung = false;
    p.off = null;
    // Accompagnement du geste (dessiné par world.js).
    from.strike = { t: s.t, aim: wrap(aim - (from.isMe ? from.yaw : from.face)), shot, back, power: Math.min(1, k.speed / 26), high: vy > 1 };
    from.load = 0;
    if (ev) emit(...ev);
  }

  /** Armé du tir : il ramène le palet derrière lui en ~0,2 s avant de frapper. Renvoie true quand il est prêt. */
  function windup(a, dt) {
    a.loading = true;
    a.load = Math.min(1, (a.load || 0) + dt / 0.2);
    return a.load >= 1;
  }

  function gain(a) {
    const p = s.puck;
    // Le palet ne se téléporte pas sur la palette : elle recule un peu avec lui, puis le ramène (amorti de la réception).
    const b = a.goalie ? a : blade(a);
    const soft = Math.min(0.6, 5 / (Math.hypot(p.vx - a.vx, p.vz - a.vz) || 1));
    p.off = { x: p.x - b.x, z: p.z - b.z, vx: (p.vx - a.vx) * soft, vz: (p.vz - a.vz) * soft }; // la palette recule avec le palet
    p.inNet = 0;
    p.vy = 0;
    p.owner = a;
    p.vx = 0;
    p.vz = 0;
    p.shot = false;
    if (s.rebound) s.reboundT = s.t; // celui qui prend le rebond a le temps de le jouer
    s.rebound = null;
    a.hasT = 0;
    if (a.isMe) {
      if (!s.received) s.receiveT = s.t;
      s.received = true;
      emit('receive');
    } else if (a.team) emit('mateReceive', { num: a.num });
  }

  /** Point visé pour une passe vers `target`, en anticipant son déplacement. */
  function lead(from, target, speed) {
    const t = dist(from, target) / speed;
    return { x: target.x + (target.vx || 0) * t, z: target.z + (target.vz || 0) * t };
  }

  /**
   * Aucun joueur de l'équipe adverse (`team` = équipe qui joue le palet) sur la trajectoire ?
   * Avec `speed` (vitesse de la passe), on anticipe : où sera chaque adversaire quand le palet passera ?
   */
  function laneClear(from, to, width, team = true, speed = 0) {
    const skaters = team ? actors : [me, ...actors];
    const L = dist(from, to);
    return !skaters.some((o) => {
      if (o.team === team || o.goalie) return false;
      const near = (q) => {
        const { d, t } = segDist(q, from, to);
        if (t > 0 && t <= 0.08 && d < 0.45) return true; // un corps juste devant la palette
        return t > 0.08 && t < 0.92 && d < width;
      };
      if (near(o)) return true;
      if (!speed) return false;
      const when = clamp(segDist(o, from, to).t, 0, 1) * (L / speed);
      return near({ x: o.x + o.vx * when, z: o.z + o.vz * when });
    });
  }

  /** Le joueur est-il tourné vers sa cible ? (il faut finir de pivoter avant de tirer) */
  const facing = (a, t) => Math.abs(wrap(angleTo(a, t) - a.face)) < 0.5;

  // ---------- déplacements ----------
  /** Pousse vers un point : la vitesse change progressivement (inertie), et on ralentit à temps pour s'arrêter dessus. */
  function moveTo(a, target, speed, dt) {
    speed *= PACE;
    target = onside(a, target);
    const dx = target.x - a.x;
    const dz = target.z - a.z;
    const d = Math.hypot(dx, dz) || 1e-6;
    const v = Math.min(speed, Math.sqrt(2 * 4 * d), d * 5);
    a.steered = true;
    if (!a.launched) {
      // La situation est un instant pris en plein jeu : les joueurs sont déjà lancés.
      a.launched = true;
      a.vx = (dx / d) * v;
      a.vz = (dz / d) * v;
      return;
    }
    steerVelocity(a, (dx / d) * v, (dz / d) * v, dt, { vmax: 6 });
  }

  // ---------- palet libre ----------
  /** Où sera le palet libre, tous les quarts de seconde. */
  function puckPath() {
    const p = s.puck;
    const v = Math.hypot(p.vx, p.vz);
    return Array.from({ length: 15 }, (_, i) => {
      const t = i * 0.25;
      const d = v < 0.1 ? 0 : Math.min(v * t - 0.35 * t * t, (v * v) / 1.4) / v;
      return { t, x: clamp(p.x + p.vx * d, -12.3, 12.3), z: clamp(p.z + p.vz * d, -29.3, 29.3) };
    });
  }
  let race = { t: -1 };
  /**
   * Un palet libre se dispute : dans chaque équipe, celui qui peut y être le premier y va, là où le palet SERA.
   * Il part à la rencontre d'une passe ; l'adversaire, lui, ne réagit qu'une fois la passe ratée. Le joueur est prioritaire.
   * Renvoie l'endroit où ce joueur doit aller, ou null si ce n'est pas à lui.
   */
  function chase(a) {
    if (race.t !== s.t) {
      race = { t: s.t };
      const p = s.puck;
      const since = s.t - p.releaseT;
      const first = p.releasedBy && p.releasedBy.role === 'passer' && !s.received;
      if (!p.owner && !p.inNet && !first && !(p.shot && since < 1) && since > 0.2) {
        const path = puckPath();
        const reach = (o, v) => {
          const at = path.find((q) => dist(o, q) <= 0.9 + v * q.t);
          return { o, at: at || path.at(-1), time: at ? at.t : 9 + dist(o, path.at(-1)) };
        };
        const fastest = (list, v) => list.filter((o) => !o.goalie && !(o.stunT > 0) && !(o === p.releasedBy && since < 0.6)).map((o) => reach(o, v)).sort((x, y) => x.time - y.time)[0];
        const mine = fastest(actors.filter((o) => o.team), MATE_SPEED * PACE);
        if (mine && (since > 2.5 || mine.time < reach(me, ME_MAX).time - 0.3)) race.mate = mine;
        if (since > (p.team && !p.postT ? 0.9 : 0.4) || Math.hypot(p.vx, p.vz) < 3) race.opp = fastest(actors.filter((o) => !o.team), level.presser * PACE);
      }
    }
    const r = a.team ? race.mate : race.opp;
    return r && r.o === a ? r.at : null;
  }

  // ---------- hors-jeu ----------
  // Ligne bleue offensive : z = +7,5 pour notre équipe (qui attaque vers +z), z = -7,5 pour l'adversaire.
  // Un joueur sans palet ne doit pas entrer dans la zone offensive avant le palet : il attend à la ligne.
  const BLUE = 7.5;
  function puckZ() {
    const p = s.puck;
    return p.owner ? p.owner.z : p.z;
  }
  function onside(a, target) {
    if (a.goalie || a.isMe || s.puck.owner === a) return target;
    const pz = puckZ();
    if (a.team && pz < BLUE && target.z > BLUE - 0.3) return { x: target.x, z: BLUE - 0.3 };
    if (!a.team && pz > -BLUE && target.z < -BLUE + 0.3) return { x: target.x, z: -BLUE + 0.3 };
    return target;
  }
  /** Le palet vient d'entrer dans une zone offensive : un attaquant sans palet y était-il déjà ? */
  function checkOffside(prevZ) {
    const z = puckZ();
    const owner = s.puck.owner;
    const players = [me, ...actors.filter((a) => !a.goalie)];
    if (prevZ < BLUE && z >= BLUE) {
      const off = players.find((a) => a.team && a !== owner && a.z > BLUE + 0.4);
      if (off) end('offside', { team: true, num: off.isMe ? null : off.num, isMe: !!off.isMe });
    } else if (prevZ > -BLUE && z <= -BLUE) {
      const off = players.find((a) => !a.team && a !== owner && a.z < -BLUE - 0.4);
      if (off) end('offside', { team: false, num: off.num });
    }
  }

  /** Vitesse réelle du joueur → vitesse vers l'avant + dérapage. */
  function splitMe() {
    const f = fwd(me.yaw);
    const r = rightOf(me.yaw);
    me.speed = me.vx * f.x + me.vz * f.z;
    me.side = me.vx * r.x + me.vz * r.z;
  }

  /**
   * Palet libre : si le pouce pousse vers lui, le joueur s'aligne dessus au lieu de le dépasser, et freine pour ne pas
   * tourner autour. Le pouce de l'autre côté garde toujours la main ; une passe ou un tir en vol ne l'attire pas.
   */
  function seekPuck(input) {
    const p = s.puck;
    if (!input.skate || p.owner || Math.hypot(p.vx, p.vz) > 7) return input;
    const q = { x: p.x + p.vx * 0.3, z: p.z + p.vz * 0.3 };
    const rel = wrap(angleTo(me, q) - me.yaw); // + = à sa gauche
    const want = clamp(-rel * 2.5, -1, 1);
    const turn = input.turn || 0;
    let turnTo;
    if (turn * want > 0) turnTo = Math.sign(turn) * Math.min(Math.abs(turn), Math.abs(want));
    else if (Math.abs(rel) < 0.7 && Math.abs(turn) < 0.4) turnTo = want;
    else return input;
    // À cette vitesse, son virage est-il trop large pour passer sur le palet ? Alors il freine et pivote.
    const wide = me.speed > 0.3 && dist(me, q) < (2.4 * me.speed * Math.sin(Math.min(Math.PI / 2, Math.abs(rel)))) / (TURN_MAX * (input.soft ? SOFT.turn : 1));
    return { ...input, turn: turnTo, skate: !wide, brake: wide };
  }

  function stepMe(dt, input) {
    const holding = s.puck.owner === me;
    const max = holding ? ME_MAX_PUCK : ME_MAX;
    if (input.brake) me.braking = true;
    if (input.skate || input.back) me.braking = false;
    if (input.back) {
      // Reculer : vitesse selon la distance du pouce, comme en avant.
      // Si on allait encore en avant, on freine fort pour changer de sens tout de suite.
      const target = -ME_BACK * clamp(input.throttle ?? 1, 0.4, 1);
      const acc = me.speed > 0 ? ME_REVERSE : ME_ACCEL;
      if (me.speed > target) me.speed = Math.max(target, me.speed - acc * dt);
      else me.speed = Math.min(target, me.speed + GLIDE * dt);
    }
    else if (input.skate) {
      // Vitesse visée selon la distance du pouce ; au-dessus, on ralentit en glissant.
      const bend = input.soft ? SOFT.slow * Math.abs(clamp(input.turn || 0, -1, 1)) : 0;
      const target = max * clamp(input.throttle ?? 1, 0.3, 1) * (1 - bend);
      // Si on reculait encore, on freine fort pour repartir en avant tout de suite.
      const acc = me.speed < 0 ? ME_REVERSE : ME_ACCEL;
      // La poussée faiblit quand on va vite : on démarre fort, puis on plafonne.
      const push = me.speed < 0 ? acc : acc * (1 - 0.7 * Math.min(1, me.speed / ME_MAX));
      if (me.speed < target) me.speed = Math.min(target, me.speed + push * dt);
      else me.speed = Math.max(target, me.speed - (GLIDE + 6 * bend) * dt);
    }
    else {
      // Sans pousser, on glisse en ralentissant peu à peu ; après un double tap, on freine fort.
      const decel = me.braking ? BRAKE : GLIDE;
      me.speed -= Math.sign(me.speed) * Math.min(Math.abs(me.speed), decel * dt);
      if (me.speed === 0) me.braking = false;
    }
    // Les carres : quand le corps tourne, l'élan continue tout droit et les lames le ramènent dans l'axe.
    // À petite vitesse c'est immédiat ; à fond et en virage serré, on dérape un peu avant d'accrocher.
    const f0 = fwd(me.yaw);
    const r0 = rightOf(me.yaw);
    me.vx = f0.x * me.speed + r0.x * me.side;
    me.vz = f0.z * me.speed + r0.z * me.side;
    // On peut tourner même à l'arrêt (pivot sur les patins), pour faire demi-tour facilement.
    // La rotation démarre et s'arrête en douceur (≈ 0,1 s) : plus de virage saccadé quand le pouce tremble.
    const wantTurn = turnRate(clamp(input.turn || 0, -1, 1)) * (input.turnBoost || 1) * (input.soft ? SOFT.turn : 1);
    me.turnV = (me.turnV || 0) + (wantTurn - (me.turnV || 0)) * (1 - Math.exp(-dt * (input.soft ? SOFT.lag : 13)));
    me.yaw = wrap(me.yaw - me.turnV * dt);
    splitMe();
    const side = Math.sign(me.side) * Math.max(0, Math.abs(me.side) - ME_GRIP * dt);
    // Un virage sur les carres garde presque toute la vitesse ; un dérapage en coûte.
    const kept = me.braking ? 0 : 0.92 * (me.side ** 2 - side ** 2);
    me.speed = (me.speed < 0 ? -1 : 1) * Math.sqrt(me.speed ** 2 + kept);
    me.side = side;
    // La tête suit le corps (plus de regard séparé) ; on garde la possibilité pour plus tard.
    const headTarget = input.headAngle != null ? clamp(input.headAngle, -Math.PI, Math.PI) : clamp(input.head || 0, -1, 1) * 2.3;
    me.head += (headTarget - me.head) * Math.min(1, dt * 6);
    const f = fwd(me.yaw);
    const r = rightOf(me.yaw);
    me.vx = f.x * me.speed + r.x * me.side;
    me.vz = f.z * me.speed + r.z * me.side;
    me.x += me.vx * dt;
    me.z += me.vz * dt;
    me.face = me.yaw;
  }

  /**
   * Coéquipier qui se rend disponible : il cherche un espace libre où le porteur peut lui faire la passe (ligne
   * dégagée, loin des adversaires, pas collé à un autre coéquipier) et y va vite. Il change d'idée si ça se ferme.
   */
  function openSpot(a, c) {
    const from = blade(c);
    const behind = a.role === 'passer'; // le dernier reste en soutien, derrière ou à côté du porteur
    const opps = actors.filter((o) => !o.team && !o.goalie);
    const mates = actors.filter((o) => o.team && !o.goalie && o !== a && o !== c);
    if (c !== me) mates.push(me);
    const zMax = puckZ() < BLUE ? BLUE - 0.4 : 24;
    const score = (q) => {
      if (q.z > zMax || rinkEdge(q.x, q.z).gap < 1.4) return -1e9;
      const d = dist(q, from);
      let v = laneClear(from, q, 1.4) ? 40 : 0;
      v += 6 * Math.min(5, ...opps.map((o) => dist(o, q)));
      v -= 3 * Math.max(0, 4.5 - d) * 3 + 2 * Math.max(0, d - 11);
      v += behind ? -1.5 * Math.max(0, q.z - c.z + 1) : 0.9 * clamp(q.z - c.z, -8, 8);
      const net = dist(q, NET);
      if (!behind && net > 4 && net < 11 && Math.abs(q.x) < 7) v += 8; // prêt à marquer
      for (const m of mates) v -= 9 * Math.max(0, 5 - dist(m.spot || m, q));
      const line = segDist(q, from, NET);
      if (line.t > 0.05 && line.d < 1.5) v -= 25; // il ne gêne pas le tir
      return v - 1.6 * dist(a, q);
    };
    let best = a.spot || { x: a.x, z: a.z };
    let top = score(best) + 8; // il garde son idée tant qu'elle reste bonne
    for (const r of [5, 7.5, 10]) {
      for (let k = 0; k < 16; k++) {
        const t = (k * Math.PI) / 8;
        const q = { x: from.x + Math.sin(t) * r, z: from.z + Math.cos(t) * r };
        const v = score(q);
        if (v > top) [best, top] = [q, v];
      }
    }
    return best;
  }
  /** Peut-on lui faire la passe tout de suite ? */
  function isFree(a, c) {
    return dist(a, c) > 2.5 && laneClear(blade(c), a, 1.2) && !actors.some((o) => !o.team && !o.goalie && dist(o, a) < 2.2);
  }

  function mateAI(a, dt) {
    const p = s.puck;
    if (a.goalie) return goalieAI(a, dt);
    const free = chase(a);
    if (free) {
      moveTo(a, free, 6, dt);
      a.face = angleTo(a, p);
      return;
    }
    if (a.role === 'mark') {
      // Défenseur partenaire : reste entre « son » attaquant et notre but.
      const target = actors.find((o) => !o.team && o.num === a.mark);
      if (target) {
        const d = dist(target, OWN_NET) || 1;
        moveTo(a, { x: target.x + ((OWN_NET.x - target.x) / d) * 2.2, z: target.z + ((OWN_NET.z - target.z) / d) * 2.2 }, 4.2, dt);
      }
      a.face = angleTo(a, p);
      return;
    }
    if (p.owner === a) {
      a.hasT += dt;
      if (a.stroke) return; // il glisse en finissant son geste
      if (a.role === 'passer' && !s.received) {
        // Le passeur envoie le palet au joueur après le délai prévu.
        // Il la donne plus tôt si le joueur part et va le perdre de vue ; déjà dépassé, il le rattrape d'abord.
        const off = outOfSight(a);
        if (off > SEEN && s.t < level.passDelay + 3) {
          const net = angleTo(me, NET);
          const s0 = Math.sign(a.x - me.x) || 1;
          moveTo(a, { x: clamp(me.x + s0 * 4, -11, 11), z: Math.min(22, me.z + 4 * Math.cos(net)) }, 7, dt);
        } else if ((s.t >= level.passDelay || (s.t > 0.4 && Math.abs(me.speed) > 1 && (off > SEEN - 0.4 || dist(a, me) < 3.5))) && !s.passDone) {
          s.passDone = true;
          const speed = 12;
          const target = lead(blade(a), { ...blade(me), vx: me.vx, vz: me.vz }, speed);
          launch(a, angleTo(blade(a), target), speed, false, { mate: me, ev: ['pass', { from: a.num }] });
        }
        a.face = angleTo(a, me);
        return;
      }
      const toNet = dist(a, NET);
      const shoot = (speed) => {
        const v = Math.min(speed, level.shotMax ?? 22);
        const zs = goalie ? zoneStatus(goalie, a, 0, actors.filter((o) => !o.team && !o.goalie), level.goalieSize ?? 1, zoneSpeed, body).filter((z) => z.open) : [];
        const z = zs.length ? zs[Math.floor(rand() * zs.length)] : { x: goalie && goalie.x > 0 ? -0.7 : 0.7, y: 0.15 };
        const b = blade(a);
        const err = 0.03 * dist(b, NET);
        const tx = (z.aimX ?? z.x) + (rand() - 0.5) * 2 * err;
        const ty = clamp(z.y + (rand() - 0.5) * 2 * err * 0.6, 0.05, 1.4);
        launch(a, angleTo(b, { x: tx, z: GOAL_Z }), v, true, { to: { x: tx, y: ty, z: GOAL_Z }, ev: ['mateShot', { num: a.num }] });
      };
      // Une-deux (dans certains exercices) : si le joueur s'est bien démarqué — personne à moins de
      // 3 m, ligne de passe libre, et mieux placé que le porteur pour aller au but — le coéquipier
      // lui rend le palet. Sinon il garde le palet un moment pour lui laisser le temps de se démarquer.
      if (scn.giveGo && s.lastPassFromMe === a.num && !s.returned) {
        const meOpen = !actors.some((o) => !o.team && !o.goalie && dist(o, me) < 3);
        const better = dist(me, NET) < toNet + 2;
        // Il vise l'endroit où le joueur SERA : c'est cette ligne-là qui doit être libre.
        const target = lead(blade(a), { ...blade(me), vx: me.vx, vz: me.vz }, 13);
        const stillOpen = !actors.some((o) => !o.team && !o.goalie && dist(o, target) < 2.2);
        if (a.hasT > 0.45 && meOpen && stillOpen && better && outOfSight(a) < SEEN_LATE && laneClear(blade(a), target, 1.3, true, 13)) {
          launch(a, angleTo(blade(a), target), 13, false, { mate: me, ev: ['pass', { from: a.num, giveGo: true }] });
          s.returned = true;
          return;
        }
        if (a.hasT < 2.5 && !actors.some((o) => !o.team && !o.goalie && dist(o, a) < 3.6)) {
          moveTo(a, { x: a.x * 0.8, z: Math.min(22, a.z + 1.5) }, 2.4, dt);
          a.face = angleTo(a, me);
          return;
        }
      }
      if (a.hasT > 0.3 && toNet < 12 && facing(a, NET) && laneClear(a, NET, 1.1)) {
        a.face = angleTo(a, NET);
        if (!windup(a, dt)) return;
        shoot(21);
        return;
      }
      if (a.hasT > 1.1) {
        // Libre et mieux placé que toi, il porte le palet au lieu de te le rendre.
        const meOpen = !actors.some((o) => !o.team && !o.goalie && dist(o, me) < 2.2);
        const pressed = actors.some((o) => !o.team && !o.goalie && dist(o, a) < 3.6);
        if (meOpen && outOfSight(a) < SEEN_LATE && dist(me, NET) < toNet + (pressed ? 4 : -1) && laneClear(blade(a), me, 1.4, true, 13)) {
          const target = lead(blade(a), { ...blade(me), vx: me.vx, vz: me.vz }, 13);
          launch(a, angleTo(blade(a), target), 13, false, { mate: me, ev: ['pass', { from: a.num }] });
          return;
        }
        if (a.hasT > 2.2 && toNet < 15 && laneClear(a, NET, 0.9)) {
          a.face = angleTo(a, NET);
          if (!windup(a, dt)) return;
          shoot(19);
          return;
        }
      }
      // Pressé, ou un joueur libre est bien mieux placé : il fait circuler le palet (toi compris, si tu te démarques).
      const opps = actors.filter((o) => !o.team && !o.goalie);
      const press = Math.min(99, ...opps.map((o) => dist(o, a)));
      if (a.hasT > 0.35) {
        const from = blade(a);
        let pick = null;
        for (const t of [me, ...actors]) {
          if (!t.team || t.goalie || t === a || !isFree(t, a) || (t.isMe && outOfSight(a) > SEEN_LATE)) continue;
          const to = lead(from, t.isMe ? { ...blade(me), vx: me.vx, vz: me.vz } : t, 13);
          if (dist(from, to) > 18 || rinkEdge(to.x, to.z).gap < 0.6 || !laneClear(from, to, 1.4, true, 13)) continue;
          const gain = toNet - dist(t, NET);
          if (gain < (press < 3.6 ? -12 : 4)) continue;
          const v = gain + (t.isMe ? 3 : 0);
          if (!pick || v > pick.v) pick = { t, to, v };
        }
        if (pick) {
          launch(a, angleTo(from, pick.to), 13, false, { mate: pick.t, ev: ['pass', { from: a.num, giveGo: pick.t.isMe }] });
          return;
        }
      }
      // Sinon il avance vers le but en contournant l'adversaire le plus proche.
      let go = null;
      for (const turn of [0, 0.5, -0.5, 1, -1, 1.6, -1.6]) {
        const f = fwd(angleTo(a, NET) + turn);
        const q = { x: a.x + f.x * 3, z: Math.min(22, a.z + f.z * 3) };
        if (rinkEdge(q.x, q.z).gap < 0.9) continue;
        const v = 2 * Math.min(5, ...opps.map((o) => dist({ x: o.x + o.vx * 0.5, z: o.z + o.vz * 0.5 }, q))) - 1.2 * Math.abs(turn) - (a.goTurn === turn ? 0 : 0.6);
        if (!go || v > go.v) go = { q, v, turn };
      }
      a.goTurn = go ? go.turn : 0;
      moveTo(a, go ? go.q : { x: a.x * 0.6, z: Math.min(22, a.z + 3) }, 4.4, dt);
      a.face = angleTo(a, NET);
      return;
    }
    const c = !defense && s.received && p.owner && p.owner.team && !p.owner.goalie ? p.owner : null;
    if (c) {
      a.freeT = isFree(a, c) ? (a.freeT || 0) + dt : 0;
      const free = a.freeT > 0.15;
      if (free && !a.free && s.t - (s.callT ?? -9) > 1.2 && c === me) {
        s.callT = s.t;
        emit('call', { num: a.num }); // il tape la glace avec sa crosse pour demander le palet
      }
      a.free = free;
      // Un court instant pour laisser lire la situation de départ, puis il se démarque.
      if (s.t - s.receiveT > 0.5) {
        a.think = (a.think ?? (a.id % 3) * 0.1) - dt;
        if (a.think <= 0) {
          a.think = 0.3;
          a.spot = openSpot(a, c);
        }
        if (a.spot) {
          moveTo(a, a.spot, Math.min(6, level.presser + 2.2), dt);
          a.face = angleTo(a, p);
          return;
        }
      }
    } else {
      a.free = false;
      a.freeT = 0;
      a.spot = null;
    }
    let target = a.role === 'passer' ? a.start : a.to;
    // Une fois le palet entré dans la zone, l'ailier qui attendait à la ligne bleue rentre à son tour.
    if (a.role === 'support' && puckZ() >= BLUE && target.z > 5 && target.z < BLUE) target = { x: target.x, z: target.z + 6 };
    moveTo(a, target, MATE_SPEED, dt);
    a.face = angleTo(a, p);
  }

  const HOLE_T = level.holeTime ?? 0.8; // durée d'une attitude (s de jeu)
  /** Le gardien adverse change d'attitude, donc de trous : plus vite quand le tireur se déplace sur le côté. */
  function liveKeeper(a, dt, fresh) {
    const p = s.puck;
    let st = a.style;
    if (!st || !st.live) {
      st = a.style = { ...rollGoalieStyle(rand), live: true, goal: null };
      fresh = true;
    }
    const near = Math.hypot(p.x, GOAL_Z - p.z);
    // Il ne tombe en papillon que si un tir menace : on arme, ou le palet est proche.
    const next = (ok) => pickStance(st.all.filter((k) => k !== st.now && (!k.down || (!st.now.down && (me.load > 0 || near < 9))) && ok(k)), p.x, rand);
    if (fresh) {
      // Nouvelle possession : il se replace. Après une passe, il traverse encore sa cage : faire circuler le palet paie.
      st.all ??= stances(st.glove);
      st.now ??= st.all[0];
      st.now = next((k) => !s.received || k.push);
      st.next = HOLE_T;
    }
    if (p.owner === me) {
      // vitesse du tireur en travers du but : l'angle change, le gardien doit s'ajuster
      const nx = p.x;
      const nz = GOAL_Z - p.z;
      const d = Math.hypot(nx, nz) || 1;
      const across = Math.abs(me.vx * nz + me.vz * nx) / d;
      // Au début de la visée, on laisse toujours le temps de voir les trous ouverts.
      // puis ils se referment l'un après l'autre : attendre, c'est perdre sa chance.
      if (me.load > 0 && !st.aimed) st.next = clamp(st.next, HOLE_T * 0.3, HOLE_T * 0.45);
      st.aimed = me.load > 0;
      if (d < 20) st.next -= dt * (0.7 + 0.3 * Math.min(1, Math.hypot(me.vx, me.vz) / 4) + 0.5 * Math.min(1, across / 4));
      if (st.next <= 0) {
        st.next = HOLE_T * (0.8 + 0.4 * rand());
        st.now = next(() => true);
      }
    }
    const step = dt / (HOLE_T * 0.3);
    for (const k of LIMBS) {
      const to = st.now.open.includes(k) ? OPEN[k] : 1 - OPEN[k];
      st[k] = fresh && !s.received ? to : clamp(st[k] + clamp(to - st[k], -step, step), 0, 1);
    }
    st.lean = (st.lean || 0) + clamp(st.now.shade * SHADE - (st.lean || 0), -dt * level.goalie * 0.3, dt * level.goalie * 0.3);
  }

  /** Gardien : se place sur la bissectrice, puis plonge vers la trajectoire d'un tir (après un temps de réaction). */
  function goalieAI(a, dt) {
    const p = s.puck;
    const netZ = a.team ? -GOAL_Z : GOAL_Z;
    const sign = Math.sign(netZ);
    const planeZ = netZ - sign * (GOAL_Z - GOALIE_Z);
    a.z = planeZ;
    let tx;
    // Notre gardien est un peu moins vif que le leur : en défense, c'est d'abord au joueur de travailler.
    const reaction = (level.goalieReaction ?? 0.2) + (a.team ? 0.12 : 0);
    // Suivre un tir demande de le lire puis de pousser d'une jambe : plus lent que de se replacer.
    const speed = level.goalie * (a.team ? 0.6 : 1) * (p.shot && !p.owner ? (a.team ? 0.28 : 0.2) : 1);
    const flying = (p.shot && !p.owner) || !!(p.owner && p.owner.stroke && p.owner.stroke.shot); // le tir est parti, ou la crosse est déjà en train de le pousser
    const reacting = flying && (!!p.owner || s.t - p.releaseT < reaction);
    if (reacting) tx = a.x;
    else if (!p.owner && p.vz * sign > 2 && (planeZ - p.z) * sign > 0) {
      const tt = (planeZ - p.z) / p.vz;
      tx = p.x + p.vx * tt;
      // Déjà bien placé : il ne bouge pas (se décaler ouvrirait un trou).
      const ty = Math.max(0.02, p.y + p.vy * tt - 0.5 * GRAVITY * tt * tt);
      if (goalieCovers(a, tx, ty, a.team ? 1 : (level.goalieSize ?? 1))) tx = a.x;
    } else {
      const d = Math.hypot(p.x, netZ - p.z) || 1;
      tx = (p.x / d) * 0.8;
      // Selon son style, il colle plus ou moins le poteau proche (le côté éloigné s'ouvre).
      if (a.style && Math.abs(p.x) > 1) tx += Math.sign(p.x) * a.style.cheat * Math.min(1, Math.abs(p.x) / 5);
    }
    if (a.post && !reacting) tx = a.post * 0.75; // collé au poteau proche
    if (a.style && a.style.lean && !a.post && !reacting && p.owner) tx += a.style.lean;
    if (a.beat > 0 && !reacting && p.owner) tx += a.beatDir.x * 0.3; // à contre-pied
    tx = clamp(tx, -0.8, 0.8);
    // Il doit pousser pour partir et freiner pour s'arrêter (≈ 0,1 s pour lancer une glissade).
    const want = clamp((tx - a.x) * 12, -speed, speed);
    const push = level.goalie * (a.team ? 0.6 : 1) * 10;
    a.vx += clamp(want - a.vx, -push * dt, push * dt);
    a.x = clamp(a.x + a.vx * dt, -0.85, 0.85);
    // Il reste face au jeu : il suit le palet du regard et des épaules, mais ne se retourne pas quand le
    // palet est tout près, en train d'arriver sur lui ou déjà dans sa mitaine.
    if (p.owner !== a && !p.shot && dist(a, p) > 1.6) {
      const out = a.team ? 0 : Math.PI;
      const want = clamp(wrap(angleTo(a, p) - out), -1.15, 1.15);
      const now = wrap(a.face - out);
      a.face = wrap(out + now + (want - now) * (1 - Math.exp(-dt * 10)));
    }
    // Le palet est tout près : le gardien se met en papillon (tout le bas fermé, les coins hauts ouverts).
    // Posture : en papillon quand le palet est tout près ; elle ne change pas pendant un tir.
    // Nouvelle possession : le gardien se replace, avec un style tiré au hasard.
    const fresh = !!p.owner && p.owner !== a.lastOwner;
    if (!a.team && !flying) {
      if (fresh) a.lastOwner = p.owner;
      liveKeeper(a, dt, fresh);
    } else if (fresh && !flying) {
      a.lastOwner = p.owner;
      a.style = rollGoalieStyle(rand);
      a.style.glove = a.team ? 1 : -1; // il attrape toujours de la main gauche, comme on le voit à l'écran
    }
    if (!flying) {
      const close = Math.hypot(p.x, netZ - p.z);
      a.butterfly = close < (a.team ? 8.5 : 5) || !!(a.style && a.style.live && a.style.now.down);
      // Palet sur le côté, tout près (angle fermé) : il colle le poteau proche.
      a.post = close < 6 && Math.abs(p.x) > 3 ? Math.sign(p.x) : 0;
      a.moving = Math.abs(a.vx) > 0.6;
    }
  }

  function oppAI(a, dt) {
    const p = s.puck;
    if (a.goalie) return goalieAI(a, dt);
    if (a.role === 'attacker') return attackerAI(a, dt);
    if (p.owner === a) return;
    const free = !(a.beat > 0) && chase(a);
    if (free) {
      moveTo(a, free, level.presser + 1, dt);
      a.face = angleTo(a, p);
      return;
    }
    // Le passeur de départ n'est pas attaqué : la situation commence quand le joueur reçoit le palet.
    // Il laisse un petit temps au joueur après la réception (plus long chez les petits).
    const settled = s.received && s.t - s.receiveT >= (level.pressDelay ?? 0);
    const carrier = settled && p.owner && p.owner.team && p.owner.role !== 'passer' ? p.owner : null;
    let target;
    let speed = 3.4;
    if (a.role === 'presser') {
      speed = level.presser;
      if (carrier && dist(a, carrier) < 16) target = carrier;
      else target = a.to;
      // Il se place juste devant le porteur plutôt que de le traverser.
      if (target === carrier) {
        const d = dist(a, carrier) || 1;
        target = { x: carrier.x + ((a.x - carrier.x) / d) * 0.7, z: carrier.z + ((a.z - carrier.z) / d) * 0.7 };
      }
    } else if (a.role === 'cover') {
      const tm = actors.find((m) => m.team && m.num === a.cover);
      if (tm) {
        // Il suit avec un temps de retard : un démarrage ou un changement de direction libère l'attaquant.
        const see = (a.see ||= { x: tm.x, z: tm.z });
        const k = 1 - Math.exp(-dt / (level.coverLag ?? 0.5));
        see.x += (tm.x - see.x) * k;
        see.z += (tm.z - see.z) * k;
        const d = dist(see, NET) || 1;
        target = { x: see.x + ((NET.x - see.x) / d) * 1.3, z: see.z + ((NET.z - see.z) / d) * 1.3 };
      } else target = a.to;
    } else {
      // Défense de zone : garde sa place, glisse un peu vers le palet.
      target = { x: a.to.x + (p.x - a.to.x) * 0.25, z: a.to.z };
      speed = 3;
    }
    if (a.beat > 0) {
      target = { x: a.x + a.beatDir.x, z: a.z + a.beatDir.z };
      speed = 2.2;
    }
    moveTo(a, target, speed, dt);
    a.face = angleTo(a, p);
  }


  // ---------- attaquants adverses (mode défense) ----------
  const defenders = () => [me, ...actors.filter((t) => t.team && !t.goalie)];

  function keyMoment() {
    if (s.keyMoment) return;
    s.keyMoment = { t: s.t, me: { x: me.x, z: me.z }, ideal: s.dutyNow ? s.dutyNow.ideal : null };
  }

  function attackerAI(a, dt) {
    const p = s.puck;
    // Sonné par un contact ou coincé à la bande : il ne bouge plus un instant.
    if (a.stunT > 0) {
      a.stunT -= dt;
      return; // il subit l'élan du choc, sans pouvoir patiner
    }
    if (p.owner === a) {
      a.hasT += dt;
      if (a.stroke) return; // il glisse en finissant son geste
      const toNet = dist(a, OWN_NET);
      const shoot = (speed, forced = false) => {
        const v = Math.min(speed, level.shotMax ?? 22);
        const zs = ourGoalie ? zoneStatus(ourGoalie, a, 0, [me, ...actors.filter((o) => o.team && !o.goalie)], 1, 18, body).filter((z) => z.open) : [];
        const z = zs.length && rand() < 0.5 ? zs[Math.floor(rand() * zs.length)] : { x: (rand() - 0.5) * 1.6, y: 0.1 + rand() * 0.9 };
        const b = blade(a);
        // Plus le tir est lointain, moins il est précis.
        // Tir forcé (aucune solution de passe) : beaucoup moins précis.
        // Sous la pression d'un défenseur (à moins de 2,5 m), le tir est aussi moins précis.
        const pressed = defenders().some((d) => dist(d, a) < 2.5);
        const err = 0.05 * dist(b, OWN_NET) * (forced ? 2.5 : 1) * (pressed ? 1.8 : 1);
        const tx = z.x + (rand() - 0.5) * 2 * err;
        const ty = clamp(z.y + (rand() - 0.5) * 2 * err * 0.6, 0.05, 1.4);
        launch(a, angleTo(b, { x: tx, z: -GOAL_Z }), v, true, { to: { x: tx, y: ty, z: -GOAL_Z }, ev: ['oppShot', { num: a.num }] });
      };
      if (a.hasT > 0.35 && toNet < 11 && facing(a, OWN_NET) && laneClear(blade(a), OWN_NET, 1.1, false)) {
        a.face = angleTo(a, OWN_NET);
        if (!windup(a, dt)) return;
        keyMoment();
        shoot(19);
        return;
      }
      // Pressé par le joueur (à moins de 3,5 m) ou collé par un coéquipier.
      // Il voit aussi venir un joueur qui lui fonce droit dessus : il compte la distance qui restera dans 0,8 s, le temps de son geste.
      const toward = ((a.x - me.x) * me.vx + (a.z - me.z) * me.vz) / (dist(me, a) || 1);
      const closing = toward > 0.97 * Math.hypot(me.vx, me.vz) ? toward : 0;
      const pressured = dist(me, a) - 0.8 * closing < 3.5 || defenders().some((d) => dist(d, a) < 1.5);
      // Pressé, près du but, ou après ~2 s de possession : il cherche un coéquipier libre.
      if (a.hasT > level.passReact && (pressured || toNet < 9 || a.hasT > 2 + level.passReact)) {
        let best = null;
        for (const m of actors) {
          if (m.team || m === a || m.goalie) continue;
          if (dist(m, OWN_NET) > toNet + 3) continue; // on joue vers l'avant, pas en retrait
          const open = !defenders().some((d) => dist(d, m) < 2);
          if (open && laneClear(blade(a), lead(blade(a), m, 15), 1.3, false, 15)) {
            const sc = -dist(m, OWN_NET);
            if (!best || sc > best.sc) best = { m, sc };
          }
        }
        if (best) {
          keyMoment();
          const target = lead(blade(a), best.m, 15);
          launch(a, angleTo(blade(a), target), 15, false, { mate: best.m, ev: ['oppPass', { from: a.num, to: best.m.num }] });
          a.gone = true;
          return;
        }
      }
      if (a.hasT > 7) {
        a.face = angleTo(a, OWN_NET);
        if (!windup(a, dt)) return;
        keyMoment();
        shoot(17, true);
        return;
      }
      // Fonce vers l'enclave en contournant le défenseur qui se trouve devant.
      const target = { x: clamp(a.x * 0.6, -4, 4), z: -19 };
      const blocker = defenders().find((d) => dist(d, a) < 3.5 && dist(d, OWN_NET) < dist(a, OWN_NET));
      if (blocker) target.x = clamp(a.x + (a.x >= blocker.x ? 3 : -3), -11, 11);
      moveTo(a, target, level.attack, dt);
      a.face = angleTo(a, OWN_NET);
      return;
    }
    const free = chase(a);
    if (free) moveTo(a, free, level.attack, dt);
    // Après sa passe, il file au but pour être de nouveau disponible (il ne retourne pas à sa place).
    else moveTo(a, a.gone ? { x: clamp(a.x * 0.7, -5, 5), z: -17 } : a.to, level.attack * 0.9, dt);
    a.face = angleTo(a, p);
  }

  /** Mission du joueur en défense : est-il bien placé, et où aurait-il dû être ? */
  function dutyState() {
    const p = s.puck;
    const c = p.owner && !p.owner.team && !p.owner.goalie ? p.owner : null;
    if (!c) return null;
    const [kind, numStr] = String(scn.duty).split(':');
    const num = Number(numStr);
    if (kind === 'goalside') {
      const d = dist(c, OWN_NET) || 1;
      const ideal = { x: c.x + ((OWN_NET.x - c.x) / d) * 2, z: c.z + ((OWN_NET.z - c.z) / d) * 2 };
      const ok = dist(me, OWN_NET) < dist(c, OWN_NET) - 0.3 && segDist(me, c, OWN_NET).d < 1.8;
      return { ok, ideal };
    }
    const target = actors.find((o) => !o.team && o.num === num);
    if (!target) return null;
    if (kind === 'lane') {
      if (target === c) return null;
      const from = blade(c);
      const ideal = { x: from.x + (target.x - from.x) * 0.55, z: from.z + (target.z - from.z) * 0.55 };
      const r = segDist(me, from, target);
      // Sur la ligne de passe, ou collé au receveur du côté du but : dans les deux cas la passe est coupée.
      const onLane = r.d < 2 && r.t > 0.08 && r.t < 0.92;
      const onReceiver = dist(me, target) < 2.5 && dist(me, OWN_NET) < dist(target, OWN_NET);
      return { ok: onLane || onReceiver, ideal };
    }
    // mark
    const d = dist(target, OWN_NET) || 1;
    const ideal = { x: target.x + ((OWN_NET.x - target.x) / d) * 1.2, z: target.z + ((OWN_NET.z - target.z) / d) * 1.2 };
    return { ok: dist(me, target) < 2.5 && dist(me, OWN_NET) < dist(target, OWN_NET), ideal };
  }

  // ---------- palet ----------
  const NETS = [
    { z: GOAL_Z, sign: 1, keeper: goalie, save: 'save', goal: 'goal', wide: 'wide' },
    { z: -GOAL_Z, sign: -1, keeper: ourGoalie, save: 'saveUs', goal: 'goalAgainst', wide: 'wideAgainst' },
  ];

  function onPuckHit(kind, impact) {
    if (kind === 'net') {
      if (s.puck.rung) return; // un tir dans le filet : un seul son
      s.puck.rung = true;
    }
    emit('bounce', { kind, impact });
    // Le poteau ou la bande renvoie le tir : le palet est de nouveau à tout le monde.
    if (kind === 'post' && s.puck.shot && !s.over) {
      s.puck.shot = false;
      s.puck.postT = s.t;
      emit('post');
    }
  }

  /** Un adversaire se met devant un tir de notre équipe : le palet lui rebondit dessus, amorti, et reste en jeu. */
  function blockShot(a) {
    const p = s.puck;
    p.shot = false;
    p.vx *= 0.5;
    p.vz *= 0.5;
    s.rebound = { net: NETS[0], still: 0, blocked: true };
    s.reboundT = s.t;
    emit('blocked', { num: a.num });
  }

  /** Le gardien touche le palet : il le tient (action finie, renvoie true), ou il y a rebond et le palet est vraiment jouable. */
  function goalieSave(net, { x, y, z, part }) {
    const p = s.puck;
    const k = net.keeper;
    const speed = Math.hypot(p.vx, p.vz);
    p.x = x;
    p.z = z;
    const hard = clamp((speed - 7) / 8, 0, 1); // un tir mou est toujours maîtrisé
    if ((part === 'pad' || part === 'blocker') && rand() < 0.8 * hard) {
      const out = Math.sign(x - k.x || rand() - 0.5);
      p.vx = p.vx * 0.2 + out * (1.5 + 0.12 * speed) * (0.7 + 0.6 * rand());
      p.vz = -net.sign * speed * (0.12 + 0.12 * rand());
      p.vy = part === 'blocker' ? 0.5 : 0.8 * rand();
      p.shot = false;
      p.team = k.team;
      p.releasedBy = k;
      p.releaseT = s.t;
      s.rebound = { net, still: 0 };
      s.reboundT = s.t;
      emit('rebound', { part });
      return false;
    }
    gain(k); // jamais de palet libre à l'écran quand l'action est finie
    p.y = y;
    end(net.save, { part });
    return true;
  }

  /** Où le palet touche-t-il ce gardien ? Sur son corps dessiné (en jeu), sinon sur sa silhouette, au passage de son plan (sans écran). */
  function touch(net, prev) {
    const p = s.puck;
    const k = net.keeper;
    const plane = net.z - net.sign * (GOAL_Z - GOALIE_Z);
    if (!k || p.vz * net.sign <= 0 || Math.abs(p.z - plane) > 1.4) return null;
    const at = { x: p.x, y: p.y, z: p.z };
    const h = body && body(k, p.x, p.y, p.z);
    if (h) return h.d < PUCK_HIT && (p.shot || p.vz * net.sign > Math.abs(p.vx)) ? { ...at, part: h.part } : null; // une passe en travers n'est pas un tir
    const crossed = (prev.z - plane) * net.sign < 0 && (p.z - plane) * net.sign >= 0;
    if (!crossed || !goalieCovers(k, p.x, p.y, k.team ? 1 : (level.goalieSize ?? 1))) return null;
    return { ...at, z: plane - net.sign * 0.12, part: saveKind(k, p.x, p.y) };
  }

  /** Palet libre (rebond, poteau, passe) contre un gardien : il ricoche sur ce qu'on voit, il ne le traverse pas. */
  function bounceOff(k) {
    const p = s.puck;
    if (!body || p.shot || p.inNet || dist(k, p) > 1.4) return;
    const gap = (x, z, y = p.y) => body(k, x, y, z)?.d ?? 9;
    const d = gap(p.x, p.z);
    if (d >= PUCK_HIT) return;
    let nx = gap(p.x + 0.02, p.z) - gap(p.x - 0.02, p.z);
    let nz = gap(p.x, p.z + 0.02) - gap(p.x, p.z - 0.02);
    let ny = Math.max(0, gap(p.x, p.z, p.y + 0.02) - gap(p.x, p.z, p.y - 0.02)); // il retombe sur une jambière : il rebondit dessus
    if (Math.hypot(nx, ny, nz) < 1e-4) [nx, ny, nz] = [p.x - k.x, 0, p.z - k.z]; // une jambière est venue dessus : il est repoussé vers l'extérieur
    const l = Math.hypot(nx, ny, nz) || 1;
    nx /= l;
    ny /= l;
    nz /= l;
    p.x += nx * (PUCK_HIT - d);
    p.y += ny * (PUCK_HIT - d);
    p.z += nz * (PUCK_HIT - d);
    const vn = p.vx * nx + p.vy * ny + p.vz * nz;
    if (vn < 0) {
      p.vx -= 1.3 * vn * nx;
      p.vy -= 1.3 * vn * ny;
      p.vz -= 1.3 * vn * nz;
    }
  }

  /** Palet sur la crosse contre la cage : le filet et les poteaux l'arrêtent ; poussé derrière la ligne par la bouche, c'est un but. */
  function carriedAtNet(o, z0) {
    const p = s.puck;
    const net = NETS[p.z > 0 ? 0 : 1];
    const z = (p.z - net.z) * net.sign;
    if (z <= 0 || z > 1.5 || Math.abs(p.x) > 1.3) return;
    const k = netSkin(p.x, p.y, z);
    if (k.d > PUCK.r) return;
    if ((z0 - net.z) * net.sign > 0 || Math.abs(p.x) > POST) {
      p.x += k.nx * (PUCK.r - k.d);
      p.z += k.nz * net.sign * (PUCK.r - k.d);
    } else if (s.over || o.team === (net.sign < 0)) p.z = net.z - 0.04 * net.sign;
    else {
      p.owner = null;
      p.inNet = net.sign;
      p.vx = o.vx;
      p.vz = net.sign * Math.max(1.5, o.vz * net.sign);
      end(net.goal, { scorer: o });
    }
  }

  function stepPuck(dt) {
    const p = s.puck;
    for (const a of [me, ...actors]) if (a.stroke && (a !== p.owner || s.over)) a.stroke = null; // palet perdu pendant le geste
    if (p.owner) {
      const o = p.owner;
      const b = o.goalie ? o : blade(o);
      if (o.stroke) return stepStroke(o, dt);
      p.off = p.off || { x: 0, z: 0, vx: 0, vz: 0 };
      if (!o.goalie) {
        // Réception : la palette cède dans le sens du palet, puis le ramène sans rebond (≈ 0,25 s).
        const W = 18;
        const e = Math.exp(-W * dt);
        for (const c of ['x', 'z']) {
          const j = (p.off[`v${c}`] + W * p.off[c]) * dt;
          p.off[c] = (p.off[c] + j) * e;
          p.off[`v${c}`] = (p.off[`v${c}`] - W * j) * e;
        }
        p.y = 0.02;
      }
      // Dribble : le palet passe d'un côté à l'autre de la palette, plus large en patinant tranquillement,
      // plus serré à pleine vitesse. En armant un tir, il est ramené en arrière, du côté de la palette.
      const v = Math.hypot(o.vx, o.vz);
      const yaw = o.isMe ? o.yaw : o.face;
      const r = rightOf(yaw);
      const f = fwd(yaw);
      const sd = sideOf(o);
      const load = o.goalie ? 0 : o.load || 0;
      p.dribT = (p.dribT || 0) + dt * (5.5 + 0.7 * v);
      const amp = o.goalie ? 0 : (0.05 + 0.1 * Math.min(1, v / 2) - 0.05 * clamp((v - 3) / 2, 0, 1)) * (1 - load);
      const lat = amp * Math.sin(p.dribT) + load * 0.22 * sd;
      const lon = 0.35 * amp * Math.cos(2 * p.dribT) - load * 0.42;
      if (o.goalie && s.over && s.over.part !== 'glove') {
        // Seule la mitaine garde le palet à la vue de tous : sinon il tombe et le gardien se couche dessus.
        const k = Math.exp(-dt * 9);
        p.y = Math.max(0.02, p.y - 2.5 * dt);
        p.off.x *= k;
        p.off.z *= k;
      }
      p.x = b.x + p.off.x + r.x * lat + f.x * lon;
      const z0 = p.z;
      p.z = b.z + p.off.z + r.z * lat + f.z * lon;
      if (!o.goalie) carriedAtNet(o, z0);
      return;
    }
    const firstPass = p.releasedBy && p.releasedBy.role === 'passer' && !s.received;
    stepPuckFree(
      p,
      dt,
      (prev) => {
        for (const net of NETS) {
          const hit = !s.over && touch(net, prev);
          if (hit) {
            if (goalieSave(net, hit)) return true;
            continue;
          }
          if (net.keeper) bounceOff(net.keeper);
          if (s.over) continue;
          if ((prev.z - net.z) * net.sign < 0 && (p.z - net.z) * net.sign >= 0) {
            if (p.inNet === net.sign) {
              end(net.goal, { scorer: p.releasedBy }); // il continue sa course jusque dans le filet
              return false;
            }
            if (p.shot) end(net.wide);
          }
        }
        // Un palet qu'on ne contrôle pas (levé, trop fort) ricoche sur les corps.
        if (!s.over && !firstPass && p.y < 1.5) {
          for (const a of [me, ...actors]) {
            if (a.goalie || (a === p.releasedBy && s.t - p.releaseT < 0.35)) continue;
            const v = deflect(p, a, 0.3);
            if (v > 1) {
              emit('bounce', { kind: 'body', impact: v });
              if (p.shot && p.team && !a.team) blockShot(a);
              else if (p.shot && !p.team && a.team) end('recovered', { how: a.isMe ? 'block' : 'mate', num: a.num });
              p.shot = false;
            }
          }
        }
        return false;
      },
      onPuckHit,
    );
    if (s.over || p.owner) return;

    // Rebond : le gardien couvre un palet qui traîne devant lui, si aucun attaquant n'arrive.
    if (s.rebound && s.rebound.net.keeper) {
      const { net } = s.rebound;
      const k = net.keeper;
      const near = dist(k, p) < 1.3 && Math.hypot(p.vx, p.vz) < 2;
      const rival = [me, ...actors].some((a) => !a.goalie && a.team !== k.team && dist(a, p) < 2.5);
      s.rebound.still = near && !rival ? s.rebound.still + dt : 0;
      if (s.rebound.still > 0.8) {
        gain(k);
        end(net.save, { part: 'cover' });
        return;
      }
    }

    // Qui récupère le palet ?
    const since = s.t - p.releaseT;
    const sp2 = Math.hypot(p.vx, p.vz);
    const lifted = p.y > 0.3; // palet levé : il passe au-dessus des crosses
    const meReach = lifted ? 0 : defense && !p.team ? (since < 0.15 ? 0 : sp2 > 12 ? 0.62 : 0.95) : 0.95;
    if (!(p.releasedBy === me && since < 0.35) && dist(blade(me), p) < meReach && sp2 < 27) {
      let how = !p.team && p.shot ? 'block' : !p.team && sp2 > 0.5 ? 'intercept' : 'loose';
      if (s.freed && s.t - s.freed.t < 2.5) how = s.freed.how; // palet libéré par toi (crosse levée, contact)
      gain(me);
      if (defense) end('recovered', { how });
      return;
    }
    for (const a of actors) {
      if (a.goalie || (a === p.releasedBy && since < 0.35) || a.stunT > 0) continue;
      // La première passe (du passeur vers le joueur) est pour lui seul.
      if (p.releasedBy && p.releasedBy.role === 'passer' && !s.received) continue;
      const b = blade(a);
      if (lifted && !(a.team && p.y < 0.7)) continue;
      if (defense) {
        if (dist(b, p) < 0.82 || dist(a, p) < 0.95) {
          if (a.team) {
            if (sp2 < 4) {
              gain(a);
              end('recovered', { how: 'mate', num: a.num });
              return;
            }
            continue;
          }
          if (since > 0.12 && sp2 < 24) {
            gain(a);
            return;
          }
        }
        continue;
      }
      if (a.team) {
        if (dist(b, p) < 1.15 || dist(a, p) < 1.0) {
          if (sp2 > 22) {
            s.tooHard = true; // trop fort : il ne peut pas l'amortir
            continue;
          }
          gain(a);
          return;
        }
      } else {
        // Juste après la passe, le palet est encore sur la palette : pas d'interception immédiate.
        if (s.rebound ? s.t - s.reboundT < 1.1 : since < 0.12) continue; // un rebond surprend la défense : le joueur qui suit son tir a sa chance
        const r = sp2 > 20 ? 0.6 : 0.95;
        if (dist(b, p) < r - 0.13 || dist(a, p) < r) {
          if (p.team && p.shot) {
            deflect(p, a, dist(a, p) + 0.01); // sa crosse ou sa jambe : le palet repart devant lui
            blockShot(a);
            return;
          }
          const how = s.rebound ? (s.rebound.blocked ? 'blocked' : 'rebound') : undefined;
          const type = p.team && !s.rebound && sp2 > 0.5 ? 'intercept' : 'lost';
          gain(a);
          end(type, { how });
          return;
        }
      }
    }
  }

  // ---------- défense : crosse levée et contact physique ----------
  // Règles des jeunes (jusqu'en U13 : pas de mise en échec, mais le contact est permis) :
  //   - coincer le porteur contre la bande en arrivant de côté ou de face : PERMIS et valorisé ;
  //   - contact d'épaule en glace ouverte, à vitesse raisonnable : permis, il perd le palet ;
  //   - par derrière, ou en chargeant à pleine vitesse : PÉNALITÉ (action arrêtée).
  function freePuck(from, vx, vz, how) {
    const p = s.puck;
    const b = blade(from);
    p.owner = null;
    // coincé ou bousculé, le palet reste dans ses pieds ; crosse levée, il reste où était la palette
    const k = how === 'lift' ? 1 : 0.45;
    p.x = from.x + (b.x - from.x) * k;
    p.z = from.z + (b.z - from.z) * k;
    p.y = 0.02;
    p.vy = 0;
    p.vx = vx;
    p.vz = vz;
    p.releasedBy = from;
    p.releaseT = s.t;
    p.shot = false;
    p.team = false;
    s.freed = { t: s.t, how };
  }

  /** Lever la crosse du porteur : il faut être tout près (à côté ou derrière lui). */
  function stickLift() {
    if (!defense || s.over) return null;
    if (s.t < (s.liftCD || 0)) return { ok: false, why: 'wait' };
    s.liftCD = s.t + 0.8;
    const c = s.puck.owner;
    if (!c || c.team || c.goalie) {
      emit('lift', { ok: false, why: 'noCarrier' });
      return { ok: false, why: 'noCarrier' };
    }
    const d = dist(me, c);
    if (d > 1.8) {
      emit('lift', { ok: false, why: 'far', d });
      return { ok: false, why: 'far', d };
    }
    // Le palet reste là où il était, il glisse à peine : à toi de le prendre.
    const h = Math.hypot(c.vx, c.vz) > 0.3 ? { x: c.vx, z: c.vz } : fwd(c.face);
    const hn = Math.hypot(h.x, h.z) || 1;
    c.stunT = 0.6;
    freePuck(c, (h.x / hn) * 0.8, (h.z / hn) * 0.8, 'lift');
    s.lifts = (s.lifts || 0) + 1;
    emit('lift', { ok: true });
    return { ok: true };
  }

  function stepContact() {
    for (const a of actors) {
      if (a.goalie || a.team) continue;
      const d = dist(me, a);
      if (d >= TOUCH || d < 1e-4) continue;
      const nx = (me.x - a.x) / d;
      const nz = (me.z - a.z) / d;
      if (!defense || s.puck.owner !== a || a.stunT > 0 || s.t - (s.contactT ?? -9) < 0.6) continue;
      s.contactT = s.t;
      const sp = Math.abs(me.speed);
      const hv = Math.hypot(a.vx, a.vz) > 0.3 ? { x: a.vx, z: a.vz } : fwd(a.face);
      const hn = Math.hypot(hv.x, hv.z) || 1;
      // Vient-on de derrière lui ? (on arrive dans son dos, du côté opposé à sa course)
      const fromBehind = ((hv.x / hn) * nx + (hv.z / hn) * nz) < -0.55;
      const boards = boardDist(a) < 1.7;
      if (fromBehind && sp > 1.2) {
        end('penalty', { kind: boards ? 'boardsBehind' : 'behind' });
        return;
      }
      if (!boards && sp > 4.3) {
        end('penalty', { kind: 'charge' });
        return;
      }
      if (boards) {
        // Coincé contre la bande : il s'arrête, le palet reste à ses pieds, tu le récupères.
        a.stunT = 1.2;
        freePuck(a, -nx * 0.4, -nz * 0.4, 'pin');
        emit('contact', { kind: 'pin' });
      } else if (sp > 0.8) {
        // Contact d'épaule en glace ouverte : il perd l'équilibre et le contrôle du palet.
        a.stunT = 0.5;
        freePuck(a, (hv.x / hn) * 1.2, (hv.z / hn) * 1.2, 'contact');
        emit('contact', { kind: 'contact' });
      }
    }
  }

  /** Corps, bandes et cage : chacun a une masse et garde son élan ; un choc le partage entre les deux joueurs. */
  function stepBodies(dt) {
    const skaters = actors.filter((a) => !a.goalie);
    for (const a of skaters) {
      if (!a.steered) {
        // Il ne pousse pas : il se laisse glisser, ou il est emporté par un choc.
        const v = Math.hypot(a.vx, a.vz);
        const k = v > 0 ? Math.max(0, v - (a.stunT > 0 ? 3 : 2.5) * dt) / v : 0;
        a.vx *= k;
        a.vz *= k;
      }
      a.x += a.vx * dt;
      a.z += a.vz * dt;
    }
    const all = [me, ...actors];
    for (let i = 0; i < all.length; i++) {
      for (let j = i + 1; j < all.length; j++) {
        const a = all[i];
        const b = all[j];
        if (a.goalie && b.goalie) continue;
        // Un gardien est large (jambières, bras) : on le contourne sans marcher sur ses jambes.
        const wide = (k, o) => (k.goalie ? { x: clamp(o.x, k.x - 0.45, k.x + 0.45), z: k.z, vx: k.vx, vz: k.vz || 0 } : k);
        const hit = collideBodies(wide(a, b), wide(b, a), a.goalie || b.goalie ? 1.05 : 0.8, {
          ma: a.goalie ? Infinity : 1, mb: b.goalie ? Infinity : 1 });
        if (hit > 1.5) emit('bounce', { kind: 'body', impact: hit });
      }
    }
    for (const a of [me, ...skaters]) {
      const hit = confineSkater(a);
      if (hit > 2.2) emit('bounce', { kind: 'player', impact: hit, isMe: !!a.isMe });
    }
    splitMe();
  }

  /**
   * Feinte : un vrai changement de côté devant un adversaire peut le mettre à contre-pied. S'il mord, il part du côté où tu allais,
   * ne peut plus te prendre le palet un instant, et l'espace s'ouvre de l'autre côté. Pareil pour le gardien.
   * Il mord plus souvent si on coupe vif, franchement et à la bonne distance ; moins aux grands niveaux et si on répète.
   */
  const cuts = new Map(); // adversaire → course la plus franche sur un côté : côté (par rapport à lui), cap, moment
  function stepFeint(dt) {
    for (const a of actors) if (a.beat > 0) a.beat -= dt;
    if (defense || s.puck.owner !== me) return cuts.clear();
    const f = fwd(me.yaw);
    for (const a of actors) {
      if (a.team || a.beat > 0) continue;
      const d = dist(me, a) || 1;
      const n = { x: (a.x - me.x) / d, z: (a.z - me.z) / d };
      if (d > (a.goalie ? 12 : 7) || f.x * n.x + f.z * n.z < 0) {
        cuts.delete(a);
        continue;
      }
      const lat = me.vx * n.z - me.vz * n.x;
      const cap = Math.atan2(me.vx, me.vz);
      const c = cuts.get(a);
      // Tu partais d'un côté et tu as coupé de l'autre d'au moins 23° (34° pour le gardien, plus calme), en moins de 0,8 s.
      const back = c ? wrap(c.cap - cap) * c.side : 0;
      if (c && s.t - c.t < 0.8 && back > (a.goalie ? 0.6 : 0.4)) {
        const side = -c.side;
        const ideal = a.goalie ? [3, 9, 12] : [1.5, 4.5, 7]; // trop près, il te tient ; trop loin, il a le temps de voir
        const reach = Math.min(1, d / ideal[0]) * Math.min(1, (ideal[2] - d) / (ideal[2] - ideal[1]));
        const q = 0.4 * clamp((0.8 - (s.t - c.t)) / 0.5, 0, 1) + 0.3 * clamp((back - 0.3) / 0.5, 0, 1) + 0.3 * reach;
        const bites = rand() < (level.bite ?? 0.6) * (a.goalie ? 0.65 : 1) * (0.35 + 0.85 * q) * 0.6 ** (a.tricks || 0);
        a.tricks = (a.tricks || 0) + 1; // il se méfie
        cuts.delete(a);
        if (!bites) continue;
        a.beat = 0.3 + 0.7 * (level.coverLag ?? 0.5); // les plus petits ont plus de temps pour en profiter
        a.beatDir = { x: -side * n.z, z: side * n.x };
        if (a.goalie && a.style && a.style.live) {
          a.style.now = a.style.all.find((k) => k.push && k.shade * a.beatDir.x > 0); // il pousse du mauvais côté
          a.style.next = a.beat + HOLE_T * 0.5;
        }
        emit('feint', { goalie: a.goalie, num: a.num });
      } else if (Math.abs(lat) > 1.2 && (!c || back <= 0 || s.t - c.t >= 0.8) && (me.turnV || 0) * lat < Math.abs(lat)) cuts.set(a, { side: Math.sign(lat), cap, t: s.t });
    }
  }

  function stepSteal(dt) {
    const p = s.puck;
    if (defense) {
      // Mise en échec avec la crosse : palette sur le palet (ou contact) pendant un court instant.
      const c = p.owner;
      // (À pleine vitesse, on ne contrôle pas sa crosse : il faut ralentir pour piquer le palet.)
      // (Le long de la bande, il protège le palet avec son corps : il faut le coincer ou lever sa crosse.)
      if (c && !c.team && !c.goalie && dist(blade(me), p) < 0.72 && Math.abs(me.speed) < 4.2 && boardDist(c) >= 1.7) {
        s.pokeT += dt;
        // Par derrière, impossible : il faut d'abord se replacer entre l'attaquant et le but.
        const behind = dist(me, OWN_NET) > dist(c, OWN_NET) + 0.5;
        if (!behind && s.pokeT >= level.poke) {
          gain(me);
          end('recovered', { how: 'poke' });
        }
      } else s.pokeT = Math.max(0, s.pokeT - dt);
      return;
    }
    if (!p.owner || !p.owner.team || p.owner.role === 'passer') {
      s.stealT = 0;
      return;
    }
    const c = p.owner;
    const thief = actors.find((o) => !o.team && !o.goalie && !(o.beat > 0) && dist(o, c) < 1.0);
    if (thief && !c.stroke) {
      s.stealT += dt;
      if (s.stealT >= level.steal) {
        gain(thief);
        end(c.isMe ? 'stolen' : 'mateStolen', { num: c.num });
      }
    } else s.stealT = Math.max(0, s.stealT - dt);
    // Palet promené sous le nez du gardien : il le harponne (sauf s'il vient de mordre à une feinte).
    // Après un rebond, il doit d'abord se relever.
    if (!s.over && goalie && !c.stroke && !(goalie.beat > 0) && s.t - (s.reboundT ?? -9) > 1.5 && dist(p, goalie) < 0.95 && p.z < GOAL_Z) {
      s.harpoon = (s.harpoon || 0) + dt;
      if (s.harpoon >= level.steal * 0.5) {
        gain(goalie);
        end('save', { part: 'poke' });
      }
    } else s.harpoon = 0;
  }

  // ---------- API ----------
  /** Pas de temps fixe (au plus 1/60 s) : la physique est la même sur un téléphone lent ou rapide. */
  function step(dt, input = {}) {
    const n = Math.max(1, Math.ceil(dt * 60 - 0.01));
    for (let i = 0; i < n; i++) tick(dt / n, input);
  }

  function tick(dt, input) {
    if (s.over) {
      stepMe(dt, { brake: !!goalie && dist(me, goalie) < 4.5 }); // l'action est finie : il ne fonce pas dans le gardien
      for (const a of actors) a.steered = false;
      stepBodies(dt);
      s.overT += dt;
      stepPuck(dt);
      return;
    }
    s.t += dt;
    stepMe(dt, seekPuck(input));
    for (const a of actors) {
      a.steered = false;
      a.face0 = a.face;
      a.loading = false;
      (a.team ? mateAI : oppAI)(a, dt);
    }
    // Visée du joueur (cage affichée) : il arme son tir ; sinon la crosse revient en place.
    me.loading = !!input.load;
    if (me.loading) me.load = Math.min(1, (me.load || 0) + dt / 0.06); // le jeu est au ralenti pendant la visée
    for (const a of [me, ...actors]) if (!a.loading && a.load) a.load = Math.max(0, a.load - dt / 0.25);
    stepContact();
    stepBodies(dt);
    if (s.over) return;
    // Les joueurs patinent dans le sens de leur déplacement (et non de côté en regardant le palet) :
    // en avant, ou à reculons si leur cible est derrière eux (défenseur qui recule face au jeu).
    for (const a of actors) {
      if (a.goalie || s.puck.owner === a) continue;
      const sp = Math.hypot(a.vx, a.vz);
      // Hystérésis : on bascule « regarde sa course » / « regarde le palet » avec une marge,
      // sinon un joueur dont la vitesse hésite autour du seuil se retourne sans arrêt.
      a.skating = a.skating ? sp > 0.5 : sp > 1.0;
      if (!a.skating) continue;
      const va = Math.atan2(a.vx, a.vz);
      const want = Math.abs(wrap(va - a.face)) < 2.1 ? va : wrap(va + Math.PI);
      a.face = want;
    }
    // On ne se retourne pas d'un coup : le corps pivote.
    for (const a of actors) {
      if (!a.goalie) a.face = wrap(a.face0 + clamp(wrap(a.face - a.face0), -FACE_RATE * dt, FACE_RATE * dt));
    }
    const prevPuckZ = puckZ();
    stepPuck(dt);
    if (!s.over) checkOffside(prevPuckZ);
    stepFeint(dt);
    stepSteal(dt);
    if (defense && !s.over) {
      const st = dutyState();
      if (st) {
        s.dutyNow = st;
        if (s.t > 1.2) {
          s.dutyT += dt;
          if (st.ok) s.dutyOkT += dt;
        }
      }
    }
    if (!s.over && !(s.puck.owner && s.puck.owner.stroke) && s.t >= Math.max(level.time, (s.reboundT ?? -9) + 4)) end('time'); // un rebond à la dernière seconde se joue
    s.trailT += dt;
    if (s.trailT >= 0.1) {
      s.trailT = 0;
      s.trailMe.push({ x: me.x, z: me.z });
      s.trailPuck.push({ x: s.puck.x, z: s.puck.z });
    }
  }

  /**
   * Le joueur lâche le palet (passe ou tir) dans la direction `aim`, avec une force de 0 à 1.
   * Renvoie l'analyse de la décision, ou null si le joueur n'a pas le palet.
   */
  /**
   * @param opts.zone   identifiant d'une cible de tir (HG, HD, BG, BD, J) : tir dans cette zone
   * @param opts.lifted passe levée (au-dessus des crosses)
   */
  /** Le swipe dans cette direction est-il un tir (vers le but) ? */
  function wouldShoot(aim) {
    if (s.over || s.puck.owner !== me || !goalie) return false;
    const from = blade(me);
    if (from.z >= GOAL_Z) return false;
    // Écart d'angle entre le swipe et le but : la largeur du but vue d'ici + une petite marge.
    const d = dist(from, NET);
    const diffNet = Math.abs(wrap(angleTo(from, NET) - aim));
    if (diffNet > Math.atan2(POST, d) + 0.1 + level.assist * 0.4) return false;
    // Un coéquipier plus proche de la direction du swipe que le but : c'est une passe.
    return !actors.some((a) => a.team && !a.goalie && Math.abs(wrap(angleTo(from, a) - aim)) < diffNet);
  }

  /** A-t-on le temps et l'angle pour choisir sa cible ? Collé au gardien ou presque sur la ligne de but, on tire tout de suite. */
  function canAim() {
    const from = blade(me);
    const deep = GOAL_Z - from.z;
    return !!goalie && dist(me, goalie) > 2.3 && deep > 1.2 && deep > 0.3 * dist(from, NET);
  }

  /** Écart (rad) entre la direction du tir et l'axe de la crosse / du corps. */
  function stickOffset(aim) {
    return Math.abs(wrap(aim - me.yaw));
  }

  function release(aim, power, opts = {}) {
    if (s.over || s.puck.owner !== me || me.stroke) return null;
    const from = blade(me);
    const assist = level.assist;
    const shotMax = level.shotMax ?? 22;
    let isShot = false;
    let target = null;
    let zone = null;
    let shotPoint = null;
    let led = false; // passe dans la course du coéquipier
    let err = 0;

    if (opts.zone && goalie) {
      zone = zoneStatus(goalie, shotFrom(), 0, actors.filter((a) => !a.team && !a.goalie), level.goalieSize ?? 1, zoneSpeed, body).find((z) => z.id === opts.zone);
    } else {
      // Vers le but ? Petite assistance : on ramène le tir vers la cible ouverte la plus proche.
      const f = fwd(aim);
      if (f.z > 0.05 && from.z < GOAL_Z) {
        const xCross = from.x + (f.x / f.z) * (GOAL_Z - from.z);
        const tol = POST + Math.tan(assist) * (GOAL_Z - from.z);
        const diffNet = Math.abs(wrap(angleTo(from, NET) - aim));
        const mateCloser = actors.some((a) => a.team && !a.goalie && Math.abs(wrap(angleTo(from, a) - aim)) < diffNet);
        if (Math.abs(xCross) < tol && !mateCloser) {
          isShot = true;
          const snap = 0.35 + assist * 2; // rayon de l'aide : grand en U9, petit en U13
          const open = goalie ? zoneStatus(goalie, shotFrom(), 0, actors.filter((a) => !a.team && !a.goalie), level.goalieSize ?? 1, zoneSpeed, body).filter((z) => z.open) : [];
          const near = open.sort((a, b) => Math.abs(a.x - xCross) - Math.abs(b.x - xCross))[0];
          if (near && Math.abs(near.x - xCross) < snap) zone = near;
          else shotPoint = { x: clamp(xCross, -0.75, 0.75), y: 0.15 };
        }
      }
    }
    let offAxis = 0;
    if (zone) {
      isShot = true;
      // Petite imprécision, plus grande quand on tire très fort.
      let err = 0.05 + 0.07 * clamp(power, 0, 1);
      // U13 : le tir part de la palette, dans l'axe de la crosse. Si le corps n'est pas tourné
      // vers la cible (on la regarde seulement), le tir est beaucoup moins précis.
      if (level.stickAngle) {
        offAxis = stickOffset(angleTo(from, { x: zone.x, z: GOAL_Z }));
        if (offAxis > 0.5) err += 0.5 * (offAxis - 0.5);
      }
      shotPoint = { x: zone.aimX + (rand() - 0.5) * 2 * err, y: clamp(zone.y + (rand() - 0.5) * 2 * err, 0.05, 1.15) };
    }
    if (shotPoint) aim = angleTo(from, { x: shotPoint.x, z: GOAL_Z });
    // Sinon, vers le coéquipier le plus proche de la direction choisie.
    if (!isShot) {
      let best = null;
      for (const a of actors) {
        if (!a.team) continue;
        const diff = Math.abs(wrap(angleTo(from, a) - aim));
        if (diff < 0.6 && (!best || diff < best.diff)) best = { a, diff };
      }
      if (best) {
        target = best.a;
        const speedGuess = 8 + clamp(power, 0, 1) * (PASS_MAX - 8);
        // Aide à la passe : on corrige la visée vers le coéquipier (en anticipant sa course)
        // si le swipe est assez proche de lui : ≈ 34° en U9, 22° en U11, 14° en U13.
        led = best.diff < assist * 2 + 0.12;
        if (led) aim = angleTo(from, lead(from, best.a, speedGuess));
      }
    }

    // Coup droit ou revers ?
    const rel = wrap(aim - me.yaw);
    // Droitier : palette à droite, coup droit tourné vers la gauche. Une passe vers la DROITE
    // (rel < 0, car rel > 0 = vers la gauche) se fait en revers. Gaucher : l'inverse.
    const backhand = hand === 'R' ? rel < -0.35 : rel > 0.35;
    let speed = 8 + clamp(power, 0, 1) * ((isShot ? shotMax : PASS_MAX) - 8);
    // Aide à la passe : pas trop fort pour que le coéquipier puisse contrôler (selon la distance).
    if (!isShot && target) speed = Math.min(speed, 9 + 0.7 * dist(from, target));
    if (backhand) {
      speed *= 0.7;
      err = (rand() - 0.5) * 0.14;
      aim += err;
    }
    // L'élan du patineur s'ajoute au palet : un tir en pleine course part plus vite.
    const run = fwd(aim);
    speed += 0.5 * Math.max(0, me.vx * run.x + me.vz * run.z);
    let vy = 0;
    const lifted = !isShot && !!opts.lifted;
    if (lifted) {
      speed *= 0.85;
      vy = 3; // passe levée : le palet monte d'environ 45 cm puis retombe
    }

    // Analyse de la décision au moment où elle est prise.
    const snapshot = {
      me: { x: me.x, z: me.z },
      teammates: actors.filter((a) => a.team).map((a) => ({ num: a.num, x: a.x, z: a.z })),
      opponents: actors.filter((a) => !a.team).map((a) => ({ x: a.x, z: a.z, goalie: a.goalie })),
    };
    const ev = evaluate(snapshot);
    let chosen;
    if (isShot) chosen = ev.options.find((o) => o.type === 'shoot');
    else if (target) chosen = ev.options.find((o) => o.key === `pass:${target.num}`);
    else chosen = { type: 'nowhere', key: 'nowhere', score: 0, reason: 'nowhere' };
    const info = {
      t: s.t,
      from,
      aim,
      speed,
      power,
      backhand,
      isShot,
      targetNum: target ? target.num : null,
      ev,
      chosen,
      grade: gradeDecision(chosen, ev.best),
      snapshot,
      zone: zone ? zone.id : null,
      zoneLabel: zone ? zone.label : null,
      zoneOpen: zone ? zone.open : null,
      offAxis,
      offAxisBad: !!level.stickAngle && offAxis > 0.5,
      goalieButterfly: goalie ? !!goalie.butterfly : false,
      goaliePost: goalie ? !!goalie.post : false,
      lifted,
    };
    s.releases.push(info);
    if (!isShot && target) s.lastPassFromMe = target.num;
    launch(me, aim, speed, isShot, { mate: led ? target : null, to: shotPoint ? { ...shotPoint, z: GOAL_Z } : null, err, vy, ev: [isShot ? 'shot' : 'pass', { backhand, lifted }] });
    return info;
  }

  /** Tutoriel : place le joueur et lui donne le palet. */
  function resetMe(x, z, yaw) {
    me.x = x;
    me.z = z;
    me.yaw = yaw;
    me.speed = 0;
    me.side = 0;
    me.turnV = 0;
    me.head = 0;
    s.over = null;
    s.overT = 0;
    gain(me);
  }

  return { state: s, setBody: (f) => (body = f), step, release, stickLift, blade, wouldShoot, canAim, stickOffset, resetMe, zones: () => (goalie ? zoneStatus(goalie, shotFrom(), 0, actors.filter((a) => !a.team && !a.goalie), level.goalieSize ?? 1, zoneSpeed, body) : []) };
}
