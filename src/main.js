// « Tête haute ! » : le joueur patine en vue première personne, passe et tire d'un swipe.
//   - doigt appuyé : patiner ; le glisser à gauche ou à droite : tourner
//   - swipe vers le haut : passe ou tir, dans la direction du swipe, d'autant plus fort que le swipe est rapide
//   - pouce sur le côté : tourner selon l'angle ; tiré vers le bas : reculer
//   - lâcher l'écran : glisser ; double tap : freiner
import { LEVELS, SCENARIOS, DEFENSE_SCENARIOS } from './scenarios.js';
import { evaluate, explain, describeOption } from './evaluate.js';
import { createSim, angleTo, wrap, boardDist, GOAL_Z, thumbTurn, RING } from './sim.js';
import { createWorld, loadModels } from './world.js';
import { drawReplay } from './diagram.js';
import { sfx, speak, unlockAudio, toggleMute, isMuted, setAmbience } from './audio.js';
import { BLOCKS, calendar, weekOf, blockOf, isHoliday, sessionPlan, scaledLevel, PROGRAM_WEEKS, trainReminder } from './program.js';
import { createDrill, closeDrillUI } from './drills.js';
import { makeVariant } from './generator.js';
import { PLAYS } from './plays.js';

const $ = (s) => document.querySelector(s);
const canvas = $('#scene');
const world = createWorld(canvas);

const STORE_KEY = 'tetehaute.v1';
const HAND_KEY = 'tetehaute.hand';
const COUNT_KEY = 'tetehaute.parties';
const END_DELAY = 1.5;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

const G = {
  phase: 'menu',
  hand: null,
  mode: 'attack',
  level: null,
  queue: [],
  index: 0,
  sim: null,
  meshes: [],
  evIdx: 0,
  seen: new Set(),
  radar: null,
  results: [],
  menuYaw: 0,
  shown: false,
  session: null, // séance du programme en cours
  drill: null, // exercice court en cours
};

// ---------- sauvegarde locale ----------
function load(key, fallback) {
  try {
    const v = localStorage.getItem(key);
    return v == null ? fallback : JSON.parse(v);
  } catch {
    return fallback;
  }
}
function save(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* stockage indisponible */
  }
}

// ---------- écrans ----------
const SCREENS = ['#hand', '#home', '#hub', '#settings', '#intro', '#result', '#summary', '#program', '#session-end'];
function showScreen(id) {
  for (const s of SCREENS) $(s).hidden = s !== id;
  $('#hud').hidden = id !== null;
  if (id === '#summary' || id === '#session-end') {
    // une partie de finie
    const n = load(COUNT_KEY, 0) + 1;
    save(COUNT_KEY, n);
    $(`${id} .stick-note`).hidden = !trainReminder(n);
  }
}

function setHand(hand, stay = false) {
  G.hand = hand;
  save(HAND_KEY, hand);
  world.setHand(hand);
  if (!stay) goHome();
}

// ---------- accueil et menus ----------
const QUALITY_KEY = 'tetehaute.quality';
const REC_KEY = 'tetehaute.records';
const MENU_PHASES = ['menu', 'hand', 'program', 'hub', 'settings'];
const getCat = () => loadProgram().cat || 'U9';
function setCat(cat) {
  const prog = loadProgram();
  prog.cat = cat;
  save(PROG_KEY, prog);
}
function record(key, value) {
  const r = load(REC_KEY, {});
  const best = r[key] || 0;
  if (value > best) {
    r[key] = value;
    save(REC_KEY, r);
  }
  return { best: Math.max(best, value), isNew: value > best && value > 0 };
}
const recordOf = (key) => load(REC_KEY, {})[key] || 0;

/** Les jeux en accès libre (sans passer par le programme). */
const GAMES = [
  { id: 'attack', group: 'ice', icon: '⚔️', name: 'Attaque', desc: 'Repère, décide, marque : 3 situations à étoiles.', color: '#1e66f5' },
  { id: 'defense', group: 'ice', icon: '🛡️', name: 'Défense', desc: 'Protège ton but et récupère le palet.', color: '#0b2545' },
  { id: 'serie', group: 'ice', icon: '🎲', name: 'Situations surprises', desc: 'Attaque et défense au hasard. 3 vies : jusqu’où iras-tu ?', color: '#7c3aed' },
  { id: 'tirs', group: 'ice', icon: '🥅', name: 'Tirs au but', desc: '5 tirs face au gardien : lis ses espaces libres.', color: '#e5484d' },
  { id: 'lecture', group: 'brain', icon: '🧠', name: 'Lis le jeu', desc: 'L’action se fige : où te placer selon ton rôle ?', color: '#1fa35c' },
  { id: 'arret', group: 'brain', icon: '⏸️', name: 'Arrêt sur image', desc: 'Décide vite… et sache garder le palet.', color: '#f07a00' },
  { id: 'memoire', group: 'brain', icon: '📸', name: 'Mémoire de glace', desc: 'Regarde la scène, puis réponds de mémoire.', color: '#0891b2' },
];

function gameRecordText(g, cat) {
  if (g.id === 'attack' || g.id === 'defense') {
    const n = scenariosFor(g.id, cat).length;
    return `⭐ ${load(STORE_KEY, { best: {} }).best?.[bestKey(g.id, cat)] || 0} / ${n * 3}`;
  }
  const r = recordOf(`${g.id}-${cat}`);
  if (g.id === 'serie') return r ? `🏆 record : ${r}` : '🏆 pas encore de record';
  if (g.id === 'tirs') return r ? `🏆 record : ${r} / 5` : '🏆 pas encore de record';
  return r ? `🏆 record : ${r} bonnes réponses` : '🏆 pas encore de record';
}

function renderHome() {
  const best = load(STORE_KEY, { best: {} }).best || {};
  const stars = Object.values(best).reduce((a, b) => a + (b || 0), 0);
  $('#home-profile').textContent = `${getCat()} · ${G.hand === 'L' ? 'gaucher' : 'droitier'}`;
  $('#home-stars').textContent = `⭐ ${stars}`;
  const tutoDone = load(TUTO_KEY, false);
  $('#tuto-sub').textContent = tutoDone ? 'revoir les gestes ✅' : 'les gestes en 2 min';
  $('#btn-tuto').classList.toggle('new', !tutoDone);
}

function renderHub() {
  const cat = getCat();
  const cats = $('#hub-cats');
  cats.innerHTML = '';
  for (const l of LEVELS) {
    const b = document.createElement('button');
    b.className = 'cat-btn' + (l.id === cat ? ' on' : '');
    b.style.setProperty('--c', l.color);
    b.innerHTML = `<b>${l.name}</b><small>${l.ages}</small>`;
    b.addEventListener('click', () => {
      setCat(l.id);
      renderHub();
    });
    cats.appendChild(b);
  }
  for (const grp of ['ice', 'brain']) {
    const box = $(`#games-${grp}`);
    box.innerHTML = '';
    for (const g of GAMES.filter((x) => x.group === grp)) {
      const b = document.createElement('button');
      b.className = 'game';
      b.style.setProperty('--c', g.color);
      b.innerHTML = `<span class="g-ico">${g.icon}</span><span class="g-txt"><span class="g-name">${g.name}</span><span class="g-desc">${g.desc}</span><span class="g-rec">${gameRecordText(g, cat)}</span></span><span class="g-go">▶</span>`;
      b.addEventListener('click', () => startGame(g.id));
      box.appendChild(b);
    }
  }
}

function renderSettings() {
  for (const b of document.querySelectorAll('.view-btn')) b.classList.toggle('on', b.dataset.view === G.viewMode);
  for (const b of document.querySelectorAll('.hand-set')) b.classList.toggle('on', b.dataset.hand === G.hand);
  for (const b of document.querySelectorAll('.q-set')) b.classList.toggle('on', b.dataset.q === load(QUALITY_KEY, 'auto'));
  $('#fps').textContent = `Mesuré sur cet appareil : ${world.fps()} images par seconde.`;
  for (const b of document.querySelectorAll('.snd-set')) b.classList.toggle('on', (b.dataset.snd === '0') === isMuted());
}

/** Remet le monde en mode « menu » : patinoire vide, joueurs à l'échauffement. */
function resetToMenu(phase) {
  $('#speedfx').style.opacity = '0';
  setAmbience(false);
  stopDrill();
  stopAiming();
  world.showMe(false);
  G.tuto = null;
  $('#tuto').hidden = true;
  $('#hud-step').hidden = false;
  $('#timer').hidden = false;
  G.session = null;
  G.game = null;
  G.phase = phase;
  G.sim = null;
  world.setStickVisible(false);
  world.setHolding(false);
  world.puck.position.set(0, 0.02, -60);
  world.showPuck(false);
  if ('speechSynthesis' in window) window.speechSynthesis.cancel();
  startWarmup();
}

function goHome() {
  resetToMenu('menu');
  if (!G.hand) {
    G.phase = 'hand';
    showScreen('#hand');
    return;
  }
  renderHome();
  showScreen('#home');
}
function goHub() {
  resetToMenu('hub');
  renderHub();
  showScreen('#hub');
}
function goSettings() {
  resetToMenu('settings');
  renderSettings();
  showScreen('#settings');
}
/** Retour après un jeu : vers le choix des jeux si on venait de là, sinon l'accueil. */
function goMenu() {
  if (G.from === 'hub') goHub();
  else goHome();
}

// Échauffement : quelques joueurs patinent en rond derrière les menus.
const warm = { actors: [], t: 0 };
function startWarmup() {
  world.clearActors();
  world.resetCages();
  warm.actors = [];
  const n = 8;
  for (let i = 0; i < n; i++) {
    const team = i % 2 === 0;
    const a = world.addActor({ team, num: [9, 17, 4, 22, 11, 88, 27, 5][i], hand: i % 3 ? 'R' : 'L' });
    warm.actors.push({ a, team, r: 4 + (i % 4) * 1.4, ph: (i / n) * Math.PI * 2, w: 0.32 + (i % 3) * 0.05 });
  }
  const g1 = world.addActor({ team: false, goalie: true });
  g1.setPos(0, 25.2);
  g1.face(0, 0);
  const g2 = world.addActor({ team: true, goalie: true });
  g2.setPos(0, -25.2);
  g2.face(0, 0);
}
function updateWarmup(dt) {
  warm.t += dt;
  for (const w of warm.actors) {
    // Chaque équipe tourne dans sa moitié de glace, comme à l'échauffement d'avant-match.
    const ang = w.ph + warm.t * w.w * (w.team ? 1 : -1);
    const cz = w.team ? -11 : 11;
    const x = Math.cos(ang) * w.r * 1.6;
    const z = cz + Math.sin(ang) * w.r;
    w.a.setPos(x, z);
    const d = w.team ? 1 : -1;
    w.a.face(x - Math.sin(ang) * d, z + Math.cos(ang) * d);
  }
}

// ---------- déroulement ----------
const pickR = (arr) => arr[Math.floor(Math.random() * arr.length)];
/** Schémas jouables en direct : de la zone neutre au but adverse (une sortie de zone serait trop longue à jouer jusqu'au but). */
const livePlays = (levelId) => PLAYS.filter((s) => s.level === levelId && s.theme !== 'Zone neutre' && s.me.z > -8 && s.me.z < 26);
/** Attaque : une situation de base sur deux, un schéma de jeu sur deux où tu as déjà le palet. */
function scenariosFor(mode, levelId) {
  const base = (mode === 'defense' ? DEFENSE_SCENARIOS : SCENARIOS).filter((s) => s.level === levelId);
  if (mode === 'defense') return base;
  const plays = livePlays(levelId).sort(() => Math.random() - 0.5);
  return base.flatMap((s, i) => (i < 2 ? [s, makeVariant(plays[i])] : [s]));
}
const bestKey = (mode, levelId) => (mode === 'defense' ? `D-${levelId}` : levelId);

