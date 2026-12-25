// Lois physiques du jeu : palet (glisse, air, rebonds, poteaux, filet) et patineurs (inertie, carres, chocs).
// Aucune règle de jeu ici, seulement de la mécanique : tout est testable (voir tests/physics.test.mjs).
//
// Unités : mètres, secondes, kilos. Repère de la patinoire : voir sim.js.

export const GRAVITY = 9.81;
export const RINK = { hx: 13, hz: 30, r: 8.5 };
export const GOAL_LINE = 26;
export const POST_X = 0.915; // demi-largeur intérieure de la cage (1,83 m)
export const NET_H = 1.22;
/** Forme de la cage, dessinée (cage.js) et calculée ici : profonde en bas, courte en haut, coins ronds. */
export const CAGE = { x: POST_X + 0.03, h: NET_H + 0.03, deep: 1.05, top: 0.52, corner: 0.3 };

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

// ---------- palet ----------
export const PUCK = {
  r: 0.038, // rayon (7,62 cm de diamètre)
  mass: 0.17,
  iceDecel: 0.7, // frottement caoutchouc gelé / glace : μ ≈ 0,07 → 0,7 m/s²
  airDrag: 0.0034, // ½ρCdA/m (1/m) : 2 m/s² à 25 m/s
  iceBounce: 0.35, // restitution quand il retombe sur la glace
  boardBounce: 0.55, // restitution sur la bande (perpendiculaire)
  boardGrip: 0.12, // part de vitesse perdue le long de la bande au moment du choc
  postBounce: 0.62, // métal
};
const POST_R = 0.03;

/** Distance signée au bord de la patinoire et normale vers l'extérieur (coins arrondis compris). */
export function rinkEdge(x, z) {
  const { hx, hz, r } = RINK;
  const ax = Math.abs(x);
  const az = Math.abs(z);
  const sx = x < 0 ? -1 : 1;
  const sz = z < 0 ? -1 : 1;
  const cx = hx - r;
  const cz = hz - r;
  if (ax > cx && az > cz) {
    const d = Math.hypot(ax - cx, az - cz) || 1e-9;
    return { gap: r - d, nx: (sx * (ax - cx)) / d, nz: (sz * (az - cz)) / d };
  }
  return hx - ax < hz - az ? { gap: hx - ax, nx: sx, nz: 0 } : { gap: hz - az, nx: 0, nz: sz };
}

/** Renvoie la vitesse sur une surface de normale (nx, nz) sortante : rebond + frottement. */
function bounce(p, nx, nz, e, grip) {
  const vn = p.vx * nx + p.vz * nz;
  if (vn <= 0) return 0;
  const tx = p.vx - vn * nx;
  const tz = p.vz - vn * nz;
  p.vx = tx * (1 - grip) - e * vn * nx;
  p.vz = tz * (1 - grip) - e * vn * nz;
  return vn;
}

/**
 * Avance un palet libre de `dt` et gère glace, air, bandes, poteaux, barre et filet.
 * Le mouvement est découpé en petits pas (≤ 3 cm) : même un tir à 100 km/h ne traverse pas un poteau.
 * @param onStep(prev) appelé après chaque petit pas ; s'il renvoie true, on s'arrête (but, arrêt…)
 * @param onHit(kind, impact) 'board' | 'post' | 'net' | 'ice', vitesse d'impact en m/s
 */
