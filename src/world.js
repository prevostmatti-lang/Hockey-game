// Monde 3D : patinoire, buts, joueurs, palet, et caméra à hauteur des yeux.
import * as THREE from '../vendor/three.module.min.js';
import { GAIT, CROSS, loop } from './gait.js';

export const EYE = 1.38; // yeux d'un patineur légèrement fléchi
const W = 26;
const L = 60;
const DEG = Math.PI / 180;

const COLORS = {
  team: 0x1e66f5,
  opp: 0xe5484d,
  dark: 0x1f2430,
  skin: 0xf1c27d,
};

function std(color, extra = {}) {
  return new THREE.MeshStandardMaterial({ color, roughness: 0.7, metalness: 0, ...extra });
}

/**
 * Couches peintes sur la glace (logo, lignes, cercles, points, ombres) : elles sont à quelques mm
 * les unes des autres. De loin, la carte graphique ne sait plus les départager et elles scintillent
 * (et le logo passait par-dessus la ligne rouge). On fixe donc l'ordre avec un décalage de profondeur
 * (« polygon offset ») : plus la couche est haute, plus elle gagne.
 */
function decal(layer) {
  return { polygonOffset: true, polygonOffsetFactor: -layer, polygonOffsetUnits: -2 * layer };
}

function flat(geom, color, x, z, y = 0.004, opts = {}) {
  const m = new THREE.Mesh(geom, new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide, ...decal(Math.round(y * 1000)), ...opts }));
  m.rotation.x = -Math.PI / 2;
  m.position.set(x, y, z);
  return m;
}

/** Cylindre reliant deux points. */
function rod(a, b, radius, material) {
  const dir = new THREE.Vector3().subVectors(b, a);
  const m = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, dir.length(), 10), material);
  m.position.copy(a).addScaledVector(dir, 0.5);
  m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());
  return m;
}

const CORNER_R = 8.5; // coins arrondis (m), comme une vraie patinoire

/** Contour de la patinoire (coins arrondis), parcouru dans un seul sens (angle croissant). */
function rinkOutline(steps = 10) {
  const r = CORNER_R;
  const cx = W / 2 - r;
  const cz = L / 2 - r;
  const pts = [];
  // Coins dans l'ordre : (+,+) 0→90°, (-,+) 90→180°, (-,-) 180→270°, (+,-) 270→360°
  const corners = [
    [cx, cz],
    [-cx, cz],
    [-cx, -cz],
    [cx, -cz],
  ];
  corners.forEach(([ox, oz], q) => {
    for (let i = 0; i <= steps; i++) {
      const a = ((q + i / steps) * Math.PI) / 2;
      pts.push({ x: ox + Math.cos(a) * r, z: oz + Math.sin(a) * r });
    }
  });
  return pts;
}

/** Demi-largeur de la glace à la hauteur z (pour les lignes près des coins). */
function halfWidthAt(z) {
  const cz = L / 2 - CORNER_R;
  const dz = Math.abs(z) - cz;
  if (dz <= 0) return W / 2;
  return W / 2 - CORNER_R + Math.sqrt(Math.max(0, CORNER_R * CORNER_R - dz * dz));
}

/** Texture de glace : léger grain et rayures de patins, pour sentir le mouvement. */
function iceTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 512;
  const g = c.getContext('2d');
  g.fillStyle = '#eef5fa';
  g.fillRect(0, 0, 512, 512);
  // grain
  for (let i = 0; i < 2600; i++) {
    const v = 225 + Math.floor(Math.random() * 25);
    g.fillStyle = `rgba(${v - 10},${v},${v + 8},0.5)`;
    g.fillRect(Math.random() * 512, Math.random() * 512, 2, 2);
  }
  // rayures de patins (traits légèrement courbes)
  g.lineCap = 'round';
  for (let i = 0; i < 120; i++) {
    g.strokeStyle = `rgba(160,185,205,${0.12 + Math.random() * 0.18})`;
    g.lineWidth = 0.6 + Math.random() * 1.2;
    const x = Math.random() * 512;
    const y = Math.random() * 512;
    const a = Math.random() * Math.PI;
    const l = 30 + Math.random() * 110;
    g.beginPath();
    g.moveTo(x, y);
    g.quadraticCurveTo(x + Math.cos(a) * l * 0.5 + 8, y + Math.sin(a) * l * 0.5, x + Math.cos(a) * l, y + Math.sin(a) * l);
    g.stroke();
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  // ShapeGeometry : coordonnées UV en mètres → une tuile de 512 px tous les 4 m
  t.repeat.set(1 / 4, 1 / 4);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}

/** Réunit les marquages peints sur la glace en un seul objet, dessinés dans leur ordre d'ajout. */
function mergeLines(scene, first) {
  const v = [];
  const c = [];
  for (const m of scene.children.slice(first)) {
    m.updateMatrix();
    const g = (m.geometry.index ? m.geometry.toNonIndexed() : m.geometry.clone()).applyMatrix4(m.matrix);
    const A = g.attributes.position;
    const k = m.material.opacity; // zone du gardien : bleu fondu dans la glace
    for (let i = 0; i < A.count; i++) {
      v.push(A.getX(i), 0.004, A.getZ(i));
      for (const ch of ['r', 'g', 'b']) c.push(m.material.color[ch] * k + (1 - k) * 0.85);
    }
    scene.remove(m);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
  geo.setAttribute('color', new THREE.Float32BufferAttribute(c, 3));
  const lines = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, side: THREE.DoubleSide, depthWrite: false, ...decal(5) }));
  lines.renderOrder = -2; // au-dessus du logo, sous les ombres
  scene.add(lines);
}

function buildRink(scene) {
  const outline = rinkOutline(12);
  const shape = new THREE.Shape(outline.map((p) => new THREE.Vector2(p.x, -p.z)));
  // Glace : une seule couche opaque (rapide). La texture répète les rayures ; une « lightmap » étirée sur
  // toute la patinoire ajoute les halos des projecteurs et le reflet des bandes.
  const iceGeo = new THREE.ShapeGeometry(shape);
  const P = iceGeo.attributes.position;
  const uv = new Float32Array(P.count * 2);
  for (let k = 0; k < P.count; k++) uv.set([P.getX(k) / W + 0.5, P.getY(k) / L + 0.5], k * 2);
  iceGeo.setAttribute('uv1', new THREE.BufferAttribute(uv, 2));
  const glow = iceGlow(outline);
  glow.channel = 1;
  const ice = new THREE.Mesh(iceGeo, new THREE.MeshLambertMaterial({ color: 0xe9eff5, map: iceTexture(), lightMap: glow, lightMapIntensity: 1 }));
  ice.rotation.x = -Math.PI / 2;
  ice.receiveShadow = true;
  scene.add(ice);

  const first = scene.children.length;
  // Lignes
  scene.add(flat(new THREE.PlaneGeometry(W, 0.3), 0xd7263d, 0, 0));
  for (const z of [-7.5, 7.5]) scene.add(flat(new THREE.PlaneGeometry(W, 0.3), 0x1f4fd6, 0, z));
  for (const z of [-26, 26]) scene.add(flat(new THREE.PlaneGeometry(2 * halfWidthAt(26) - 0.2, 0.06), 0xd7263d, 0, z));
  // Cercles
  scene.add(flat(new THREE.RingGeometry(4.45, 4.55, 64), 0x1f4fd6, 0, 0, 0.005));
  for (const x of [-7, 7]) {
    for (const z of [-20, 20]) {
      scene.add(flat(new THREE.RingGeometry(4.45, 4.55, 64), 0xd7263d, x, z, 0.005));
      scene.add(flat(new THREE.CircleGeometry(0.3, 24), 0xd7263d, x, z, 0.006));
    }
  }
  // Enclaves (zones bleues devant les buts)
  for (const [z, start] of [[26, Math.PI], [-26, 0]]) {
    scene.add(flat(new THREE.CircleGeometry(1.8, 32, start, Math.PI), 0x8ec5ff, 0, z, 0.006, { transparent: true, opacity: 0.8 }));
  }

  mergeLines(scene, first);

  // Bandes : panneau blanc, plinthe jaune, main courante bleue ; au-dessus, vitres et montants d'acier.
  const boards = new THREE.Group();
  const board = mat('board', 0xf7f9fb);
  const kick = mat('kick', 0xf2b90f);
  const cap = mat('cap', 0x1b4fc4);
  const post = mat('gpost', 0x8b97a5);
  const glassGeo = [];
  const gm = new THREE.Matrix4();
  let run = 0;
  for (let i = 0; i < outline.length; i++) {
    const a = outline[i];
    const b = outline[(i + 1) % outline.length];
    const len = Math.hypot(b.x - a.x, b.z - a.z);
    if (len < 1e-3) continue;
    // Normale vers l'extérieur (contour parcouru dans le sens de l'angle croissant) : mur décalé de 0,15 m
    const nx = (b.z - a.z) / len;
    const nz = -(b.x - a.x) / len;
    const rotY = Math.atan2(-(b.z - a.z), b.x - a.x);
    const put = (m, w, h, t, y, along = 0, off = 0.15) => {
      const q = new THREE.Mesh(new THREE.BoxGeometry(w, h, t), m);
      q.position.set((a.x + b.x) / 2 + nx * off + ((b.x - a.x) / len) * along, y, (a.z + b.z) / 2 + nz * off + ((b.z - a.z) / len) * along);
      q.rotation.y = rotY;
      boards.add(q);
      return q;
    };
    put(board, len + 0.02, 1.0, 0.3, 0.55);
    put(kick, len + 0.02, 0.2, 0.32, 0.1);
    put(cap, len + 0.02, 0.09, 0.36, 1.09);
    const high = Math.abs((a.z + b.z) / 2) > 21 ? 2.4 : 1.6; // vitres plus hautes derrière les buts
    const n = Math.max(1, Math.round(len / 2.4));
    for (let k = 0; k < n; k++) {
      run += len / n;
      if (len < 2 && run < 2) continue;
      run = 0;
      put(post, 0.06, high, 0.06, 1.13 + high / 2, -len / 2 + (k + 0.5) * (len / n));
    }
    put(post, len + 0.02, 0.035, 0.05, 1.13 + high);
    const g = new THREE.BoxGeometry(len, high, 0.02).toNonIndexed();
    gm.makeRotationY(rotY).setPosition((a.x + b.x) / 2 + nx * 0.15, 1.13 + high / 2, (a.z + b.z) / 2 + nz * 0.15);
    glassGeo.push(g.applyMatrix4(gm));
  }
  mergeStatic(boards, { receive: true });
  scene.add(boards);
  scene.add(new THREE.Mesh(joinPositions(glassGeo), new THREE.MeshStandardMaterial({ color: 0xbfe0ff, transparent: true, opacity: 0.13, roughness: 0.05, metalness: 0.1, depthWrite: false })));
  buildArena(scene);
  addLogos(scene);
}

/** Réunit des géométries simples (sans index) en une seule. */
function joinPositions(list) {
  let n = 0;
  for (const g of list) n += g.attributes.position.count;
  const out = new THREE.BufferGeometry();
  for (const name of ['position', 'normal']) {
    const arr = new Float32Array(n * 3);
    let o = 0;
    for (const g of list) {
      arr.set(g.attributes[name].array, o);
      o += g.attributes[name].array.length;
    }
    out.setAttribute(name, new THREE.BufferAttribute(arr, 3));
  }
  return out;
}

