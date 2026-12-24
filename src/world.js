// Monde 3D : patinoire, buts, joueurs, palet, et caméra à hauteur des yeux.
import * as THREE from '../vendor/three.module.min.js';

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

function buildRink(scene) {
  const outline = rinkOutline(12);
  const shape = new THREE.Shape(outline.map((p) => new THREE.Vector2(p.x, -p.z)));
  // Glace légèrement translucide : on devine dessous le reflet des bandes, des buts et des joueurs.
  const ice = new THREE.Mesh(new THREE.ShapeGeometry(shape), std(0xffffff, { roughness: 0.3, map: iceTexture(), transparent: true, opacity: 0.84 }));
  ice.rotation.x = -Math.PI / 2;
  ice.receiveShadow = true;
  ice.renderOrder = -5;
  scene.add(ice);
  // Le béton blanc sous la glace, qui la rend lumineuse.
  const under = new THREE.Mesh(new THREE.PlaneGeometry(W + 8, L + 8), new THREE.MeshBasicMaterial({ color: 0xf4f9ff, toneMapped: false }));
  under.rotation.x = -Math.PI / 2;
  under.position.y = -3.2;
  scene.add(under);
  addIceGlow(scene);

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
  // Reflet des bandes sous la glace
  const mirror = new THREE.Group();
  mirror.add(new THREE.Mesh(boards.children[0].geometry, vcMat()));
  mirror.scale.y = -1;
  mirror.position.y = -0.01;
  scene.add(mirror);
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

/** Halos des projecteurs sur la glace : ils donnent le brillant d'une glace fraîchement lissée. */
function addIceGlow(scene) {
  const c = document.createElement('canvas');
  c.width = 256;
  c.height = 512;
  const g = c.getContext('2d');
  for (const x of [52, 128, 204]) {
    for (let y = 40; y < 512; y += 72) {
      const r = g.createRadialGradient(0, 0, 0, 0, 0, 30);
      r.addColorStop(0, 'rgba(255,255,255,0.75)');
      r.addColorStop(1, 'rgba(255,255,255,0)');
      g.save();
      g.translate(x, y);
      g.scale(0.55, 1.15);
      g.fillStyle = r;
      g.fillRect(-30, -30, 60, 60);
      g.restore();
    }
  }
  const tex = new THREE.CanvasTexture(c);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(W - 3, L - 4), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, opacity: 0.55, ...decal(3) }));
  m.rotation.x = -Math.PI / 2;
  m.position.y = 0.003;
  m.renderOrder = -4;
  scene.add(m);
}