function startLevel(levelId, mode = G.mode) {
  unlockAudio();
  G.game = null;
  G.mode = mode;
  G.level = LEVELS.find((l) => l.id === levelId);
  G.queue = scenariosFor(mode, levelId);
  G.index = 0;
  G.results = [];
  showIntro();
}

// ---------- jeux en accès libre ----------
/** Lance un jeu du menu « Choisis ton jeu ». */
function startGame(id) {
  unlockAudio();
  G.from = 'hub';
  const cat = getCat();
  if (id === 'attack' || id === 'defense') return startLevel(cat, id);
  if (id === 'serie') return startSerie(cat);
  if (id === 'tirs') return startTirs(cat);
  return startFreeDrill(id, cat);
}

/** Situations surprises : attaque et défense au hasard, toujours renouvelées ; 3 vies. */
function startSerie(cat) {
  G.level = LEVELS.find((l) => l.id === cat);
  G.queue = liveQueue('mixed', 6);
  G.index = 0;
  G.results = [];
  G.game = { id: 'serie', cat, lives: 3, score: 0 };
  showIntro();
}

/** Un tir au but : tu reçois une passe dans la zone et tu vas tirer ; en U11/U13 un défenseur te poursuit. */
function shotScenario(i, cat) {
  const side = Math.random() < 0.5 ? -1 : 1;
  const me = { x: side * (1 + Math.random() * 6), z: 11 + Math.random() * 4 };
  const opponents = [{ goalie: true, x: 0, z: 25.2 }];
  if (cat !== 'U9') opponents.push({ x: me.x + (Math.random() - 0.5) * 3, z: me.z - (cat === 'U13' ? 6 : 8), presser: true });
  return {
    id: `tir-${i}`,
    mode: 'attack',
    level: cat,
    title: `Tir n°${i + 1} / 5`,
    me,
    // Le passeur est devant toi, de l'autre côté : tu le vois, et tu vois le but.
    passer: { num: pickR([4, 7, 8, 14]), x: me.x - side * (5 + Math.random() * 2), z: me.z + 5 + Math.random() * 2 },
    teammates: [],
    opponents,
    lesson: 'Regarde le gardien avant de tirer : vise l’espace qu’il laisse libre.',
  };
}
function startTirs(cat) {
  G.level = LEVELS.find((l) => l.id === cat);
  G.queue = [0, 1, 2, 3, 4].map((i) => shotScenario(i, cat));
  G.index = 0;
  G.results = [];
  G.game = { id: 'tirs', cat, goals: 0, shots: [] };
  showIntro();
}
/** Fin d'un tir : on annonce le résultat et on enchaîne tout de suite sur le suivant. */
function endShot() {
  G.shown = true;
  const st = G.sim.state;
  const goal = st.over.type === 'goal';
  G.game.shots.push(goal);
  if (goal) G.game.goals += 1;
  // Le son et le message du résultat (« BUT ! », arrêt…) sont déjà donnés au coup de sifflet (onOver).
  $('#hud-step').textContent = shotDots();
  const game = G.game;
  setTimeout(() => {
    if (G.game !== game) return; // on a quitté ou relancé entre-temps
    G.index += 1;
    if (G.index < G.queue.length) {
      loadScenario(G.queue[G.index]);
      beginPlay();
    } else showGameSummary();
  }, 1600);
}
const shotDots = () => [0, 1, 2, 3, 4].map((i) => (i < G.game.shots.length ? (G.game.shots[i] ? '🟢' : '🔴') : '⚪')).join('');

/** Exercices « cerveau » en accès libre : 2 minutes, réglés selon la catégorie. */
const DRILL_INFO = {
  lecture: { label: 'Lis le jeu', roles: ['soutien', 'duel', 'marquage'] },
  arret: { label: 'Arrêt sur image' },
  memoire: { label: 'Mémoire de glace' },
};
function startFreeDrill(kind, cat) {
  const d = { U9: 0, U11: 1, U13: 2 }[cat] ?? 0;
  const seg = {
    drill: kind,
    label: DRILL_INFO[kind].label,
    seconds: new URLSearchParams(location.search).has('rapide') ? 20 : 120,
    roles: DRILL_INFO[kind].roles,
    decisionTime: Math.max(2.5, 6 - d * 1.2),
    stopRatio: 0.2 + d * 0.05,
    showTime: Math.max(1.4, 3 - d * 0.6),
  };
  G.game = { id: kind, cat };
  launchDrill(seg, LEVELS.find((l) => l.id === cat), `${cat} · 2 min`);
}

/** Écran de fin des jeux libres (série, tirs, exercices) avec le record. */
function showGameSummary(stats) {
  const g = G.game;
  G.phase = 'summary';
  const key = `${g.id}-${g.cat}`;
  let title;
  let text;
  let big;
  if (g.id === 'serie') {
    const r = record(key, g.score);
    big = `🏒 ${g.score} situation${g.score > 1 ? 's' : ''} réussie${g.score > 1 ? 's' : ''}`;
    title = r.isNew ? 'Nouveau record ! 🏆' : g.score >= 5 ? 'Belle série ! 💪' : 'Fin de la série';
    text = `Record : ${r.best}. Une situation est réussie avec au moins 2 étoiles. Lis le jeu avant d’avoir le palet !`;
  } else if (g.id === 'tirs') {
    const r = record(key, g.goals);
    big = `${shotDots()}  ${g.goals} / 5`;
    title = r.isNew ? 'Nouveau record ! 🏆' : g.goals >= 4 ? 'Sniper ! 🎯' : g.goals >= 2 ? 'Pas mal ! 💪' : 'Continue ! 🙂';
    text = `Record : ${r.best} / 5. Avant de tirer, regarde où le gardien laisse de l’espace : le côté éloigné quand tu arrives de côté, le haut quand il est au sol.`;
  } else {
    const r = record(key, stats.hits);
    big = `✅ ${stats.hits} / ${stats.reps}`;
    title = r.isNew ? 'Nouveau record ! 🏆' : stats.reps && stats.hits / stats.reps >= 0.8 ? 'Excellent ! 🧠' : 'Bien joué ! 💪';
    text = `Record : ${r.best} bonnes réponses en 2 minutes. Décide vite, mais regarde bien d’abord.`;
  }
  $('#sum-stars').textContent = big;
  $('#sum-title').textContent = title;
  $('#sum-text').textContent = text;
  G.again = () => startGame(g.id);
  G.sim = null;
  startWarmup();
  showScreen('#summary');
  if (title.includes('record')) sfx.good();
  speak(title);
}

function loadScenario(scn) {
  stopAiming();
  $('#puck-ind').hidden = true;
  G.sim = createSim(scn, G.level, G.hand);
  G.boardTip = false;
  G.evIdx = 0;
  G.seen = new Set();
  G.radar = null;
  G.shown = false;
  world.clearActors();
  world.resetCages();
  world.setStickVisible(true);
  const size = G.level.goalieSize ?? 1;
  G.meshes = G.sim.state.actors.map((a) => world.addActor({ team: a.team, num: a.num, goalie: a.goalie, hand: a.hand, size: a.goalie && !a.team ? size : 1 }));
  // Le palet rebondit sur le gardien qu'on voit, et les cibles montrent ses vrais trous.
  const meshes = new Map(G.sim.state.actors.map((a, i) => [a, G.meshes[i]]));
  G.sim.setBody((a, x, y, z) => meshes.get(a).near(x, y, z));
  // Orientation de départ exacte (ensuite, les joueurs tournent en douceur).
  G.sim.state.actors.forEach((a, i) => (G.meshes[i].mesh.rotation.y = a.face));
  syncRender();
}

function showIntro() {
  const scn = G.queue[G.index];
  if (G.session || G.game) G.mode = scn.mode === 'defense' ? 'defense' : 'attack';
  loadScenario(scn);
  G.phase = 'intro';
  const modeTxt = G.mode === 'defense' ? '🛡️ Défense' : '⚔️ Attaque';
  $('#intro-step').textContent = G.session
    ? `${G.session.plan.title} · ${modeTxt} · Situation ${G.index + 1}`
    : G.game?.id === 'serie'
      ? `🎲 Situations surprises · ${G.level.name} · ${'❤️'.repeat(G.game.lives)}${'🤍'.repeat(3 - G.game.lives)} · réussies : ${G.game.score}`
      : G.game?.id === 'tirs'
        ? `🥅 Tirs au but · ${G.level.name}`
        : `${modeTxt} · ${G.level.name} · Situation ${G.index + 1} / ${G.queue.length}`;
  $('#intro-title').textContent = scn.title;
  if (G.game?.id === 'tirs') {
    $('#intro-title').textContent = '5 tirs face au gardien';
    $('#intro-text').innerHTML = `Le n°${scn.passer.num} te passe le palet dans la zone.<br /><b>Fonce au but et regarde le gardien</b> : à chaque tir, il laisse des espaces différents. Vise une cible <b>verte</b> !`;
    $('#intro-goal').textContent = G.level.id === 'U9' ? '🥅 Objectif : marquer le plus de buts possible.' : '🥅 Attention : un défenseur te poursuit. Ne traîne pas !';
  } else if (scn.mode === 'defense') {
    $('#intro-text').innerHTML = `${scn.mission}<br /><span class="hint">⬇ Tire ton pouce tout droit vers le bas pour patiner à reculons. Double tap pour freiner.</span>`;
    $('#intro-goal').textContent = '🛡️ Objectif : récupérer le palet sans encaisser de but.';
  } else {
    const gg = scn.giveGoTip ? `<br /><span class="hint">🔁 ${scn.giveGoTip}</span>` : '';
    $('#intro-text').innerHTML = scn.passer
      ? `Le n°${scn.passer.num}, devant toi, va te passer le palet.<br /><b>Avant qu’il arrive, repère où sont tes coéquipiers 👀</b>${gg}`
      : `<b>${scn.theme}</b> : tu as déjà le palet.<br />Regarde qui est libre, puis passe, avance ou tire 👀`;
    $('#intro-goal').textContent = '🎯 Objectif : marquer un but avec ton équipe.';
  }
  showScreen('#intro');
}

function beginPlay() {
  unlockAudio();
  G.phase = 'play';
  resetInput();
  $('#hud-level').textContent = `${G.mode === 'defense' ? '🛡️' : '⚔️'} ${G.level.name}`;
  $('#hud-step').textContent = G.session
    ? '⏱️'
    : G.game?.id === 'serie'
      ? `${'❤️'.repeat(G.game.lives)}${'🤍'.repeat(3 - G.game.lives)} · ${G.game.score}`
      : G.game?.id === 'tirs'
        ? shotDots()
        : `${G.index + 1} / ${G.queue.length}`;
  $('#ctl-hint').hidden = G.index > 0;
  $('#ctl-hint').hidden = true;
  showZones(G.index === 0);
  showScreen(null);
  sfx.whistle();
  setAmbience(true);
  if (G.mode === 'defense') {
    setBanner('🛡️ Défends ton but !', 'scan');
    speak('Défends ton but ! Repère tous les attaquants.');
  } else {
    setBanner('👀 Regarde autour de toi !', 'scan');
    speak(G.queue[G.index].passer ? 'Regarde autour de toi avant de recevoir le palet !' : 'Tu as le palet : regarde autour de toi !');
  }
}