/** Lumière de la glace : halos des projecteurs et reflet flou des bandes, peints une fois pour toutes. */
function iceGlow(outline) {
  const c = document.createElement('canvas');
  c.width = 256;
  c.height = 592;
  const g = c.getContext('2d');
  const k = c.width / W;
  g.fillStyle = '#6f7780';
  g.fillRect(0, 0, c.width, c.height);
  // reflet : la glace est plus sombre et bleutée au pied des bandes, avec un liseré jaune
  g.lineJoin = 'round';
  for (const [w, col] of [[3.4, 'rgba(70,92,125,0.10)'], [2.6, 'rgba(70,92,125,0.12)'], [1.9, 'rgba(70,92,125,0.14)'], [0.55, 'rgba(214,170,40,0.5)']]) {
    g.beginPath();
    outline.forEach((q, n) => g[n ? 'lineTo' : 'moveTo']((q.x + W / 2) * k, (q.z + L / 2) * k));
    g.closePath();
    g.lineWidth = w * 2 * k;
    g.strokeStyle = col;
    g.stroke();
  }
  for (const x of [52, 128, 204]) {
    for (let y = 36; y < c.height; y += 74) {
      const r = g.createRadialGradient(0, 0, 0, 0, 0, 34);
      r.addColorStop(0, 'rgba(255,255,255,0.55)');
      r.addColorStop(1, 'rgba(255,255,255,0)');
      g.save();
      g.translate(x, y);
      g.scale(0.6, 1.1);
      g.fillStyle = r;
      g.fillRect(-34, -34, 68, 68);
      g.restore();
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

/** Public peint : une bande de sièges et de spectateurs, posée sur chaque rang éloigné (2 triangles par rang). */
function crowdMat(seed) {
  const c = document.createElement('canvas');
  c.width = 1024;
  c.height = 128;
  const g = c.getContext('2d');
  let r = seed;
  const rnd = () => ((r = (r * 16807) % 2147483647) & 0xffff) / 65536;
  const coats = ['#1e55c8', '#24489a', '#12264d', '#2b303b', '#3a3f4a', '#59657a', '#c9ced6', '#7d2f35', '#c79a1c', '#3d5a4a'];
  const skins = ['#f1cba8', '#e6b98e', '#d0a075', '#a87449', '#7c5234'];
  const n = 26; // 16 m de large, un siège tous les 62 cm
  const w = c.width / n;
  for (let i = 0; i < n; i++) {
    if (i % 13 === 0) continue; // escalier
    const x = (i + 0.5) * w;
    g.fillStyle = '#1b469f';
    g.fillRect(x - w * 0.4, 64, w * 0.8, 64);
    if (rnd() < 0.24) continue;
    const y = 4 + rnd() * 12;
    g.fillStyle = coats[(rnd() * coats.length) | 0];
    g.beginPath();
    g.ellipse(x, y + 74, w * 0.4, 40, 0, Math.PI, 0);
    g.lineTo(x + w * 0.4, 128);
    g.lineTo(x - w * 0.4, 128);
    g.fill();
    g.fillStyle = skins[(rnd() * skins.length) | 0];
    g.beginPath();
    g.ellipse(x, y + 20, w * 0.23, 14, 0, 0, Math.PI * 2);
    g.fill();
    g.fillStyle = rnd() < 0.4 ? coats[(rnd() * coats.length) | 0] : ['#2a1c12', '#5b3a1e', '#c9a25a', '#15151a'][(rnd() * 4) | 0];
    g.beginPath();
    g.ellipse(x, y + 14, w * 0.245, 11, 0, Math.PI, 0);
    g.fill();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.anisotropy = 2;
  return new THREE.MeshLambertMaterial({ map: tex, alphaTest: 0.5, side: THREE.DoubleSide });
}

/** Panneau lumineux (écran central, bandeaux) : du texte sur fond sombre, qui éclaire tout seul. */
function screenMat(w, h, draw) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const g = c.getContext('2d');
  const tex = new THREE.CanvasTexture(c);
  paintWithLogo(() => {
    g.fillStyle = '#071225';
    g.fillRect(0, 0, w, h);
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    draw(g, w, h);
    tex.needsUpdate = true;
  });
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return new THREE.MeshBasicMaterial({ map: tex });
}

/**
 * Aréna : deux étages de gradins avec escaliers, sièges et public, bancs des joueurs, bandeaux
 * lumineux, écran central, charpente et projecteurs. Tout le béton est fusionné en un seul objet et le
 * public en trois « instanced meshes » : beaucoup de détails, peu d'objets à dessiner.
 */
function buildArena(scene) {
  const solid = new THREE.Group();
  const concrete = mat('concrete', 0x3b4659);
  const step = mat('step', 0x566379);
  const wall = mat('wall', 0x1a2438);
  const rail = mat('rail', 0xaab4c2);
  const box = (w, h, d, x, y, z, m) => {
    const q = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m);
    q.position.set(x, y, z);
    solid.add(q);
  };
  const seats = [];
  const crowd = [];
  const strips = [];
  const TREAD = 0.85;
  const tiers = [
    { rows: 9, y: 1.0, rise: 0.42, inset: 1.5 },
    { rows: 7, y: 7.0, rise: 0.55, inset: 9.4 },
  ];
  const reach = tiers[1].inset + tiers[1].rows * TREAD; // jusqu'au mur du fond
  for (const t of tiers) {
    const depth = t.rows * TREAD;
    for (const side of [
      { x: true, dir: -1 },
      { x: true, dir: 1 },
      { x: false, dir: -1 },
      { x: false, dir: 1 },
    ]) {
      // Les côtés couvrent les coins ; les bouts s'arrêtent entre eux (aucune surface superposée).
      const len = side.x ? L + 2 * (t.inset + depth) : W + 2 * t.inset;
      const base = (side.x ? W / 2 : L / 2) + t.inset;
      for (let r = 0; r < t.rows; r++) {
        const h = t.y + r * t.rise;
        const at = side.dir * (base + (r + 0.5) * TREAD);
        const thick = t === tiers[0] ? h : t.rise + 0.3;
        if (side.x) box(TREAD, thick, len, at, h - thick / 2, 0, r % 2 ? concrete : step);
        else box(len, thick, TREAD, 0, h - thick / 2, at, r % 2 ? concrete : step);
        if (t !== tiers[0] || r > 1) {
          strips.push({ side, at: at + side.dir * 0.05, h, len, k: (r + (side.x ? 1 : 0)) % 3 });
          continue;
        }
        const n = Math.floor(len / 0.62);
        for (let i = 0; i < n; i++) {
          const u = -len / 2 + (i + 0.5) * (len / n);
          if (Math.abs(((u + 100) % 8) - 4) > 3.45) continue; // escaliers entre les blocs
          const back = at + side.dir * 0.16;
          const yaw = side.x ? (side.dir > 0 ? -Math.PI / 2 : Math.PI / 2) : side.dir > 0 ? Math.PI : 0;
          const spot = side.x ? [back, h, u] : [u, h, back];
          seats.push({ spot, yaw });
          if (Math.random() < 0.72) crowd.push({ spot, yaw, s: 0.88 + Math.random() * 0.22 });
        }
      }
      // garde-corps devant le premier rang de chaque étage
      const front = side.dir * (base - 0.05);
      const y0 = t.y + (t === tiers[0] ? 0.55 : 0.75);
      if (side.x) box(0.05, 0.05, len, front, y0, 0, rail);
      else box(len, 0.05, 0.05, 0, y0, front, rail);
    }
  }
  // Murs du fond et charpente : on ne voit plus le vide derrière les tribunes.
  const X = W / 2 + reach;
  const Z = L / 2 + reach;
  box(0.4, 17, 2 * Z, -X, 8.5, 0, wall);
  box(0.4, 17, 2 * Z, X, 8.5, 0, wall);
  box(2 * X, 17, 0.4, 0, 8.5, -Z, wall);
  box(2 * X, 17, 0.4, 0, 8.5, Z, wall);
  box(2 * X, 0.4, 2 * Z, 0, 17.2, 0, mat('roof', 0x111a2b));
  const truss = mat('truss', 0x46546a);
  for (let z = -32; z <= 32; z += 8) {
    box(2 * X, 0.16, 0.16, 0, 16.7, z, truss);
    box(2 * X, 0.16, 0.16, 0, 15.7, z, truss);
    for (let x = -X + 2; x < X; x += 4) box(0.1, 1.0, 0.1, x, 16.2, z, truss);
  }
  // Bancs des joueurs (un par équipe) et table de marque, contre les bandes.
  const jerseys = [];
  for (const [z, team] of [[-6, true], [6, false]]) {
    box(1.1, 0.35, 8.5, W / 2 + 0.9, 0.2, z, mat('bench', 0x2a3447));
    box(0.35, 0.12, 8, W / 2 + 1.15, 0.72, z, mat('benchTop', 0xb98a55));
    for (let k = 0; k < 9; k++) jerseys.push({ spot: [W / 2 + 1.05, 0.72, z - 3.6 + k * 0.9], yaw: -Math.PI / 2, s: 1.12, team });
  }
  box(1.1, 1.0, 3.4, -W / 2 - 0.9, 0.5, 0, mat('bench', 0x2a3447));
  mergeStatic(solid, { receive: false });
  scene.add(solid);

  // Rangs peints : une seule géométrie par texture, légèrement inclinée vers la glace.
  [11, 222, 3333].forEach((seed, k) => {
    const v = [];
    const t2 = [];
    const nn = [];
    for (const q of strips.filter((x) => x.k === k)) {
      const a = -q.len / 2;
      const b = q.len / 2;
      const o = q.at * 0.37 + k; // décale les gens d'un rang à l'autre
      const rep = q.len / 16;
      const low = q.at;
      const top = q.at + q.side.dir * 0.12;
      const V = (u, y, d) => (q.side.x ? [d, y, u] : [u, y, d]);
      const quad = [[a, 0, 0], [b, rep, 0], [b, rep, 1], [a, 0, 0], [b, rep, 1], [a, 0, 1]];
      for (const [u, tx, ty] of quad) {
        v.push(...V(u, q.h + ty * 1.0, ty ? top : low));
        t2.push(tx + o, ty);
        nn.push(...(q.side.x ? [-q.side.dir * 0.5, 0.86, 0] : [0, 0.86, -q.side.dir * 0.5]));
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
    geo.setAttribute('uv', new THREE.Float32BufferAttribute(t2, 2));
    geo.setAttribute('normal', new THREE.Float32BufferAttribute(nn, 3));
    scene.add(new THREE.Mesh(geo, crowdMat(seed)));
  });
  // Sièges, bustes et têtes des premiers rangs et des bancs (instances)
  const m4 = new THREE.Matrix4();
  const q = new THREE.Quaternion();
  const up = new THREE.Vector3(0, 1, 0);
  const pos = new THREE.Vector3();
  const scl = new THREE.Vector3();
  const col = new THREE.Color();
  const place = (mesh, i, c, dy, fwd, k = 1) => {
    q.setFromAxisAngle(up, c.yaw);
    pos.set(c.spot[0] + Math.sin(c.yaw) * fwd, c.spot[1] + dy, c.spot[2] + Math.cos(c.yaw) * fwd);
    mesh.setMatrixAt(i, m4.compose(pos, q, scl.set(k, k, k)));
  };
  const seatMesh = new THREE.InstancedMesh(new THREE.BoxGeometry(0.48, 0.42, 0.08), new THREE.MeshLambertMaterial(), seats.length);
  seats.forEach((c, i) => {
    place(seatMesh, i, c, 0.42, -0.16);
    seatMesh.setColorAt(i, col.setHex(i % 23 === 0 ? 0xd8a30f : 0x1c4aa8));
  });
  const people = [...crowd, ...jerseys];
  const bodies = new THREE.InstancedMesh(new THREE.CapsuleGeometry(0.17, 0.3, 1, 5), new THREE.MeshLambertMaterial(), people.length);
  const heads = new THREE.InstancedMesh(new THREE.SphereGeometry(0.115, 5, 4), new THREE.MeshLambertMaterial(), people.length);
  const coats = [0x1e55c8, 0x24489a, 0x12264d, 0x2b303b, 0x3a3f4a, 0x59657a, 0xc9ced6, 0x7d2f35, 0xc79a1c, 0x3d5a4a];
  const skins = [0xf1cba8, 0xe6b98e, 0xd0a075, 0xa87449, 0x7c5234];
  people.forEach((c, i) => {
    place(bodies, i, c, 0.36 * c.s, 0, c.s);
    place(heads, i, c, 0.79 * c.s, 0.02, c.s);
    bodies.setColorAt(i, col.setHex(c.team === undefined ? coats[(Math.random() * coats.length) | 0] : c.team ? COLORS.team : COLORS.opp));
    heads.setColorAt(i, col.setHex(c.team === undefined ? skins[(Math.random() * skins.length) | 0] : 0x10151f));
  });
  scene.add(seatMesh, bodies, heads);

  // Bandeau lumineux au bord de l'étage supérieur
  const ribbon = screenMat(2048, 64, (g, w, h) => {
    g.font = '900 44px system-ui, sans-serif';
    const words = ['TÊTE HAUTE !', 'REGARDE', 'DÉCIDE', 'MARQUE', 'FAIR-PLAY'];
    words.forEach((t, k) => {
      g.fillStyle = k % 2 ? '#ffd23f' : '#ffffff';
      g.fillText(t, ((k + 0.5) * w) / words.length, h / 2 + 2);
      if (logoReady()) g.drawImage(LOGO.img, (k * w) / words.length - 31, 1, 62, 62);
    });
  });
  const rx = W / 2 + tiers[1].inset - 0.12;
  const rz = L / 2 + tiers[1].inset - 0.12;
  for (const [len, x, z, ry] of [
    [2 * rz, -rx, 0, Math.PI / 2],
    [2 * rz, rx, 0, -Math.PI / 2],
    [2 * rx, 0, -rz, 0],
    [2 * rx, 0, rz, Math.PI],
  ]) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(len, 0.9), ribbon);
    m.position.set(x, 6.75, z);
    m.rotation.y = ry;
    scene.add(m);
  }
  // Écran central suspendu, quatre faces
  const face = screenMat(512, 300, (g, w) => {
    if (logoReady()) g.drawImage(LOGO.img, w / 2 - 95, 4, 190, 190);
    g.fillStyle = '#ffffff';
    g.font = '900 120px system-ui, sans-serif';
    g.fillText('0', 80, 110);
    g.fillText('0', w - 80, 110);
    g.fillStyle = '#ff5a4d';
    g.font = '900 72px ui-monospace, monospace';
    g.fillText('20:00', w / 2, 246);
    g.fillStyle = '#9db7e6';
    g.font = '700 28px system-ui, sans-serif';
    g.fillText('BLEUS', 80, 200);
    g.fillText('ROUGES', w - 80, 200);
  });
  const dark = new THREE.MeshBasicMaterial({ color: 0x0a1322 });
  const cube = new THREE.Mesh(new THREE.BoxGeometry(5.2, 3, 5.2), [face, face, dark, dark, face, face]);
  cube.position.set(0, 13.2, 0);
  scene.add(cube);
  // Rampes de projecteurs
  const lamps = new THREE.InstancedMesh(new THREE.BoxGeometry(1.5, 0.14, 0.7), new THREE.MeshBasicMaterial({ color: 0xfffbef }), 24);
  let k = 0;
  for (const x of [-8, 0, 8]) for (let z = -28; z <= 28; z += 8) lamps.setMatrixAt(k++, m4.makeTranslation(x, 15.5, z));
  scene.add(lamps);
  // Bannières suspendues aux deux bouts
  const banner = screenMat(256, 400, (g, w, h) => {
    g.fillStyle = '#123a94';
    g.fillRect(0, 0, w, h);
    g.fillStyle = '#ffd23f';
    g.fillRect(0, h - 48, w, 14);
    g.fillStyle = '#f07a00';
    g.fillRect(0, h - 34, w, 10);
    if (logoReady()) g.drawImage(LOGO.img, 10, 22, w - 20, w - 20);
    g.fillStyle = '#ffffff';
    g.font = 'italic 900 40px system-ui, sans-serif';
    g.fillText('TÊTE HAUTE', w / 2, 302, w - 24);
  });
  banner.side = THREE.DoubleSide;
  for (const z of [-22, 22]) {
    for (const x of [-9, -3, 3, 9]) {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(1.8, 2.8), banner);
      m.position.set(x, 14.1, z);
      if (z > 0) m.rotation.y = Math.PI;
      scene.add(m);
    }
  }
}

// ---------- logo du club ----------
// Une seule image (écusson : le loup avec un contour blanc, lisible sur fond clair comme foncé), chargée
// une fois et utilisée partout : centre de la glace, bandes, maillots, écran central, bannières.
const LOGO = { img: null, tex: null, wait: [] };
function logoImage() {
  if (!LOGO.img) {
    LOGO.img = new Image();
    LOGO.img.addEventListener('load', () => {
      if (LOGO.tex) LOGO.tex.needsUpdate = true;
      for (const f of LOGO.wait) f();
    });
    LOGO.img.src = new URL('../assets/logo-club-ecusson.png', import.meta.url).href;
  }
  return LOGO.img;
}
const logoReady = () => logoImage().complete && LOGO.img.naturalWidth > 0;
function logoTexture() {
  if (!LOGO.tex) {
    LOGO.tex = new THREE.Texture(logoImage());
    LOGO.tex.colorSpace = THREE.SRGBColorSpace;
    LOGO.tex.anisotropy = 8;
    if (logoReady()) LOGO.tex.needsUpdate = true;
  }
  return LOGO.tex;
}
/** Dessine maintenant, puis encore quand le logo est chargé. */
function paintWithLogo(paint) {
  logoImage();
  paint();
  if (!logoReady()) LOGO.wait.push(paint);
}

/** Centre de la glace et bandes. */
function addLogos(scene) {
  // Grand logo dans le cercle central, à l'endroit quand on attaque. La ligne rouge s'arrête autour de lui.
  const ice = new THREE.Mesh(new THREE.PlaneGeometry(7.8, 7.8), new THREE.MeshBasicMaterial({ map: logoTexture(), transparent: true, opacity: 0.94, depthWrite: false, ...decal(6) }));
  ice.rotation.set(-Math.PI / 2, 0, Math.PI);
  ice.position.y = 0.005;
  ice.renderOrder = -1;
  scene.add(ice);

  // Bandes : un ruban d'annonces sur tout le tour. Le loup posé sur le blanc, puis un mot entre des flammes, tous les 4 m environ.
  const WORDS = ['TÊTE HAUTE !', 'REGARDE', 'FAIR-PLAY', 'DÉCIDE'];
  const TURNS = 10; // la série de quatre mots tient 10 fois dans le tour (157 m)
  const H = 0.84;
  const c = document.createElement('canvas');
  c.width = 3600;
  c.height = 192;
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = THREE.RepeatWrapping;
  t.anisotropy = 8;
  paintWithLogo(() => {
    const g = c.getContext('2d');
    const h = c.height;
    g.fillStyle = '#f7f9fb';
    g.fillRect(0, 0, c.width, h);
    const w = c.width / WORDS.length;
    WORDS.forEach((word, i) => {
      const x = i * w;
      // bloc bleu nuit, bord incliné et liseré de flammes
      const slab = (a, b, col) => {
        g.fillStyle = col;
        g.beginPath();
        g.moveTo(x + a + 26, 0);
        g.lineTo(x + b + 26, 0);
        g.lineTo(x + b - 26, h);
        g.lineTo(x + a - 26, h);
        g.fill();
      };
      const fire = g.createLinearGradient(0, 0, 0, h);
      fire.addColorStop(0, '#ffd23f');
      fire.addColorStop(0.55, '#f07a00');
      fire.addColorStop(1, '#e5382f');
      slab(w * 0.4, w * 0.965, fire);
      slab(w * 0.425, w * 0.94, i % 2 ? '#1747ad' : '#0b2545');
      g.fillStyle = '#ffffff';
      g.font = `italic 900 ${Math.round(h * 0.36)}px system-ui, sans-serif`;
      g.textAlign = 'center';
      g.textBaseline = 'middle';
      g.fillText(word, x + w * 0.685, h / 2 + 4, w * 0.44);
      if (logoReady()) g.drawImage(LOGO.img, x + w * 0.19 - h * 0.49, h * 0.01, h * 0.98, h * 0.98);
    });
    t.needsUpdate = true;
  });
  const edge = rinkOutline(12); // même contour que les bandes
  edge.push(edge[0]);
  const at = [0];
  for (let i = 1; i < edge.length; i++) at.push(at[i - 1] + Math.hypot(edge[i].x - edge[i - 1].x, edge[i].z - edge[i - 1].z));
  const pos = [];
  const uv = [];
  for (let i = 1; i < edge.length; i++) {
    const [a, b] = [edge[i - 1], edge[i]];
    const len = at[i] - at[i - 1];
    if (len < 1e-3) continue;
    const nx = (-(b.z - a.z) / len) * 0.006; // 6 mm devant la bande
    const nz = ((b.x - a.x) / len) * 0.006;
    for (const [p, u, y] of [[a, i - 1, 0], [b, i, 0], [b, i, 1], [a, i - 1, 0], [b, i, 1], [a, i - 1, 1]]) {
      pos.push(p.x + nx, 0.2 + y * H, p.z + nz);
      uv.push((at[u] / at[at.length - 1]) * TURNS, y);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  geo.computeVertexNormals();
  scene.add(new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ map: t })));
}

