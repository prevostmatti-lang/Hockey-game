// Gardien d'après la planche tools/unity_art/joueur/planches/gardien.png : équipement fait sous Blender
// (tools/unity_art/gardien/web.py), maillot, culotte et cou repris du joueur (world.js), élargis par les protections.
// Postures d'après les fiches Hockey Canada (« Stance », « Butterfly Mechanics »).
// Repère d'Unity : +z vers le tireur, +x à SA droite (bouclier et crosse) ; tout le groupe est en miroir pour three.js.
import * as THREE from '../vendor/three.module.min.js';

/** Lumière d'aréna sur les tenues : elle tombe du plafond, et les projecteurs de derrière soulignent les bords. Les couleurs vives ne sont jamais brûlées. */
export function arenaLight(sh) {
  sh.fragmentShader = sh.fragmentShader.replace('#include <opaque_fragment>', `
    float skyward = inverseTransformDirection(normal, viewMatrix).y;
    outgoingLight *= mix(0.5, 1.0, smoothstep(-0.7, 0.75, skyward));
    outgoingLight += vec3(0.5, 0.66, 1.0) * 0.3 * pow(1.0 - saturate(dot(normal, normalize(vViewPosition))), 3.0) * saturate(skyward * 0.6 + 0.4);
    outgoingLight /= 1.0 + 0.35 * max(0.0, max(outgoingLight.r, max(outgoingLight.g, outgoingLight.b)) - 0.6);
    #include <opaque_fragment>`);
}

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const Q = () => new THREE.Quaternion();
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const mix = (a, b, t) => a + (b - a) * cl(t);
const ease = (x) => x * x * (3 - 2 * x);
const follow = (a, b, w, dt) => (dt <= 0 ? b : a + (b - a) * (1 - Math.exp(-w * dt)));
const followV = (a, b, w, dt) => (dt <= 0 ? a.copy(b) : a.lerp(b, 1 - Math.exp(-w * dt)));
const EU = new THREE.Euler();
const euler = (x, y, z) => Q().setFromEuler(EU.set(x * THREE.MathUtils.DEG2RAD, y * THREE.MathUtils.DEG2RAD, z * THREE.MathUtils.DEG2RAD, 'YXZ'));
const M4 = new THREE.Matrix4();
/** Rotation dont l'axe z suit `f` et l'axe y `u` au mieux. */
const look = (f, u) => {
  const z = f.clone().normalize();
  const x = u.clone().cross(z).normalize();
  return Q().setFromRotationMatrix(M4.makeBasis(x, z.clone().cross(x), z));
};
/** Pièce allongée selon `along`, sa face vers `face`. */
const frame = (along, face) => {
  const y = along.clone().normalize();
  return look(face.clone().projectOnPlane(y), y);
};
const UP = V(0, 1, 0);
const FWD = V(0, 0, 1);
const POCKET = V(0.048, 0.127, -0.016); // fond du panier de la mitaine
const GRIP = 0.7;
const BULK = V(1.2, 1.02, 1.35); // le plastron sous le maillot