/** Panneau lumineux (écran central, bandeaux) : du texte sur fond sombre, qui éclaire tout seul. */
function screenMat(w, h, draw) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const g = c.getContext('2d');
  g.fillStyle = '#071225';
  g.fillRect(0, 0, w, h);
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  draw(g, w, h);
  const tex = new THREE.CanvasTexture(c);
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

  // Sièges, bustes et têtes (instances)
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
    g.fillStyle = '#ffd23f';
    g.font = '900 54px system-ui, sans-serif';
    g.fillText('TÊTE HAUTE !', w / 2, 52);
    g.fillStyle = '#ffffff';
    g.font = '900 120px system-ui, sans-serif';
    g.fillText('0', 96, 188);
    g.fillText('0', w - 96, 188);
    g.fillStyle = '#ff5a4d';
    g.font = '900 72px ui-monospace, monospace';
    g.fillText('20:00', w / 2, 180);
    g.fillStyle = '#9db7e6';
    g.font = '700 30px system-ui, sans-serif';
    g.fillText('BLEUS', 96, 268);
    g.fillText('ROUGES', w - 96, 268);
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
  const banner = screenMat(128, 200, (g, w, h) => {
    g.fillStyle = '#1b4fc4';
    g.fillRect(0, 0, w, h);
    g.fillStyle = '#ffd23f';
    g.fillRect(0, h - 26, w, 12);
    g.fillStyle = '#ffffff';
    g.font = '900 26px system-ui, sans-serif';
    g.fillText('TÊTE', w / 2, 74);
    g.fillText('HAUTE', w / 2, 106);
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

/**
 * Logo du club intégré comme dans une vraie patinoire :
 *  - peint sous la glace au centre (légèrement fondu, sous les lignes) ;
 *  - sur des panneaux aux couleurs du club, collés aux bandes (côtés et derrière les buts).
 */
function addLogos(scene) {
  const img = new Image();
  img.src = new URL('../assets/logo-club-detoure.png', import.meta.url).href;

  // --- Logo sous la glace, au centre
  const iceTex = new THREE.Texture(img);
  iceTex.colorSpace = THREE.SRGBColorSpace;
  const iceLogo = new THREE.Mesh(
    new THREE.PlaneGeometry(4.6, 4.6),
    new THREE.MeshBasicMaterial({ map: iceTex, transparent: true, opacity: 0.55, depthWrite: false, ...decal(2) }),
  );
  iceLogo.rotation.x = -Math.PI / 2;
  iceLogo.position.y = 0.002; // sous les lignes (0,004)
  scene.add(iceLogo);

  // --- Panneaux sur les bandes : bandeau bleu nuit, liseré flamme, logos répétés
  const panelTex = (len) => {
    const c = document.createElement('canvas');
    const H = 128;
    c.width = Math.round(H * (len / 0.7));
    c.height = H;
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 4;
    const paint = () => {
      const g = c.getContext('2d');
      const grad = g.createLinearGradient(0, 0, 0, H);
      grad.addColorStop(0, '#0b2545');
      grad.addColorStop(1, '#13315c');
      g.fillStyle = grad;
      g.fillRect(0, 0, c.width, H);
      const fire = g.createLinearGradient(0, 0, c.width, 0);
      fire.addColorStop(0, '#ffd23f');
      fire.addColorStop(0.5, '#f07a00');
      fire.addColorStop(1, '#e5484d');
      g.fillStyle = fire;
      g.fillRect(0, H - 14, c.width, 8);
      g.fillStyle = 'rgba(255,255,255,0.15)';
      g.fillRect(0, 6, c.width, 3);
      if (img.complete && img.naturalWidth) {
        const sz = H * 0.92;
        const step = sz * 2.6;
        for (let x = (c.width % step) / 2 + (step - sz) / 2; x + sz <= c.width + 1; x += step) g.drawImage(img, x, (H - sz) / 2 - 4, sz, sz);
      }
      t.needsUpdate = true;
    };
    paint();
    img.addEventListener('load', paint);
    return t;
  };
  img.addEventListener('load', () => {
    iceTex.needsUpdate = true;
  });

  const H = 0.7;
  const place = (len, x, z, rotY) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(len, H), new THREE.MeshStandardMaterial({ map: panelTex(len), roughness: 0.55 }));
    m.position.set(x, 0.21 + H / 2 + 0.03, z);
    m.rotation.y = rotY;
    scene.add(m);
  };
  // Côtés : deux panneaux par côté, dans les zones droites de la bande (|z| < 21,5 m)
  for (const [z0, z1] of [
    [-19, -9],
    [9, 19],
  ]) {
    const len = z1 - z0;
    const zc = (z0 + z1) / 2;
    place(len, -W / 2 + 0.006, zc, Math.PI / 2);
    place(len, W / 2 - 0.006, zc, -Math.PI / 2);
  }
  // Derrière les buts (partie droite du fond, |x| < 4,5 m)
  place(8.4, 0, -L / 2 + 0.006, 0);
  place(8.4, 0, L / 2 - 0.006, Math.PI);
}

/** But. `dir` = +1 pour le but adverse (z = +26), ouvert vers -z. Renvoie la zone cliquable. */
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
const STICK = { L: 0.28, H: 0.065, T: 0.012, hook: 0.012, shaftW: 0.029, shaftD: 0.021, lie: 0.75 };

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