function buildNet(scene, z, dir) {
  const red = std(0xd7263d, { roughness: 0.4 });
  const w = 1.83 / 2;
  const h = 1.22;
  const d = 1.0 * dir;
  const P = (x, y, zz) => new THREE.Vector3(x, y, z + zz);
  const parts = [
    [P(-w, 0, 0), P(-w, h, 0)],
    [P(w, 0, 0), P(w, h, 0)],
    [P(-w, h, 0), P(w, h, 0)],
    [P(-w, h, 0), P(-w * 0.8, 0.2, d)],
    [P(w, h, 0), P(w * 0.8, 0.2, d)],
    [P(-w, 0, 0), P(-w * 0.8, 0, d)],
    [P(w, 0, 0), P(w * 0.8, 0, d)],
    [P(-w * 0.8, 0, d), P(w * 0.8, 0, d)],
  ];
  for (const [a, b] of parts) scene.add(rod(a, b, 0.035, red));
  const mesh = new THREE.Mesh(
    new THREE.BoxGeometry(1.8, 1.2, 0.95),
    new THREE.MeshBasicMaterial({ color: 0xffffff, wireframe: true, transparent: true, opacity: 0.35 }),
  );
  mesh.position.set(0, 0.6, z + d / 2);
  scene.add(mesh);

  const hit = new THREE.Mesh(new THREE.BoxGeometry(3.2, 1.8, 1.6), new THREE.MeshBasicMaterial({ visible: false }));
  hit.position.set(0, 0.8, z + d / 2);
  hit.userData.pick = { type: 'shoot' };
  scene.add(hit);
  return hit;
}

function numberSprite(num, color) {
  const c = document.createElement('canvas');
  c.width = c.height = 128;
  const g = c.getContext('2d');
  g.fillStyle = color;
  g.beginPath();
  g.arc(64, 64, 58, 0, Math.PI * 2);
  g.fill();
  g.lineWidth = 8;
  g.strokeStyle = '#fff';
  g.stroke();
  g.fillStyle = '#fff';
  g.font = `bold ${String(num).length > 2 ? 40 : 64}px system-ui, sans-serif`;
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.fillText(String(num), 64, 68);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthTest: false }));
  s.scale.set(0.75, 0.75, 1);
  s.renderOrder = 10;
  return s;
}

// =====================================================================
// Crosse de hockey réaliste (une seule définition pour tous les joueurs, y compris toi).
// Dimensions d'une crosse junior conformes au règlement IIHF (section 2) :
// palette ≤ 32 cm de long, 5 à 7,5 cm de haut, courbure ≤ 1,5 cm ; manche ≤ 3 cm de large.
// =====================================================================
const STICK = { L: 0.28, H: 0.065, T: 0.012, hook: 0.012, shaftW: 0.029, shaftD: 0.021, lie: 0.83 };

/** Courbe la palette : la pointe se recourbe vers la face coup droit (côté -z local). */
function bend(geo, L, hook) {
  const p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = Math.max(0, p.getX(i));
    p.setZ(i, p.getZ(i) - hook * (x / L) ** 2);
  }
  geo.computeVertexNormals();
  return geo;
}

/**
 * Palette vue de profil : talon arrondi qui remonte vers le manche (le « hosel »), bord bas droit,
 * pointe arrondie. Repère : x du talon (0) vers la pointe (L), y vers le haut, épaisseur selon z.
 */
function bladeGeometry(L, H, T, hook) {
  const s = new THREE.Shape();
  s.moveTo(0.015, 0);
  for (let x = 0.045; x < L - 0.035; x += 0.03) s.lineTo(x, 0);
  s.lineTo(L - 0.035, 0);
  s.quadraticCurveTo(L, 0, L, H * 0.5);
  s.quadraticCurveTo(L, H, L - 0.04, H * 0.98);
  for (let x = L - 0.07; x > 0.05; x -= 0.03) s.lineTo(x, H * (1 + 0.06 * (1 - x / L)));
  s.lineTo(0.035, H * 1.08);
  s.quadraticCurveTo(0.008, H * 1.15, 0.004, H * 1.6);
  s.lineTo(-0.02, H * 1.6);
  s.quadraticCurveTo(-0.02, 0.008, 0.015, 0);
  const g = new THREE.ExtrudeGeometry(s, { depth: T, bevelEnabled: false, curveSegments: 6 });
  g.translate(0, 0, -T / 2);
  return bend(g, L, hook);
}

/** Ruban blanc sur la palette (un peu plus épais pour qu'il dépasse des deux côtés). */
function tapeGeometry(L, H, T, hook) {
  const s = new THREE.Shape();
  const x0 = 0.07;
  const x1 = L - 0.012;
  s.moveTo(x0, 0.005);
  for (let x = x0 + 0.03; x < x1; x += 0.03) s.lineTo(x, 0.005);
  s.lineTo(x1, 0.005);
  s.lineTo(x1, H - 0.008);
  for (let x = x1 - 0.03; x > x0; x -= 0.03) s.lineTo(x, H - 0.006);
  s.lineTo(x0, H - 0.004);
  s.closePath();
  const g = new THREE.ExtrudeGeometry(s, { depth: T + 0.004, bevelEnabled: false });
  g.translate(0, 0, -(T + 0.004) / 2);
  return bend(g, L, hook);
}

/** Oriente un objet dont l'axe local +x doit suivre la direction (ux, uz) sur la glace. */
function alongX(obj, ux, uz) {
  obj.rotation.y = Math.atan2(-uz, ux);
}

/** Manche rectangulaire (comme une vraie crosse) entre deux points. */
function shaftBetween(a, b, mat, w = 0.03, d = 0.022) {
  const dir = new THREE.Vector3().subVectors(b, a);
  const geo = new THREE.BoxGeometry(w, 1, d);
  geo.translate(0, 0.5, 0);
  const m = new THREE.Mesh(geo, mat);
  m.scale.y = dir.length();
  m.position.copy(a);
  m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());
  return m;
}

// Prise de crosse d'un DROITIER, dans le repère du joueur (+z devant lui, +x à sa gauche) :
//   - main du haut (gauche) au bout du manche, devant la hanche gauche, à ~20 cm du corps, coude plié
//     vers l'arrière ;
//   - main du bas (droite) ~30 cm plus loin sur le manche, bras presque tendu ; pouces vers la palette ;
//   - manche à ~48° de la glace, palette à plat loin devant le patin droit.
// Un gaucher est le miroir exact.
const STICK_HANDS = new THREE.Vector3(0.2, 0.92, 0.38);
const STICK_U = new THREE.Vector2(-0.72, 0.69).normalize(); // direction talon → pointe, vue de dessus
export const STICK_HEEL = new THREE.Vector3(STICK_HANDS.x + STICK_U.x * STICK.lie, 0, STICK_HANDS.z + STICK_U.y * STICK.lie);
const STICK_N = new THREE.Vector2(-STICK_U.y, STICK_U.x).negate(); // normale côté coup droit (avant-gauche)
/** Où se trouve le palet porté (centre), dans le repère du joueur droitier. */
export const STICK_PUCK = new THREE.Vector3(
  STICK_HEEL.x + STICK_U.x * 0.14 + STICK_N.x * 0.065,
  0,
  STICK_HEEL.z + STICK_U.y * 0.14 + STICK_N.y * 0.065,
);

/** Crosse, avec son pivot à la main du haut : la tourner fait balayer la palette, comme en vrai. */
function makeStick({ hand = 'R', goalie = false, mine = false } = {}) {
  const L = goalie ? 0.38 : STICK.L;
  const H = goalie ? 0.09 : STICK.H;
  const mat = std(goalie ? 0x8b5a2b : 0x1f2430);
  const tapeMat = std(0xf2f2f2);
  const inner = new THREE.Group();
  const blade = new THREE.Group();
  blade.add(new THREE.Mesh(bladeGeometry(L, H, STICK.T, STICK.hook), mat));
  blade.add(new THREE.Mesh(tapeGeometry(L, H, STICK.T, STICK.hook), tapeMat));
  blade.position.copy(STICK_HEEL);
  alongX(blade, STICK_U.x, STICK_U.y);
  inner.add(blade);
  // Le manche part du haut du talon (hosel) et monte jusqu'aux mains, dans le plan de la palette.
  const hosel = new THREE.Vector3(STICK_HEEL.x - STICK_U.x * 0.008, H * 1.55, STICK_HEEL.z - STICK_U.y * 0.008);
  const dir = new THREE.Vector3().subVectors(STICK_HANDS, hosel).normalize();
  const butt = STICK_HANDS.clone().addScaledVector(dir, mine ? 0.75 : 0.06) /* 1re personne : le manche sort de l'écran, vers tes mains */;
  inner.add(shaftBetween(hosel, butt, mat, STICK.shaftW, STICK.shaftD));
  if (goalie) inner.add(shaftBetween(hosel, hosel.clone().addScaledVector(dir, 0.55), mat, 0.09, 0.03)); // partie large du manche
  // Ruban au bout du manche (le « pommeau »)
  const knob = shaftBetween(butt.clone().addScaledVector(dir, -0.08), butt.clone().addScaledVector(dir, 0.01), tapeMat, STICK.shaftW + 0.006, STICK.shaftD + 0.006);
  inner.position.copy(STICK_HANDS).negate();
  const pivot = new THREE.Group();
  pivot.name = 'stick';
  pivot.rotation.order = 'YXZ';
  pivot.position.copy(STICK_HANDS);
  pivot.add(inner);
  mergeStatic(inner, { cast: true });
  inner.add(knob);
  pivot.userData.knob = knob;
  if (hand === 'L') {
    const m = new THREE.Group();
    m.scale.x = -1;
    m.add(pivot);
    m.userData = { pivot, knob };
    return m;
  }
  pivot.userData.pivot = pivot;
  return pivot;
}

// ---------- gestes ----------
const ARM = { up: 0.32, fore: 0.36 };
// Palette au repos, vue depuis la main du haut : direction et distance sur la glace.
const REST = { a: Math.atan2(STICK_PUCK.x - STICK_HANDS.x, STICK_PUCK.z - STICK_HANDS.z), r: Math.hypot(STICK_PUCK.x - STICK_HANDS.x, STICK_PUCK.z - STICK_HANDS.z) };

/** Valeurs animées : chacune rejoint sa cible par un ressort amorti, donc jamais d'à-coup. */
function newPose() {
  return { swing: 0, dx: 0, dz: 0, lift: 0, twist: 0, bend: 0, side: 0, knees: 0, v: {} };
}
function spring(P, key, target, w, dt) {
  // ressort critique, résolu exactement : stable même si une image dure longtemps
  const x = P[key] - target;
  const v = P.v[key] || 0;
  const e = Math.exp(-w * dt);
  const k = (v + w * x) * dt;
  P[key] = target + (x + k) * e;
  P.v[key] = (v - w * k) * e;
}

/**
 * Geste de la crosse et du buste. `m` vient de la simulation, dans le repère du joueur (droitier) :
 *   puck  : { x, z } position du palet s'il est à portée (porté, ou qui arrive) ;
 *   load  : 0..1, armé du tir ;
 *   strike: { t, aim, shot, power, high } geste en cours (t = secondes depuis la frappe).
 */
function gesture(P, m, dt) {
  let swing = 0;
  let dx = 0;
  let dz = 0;
  let lift = 0;
  let twist = 0;
  let bend = 0;
  let sideLean = 0;
  let knees = 0;
  let w = 16;
  const k = m && m.strike;
  if (k && k.t < (k.shot ? 0.62 : 0.42)) {
    // Frappe puis accompagnement : la palette balaie vers la cible, finit haute sur un tir levé, et
    // le buste tourne avec elle ; ensuite tout revient en place.
    const T = k.shot ? 0.62 : 0.42;
    const u = k.t / T;
    const out = u < 0.5 ? 1 : 1 - (u - 0.5) * 2;
    const reach = Math.max(-1.1, Math.min(1.9, k.aim - REST.a + 0.3));
    const amp = k.shot ? 0.8 + 0.2 * k.power : 0.7;
    swing = reach * amp * out;
    dz = 0.16 * out;
    lift = (k.shot ? (k.high ? 0.75 : 0.32) : 0.14) * out * Math.min(1, u * 3);
    twist = Math.max(-0.7, Math.min(0.7, k.aim * 0.5 + 0.28)) * out;
    bend = (k.shot ? 0.16 : 0.06) * out;
    knees = 0.05 * out;
    w = k.t < 0.1 ? 42 : 17;
  } else if (m && m.puck) {
    // La palette va là où est le palet : dribble, armé, bras tendus vers une passe qui arrive.
    const px = m.puck.x - STICK_HANDS.x;
    const pz = m.puck.z - STICK_HANDS.z;
    const d = Math.hypot(px, pz) || 1;
    swing = Math.max(-1.5, Math.min(1.6, Math.atan2(px, pz) - REST.a));
    const slide = Math.max(-0.28, Math.min(0.42, d - REST.r));
    dx = (px / d) * slide;
    dz = (pz / d) * slide;
    twist = swing * 0.3 - 0.45 * m.load;
    bend = 0.1 * Math.max(0, slide) + 0.12 * m.load;
    sideLean = -0.1 * m.load;
    knees = 0.09 * m.load;
    w = m.carry ? 38 : 15;
  }
  spring(P, 'swing', swing, w, dt);
  spring(P, 'dx', dx, w, dt);
  spring(P, 'dz', dz, w, dt);
  spring(P, 'lift', lift, w, dt);
  spring(P, 'twist', twist, Math.min(w, 20), dt);
  spring(P, 'bend', bend, 12, dt);
  spring(P, 'side', sideLean, 12, dt);
  spring(P, 'knees', knees, 12, dt);
}
function applyStick(pivot, P) {
  pivot.position.set(STICK_HANDS.x + P.dx, STICK_HANDS.y, STICK_HANDS.z + P.dz);
  // lever : on tourne autour de l'axe horizontal perpendiculaire au manche
  LIFT_Q.setFromAxisAngle(LIFT_AXIS, -P.lift);
  pivot.quaternion.setFromAxisAngle(UP, P.swing).multiply(LIFT_Q);
}
const UP = new THREE.Vector3(0, 1, 0);
const DOWN = new THREE.Vector3(0, -1, 0);
const LIFT_AXIS = new THREE.Vector3(Math.cos(REST.a), 0, -Math.sin(REST.a));
const LIFT_Q = new THREE.Quaternion();
const V1 = new THREE.Vector3();
const V2 = new THREE.Vector3();
const V3 = new THREE.Vector3();
const V4 = new THREE.Vector3();
const HAND_LOW = STICK_HANDS.clone().lerp(new THREE.Vector3(STICK_HEEL.x, 0.1, STICK_HEEL.z), 0.27).sub(STICK_HANDS);
// Épaules au repos : celle du bas avance et descend vers la palette.
const READY = { twist: 0.27, side: 0.12 };