// ---------- contrôles ----------
// Le pouce fonctionne comme un joystick autour de l'endroit où il s'est posé :
//   - vers le haut ou sur le côté (jusqu'à ~100°) : on patine et on tourne, d'autant plus que l'angle est grand ;
//   - tiré tout droit vers le bas : on patine à reculons ;
//   - lever le doigt : on glisse en ralentissant ; double tap : on freine.
// L'écran est coupé en deux zones :
//   - paysage : moitié GAUCHE = déplacement (ce joystick), moitié DROITE = vision ;
//   - portrait : moitié BASSE = déplacement, moitié HAUTE = vision.
// La vision tourne la tête sans changer la direction du patinage ; quand on lève le doigt,
// le regard revient vers l'avant. Un swipe rapide vers le haut, dans n'importe quelle zone,
// fait la passe ou le tir.
const LOOK_SENS = 1.3; // glisser sur toute la largeur de l'écran = tourner la tête de 1,3 × le champ de vision
const BACK_PX = 26; // il faut descendre d'au moins 26 px sous le point de départ pour reculer
const SWITCH_MS = 400; // … et y rester 0,4 s (idem pour repartir en avant)
let lookId = null;
let headLook = 0;
const DEG = Math.PI / 180;
const DEAD = 12; // px : petite zone morte autour du point de départ
const input = { skate: false, back: false, brake: false, turn: 0, throttle: 1, head: 0, headAngle: null };
const pointers = new Map();
let skateId = null;
let brakePulse = false;
let lastTap = 0;
const keys = new Set();
const VIEW_KEY = 'tetehaute.vue'; // l'ancienne clé « view » contenait « H » chez tout le monde, choisi ou non

function resetInput() {
  pointers.clear();
  skateId = null;
  lookId = null;
  headLook = 0;
  brakePulse = false;
  keys.clear();
  showStick(null);
}

/** Zone de déplacement : moitié gauche en paysage, moitié basse en portrait. */
function inMoveZone(x, y) {
  const W = canvas.clientWidth;
  const H = canvas.clientHeight;
  return H > W ? y > H / 2 : x < W / 2;
}

function showZones(on) {
  const z = $('#zones');
  z.hidden = !on;
  z.dataset.layout = canvas.clientHeight > canvas.clientWidth ? 'portrait' : 'landscape';
}

/** Angle vers le palet que je n'ai pas (+ = à gauche) ; null si je l'ai, si un coéquipier l'a, ou s'il n'y en a pas à aller chercher. */
function puckAngle() {
  const st = G.sim && G.phase === 'play' && !(G.tuto && !G.tuto.done) ? G.sim.state : null;
  if (!st || st.over || st.puck.owner?.team) return null;
  return wrap(angleTo(st.me, st.puck) - st.me.yaw);
}
const puckBehind = () => Math.abs(puckAngle() ?? 0) > 1.9;

/** Lit le joystick : renvoie la zone et l'angle du pouce (0 = vers le haut, + = à droite). */
function readStick(sp) {
  const last = sp.samples[sp.samples.length - 1];
  const dx = last.x - sp.x0;
  const dy = last.y - sp.y0;
  const r = Math.hypot(dx, dy);
  if (r < DEAD) return { zone: 'push', theta: 0, dx, dy };
  const theta = Math.atan2(dx, -dy);
  // Avant / arrière avec une marge (hystérésis) pour éviter les bascules quand le pouce est sur le côté :
  //  - on passe en marche arrière seulement si le pouce descend nettement sous le point de départ
  //    (plus de BACK_PX, et plus bas que de côté) ;
  //  - on repasse en marche avant dès que le pouce remonte au-dessus du point de départ ;
  //  - entre les deux (pouce sur le côté), on garde le sens en cours.
  //  - et il faut GARDER le pouce dans l'autre sens pendant SWITCH_MS pour changer (un anneau se remplit).
  let back = sp.back || false;
  const wantSwitch = back ? dy < -4 : dy > BACK_PX && dy > Math.abs(dx) * 0.6;
  // Palet perdu derrière soi : « vers le bas » veut dire « va le chercher ». Demi-tour, puis on avance tant que le pouce reste en bas.
  if (sp.flip || (wantSwitch && !back && puckBehind())) {
    sp.flip = dy > -4;
    if (sp.flip) return { zone: 'push', theta, dx, dy, flip: true };
  }
  const now = performance.now();
  let pending = 0;
  if (wantSwitch) {
    if (!sp.switchT) sp.switchT = now;
    pending = Math.min(1, (now - sp.switchT) / SWITCH_MS);
    if (pending >= 1) {
      back = !back;
      sp.switchT = 0;
      pending = 0;
    }
  } else sp.switchT = 0;
  sp.back = back;
  return { zone: back ? 'back' : 'push', theta, dx, dy, pending };
}

function updateInput() {
  const sp = skateId != null ? pointers.get(skateId) : null;
  const st = sp ? readStick(sp) : null;
  input.skate = (st && st.zone === 'push') || keys.has('ArrowUp') || keys.has('w') || keys.has('z');
  input.back = (st && st.zone === 'back') || keys.has('ArrowDown') || keys.has('s');
  input.brake = brakePulse || keys.has('b');
  brakePulse = false;
  // Le pouce demande l'autre sens : il freine tout de suite, au lieu de continuer à pousser jusqu'au changement.
  if (st && st.pending > 0) {
    input.skate = input.back = false;
    input.brake = true;
  }
  // Rotation : on va du côté où le pouce pointe (sim.js : thumbTurn, turnRate).
  let turn = 0;
  if (st && Math.hypot(st.dx, st.dy) >= DEAD) {
    turn = thumbTurn(st.dx, st.dy);
    if (st.zone === 'back') turn = -turn * 0.75; // en reculant : bas-gauche = reculer vers la gauche
  }
  // Demi-tour vers le palet : il freine en pivotant, puis repart.
  const rel = st && st.flip ? puckAngle() : null;
  const pivot = rel !== null && Math.abs(rel) > 0.5;
  if (pivot) {
    turn = -Math.sign(rel);
    if (Math.abs(rel) > 1.2) {
      input.skate = false;
      input.brake = true;
    }
  }
  if (keys.has('ArrowLeft')) turn = -1;
  if (keys.has('ArrowRight')) turn = 1;
  input.turn = turn;
  // Regarder derrière : la vue suit l'angle du pouce (à droite = regard à droite).
  // Vitesse : selon la distance du pouce ; au bord du rond, c'est la vitesse maximale (au clavier aussi).
  input.throttle = sp ? clamp((Math.hypot(st.dx, st.dy) - DEAD) / (RING - DEAD), 0.3, 1) : 1;
  // Vision : tant que le 2e doigt est posé, la tête suit son glissement ; sinon elle revient devant.
  // Doigt posé SANS bouger (0,3 s) : on regarde derrière soi, par-dessus l'épaule du côté du doigt
  // (gauche de la zone de vision = épaule gauche). Dès qu'on glisse, on reprend la main.
  const lp = lookId != null ? pointers.get(lookId) : null;
  const now = performance.now();
  if (lp && lp.maxR < 14 && now - lp.t0 > 300) {
    const W = canvas.clientWidth;
    const mid = canvas.clientHeight > W ? W / 2 : W * 0.75;
    const target = (lp.x0 < mid ? 1 : -1) * Math.PI;
    const dt = Math.min(0.1, (now - (lp.holdT || now)) / 1000);
    lp.holdT = now;
    headLook += clamp(target - headLook, -9 * dt, 9 * dt); // ≈ 180° en un tiers de seconde
  }
  input.headAngle = lookId != null ? headLook : null;
  input.turnBoost = pivot ? 1.4 : 1;
  input.head = 0;
  showStick(sp, st);
}

/** Petit repère visuel sous le pouce : anneau au point de départ, bouton qui suit le doigt. */
function showStick(sp, st) {
  const el = $('#stick');
  if (!sp) {
    el.hidden = true;
    return;
  }
  el.hidden = false;
  el.style.left = `${sp.x0}px`;
  el.style.top = `${sp.y0}px`;
  const r = Math.hypot(st.dx, st.dy) || 1;
  const k = Math.min(1, RING / r);
  $('#stick-knob').style.transform = `translate(${st.dx * k}px, ${st.dy * k}px)`;
  el.dataset.zone = st.zone;
  // Anneau de progression pendant le changement de sens
  el.style.setProperty('--pending', `${Math.round((st.pending || 0) * 360)}deg`);
  el.dataset.pending = st.pending > 0 ? (st.zone === 'back' ? 'fwd' : 'back') : '';
  $('#stick-knob').textContent = st.zone === 'back' ? '⬇' : '';
}

canvas.addEventListener('pointerdown', (e) => {
  if (G.phase !== 'play') return;
  e.preventDefault();
  const now = performance.now();
  const p = { x0: e.clientX, y0: e.clientY, t0: now, maxR: 0, samples: [{ t: now, x: e.clientX, y: e.clientY }] };
  pointers.set(e.pointerId, p);
  if (inMoveZone(e.clientX, e.clientY)) {
    if (skateId == null) skateId = e.pointerId;
  } else if (lookId == null) {
    lookId = e.pointerId;
    headLook = G.sim ? G.sim.state.me.head : 0;
  }
  try {
    canvas.setPointerCapture(e.pointerId);
  } catch {
    /* pointeur synthétique */
  }
  $('#ctl-hint').hidden = true;
  showZones(false);
});

canvas.addEventListener('pointermove', (e) => {
  const p = pointers.get(e.pointerId);
  if (!p) return;
  const now = performance.now();
  const prev = p.samples[p.samples.length - 1];
  if (e.pointerId === lookId && G.phase === 'play') {
    // Glisser à droite = regarder à droite (jusqu'à presque derrière soi).
    headLook = clamp(headLook - ((e.clientX - prev.x) / canvas.clientWidth) * world.getHfov() * LOOK_SENS, -2.9, 2.9);
  }
  p.samples.push({ t: now, x: e.clientX, y: e.clientY });
  p.maxR = Math.max(p.maxR, Math.hypot(e.clientX - p.x0, e.clientY - p.y0));
  while (p.samples.length > 2 && now - p.samples[0].t > 400) p.samples.shift();
});

function endPointer(e, isUp) {
  const p = pointers.get(e.pointerId);
  if (!p) return;
  pointers.delete(e.pointerId);
  if (isUp) {
    const now = performance.now();
    p.samples.push({ t: now, x: e.clientX, y: e.clientY });
    const flicked = tryFlick(p);
    // Double tap (deux touches brèves au même endroit) : freinage.
    const isTap = !flicked && now - p.t0 < 250 && p.maxR < 14;
    if (isTap) {
      if (now - lastTap < 380) {
        brakePulse = true;
        if (G.tuto) G.tuto.braked = true;
        lastTap = 0;
      } else lastTap = now;
    }
  }
  if (e.pointerId === lookId) lookId = null;
  // Le doigt de déplacement levé : le prochain doigt posé reprendra le déplacement
  // (le doigt de vision encore posé reste la vision).
  if (e.pointerId === skateId) skateId = null;
}
canvas.addEventListener('pointerup', (e) => endPointer(e, true));
canvas.addEventListener('pointercancel', (e) => endPointer(e, false));

/** Un swipe rapide vers le haut lâche le palet : la direction donne la visée, la vitesse donne la force. */
function tryFlick(p) {
  if (G.phase !== 'play' || !G.sim) return false;
  const st = G.sim.state;
  if (st.puck.owner !== st.me) return false;
  const S = p.samples;
  // On ignore une petite pause du doigt juste avant de le lever.
  let endIdx = S.length - 1;
  while (endIdx > 0 && Math.hypot(S[endIdx].x - S[endIdx - 1].x, S[endIdx].y - S[endIdx - 1].y) < 3) endIdx--;
  const e = S[endIdx];
  if (S[S.length - 1].t - e.t > 180) return false;
  let s0 = S[0];
  for (const q of S) {
    if (e.t - q.t <= 220) {
      s0 = q;
      break;
    }
  }
  const dt = Math.max(16, e.t - s0.t);
  const dx = e.x - s0.x;
  const dy = e.y - s0.y; // négatif = vers le haut
  if (-dy < 30 || -dy < Math.abs(dx) * 0.25) return false;
  const H = canvas.clientHeight;
  const speed = ((Math.hypot(dx, dy) / dt) * 1000) / H; // en hauteurs d'écran par seconde
  if (speed < 0.9) return false;
  const power = clamp((speed - 0.9) / 4.5, 0, 1);

  // Seule la DIRECTION du swipe compte (pas l'endroit où le doigt s'est posé) :
  // tout droit vers le haut = droit devant (là où l'on regarde), penché à droite = vers la droite.
  const me = st.me;
  const swipeAngle = Math.atan2(dx, -dy); // 0 = vers le haut, + = vers la droite
  const aim = me.yaw + me.head - clamp(swipeAngle, -1.3, 1.3) * 0.9;

  if (G.radar == null) G.radar = allSeen();
  // Swipe long (plus de 60 % de la hauteur de l'écran) : passe levée, au-dessus des crosses.
  const lifted = p.y0 - e.y > 0.6 * H;
  // Swipe vers le but (même long) : la cage apparaît, le jeu ralentit, et on choisit où tirer.
  if (G.sim.wouldShoot(aim) && G.sim.canAim()) {
    startAiming(aim, power);
    return true;
  }
  const info = G.sim.release(aim, power, { lifted });
  if (!info) return false;
  sfx.puck();
  if (info.lifted) setBanner('🪂 Passe levée !', 'info');
  return true;
}