export function stepPuckFree(p, dt, onStep = null, onHit = null) {
  const speed = Math.hypot(p.vx, p.vz, p.vy || 0);
  // Près de la cage, pas de 3 ms au plus : le filet est un ressort raide, il doit rester stable.
  const near = Math.abs(p.x) < 1.6 && Math.abs(Math.abs(p.z) - GOAL_LINE - 0.6) < 1.1;
  const n = Math.max(1, Math.ceil((speed * dt) / 0.03), near ? Math.ceil(dt / 0.003) : 0);
  const h = dt / n;
  p.vy = p.vy || 0;
  for (let i = 0; i < n; i++) {
    const prev = { x: p.x, y: p.y, z: p.z };
    const air = p.y > 0.021 || p.vy > 0;
    const sp = Math.hypot(p.vx, p.vz);
    if (sp > 0) {
      const dec = PUCK.airDrag * sp * sp + (air ? 0 : PUCK.iceDecel);
      const k = Math.max(0, sp - dec * h) / sp;
      p.vx *= k;
      p.vz *= k;
    }
    p.x += p.vx * h;
    p.z += p.vz * h;
    if (air) {
      p.y += p.vy * h - 0.5 * GRAVITY * h * h;
      p.vy -= GRAVITY * h;
      if (p.y <= 0.02) {
        p.y = 0.02;
        const hit = -p.vy;
        p.vy = hit > 0.9 ? hit * PUCK.iceBounce : 0; // petits rebonds, puis il se remet à glisser
        p.vx *= 0.97;
        p.vz *= 0.97;
        if (hit > 1.5) onHit?.('ice', hit);
      }
    }
    collideCage(p, prev, h, onHit);
    const e = rinkEdge(p.x, p.z);
    if (e.gap < PUCK.r) {
      p.x -= e.nx * (PUCK.r - e.gap);
      p.z -= e.nz * (PUCK.r - e.gap);
      const v = bounce(p, e.nx, e.nz, PUCK.boardBounce, PUCK.boardGrip);
      if (v > 0.5) onHit?.('board', v);
    }
    if (onStep?.(prev)) return;
  }
}

function collideCage(p, prev, h, onHit) {
  for (const s of [1, -1]) {
    const line = s * GOAL_LINE;
    if (Math.abs(p.z - line) > CAGE.deep + 0.6 || Math.abs(p.x) > POST_X + 0.6) continue;
    // Poteaux (cylindres verticaux)
    if (p.y < NET_H + POST_R) {
      for (const px of [-(POST_X + POST_R), POST_X + POST_R]) {
        const dx = p.x - px;
        const dz = p.z - line;
        const d = Math.hypot(dx, dz);
        const R = POST_R + PUCK.r;
        if (d < R && d > 1e-9) {
          p.x = px + (dx / d) * R;
          p.z = line + (dz / d) * R;
          const v = bounce(p, -dx / d, -dz / d, PUCK.postBounce, 0.05);
          if (v > 0.5) onHit?.('post', v);
        }
      }
    }
    // Barre transversale (cylindre horizontal)
    const by = NET_H + POST_R;
    if (Math.abs(p.x) < POST_X + POST_R) {
      const dy = p.y - by;
      const dz = p.z - line;
      const d = Math.hypot(dy, dz);
      const R = POST_R + 0.02;
      if (d < R && d > 1e-9) {
        const ny = dy / d;
        const nz = dz / d;
        p.y = by + ny * R;
        p.z = line + nz * R;
        const vn = p.vy * ny + p.vz * nz;
        if (vn < 0) {
          p.vy -= (1 + PUCK.postBounce) * vn * ny;
          p.vz -= (1 + PUCK.postBounce) * vn * nz;
          if (vn < -0.5) onHit?.('post', -vn);
        }
      }
    }
    // Entré par la bouche de la cage : c'est un but, et il y reste.
    const depth = (p.z - line) * s;
    if (!p.inNet && (prev.z - line) * s <= 0 && depth > 0 && Math.abs(p.x) < POST_X && p.y < NET_H) p.inNet = s;
    const v = holdNet(p, s, h);
    if (v > 1) onHit?.('net', v);
    if (p.inNet === s && (p.z - line) * s < 0.05 && p.vz * s < 0) {
      p.vz *= -0.1;
      p.z = line + s * 0.05;
    }
  }
}