/** Place un bras entre l'épaule et la main (coude vers l'extérieur et vers le bas). */
function poseArm(arm, shoulder, hand, out = 0.8, back = 0.5, down = 0.45) {
  const L = arm.dim || ARM;
  V3.subVectors(hand, shoulder);
  const d = Math.max(0.12, V3.length());
  V3.normalize();
  const full = L.up + L.fore;
  const st = Math.max(1, d / (full * 0.985)); // bras tendu à fond : l'épaule suit
  const a = L.up * st;
  const b = L.fore * st;
  const c = Math.max(-1, Math.min(1, (a * a + d * d - b * b) / (2 * a * d)));
  V4.set(arm.sx * out, -down, -back);
  V4.addScaledVector(V3, -V4.dot(V3)).normalize();
  const el = V1.copy(shoulder).addScaledVector(V3, a * c).addScaledVector(V4, a * Math.sqrt(1 - c * c));
  arm.up.position.copy(shoulder);
  arm.up.quaternion.setFromUnitVectors(DOWN, V2.subVectors(el, shoulder).normalize());
  arm.up.scale.y = st;
  arm.fore.position.copy(el);
  arm.fore.quaternion.setFromUnitVectors(DOWN, V2.subVectors(hand, el).normalize());
  arm.fore.scale.y = st;
  arm.palm.position.copy(hand);
}
const SH = new THREE.Vector3();
const HD = new THREE.Vector3();
const M3 = new THREE.Matrix4();
const AX = new THREE.Vector3();
const AY = new THREE.Vector3();
const AZ = new THREE.Vector3();
/** Oriente le gant : les doigts s'enroulent autour du manche, le dos de la main vers l'extérieur. */
function gripPalm(arm, shaft) {
  AX.copy(shaft).normalize().multiplyScalar(arm.sx); // le manche passe dans le creux des doigts, pouce vers la palette
  AZ.subVectors(arm.palm.position, arm.fore.position).normalize();
  AY.copy(AZ).negate(); // le poignet, vers l'avant-bras
  AY.addScaledVector(AX, -AY.dot(AX)).normalize();
  AZ.crossVectors(AX, AY);
  arm.palm.quaternion.setFromRotationMatrix(M3.makeBasis(AX, AY, AZ));
}
function poseUpper(an, dt = 0, m = null) {
  const P = an.pose;
  const R = an.goalie ? 0 : 1;
  an.upper.rotation.set(an.tilt + P.bend, P.twist + READY.twist * R, P.side + READY.side * R, 'YXZ');
  // la tête reste levée, tournée vers le jeu, quel que soit le mouvement des épaules
  an.head.rotation.set(-an.tilt - P.bend * 0.8 + 0.06, -(P.twist + READY.twist * R) * 0.85, -(P.side + READY.side * R) * 0.85, 'YXZ');
  an.upper.updateMatrix();
  if (an.pelvis) {
    an.pelvis.position.copy(an.upper.position);
    an.pelvis.rotation.set((an.tilt + P.bend) * 0.4, P.twist * 0.3, 0);
  }
  if (an.goalie) {
    poseGoalieHands(an, dt, m);
    return;
  }
  applyStick(an.stick, P);
  for (const arm of an.arms) {
    if (an.shoulder) SH.set(an.shoulder.x * arm.sx, an.shoulder.y, an.shoulder.z);
    else SH.set(0.265 * arm.sx, 0.485, 0);
    SH.applyMatrix4(an.upper.matrix);
    if (arm.sx > 0) {
      HD.copy(an.stick.position);
      poseArm(arm, SH, HD, 0.45, 0.9, 0.25); // coude plié, près des côtes, vers l'arrière
    } else {
      HD.copy(HAND_LOW).applyQuaternion(an.stick.quaternion).add(an.stick.position);
      poseArm(arm, SH, HD, 0.5, 0.35, 0.75); // bras presque tendu, coude vers le bas
    }
    gripPalm(arm, V2.copy(HAND_LOW).applyQuaternion(an.stick.quaternion));
  }
}

/**
 * Mains du gardien. Une seule main tient la crosse, en haut de la partie large ; la lame reste à plat sur la
 * glace devant les patins. Le bouclier est sur le dos de cette main, face au tireur. La mitaine est ouverte
 * vers le tireur, sur le côté ; elle monte ou descend selon son style et va chercher un tir de son côté.
 */
const E1 = new THREE.Euler();
function poseGoalieHands(an, dt, m) {
  const G = (an.hands ||= { gx: 0.44, gy: 0.76, gz: 0.5, bx: -0.37, by: 0.67, bz: 0.46, v: {} });
  const drop = -an.body.position.y; // descendu en papillon : on compense pour rester au niveau de la glace
  const low = an.butterfly ? 0.13 : 0;
  const st = (m && m.keeper) || {};
  // hauteurs mesurées depuis la glace
  let gx = 0.44;
  let gy = (0.74 + 0.22 * (st.gloveHigh || 0)) - low;
  let gz = 0.5;
  let bx = -0.37;
  let by = (0.67 + 0.13 * (st.blockerHigh || 0)) - low;
  let w = 11;
  if (an.keep) G.bz = an.keep.bz;
  if (st.save) {
    // un tir arrive (ou il l'a dans la mitaine) : la bonne main va à sa rencontre
    w = 24;
    if (st.save.x > 0.05) {
      gx = Math.max(0.12, Math.min(0.85, st.save.x));
      gy = Math.max(0.3, Math.min(1.3, st.save.y));
      gz = 0.52;
    } else if (st.save.y > 0.3) {
      bx = Math.max(-0.75, Math.min(-0.2, st.save.x + 0.02));
      by = Math.max(0.55, Math.min(1.12, st.save.y - 0.04));
    }
  }
  const K = an.keep; // vrai modèle : la crosse fait partie de la main du bouclier
  if (K) {
    if (!st.save) {
      gx = K.gx;
      gy = K.gy + (-0.06 + 0.2 * (st.gloveHigh || 0)) - low;
      by = K.by + (-0.03 + 0.12 * (st.blockerHigh || 0)) - low * 1.3;
      bx = K.bx;
      gz = K.gz;
    }
  }
  spring(G, 'gx', gx, w, dt);
  spring(G, 'gy', gy, w, dt);
  spring(G, 'gz', gz, w, dt);
  spring(G, 'bx', bx, w, dt);
  spring(G, 'by', by, w, dt);
  for (const arm of an.arms) {
    if (an.shoulder) SH.set(an.shoulder.x * arm.sx, an.shoulder.y, an.shoulder.z);
    else SH.set(0.28 * arm.sx, 0.49, 0.01);
    SH.applyMatrix4(an.upper.matrix);
    if (arm.sx > 0) {
      HD.set(G.gx, G.gy + drop, G.gz);
      poseArm(arm, SH, HD, 1.0, 0.35, 0.7);
      // paume vers le tireur, doigts en haut et un peu vers l'extérieur
      arm.palm.quaternion.setFromEuler(E1.set(-0.1, -0.1, -0.55 + (G.gx - 0.44) * -0.9));
    } else {
      HD.set(G.bx, G.by + drop, G.bz);
      poseArm(arm, SH, HD, 1.0, 0.35, 0.7);
      if (K) {
        // main plus basse : la crosse se couche vers l'avant, la lame reste sur la glace
        const a0 = Math.acos(K.by / K.reach);
        arm.palm.quaternion.setFromEuler(E1.set(a0 - Math.acos(Math.min(1, Math.max(0.2, G.by / K.reach))), 0, 0));
        continue;
      }
      arm.palm.quaternion.setFromEuler(E1.set(-0.12, -0.2, 0.22));
      // La lame reste à plat sur la glace : le manche ne bascule que d'avant en arrière. Si la main monte
      // plus haut que la partie large, la crosse décolle avec elle.
      const reach = G_STICK.paddle + 0.05;
      const tall = Math.cos(G_STICK.angle) * reach;
      const phi = Math.acos(Math.min(1, (G.by - 0.02) / tall));
      an.stick.rotation.set(-phi, 0, 0);
      an.stick.position.set(G.bx + Math.sin(G_STICK.angle) * reach, G.by + drop - Math.cos(phi) * tall, G.bz + 0.02 + Math.sin(phi) * tall);
    }
  }
}

// Matériaux partagés (une seule copie pour tous les joueurs : plus léger sur téléphone).
const MAT = {};
function mat(key, color, extra) {
  if (!MAT[key]) MAT[key] = std(color, extra);
  return MAT[key];
}
/** Ombre douce sous les joueurs (partagée), au-dessus des lignes de la glace. */
function shadowMat() {
  if (!MAT.shadow) MAT.shadow = new THREE.MeshBasicMaterial({ color: 0x0b2545, transparent: true, opacity: 0.1, depthWrite: false, ...decal(7) });
  return MAT.shadow;
}
const BACK_TEX = new Map();
const CREST = {};
/** Petit carré bombé qui épouse la poitrine. */
function crestGeometry(goalie) {
  const key = goalie ? 'g' : 's';
  if (!CREST[key]) {
    const w = goalie ? 0.28 : 0.27;
    const geo = new THREE.PlaneGeometry(w, w, 6, 4);
    const P = geo.attributes.position;
    const rx = goalie ? 0.29 : 0.27;
    const rz = (goalie ? 0.29 : 0.27) * 0.8;
    for (let i = 0; i < P.count; i++) {
      const x = P.getX(i);
      const y = P.getY(i);
      P.setXYZ(i, x, y + 0.29, rz * Math.sqrt(Math.max(0, 1 - (x / rx) ** 2)) + 0.007);
    }
    geo.computeVertexNormals();
    CREST[key] = geo;
  }
  return CREST[key];
}
const GRID = {}; // grilles de casque (matériaux partagés)
/** Numéro imprimé dans le dos du maillot. */
function backNumber(num) {
  const key = String(num);
  if (!BACK_TEX.has(key)) {
    const c = document.createElement('canvas');
    c.width = 128;
    c.height = 128;
    const g = c.getContext('2d');
    g.font = `900 ${key.length > 2 ? 52 : 86}px system-ui, sans-serif`;
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.lineWidth = 10;
    g.strokeStyle = '#0b2545';
    g.strokeText(key, 64, 70);
    g.fillStyle = '#ffffff';
    g.fillText(key, 64, 70);
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    BACK_TEX.set(key, new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false }));
  }
  return BACK_TEX.get(key);
}

/** Matériau unique des joueurs et du décor : la couleur est dans les sommets. */
let VC = null;
const vcMat = () => VC || (VC = new THREE.MeshLambertMaterial({ vertexColors: true }));

/**
 * Fusionne toutes les pièces opaques d'un groupe (sous-groupes fixes compris) en UN seul objet, la
 * couleur de chaque pièce étant gardée dans ses sommets : un joueur entier coûte une dizaine
 * d'objets à dessiner au lieu d'une cinquantaine. Les objets avec texture ou grille restent à part.
 */
function mergeStatic(group, { cast = false, receive = false } = {}) {
  group.updateMatrixWorld(true);
  const inv = new THREE.Matrix4().copy(group.matrixWorld).invert();
  const parts = [];
  const visit = (o) => {
    for (const ch of [...o.children]) {
      if (ch.userData.keep) continue;
      if (ch.isMesh) {
        const m = ch.material;
        if (m.map || m.wireframe || m.transparent || !m.isMeshStandardMaterial) continue;
        const geo = ch.geometry.index ? ch.geometry.toNonIndexed() : ch.geometry.clone();
        const mtx = new THREE.Matrix4().multiplyMatrices(inv, ch.matrixWorld);
        geo.applyMatrix4(mtx);
        parts.push({ geo, color: m.color, flip: mtx.determinant() < 0 });
        o.remove(ch);
      } else visit(ch);
    }
  };
  visit(group);
  let n = 0;
  for (const q of parts) n += q.geo.attributes.position.count;
  if (!n) return null;
  const pos = new Float32Array(n * 3);
  const nor = new Float32Array(n * 3);
  const col = new Float32Array(n * 3);
  let o = 0;
  for (const { geo, color, flip } of parts) {
    const P = geo.attributes.position;
    const N = geo.attributes.normal;
    for (let k = 0; k < P.count; k++) {
      // Pièce en miroir : on inverse le sens des triangles pour garder les faces vers l'extérieur.
      const src = flip && k % 3 ? k - (k % 3) + (3 - (k % 3)) : k;
      const d = (o + k) * 3;
      pos.set([P.getX(src), P.getY(src), P.getZ(src)], d);
      nor.set([N.getX(src), N.getY(src), N.getZ(src)], d);
      col.set([color.r, color.g, color.b], d);
    }
    o += P.count;
    geo.dispose();
  }
  const merged = new THREE.BufferGeometry();
  merged.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  merged.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
  merged.setAttribute('color', new THREE.BufferAttribute(col, 3));
  const mesh = new THREE.Mesh(merged, vcMat());
  mesh.castShadow = cast;
  mesh.receiveShadow = receive;
  group.add(mesh);
  return mesh;
}

// Longueurs de la jambe (m) : cuisse, tibia, puis cheville → lame.
const LEG = { hipY: 0.75, thigh: 0.4, shin: 0.36, foot: 0.11 };

/**
 * Pose une jambe pour que le patin arrive en (x, y, z) sous la hanche : on calcule l'angle de la
 * hanche et du genou (cinématique inverse). La lame reste à plat, inclinée vers l'extérieur en poussant.
 */
function poseLeg(leg, x, y, z) {
  const D0 = leg.dim || LEG;
  const dx = x - leg.hip.position.x;
  const down = leg.hip.position.y - (y + D0.foot);
  const roll = Math.atan2(dx, down);
  const L = Math.hypot(dx, down);
  const dz = z - leg.hip.position.z;
  // Presque tendue, la jambe approche de sa longueur en douceur : en butée, le genou claquerait.
  const max = D0.thigh + D0.shin;
  const over = Math.hypot(L, dz) / max - 0.94;
  const D = Math.max(0.2, max * (0.94 + (over > 0 ? 0.05 * (1 - Math.exp(-over / 0.05)) : over)));
  const line = Math.atan2(dz, L);
  const a = Math.acos((D0.thigh ** 2 + D * D - D0.shin ** 2) / (2 * D0.thigh * D));
  const b = Math.acos((D0.shin ** 2 + D * D - D0.thigh ** 2) / (2 * D0.shin * D));
  const thigh = line + a;
  const shin = line - b;
  leg.hip.rotation.set(-thigh, 0, roll);
  leg.knee.rotation.set(thigh - shin, 0, 0);
  leg.ankle.rotation.set(shin, 0, leg.flat ? -roll * leg.flat : 0);
}

// ---------- équipement ----------
// Formes construites une seule fois et partagées. Convention : y vers le haut, +z vers l'avant.
const GEO = {};
const geo = (key, make) => GEO[key] || (GEO[key] = make());
/** Volume de révolution d'après un profil [rayon, hauteur], écrasé en profondeur par `flat`. */
const lathe = (key, pts, flat = 1, seg = 11) =>
  geo(key, () => new THREE.LatheGeometry(pts.map(([r, y]) => new THREE.Vector2(r, y)), seg).scale(1, 1, flat));
/** Plaque découpée selon un contour (x, y), arrondie sur les bords, centrée en profondeur. */
function plate(key, pts, depth, bevel = 0.012, smooth = true) {
  return geo(key, () => {
    const sh = new THREE.Shape();
    const v = pts.map(([x, y]) => new THREE.Vector2(x, y));
    if (smooth) {
      const c = new THREE.CatmullRomCurve3(v.map((q) => new THREE.Vector3(q.x, q.y, 0)), true, 'catmullrom', 0.35);
      sh.setFromPoints(c.getPoints(Math.round(pts.length * 1.6)).map((q) => new THREE.Vector2(q.x, q.y)));
    } else sh.setFromPoints(v);
    const g = new THREE.ExtrudeGeometry(sh, { depth: depth - 2 * bevel, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 1, steps: 1, curveSegments: 1 });
    return g.translate(0, 0, -depth / 2 + bevel);
  });
}
/** Boîte aux arêtes adoucies. */
const soft = (w, h, d, r = 0.015) =>
  plate(`soft${w},${h},${d},${r}`, [[-w / 2 + r, -h / 2 + r], [w / 2 - r, -h / 2 + r], [w / 2 - r, h / 2 - r], [-w / 2 + r, h / 2 - r]], d, r, false);