/** Geste de la crosse : coup droit = balayage vers le côté du coup droit, revers = vers l'autre côté. */

// ---------- cage et cibles de tir ----------
// Quand on swipe vers le but, le jeu passe au ralenti et la cage apparaît avec 5 cibles :
// vertes si elles sont libres, rouges si le gardien les couvre (selon sa position, sa posture,
// et la taille du gardien selon la catégorie). On a un temps limité (selon la catégorie) pour
// toucher une cible. Trop tard : le tir part là où on a swipé, sans aide.
// En U13, la cage est vue DEPUIS LA PALETTE : de côté, elle paraît plus étroite.
const AIM_SLOWMO = 0.3; // réglé par catégorie (aimSlow) : on continue de glisser, l'angle et les trous changent
const NET = { x: 0, z: 26 }; // but attaqué

function shotPanelVisible() {
  if (!G.aiming || G.phase !== 'play' || !G.sim) return false;
  const st = G.sim.state;
  return st.puck.owner === st.me && !st.over;
}

function startAiming(aim, power) {
  G.aiming = { aim, power, t: 0, max: G.level.shotTime ?? 2 };
  const panel = $('#shot-panel');
  panel.style.setProperty('--target', `${G.level.targetSize ?? 44}px`);
  for (const b of document.querySelectorAll('.zone-btn')) b.classList.remove('open');
  $('#banner').hidden = true;
  $('#shot-title').textContent = G.level.stickAngle ? '🏒 Vue depuis ta crosse : choisis vite !' : '🎯 Choisis où tirer !';
  sfx.whistle();
}

function stopAiming() {
  G.aiming = null;
  $('#shot-panel').hidden = true;
}

function aimTimeout(text = '⏱️ Trop tard pour viser : tir au hasard !') {
  const a = G.aiming;
  stopAiming();
  if (!G.sim) return;
  const info = G.sim.release(a.aim, a.power);
  if (!info) return;
  sfx.puck();
  setBanner(text, 'info');
}

function drawShotPanel() {
  const panel = $('#shot-panel');
  const show = shotPanelVisible();
  panel.hidden = !show;
  if (!show) {
    world.setCage(null);
    return;
  }
  const zones = G.sim.zones();
  const cv = $('#shot-view');
  const W = cv.clientWidth;
  const H = cv.clientHeight;
  // Vue de face de la cage : 1,83 m × 1,22 m ; la gauche du tireur (x positif) est à gauche.
  const sc = Math.min((W - 16) / 1.83, (H - 14) / 1.22);
  // U13 : vue depuis la palette. De côté, la cage paraît plus étroite (angle de tir réel).
  const st = G.sim.state;
  const from = G.sim.blade(st.me);
  // De côté, la cage paraît plus étroite : moins marqué chez les petits, pour garder des cibles faciles à toucher.
  const squeeze = Math.max(G.level.stickAngle ? 0.35 : 0.62, Math.abs(NET.z - from.z) / (Math.hypot(NET.x - from.x, NET.z - from.z) || 1));
  if (squeeze < 0.72 && !G.aiming.warned) {
    G.aiming.warned = true;
    $('#shot-title').textContent = '📐 L’angle se ferme : tire vite !';
  }
  const cx = W / 2;
  const by = H - 6;
  const X = (x) => cx - x * sc * squeeze;
  const Y = (y) => by - y * sc;
  // La vraie cage et le vrai gardien, vus depuis la palette : ce qu'on voit libre l'est vraiment.
  world.setCage({ from, box: cv.getBoundingClientRect(), left: cx / (sc * squeeze), right: (cx - W) / (sc * squeeze), top: by / sc, bottom: (by - H) / sc });
  // Cibles (boutons placés sur la cage)
  // Compte à rebours
  $('#shot-timer-fill').style.transform = `scaleX(${Math.max(0, 1 - G.aiming.t / G.aiming.max)})`;
  // U13 : la crosse est-elle orientée vers le but ?
  const tip = $('#shot-stick');
  tip.hidden = !G.level.stickAngle;
  if (G.level.stickAngle) {
    const off = G.sim.stickOffset(angleTo(from, NET));
    tip.textContent = off > 0.5 ? '⚠️ Ton regard est sur le but, mais pas ta crosse : tir imprécis' : '✅ Crosse orientée vers le but';
    tip.dataset.ok = off > 0.5 ? '0' : '1';
  }
  for (const z of zones) {
    const b = panel.querySelector(`[data-zone="${z.id}"]`);
    b.style.left = `${X(z.aimX ?? z.x)}px`;
    b.style.top = `${Y(z.y)}px`;
    // Un trou qui frôle la taille du palet clignoterait : il s'allume quand il est franchement ouvert, et reste vert jusqu'à sa fermeture.
    const lit = z.open && (G.aiming.t < 0.1 || z.room > 0.3 || b.classList.contains('open'));
    b.classList.toggle('open', lit);
    b.classList.toggle('closing', lit && z.room < 0.55);
    b.style.setProperty('--room', z.open ? (0.62 + 0.38 * z.room).toFixed(2) : 0.72);
  }
}

for (const b of document.querySelectorAll('.zone-btn')) {
  b.addEventListener('pointerdown', (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (!shotPanelVisible()) return;
    if (G.radar == null) G.radar = allSeen();
    const power = G.aiming.power;
    stopAiming();
    const info = G.sim.release(0, Math.max(0.5, power), { zone: b.dataset.zone });
    if (!info) return;
    sfx.puck();
  });
}

// Clavier (pratique pour tester sur ordinateur) : flèches, B pour freiner, espace pour tirer tout droit.
window.addEventListener('keydown', (e) => {
  if (G.phase !== 'play') return;
  keys.add(e.key.length === 1 ? e.key.toLowerCase() : e.key);
  if (e.key === ' ' && G.sim) {
    if (G.radar == null) G.radar = allSeen();
    if (G.sim.release(G.sim.state.me.yaw + G.sim.state.me.head, 0.7)) sfx.puck();
  }
});
window.addEventListener('keyup', (e) => keys.delete(e.key.length === 1 ? e.key.toLowerCase() : e.key));

// ---------- « Radar » : a-t-il vu ses coéquipiers avant de jouer le palet ? ----------
function trackSeen() {
  const st = G.sim.state;
  const view = st.me.yaw + st.me.head;
  const half = (world.getHfov() / 2) * 0.9;
  for (const a of watched()) {
    if (Math.abs(wrap(angleTo(st.me, a) - view)) < half) G.seen.add(a.num);
  }
}
/** Joueurs à repérer : les coéquipiers en attaque, les attaquants adverses en défense. */
function watched() {
  const st = G.sim.state;
  return st.actors.filter((a) => !a.goalie && (st.defense ? !a.team : a.team && a.role !== 'passer'));
}
function allSeen() {
  return watched().every((a) => G.seen.has(a.num));
}

// ---------- événements de la simulation ----------
function handleEvents() {
  const st = G.sim.state;
  while (G.evIdx < st.events.length) {
    const ev = st.events[G.evIdx++];
    if ((ev.type === 'oppPass' || ev.type === 'oppShot') && G.radar == null) G.radar = allSeen();
    if (ev.type === 'oppPass' || ev.type === 'oppShot') sfx.puck();
    else if (ev.type === 'call') sfx.call();
    else if (ev.type === 'pass' && st.passer && ev.from === st.passer.num && !st.received) {
      sfx.puck();
    } else if (ev.type === 'receive' && !st.defense) {
      sfx.puck();
      if (st.releases.length === 0) {
        // Du temps et de l'espace vers la cage ? On l'encourage à avancer.
        const ev0 = evaluate({ me: st.me, teammates: st.actors.filter((a) => a.team && !a.goalie), opponents: st.actors.filter((a) => !a.team).map((a) => ({ x: a.x, z: a.z, goalie: a.goalie })) });
        if (ev0.options.some((o) => o.type === 'skate' && o.reason === 'space')) {
          setBanner('⛸️ De l’espace : patine !', 'decide');
          speak('Tu as de l’espace, patine !');
        } else {
          setBanner('👉 À toi !', 'decide');
          speak('À toi !');
        }
      }
    } else if (ev.type === 'mateReceive' && st.scn.giveGo && st.lastPassFromMe === ev.num && !st.returned) {
      sfx.puck();
      setBanner('🔁 Démarque-toi : il peut te la rendre !', 'scan');
    } else if ((ev.type === 'pass' && ev.giveGo) || ev.type === 'mateReceive' || ev.type === 'mateShot') sfx.puck();
    else if (ev.type === 'bounce') {
      if (ev.kind === 'post') sfx.post(ev.impact);
      else if (ev.kind === 'board') sfx.board(ev.impact);
      else if (ev.kind === 'net') sfx.net();
      else if (ev.kind === 'body' || ev.kind === 'player') sfx.body(ev.impact);
    } else if (ev.type === 'post') {
      setBanner('🔔 Poteau ! Le palet revient en jeu', 'decide');
    } else if (ev.type === 'rebound') {
      sfx.pad(12);
      setBanner('🧤 Rebond ! Le palet est libre', 'decide');
    } else if (ev.type === 'lift') {
      if (ev.ok) {
        setBanner('🏒 Crosse levée ! Prends le palet !', 'decide');
        sfx.puck();
      } else if (ev.why === 'far') setBanner('Trop loin : colle-toi à lui pour lever sa crosse', 'info');
      else setBanner('Lève la crosse du joueur qui a le palet', 'info');
    } else if (ev.type === 'contact') {
      setBanner(ev.kind === 'pin' ? '🧱 Coincé à la bande ! Prends le palet !' : '💪 Contact ! Prends le palet !', 'decide');
      sfx.cheer();
    } else if (ev.type === 'feint') {
      setBanner('⚡ Feinte !', 'decide');
      sfx.good();
    } else if (ev.type === 'over') onOver(ev.over);
  }
}

const OUTCOMES = {
  goal: '🚨 BUT !',
  save: '🧤 Arrêt du gardien !',
  wide: '↗️ À côté !',
  intercept: '✋ Interception !',
  blocked: '🛡️ Tir bloqué !',
  stolen: '😬 Palet perdu !',
  mateStolen: '😬 Palet perdu !',
  lost: '😬 Palet perdu !',
  time: '⏱️ Temps écoulé !',
  offside: '🚩 Hors-jeu !',
  penalty: '🚨 Pénalité !',
  recovered: '💪 Palet récupéré !',
  goalAgainst: '😬 But encaissé !',
  saveUs: '🧤 Arrêt de ton gardien !',
  wideAgainst: '😅 Tir à côté !',
};