let KIT = null; // pièces et matières, partagées
export async function loadGoalie() {
  const url = (f) => new URL(`../assets/models/${f}`, import.meta.url).href;
  const res = await fetch(url('gardien.bin'));
  if (!res.ok) throw new Error(`gardien : ${res.status}`);
  const buf = await res.arrayBuffer();
  const n = new DataView(buf).getInt32(0, true);
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n)));
  const geo = {};
  for (const p of head.parts) {
    let at = 4 + n + p.at;
    const read = (T, count) => {
      const a = new T(buf.slice(at, at + count * T.BYTES_PER_ELEMENT));
      at += count * T.BYTES_PER_ELEMENT;
      return a;
    };
    const g = (geo[p.name] = new THREE.BufferGeometry());
    const set = (k, a, size) => g.setAttribute(k, new THREE.BufferAttribute(a, size));
    set('position', Float32Array.from(read(Int16Array, p.nv * 3), (v) => v / 16000), 3);
    set('normal', Float32Array.from(read(Int8Array, p.nv * 3), (v) => v / 127), 3);
    set('uv', Float32Array.from(read(Uint16Array, p.nv * 2), (v) => v / 65535), 2);
    const shade = read(Uint8Array, p.nv); // ombres fines calculées par Blender
    set('color', Float32Array.from({ length: p.nv * 3 }, (_, i) => 0.35 + (0.65 * shade[Math.floor(i / 3)]) / 255), 3);
    if (p.skin) {
      const w6 = read(Uint8Array, p.nv * 6);
      const I = new Uint8Array(p.nv * 4);
      const W = new Float32Array(p.nv * 4);
      for (let i = 0; i < p.nv; i++) {
        const best = [0, 1, 2, 3, 4, 5].sort((a, b) => w6[i * 6 + b] - w6[i * 6 + a]).slice(0, 4).filter((k) => w6[i * 6 + k] > 0); // les quatre os les plus forts
        const sum = best.reduce((s, k) => s + w6[i * 6 + k], 0);
        best.forEach((k, j) => {
          I[i * 4 + j] = k;
          W[i * 4 + j] = w6[i * 6 + k] / sum;
        });
      }
      set('skinIndex', I, 4);
      set('skinWeight', W, 4);
    }
    g.setIndex(new THREE.BufferAttribute(read(Uint16Array, p.nt * 3), 1));
  }
  const tex = async (f, color) => {
    const t = await new THREE.TextureLoader().loadAsync(url(f));
    if (color) t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 4;
    return t;
  };
  const [normalMap, roughnessMap, red, blue] = await Promise.all([tex('gardien-relief.webp'), tex('gardien-mat.webp'), tex('gardien-red.webp', true), tex('gardien-blue.webp', true)]);
  const gear = (map) => new THREE.MeshStandardMaterial({ map, normalMap, normalScale: new THREE.Vector2(1.4, 1.4), roughnessMap, roughness: 1, vertexColors: true, toneMapped: false });
  const mats = { red: gear(red), blue: gear(blue) };
  for (const m of Object.values(mats)) {
    m.color.setScalar(1.05);
    m.onBeforeCompile = arenaLight;
  }
  const steel = new THREE.MeshStandardMaterial({ color: 0x8b9098, metalness: 0.4, roughness: 0.35 });
  KIT = { geo, mats, steel, binds: head.binds };
}

/** Coupe des points en tranches de 8 cm, chacune une boîte : les volumes sur lesquels rebondit le palet. */
function slices(points) {
  const boxes = new Map();
  for (const p of points) {
    const k = Math.floor(p.y / 0.08);
    if (!boxes.has(k)) boxes.set(k, new THREE.Box3());
    boxes.get(k).expandByPoint(p);
  }
  return [...boxes.values()];
}
const verts = (g) => Array.from({ length: g.attributes.position.count }, (_, i) => V(0, 0, 0).fromBufferAttribute(g.attributes.position, i));

/** Habits du joueur que le gardien porte aussi : leur place dans l'image de 2048 (W, tools/unity_art/joueur/web.py). */
const WORN = [[0, 0, 1024, 1024], [0, 1024, 704, 704], [1664, 944, 256, 256], [1024, 640, 640, 640], [704, 1024, 320, 256], [1920, 944, 128, 128]]; // maillot, culotte, cou, botte, support, lame
let WEAR = null;
function wear(near) {
  if (WEAR) return WEAR;
  const { uv } = near.attributes;
  const home = Array.from({ length: uv.count }, (_, i) => WORN.findIndex(([x, y, w, h]) => uv.getX(i) * 2048 >= x && uv.getX(i) * 2048 <= x + w && uv.getY(i) * 2048 >= y && uv.getY(i) * 2048 <= y + h));
  const index = [];
  for (let i = 0; i < near.index.count; i += 3) {
    const t = [0, 1, 2].map((k) => near.index.getX(i + k));
    if (t.every((v) => home[v] >= 0 && home[v] === home[t[0]])) index.push(...t);
  }
  WEAR = new THREE.BufferGeometry();
  for (const [k, a] of Object.entries(near.attributes)) WEAR.setAttribute(k, a);
  WEAR.setIndex(new THREE.BufferAttribute(new Uint16Array(index), 1));
  return WEAR;
}