/** Grille de casque : de vrais barreaux, horizontaux et verticaux. */
function cageGeometry(key, r, wide, y0, y1, rows, cols, tube = 0.0035) {
  return geo(key, () => {
    const list = [];
    const bar = (pts) => list.push(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 4, tube, 3).toNonIndexed());
    const at = (a, y) => new THREE.Vector3(Math.sin(a) * r * Math.cos(y * 2.2), y, Math.cos(a) * r * Math.cos(y * 2.2));
    for (let i = 0; i < rows; i++) {
      const y = y0 + ((y1 - y0) * i) / (rows - 1);
      bar([-1, -0.5, 0, 0.5, 1].map((t) => at(t * wide, y)));
    }
    for (let i = 0; i < cols; i++) {
      const a = -wide + (2 * wide * i) / (cols - 1);
      bar([0, 0.5, 1].map((t) => at(a, y0 + (y1 - y0) * t)));
    }
    return joinPositions(list);
  });
}
const GEAR = {
  // chaussure de patin vue de profil (x = avant), extrudée en largeur
  boot: () => geo('boot', () => plate('bootP', [[-0.07, -0.06], [0.12, -0.066], [0.172, -0.05], [0.176, -0.02], [0.14, 0.004], [0.078, 0.026], [0.056, 0.075], [0.05, 0.118], [-0.03, 0.118], [-0.072, 0.142], [-0.076, 0.07], [-0.08, 0.0]], 0.116, 0.024).clone().rotateY(-Math.PI / 2)),
  tongue: () => geo('tongue', () => plate('tongueP', [[0.04, 0.02], [0.088, 0.015], [0.08, 0.08], [0.092, 0.155], [0.05, 0.15]], 0.07, 0.012).clone().rotateY(-Math.PI / 2)),
  holder: () => geo('holder', () => plate('holderP', [[-0.09, -0.06], [-0.03, -0.06], [-0.02, -0.092], [0.05, -0.092], [0.065, -0.062], [0.135, -0.062], [0.15, -0.1], [-0.095, -0.1]], 0.026, 0.004, false).clone().rotateY(-Math.PI / 2)),
  runner: () => geo('runner', () => plate('runnerP', [[-0.12, -0.093], [0.16, -0.093], [0.178, -0.082], [0.17, -0.1], [0.14, -0.11], [-0.1, -0.11], [-0.125, -0.103]], 0.007, 0.0015, false).clone().rotateY(-Math.PI / 2)),
  // tibia : protège-tibia sous le bas, bombé au genou et au mollet
  shin: () => lathe('shin', [[0.045, -0.34], [0.06, -0.29], [0.082, -0.22], [0.09, -0.14], [0.086, -0.06], [0.1, 0.0], [0.098, 0.045], [0.07, 0.08], [0.005, 0.095]], 1.12),
  thigh: () => lathe('thigh', [[0.02, -0.3], [0.125, -0.335], [0.138, -0.32], [0.145, -0.22], [0.152, -0.1], [0.15, 0.02], [0.12, 0.09]], 1.08),
  // maillot ample : large aux épaules, droit, un peu évasé en bas
  jersey: () => lathe('jersey', [[0.05, -0.02], [0.262, -0.06], [0.272, -0.045], [0.262, 0.05], [0.262, 0.2], [0.275, 0.34], [0.27, 0.43], [0.22, 0.51], [0.14, 0.565], [0.085, 0.585]], 0.8, 16),
  chest: () => lathe('chest', [[0.05, -0.02], [0.284, -0.06], [0.295, -0.04], [0.285, 0.05], [0.285, 0.2], [0.3, 0.34], [0.295, 0.43], [0.24, 0.52], [0.15, 0.575], [0.09, 0.595]], 0.8, 16),
  sleeve: (g) => lathe(`sleeve${g}`, [[0.01, -0.33], [0.074 * g, -0.325], [0.084 * g, -0.29], [0.09 * g, -0.15], [0.1 * g, -0.03], [0.09 * g, 0.045], [0.04, 0.09]], 1),
  cuffS: (g) => lathe(`cuffS${g}`, [[0.01, -0.23], [0.07 * g, -0.235], [0.074 * g, -0.22], [0.078 * g, -0.08], [0.079 * g, 0.03], [0.05, 0.075]], 1),
  // gant : manchette évasée, puis dos de main en rouleaux
  gauntlet: () => lathe('gauntlet', [[0.01, -0.315], [0.056, -0.312], [0.066, -0.29], [0.082, -0.2], [0.087, -0.17], [0.03, -0.16]], 1.05, 12),
  // casque : coque ovale avec arrière descendant
  shell: () => geo('shell', () => new THREE.SphereGeometry(0.128, 16, 7, 0, Math.PI * 2, 0, Math.PI * 0.54).scale(0.94, 1.02, 1.2)),
  // jambière de gardien, vue de face : plus large au genou, resserrée à la cheville
  pad: () => plate('pad', [[-0.1, -0.44], [0.1, -0.44], [0.135, -0.36], [0.142, -0.1], [0.145, 0.12], [0.135, 0.27], [0.08, 0.32], [-0.08, 0.32], [-0.135, 0.27], [-0.145, 0.12], [-0.142, -0.1], [-0.135, -0.36]], 0.1, 0.028),
  // bouclier : rectangle aux coins ronds
  blocker: () => plate('blocker', [[-0.1, -0.19], [0, -0.2], [0.1, -0.19], [0.108, 0], [0.1, 0.19], [0, 0.2], [-0.1, 0.19], [-0.108, 0]], 0.05, 0.014),
  // mitaine vue de face (doigts en haut, pouce vers le corps) : contour, puis creux de la poche
  mitt: () => plate('mitt', [[-0.09, -0.15], [0.06, -0.16], [0.125, -0.09], [0.15, 0.03], [0.13, 0.15], [0.06, 0.2], [0.0, 0.17], [-0.05, 0.19], [-0.12, 0.13], [-0.14, 0.02], [-0.12, -0.08]], 0.075, 0.022),
  palm: () => plate('palm', [[-0.05, -0.09], [0.05, -0.09], [0.095, -0.03], [0.1, 0.07], [0.06, 0.13], [-0.01, 0.14], [-0.07, 0.1], [-0.085, 0.01]], 0.02, 0.008),
};

/** Crosse de gardien : lame, partie large (« paddle ») puis manche fin. Origine au talon, manche vers +y. */
const G_STICK = { paddle: 0.62, length: 1.3 };
function makeGoalieStick(trimMat) {
  const g = new THREE.Group();
  const add = (gm, m, x, y, z, rz = 0) => {
    const q = new THREE.Mesh(gm, m);
    q.position.set(x, y, z);
    q.rotation.z = rz;
    g.add(q);
    return q;
  };
  const shell = mat('gstick', 0xf0f2f5);
  const tape = mat('tape', 0x1a1d24);
  // le manche part vers la main (côté -x) : la lame, elle, reste à plat vers +x
  add(plate('gblade', [[-0.03, 0.0], [0.34, 0.0], [0.38, 0.03], [0.37, 0.085], [0.0, 0.1], [-0.05, 0.09]], 0.026, 0.006, false), tape, 0, 0, 0);
  const a = G_STICK.angle;
  const along = (d) => [-Math.sin(a) * d, Math.cos(a) * d];
  const part = (len, from, w, d, m) => {
    const [x, y] = along(from + len / 2);
    add(new THREE.BoxGeometry(w, len, d), m, x, y + 0.03, 0, a);
  };
  part(G_STICK.paddle, 0, 0.088, 0.024, shell);
  part(0.14, 0.2, 0.09, 0.026, trimMat);
  part(0.05, 0.4, 0.09, 0.026, mat('fire', 0xf07a00));
  part(G_STICK.length - G_STICK.paddle, G_STICK.paddle, 0.032, 0.024, shell);
  part(0.12, G_STICK.length - 0.1, 0.038, 0.03, tape);
  mergeStatic(g, { cast: true });
  return g;
}
G_STICK.angle = 0.34; // inclinaison du manche par rapport à la verticale

/**
 * Joueur de hockey (environ 1,75 m) : patins avec lame, bas rayés, culotte, maillot avec épaulières
 * et bandes, gants, casque avec grille, numéro dans le dos. Gardien : jambières, bouclier, mitaine,
 * plastron et masque. Jambes articulées à la hanche (foulées), corps qui se penche (voir animateTo).
 */
