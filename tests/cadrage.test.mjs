import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from '../vendor/three.module.min.js';
import { fitView } from '../src/drills.js';
import { PLAYS } from '../src/plays.js';

test('exercices : tous les joueurs sont à l’écran, sous le bandeau et au-dessus des boutons', () => {
  for (const [name, aspect] of [['portrait', 390 / 664], ['paysage', 750 / 342], ['tablette', 1024 / 768]]) {
    for (const play of PLAYS) {
      for (const dir of [1, -1]) {
        const camera = new THREE.PerspectiveCamera(40, aspect, 0.1, 250);
        const pts = [play.me, ...play.teammates, ...play.opponents.filter((o) => !o.goalie)].map((o) => o.to || o);
        fitView({ camera }, { pts, dir });
        for (const p of pts) {
          const q = new THREE.Vector3(p.x, 1, p.z).project(camera);
          assert.ok(q.z < 1 && Math.abs(q.x) < 0.9 && q.y > -0.62 && q.y < 0.56, `${name} ${play.id} ${dir} : ${q.toArray()}`);
        }
      }
    }
  }
});