function onOver(over) {
  if (G.radar == null) G.radar = allSeen();
  if (over.type === 'goal') {
    flash('BUT ! 🚨');
    sfx.horn();
  } else if (over.type === 'recovered') {
    flash('💪 Récupéré !');
    sfx.good();
  } else {
    setBanner(OUTCOMES[over.type] || 'Fin', 'info');
    if (over.type === 'save') sfx.ooh();
    if (over.type === 'penalty') sfx.whistle();
    sfx.bad();
  }
}

// ---------- résultat ----------
function outcomeText(st) {
  const o = st.over;
  const n = o.num ?? '';
  switch (o.type) {
    case 'goal':
      if (o.scorer && o.scorer.isMe && st.returned) return ['🚨 BUT sur une une-deux ! Bien démarqué.', ''];
      if (o.scorer && o.scorer.isMe) return ['🚨 BUT ! Tu as marqué.', ''];
      if (o.scorer && o.scorer.num === st.lastPassFromMe) return [`🚨 BUT du n°${o.scorer.num} sur ta passe !`, ''];
      return ['🚨 BUT de ton équipe !', ''];
    case 'save':
      if (o.part === 'poke') return ['🧤 Le gardien t’a piqué le palet.', 'Tire ou feinte avant d’arriver sur lui : garde au moins deux longueurs de crosse.'];
      return ['🧤 Arrêt du gardien.', 'Vise un coin loin du gardien, ou fais une passe pour le faire bouger.'];
    case 'wide':
      return ['↗️ Tir à côté du but.', 'Swipe bien en direction du but.'];
    case 'intercept':
      return ['✋ Passe interceptée.', 'Avant de passer, vérifie qu’aucun adversaire n’est sur la ligne de passe.'];
    case 'blocked':
      return ['🛡️ Tir bloqué par un adversaire.', 'Décale-toi pour avoir le but en face de toi, sans adversaire devant.'];
    case 'stolen':
      return ['😬 Le défenseur t’a pris le palet.', 'Quand un adversaire arrive sur toi, passe le palet ou éloigne-toi avec.'];
    case 'mateStolen':
      return [`😬 Le n°${n} s’est fait prendre le palet.`, ''];
    case 'time':
      return ['⏱️ Temps écoulé.', 'Il faut jouer plus vite : regarde, décide, joue !'];
    case 'offside':
      return [
        o.isMe ? '🚩 Hors-jeu : tu étais dans la zone avant le palet.' : `🚩 Hors-jeu : le n°${o.num} était dans la zone avant le palet.`,
        'Règle du hors-jeu : un attaquant ne doit pas entrer dans la zone offensive (après la ligne bleue) avant le palet. Attends-le à la ligne, ou entre en même temps que lui.',
      ];
    default:
      return ['😬 Palet perdu.', ''];
  }
}

const DUTY_TEXT = {
  goalside: 'Ta mission : rester entre le porteur et ton but.',
  lane: (n) => `Ta mission : couper la passe vers le n°${n}.`,
  mark: (n) => `Ta mission : marquer le n°${n}, entre lui et ton but.`,
};

function defenseOutcome(o) {
  switch (o.type) {
    case 'recovered':
      if (o.how === 'poke') return ['💪 Tu as piqué le palet avec ta crosse !', ''];
      if (o.how === 'lift') return ['🏒 Crosse levée ! Tu lui as soulevé la crosse et récupéré le palet.', ''];
      if (o.how === 'pin') return ['🧱 Coincé contre la bande ! Contact propre, palet récupéré : c’est LE geste du défenseur.', ''];
      if (o.how === 'contact') return ['💪 Contact d’épaule propre : il a perdu le palet, tu l’as pris.', ''];
      if (o.how === 'intercept') return ['✋ Interception ! Tu as coupé la passe.', ''];
      if (o.how === 'block') return ['🛡️ Tir bloqué ! Bravo pour le courage.', ''];
      if (o.how === 'mate') return [`🤝 Ton coéquipier n°${o.num} a récupéré le palet.`, ''];
      return ['💪 Palet récupéré !', ''];
    case 'goalAgainst':
      return ['😬 But encaissé.', 'Regarde le schéma : le rond vert montre où tu aurais dû être.'];
    case 'saveUs':
      return ['🧤 Ton gardien a arrêté le tir.', 'Pas de but, mais essaie de récupérer le palet avant le tir.'];
    case 'wideAgainst':
      return ['😅 L’attaquant a tiré à côté.', 'Essaie de récupérer le palet avant le tir.'];
    case 'time':
      return ['⏱️ Tu as tenu jusqu’au bout !', ''];
    case 'offside':
      return ['🚩 Hors-jeu de l’adversaire : l’action est arrêtée.', ''];
    case 'penalty':
      if (o.kind === 'boardsBehind') return ['🚨 Pénalité : poussé dans le dos contre la bande !', 'C’est le geste le plus dangereux au hockey. Arrive à CÔTÉ de lui, épaule contre épaule, pour le coincer à la bande.'];
      if (o.kind === 'behind') return ['🚨 Pénalité : contact par derrière !', 'Ne le touche jamais dans le dos. Rattrape-le, mets-toi à côté de lui, et lève sa crosse.'];
      return ['🚨 Pénalité : charge !', 'Tu lui as foncé dessus à pleine vitesse. Ralentis avant le contact : épaule contre épaule, le long de la bande.'];
    default:
      return ['Fin de l’action.', ''];
  }
}

function showDefenseResult() {
  const st = G.sim.state;
  const o = st.over;
  const radar = !!G.radar;
  const ratio = st.dutyT > 0 ? st.dutyOkT / st.dutyT : 0;
  const ownAction = o.type === 'recovered' && ['poke', 'intercept', 'block', 'lift', 'pin', 'contact'].includes(o.how);
  const placement = ratio >= 0.55 || ownAction;
  // Le gardien qui arrête le tir ne compte pas : c'est au joueur de récupérer le palet.
  const zero = o.type === 'recovered' || o.type === 'time' || o.type === 'offside';
  const stars = [radar, placement, zero].filter(Boolean).length;
  G.results[G.index] = stars;

  const titles = ['Oups !', 'Presque !', 'Bien joué !', 'Génial !'];
  $('#res-stars').textContent = '★'.repeat(stars) + '☆'.repeat(3 - stars);
  $('#res-title').textContent = titles[stars];
  $('#chip-radar').classList.toggle('on', radar);
  $('#chip-decision').textContent = '📍 Placement';
  $('#chip-decision').classList.toggle('on', placement);
  $('#chip-goal').textContent = '💪 Récupéré';
  $('#chip-goal').classList.toggle('on', zero);

  const [outcome, tip] = defenseOutcome(o);
  $('#res-outcome').textContent = outcome;
  const [kind, num] = String(st.scn.duty).split(':');
  const duty = typeof DUTY_TEXT[kind] === 'function' ? DUTY_TEXT[kind](num) : DUTY_TEXT[kind];
  const pct = Math.round(ratio * 100);
  $('#res-decision').textContent = `${placement ? '✅' : '❌'} ${duty} Tu étais bien placé ${pct} % du temps.`;
  const best = $('#res-best');
  best.hidden = !tip;
  best.textContent = tip ? `💡 ${tip}` : '';
  $('#res-backhand').hidden = true;
  $('#res-radar').textContent = radar
    ? '👀 Tête haute ! Tu avais repéré tous les attaquants.'
    : '👀 Repère tous les attaquants dès le début : tourne-toi pour les voir.';
  $('#res-radar').className = radar ? 'ok' : 'warn';
  $('#res-lesson').textContent = st.scn.lesson;
  $('#legend-best').textContent = '◯ bonne place';
  $('#btn-next').textContent = nextLabel();
  showScreen('#result');
  drawReplay($('#res-diagram'), st, null);
  speak(`${titles[stars]} ${outcome}`);
}

function showResult() {
  G.shown = true;
  G.phase = 'result';
  const st = G.sim.state;
  if (st.defense) return showDefenseResult();
  $('#chip-decision').textContent = '🧠 Décision';
  $('#chip-goal').textContent = '🥅 But';
  $('#legend-best').textContent = '━ meilleure option';
  const rel = st.releases[st.releases.length - 1] || null;
  const radar = !!G.radar;
  const decision = !!rel && rel.grade === 2;
  const goal = st.over.type === 'goal';
  const stars = [radar, decision, goal].filter(Boolean).length;
  G.results[G.index] = stars;

  const titles = ['Oups !', 'Presque !', 'Bien joué !', 'Génial !'];
  $('#res-stars').textContent = '★'.repeat(stars) + '☆'.repeat(3 - stars);
  $('#res-title').textContent = titles[stars];
  $('#chip-radar').classList.toggle('on', radar);
  $('#chip-decision').classList.toggle('on', decision);
  $('#chip-goal').classList.toggle('on', goal);

  let [outcome, tip] = outcomeText(st);
  $('#res-outcome').textContent = outcome + (st.tooHard ? ' Ta passe était trop forte pour être contrôlée.' : '');

  const best = $('#res-best');
  best.hidden = true;
  if (rel) {
    const icon = rel.grade === 2 ? '✅' : rel.grade === 1 ? '👍' : '❌';
    const what = rel.chosen.type === 'nowhere' ? 'une passe dans le vide' : describeOption(rel.chosen);
    const why = rel.chosen.type === 'nowhere' ? 'Il n’y avait personne dans cette direction.' : explain(rel.chosen);
    $('#res-decision').textContent = `${icon} Ta décision : ${what}. ${why}`;
    if (rel.chosen.key !== rel.ev.best.key) {
      best.hidden = false;
      best.textContent = `💡 Meilleure option à ce moment-là : ${describeOption(rel.ev.best)}. ${explain(rel.ev.best)}`;
    }
  } else {
    $('#res-decision').textContent = '❌ Tu n’as ni passé ni tiré.';
  }
  if (rel && rel.isShot && rel.zone) {
    const g = rel.goaliePost ? 'Le gardien était collé à son poteau (angle fermé : vise le haut du côté éloigné)' : rel.goalieButterfly ? 'Le gardien était en papillon (au sol)' : 'Le gardien était debout';
    if (rel.offAxisBad) tip = `Tu regardais le but, mais ta crosse et ton corps n'étaient pas tournés vers lui : le tir part de la palette, dans l'axe de la crosse. Oriente-toi vers la cible avant de tirer.`;
    else if (!rel.zoneOpen) tip = `${g} et couvrait la zone « ${rel.zoneLabel} » : vise une cible verte.`;
    else if (st.over.type === 'goal') tip = `${g} : la zone « ${rel.zoneLabel} » était libre. Bien visé !`;
    else if (st.over.type === 'save') tip = `La zone « ${rel.zoneLabel} » était libre, mais le gardien a eu le temps de se déplacer : tire plus vite, dès que la cible est verte.`;
    else if (st.over.type === 'wide') tip = `La zone « ${rel.zoneLabel} » était libre, mais le tir est parti à côté : tire un peu moins fort pour être plus précis.`;
  }
  if (tip && best.hidden) {
    best.hidden = false;
    best.textContent = `💡 ${tip}`;
  }
  const bh = $('#res-backhand');
  bh.hidden = !(rel && rel.backhand);
  if (rel && rel.backhand) {
    bh.textContent = `🏒 C’était un revers (ta palette est ${G.hand === 'L' ? 'à gauche' : 'à droite'}) : moins fort et moins précis. Quand tu peux, oriente-toi pour passer en coup droit.`;
  }
  $('#res-radar').textContent = radar
    ? '👀 Tête haute ! Tu avais repéré tous tes coéquipiers avant de jouer le palet.'
    : '👀 Avant de jouer le palet, tourne-toi pour repérer tous tes coéquipiers.';
  $('#res-radar').className = radar ? 'ok' : 'warn';
  $('#res-lesson').textContent = st.scn.lesson;
  $('#btn-next').textContent = nextLabel();
  showScreen('#result');
  drawReplay($('#res-diagram'), st, rel);
  speak(`${titles[stars]} ${outcome}`);
}