function makePlayer({ team, num, goalie, hand = 'R', me = false }) {
  const g = new THREE.Group();
  const jc = team ? COLORS.team : COLORS.opp;
  const tk = team ? 'T' : 'O';
  const jersey = mat('jersey' + tk, jc);
  const trim = mat('trim' + tk, team ? 0x0b2545 : 0x7a1020);
  const white = mat('white', 0xf4f6f8);
  const dark = mat('dark', COLORS.dark);
  const steel = mat('steel', 0xc9d1d9, { metalness: 0.7, roughness: 0.25 });
  const skin = mat('skin', COLORS.skin);
  const cyl = (rt, rb, h, m, seg = 12) => new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg), m);

  const ball = (r, m, w = 10, h = 8) => new THREE.Mesh(new THREE.SphereGeometry(r, w, h), m);
  const at = (parent, mesh, x, y, z) => {
    mesh.position.set(x, y, z);
    parent.add(mesh);
    return mesh;
  };
  const body = new THREE.Group();
  g.add(body);

  const piece = (parent, gm, m, x = 0, y = 0, z = 0) => at(parent, new THREE.Mesh(gm, m), x, y, z);
  const black = mat('black', 0x14171e);
  const lace = mat('lace', 0xe8ecf0);

  // --- Jambes : hanche → genou → cheville
  const legs = [];
  for (const sx of [-0.13, 0.13]) {
    const out = Math.sign(sx);
    const hip = new THREE.Group();
    hip.position.set(sx, LEG.hipY, -0.1);
    hip.rotation.order = 'ZXY';
    // culotte : coque rembourrée qui descend jusqu'au genou, bande sur le côté
    piece(hip, GEAR.thigh(), trim);
    piece(hip, soft(0.03, 0.27, 0.075), white, out * 0.142, -0.15, 0).rotation.z = out * -0.06;
    const knee = new THREE.Group();
    knee.position.y = -LEG.thigh;
    hip.add(knee);
    piece(knee, GEAR.shin(), goalie ? white : jersey, 0, 0, 0.012);
    if (!goalie) {
      // bas rayé, avec la bosse du protège-tibia devant
      for (const [y0, y1, r, m] of [[-0.105, -0.155, 0.0915, white], [-0.155, -0.19, 0.0905, trim], [-0.19, -0.24, 0.0885, white]]) {
        piece(knee, lathe(`band${y0}`, [[r - 0.006, y1], [r, y1 + 0.002], [r + 0.001, y0 - 0.002], [r - 0.006, y0]], 1.12), m, 0, 0, 0.012);
      }
      piece(knee, ball(0.07, jersey, 10, 7).geometry, jersey, 0, 0.0, 0.055).scale.set(1.05, 1.15, 0.75);
    } else {
      // jambière : grande plaque plate face au tireur, rouleaux de genou, bord extérieur relevé, pied couvert
      const pad = new THREE.Group();
      pad.position.set(0, -0.02, 0.115);
      knee.add(pad);
      piece(pad, GEAR.pad(), white);
      piece(pad, soft(0.05, 0.66, 0.05, 0.02), jersey, out * 0.118, -0.07, 0.04); // bourrelet extérieur
      for (const y of [0.02, 0.08, 0.14]) {
        const roll = piece(pad, geo('roll', () => new THREE.CapsuleGeometry(0.03, 0.18, 2, 6).rotateZ(Math.PI / 2).scale(1, 1, 0.75)), white, -out * 0.012, y, 0.05);
        roll.position.y = y;
      }
      piece(pad, soft(0.2, 0.05, 0.02, 0.008), jersey, -out * 0.02, -0.16, 0.048);
      piece(pad, soft(0.2, 0.03, 0.02, 0.008), trim, -out * 0.02, -0.215, 0.048);
      piece(pad, soft(0.2, 0.05, 0.02, 0.008), jersey, -out * 0.02, 0.23, 0.048);
      const toe = piece(pad, soft(0.2, 0.12, 0.05, 0.02), white, 0, -0.42, 0.045);
      toe.rotation.x = -0.75;
      for (const y of [-0.28, -0.05]) piece(knee, soft(0.21, 0.03, 0.2, 0.008), black, 0, y, 0.0); // sangles derrière la jambe
    }
    const ankle = new THREE.Group();
    ankle.position.y = -LEG.shin;
    knee.add(ankle);
    // patin : coque montante, languette, lacets, embout, porte-lame à deux piliers, lame
    piece(ankle, GEAR.boot(), mat('boot', 0x4b5464));
    for (const k of [-1, 1]) piece(ankle, soft(0.006, 0.026, 0.12, 0.002), goalie ? jersey : trim, 0.059 * k, -0.02, 0.01).rotation.x = -0.25; // liseré
    piece(ankle, GEAR.tongue(), goalie ? white : mat('tongue', 0x3a4150));
    for (const [y, z] of [[0.022, 0.1], [0.045, 0.091], [0.068, 0.086], [0.091, 0.087]]) piece(ankle, soft(0.074, 0.008, 0.014, 0.003), lace, 0, y, z);
    piece(ankle, ball(0.047, black, 10, 7).geometry, mat('cap', 0x7c8797), 0, -0.03, 0.128).scale.set(1.24, 0.78, 1.08);
    piece(ankle, GEAR.holder(), white);
    piece(ankle, GEAR.runner(), steel);
    body.add(hip);
    const leg = { hip, knee, ankle, side: out };
    poseLeg(leg, sx * (goalie ? 2.3 : 1.35), 0, 0.02);
    legs.push(leg);
  }

  // --- Haut du corps : buste penché en avant, tête relevée (le regard vers le jeu)
  const tilt = goalie ? 0.62 : 0.55;
  const upper = new THREE.Group();
  upper.position.set(0, LEG.hipY + 0.03, -0.1);
  upper.rotation.x = tilt;
  piece(upper, ball(0.19, trim, 14, 10).geometry, trim, 0, -0.02, 0).scale.set(1.28, 0.8, 1.05);
  const fat = goalie ? 1.12 : 1;
  const depth = 0.8;
  piece(upper, goalie ? GEAR.chest() : GEAR.jersey(), jersey);
  // bandes du bas du maillot
  const R0 = goalie ? 0.295 : 0.27;
  for (const [y0, y1, m] of [[0.055, 0.02, white], [0.02, -0.005, trim], [-0.005, -0.04, white]]) {
    piece(upper, lathe(`hem${y0}${goalie}`, [[R0 - 0.01, y1], [R0 + 0.003, y1 + 0.002], [R0 + 0.002, y0 - 0.002], [R0 - 0.012, y0]], depth, 16), m);
  }
  // épaulières sous le tissu, col
  for (const sx of [-1, 1]) piece(upper, ball(0.105 * fat, jersey, 12, 8).geometry, jersey, 0.235 * sx * fat, 0.475, 0).scale.set(1.25, 0.72, 1.12);
  piece(upper, lathe('collar', [[0.1, 0.55], [0.106, 0.575], [0.094, 0.605], [0.08, 0.6]], 0.95), white);

  // --- Tête
  const headG = new THREE.Group();
  headG.position.set(0, 0.6, 0.02);
  headG.rotation.x = -tilt + 0.06;
  upper.add(headG);
  piece(headG, lathe('neck', [[0.07, -0.06], [0.06, 0.03], [0.055, 0.08]], 1), skin);
  if (goalie) {
    // masque : coque avec menton avancé, ouverture sombre et barreaux, protège-gorge
    piece(headG, ball(0.128, white, 18, 12).geometry, white, 0, 0.145, -0.005).scale.set(0.95, 1.1, 1.12);
    piece(headG, ball(0.085, white, 14, 9).geometry, white, 0, 0.055, 0.055).scale.set(1.05, 0.75, 1.05); // menton
    piece(headG, geo('mcap', () => new THREE.SphereGeometry(0.13, 18, 6, 0, Math.PI * 2, 0, Math.PI * 0.27)), jersey, 0, 0.145, -0.005).scale.set(0.95, 1.1, 1.12); // calotte peinte
    piece(headG, plate('eyes', [[-0.075, 0.03], [0, 0.045], [0.075, 0.03], [0.07, -0.035], [0.035, -0.06], [-0.035, -0.06], [-0.07, -0.035]], 0.03, 0.008), black, 0, 0.15, 0.125);
    piece(headG, cageGeometry('gcage', 0.152, 0.52, -0.055, 0.045, 5, 6, 0.0032), steel, 0, 0.15, 0.002);
    piece(headG, soft(0.12, 0.075, 0.012, 0.005), mat('clear', 0xb9cad8), 0, -0.035, 0.085).rotation.x = 0.25;
  } else {
    const hm = team ? mat('helmT', 0x0b2545) : mat('helmO', 0x16181f);
    const hm2 = team ? mat('helmT2', 0x1a3d73) : mat('helmO2', 0x333843);
    piece(headG, ball(0.1, skin, 14, 10).geometry, skin, 0, 0.12, 0.012).scale.set(0.95, 1.15, 1);
    piece(headG, GEAR.shell(), hm, 0, 0.15, -0.008);
    // arête, aérations, protège-oreilles et nuque
    piece(headG, geo('ridge', () => new THREE.TorusGeometry(0.139, 0.013, 5, 14, Math.PI * 0.78).rotateY(Math.PI / 2).rotateX(0.35)), hm2, 0, 0.147, -0.006).scale.set(1.6, 0.94, 1.08);
    for (const sx of [-1, 1]) {
      piece(headG, plate('ear', [[-0.05, 0.05], [0.055, 0.05], [0.05, -0.02], [0.015, -0.075], [-0.03, -0.07], [-0.055, -0.02]], 0.024, 0.008).clone().rotateY(Math.PI / 2), hm, 0.112 * sx, 0.115, -0.018);
      piece(headG, ball(0.02, black, 8, 6).geometry, black, 0.122 * sx, 0.105, -0.012).scale.x = 0.5;
      for (const z of [-0.055, 0.005]) piece(headG, soft(0.012, 0.012, 0.036, 0.004), black, 0.06 * sx, 0.255, z).rotation.z = -0.5 * sx;
      piece(headG, soft(0.006, 0.09, 0.012, 0.002), black, 0.078 * sx, 0.045, 0.05).rotation.z = 0.35 * sx; // mentonnière
    }
    piece(headG, soft(0.19, 0.1, 0.05, 0.018), hm, 0, 0.105, -0.115);
    // grille : vrais barreaux et coque de menton
    piece(headG, cageGeometry('cage', 0.158, 0.78, -0.075, 0.045, 6, 7, 0.0028), steel, 0, 0.125, -0.012);
    piece(headG, ball(0.045, white, 10, 7).geometry, white, 0, 0.026, 0.08).scale.set(0.8, 0.42, 0.65);
    for (const sx of [-1, 1]) {
      piece(headG, ball(0.015, white, 8, 6).geometry, white, 0.036 * sx, 0.13, 0.1).scale.set(1.2, 0.8, 0.6);
      piece(headG, ball(0.0085, black, 7, 5).geometry, black, 0.035 * sx, 0.13, 0.109).scale.z = 0.5;
      piece(headG, soft(0.034, 0.006, 0.008, 0.002), mat('brow', 0x4a3220), 0.037 * sx, 0.152, 0.104).rotation.z = 0.12 * sx;
    }
    piece(headG, ball(0.014, skin, 7, 5).geometry, skin, 0, 0.105, 0.112).scale.set(0.9, 1.2, 0.9);
    piece(headG, soft(0.04, 0.006, 0.006, 0.002), mat('lip', 0xa8604e), 0, 0.072, 0.104);
  }

  // Numéro dans le dos (ou une bande pour ton joueur)
  const back = num != null && num !== 'TOI' ? new THREE.Mesh(new THREE.PlaneGeometry(0.3, 0.3), backNumber(num)) : new THREE.Mesh(soft(0.32, 0.055, 0.014, 0.005), white);
  back.rotation.y = Math.PI;
  back.rotation.x = -0.04;
  at(upper, back, 0, 0.3, goalie ? -0.246 : -0.228);

  // Écusson du club sur la poitrine (équipe bleue)
  let crest = null;
  if (team) {
    crest = new THREE.Mesh(crestGeometry(goalie), CREST.m || (CREST.m = new THREE.MeshLambertMaterial({ map: logoTexture(), transparent: true, depthWrite: false, ...decal(2) })));
    upper.add(crest);
  }

  // --- Bras et mains. Construit pour un droitier ; un gaucher est le miroir (le numéro reste lisible).
  const rig = new THREE.Group();
  const side = hand === 'L' ? -1 : 1;
  rig.scale.x = side;
  body.add(rig);
  rig.add(upper);
  back.scale.x = side;
  if (crest) crest.scale.x = side;
  const arms = [1, -1].map((sx) => {
    const up = new THREE.Group();
    piece(up, GEAR.sleeve(fat), jersey);
    piece(up, lathe(`armband${fat}`, [[0.083 * fat, -0.235], [0.092 * fat, -0.233], [0.0945 * fat, -0.19], [0.084 * fat, -0.188]], 1), white);
    const fore = new THREE.Group();
    piece(fore, GEAR.cuffS(fat), jersey);
    piece(fore, lathe(`cuffband${fat}`, [[0.07 * fat, -0.2], [0.0775 * fat, -0.198], [0.08 * fat, -0.15], [0.07 * fat, -0.148]], 1), white);
    const palm = new THREE.Group(); // la main : gant, bouclier ou mitaine
    if (!goalie) {
      piece(fore, GEAR.gauntlet(), trim);
      // gant refermé sur le manche : dos en trois rouleaux, doigts en deux phalanges, pouce
      const roll = geo('groll', () => new THREE.CapsuleGeometry(0.021, 0.05, 1, 6).rotateZ(Math.PI / 2));
      const finger = geo('gfinger', () => new THREE.CapsuleGeometry(0.0145, 0.026, 1, 5));
      piece(palm, soft(0.1, 0.085, 0.05, 0.018), trim, 0, 0.012, -0.02);
      for (const y of [0.045, 0.012, -0.02]) piece(palm, roll, y === 0.012 ? white : trim, 0, y, -0.045);
      for (let f = 0; f < 4; f++) {
        const x = -0.037 + f * 0.025;
        piece(palm, finger, trim, x, -0.045, -0.018).rotation.x = 0.5;
        piece(palm, finger, black, x, -0.05, 0.02).rotation.x = -1.0;
      }
      const thumb = piece(palm, finger, trim, sx * 0.056, -0.012, 0.012);
      thumb.scale.set(1.25, 1.2, 1.25);
      thumb.rotation.set(-0.5, 0, 0.5 * sx);
      for (const q of palm.children) q.position.y += 0.035;
    } else if (sx < 0) {
      // main de la crosse : gant fermé, bouclier fixé sur le dos de la main, face au tireur
      piece(palm, soft(0.09, 0.1, 0.075, 0.02), black);
      piece(palm, GEAR.blocker(), white, -0.02, 0.035, 0.07);
      piece(palm, soft(0.15, 0.05, 0.012, 0.005), jersey, -0.02, 0.13, 0.095);
      piece(palm, soft(0.15, 0.025, 0.012, 0.005), trim, -0.02, 0.085, 0.095);
      piece(palm, soft(0.15, 0.05, 0.012, 0.005), jersey, -0.02, -0.07, 0.095);
      piece(fore, lathe('bcuff', [[0.075, -0.3], [0.09, -0.27], [0.095, -0.14], [0.08, -0.13]], 1), white);
    } else {
      // mitaine : manchette, paume creuse, poche en filet entre le pouce et les doigts
      piece(palm, GEAR.mitt(), white);
      piece(palm, GEAR.palm(), mat('leather', 0x23272f), 0.005, 0.01, 0.036);
      piece(palm, geo('pocket', () => new THREE.TorusGeometry(0.072, 0.013, 5, 14, Math.PI * 1.15).rotateZ(-0.25)), jersey, 0.02, 0.075, 0.038);
      for (const r of [-0.4, 0, 0.4]) piece(palm, soft(0.006, 0.12, 0.006, 0.002), lace, 0.02 + r * 0.09, 0.1, 0.048).rotation.z = r * 0.7;
      for (const y of [0.075, 0.115]) piece(palm, soft(0.1, 0.006, 0.006, 0.002), lace, 0.02, y, 0.05);
      piece(palm, soft(0.19, 0.11, 0.07, 0.02), white, -0.01, -0.185, -0.012); // manchette
      piece(palm, soft(0.17, 0.03, 0.012, 0.005), jersey, -0.01, -0.185, 0.026);
    }
    for (const q of [up, fore, palm]) {
      mergeStatic(q, { cast: goalie && q === palm });
      rig.add(q);
    }
    return { up, fore, palm, sx };
  });

  // Une pièce par membre (plus la crosse) : léger, et tout reste articulé.
  for (const leg of legs) {
    headG.userData.keep = true;
    leg.knee.userData.keep = leg.ankle.userData.keep = leg.hip.userData.keep = true;
    for (const part of [leg.ankle, leg.knee, leg.hip]) mergeStatic(part, { cast: part !== leg.ankle });
  }
  mergeStatic(headG, { cast: false });
  mergeStatic(upper, { cast: true });
  const stick = goalie ? makeGoalieStick(jersey) : makeStick({ hand: 'R' });
  rig.add(stick);
  if (goalie) g.scale.set(1.12, 1.04, 1.12);

  // Ombre douce sous le joueur
  const shadow = new THREE.Mesh(
    new THREE.CircleGeometry(0.42, 20),
    shadowMat(),
  );
  shadow.rotation.x = -Math.PI / 2;
  shadow.position.y = 0.006;
  g.add(shadow);
  g.userData.anim = { body, rig, upper, head: headG, arms, side, tilt, legs, stick, goalie, pose: newPose(), phase: Math.random() * 6, last: null };

  if (num != null) {
    const label = numberSprite(num, me ? '#e0a800' : team ? '#1e66f5' : '#e5484d');
    label.position.y = 1.98;
    g.add(label);
  }

  dress(g, { team, goalie });
  return g;
}

// ---------- vrais modèles 3D ----------
// Joueur et gardien « Ice Hockey Player » et « Ice Hockey Goalie » de mint.gg (CC0, domaine public), préparés
// par tools/build_models.py : allégés, repeints aux couleurs des équipes, peau attachée à des os. Chaque os
// suit un membre du squelette articulé ci-dessus, donc tous les gestes du jeu s'appliquent aux modèles.
// Tant qu'ils ne sont pas chargés (ou hors ligne sans cache), on garde les joueurs dessinés par le code.
const MODEL = { player: null, goalie: null, tex: {}, wait: new Set() };
const V = (a) => new THREE.Vector3(...a);
async function loadModel(name) {
  const url = (f) => new URL(`../assets/models/${f}`, import.meta.url).href;
  const res = await fetch(url(`${name}.bin`));
  if (!res.ok) throw new Error(`${name} : ${res.status}`);
  const buf = await res.arrayBuffer();
  const n = new DataView(buf).getUint32(0, true);
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n)));
  const part = (k, T) => new T(buf, 4 + n + head.parts[k][0], head.parts[k][1]);
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(part('position', Float32Array), 3));
  geometry.setAttribute('normal', new THREE.BufferAttribute(part('normal', Int8Array), 4, true));
  geometry.setAttribute('uv', new THREE.BufferAttribute(part('uv', Float32Array), 2));
  geometry.setAttribute('skinIndex', new THREE.BufferAttribute(part('skinIndex', Uint8Array), 4));
  geometry.setAttribute('skinWeight', new THREE.BufferAttribute(part('skinWeight', Uint8Array), 4, true));
  geometry.setIndex(new THREE.BufferAttribute(part('index', Uint16Array), 1));
  const mats = {};
  await Promise.all(
    ['blue', 'red'].map(async (t) => {
      const map = await new THREE.TextureLoader().loadAsync(url(`${name}-${t}.webp`));
      map.flipY = false;
      map.colorSpace = THREE.SRGBColorSpace;
      map.anisotropy = 4;
      mats[t] = new THREE.MeshLambertMaterial({ map });
    }),
  );
  const J = {};
  for (const [k, a] of Object.entries(head.joints)) J[k] = V(a);
  // Pose d'origine de chaque os : position de l'articulation et direction du membre
  const rest = {};
  const put = (b, at, q = new THREE.Quaternion()) => (rest[b] = new THREE.Matrix4().compose(at, q, new THREE.Vector3(1, 1, 1)).invert());
  const limb = (a, b) => new THREE.Quaternion().setFromUnitVectors(DOWN, b.clone().sub(a).normalize());
  const legQ = (a, b) => {
    const d = b.clone().sub(a);
    return new THREE.Quaternion().setFromEuler(new THREE.Euler(-Math.atan2(d.z, Math.hypot(d.x, d.y)), 0, Math.atan2(d.x, -d.y), 'ZXY'));
  };
  const lean = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), Math.atan2(J.neck.z - J.waist.z, J.neck.y - J.waist.y));
  put('pelvis', J.waist);
  put('chest', J.waist, lean);
  put('head', J.neck);
  for (const S of ['L', 'R']) {
    put(`up${S}`, J[`sh${S}`], limb(J[`sh${S}`], J[`el${S}`]));
    put(`fore${S}`, J[`el${S}`], limb(J[`el${S}`], J[`ha${S}`]));
    put(`palm${S}`, J[`ha${S}`]);
    put(`thigh${S}`, J[`hip${S}`], legQ(J[`hip${S}`], J[`kn${S}`]));
    put(`shin${S}`, J[`kn${S}`], legQ(J[`kn${S}`], J[`an${S}`]));
    put(`foot${S}`, J[`an${S}`]);
  }
  const inChest = (p) => p.clone().sub(J.waist).applyQuaternion(lean.clone().invert());
  MODEL[name] = { geometry, mats, bones: head.bones, rest, J, back: head.back, inChest };
}
/** À appeler une fois : charge les modèles, puis habille tous les joueurs déjà présents. */
export async function loadModels() {
  await Promise.all(['player', 'goalie'].map((n) => loadModel(n).catch((e) => console.warn('Modèle 3D indisponible', e))));
  for (const w of [...MODEL.wait]) w();
  MODEL.wait.clear();
}

function dress(g, { team, goalie }) {
  const M = MODEL[goalie ? 'goalie' : 'player'];
  if (!M) {
    MODEL.wait.add(() => dress(g, { team, goalie }));
    return;
  }
  const an = g.userData.anim;
  const { J } = M;
  // On retire les pièces dessinées, sauf les gants fermés sur la crosse, la crosse et le numéro.
  const strip = (o, keep = () => false) => {
    for (const c of [...o.children]) if (c.isMesh && !keep(c)) o.remove(c);
  };
  strip(an.upper, (c) => c.material.map && c.material.type === 'MeshBasicMaterial');
  strip(an.head);
  for (const a of an.arms) {
    strip(a.up);
    strip(a.fore);
    if (goalie && a.sx < 0) strip(a.palm); // on garde la mitaine
  }
  for (const l of an.legs) for (const k of ['hip', 'knee', 'ankle']) strip(l[k]);
  if (goalie) {
    an.stick.visible = false;
    g.scale.set(1, 1, 1);
  }
  // Longueurs du modèle
  const len = (a, b) => J[a].distanceTo(J[b]);
  const dim = { hipY: goalie ? 0.75 : 0.79, thigh: (len('hipL', 'knL') + len('hipR', 'knR')) / 2, shin: (len('knL', 'anL') + len('knR', 'anR')) / 2, foot: (J.anL.y + J.anR.y) / 2 };
  an.hipY = dim.hipY;
  an.hipX = Math.abs(J.hipL.x - J.hipR.x) / 2;
  for (const l of an.legs) {
    l.dim = dim;
    l.flat = goalie ? 0.8 : 0.35;
    l.knee.position.y = -dim.thigh;
    l.ankle.position.y = -dim.shin;
    if (!goalie) {
      // vraies lames sous les chaussures
      const irons = new THREE.Group();
      irons.position.set(0, 0.11 - dim.foot, 0.02);
      for (const [gm, m] of [[GEAR.holder(), mat('white', 0xf4f6f8)], [GEAR.runner(), mat('steel', 0xc9d1d9)]]) irons.add(new THREE.Mesh(gm, m));
      mergeStatic(irons);
      l.ankle.add(irons);
    }
  }
  const shL = M.inChest(J.shL);
  const shR = M.inChest(J.shR);
  an.shoulder = new THREE.Vector3((shL.x - shR.x) / 2, (shL.y + shR.y) / 2, (shL.z + shR.z) / 2);
  for (const a of an.arms) {
    a.dim = { up: (len('shL', 'elL') + len('shR', 'elR')) / 2, fore: (len('elL', 'haL') + len('elR', 'haR')) / 2 };
    a.palm.scale.setScalar(goalie ? 1.1 : 1.22);
  }
  an.head.position.copy(M.inChest(J.neck));
  const num = an.upper.children.find((c) => c.isMesh);
  if (num) num.position.copy(M.inChest(new THREE.Vector3(0, M.back[0], M.back[1] - 0.012)));
  an.pelvis = new THREE.Group();
  an.rig.add(an.pelvis);
  if (goalie) {
    an.tilt = 0.42;
    an.keep = { gx: J.haL.x, gy: J.haL.y, gz: J.haL.z + 0.06, bx: J.haR.x - 0.06, by: J.haR.y, bz: J.haR.z + 0.06, reach: Math.hypot(J.haR.y, 0.36) };
    an.hands = { ...an.keep, v: {} };
  }

  // Os : chacun est collé à un membre du squelette. Pour un gaucher, le squelette est en miroir mais pas la
  // peau (sinon le logo serait à l'envers) : on échange les bras et on annule le miroir.
  const mir = an.side < 0;
  const arm = (S) => an.arms[(S === 'L') !== mir ? 0 : 1];
  const leg = (S) => an.legs[S === 'L' ? 1 : 0];
  const host = { pelvis: an.pelvis, chest: an.upper, head: an.head };
  for (const S of ['L', 'R']) Object.assign(host, { [`up${S}`]: arm(S).up, [`fore${S}`]: arm(S).fore, [`palm${S}`]: arm(S).palm, [`thigh${S}`]: leg(S).hip, [`shin${S}`]: leg(S).knee, [`foot${S}`]: leg(S).ankle });
  const bones = M.bones.map((b) => {
    const o = new THREE.Bone();
    if (mir && !/thigh|shin|foot/.test(b)) o.scale.x = -1;
    host[b].add(o);
    return o;
  });
  const skin = new THREE.SkinnedMesh(M.geometry, M.mats[team ? 'blue' : 'red']);
  skin.frustumCulled = false;
  skin.castShadow = true;
  g.add(skin);
  g.updateMatrixWorld(true);
  skin.bind(new THREE.Skeleton(bones, M.bones.map((b) => M.rest[b])), new THREE.Matrix4());
  if (an.last) an.last = null; // nouvelle pose dès la prochaine image
  poseUpper(an);
}

