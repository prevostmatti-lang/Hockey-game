import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from '../vendor/three.module.min.js';
import { poseUpper, STICK_HEEL } from '../src/world.js';

const body = (side) => {
  const G = () => new THREE.Group();
  const upper = G();
  upper.position.set(0, 0.83, -0.1);
  return { side, tilt: 0.64, pose: {}, upper, head: G(), stick: G(), body: G(), shoulder: new THREE.Vector3(0.198, 0.406, -0.011), arms: [1, -1].map((sx) => ({ sx, up: G(), fore: G(), palm: G(), dim: { up: 0.269, fore: 0.249 } })) };
};
/** Toutes les attitudes du jeu : palet partout autour, tir levé, corps penché des deux côtés. */
function* poses(side) {
  for (const swing of [-1.5, -0.8, -0.3, 0, 0.5, 1, 1.6])
    for (const far of [-0.28, 0, 0.42])
      for (const lean of [-0.5, -0.25, 0, 0.25, 0.5])
        for (const lift of [0, 0.75]) {
          const an = body(side);
          an.body.rotation.z = lean;
          an.pose = { swing, dx: Math.sin(swing) * far, dz: Math.cos(swing) * far, lift, twist: swing * 0.3, bend: 0.05, side: 0 };
          poseUpper(an);
          yield { an, name: JSON.stringify({ side, swing, far, lean, lift }), lift };
        }
}

test('les bras ne s’étirent pas et restent devant le corps, droitier ou gaucher', () => {
  for (const side of [1, -1])
    for (const { an, name } of poses(side))
      for (const arm of an.arms) {
        assert.ok(arm.up.scale.y < 1.08, `bras étiré à ${arm.up.scale.y.toFixed(2)} : ${name}`);
        const hand = arm.palm.position.clone().applyMatrix4(an.upper.matrix.clone().invert());
        assert.ok(hand.z > 0.1 && hand.y < 0.42, `main derrière ou au-dessus de l'épaule ${hand.toArray().map((v) => v.toFixed(2))} : ${name}`);
      }
});

test('le talon de la crosse reste sur la glace, même quand le corps penche', () => {
  for (const side of [1, -1])
    for (const { an, name, lift } of poses(side)) {
      if (lift) continue;
      const shaft = STICK_HEEL.clone().sub(new THREE.Vector3(0.12, 0.9, 0.2)).applyQuaternion(an.stick.quaternion);
      const heel = an.stick.position.clone().add(shaft);
      heel.x *= side; // le gaucher est en miroir dans le corps
      assert.ok(Math.abs(heel.applyQuaternion(an.body.quaternion).y) < 0.02, `talon à ${heel.y.toFixed(2)} m : ${name}`);
    }
});

test('pas d’à-coup : un tout petit changement de geste ne fait jamais sauter une main', () => {
  for (const swing of [-0.8, -0.3, 0, 0.3, 0.8])
    for (const far of [-0.15, 0, 0.2]) {
      let last = null;
      for (let lean = -0.5; lean <= 0.5; lean += 0.01) {
        const an = body(1);
        an.body.rotation.z = lean;
        an.pose = { swing, dx: Math.sin(swing) * far, dz: Math.cos(swing) * far, lift: 0, twist: swing * 0.3, bend: 0.05, side: 0 };
        poseUpper(an);
        const now = an.arms.map((a) => a.palm.position.clone());
        if (last) now.forEach((p, i) => assert.ok(p.distanceTo(last[i]) < 0.03, `main ${i} saute de ${p.distanceTo(last[i]).toFixed(3)} m (swing ${swing}, far ${far}, penché ${lean.toFixed(2)})`));
        last = now;
      }
    }
});