function nextLabel() {
  if (G.game?.id === 'serie') {
    const lives = G.game.lives - ((G.results[G.index] || 0) >= 2 ? 0 : 1);
    return lives <= 0 ? 'Fin de la série ▶' : `Suivant ▶ ${'❤️'.repeat(lives)}${'🤍'.repeat(3 - lives)}`;
  }
  return G.index + 1 < G.queue.length ? 'Suivant ▶' : 'Résultats ▶';
}

function next() {
  if (G.session && G.session.live) {
    const L = G.session.live;
    if (performance.now() >= L.endAt) {
      G.session.stats.live = { situations: G.results.length, stars: G.results.reduce((a, b) => a + (b || 0), 0) };
      nextSegment();
      return;
    }
    G.index += 1;
    if (G.index >= G.queue.length) G.queue.push(...liveQueue(L.mode, 6));
    showIntro();
    return;
  }
  if (G.game && G.game.id === 'serie') {
    const g = G.game;
    if ((G.results[G.index] || 0) >= 2) g.score += 1;
    else g.lives -= 1;
    if (g.lives <= 0) return showGameSummary();
    G.index += 1;
    if (G.index >= G.queue.length) G.queue.push(...liveQueue('mixed', 6));
    showIntro();
    return;
  }
  G.index += 1;
  if (G.index < G.queue.length) showIntro();
  else showSummary();
}

function showSummary() {
  G.phase = 'summary';
  const total = G.results.reduce((a, b) => a + (b || 0), 0);
  const max = G.queue.length * 3;
  const store = load(STORE_KEY, { best: {} });
  store.best = store.best || {};
  const key = bestKey(G.mode, G.level.id);
  store.best[key] = Math.max(store.best[key] || 0, total);
  save(STORE_KEY, store);
  const r = total / max;
  $('#sum-stars').textContent = `⭐ ${total} / ${max}`;
  $('#sum-title').textContent = r >= 0.85 ? 'Champion ! 🏆' : r >= 0.5 ? 'Belle présence ! 💪' : 'Continue, tu progresses ! 🙂';
  $('#sum-text').textContent =
    r >= 0.85
      ? 'Tu joues la tête haute et tu prends les bonnes décisions. Essaie la catégorie suivante !'
      : G.mode === 'defense'
        ? 'Rejoue pour gagner plus d’étoiles : repère tous les attaquants et place-toi entre eux et ton but.'
        : 'Rejoue pour gagner plus d’étoiles : repère tes coéquipiers avant de recevoir le palet.';
  showScreen('#summary');
  speak($('#sum-title').textContent);
}

// ---------- interface ----------
function setBanner(text, kind) {
  // Pendant le tutoriel, l'encadré du tuto donne les consignes : on ne garde que les petits messages.
  if (G.tuto && !G.tuto.done && kind !== 'info') return;
  const b = $('#banner');
  b.textContent = text;
  b.dataset.kind = kind;
  b.hidden = !text;
  clearTimeout(setBanner.timer);
  if (text) setBanner.timer = setTimeout(() => (b.hidden = true), 1600);
}

function flash(text) {
  const f = $('#flash');
  f.textContent = text;
  f.classList.remove('show');
  void f.offsetWidth;
  f.classList.add('show');
}

/**
 * Ce que fait un joueur en ce moment, vu depuis son propre corps, pour l'animer : palet porté ou qui
 * arrive (la crosse va vers lui), palet adverse à portée (il tend la crosse), armé et frappe.
 */
function motionOf(a, st, yaw) {
  const p = st.puck;
  const side = (a.isMe ? G.hand : a.hand) === 'L' ? -1 : 1;
  const m = { vx: a.vx, vz: a.vz, t: st.t + st.overT, stun: a.stunT || 0, load: a.load || 0, carry: p.owner === a, puck: null, strike: null };
  if (a.strike) {
    const t = m.t - a.strike.t;
    if (t < 0.7) m.strike = { ...a.strike, t, aim: a.strike.aim * side };
  }
  if (a.goalie) {
    // Ce que montre le gardien est ce que le jeu calcule : mitaine et bouclier hauts ou bas, jambières écartées.
    const g = a.style || {};
    m.keeper = { gloveHigh: +(g.gloveHigh || 0), blockerHigh: +(g.blockerHigh || 0), five: +(g.five || 0), padWide: +(g.padWide || 0), stick: +(g.stick || 0), save: null, look: 0, ready: 1, post: 0 };
    const c = Math.cos(yaw);
    const n = Math.sin(yaw);
    const local = (x, z) => [((x - a.x) * c - (z - a.z) * n) * side, (x - a.x) * n + (z - a.z) * c];
    const [lx, lz] = local(p.x, p.z);
    m.keeper.look = Math.atan2(-lx, Math.max(0.3, lz)); // il suit le palet des yeux
    // palet loin : il reste haut et détendu ; un tir menace : il descend et écarte les patins
    m.keeper.ready = p.shot || (p.owner && p.owner.load > 0) ? 1 : Math.max(0, Math.min(1, (17 - Math.hypot(p.x - a.x, p.z - a.z)) / 6));
    m.keeper.post = a.post ? -a.post * Math.sign(c) : 0; // poteau à sa droite (+1) ou à sa gauche (-1)
    if (p.owner === a) m.keeper.save = a.saving = { x: lx, y: p.y, z: lz }; // il l'a : il reste dessus
    else if (p.owner || (p.shot && a.savingT !== p.releaseT)) a.saving = null;
    else if (p.shot) {
      const vl = p.vx * n + p.vz * c; // vitesse vers lui (négative quand le palet approche)
      const tt = vl < -4 ? (lz - 0.4) / -vl : -1;
      if (tt > 0 && !st.over) {
        const lat = (p.vx * c - p.vz * n) * side;
        a.saving = { x: lx + lat * tt, y: Math.max(0.05, p.y + p.vy * tt - 4.9 * tt * tt), z: 0.4 };
      }
    }
    a.savingT = p.releaseT;
    // Il lui faut le temps de lire le tir (il s'y prépare) : de près, sa main ou sa jambe part trop tard. Battu ou non, il va au bout de son geste.
    const since = m.t - p.releaseT;
    m.keeper.act = p.owner === a || since > (a.team ? 0.6 : G.level.goalieHands);
    if (p.owner !== a && since > 0.12) m.keeper.save = a.saving;
    m.keeper.beaten = !!st.over && st.over.type === (a.team ? 'goalAgainst' : 'goal') && st.overT > 0.6;
    return m;
  }
  const dx = p.x - a.x;
  const dz = p.z - a.z;
  const d = Math.hypot(dx, dz);
  const lz = dx * Math.sin(yaw) + dz * Math.cos(yaw);
  const coming = !p.owner && p.y < 0.4 && d < 2.8 && !(p.releasedBy === a && t0(m, p) < 0.5) && (p.vx - a.vx) * dx + (p.vz - a.vz) * dz < 0;
  const check = p.owner && p.owner !== a && !p.owner.team === !!a.team && d < 2.1;
  if (m.carry || ((coming || check) && lz > -0.1)) m.puck = { x: (dx * Math.cos(yaw) - dz * Math.sin(yaw)) * side, z: lz };
  return m;
}
const t0 = (m, p) => m.t - p.releaseT;

/** Mon tir vole vers la cage : un peu de ralenti, plus fort quand il arrive au gardien et entre. */
function shotSlow() {
  const st = G.sim.state;
  const p = st.puck;
  if (st.over) return st.over.type === 'goal' && st.overT < 0.25 ? 0.3 : 1;
  if (!p.shot || p.owner || p.releasedBy !== st.me || p.vz < 4) return 1;
  return GOAL_Z - p.z < 2.5 ? 0.35 : 0.75;
}

/** De quel côté regarder la cage pendant mon tir et après un but (null : vue normale). */
function shotSide() {
  const st = G.sim.state;
  const p = st.puck;
  const goal = st.over && st.over.type === 'goal';
  const done = goal || (st.over && st.over.type === 'save' && G.shotSide);
  if (!done && shotSlow() === 1) G.shotSide = null;
  else if (!G.shotSide) {
    const x = goal ? p.x : p.x + (p.vx * (GOAL_Z - p.z)) / p.vz;
    const legs = Math.abs(x) < 0.3; // entre les jambes : de plus en côté, sinon le gardien cache le palet derrière lui
    G.shotSide = { legs, side: Math.sign(legs ? st.me.x : x) || 1, from: Math.min(p.z, GOAL_Z - 2), near: 0 };
  }
  // La caméra avance avec le palet, toujours derrière lui.
  const S = G.shotSide;
  const g = st.over && st.over.type === 'save' && st.actors.find((a) => a.goalie && !a.team);
  if (S) S.stop = g ? { x: g.x + clamp((p.x - g.x) / 2, -0.25, 0.25), z: g.z - 0.2 } : null;
  if (S) S.near = done ? 1 : Math.max(S.near, clamp((p.z - S.from) / (GOAL_Z - 1 - S.from), 0, 1));
  return S;
}

let cageDt = 0;
function syncRender() {
  const st = G.sim.state;
  const now = performance.now();
  const rdt = Math.min(0.1, (now - (syncRender.t || now)) / 1000);
  syncRender.t = now;
  st.actors.forEach((a, i) => {
    // Le modèle tourne vers sa direction en douceur (≈ un demi-tour en 0,3 s), sans à-coups.
    const m = G.meshes[i].mesh;
    const diff = wrap(a.face - m.rotation.y);
    m.rotation.y = rdt > 0 ? m.rotation.y + clamp(diff, -11 * rdt, 11 * rdt) : a.face;
    // Gardien en papillon : à genoux, jambières écartées sur la glace (vraie posture, pas un écrasement).
    if (a.goalie) G.meshes[i].setButterfly(a.butterfly);
    G.meshes[i].setPos(a.x, a.z, motionOf(a, st, m.rotation.y));
    // Anneau vert sous un coéquipier démarqué (U9 et U11) ; en U13, à toi de le voir.
    if (a.team && !a.goalie) G.meshes[i].setFree(!!a.free && st.puck.owner === st.me && !G.level.stickAngle, st.t);
  });
  const p = st.puck;
  world.stepCages(cageDt, p.push);
  p.push = null;
  // Le palet a sa propre vie, même sur ta palette (réception amortie, dribble) : on dessine toujours le vrai.
  world.setHolding(false);
  world.puck.position.set(p.x, p.y, p.z);
  const motion = motionOf(st.me, st, st.me.yaw);
  // Freinage ou dérapage : la neige des lames devant soi.
  const skid = Math.max(st.me.braking && Math.abs(st.me.speed) > 1 ? 1 : 0, Math.min(1, Math.abs(st.me.side) - 0.6));
  if (skid > 0.05) world.snow(st.me.x + Math.sin(st.me.yaw) * 0.5, st.me.z + Math.cos(st.me.yaw) * 0.5, motion.vx, motion.vz, skid);
  if (G.view3) {
    // 3e personne : ton joueur est visible, le palet est dessiné sur sa palette.
    world.showMe(true);
    world.setChase(st.me.x, st.me.z, st.me.yaw, st.me.yaw + st.me.head, st.me.speed, motion, shotSide());
    // Lignes de vitesse sur les bords de l'écran quand on va vite
    $('#speedfx').style.opacity = String(Math.max(0, Math.min(0.6, (Math.abs(st.me.speed) - 3) / 2)));
    return;
  }
  world.showMe(false);
  world.setBody(st.me.x, st.me.z, st.me.yaw, motion);
  world.setView(st.me.x, st.me.z, st.me.yaw + st.me.head);
}