/** Ma crosse : la même que celle des autres joueurs, portée par mon corps (pas collée à la caméra). */
/**
 * Animation d'un patineur d'après sa vitesse réelle. `motion` (facultatif) vient de la simulation :
 * { vx, vz, t, stun, puck, carry, load, strike }. `t` est l'horloge de la simulation : au ralenti, les
 * gestes ralentissent aussi. Renvoie l'intensité du dérapage (0..1), pour la neige des lames.
 */
function animateTo(mesh, x, z, motion = null) {
  const an = mesh.userData.anim;
  const now = performance.now();
  let skid = 0;
  if (an && an.last) {
    const real = Math.max(0.001, (now - an.last.t) / 1000);
    const dt = Math.min(0.05, motion && motion.t !== undefined ? Math.max(0, motion.t - (an.last.st ?? motion.t)) : real);
    const step = Math.max(1e-3, dt);
    const vx = motion ? motion.vx : (x - an.last.x) / real;
    const vz = motion ? motion.vz : (z - an.last.z) / real;
    gesture(an.pose, motion, dt);
    if (an.butterfly) {
      // Gardien en papillon : il descend à genoux, jambières à plat sur la glace, buste droit.
      const f = 1 - Math.exp(-dt * 16);
      for (const leg of an.legs) {
        const m = (r, a, b, c) => r.set(r.x + (a - r.x) * f, 0, r.z + (c - r.z) * f);
        m(leg.hip.rotation, -0.35, 0, leg.side * 0.35);
        m(leg.knee.rotation, 0.35, 0, leg.side * 1.05);
        m(leg.ankle.rotation, 0, 0, 0);
        leg.hip.position.y += ((an.hipY || LEG.hipY) - leg.hip.position.y) * f;
      }
      an.upper.position.y += ((an.hipY || LEG.hipY) + 0.03 - an.upper.position.y) * f;
      an.body.rotation.set(-0.05, 0, 0);
      an.body.position.x = 0;
      an.body.position.y += (-0.32 - an.body.position.y) * f;
      poseUpper(an, dt, motion);
    } else {
      const f = 1 - Math.exp(-dt * 9);
      const px = an.vx ?? vx;
      const pz = an.vz ?? vz;
      an.vx = px + (vx - px) * f;
      an.vz = pz + (vz - pz) * f;
      // Accélération ressentie, dans le repère du corps (avant / vers la gauche).
      const yaw = mesh.rotation.y;
      const ax = (an.vx - px) / step;
      const az = (an.vz - pz) / step;
      const g = 1 - Math.exp(-dt * 6);
      const lim = (v) => Math.max(-12, Math.min(12, v));
      an.along = (an.along || 0) + (lim(ax * Math.sin(yaw) + az * Math.cos(yaw)) - (an.along || 0)) * g;
      an.left = (an.left || 0) + (lim(ax * Math.cos(yaw) - az * Math.sin(yaw)) - (an.left || 0)) * g;
      const v = Math.hypot(an.vx, an.vz);
      const fore = Math.sin(yaw) * an.vx + Math.cos(yaw) * an.vz;
      const k = Math.min(1, v / 3.6);
      // Pousse-t-il, ou se laisse-t-il glisser ? Transition progressive entre les deux.
      const pushing = Math.max(0, Math.min(1, (an.along + 1.1) / 0.8));
      an.push = (an.push ?? 1) + (pushing - (an.push ?? 1)) * (1 - Math.exp(-dt * 4));
      const s = k * an.push;
      const lean = Math.max(-0.5, Math.min(0.5, an.left / 9.81));
      an.backw = (an.backw || 0) + ((fore < -0.4 ? 1 : 0) - (an.backw || 0)) * (1 - Math.exp(-dt * 6));
      // Cadence : départ en petites foulées rapides, puis longues foulées quand la vitesse est prise.
      an.phase += dt * (0.75 + 0.11 * v + 0.05 * Math.max(0, an.along)) * (0.15 + 0.85 * an.push) * (1 - 0.25 * (an.cross || 0)); // un croisé est plus ample, donc plus lent
      // Croisés : virage appuyé, en avant et en poussant. Un croisé commencé va au bout, même si le virage est bref.
      if (!an.cross) {
        an.inside = Math.sign(lean);
        an.until = Math.abs(lean) > 0.12 ? an.phase + 0.9 : 0;
      }
      const able = !an.goalie && an.backw < 0.1 && k > 0.6 && an.push > 0.5;
      const crossing = able && (an.phase < an.until ? lean * an.inside > -0.07 : an.cross > 0 && lean * an.inside > 0.07);
      an.cross = Math.max(0, Math.min(1, (an.cross || 0) + (crossing ? dt : -dt) * 2.5));
      const cross = an.cross * an.cross * (3 - 2 * an.cross) * s; // passage en douceur, sans à-coup
      const sway = Math.cos((an.phase - 0.12) * Math.PI * 2) * s * (1 - cross); // le poids passe d'une jambe à l'autre
      const drop = (an.goalie ? 0.13 : 0) + 0.035 * k + 0.02 * s + an.pose.knees + 0.14 * Math.abs(lean) + 0.05 * cross; // plus il penche, plus il plie les genoux
      const tip = an.goalie ? 0 : -lean; // le corps penche, les lames restent sur la glace
      for (let i = 0; i < 2; i++) {
        const leg = an.legs[i];
        const u = an.phase + i * 0.5;
        const amp = an.goalie ? 0 : s * (1 - 0.65 * an.backw);
        const px0 = leg.side * (an.goalie ? (an.keep ? 0.4 : 0.29) + (motion && motion.keeper ? 0.06 * motion.keeper.five + 0.1 * (leg.side > 0 ? motion.keeper.padWide : motion.keeper.stick) : 0) : 0.17 + 0.03 * k);
        const pz0 = an.goalie ? 0.02 : 0.03 + leg.side * 0.05 * (1 - k);
        const zf = loop(GAIT.z, u);
        const tz = zf + (0.06 + 0.1 * Math.sin(2 * Math.PI * u) - zf) * an.backw;
        leg.hip.position.set(leg.side * (an.hipX || 0.13) + 0.05 * sway, (an.hipY || LEG.hipY) - drop, -0.1);
        const C = leg.side === an.inside ? CROSS.in : CROSS.out;
        const mix = (a, b) => a + (b - a) * cross;
        const fx = mix(px0 + (leg.side * loop(GAIT.x, u) - px0) * amp, an.inside * loop(C.x, u));
        const fy = mix(Math.max(0, loop(GAIT.y, u)) * amp, Math.max(0, loop(C.y, u)));
        const fz = mix(pz0 + (tz - pz0) * amp, loop(C.z, u));
        poseLeg(leg, fx * Math.cos(tip) + fy * Math.sin(tip), fy * Math.cos(tip) - fx * Math.sin(tip), fz);
      }
      const stun = motion && motion.stun > 0 ? Math.min(1, motion.stun * 2) : 0;
      an.stun = (an.stun || 0) + (stun - (an.stun || 0)) * (1 - Math.exp(-dt * 12));
      an.body.rotation.x = Math.max(-0.14, Math.min(0.03, an.along * 0.018)) + 0.2 * an.stun;
      an.body.rotation.z = -lean + 0.16 * an.stun * Math.sin(now * 0.01);
      an.body.position.set(0, 0, 0);
      // Le buste accompagne la foulée : il passe au-dessus de la jambe d'appui et tourne un peu.
      an.upper.position.set((0.05 * sway) * an.side, (an.hipY || LEG.hipY) + 0.03 - drop, -0.1);
      const P = an.pose;
      const keep = [P.twist, P.side, P.bend];
      P.twist += 0.1 * sway * an.side;
      P.side += -0.06 * sway * an.side;
      P.bend += 0.1 * s + 0.05 * k;
      // sans palet, les bras balancent aussi avec la foulée
      const free = motion && (motion.carry || motion.strike) ? 0 : 1;
      const sw = P.swing;
      const sx = P.dx;
      P.swing += 0.16 * sway * free * an.side;
      P.dx += 0.05 * sway * free * an.side;
      poseUpper(an, dt, motion);
      [P.twist, P.side, P.bend] = keep;
      P.swing = sw;
      P.dx = sx;
      skid = Math.min(1, Math.max(0, Math.abs(an.left) - 5, -an.along - 4) / 4) * (v > 1 ? 1 : 0);
    }
  }
  if (an) {
    if (!an.last) poseUpper(an);
    an.last = { x, z, t: now, st: motion ? motion.t : undefined };
  }
  mesh.position.set(x, 0, z);
  return skid;
}

/** Neige soulevée par les lames (freinage, virage serré) : un petit réservoir de points, très léger. */
function makeSnow(scene) {
  const N = 220;
  const pos = new Float32Array(N * 3).fill(-50);
  const vel = new Float32Array(N * 3);
  const life = new Float32Array(N);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const pts = new THREE.Points(geo, new THREE.PointsMaterial({ color: 0xa9c8e6, size: 0.13, transparent: true, opacity: 0.95, depthWrite: false }));
  pts.frustumCulled = false;
  scene.add(pts);
  let next = 0;
  let last = performance.now();
  return {
    emit(x, z, vx, vz, amount) {
      const n = Math.ceil(amount * 4);
      for (let i = 0; i < n; i++) {
        const k = next;
        next = (next + 1) % N;
        pos[k * 3] = x + (Math.random() - 0.5) * 0.4;
        pos[k * 3 + 1] = 0.03;
        pos[k * 3 + 2] = z + (Math.random() - 0.5) * 0.4;
        vel[k * 3] = vx * 0.55 + (Math.random() - 0.5) * 3.2;
        vel[k * 3 + 1] = 0.8 + Math.random() * 1.8;
        vel[k * 3 + 2] = vz * 0.55 + (Math.random() - 0.5) * 3.2;
        life[k] = 0.5;
      }
    },
    update() {
      const now = performance.now();
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      let any = false;
      for (let k = 0; k < N; k++) {
        if (life[k] <= 0) continue;
        any = true;
        life[k] -= dt;
        vel[k * 3 + 1] -= 9.81 * dt;
        for (let c = 0; c < 3; c++) pos[k * 3 + c] += vel[k * 3 + c] * dt;
        if (life[k] <= 0 || pos[k * 3 + 1] < 0) {
          life[k] = 0;
          pos[k * 3 + 1] = -50;
        }
      }
      if (any) geo.attributes.position.needsUpdate = true;
    },
  };
}

function buildMyStick(hand) {
  const grp = new THREE.Group();
  const stick = makeStick({ hand, mine: true });
  // En vue joueur, le bout du manche est dans ta main : on masque le pommeau, qui serait collé à l'écran.
  stick.userData.knob.visible = false;
  const puck = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.03, 20), std(0x111111));
  puck.position.set(STICK_PUCK.x * (hand === 'L' ? -1 : 1), 0.015, STICK_PUCK.z);
  grp.add(stick, puck);
  grp.userData = { stick, puck, pose: newPose(), t: null };
  return grp;
}

