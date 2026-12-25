// Trajet des patins sur un cycle (10 points, lissés). Chaque jambe a son horloge, décalée d'un demi-cycle :
// 0 à 0,4 elle porte le corps, 0,4 à 0,7 elle pousse, 0,7 à 1 elle revient en l'air.

// Foulée droite : il glisse sous le corps, pousse en diagonale jusqu'à la jambe tendue, puis revient au ras de la glace.
// x : écart, z : avant/arrière, y : hauteur.
export const GAIT = {
  x: [0.09, 0.08, 0.08, 0.1, 0.15, 0.25, 0.4, 0.5, 0.38, 0.18],
  z: [0.13, 0.11, 0.08, 0.05, 0.0, -0.1, -0.24, -0.33, -0.3, -0.05],
  y: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.012, 0.055, 0.045],
};

// Croisé (virage avant avec croisement, fiche Entraîneur 1 de Hockey Canada). Ici x est compté vers l'intérieur du virage.
// Patin extérieur : il pousse sur le côté, passe par-dessus et devant l'autre, se pose parallèle à lui.
// Patin intérieur : il pousse sous le corps, derrière l'autre, puis revient vite à l'intérieur.
// Mêmes nombres dans unity/Assets/Scripts/Skater.cs (tests/gait.test.mjs compare).
export const CROSS = {
  out: {
    x: [0.201, 0.215, 0.125, 0.035, -0.051, -0.19, -0.354, -0.404, -0.252, 0.014],
    z: [0.26, 0.195, 0.148, 0.138, 0.091, -0.024, -0.117, -0.072, 0.093, 0.239],
    y: [0, 0, 0, 0, 0, 0, 0, 0.015, 0.07, 0.07],
  },
  in: {
    x: [0.212, 0.194, 0.126, 0.075, 0.013, -0.105, -0.233, -0.248, -0.103, 0.1],
    z: [0.02, 0.087, 0.042, -0.04, -0.103, -0.163, -0.248, -0.316, -0.286, -0.142],
    y: [0, 0, 0, 0, 0, 0, 0, 0.012, 0.045, 0.045],
  },
};

/** Courbe fermée passant par tous les points, sans cassure (Catmull-Rom). */
export function loop(k, u) {
  const n = k.length;
  const f = (u - Math.floor(u)) * n;
  const i = Math.floor(f) % n;
  const t = f - Math.floor(f);
  const a = k[(i + n - 1) % n];
  const b = k[i];
  const c = k[(i + 1) % n];
  const d = k[(i + 2) % n];
  return b + 0.5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)));
}