/**
 * Un gardien, ou null tant que les pièces ne sont pas chargées. Avant pose(dt), le jeu règle :
 * cover (1 fermé, 0 ouvert ; vu du tireur : haut gauche, haut droit, bas gauche, bas droit, entre les jambières),
 * `player`, `number` : le modèle du joueur et la matière du numéro (world.js), pour le maillot et la culotte.
 * down (papillon), ready (0 : palet loin, haut et détendu ; 1 : prêt, bas et large), post (collé au poteau : ±1, 0 sinon), slide (m/s vers sa droite), hole et save (trou et point à arrêter, dans son repère), act (false : il lit encore le tir, son geste ne fait que commencer), gaze (regard, radians).
 */
export function makeGoalie(team, player, number, studio) {
  if (!KIT || !player) return null;
  const { geo } = KIT;
  const joint = (k) => player.J[k].clone().multiply(V(-1, 1, 1));
  const gear = KIT.mats[team ? 'blue' : 'red'];
  Object.assign(gear, { envMap: studio, envMapIntensity: 0.8 });
  const group = new THREE.Group();
  group.scale.x = -1;
  const S = { group, cover: [1, 1, 1, 1, 1], down: 0, ready: 1, post: 0, slide: 0, hole: -1, act: true, save: V(0, 0, 0), gaze: 0 };

  // ---------- squelette : chaque os garde sa rotation dans le repère du corps ----------
  const bone = (parent, offset) => {
    const o = new THREE.Bone();
    o.position.copy(offset);
    (parent ? parent.o : group).add(o);
    return { o, parent, offset, q: Q() };
  };
  const at = (b) => (b.parent ? b.offset.clone().applyQuaternion(b.parent.q).add(at(b.parent)) : b.o.position.clone());
  const turn = (b, q) => {
    b.q.copy(q);
    b.o.quaternion.copy(b.parent ? b.parent.q.clone().invert().multiply(q) : q);
  };
  const waist = joint('waist');
  const pelvis = bone(null, waist);
  const chest = bone(pelvis, V(0, 0, 0));
  const head = bone(chest, joint('neck').sub(waist).multiply(BULK).add(V(0, 0.01, 0.05)));
  const limb = (k) => {
    const [a, b, c] = [joint('sh' + k), joint('el' + k), joint('ha' + k)];
    const l = { dirA: b.clone().sub(a), dirB: c.clone().sub(b) };
    l.la = l.dirA.length();
    l.lb = l.dirB.length();
    l.a = bone(chest, a.sub(waist).multiply(BULK));
    l.b = bone(l.a, l.dirA);
    l.c = bone(l.b, l.dirB);
    l.dirA = l.dirA.clone().normalize();
    l.dirB = l.dirB.clone().normalize();
    return l;
  };
  const armL = limb('L');
  const armR = limb('R');
  const thighs = [-1, 1].map((s) => {
    const k = s < 0 ? 'L' : 'R';
    const dir = joint(`kn${k}`).sub(joint(`hip${k}`));
    return { b: bone(null, V(0, 0, 0)), dir: dir.normalize() };
  });
  /** L'extrémité du bras va vers `target`, le coude vers `pole`. */
  function reach(l, target, pole) {
    const o = at(l.a);
    const d = target.clone().sub(o);
    const len = cl(d.length(), 0.08, (l.la + l.lb) * 0.995);
    d.normalize();
    const c = cl((l.la * l.la + len * len - l.lb * l.lb) / (2 * l.la * len), -1, 1);
    const side = pole.clone().projectOnPlane(d).normalize();
    const mid = o.clone().addScaledVector(d, l.la * c).addScaledVector(side, l.la * Math.sqrt(1 - c * c));
    turn(l.a, Q().setFromUnitVectors(l.dirA, mid.clone().sub(o).normalize()));
    turn(l.b, Q().setFromUnitVectors(l.dirB, o.addScaledVector(d, len).sub(mid).normalize()));
  }

  // ---------- pièces ----------
  const solids = [];
  const solid = (o, part, points) => solids.push({ o, part, boxes: slices(points), inv: new THREE.Matrix4() });
  const spawn = (name, parent, part, flip = false, mat = gear) => {
    const holder = new THREE.Group();
    const m = new THREE.Mesh(geo[name], mat);
    if (flip) m.scale.x = -1;
    m.castShadow = mat === gear;
    holder.add(m);
    parent.add(holder);
    if (part) solid(m, part, verts(geo[name]));
    return holder;
  };
  const legs = [-1, 1].map((s) => ({
    s,
    pad: spawn('jambiere', group, 'pad', s < 0),
    boot: bone(null, V(0, 0, 0)),
    thigh: thighs[s < 0 ? 0 : 1],
    b: 0,
    reach: 0,
    pos: V(0, 0, 0),
    low: V(0, 0, 0),
    rot: Q(),
  }));
  const blocker = spawn('bouclier', group, 'blocker');
  const mitt = spawn('mitaine', group, 'glove');
  const shaft = bone(null, V(0, 0, 0));
  const blade = bone(null, V(0, 0, 0));
  spawn('masque', head.o, 'body');
  spawn('visage', head.o);
  spawn('grille_acier', head.o, null, false, KIT.steel);
  /** Attache d'un habit du joueur à un os : élargi autour de `axis` (épaisseur `fat`), en miroir. */
  const FLIP = new THREE.Matrix4().makeScale(-1, 1, 1);
  const attach = (from, size, axis = UP) => {
    const q = Q().setFromUnitVectors(UP, axis);
    const turned = (k) => new THREE.Matrix4().makeRotationFromQuaternion(k);
    return turned(q).multiply(new THREE.Matrix4().makeScale(size.x, size.y, size.z)).multiply(turned(q.clone().invert())).multiply(new THREE.Matrix4().makeTranslation(-from.x, -from.y, -from.z)).multiply(FLIP);
  };
  const padShape = verts(geo.jambiere);
  const boots = [-1, 1].map((s) => attach(joint(s < 0 ? 'anL' : 'anR'), V(1.05, 1, 0.85))); // pied raccourci : il tient derrière la jambière
  const FOOT = player.bones.indexOf('footR');
  const { position: P0, skinIndex: I0 } = wear(player.near).attributes;
  const bootShape = [...new Set(WEAR.index.array)].filter((i) => I0.getX(i) === FOOT).map((i) => V(0, 0, 0).fromBufferAttribute(P0, i).applyMatrix4(boots[1]));
  /** Point d'une pièce (miroir pour la gauche) le plus loin dans une direction, une fois tournée. */
  function tip(shape, rot, s, dir) {
    const d = dir.clone().applyQuaternion(rot.clone().invert());
    d.x *= s;
    let best = -Infinity;
    let p = null;
    for (const v of shape) {
      const k = v.x * d.x + v.y * d.y + v.z * d.z;
      if (k > best) {
        best = k;
        p = v;
      }
    }
    return V(p.x * s, p.y, p.z).applyQuaternion(rot);
  }

  // ---------- postures ----------
  const handL = V(-0.42, 0.78, 0.34);
  const handR = V(0.36, 0.6, 0.33);
  const hips = V(0, 0.47, -0.24);
  let lean = 0;
  let pitch = 20;
  let step = 0;
  let breathe = 0;
  let save = 0;
  let twist = 0;
  let ready = 1;
  let sorry = 0;
  let first = null; // en se relevant : la jambe qui plante son patin la première

  function poseLeg(l, want, side, five, go, dt) {
    const trail = l.s * go < 0; // jambe qui pousse
    const other = legs[l.s < 0 ? 1 : 0];
    // Il descend vite (en glissade, la jambe qui pousse se couche après) et se relève un genou après l'autre.
    const w = want > l.b ? (trail && Math.abs(go) > 0.4 && S.hole < 0 ? 3 : 5.2) : first && first !== l && other.b > 0.45 ? 0 : 2.8;
    l.b = dt <= 0 ? want : l.b + cl(want - l.b, -w * dt, w * dt);
    l.reach = follow(l.reach, S.hole >= 2 && Math.sign(S.save.x) === l.s ? save : 0, 14, dt);
    const b = ease(l.b);
    // déplacement : la jambe arrière se tend et pousse, puis se ramène ; l'autre porte le poids
    const u = ((step % 1) + 1) % 1;
    const amp = cl(Math.abs(go) / 0.9);
    const push = amp * (0.5 - 0.5 * Math.cos(u * Math.PI * 2));
    const hop = l.s * (trail ? push * 0.28 : push * -0.08);
    const up = amp * Math.max(0, Math.sin((u + (trail ? 0.45 : 0)) * Math.PI * 2)) * 0.015;
    const foot = V(l.s * mix(0.34, 0.46, ready) + hop, 0.1, -0.02); // toujours d'aplomb : pour fermer un côté, il s'y décale en entier
    const top = V(l.s * mix(0.22, 0.15, five) + hop * 0.35, mix(0.75, 0.71, ready), mix(0.1, 0.17, ready)); // tibias presque droits, genoux proches
    const stand = frame(top.sub(foot), V(l.s * 0.16, 0, 1));
    // papillon : jambière couchée, face au tireur ; la droite passe un peu devant la gauche au milieu
    const far = mix(0.72, 0.8, side) + l.reach * cl(Math.abs(S.save.x) - 0.6, 0, 0.18);
    const lie = frame(V(-l.s, 0, l.s > 0 ? 0.2 : 0.15), V(0, 0.13, 1));
    l.pos.copy(foot).lerp(V(l.s * (far + mix(0.12, -0.02, five)), 0, 0), b);
    l.rot.copy(stand).slerp(lie, b);
    // le point le plus bas de la jambière touche la glace, quelle que soit la posture
    l.low.copy(tip(padShape, l.rot, l.s, V(0, -1, 0)));
    l.pos.y = up * (1 - b) - l.low.y;
    // les genoux se touchent mais ne se traversent pas
    const inner = l.s * (l.pos.x + tip(padShape, l.rot, l.s, V(-l.s, 0, 0)).x);
    const limit = mix(0.001, -0.1, (b - 0.8) / 0.2);
    if (inner < limit) l.pos.x += l.s * (limit - inner);
  }

  S.pose = (dt) => {
    const [blockHi, gloveHi, lowR, lowL] = S.cover;
    const five = S.hole === 4 ? mix(S.cover[4], 1, save) : S.cover[4];
    breathe += dt;
    const go = cl(S.slide, -3, 3);
    step += dt * (Math.abs(go) > 0.15 ? 2.1 : 0);
    save = follow(save, S.hole < 0 ? 0 : S.act ? 1 : 0.3, S.hole >= 0 ? 15 : 5, dt);
    const [L, R] = legs;
    // les deux jambes se couchent ensemble : papillon, ou tir bas à arrêter
    const low = S.act && S.hole >= 2;
    const kneel = low ? 1 : S.down;
    if (kneel && S.hole < 0 && !S.post) first = null;
    else if (!first && !kneel) first = (go || S.gaze) > 0 ? L : R; // il pousse du côté opposé à là où il va
    ready = follow(ready, S.ready, 4, dt);
    // collé au poteau : la jambière du poteau au sol, l'autre relevée, prête à pousser
    poseLeg(L, S.post > 0 && !low ? kneel * 0.2 : kneel, lowL, five, go, dt);
    poseLeg(R, S.post < 0 && !low ? kneel * 0.2 : kneel, lowR, five, go, dt);
    const down = (ease(L.b) + ease(R.b)) * 0.5;
    const both = Math.min(ease(L.b), ease(R.b));

    // bassin et buste : bas et penché debout, redressé au papillon ; il accompagne le geste vers le palet
    const toward = save * cl(S.save.x, -0.8, 0.8);
    followV(hips, V(toward * 0.22 - (ease(R.b) - ease(L.b)) * 0.07 + go * 0.03, mix(mix(0.84, 0.74, ready) + Math.sin(breathe * 1.7) * 0.006, 0.5, down), mix(mix(-0.12, -0.2, ready), -0.13, down)), 16, dt);
    lean = follow(lean, toward * -16 - go * 2.4, 12, dt);
    pitch = follow(pitch, mix(mix(22, 35, ready), 14, down), 12, dt);
    twist = follow(twist, cl(S.gaze * THREE.MathUtils.RAD2DEG, -25, 25), 8, dt);
    pelvis.o.position.copy(hips);
    turn(pelvis, euler(mix(mix(10, 20, ready), 2, down), twist * 0.2, lean * 0.4));
    turn(chest, euler(pitch, twist * 0.35, lean));
    sorry = follow(sorry, S.beaten ? 1 : 0, 3, dt); // but encaissé : il baisse la tête
    turn(head, euler(sorry * 26 + mix(mix(2, -2, ready), 8, down) + (S.hole >= 2 ? 10 * save : 0), twist * 1.4 + toward * 26, lean * 0.3));

    for (const l of legs) {
      l.pad.position.copy(l.pos);
      l.pad.quaternion.copy(l.rot);
      const hip = V(l.s * 0.1, -0.05, 0.01).applyQuaternion(pelvis.q).add(hips);
      const bend = V(0, 0.45, -0.09).applyQuaternion(l.rot).add(l.pos).sub(hip);
      l.thigh.b.o.position.copy(hip);
      turn(l.thigh.b, Q().setFromUnitVectors(l.thigh.dir, bend.normalize()));
      // patin caché derrière la jambière : debout, lame dans le coin posé sur la glace ; couché, couché avec elle
      const b = ease(l.b);
      const edge = V(l.s, 1, 0).applyQuaternion(l.rot).setZ(0).normalize();
      const tread = frame(edge, FWD).slerp(l.rot.clone().multiply(euler(62, 0, 0)), b);
      turn(l.boot, tread);
      const ankle = l.pos.clone().add(l.low).addScaledVector(edge, 0.17);
      ankle.z -= 0.235;
      ankle.lerp(V(-l.s * 0.09, 0.225, -0.16).applyQuaternion(l.rot).add(l.pos), b);
      ankle.y = Math.max(ankle.y, -tip(bootShape, tread, l.s, V(0, -1, 0)).y);
      l.boot.o.position.copy(ankle);
    }

    // gants : devant soi, à hauteur de hanche ; ils montent pour fermer les lucarnes
    const sway = Math.sin(breathe * 2.3) * 0.008;
    const gl = V(-0.35, 0.6, 0.34).lerp(V(-0.42, 0.86, 0.3), gloveHi).lerp(V(mix(-0.42, -0.45, gloveHi), mix(0.42, 0.66, gloveHi), 0.33), both);
    const gr = V(0.37, 0.55, 0.34).lerp(V(0.44, 0.78, 0.3), blockHi).lerp(V(mix(0.42, 0.5, blockHi), mix(0.4, 0.62, blockHi), 0.37), both);
    gl.add(V(go * 0.012, sway, 0));
    gr.add(V(go * 0.012, -sway, 0));
    // mitaine ouverte vers le tireur, doigts vers le haut et l'extérieur, paume devant la main
    const tilt = euler(mix(4, -6, gloveHi), 8, mix(74, 58, gloveHi));
    const palm = V(0, 0.07, 0.055).applyQuaternion(tilt);
    if (S.hole === 1) gl.lerp(S.save.clone().sub(palm).sub(POCKET.clone().applyQuaternion(tilt)), save); // le panier vient au palet
    if (S.hole === 0) gr.lerp(S.save.clone().add(V(0, -0.03, -0.07)), save);
    followV(handL, gl, S.hole === 1 ? 26 : 13, dt);
    followV(handR, gr, S.hole === 0 ? 26 : 13, dt);
    reach(armL, handL, V(-0.5, -1, -0.4)); // coudes près du corps
    reach(armR, handR, V(0.5, -1, -0.4));
    handL.copy(at(armL.c));
    handR.copy(at(armR.c));
    mitt.quaternion.copy(tilt);
    mitt.position.copy(handL).add(palm);

    // crosse : la main la tient en haut de la partie large ; le talon se pose sur la glace, jamais dessous
    const aim = V(mix(mix(0.24, 0.18, five), 0.04, down) + (S.hole === 4 ? save * (S.save.x + 0.1) : toward * 0.35), mix(0.16, 0.03, five), mix(0.52, 0.6, down)); // il pousse : sa crosse décolle de la glace, le palet passe dessous
    const drop = handR.y - aim.y;
    const heel = handR.clone();
    const grip = Math.max(GRIP, Math.min(0.95, drop / 0.87)); // main plus haute : le manche coulisse, la palette reste sur la glace
    if (drop < grip * 0.985) heel.addScaledVector(aim.clone().sub(handR).setY(0).normalize(), Math.sqrt(grip * grip - drop * drop)).setY(aim.y);
    else heel.addScaledVector(aim.clone().sub(handR).normalize(), grip); // main très haute : la palette quitte la glace
    const dir = handR.clone().sub(heel).normalize();
    // bouclier dans l'axe de l'avant-bras, haut rentré vers le corps, la planche parallèle au manche
    const a = at(armR.b).sub(handR).normalize();
    const up = Q().slerp(Q().setFromUnitVectors(a, V(-0.7, 1, 0).normalize()), 0.45);
    const face = V(0.12, 0, 1).projectOnPlane(dir);
    blocker.position.copy(handR);
    blocker.quaternion.copy(frame(a.applyQuaternion(up).projectOnPlane(face), face));
    shaft.o.position.copy(heel).addScaledVector(UP, -0.012);
    turn(shaft, frame(dir, FWD));
    blade.o.position.set(heel.x, Math.max(0, heel.y - 0.03), heel.z);
    turn(blade, euler(0, mix(6, 0, down), 0));
    stale = true;
  };

  // ---------- pièces souples ----------
  let stale = true;
  const skin = (g, mat, bones, inverses, part, flip) => {
    const m = new THREE.SkinnedMesh(g, mat);
    m.castShadow = true;
    m.frustumCulled = false;
    if (flip) m.scale.x = -1; // modelé dans le repère du jeu, à l'endroit
    group.add(m);
    m.bind(new THREE.Skeleton(bones.map((b) => b.o), inverses), new THREE.Matrix4());
    if (!part) return;
    // volumes, os par os ; pour les bras, les tranches suivent le membre
    const { skinIndex: I, position: P } = g.attributes; // le premier os est le plus fort
    const used = [...new Set(g.index.array)];
    bones.forEach((b, k) => {
      const list = [];
      const o = new THREE.Object3D();
      const arm = [armL, armR].find((l) => l.a === b || l.b === b);
      if (arm) o.quaternion.setFromUnitVectors(UP, arm.a === b ? arm.dirA : arm.dirB);
      const back = o.quaternion.clone().invert();
      for (const i of used) if (I.getX(i) === k) list.push(V(0, 0, 0).fromBufferAttribute(P, i).applyMatrix4(inverses[k]).applyQuaternion(back));
      if (!list.length) return;
      b.o.add(o);
      solid(o, part, list);
    });
  };
  const still = [pelvis, attach(waist, V(1, 1, 1))]; // os du joueur que ces habits n'utilisent pas
  const worn = { pelvis: [pelvis, attach(waist, V(1.04, 1, 1.25))], chest: [chest, attach(waist, BULK)], head: [head, attach(joint('neck'), V(1.05, 1, 1.05))] };
  for (const [k, l, t] of [['L', armL, thighs[0]], ['R', armR, thighs[1]]]) {
    worn[`up${k}`] = [l.a, attach(joint(`sh${k}`), V(1.3, 1, 1.3), l.dirA)];
    worn[`fore${k}`] = [l.b, attach(joint(`el${k}`), V(1.25, 1, 1.25), l.dirB)];
    worn[`foot${k}`] = [legs[k === 'L' ? 0 : 1].boot, boots[k === 'L' ? 0 : 1]];
    worn[`thigh${k}`] = [t.b, attach(joint(`hip${k}`), V(1.25, 1, 1.25), t.dir)];
  }
  const rig = player.bones.map((k) => worn[k] || still);
  const sew = (g, mat, part) => skin(g, mat, rig.map((q) => q[0]), rig.map((q) => q[1]), part, true);
  sew(wear(player.near), player.mats[team ? 'blue' : 'red'], 'body');
  sew(player.num, number);
  skin(geo.crosse, gear, [shaft, blade], KIT.binds.map((m) => new THREE.Matrix4().fromArray(m)), 'pad');
  S.pose(0);

  /** Distance (m) entre un point du monde et son corps, et la partie la plus proche : ce qu'on voit est ce qui arrête le palet. */
  const P = V(0, 0, 0);
  S.near = (x, y, z) => {
    if (stale) {
      group.parent.updateMatrixWorld(true);
      for (const s of solids) s.inv.copy(s.o.matrixWorld).invert();
      stale = false;
    }
    let d = Infinity;
    let part = null;
    for (const s of solids) {
      P.set(x, y, z).applyMatrix4(s.inv);
      for (const b of s.boxes) {
        const k = b.distanceToPoint(P);
        if (k < d) {
          d = k;
          part = s.part;
        }
      }
    }
    return { d: d * group.parent.scale.x, part };
  };
  /** Fond du panier de la mitaine, dans le monde. */
  S.pocket = (v) => mitt.localToWorld(v.copy(POCKET));
  return S;
}