/** Distance à la toile (positive dehors) et direction vers l'extérieur ; `z` : profondeur depuis la ligne. */
export function netSkin(x, y, z) {
  const { h, deep, top, corner } = CAGE;
  const slope = (deep - top) / h;
  const depth = deep - slope * clamp(y, 0, h);
  const sx = x < 0 ? -1 : 1;
  const qx = Math.abs(x) - (CAGE.x - corner);
  const qz = z - (depth - corner);
  let d;
  let n;
  if (qx > 0 && qz > 0) {
    const m = Math.max(1e-4, Math.hypot(qx, qz));
    d = m - corner;
    n = [(sx * qx) / m, (slope * qz) / m, qz / m];
  } else if (qx > qz) {
    d = qx - corner;
    n = [sx, 0, 0];
  } else {
    d = qz - corner;
    n = [0, slope, 1];
  }
  const up = y - (h - 0.03);
  if (up > d) {
    d = up;
    n = [0, 1, 0];
  }
  const l = Math.hypot(...n);
  return { d, nx: n[0] / l, ny: n[1] / l, nz: n[2] / l };
}

/** Le palet contre le filet : la toile le retient comme un ressort très amorti. Renvoie la vitesse du choc ; `p.push` dit au dessin où elle est poussée. */
function holdNet(p, s, h) {
  const z = (p.z - s * GOAL_LINE) * s;
  if (z <= 0 || z > 1.7 || Math.abs(p.x) > 1.5) return 0;
  const k = netSkin(p.x, p.y, z);
  const inside = p.inNet === s;
  const nz = k.nz * s;
  const vn = p.vx * k.nx + p.vy * k.ny + p.vz * nz;
  const add = (a) => {
    p.vx += a * k.nx;
    p.vy += a * k.ny;
    p.vz += a * nz;
  };
  if (!inside) {
    // Depuis l'extérieur : il enfonce le filet puis repart.
    if (z < 0.02 || k.d > PUCK.r || k.d < -0.25) return 0;
    add((2600 * (PUCK.r - k.d) - 34 * vn) * h);
    const slow = Math.exp(-3 * h);
    p.vx *= slow;
    p.vy *= slow;
    p.vz *= slow;
  } else {
    const d = k.d + PUCK.r;
    if (d <= 0) return 0;
    // Souple au milieu de la toile, presque dur contre le socle, la barre du haut et les montants.
    const give = Math.min(1, 0.26 + 2.2 * Math.max(0, Math.min(p.y - 0.06, CAGE.h - p.y, z)));
    add(-((3400 / (give * give)) * d + ((vn > 0 ? 52 : 90) / give) * vn) * h);
    const left = p.vx * k.nx + p.vy * k.ny + p.vz * nz;
    const rub = Math.min(1, 45 * h); // les mailles l'accrochent : il meurt dans le filet
    p.vx -= (p.vx - left * k.nx) * rub;
    p.vy -= (p.vy - left * k.ny) * rub;
    p.vz -= (p.vz - left * nz) * rub;
  }
  const out = inside ? 1 : -1;
  if (Math.hypot(p.vx, p.vy, p.vz) > 0.5) p.push = { s, x: p.x, y: p.y, z, nx: out * k.nx, ny: out * k.ny, nz: out * k.nz, into: Math.max(p.push?.into ?? 0, out * vn) };
  return Math.abs(vn);
}

/** Le palet heurte un corps (cylindre) : il est dévié et perd l'essentiel de sa vitesse. */
export function deflect(p, body, radius, e = 0.25) {
  const dx = p.x - body.x;
  const dz = p.z - body.z;
  const d = Math.hypot(dx, dz) || 1e-9;
  const nx = dx / d;
  const nz = dz / d;
  const vn = (p.vx - (body.vx || 0)) * nx + (p.vz - (body.vz || 0)) * nz;
  if (d > radius || vn >= 0) return 0;
  p.vx = (p.vx - (1 + e) * vn * nx) * 0.75;
  p.vz = (p.vz - (1 + e) * vn * nz) * 0.75;
  p.x = body.x + nx * radius;
  p.z = body.z + nz * radius;
  return -vn;
}

// ---------- patineurs ----------
export const SKATE = {
  accel: 5.5, // poussée au départ (m/s²)
  brake: 8, // freinage en travers (m/s²)
  grip: 9, // accélération latérale que les carres peuvent tenir (m/s²) ≈ 0,9 g
  glide: 0.35, // frottement des lames quand on se laisse glisser (m/s²)
};