export function createWorld(canvas) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.12;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x182840);
  scene.fog = new THREE.Fog(0x182840, 55, 150);
  scene.add(new THREE.HemisphereLight(0xeaf2ff, 0xb9c6d6, 1.75));
  // Projecteurs du plafond : une lumière franche qui porte les ombres des joueurs sur la glace.
  const sun = new THREE.DirectionalLight(0xfffaf0, 1.9);
  sun.position.set(5, 22, -7);
  sun.castShadow = true;
  sun.shadow.mapSize.set(1536, 768);
  Object.assign(sun.shadow.camera, { left: -32, right: 32, top: 15, bottom: -15, near: 5, far: 45 });
  sun.shadow.camera.up.set(1, 0, 0); // la patinoire est longue : l'ombre utilise toute la carte
  sun.shadow.radius = 3;
  scene.add(sun);

  buildRink(scene);
  const netHit = buildNet(scene, 26, 1);
  buildNet(scene, -26, -1);

  const camera = new THREE.PerspectiveCamera(60, 1, 0.12, 250); // plan proche à 12 cm : meilleure précision de profondeur
  scene.add(camera);
  let myStick = buildMyStick('R');
  scene.add(myStick);

  const puck = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.03, 20), std(0x111111, { roughness: 0.4 }));
  puck.position.set(0, 0.02, 0);
  scene.add(puck);
  // Ombre du palet : on voit bien quand il vole (tir haut, passe levée).
  const puckShadow = new THREE.Mesh(
    new THREE.CircleGeometry(0.08, 16),
    new THREE.MeshBasicMaterial({ color: 0x0b2545, transparent: true, opacity: 0.3, depthWrite: false, ...decal(8) }),
  );
  puckShadow.rotation.x = -Math.PI / 2;
  scene.add(puckShadow);

  const snow = makeSnow(scene);
  const actors = new THREE.Group();
  scene.add(actors);
  let pickables = [netHit];
  let hfov = 78 * DEG;
  let side = 1; // 1 = palette à droite, -1 = à gauche
  let myStickWanted = false;
  let lookDrop = 0.9; // regard légèrement vers la glace (plus en portrait)
  const raycaster = new THREE.Raycaster();

  // Vue à la 3e personne (option) : caméra derrière et au-dessus du joueur, qui est visible.
  let third = false;
  let high = false; // « vue de haut » : caméra en hauteur, en plongée sur la glace
  let plainLens = false; // objectif : false (jeu), 'drill' (exercices) ou true (centré, voir setPlainLens)
  let baseFov3 = 60;
  const chase = { yaw: null, speed: 0, t: performance.now(), bob: 0, near: 0, shot: null, look: new THREE.Vector3(), v: new THREE.Vector3() };
  let meMesh = null;
  let meHand = 'R';
  const meGroup = new THREE.Group();
  scene.add(meGroup);
  function buildMe() {
    meGroup.clear();
    meMesh = makePlayer({ team: true, num: null, hand: meHand });
    // Repère au-dessus de la tête pour se retrouver facilement
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.42, 0.55, 32), new THREE.MeshBasicMaterial({ color: 0xffd23f, transparent: true, opacity: 0.9, depthWrite: false }));
    ring.rotation.x = -Math.PI / 2;
    ring.position.y = 0.01;
    meMesh.add(ring);
    meGroup.add(meMesh);
    meGroup.visible = false;
  }
  buildMe();

  // Fluidité d'abord. En automatique, si l'appareil n'atteint pas ~52 images/s pendant 1 s, on allège :
  // ombres, puis finesse de l'image. Si un palier ne change rien (téléphone bridé à 30 images/s en mode
  // économie d'énergie), on arrête de dégrader l'image pour rien.
  const quality = { mode: 'auto', scale: 1, level: 0, slow: 0, last: 0, ms: 16, before: 0, frozen: false };
  const LEVELS_Q = [{ scale: 1, shadow: true }, { scale: 1, shadow: false }, { scale: 0.78, shadow: false }, { scale: 0.6, shadow: false }];
  function applyQuality(level) {
    quality.level = level;
    quality.scale = LEVELS_Q[level].scale;
    sun.castShadow = LEVELS_Q[level].shadow;
    quality.slow = 0;
    resize();
  }
  function watchSpeed() {
    const now = performance.now();
    const ms = now - quality.last;
    quality.last = now;
    if (ms > 250 || ms <= 0) return; // onglet en pause
    quality.ms += (ms - quality.ms) * 0.04;
    if (quality.mode !== 'auto' || quality.frozen) return;
    quality.slow = Math.max(0, quality.slow + (ms > 19.2 ? ms : -1.5 * ms));
    if (quality.slow < 1000) return;
    if (quality.before && quality.level >= 2 && quality.ms > quality.before * 0.94) {
      quality.frozen = true;
      applyQuality(1);
      return;
    }
    quality.before = quality.ms;
    if (quality.level < LEVELS_Q.length - 1) applyQuality(quality.level + 1);
    else quality.frozen = true;
  }

  function resize() {
    const w = window.innerWidth;
    const h = window.innerHeight;
    // Grands écrans (tablettes) : on limite le nombre de pixels dessinés pour rester fluide.
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const ratio = Math.min(dpr, Math.max(1, Math.sqrt(1.5e6 / (w * h))));
    renderer.setPixelRatio(Math.max(0.8, ratio * quality.scale));
    renderer.setSize(w, h, false);
    const aspect = w / h;
    const portrait = aspect < 1;
    camera.clearViewOffset();
    if (third) {
      // 3e personne : champ classique (95° en paysage, 54° en portrait) ; vue de haut un peu plus large.
      const t3 = (high ? (portrait ? 78 : 100) : portrait ? 54 : 95) * DEG;
      let v3 = 2 * Math.atan(Math.tan(t3 / 2) / aspect);
      v3 = Math.min(118 * DEG, Math.max(40 * DEG, v3));
      baseFov3 = v3 / DEG;
      camera.fov = v3 / DEG;
      camera.aspect = aspect;
      camera.updateProjectionMatrix();
      hfov = 2 * Math.atan(Math.tan(v3 / 2) * aspect);
      return;
    }
    if (portrait && plainLens !== true) {
      // 1re personne en PORTRAIT : l'écran est haut et étroit. Tout ce qui compte (joueurs, buts) est
      // autour de l'horizon. Plutôt qu'une vue « fish-eye » très haute où tout est minuscule :
      //   - un champ de 85° en largeur (joueurs ~1,5 fois plus grands qu'avant) ;
      //   - un objectif « décentré » : le regard reste horizontal (pas de déformation), mais
      //     l'horizon est remonté au quart supérieur de l'écran ; le bas montre ta crosse et le palet.
      // (Exercices courts : la consigne occupe le haut de l'écran → horizon plus bas, champ plus large.)
      const drill = plainLens === 'drill';
      const hf = (drill ? 95 : 85) * DEG;
      const th = (2 * Math.tan(hf / 2)) / aspect; // hauteur visible (en tangentes)
      const top = th * (drill ? 0.4 : 0.27);
      const half = th - top; // cadre virtuel symétrique autour de l'axe
      const fullH = (h * 2 * half) / th;
      camera.fov = (2 * Math.atan(half)) / DEG;
      camera.aspect = w / fullH;
      camera.setViewOffset(w, fullH, 0, ((half - top) / (2 * half)) * fullH, w, h);
      camera.updateProjectionMatrix();
      hfov = hf;
      lookDrop = Math.tan(3 * DEG) * 10;
      return;
    }
    // Paysage : vue large, type « fish-eye » (130° en largeur) pour voir le jeu autour de soi.
    const target = (portrait ? 110 : 130) * DEG;
    let v = 2 * Math.atan(Math.tan(target / 2) / aspect);
    v = Math.min((portrait ? 150 : 115) * DEG, Math.max(40 * DEG, v));
    camera.fov = v / DEG;
    camera.aspect = aspect;
    camera.updateProjectionMatrix();
    hfov = 2 * Math.atan(Math.tan(v / 2) * aspect);
    // Regard incliné juste assez pour garder la palette et le palet dans le bas de l'écran,
    // quel que soit le format (téléphone allongé ou tablette).
    const pitch = Math.min(35 * DEG, Math.max(18 * DEG, 63 * DEG - v / 2));
    lookDrop = Math.tan(pitch) * 10;
  }

  resize();

  return {
    camera,
    scene,
    puck,
    resize,
    getHfov: () => hfov,
    /** Statistiques de rendu (objets dessinés, triangles) : pour vérifier la fluidité. */
    renderInfo: () => ({ calls: renderer.info.render.calls, triangles: renderer.info.render.triangles }),
    /** Qualité d'image : 'auto', 'fluide' (la plus légère) ou 'belle'. */
    setQuality(mode) {
      quality.mode = mode;
      quality.frozen = false;
      quality.before = 0;
      applyQuality(mode === 'fluide' ? 3 : 0);
    },
    /** Images par seconde mesurées. */
    fps: () => Math.round(1000 / quality.ms),
    /** Active ou non la vue à la 3e personne. */
    setThirdPerson(on, isHigh = false) {
      third = !!on;
      high = !!on && !!isHigh;
      resize();
    },
    /**
     * Objectif : false = jeu ; 'drill' = exercices courts en vue joueur (horizon sous la consigne) ;
     * true = objectif centré, sans décentrement (exercices qui cadrent eux-mêmes la caméra).
     */
    setPlainLens(mode) {
      plainLens = mode === true || mode === 'drill' ? mode : false;
      resize();
    },
    isThirdPerson: () => third,
    /** Montre ou cache ton joueur (vue 3e personne). */
    showMe(on) {
      meGroup.visible = !!on && third;
      myStick.visible = !third && myStickWanted;
    },
    /** Neige des patins, pour la vue à la 1re personne. */
    snow: (x, z, vx, vz, amount) => snow.emit(x, z, vx, vz, amount),
    /** Caméra 3e personne : derrière et au-dessus du joueur, dans la direction du regard. */
    setChase(x, z, bodyYaw, viewYaw, speed = 0, motion = null, shot = null) {
      if (meMesh) {
        meMesh.rotation.y = bodyYaw;
        animateTo(meMesh, x, z, motion);
      }
      // Un peu en hauteur derrière la tête ; on vise devant le joueur pour le voir en bas de l'écran
      // avec sa crosse et le palet, et le jeu devant lui.
      const now = performance.now();
      const dt = Math.min(0.05, (now - chase.t) / 1000);
      chase.t = now;
      // La caméra suit le regard avec un léger retard (on sent les virages)…
      if (chase.yaw == null) chase.yaw = viewYaw;
      const dy = Math.atan2(Math.sin(viewYaw - chase.yaw), Math.cos(viewYaw - chase.yaw));
      chase.yaw += dy * Math.min(1, dt * 6);
      // … et recule, s'abaisse et s'élargit avec la vitesse (on sent la vitesse).
      chase.speed += (Math.abs(speed) - chase.speed) * Math.min(1, dt * 3);
      const k = Math.min(1, chase.speed / 4.8);
      chase.bob += dt * (6 + chase.speed * 2);
      const bob = 0; // pas de balancement : l'image reste parfaitement stable
      const yaw = chase.yaw;
      const portrait = camera.aspect < 1;
      // Vue de haut : en plongée, on voit les joueurs tout autour (même un peu derrière soi).
      // 3e personne : juste derrière le joueur, à hauteur d'homme (mêmes distances que la version Unity).
      let back;
      let height;
      let ahead;
      if (high) {
        back = (portrait ? 4.2 : 5.6) + 0.8 * k;
        height = (portrait ? 8.4 : 8) + 0.6 * k + bob;
        ahead = portrait ? 3.5 : 8;
      } else if (portrait) {
        back = 4.4 + 0.7 * k;
        height = 2.6 + bob;
        ahead = 5;
      } else {
        back = 4.2 + 0.7 * k;
        height = 2.2 + bob;
        ahead = 5;
      }
      camera.up.set(0, 1, 0);
      camera.position.set(x - Math.sin(yaw) * back, height, z - Math.cos(yaw) * back);
      const look = chase.look.set(x + Math.sin(yaw) * ahead, high ? 0 : 0.6, z + Math.cos(yaw) * ahead);
      let fov = baseFov3 * (1 + 0.14 * k);
      // Tir : la caméra file du côté visé, pour voir le palet passer le gardien et finir dans le filet ; puis elle revient.
      if (shot) chase.shot = shot;
      chase.near += ((shot ? shot.near : 0) - chase.near) * (1 - Math.exp(-dt * 8));
      if (chase.near > 0.001) {
        const { side: s, legs } = chase.shot;
        const at = legs ? [s * 1.9, 2.1, 23.8] : [s * 1.6, 1.7, 23.4];
        const to = legs ? [0, 0.4, 25.4] : [s * 0.5, 0.55, 25.9];
        const half = (portrait ? 1 : 2.2) / Math.hypot(at[0] - to[0], at[1] - to[1], at[2] - to[2]); // demi-largeur vue, en tangente
        camera.position.lerp(chase.v.set(...at), chase.near);
        look.lerp(chase.v.set(...to), chase.near);
        fov += (Math.min(62, (2 * Math.atan(half / camera.aspect)) / DEG) - fov) * chase.near;
      }
      camera.lookAt(look);
      if (Math.abs(camera.fov - fov) > 0.05) {
        camera.fov = fov;
        camera.updateProjectionMatrix();
      }
    },
    setHand(hand) {
      meHand = hand;
      buildMe();
      side = hand === 'L' ? -1 : 1;
      const vis = myStick.visible;
      const holding = myStick.userData.puck.visible;
      scene.remove(myStick);
      myStick = buildMyStick(hand);
      myStick.visible = vis;
      myStick.userData.puck.visible = holding;
      scene.add(myStick);
    },
    /** Place ma crosse avec mon corps (position et orientation du corps, pas de la tête). */
    /** Ma crosse à la 1re personne : mêmes gestes que celle des autres joueurs. */
    setBody(x, z, yaw, motion = null) {
      const u = myStick.userData;
      const t = motion ? motion.t : performance.now() / 1000;
      const dt = Math.min(0.05, Math.max(0, t - (u.t ?? t)));
      u.t = t;
      gesture(u.pose, motion, dt);
      applyStick(u.stick.userData.pivot, u.pose);
      myStick.position.set(x, 0, z);
      myStick.rotation.y = yaw;
    },
    setStickVisible(v) {
      myStickWanted = v;
      myStick.visible = v && !(third && meGroup.visible);
    },
    /** Palet sur ma crosse (vue joueur) ou palet libre sur la glace. */
    setHolding(h) {
      myStick.userData.puck.visible = h;
      puck.visible = !h;
    },
    setView(x, z, yaw, eye = EYE) {
      camera.position.set(x, eye, z);
      camera.lookAt(x + Math.sin(yaw) * 10, eye - lookDrop, z + Math.cos(yaw) * 10);
    },
    clearActors() {
      while (actors.children.length) actors.remove(actors.children[0]);
      pickables = [netHit];
    },
    /** Cible au sol (disque avec une lettre), touchable : pick = { type: 'spot', id }. */
    addMarker(x, z, label, color = '#ffd23f', textRot = 0) {
      const c = document.createElement('canvas');
      c.width = c.height = 128;
      const g = c.getContext('2d');
      g.fillStyle = color;
      g.globalAlpha = 0.85;
      g.beginPath();
      g.arc(64, 64, 58, 0, Math.PI * 2);
      g.fill();
      g.globalAlpha = 1;
      g.lineWidth = 8;
      g.strokeStyle = '#fff';
      g.stroke();
      g.fillStyle = '#0b2545';
      g.font = 'bold 72px system-ui, sans-serif';
      g.textAlign = 'center';
      g.textBaseline = 'middle';
      g.fillText(label, 64, 68);
      const tex = new THREE.CanvasTexture(c);
      tex.colorSpace = THREE.SRGBColorSpace;
      const m = new THREE.Mesh(new THREE.CircleGeometry(1.25, 32), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false }));
      m.rotation.set(-Math.PI / 2, 0, textRot); // lettre lisible depuis la caméra
      m.position.set(x, 0.02, z);
      m.userData.pick = { type: 'spot', id: label };
      actors.add(m);
      pickables.push(m);
      return m;
    },
    /** Ajoute un joueur ; renvoie un objet avec setPos(x, z). */
    addActor({ team, num, goalie, pickable, hand, me }) {
      const mesh = makePlayer({ team, num: me ? 'TOI' : num, goalie, hand, me });
      if (me) {
        const ring = new THREE.Mesh(new THREE.RingGeometry(0.45, 0.62, 32), new THREE.MeshBasicMaterial({ color: 0xffd23f, depthWrite: false }));
        ring.rotation.x = -Math.PI / 2;
        ring.position.y = 0.012;
        mesh.add(ring);
      }
      mesh.rotation.y = team ? 0 : Math.PI;
      actors.add(mesh);
      if (pickable) {
        const hit = new THREE.Mesh(new THREE.CylinderGeometry(1.0, 1.0, 2.6, 10), new THREE.MeshBasicMaterial({ visible: false }));
        hit.position.y = 1.3;
        hit.userData.pick = { type: 'pass', num };
        mesh.add(hit);
        pickables.push(hit);
      }
      let ring = null;
      return {
        mesh,
        /** Anneau vert au sol : « je suis libre, passe-la moi ! » */
        setFree(on, t) {
          if (!on && !ring) return;
          if (!ring) {
            ring = new THREE.Mesh(new THREE.RingGeometry(0.62, 0.82, 32), new THREE.MeshBasicMaterial({ color: 0x2fd37a, transparent: true, opacity: 0.85, depthWrite: false }));
            ring.rotation.x = -Math.PI / 2;
            ring.position.y = 0.014;
            mesh.add(ring);
          }
          ring.visible = on;
          if (on) ring.scale.setScalar(1 + 0.1 * Math.sin(t * 7));
        },
        setPos(x, z, motion = null) {
          const skid = animateTo(mesh, x, z, motion);
          if (skid > 0.05 && motion) snow.emit(x, z, motion.vx, motion.vz, skid);
        },
        face(x, z) {
          mesh.rotation.y = Math.atan2(x - mesh.position.x, z - mesh.position.z);
        },
        /** Gardien : posture papillon (à genoux, jambières au sol) ou debout. */
        setButterfly(on) {
          const an = mesh.userData.anim;
          if (an) an.butterfly = !!on;
        },
      };
    },
    pick(ndcX, ndcY) {
      raycaster.setFromCamera(new THREE.Vector2(ndcX, ndcY), camera);
      const hit = raycaster.intersectObjects(pickables, false)[0];
      return hit ? hit.object.userData.pick : null;
    },
    render() {
      watchSpeed();
      snow.update();
      // Le palet bascule un peu quand il vole.
      puck.rotation.z = puck.position.y > 0.05 ? Math.sin(performance.now() * 0.02) * 0.35 : 0;
      puckShadow.visible = puck.visible;
      puckShadow.position.set(puck.position.x, 0.004, puck.position.z);
      const k = 1 + puck.position.y * 1.5;
      puckShadow.scale.set(k, k, 1);
      puckShadow.material.opacity = 0.3 / k;
      renderer.render(scene, camera);
    },
  };
}