// ---------- palet hors de l'écran ----------
// Vue de dos : une flèche sur la glace, autour du joueur, pointe exactement vers le palet (world.showPuck).
// Vue des yeux (on ne voit pas ses pieds) : une icône palet avec une flèche apparaît sur le
// bord de l'écran, du côté où il se trouve (en bas, « derrière toi », s'il est dans le dos).
function updatePuckIndicator() {
  const el = $('#puck-ind');
  const st = G.sim && G.phase === 'play' ? G.sim.state : null;
  const tutoEarly = G.tuto && !G.tuto.done && G.tuto.step < 5; // pas de palet dans les premières étapes
  const on = !!st && !st.over && st.puck.owner !== st.me && !tutoEarly;
  const loose = on && !st.puck.owner && Math.hypot(st.puck.vx, st.puck.vz) < 7; // pas pendant une passe ou un tir
  world.showPuck(on && G.view3, st?.me.x, st?.me.z, loose);
  if (!on || G.view3) {
    el.hidden = true;
    return;
  }
  const p = st.puck;
  const view = st.me.yaw + st.me.head;
  const rel = wrap(angleTo(st.me, p) - view); // + = à gauche
  const half = world.getHfov() / 2;
  if (Math.abs(rel) < half * 0.92) {
    el.hidden = true;
    return;
  }
  el.hidden = false;
  const d = Math.hypot(p.x - st.me.x, p.z - st.me.z);
  const behind = Math.abs(rel) > (150 * Math.PI) / 180;
  el.dataset.side = behind ? 'back' : rel > 0 ? 'left' : 'right';
  $('#puck-ind-arrow').textContent = behind ? '⬇' : rel > 0 ? '⬅' : '➡';
  $('#puck-ind-text').textContent = behind ? `derrière toi · ${Math.round(d)} m` : `${Math.round(d)} m`;
  // Plus le palet est loin derrière sur le côté, plus l'icône descend sur le bord.
  const k = Math.min(1, (Math.abs(rel) - half) / (Math.PI - half));
  el.style.setProperty('--k', k.toFixed(2));
}

// ---------- défense : bouton « Lever la crosse » ----------
// Visible en défense ; il s'allume quand le porteur est assez près pour lui lever la crosse.
function updateLiftButton() {
  const b = $('#btn-lift');
  const st = G.sim && G.sim.state;
  const show = !!st && st.defense && !st.over && !G.tuto;
  b.hidden = !show;
  if (!show) return;
  const c = st.puck.owner;
  const d = c && !c.team && !c.goalie ? Math.hypot(c.x - st.me.x, c.z - st.me.z) : 99;
  b.classList.toggle('ready', d < 1.8);
  // Une fois par action : le conseil du défenseur quand le porteur longe la bande.
  if (d < 4 && boardDist(c) < 1.7 && !G.boardTip) {
    G.boardTip = true;
    setBanner('🧱 Il longe la bande : coince-le, épaule contre épaule !', 'decide');
  }
}
$('#btn-lift').addEventListener('pointerdown', (e) => {
  e.preventDefault();
  e.stopPropagation();
  if (G.phase !== 'play' || !G.sim) return;
  G.sim.stickLift();
});

// ---------- boucle ----------
function update(dt) {
  if (G.phase === 'drill' && G.drill) {
    if (G.drill.update(dt)) finishDrill();
    return;
  }
  if (G.session && G.session.live && G.phase === 'play') {
    const left = Math.max(0, (G.session.live.endAt - performance.now()) / 1000);
    $('#hud-step').textContent = `⏱️ ${Math.floor(left / 60)}:${String(Math.floor(left % 60)).padStart(2, '0')}`;
  }
  if (MENU_PHASES.includes(G.phase) || !G.sim) {
    // Caméra qui tourne lentement au-dessus de l'échauffement.
    G.menuYaw += dt * 0.08;
    world.setView(Math.sin(G.menuYaw) * 3, -24 + Math.cos(G.menuYaw * 0.7) * 1.5, Math.sin(G.menuYaw) * 0.3, 2.6);
    if (warm.actors.length) updateWarmup(dt);
    return;
  }
  if (G.phase === 'play') {
    updateInput();
    if (G.aiming) {
      G.aiming.t += dt;
      if (!shotPanelVisible()) stopAiming();
      else if (G.aiming.t >= G.aiming.max) aimTimeout();
      else if (!G.sim.canAim()) aimTimeout('🥅 Trop près : tir direct !');
    }
    if (input.brake && Math.abs(G.sim.state.me.speed) > 1.5) sfx.stop();
    input.load = !!G.aiming; // pendant la visée, le joueur arme son tir
    cageDt = dt * (G.aiming ? G.level.aimSlow ?? AIM_SLOWMO : shotSlow()); // le filet ondule au même ralenti
    G.sim.step(cageDt, input);
    if (G.radar == null) trackSeen();
    handleEvents();
    const st = G.sim.state;
    $('#timer-fill').style.transform = `scaleX(${clamp(1 - st.t / G.level.time, 0, 1)})`;
    drawShotPanel();
    updatePuckIndicator();
    updateLiftButton();
    if (G.tuto) updateTuto(dt);
    else if (st.over && st.overT >= END_DELAY && !G.shown) {
      if (G.game && G.game.id === 'tirs') endShot();
      else showResult();
    }
  }
  syncRender();
}

let last = performance.now();
function frame(now) {
  const dt = Math.min(0.05, (now - last) / 1000);
  last = now;
  update(dt);
  world.render();
  requestAnimationFrame(frame);
}

// ---------- programme : 3 séances de 15 min par semaine ----------
const PROG_KEY = 'tetehaute.program';
const loadProgram = () => load(PROG_KEY, { cat: 'U9', done: {}, history: [] });

function currentWeek() {
  return Math.min(PROGRAM_WEEKS, Math.max(1, weekOf(new Date())));
}

/** Semaine d'entraînement utilisée pour le contenu (pendant les vacances : le bloc précédent). */
function contentWeek(week) {
  let w = week;
  while (w > 1 && !blockOf(w)) w -= 1;
  return w;
}

function fmtDate(d) {
  return d.toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' });
}

function renderProgram() {
  const prog = loadProgram();
  const week = currentWeek();
  const cw = contentWeek(week);
  const block = blockOf(cw);
  const before = weekOf(new Date()) === 0;
  $('#prog-week').textContent = isHoliday(week)
    ? `Semaine ${week} / ${PROGRAM_WEEKS} · 🎄 Vacances : séances libres`
    : `Semaine ${week} / ${PROGRAM_WEEKS}${before ? ' · le programme démarre le lundi 9 novembre' : ''}`;
  $('#prog-block').textContent = `Bloc ${block.id} · ${block.name}`;
  $('#prog-focus').textContent = `🎯 ${block.focus}`;
  const done = prog.done[week] || [];
  const box = $('#prog-sessions');
  box.innerHTML = '';
  for (const l of ['A', 'B', 'C']) {
    const plan = sessionPlan(cw, l);
    const b = document.createElement('button');
    b.className = `session${done.includes(l) ? ' done' : ''}`;
    b.innerHTML = `<span class="s-l">${done.includes(l) ? '✅' : l}</span><span class="s-t">${plan.title.split('· ')[1]}</span><span class="s-d">15 min</span>`;
    b.addEventListener('click', () => startSession(l));
    box.appendChild(b);
  }
  const cats = $('#prog-cats');
  cats.innerHTML = '';
  for (const lv of LEVELS) {
    const b = document.createElement('button');
    b.textContent = `${lv.name} (${lv.ages})`;
    b.className = prog.cat === lv.id ? 'on' : '';
    b.addEventListener('click', () => {
      const p = loadProgram();
      p.cat = lv.id;
      save(PROG_KEY, p);
      renderProgram();
    });
    cats.appendChild(b);
  }
  const ol = $('#prog-calendar');
  ol.innerHTML = '';
  for (const w of calendar()) {
    const li = document.createElement('li');
    const n = (prog.done[w.week] || []).length;
    li.textContent = w.holiday
      ? `Sem. ${w.week} (${fmtDate(w.start)}) : vacances`
      : `Sem. ${w.week} (${fmtDate(w.start)}) : ${w.block.name} ${'●'.repeat(n)}${'○'.repeat(3 - n)}`;
    if (w.holiday) li.className = 'holiday';
    if (w.week === week) li.className = 'now';
    ol.appendChild(li);
  }
}

function showProgram() {
  resetToMenu('program');
  renderProgram();
  showScreen('#program');
}

/** File de situations (variantes) pour la partie « jeu » d'une séance. */
function liveQueue(mode, n) {
  const cat = loadProgram().cat;
  const att = [...SCENARIOS.filter((x) => x.level === cat), ...livePlays(cat)];
  const def = DEFENSE_SCENARIOS.filter((x) => x.level === cat);
  const out = [];
  for (let i = 0; i < n; i++) {
    const m = mode === 'mixed' ? (i % 2 ? 'defense' : 'attack') : mode;
    const pool = m === 'defense' ? def : att;
    out.push(makeVariant(pool[Math.floor(Math.random() * pool.length)]));
  }
  return out;
}

function startSession(letter) {
  unlockAudio();
  const week = currentWeek();
  const plan = sessionPlan(contentWeek(week), letter);
  // ?rapide dans l'adresse : séance accélérée (démonstration aux entraîneurs, tests).
  if (new URLSearchParams(location.search).has('rapide')) {
    plan.segments = plan.segments.map((x) => ({ ...x, seconds: Math.max(8, Math.round(x.seconds / 20)) }));
  }
  const cat = loadProgram().cat;
  G.session = { week, letter, plan, seg: -1, stats: {}, base: LEVELS.find((l) => l.id === cat), live: null };
  nextSegment();
}

function nextSegment() {
  const S = G.session;
  stopDrill();
  S.live = null;
  S.seg += 1;
  const seg = S.plan.segments[S.seg];
  if (!seg) return;
  const label = `${S.seg + 1}/4 · ${seg.label}`;
  if (seg.drill === 'live') {
    G.level = scaledLevel(S.base, S.plan.block.diff);
    G.queue = liveQueue(seg.mode, 6);
    G.index = 0;
    G.results = [];
    S.live = { mode: seg.mode, endAt: performance.now() + seg.seconds * 1000 };
    setBanner(label, 'info');
    showIntro();
    return;
  }
  if (seg.drill === 'bilan') {
    showSessionEnd();
    return;
  }
  // Exercice court
  launchDrill(seg, S.base, label);
}

/** Lance un exercice court (programme ou accès libre). */
function launchDrill(seg, base, label) {
  showScreen(null);
  $('#hud').hidden = true;
  G.phase = 'drill';
  G.sim = null;
  resetInput();
  const pool = SCENARIOS.filter((x) => x.level === base.id);
  world.showMe(false);
  world.setThirdPerson(false);
  world.setPlainLens(true); // les exercices cadrent eux-mêmes toute l'action, vue d'en haut
  const defPool = DEFENSE_SCENARIOS.filter((x) => x.level === base.id);
  G.drill = createDrill(seg.drill, { world, canvas, seg, rand: Math.random, sfx, speak, pool, defPool, hand: G.hand });
  G.drill.kind = seg.drill;
  $('#drill-seg').textContent = label;
  sfx.whistle();
}

function stopDrill() {
  world.setPlainLens(false);
  applyView();
  if (G.drill) {
    G.drill.destroy();
    G.drill = null;
  }
  closeDrillUI();
}

function finishDrill() {
  if (!G.session) {
    const stats = G.drill.stats;
    stopDrill();
    showGameSummary(stats);
    return;
  }
  G.session.stats[G.drill.kind] = G.drill.stats;
  nextSegment();
}

function pct(a, b) {
  return b ? Math.round((100 * a) / b) : 0;
}