/**
 * Fait tendre la vitesse d'un patineur vers la vitesse voulue, dans la limite de ce que ses lames
 * permettent : la poussée faiblit quand il va vite, il faut du temps pour freiner et de la place pour tourner.
 */
export function steerVelocity(a, wx, wz, dt, { accel = SKATE.accel, brake = SKATE.brake, grip = SKATE.grip, vmax = 6 } = {}) {
  const v = Math.hypot(a.vx, a.vz);
  let ux;
  let uz;
  if (v > 0.15) {
    ux = a.vx / v;
    uz = a.vz / v;
  } else {
    const w = Math.hypot(wx, wz) || 1;
    ux = wx / w;
    uz = wz / w;
  }
  const dx = wx - a.vx;
  const dz = wz - a.vz;
  const along = dx * ux + dz * uz;
  const side = dx * -uz + dz * ux;
  const push = accel * (1 - 0.6 * clamp(v / vmax, 0, 1));
  const da = clamp(along, -brake * dt, push * dt);
  const ds = clamp(side, -grip * dt, grip * dt);
  a.vx += ux * da - uz * ds;
  a.vz += uz * da + ux * ds;
}

/** Choc entre deux corps : ils se séparent et échangent leur quantité de mouvement. Renvoie la vitesse d'impact. */
export function collideBodies(a, b, minDist, { ma = 1, mb = 1, e = 0.15 } = {}) {
  const dx = b.x - a.x;
  const dz = b.z - a.z;
  const d = Math.hypot(dx, dz);
  if (d >= minDist || d < 1e-6) return 0;
  const nx = dx / d;
  const nz = dz / d;
  const ia = ma === Infinity ? 0 : 1 / ma;
  const ib = mb === Infinity ? 0 : 1 / mb;
  const inv = ia + ib;
  if (!inv) return 0;
  const over = minDist - d;
  a.x -= (nx * over * ia) / inv;
  a.z -= (nz * over * ia) / inv;
  b.x += (nx * over * ib) / inv;
  b.z += (nz * over * ib) / inv;
  const vn = (b.vx - a.vx) * nx + (b.vz - a.vz) * nz;
  if (vn >= 0) return 0;
  const j = (-(1 + e) * vn) / inv;
  a.vx -= j * nx * ia;
  a.vz -= j * nz * ia;
  b.vx += j * nx * ib;
  b.vz += j * nz * ib;
  return -vn;
}

/** Garde un patineur dans la patinoire et hors de la cage ; il perd sa vitesse vers l'obstacle. Renvoie l'impact. */
export function confineSkater(a, margin = 0.6) {
  let impact = 0;
  const stop = (nx, nz) => {
    const vn = a.vx * nx + a.vz * nz;
    if (vn > 0) {
      a.vx -= 1.1 * vn * nx;
      a.vz -= 1.1 * vn * nz;
      impact = Math.max(impact, vn);
    }
  };
  const e = rinkEdge(a.x, a.z);
  if (e.gap < margin) {
    a.x -= e.nx * (margin - e.gap);
    a.z -= e.nz * (margin - e.gap);
    stop(e.nx, e.nz);
  }
  // Cage : on est repoussé par la face la plus proche.
  const s = a.z < 0 ? -1 : 1;
  const z = a.z * s;
  const hx = 1.25;
  const z0 = 25.7;
  const z1 = 27.4;
  if (Math.abs(a.x) < hx && z > z0 && z < z1) {
    const side = hx - Math.abs(a.x);
    const front = z - z0;
    const back = z1 - z;
    if (side <= front && side <= back) {
      const sx = a.x < 0 ? -1 : 1;
      a.x = sx * hx;
      stop(-sx, 0);
    } else if (front <= back) {
      a.z = s * z0;
      stop(0, s);
    } else {
      a.z = s * z1;
      stop(0, -s);
    }
  }
  return impact;
}
