// Cage : montants en acier, filet souple qui se gonfle, gourde du gardien posée dessus.
// Portée de l'essai Unity (unity/Assets/Scripts/Cage.cs). La forme vient de physics.js : on dessine exactement ce qui arrête le palet.
// Repère : origine au milieu de la ligne de but, +z vers le fond du filet.
import * as THREE from '../vendor/three.module.min.js';
import { CAGE } from './physics.js';

const { x: X, h: H, deep: DEEP, top: TOP, corner: R } = CAGE;
const NU = 44;
const NT = 5; // rangs du dessus
const NV = NT + 13;
const id = (u, v) => v * (NU + 1) + u;
const V = (x, y, z) => new THREE.Vector3(x, y, z);

/** Contour vu de dessus : côté gauche, coin rond, fond, coin rond, côté droit (s de 0 à 1). */
function curve(s, depth, half) {
  const left = s < 0.5;
  const q = left ? s : 1 - s;
  let x = half;
  let z = ((depth - R) * q) / 0.2;
  if (q >= 0.3) {
    x = (half - R) * (1 - (q - 0.3) / 0.2);
    z = depth;
  } else if (q >= 0.2) {
    const k = ((q - 0.2) / 0.1) * (Math.PI / 2);
    x = half - R + Math.cos(k) * R;
    z = depth - R + Math.sin(k) * R;
  }
  return [left ? -x : x, z];
}

function tube(points, r, material, closed = false) {
  const path = new THREE.CurvePath();
  for (let i = 1; i < points.length; i++) path.add(new THREE.LineCurve3(points[i - 1], points[i]));
  const m = new THREE.Mesh(new THREE.TubeGeometry(path, (points.length - 1) * 2, r, 12, closed), material);
  m.castShadow = true;
  return m;
}

function meshTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d');
  g.strokeStyle = '#fff';
  g.lineWidth = 13; // la moitié tombe hors de l'image : fil de 6,5 px par bord
  g.strokeRect(0, 0, 64, 64);
  const map = new THREE.CanvasTexture(c);
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.anisotropy = 8;
  return map;
}