// Position de la crosse dans le repère du joueur (+z devant lui, -x à sa droite), pour un DROITIER :
// main du haut (gauche) devant la hanche gauche ; le manche descend en travers du corps (environ 50°
// avec la glace) ; la palette prolonge le manche, posée à plat devant le patin droit, pointe vers
// l'extérieur et vers l'avant ; le coup droit (creux) regarde vers l'avant-gauche.
// Un gaucher est le miroir exact.
const STICK_HANDS = new THREE.Vector3(0.3, 0.98, 0.3);
const STICK_U = new THREE.Vector2(-0.75, 0.66).normalize(); // direction talon → pointe, vue de dessus
export const STICK_HEEL = new THREE.Vector3(STICK_HANDS.x + STICK_U.x * STICK.lie, 0, STICK_HANDS.z + STICK_U.y * STICK.lie);
const STICK_N = new THREE.Vector2(-STICK_U.y, STICK_U.x).negate(); // normale côté coup droit (avant-gauche)
/** Où se trouve le palet porté (centre), dans le repère du joueur droitier. */
export const STICK_PUCK = new THREE.Vector3(
  STICK_HEEL.x + STICK_U.x * 0.14 + STICK_N.x * 0.065,
  0,
  STICK_HEEL.z + STICK_U.y * 0.14 + STICK_N.y * 0.065,
);