function showSessionEnd() {
  const S = G.session;
  G.phase = 'session-end';
  const st = S.stats;
  const lines = [];
  const tips = [];
  if (st.lecture) {
    const c = st.lecture;
    const names = { soutien: 'se proposer', duel: 'se placer en duel', marquage: 'qui surveiller' };
    const parts = Object.entries(c.roles || {}).map(([k, v]) => `${names[k] || k} ${v.hits}/${v.reps}`);
    lines.push(`🧠 Lis le jeu : ${c.hits} / ${c.reps}${parts.length ? ` (${parts.join(' · ')})` : ''}`);
    if (pct(c.hits, c.reps) < 70) tips.push('Lis le jeu pendant que l’action avance : où est l’espace, où va l’adversaire, qui est oublié ?');
  }
  if (st.live) {
    const max = st.live.situations * 3;
    lines.push(`🏒 Situations de jeu : ${st.live.situations} jouées, ⭐ ${st.live.stars} / ${max}`);
    if (pct(st.live.stars, max) < 50) tips.push('En situation, prends l’information AVANT d’avoir le palet : tu décideras plus vite.');
  }
  if (st.arret) {
    const a = st.arret;
    lines.push(`⏸️ Arrêt sur image : ${a.hits} / ${a.reps} bonnes décisions`);
    if (a.stopReps) lines.push(`🛑 Savoir garder le palet : ${a.stopHits} / ${a.stopReps}`);
    if (a.stopReps && pct(a.stopHits, a.stopReps) < 60) tips.push('Avant de passer, vérifie la ligne de passe une dernière fois : si un adversaire la coupe, garde le palet.');
  }
  if (st.memoire) {
    const m = st.memoire;
    lines.push(`🧠 Mémoire de glace : ${m.hits} / ${m.reps}`);
    if (pct(m.hits, m.reps) < 60) tips.push('Pour mémoriser, repère d’abord tes coéquipiers, puis les adversaires les plus proches.');
  }
  // Sauvegarde de la séance
  const prog = loadProgram();
  const done = new Set(prog.done[S.week] || []);
  done.add(S.letter);
  prog.done[S.week] = [...done];
  prog.history.push({ date: new Date().toISOString(), week: S.week, letter: S.letter, stats: st });
  prog.history = prog.history.slice(-200);
  save(PROG_KEY, prog);

  $('#se-step').textContent = `Semaine ${S.week} · ${S.plan.title}`;
  $('#se-title').textContent = done.size >= 3 ? 'Semaine complète ! 🏆' : 'Séance terminée ! 💪';
  $('#se-list').innerHTML = lines.map((l) => `<li>${l}</li>`).join('');
  $('#se-tip').textContent = `🎓 ${tips[0] || S.plan.focus}`;
  G.sim = null;
  world.clearActors();
  world.resetCages();
  showScreen('#session-end');
  sfx.good();
  speak($('#se-title').textContent);
}

// ---------- tutoriel ----------
// Parcours guidé : chaque étape est validée automatiquement quand le geste est réussi.
const TUTO_KEY = 'tetehaute.tuto';
const TUTO_STEPS = [
  { id: 'move', icon: '🕹️', text: 'Pose ton pouce dans la zone de déplacement et pousse-le vers le haut pour avancer.', zones: true },
  { id: 'turn', icon: '↪️', text: 'Garde ton pouce posé et déplace-le sur le côté pour tourner. Plus tu vas loin, plus tu tournes vite.' },
  { id: 'back', icon: '⬇️', text: 'Tire ton pouce vers le bas pour patiner à reculons.' },
  { id: 'brake', icon: '🛑', text: 'Avance, lâche l’écran (tu glisses), puis tape deux fois pour freiner.' },
  { id: 'look', icon: '👀', text: 'Glisse ton doigt dans l’autre zone pour regarder autour de toi sans changer de direction.', zones: true },
  { id: 'pass', icon: '🏒', text: 'Tu as le palet ! Swipe vers le haut en direction du n°9 pour lui faire une passe.' },
  { id: 'shoot', icon: '🥅', text: 'Swipe vers le but : le jeu ralentit, touche une cible VERTE pour tirer.' },
];
const TUTO_SCN = {
  id: 'tuto',
  title: 'Tutoriel',
  me: { x: 0, z: 0 },
  passer: { num: 4, x: -9, z: -12 },
  teammates: [{ num: 9, x: 6, z: 7 }],
  opponents: [{ goalie: true, x: 0, z: 25.2 }],
  lesson: '',
};

function startTuto() {
  unlockAudio();
  G.mode = 'attack';
  G.session = null;
  G.level = { ...LEVELS[0], time: 1e9, passDelay: 1e9, shotTime: 4 };
  G.queue = [TUTO_SCN];
  G.index = 0;
  G.results = [];
  loadScenario(TUTO_SCN);
  G.tuto = { step: -1, t: 0 };
  G.phase = 'play';
  resetInput();
  showScreen(null);
  $('#hud-level').textContent = '🎓 Tuto';
  $('#hud-step').hidden = true;
  $('#timer').hidden = true;
  $('#ctl-hint').hidden = true;
  $('#tuto').hidden = false;
  nextTutoStep();
}

function nextTutoStep() {
  const T = G.tuto;
  T.step += 1;
  T.t = 0;
  const st = G.sim.state;
  T.start = { x: st.me.x, z: st.me.z, yaw: st.me.yaw };
  T.turned = 0;
  T.lastYaw = st.me.yaw;
  T.braked = false;
  T.fast = false;
  if (T.step >= TUTO_STEPS.length) {
    $('#tuto-icon').textContent = '🎉';
    $('#tuto-text').textContent = 'Bravo, tu es prêt à jouer ! Choisis ta catégorie dans le menu.';
    $('#tuto-dots').textContent = '●'.repeat(TUTO_STEPS.length);
    $('#tuto-skip').textContent = 'Menu ▶';
    save(TUTO_KEY, true);
    sfx.good();
    speak('Bravo, tu es prêt à jouer !');
    T.done = true;
    return;
  }
  const S = TUTO_STEPS[T.step];
  $('#tuto-icon').textContent = S.icon;
  $('#tuto-text').textContent = S.text;
  $('#tuto-dots').textContent = '●'.repeat(T.step) + '◉' + '○'.repeat(TUTO_STEPS.length - T.step - 1);
  $('#tuto-skip').textContent = 'Passer ▶';
  showZones(!!S.zones);
  if (S.id === 'pass') G.sim.resetMe(0, 0, Math.atan2(6, 7) - 0.15); // face au n°9
  if (S.id === 'shoot') G.sim.resetMe(0, 12, 0);
  if (T.step > 0) sfx.good();
  speak(S.text);
}

function updateTuto(dt) {
  const T = G.tuto;
  if (T.done) return;
  T.t += dt;
  const st = G.sim.state;
  const me = st.me;
  const id = TUTO_STEPS[T.step].id;
  T.turned += Math.abs(wrap(me.yaw - T.lastYaw));
  T.lastYaw = me.yaw;
  if (me.speed > 2) T.fast = true;
  let ok = false;
  if (id === 'move') ok = Math.hypot(me.x - T.start.x, me.z - T.start.z) > 4;
  else if (id === 'turn') ok = T.turned > 1.5;
  else if (id === 'back') ok = me.speed < -1.2;
  else if (id === 'brake') ok = T.fast && T.braked;
  else if (id === 'look') ok = Math.abs(me.head) > 0.5;
  else if (id === 'pass') {
    const mate = st.actors.find((a) => a.num === 9);
    ok = st.puck.owner === mate;
    // Passe ratée : on redonne le palet après 3 s
    if (!ok && st.releases.length && !st.puck.owner && Math.hypot(st.puck.vx, st.puck.vz) < 1) {
      T.retry = (T.retry || 0) + dt;
      if (T.retry > 1.5) {
        T.retry = 0;
        G.sim.resetMe(0, 0, Math.atan2(6, 7) - 0.15);
        setBanner('On recommence : vise le n°9 !', 'info');
      }
    }
  } else if (id === 'shoot') {
    if (st.over) {
      if (!T.shotT) {
        T.shotT = T.t;
        if (st.over.type === 'goal') {
          flash('BUT ! 🚨');
          sfx.horn();
        } else setBanner(st.over.type === 'save' ? '🧤 Arrêt ! Le tir compte quand même 👍' : '↗️ À côté ! Le tir compte quand même 👍', 'info');
      }
      ok = T.t - T.shotT > 1.5;
    }
  }
  if (ok && T.t > 0.6) nextTutoStep();
}

// ---------- boutons ----------
$('#btn-tuto').addEventListener('click', startTuto);
// Vues : '1' = 1re personne, '3' = 3e personne, 'H' = vue de haut.
function applyView() {
  world.setThirdPerson(G.viewMode !== '1', G.viewMode === 'H');
}
function setViewMode(mode) {
  G.viewMode = ['1', '3', 'H'].includes(mode) ? mode : '3';
  G.view3 = G.viewMode !== '1';
  save(VIEW_KEY, G.viewMode);
  applyView();
}
for (const b of document.querySelectorAll('.view-btn')) {
  b.addEventListener('click', () => {
    setViewMode(b.dataset.view);
    renderSettings();
  });
}
setViewMode(load(VIEW_KEY, load('tetehaute.view', '3') === '1' ? '1' : '3'));
$('#tuto-skip').addEventListener('click', () => {
  if (!G.tuto || G.tuto.done) goHome();
  else nextTutoStep();
});
$('#btn-program').addEventListener('click', () => {
  G.from = 'home';
  showProgram();
});
$('#prog-back').addEventListener('click', goHome);
$('#se-done').addEventListener('click', showProgram);
$('#drill-quit').addEventListener('click', () => (G.session ? showProgram() : goMenu()));
for (const b of document.querySelectorAll('.hand-btn')) b.addEventListener('click', () => setHand(b.dataset.hand));
$('#home-play').addEventListener('click', () => {
  unlockAudio();
  goHub();
});
$('#home-settings').addEventListener('click', goSettings);
for (const b of document.querySelectorAll('.back-btn')) b.addEventListener('click', goHome);
for (const b of document.querySelectorAll('.hand-set')) {
  b.addEventListener('click', () => {
    setHand(b.dataset.hand, true);
    renderSettings();
  });
}
for (const b of document.querySelectorAll('.q-set')) {
  b.addEventListener('click', () => {
    save(QUALITY_KEY, b.dataset.q);
    world.setQuality(b.dataset.q);
    renderSettings();
  });
}
world.setQuality(load(QUALITY_KEY, 'auto'));
for (const b of document.querySelectorAll('.snd-set')) {
  b.addEventListener('click', () => {
    if ((b.dataset.snd === '0') !== isMuted()) toggleMute();
    paintSound();
    renderSettings();
  });
}

$('#btn-go').addEventListener('click', beginPlay);
$('#btn-next').addEventListener('click', next);
$('#btn-retry').addEventListener('click', showIntro);
$('#btn-again').addEventListener('click', () => (G.game && G.again ? G.again() : startLevel(G.level.id, G.mode)));
$('#btn-menu').addEventListener('click', goMenu);
$('#btn-quit').addEventListener('click', () => (G.session ? showProgram() : goMenu()));
$('#intro-back').addEventListener('click', () => (G.session ? showProgram() : goMenu()));
const soundBtn = $('#btn-sound');
const paintSound = () => (soundBtn.textContent = isMuted() ? '🔇' : '🔊');
soundBtn.addEventListener('click', () => {
  toggleMute();
  paintSound();
});
paintSound();

window.addEventListener('resize', () => {
  world.resize();
  if (G.phase === 'result') drawReplay($('#res-diagram'), G.sim.state, G.sim.state.defense ? null : G.sim.state.releases.at(-1) || null);
});

if ('serviceWorker' in navigator && location.protocol !== 'file:') {
  navigator.serviceWorker.register('sw.js').catch(() => {});
}

// Accès pour les tests automatisés
window.__game = { G, input, world, startLevel, beginPlay, setHand, startSession, showProgram, nextSegment, startGame, goHome, goHub, goSettings };

G.hand = load(HAND_KEY, null);
if (G.hand) world.setHand(G.hand);
goHome();
requestAnimationFrame(frame);
loadModels(); // les joueurs déjà sur la glace sont habillés dès que les modèles sont là