/** @param side 1 : but attaqué, -1 : notre but */
export function makeCage(scene, side, goalLine) {
  const root = new THREE.Group();
  root.position.z = side * goalLine;
  if (side < 0) root.rotation.y = Math.PI;
  scene.add(root);

  // ---------- montants ----------
  const red = new THREE.MeshStandardMaterial({ color: 0xd7263d, roughness: 0.3, metalness: 0.2 });
  const white = new THREE.MeshStandardMaterial({ color: 0xf2f5f8, roughness: 0.4 });
  root.add(tube([V(-X, 0, 0), V(-X, H, 0)], 0.03, red), tube([V(X, 0, 0), V(X, H, 0)], 0.03, red), tube([V(-X, H, 0), V(X, H, 0)], 0.03, red));
  for (const q of [-1, 1]) {
    const elbow = new THREE.Mesh(new THREE.SphereGeometry(0.03, 14, 10), red);
    elbow.position.set(q * X, H, 0);
    root.add(elbow, tube([V(q * 0.3, 0.03, DEEP), V(q * 0.3, H, TOP)], 0.013, white));
  }
  const rail = (depth, y, r) => tube(Array.from({ length: 41 }, (_, i) => curve(i / 40, depth, X)).map(([x, z]) => V(x, y, z)), r, white);
  root.add(rail(TOP, H, 0.021), rail(DEEP, 0.03, 0.028));

  // ---------- filet : une seule toile, de la barre jusqu'au socle ----------
  const N = (NU + 1) * (NV + 1);
  const p = new Float32Array(N * 3);
  const uv = new Float32Array(N * 2);
  const pin = new Uint8Array(N);
  const lenU = new Float32Array(N);
  const lenV = new Float32Array(N);
  const gap = (a, b) => Math.hypot(p[a * 3] - p[b * 3], p[a * 3 + 1] - p[b * 3 + 1], p[a * 3 + 2] - p[b * 3 + 2]);
  for (let u = 0; u <= NU; u++) {
    const s = u / NU;
    const [tx, tz] = curve(s, TOP, X);
    const [dx, dz] = curve(s, DEEP, X);
    let run = 0;
    for (let v = 0; v <= NV; v++) {
      const i = id(u, v);
      const h = v <= NT ? v / NT : (v - NT) / (NV - NT);
      p.set(v <= NT ? [tx, H - (v < NT ? 0.035 * Math.sin(h * Math.PI) : 0), tz * h] : [tx + (dx - tx) * h, H + (0.03 - H) * h, tz + (dz - tz) * h], i * 3);
      pin[i] = v === 0 || v === NT || v === NV || u === 0 || u === NU ? 1 : 0;
      if (v > 0) run += gap(i, id(u, v - 1));
      uv.set([s * 66, run * 19], i * 2);
    }
  }
  for (let v = 0; v <= NV; v++) {
    for (let u = 0; u <= NU; u++) {
      const i = id(u, v);
      if (u < NU) lenU[i] = gap(i, id(u + 1, v)) * 1.035;
      if (v < NV) lenV[i] = gap(i, id(u, v + 1)) * 1.035;
    }
  }
  const old = p.slice();
  const home = p.slice();

  /** Un filet tire, il ne pousse pas. */
  function tie(a, b, len) {
    if (pin[a] && pin[b]) return;
    const m = gap(a, b);
    if (m <= len || m < 1e-6) return;
    const k = (m - len) / m;
    const ka = pin[a] ? 0 : pin[b] ? k : k / 2;
    const kb = k - ka;
    for (let c = 0; c < 3; c++) {
      const d = p[b * 3 + c] - p[a * 3 + c];
      p[a * 3 + c] += d * ka;
      p[b * 3 + c] -= d * kb;
    }
  }

  let push = null; // palet contre la toile : { x, y, z, nx, ny, nz, into }
  function cloth(h) {
    const keep = Math.exp(-1.9 * h);
    const pull = 26 * h * h;
    for (let i = 0; i < N; i++) {
      if (pin[i]) continue;
      for (let c = 0; c < 3; c++) {
        const j = i * 3 + c;
        const was = p[j];
        p[j] += (was - old[j]) * keep + (home[j] - was) * pull - (c === 1 ? 2.2 * h * h : 0);
        old[j] = was;
      }
    }
    for (let k = 0; k < 3; k++) {
      for (let v = 1; v < NV; v++) for (let u = 0; u < NU; u++) tie(id(u, v), id(u + 1, v), lenU[id(u, v)]);
      for (let v = 0; v < NV; v++) for (let u = 1; u < NU; u++) tie(id(u, v), id(u, v + 1), lenV[id(u, v)]);
      if (!push) continue;
      for (let i = 0; i < N; i++) {
        if (pin[i]) continue;
        const j = i * 3;
        const [dx, dy, dz] = [p[j] - push.x, p[j + 1] - push.y, p[j + 2] - push.z];
        const behind = dx * push.nx + dy * push.ny + dz * push.nz;
        const far = dx * dx + dy * dy + dz * dz - behind * behind;
        if (far > 0.05 || Math.abs(behind) > 0.45) continue;
        const need = -3.3 * far; // creux arrondi autour du palet
        if (behind >= need) continue;
        const k2 = (need - behind) * Math.exp(-far / 0.012);
        p[j] += push.nx * k2;
        p[j + 1] += push.ny * k2;
        p[j + 2] += push.nz * k2;
      }
    }
  }
  for (let i = 0; i < 90; i++) cloth(1 / 60); // il prend sa place sous son poids
  home.set(p);
  old.set(p);

  const geo = new THREE.BufferGeometry();
  const at = new THREE.BufferAttribute(p, 3).setUsage(THREE.DynamicDrawUsage);
  geo.setAttribute('position', at);
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  const tri = [];
  for (let v = 0; v < NV; v++) for (let u = 0; u < NU; u++) tri.push(id(u, v), id(u, v + 1), id(u + 1, v), id(u + 1, v), id(u, v + 1), id(u + 1, v + 1));
  geo.setIndex(tri);
  const net = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: meshTexture(), transparent: true, opacity: 0.9, side: THREE.DoubleSide, depthWrite: false }));
  net.frustumCulled = false; // la toile bouge, sa boîte aussi
  root.add(net);

  // ---------- gourde ----------
  const bottle = new THREE.Group();
  const turned = (pts, color) => new THREE.Mesh(new THREE.LatheGeometry(pts.map(([r, y]) => new THREE.Vector2(r, y)), 16), new THREE.MeshStandardMaterial({ color, roughness: 0.35 }));
  bottle.add(turned([[0, 0], [0.034, 0], [0.036, 0.01], [0.036, 0.055]], 0xffffff), turned([[0.0365, 0.055], [0.0365, 0.1]], 0x1747ad), turned([[0.036, 0.1], [0.036, 0.15]], 0xffffff), turned([[0.036, 0.15], [0.022, 0.175], [0.022, 0.198], [0.009, 0.2], [0.009, 0.22], [0, 0.22]], 0xffd23f));
  root.add(bottle);
  const spin = V(0, 0, 0);
  const vel = V(0, 0, 0);
  let off = false;

  let awake = 0;
  return {
    reset() {
      off = false;
      bottle.position.set(0.28, H + 0.022, TOP * 0.62);
      bottle.rotation.set(0, 0, 0);
      p.set(home);
      old.set(home);
      at.needsUpdate = true;
      awake = 0;
    },
    /** Le palet pousse la toile (repère de la patinoire, voir holdNet dans physics.js). */
    touch(q) {
      push = { x: side * q.x + side * q.nx * 0.045, y: q.y + q.ny * 0.045, z: q.z + q.nz * 0.045, nx: side * q.nx, ny: q.ny, nz: q.nz };
      awake = 3.2;
      if (q.into > 5) {
        // un tir : la toile part avec le palet, puis ondule
        const kick = Math.min(5, q.into * 0.22) * 0.01;
        for (let i = 0; i < N; i++) {
          if (pin[i]) continue;
          const j = i * 3;
          const k = kick * Math.exp(-((p[j] - push.x) ** 2 + (p[j + 1] - push.y) ** 2 + (p[j + 2] - push.z) ** 2) / 0.09);
          old[j] -= push.nx * k;
          old[j + 1] -= push.ny * k;
          old[j + 2] -= push.nz * k;
        }
      }
      if (!off && (q.ny > 0.8 || (q.y > 0.78 && q.into > 2))) this.pop(); // lucarne : la gourde saute
    },
    pop() {
      off = true;
      vel.set(0.4, 3.2, 0.7);
      spin.set(7, 1.5, -4.5);
    },
    step(dt) {
      if (dt <= 0) return;
      if (off && vel.lengthSq() + spin.lengthSq() > 1e-3) {
        vel.y -= 9.81 * dt;
        bottle.position.addScaledVector(vel, dt);
        if (bottle.position.y < 0.036) {
          bottle.position.y = 0.036;
          vel.set(vel.x * 0.75, vel.y < -0.8 ? -vel.y * 0.35 : 0, vel.z * 0.75);
          spin.multiplyScalar(0.55);
          bottle.rotation.x += (Math.PI / 2 - bottle.rotation.x) * 0.35; // elle finit couchée
          bottle.rotation.z *= 0.65;
        }
        bottle.rotation.x += spin.x * dt;
        bottle.rotation.y += spin.y * dt;
        bottle.rotation.z += spin.z * dt;
      }
      if (awake <= 0) return;
      awake -= dt;
      const n = Math.max(1, Math.ceil(dt / 0.0101));
      for (let i = 0; i < n; i++) cloth(dt / n);
      push = null;
      at.needsUpdate = true;
    },
  };
}