function makeStick({ hand = 'R', goalie = false } = {}) {
  const L = goalie ? 0.38 : STICK.L;
  const H = goalie ? 0.09 : STICK.H;
  const mat = std(goalie ? 0x8b5a2b : 0x1f2430, { roughness: 0.5 });
  const tapeMat = std(0xf2f2f2, { roughness: 0.95 });
  const g = new THREE.Group();
  g.name = 'stick';
  const blade = new THREE.Group();
  blade.add(new THREE.Mesh(bladeGeometry(L, H, STICK.T, STICK.hook), mat));
  blade.add(new THREE.Mesh(tapeGeometry(L, H, STICK.T, STICK.hook), tapeMat));
  blade.position.copy(STICK_HEEL);
  alongX(blade, STICK_U.x, STICK_U.y);
  g.add(blade);
  // Le manche part du haut du talon (hosel) et monte jusqu'aux mains, dans le plan de la palette.
  const hosel = new THREE.Vector3(STICK_HEEL.x - STICK_U.x * 0.008, H * 1.55, STICK_HEEL.z - STICK_U.y * 0.008);
  const dir = new THREE.Vector3().subVectors(STICK_HANDS, hosel).normalize();
  const butt = STICK_HANDS.clone().addScaledVector(dir, 0.12);
  g.add(shaftBetween(hosel, butt, mat, STICK.shaftW, STICK.shaftD));
  // Ruban au bout du manche (le « pommeau »)
  const knob = shaftBetween(butt.clone().addScaledVector(dir, -0.08), butt.clone().addScaledVector(dir, 0.01), tapeMat, STICK.shaftW + 0.006, STICK.shaftD + 0.006);
  g.add(knob);
  if (hand === 'L') g.scale.x = -1;
  return g;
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
const vcMat = () => VC || (VC = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.62, metalness: 0 }));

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
  const dx = x - leg.hip.position.x;
  const down = leg.hip.position.y - (y + LEG.foot);
  const roll = Math.atan2(dx, down);
  const L = Math.hypot(dx, down);
  const dz = z - leg.hip.position.z;
  const D = Math.max(0.2, Math.min(LEG.thigh + LEG.shin - 0.005, Math.hypot(L, dz)));
  const line = Math.atan2(dz, L);
  const a = Math.acos((LEG.thigh ** 2 + D * D - LEG.shin ** 2) / (2 * LEG.thigh * D));
  const b = Math.acos((LEG.shin ** 2 + D * D - LEG.thigh ** 2) / (2 * LEG.shin * D));
  const thigh = line + a;
  const shin = line - b;
  leg.hip.rotation.set(-thigh, 0, roll);
  leg.knee.rotation.set(thigh - shin, 0, 0);
  leg.ankle.rotation.set(shin, 0, 0);
}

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

  // --- Jambes : hanche → genou → cheville. Position fléchie du patineur, genoux au-dessus des orteils.
  const legs = [];
  for (const sx of [-0.13, 0.13]) {
    const hip = new THREE.Group();
    hip.position.set(sx, LEG.hipY, -0.1);
    hip.rotation.order = 'ZXY';
    // cuisse : la culotte rembourrée, jusqu'au genou
    at(hip, cyl(0.15, 0.125, 0.33, trim), 0, -0.13, 0);
    at(hip, ball(0.15, trim), 0, 0.01, 0);
    at(hip, new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.28, 0.08), white), sx > 0 ? 0.135 : -0.135, -0.13, 0);
    const knee = new THREE.Group();
    knee.position.y = -LEG.thigh;
    hip.add(knee);
    // genou, jambière et bas rayé
    at(knee, ball(0.095, goalie ? white : jersey), 0, 0.01, 0.015);
    const sock = at(knee, cyl(0.095, 0.07, 0.34, goalie ? white : jersey), 0, -0.18, 0);
    sock.scale.z = 1.15;
    if (!goalie) {
      for (const [y, m, h] of [[-0.13, white, 0.06], [-0.19, trim, 0.05]]) {
        const st = at(knee, cyl(0.094, 0.088, h, m), 0, y, 0);
        st.scale.z = 1.15;
      }
    } else {
      const pad = at(knee, new THREE.Mesh(new THREE.CapsuleGeometry(0.15, 0.52, 4, 10), white), 0, -0.1, 0.1);
      pad.scale.set(1, 1, 0.55);
      for (const y of [0.06, -0.24]) at(knee, new THREE.Mesh(new THREE.BoxGeometry(0.27, 0.045, 0.06), jersey), 0, y, 0.165);
    }
    const ankle = new THREE.Group();
    ankle.position.y = -LEG.shin;
    knee.add(ankle);
    // patin : tige, chaussure, coque, porte-lame et lame
    at(ankle, cyl(0.07, 0.065, 0.15, dark), 0, 0.03, -0.02);
    const boot = at(ankle, new THREE.Mesh(new THREE.CapsuleGeometry(0.052, 0.17, 4, 8), dark), 0, -0.035, 0.05);
    boot.rotation.x = Math.PI / 2;
    at(ankle, ball(0.055, steel), 0, -0.035, 0.145).scale.set(1, 0.8, 0.8);
    at(ankle, new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.035, 0.25), white), 0, -0.08, 0.045);
    at(ankle, new THREE.Mesh(new THREE.BoxGeometry(0.01, 0.022, 0.3), steel), 0, -0.1, 0.045);
    body.add(hip);
    const leg = { hip, knee, ankle, side: Math.sign(sx) };
    poseLeg(leg, sx * 1.35, 0, 0.02);
    legs.push(leg);
  }

  // --- Haut du corps : buste penché en avant, tête relevée (le regard vers le jeu).
  const tilt = goalie ? 0.4 : 0.55;
  const upper = new THREE.Group();
  upper.position.set(0, LEG.hipY + 0.03, -0.1);
  upper.rotation.x = tilt;
  body.add(upper);
  const pelvis = at(upper, ball(0.2, trim, 14, 10), 0, 0, 0);
  pelvis.scale.set(1.25, 0.8, 1);
  const torso = at(upper, new THREE.Mesh(new THREE.CapsuleGeometry(0.2, 0.26, 5, 16), jersey), 0, 0.3, 0);
  torso.scale.set(1.25, 1, goalie ? 1.15 : 0.95);
  const chest = at(upper, ball(0.23, jersey, 16, 10), 0, 0.42, 0.01);
  chest.scale.set(1.35, 0.8, goalie ? 1.1 : 0.92);
  // bas du maillot : il flotte un peu, avec ses bandes
  for (const [y, r, h, m] of [[0.1, 0.225, 0.13, jersey], [0.075, 0.232, 0.05, white], [0.03, 0.236, 0.03, trim]]) {
    const ring = at(upper, cyl(r, r + 0.012, h, m, 18), 0, y, 0);
    ring.scale.set(1.16, 1, 0.95);
  }
  for (const sx of [-1, 1]) at(upper, ball(0.125, jersey, 12, 9), 0.275 * sx, 0.5, 0).scale.set(1.15, 0.9, 1.05);

  // --- Tête : casque et grille, ou masque de gardien
  const headG = new THREE.Group();
  headG.position.set(0, 0.62, 0.02);
  headG.rotation.x = -tilt + 0.08;
  upper.add(headG);
  at(headG, cyl(0.065, 0.08, 0.12, trim), 0, 0, 0);
  at(headG, ball(0.108, skin, 14, 10), 0, 0.13, 0.015).scale.y = 1.12;
  if (goalie) {
    at(headG, ball(0.145, white, 16, 12), 0, 0.14, 0.01).scale.set(0.95, 1.12, 1.08);
    const grid = new THREE.Mesh(new THREE.SphereGeometry(0.15, 9, 7, Math.PI / 2 - 0.8, 1.6, 0.95, 0.95), GRID.goalie || (GRID.goalie = new THREE.MeshBasicMaterial({ color: 0x1b1f27, wireframe: true })));
    grid.scale.set(0.95, 1.12, 1.08);
    at(headG, grid, 0, 0.14, 0.012);
  } else {
    const hm = team ? mat('helmT', 0x0b2545) : mat('helmO', 0x16181f);
    const helmet = at(headG, new THREE.Mesh(new THREE.SphereGeometry(0.135, 16, 10, 0, Math.PI * 2, 0, Math.PI * 0.52), hm), 0, 0.15, 0);
    helmet.scale.set(0.95, 1, 1.18);
    for (const sx of [-1, 1]) at(headG, new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.12, 0.11), hm), 0.108 * sx, 0.11, -0.02); // protège-oreilles
    at(headG, new THREE.Mesh(new THREE.BoxGeometry(0.19, 0.11, 0.08), hm), 0, 0.11, -0.095); // nuque
    const grid = new THREE.Mesh(new THREE.SphereGeometry(0.142, 9, 6, Math.PI / 2 - 0.75, 1.5, 1.25, 0.95), GRID.skater || (GRID.skater = new THREE.MeshBasicMaterial({ color: 0xd4dae1, wireframe: true })));
    at(headG, grid, 0, 0.14, 0.012);
  }

  // Numéro dans le dos (ou une bande pour ton joueur)
  const back = num != null && num !== 'TOI' ? new THREE.Mesh(new THREE.PlaneGeometry(0.3, 0.3), backNumber(num)) : new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.06, 0.02), white);
  back.rotation.y = Math.PI;
  back.rotation.x = -0.06;
  at(upper, back, 0, 0.34, goalie ? -0.262 : -0.222);

  // --- Bras : de l'épaule à la main, coudes écartés, les deux mains sur la crosse
  const arms = new THREE.Group();
  const top = STICK_HANDS.clone(); // main du haut (droitier : main gauche, côté +x)
  const lowHand = top.clone().lerp(new THREE.Vector3(STICK_HEEL.x, 0.1, STICK_HEEL.z), 0.4); // main du bas, sur le manche
  const shY = LEG.hipY + 0.03 + 0.5 * Math.cos(tilt);
  const shZ = -0.1 + 0.5 * Math.sin(tilt);
  for (const [sx, hnd, el] of [
    [1, top, new THREE.Vector3(0.44, shY - 0.2, shZ - 0.03)],
    [-1, lowHand, new THREE.Vector3(-0.34, shY - 0.27, shZ + 0.13)],
  ]) {
    const sh = new THREE.Vector3(0.29 * sx, shY, shZ);
    arms.add(rod(sh, el, 0.082, jersey));
    at(arms, ball(0.088, jersey), el.x, el.y, el.z); // coudière
    arms.add(rod(el, hnd, 0.068, jersey));
    arms.add(rod(el.clone().lerp(hnd, 0.3), el.clone().lerp(hnd, 0.45), 0.075, white));
    // gant : manchette et paume
    arms.add(rod(el.clone().lerp(hnd, 0.62), el.clone().lerp(hnd, 0.92), 0.08, goalie ? white : trim));
    at(arms, ball(0.075, goalie ? white : dark), hnd.x, hnd.y, hnd.z).scale.set(1, 1.15, 1);
  }
  if (goalie) {
    at(arms, new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.36, 0.05), white), lowHand.x - 0.02, lowHand.y + 0.08, lowHand.z + 0.09); // bouclier
    const catcher = at(arms, ball(0.17, white, 14, 10), 0.46, 0.98, 0.36);
    catcher.scale.set(1, 1.1, 0.5);
    at(arms, new THREE.Mesh(new THREE.TorusGeometry(0.13, 0.025, 6, 14), jersey), 0.46, 0.98, 0.42);
  }
  if (hand === 'L') arms.scale.x = -1;
  body.add(arms);

  // Une pièce par membre (plus la crosse) : léger, et les jambes restent articulées.
  for (const leg of legs) {
    leg.knee.userData.keep = leg.ankle.userData.keep = leg.hip.userData.keep = true;
    for (const part of [leg.ankle, leg.knee, leg.hip]) mergeStatic(part, { cast: true });
  }
  mergeStatic(body, { cast: true });
  const stick = makeStick({ hand, goalie });
  stick.traverse((o) => (o.castShadow = o.isMesh));
  body.add(stick);
  if (goalie) g.scale.set(1.12, 1.04, 1.12);

  // Ombre douce sous le joueur
  const shadow = new THREE.Mesh(
    new THREE.CircleGeometry(0.42, 20),
    shadowMat(),
  );
  shadow.rotation.x = -Math.PI / 2;
  shadow.position.y = 0.006;
  g.add(shadow);
  g.userData.anim = { body, legs, stick, goalie, phase: Math.random() * 6, last: null };

  if (num != null) {
    const label = numberSprite(num, me ? '#e0a800' : team ? '#1e66f5' : '#e5484d');
    label.position.y = 1.98;
    g.add(label);
  }

  return g;
}

