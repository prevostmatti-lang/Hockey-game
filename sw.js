// Service worker : le jeu fonctionne hors ligne (utile à la patinoire).
const CACHE = 'tetehaute-v57';
const FILES = [
  './',
  'index.html',
  'css/style.css',
  'src/main.js',
  'src/world.js',
  'src/gait.js',
  'src/evaluate.js',
  'src/scenarios.js',
  'src/diagram.js',
  'src/sim.js',
  'src/physics.js',
  'src/program.js',
  'src/drills.js',
  'src/generator.js',
  'assets/logo-club-ecusson.png',
  'src/audio.js',
  'assets/models/player.bin',
  'assets/models/player-blue.webp',
  'assets/models/player-red.webp',
  'assets/models/goalie.bin',
  'assets/models/goalie-blue.webp',
  'assets/models/goalie-red.webp',
  'vendor/three.module.min.js',
  'manifest.webmanifest',
  'icons/icon.svg',
  'icons/icon-192.png',
  'icons/icon-512.png',
];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(FILES)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

// Réseau d'abord (pour recevoir les mises à jour), cache si hors ligne.
self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET' || e.request.url.includes('/essai-unity/')) return; // l'essai Unity (13 Mo) ne va pas dans ce cache
  e.respondWith(
    fetch(e.request)
      .then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(e.request, copy));
        return res;
      })
      .catch(() => caches.match(e.request)),
  );
});