/** Ma crosse : la même que celle des autres joueurs, portée par mon corps (pas collée à la caméra). */
/**
 * Animation d'un patineur d'après sa vitesse réelle. `motion` (facultatif) vient de la simulation :
 * { vx, vz, stun }. Il se penche vers l'intérieur des virages (comme un vélo : l'angle dépend de la
 * force latérale), se redresse en freinant, pousse quand il accélère et laisse glisser ses patins sinon.
 * Renvoie l'intensité du dérapage (0..1), pour la neige soulevée par les lames.
 */
function animateTo(mesh, x, z, motion = null) {
  const an = mesh.userData.anim;
  const now = performance.now();
  let skid = 0;
  if (an && an.last) {
    const dt = Math.max(0.001, (now - an.last.t) / 1000);
    const vx = motion ? motion.vx : (x - an.last.x) / dt;
    const vz = motion ? motion.vz : (z - an.last.z) / dt;
    if (an.butterfly) {
      // Gardien en papillon : à genoux, jambières à plat sur la glace vers l'extérieur, buste droit.
      for (const leg of an.legs) {
        leg.hip.rotation.set(-0.35, 0, leg.side * 0.35);
        leg.knee.rotation.set(0.35, 0, leg.side * 1.05);
        leg.ankle.rotation.set(0, 0, 0);
      }
      an.body.rotation.set(-0.05, 0, 0);
      an.body.position.set(0, -0.32, 0);
      an.stick.position.y = 0.32;
    } else {
      const f = Math.min(1, dt * 8);
      const px = an.vx ?? vx;
      const pz = an.vz ?? vz;
      an.vx = px + (vx - px) * f;
      an.vz = pz + (vz - pz) * f;
      // Accélération ressentie, dans le repère du corps (avant / vers la gauche).
      const yaw = mesh.rotation.y;
      const ax = (an.vx - px) / dt;
      const az = (an.vz - pz) / dt;
      const g = Math.min(1, dt * 7);
      const lim = (v) => Math.max(-12, Math.min(12, v));
      an.along = (an.along || 0) + (lim(ax * Math.sin(yaw) + az * Math.cos(yaw)) - (an.along || 0)) * g;
      an.left = (an.left || 0) + (lim(ax * Math.cos(yaw) - az * Math.sin(yaw)) - (an.left || 0)) * g;
      const v = Math.hypot(an.vx, an.vz);
      const k = Math.min(1, v / 4.5);
      // Pousse-t-il, ou se laisse-t-il glisser ?
      an.push = (an.push ?? 1) + ((an.along > -0.6 ? 1 : 0) - (an.push ?? 1)) * g;
      const s = k * an.push;
      // Foulée de patinage : pendant qu'une jambe fléchie glisse sous le corps, l'autre pousse en
      // diagonale, loin derrière et sur le côté, puis revient au ras de la glace.
      an.phase += dt * (2.2 + 0.95 * v) * (0.2 + 0.8 * an.push);
      const lean = Math.max(-0.5, Math.min(0.5, an.left / 9.81));
      const back = Math.sin(yaw) * an.vx + Math.cos(yaw) * an.vz < -0.4; // à reculons : petites godilles
      const reach = (back ? 0.5 : 1) * s;
      for (let i = 0; i < 2; i++) {
        const leg = an.legs[i];
        const c = an.phase + i * Math.PI;
        const push = Math.max(0, Math.sin(c)); // 0 = glisse, 1 = jambe tendue
        const ret = push > 0 && Math.cos(c) < 0 ? 1 : 0; // retour de la jambe : le patin se soulève
        // virage : la jambe extérieure s'écarte pour tenir la courbe
        const outer = Math.max(0, -leg.side * lean) * 0.35;
        const x = leg.side * (0.17 - 0.07 * (1 - push) * s + 0.34 * push * reach + outer);
        const zf = back ? 0.05 + 0.12 * push * s : 0.05 - 0.42 * push * reach;
        poseLeg(leg, x, ret * push * 0.07 * reach, zf + (i ? 0.05 : -0.05) * (1 - s));
      }
      const sway = Math.sin(an.phase) * s;
      const stun = motion && motion.stun > 0 ? Math.min(1, motion.stun * 2) : 0;
      an.body.rotation.x = Math.max(-0.16, Math.min(0.04, an.along * 0.02)) + 0.22 * stun;
      an.body.rotation.z = 0.05 * sway - lean + 0.2 * stun * Math.sin(now * 0.012);
      an.body.position.x = 0.05 * sway;
      an.body.position.y = 0;
      an.stick.position.y = 0;
      skid = Math.min(1, Math.max(0, Math.abs(an.left) - 5, -an.along - 4) / 4) * (v > 1 ? 1 : 0);
    }
  }
  if (an) an.last = { x, z, t: now };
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
  const stick = makeStick({ hand });
  // En vue joueur, le bout du manche est dans ta main : on masque le pommeau, qui serait collé à l'écran.
  stick.children[2].visible = false;
  const puck = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.03, 24), std(0x111111, { roughness: 0.4 }));
  puck.position.set(STICK_PUCK.x * (hand === 'L' ? -1 : 1), 0.015, STICK_PUCK.z);
  grp.add(stick, puck);
  grp.userData = { stick, puck };
  return grp;
}

export function createWorld(canvas) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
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
  sun.shadow.mapSize.set(2048, 2048);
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
  let stickSwing = null;
  let myStickWanted = false;
  let lookDrop = 0.9; // regard légèrement vers la glace (plus en portrait)
  const raycaster = new THREE.Raycaster();

  // Vue à la 3e personne (option) : caméra derrière et au-dessus du joueur, qui est visible.
  let third = false;
  let high = false; // « vue de haut » : caméra en hauteur, en plongée sur la glace
  let plainLens = false; // objectif : false (jeu), 'drill' (exercices) ou true (centré, voir setPlainLens)
  let baseFov3 = 60;
  const chase = { yaw: null, speed: 0, t: performance.now(), bob: 0 };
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

  // Qualité automatique : si l'appareil peine (moins de ~35 images/s pendant 1,5 s), on réduit la
  // finesse de l'image, puis on coupe les ombres. Le jeu reste fluide avant d'être beau.
  const quality = { scale: 1, level: 0, slow: 0, last: 0 };
  function watchSpeed() {
    const now = performance.now();
    const ms = now - quality.last;
    quality.last = now;
    if (ms > 250 || quality.level >= 3) return; // onglet en pause, ou déjà au minimum
    quality.slow = Math.max(0, quality.slow + (ms > 28 ? ms : -2 * ms));
    if (quality.slow < 1500) return;
    quality.slow = 0;
    quality.level += 1;
    if (quality.level === 2) {
      sun.castShadow = false;
    } else quality.scale *= 0.72;
    resize();
  }

  function resize() {
    const w = window.innerWidth;
    const h = window.innerHeight;
    // Grands écrans (tablettes) : on limite le nombre de pixels dessinés pour rester fluide.
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const ratio = w * h * dpr * dpr > 2.6e6 ? Math.max(1, Math.sqrt(2.6e6 / (w * h))) : dpr;
    renderer.setPixelRatio(Math.max(1, ratio * quality.scale));
    renderer.setSize(w, h, false);
    const aspect = w / h;
    const portrait = aspect < 1;
    camera.clearViewOffset();
    if (third) {
      // 3e personne : champ classique (95° en paysage, 64° en portrait) ; vue de haut un peu plus large.
      const t3 = (high ? (portrait ? 78 : 100) : portrait ? 64 : 95) * DEG;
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
    puck,
    resize,
    getHfov: () => hfov,
    /** Statistiques de rendu (objets dessinés, triangles) : pour vérifier la fluidité. */
    renderInfo: () => ({ calls: renderer.info.render.calls, triangles: renderer.info.render.triangles }),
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
    setChase(x, z, bodyYaw, viewYaw, speed = 0, motion = null) {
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
      const bob = Math.sin(chase.bob) * 0.05 * k;
      const yaw = chase.yaw;
      const portrait = camera.aspect < 1;
      // Vue de haut : en plongée, on voit les joueurs tout autour (même un peu derrière soi).
      // 3e personne en portrait : plus haut et plus incliné qu'en paysage, pour remplir l'écran
      // de glace plutôt que de plafond.
      let back;
      let height;
      let ahead;
      if (high) {
        back = (portrait ? 4.2 : 5.6) + 0.8 * k;
        height = (portrait ? 8.4 : 8) + 0.6 * k + bob;
        ahead = portrait ? 3.5 : 8;
      } else if (portrait) {
        back = 5 + 1.1 * k;
        height = 5.6 - 0.4 * k + bob;
        ahead = 5.5;
      } else {
        back = 4.6 + 1.1 * k;
        height = 3.9 - 0.5 * k + bob;
        ahead = 6.5;
      }
      camera.up.set(0, 1, 0);
      camera.position.set(x - Math.sin(yaw) * back, height, z - Math.cos(yaw) * back);
      camera.lookAt(x + Math.sin(yaw) * ahead, 0, z + Math.cos(yaw) * ahead);
      const fov = baseFov3 * (1 + 0.14 * k);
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
    setBody(x, z, yaw) {
      myStick.position.set(x, 0, z);
      // Petit geste de crosse au moment de la passe ou du tir (balayage coup droit ou revers).
      let swing = 0;
      if (stickSwing) {
        const k = (performance.now() - stickSwing.t0) / 300;
        if (k >= 1) stickSwing = null;
        else swing = stickSwing.dir * Math.sin(k * Math.PI) * 0.45;
      }
      myStick.rotation.y = yaw + swing;
    },
    /** dir : +1 = balayage vers la gauche, -1 = vers la droite. */
    swingStick(dir) {
      stickSwing = { dir, t0: performance.now() };
    },
    /** Hauteur (en pixels) de la ligne d'horizon à l'écran. */
    horizonY() {
      const p = camera.position;
      const dir = new THREE.Vector3();
      camera.getWorldDirection(dir);
      dir.y = 0;
      dir.normalize();
      const v = new THREE.Vector3(p.x + dir.x * 300, 0, p.z + dir.z * 300).project(camera);
      return ((1 - v.y) / 2) * window.innerHeight;
    },
    /** Point de la glace sous un point de l'écran (en pixels), ou null. */
    groundPoint(sx, sy) {
      raycaster.setFromCamera(new THREE.Vector2((sx / window.innerWidth) * 2 - 1, -(sy / window.innerHeight) * 2 + 1), camera);
      const r = raycaster.ray;
      if (r.direction.y >= -1e-4) return null;
      const t = -r.origin.y / r.direction.y;
      return { x: r.origin.x + r.direction.x * t, z: r.origin.z + r.direction.z * t };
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
      return {
        mesh,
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
