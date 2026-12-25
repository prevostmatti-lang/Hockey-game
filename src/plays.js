// Schémas de jeu : de vraies situations de hockey, par catégorie. Aucune position au hasard : chaque schéma a un nom,
// une logique et une leçon. Les variantes (miroir, léger décalage, numéros) viennent de generator.js.
//
// Progression (sources dans docs/PROGRAMME.md) :
//   U9  : jeu sur petite surface. Avancer dans l'espace, sortir de la grappe, 2 contre 1, tirer près du but.
//   U11 : jouer à 2 ou 3. Soutien, triangle, première sortie de zone, entrée large.
//   U13 : jouer à 5. Sortie de zone, regroupement, contre-attaque, entrée de zone, cyclique, permutation.
//
// `from` : d'où tu arrives avec le palet (sinon, de quelques mètres derrière toi).
// Repère : voir scenarios.js. Lignes bleues z = ±7,5 ; buts z = ±26 ; bandes x = ±13.
const G = { goalie: true, x: 0, z: 25.2 };
/** Un joueur qui va de (x, z) à (tx, tz). */
const go = (x, z, tx, tz, extra = {}) => ({ x, z, to: { x: tx, z: tz }, ...extra });
const mate = (num, x, z, tx, tz) => go(x, z, tx, tz, { num });

/** TOI, tu as le palet : que faire ? (Arrêt sur image, Mémoire de glace, jeu libre.) */
export const PLAYS = [
  // ---------- U9 ----------
  {
    id: 'p-u9-espace', level: 'U9', theme: 'Avancer', title: 'La route est libre',
    me: { x: 4, z: 8 },
    teammates: [mate(9, -9, 11, -7, 15)],
    opponents: [go(-7, 12, -5, 14, { cover: 9 }), go(11, 2, 8.5, 4.5), G],
    expect: 'skate',
    lesson: 'Personne devant toi : avance avec le palet vers le but.',
  },
  {
    id: 'p-u9-2c1-passe', level: 'U9', theme: '2 contre 1', title: 'Le défenseur vient sur toi',
    me: { x: -3, z: 13 },
    teammates: [mate(8, 4, 13, 3.5, 17)],
    opponents: [go(-1, 19.5, -2.6, 16, { presser: true }), G],
    expect: 'pass:8',
    lesson: 'Le défenseur vient sur toi : ton coéquipier est tout seul, donne-lui le palet.',
  },
  {
    id: 'p-u9-2c1-tir', level: 'U9', theme: '2 contre 1', title: 'Le défenseur garde ton copain',
    me: { x: -2, z: 17 },
    teammates: [mate(8, 5.5, 17, 4.5, 20)],
    opponents: [go(1, 21, 1.5, 18.6), G],
    expect: 'shoot',
    lesson: 'Le défenseur coupe la passe : le but est à toi, tire !',
  },
  {
    id: 'p-u9-devant-but', level: 'U9', theme: 'Devant le but', title: 'Un copain seul devant le but',
    me: { x: 8, z: 21 },
    teammates: [mate(7, -1, 15, 0, 20)],
    opponents: [go(4, 21.5, 5.6, 23, { presser: true }), go(-5, 17, -3.7, 18.4), G],
    expect: 'pass:7',
    lesson: 'Sur le côté, le but est fermé. Lève la tête : un copain attend devant le but.',
  },
  {
    id: 'p-u9-grappe', level: 'U9', theme: 'Sortir de la grappe', title: 'Tout le monde est autour du palet',
    me: { x: -2, z: 12 },
    teammates: [mate(5, 5, 11, 7.5, 14), mate(11, -6, 8, -3.8, 10.4)],
    opponents: [go(0, 17, -1.6, 14.3, { presser: true }), go(-7, 13, -4.6, 12, { cover: 11 }), G],
    expect: 'pass:5',
    lesson: 'Quand tout le monde vient sur le palet, il y a de la place plus loin : cherche le copain écarté.',
  },
  {
    id: 'p-u9-tir', level: 'U9', theme: 'Devant le but', title: 'Seul face au gardien',
    me: { x: 1, z: 18 },
    teammates: [mate(6, -9, 17, -7, 20)],
    opponents: [go(5, 11, 2.8, 15.2), go(-7, 18.5, -5.6, 20.6, { cover: 6 }), G],
    expect: 'shoot',
    lesson: 'Près du but et personne devant toi : tire !',
  },
  {
    id: 'p-u9-derriere', level: 'U9', theme: 'Le soutien', title: 'Un mur devant toi',
    me: { x: 6, z: 15 },
    teammates: [mate(4, 2, 7.8, 0, 11.5)],
    opponents: [go(5, 21, 5, 17.5, { presser: true }), go(0, 20, 2.2, 17.4), G],
    expect: 'pass:4',
    lesson: 'Deux adversaires devant ? Donne le palet à celui qui te suit, puis repars.',
  },

  // ---------- U11 ----------
  {
    id: 'p-u11-sortie-aile', level: 'U11', theme: 'Sortie de zone', title: 'L’ailier à la bande',
    me: { x: 4, z: -25 },
    teammates: [mate(11, 8, -11, 11, -16), mate(9, -3, -13, 0.4, -15.5)],
    opponents: [go(2, -16, 3.6, -21.5, { presser: true }), go(-1, -11, 0.8, -17.2, { cover: 9 }), go(8, -4, 9, -7), G],
    expect: 'pass:11',
    lesson: 'Sortie de zone : l’ailier t’attend le long de la bande. C’est la passe la plus sûre.',
  },
  {
    id: 'p-u11-sortie-centre', level: 'U11', theme: 'Sortie de zone', title: 'L’ailier est fermé, le centre est là',
    me: { x: 4, z: -25 },
    teammates: [mate(11, 9, -12, 11, -16), mate(9, -4, -14, 1, -17.5)],
    opponents: [go(8, -17, 6.8, -21.6, { presser: true }), go(9, -8, 10.6, -14.4, { cover: 11 }), go(-3, -8, -2, -12.6), G],
    expect: 'pass:9',
    lesson: 'L’adversaire ferme la bande : le centre qui descend au milieu est ton deuxième choix.',
  },
  {
    id: 'p-u11-entree', level: 'U11', theme: 'Entrée de zone', title: 'Passe large à la ligne bleue',
    me: { x: 0, z: 4.5 },
    teammates: [mate(17, 9, 0, 9.5, 7), mate(21, -9, 0, -9, 7)],
    opponents: [go(1, 14, 0.7, 9, { presser: true }), go(-6, 13, -7.6, 8.6, { cover: 21 }), G],
    expect: 'pass:17',
    lesson: 'Le défenseur t’attend au milieu : joue large, ton ailier entre dans la zone avec de la vitesse.',
  },
  {
    id: 'p-u11-enclave', level: 'U11', theme: 'Jeu en zone', title: 'De la bande vers l’enclave',
    me: { x: 9.5, z: 19 },
    teammates: [mate(91, 0, 11, 1, 17.6), mate(22, -7, 18, -4, 22)],
    opponents: [go(10, 12, 9.6, 15.8), go(2, 22, 5, 22, { presser: true }), go(-4, 19, -3, 22.8, { cover: 22 }), G],
    expect: 'pass:91',
    lesson: 'Contre la bande, l’angle est fermé : cherche le coéquipier qui arrive dans l’enclave.',
  },
  {
    id: 'p-u11-pointe', level: 'U11', theme: 'Le soutien', title: 'Remise à la pointe',
    me: { x: 10, z: 15.5 },
    teammates: [mate(4, 2, 8.5, 5, 9.4), mate(16, 0, 16, 1, 20.5)],
    opponents: [go(8, 21, 9.2, 18.2, { presser: true }), go(4, 18, 6.8, 16.9), go(-2, 21, 1.6, 22.2, { cover: 16 }), G],
    expect: 'pass:4',
    lesson: 'Bloqué dans le coin ? Ton défenseur à la ligne bleue te soutient : remise en arrière et on recommence.',
  },
  {
    id: 'p-u11-3c2', level: 'U11', theme: 'Contre-attaque', title: '3 contre 2 : joue le côté libre',
    me: { x: 0, z: 12 },
    teammates: [mate(10, -8, 9, -7.5, 15), mate(27, 8, 9, 7.5, 15)],
    opponents: [go(1.5, 19, 0.9, 15.3, { presser: true }), go(-3, 19, -5.8, 16.6, { cover: 10 }), G],
    expect: 'pass:27',
    lesson: 'À 3 contre 2, il y a toujours un joueur libre : c’est celui que personne ne regarde.',
  },
  {
    id: 'p-u11-2c1-tir', level: 'U11', theme: '2 contre 1', title: 'Le défenseur coupe la passe',
    me: { x: -3, z: 18 },
    teammates: [mate(19, 5, 16, 4, 20.5)],
    opponents: [go(0, 23, 0.8, 19.3), go(-6, 11, -4.4, 14), G],
    expect: 'shoot',
    lesson: 'En 2 contre 1, si la passe est coupée, tu tires. Le gardien ne regarde que toi ? Vise le côté éloigné.',
  },
  {
    id: 'p-u11-vitesse', level: 'U11', theme: 'Contre-attaque', title: 'Porte le palet',
    me: { x: -4, z: -3 },
    teammates: [mate(14, 6, -6, 6, 3)],
    opponents: [go(4, 9, 5, 4.6, { cover: 14 }), go(-12, -3, -9.6, 0), G],
    expect: 'skate',
    lesson: 'La zone neutre est ouverte : porte le palet vite, tu décideras à la ligne bleue.',
  },

  // ---------- U13 ----------
  {
    id: 'p-u13-sortie-forte', level: 'U13', theme: 'Sortie de zone', title: 'Côté fort : l’ailier à la bande',
    me: { x: 2.5, z: -28 }, from: { x: -1.5, z: -28.2 },
    teammates: [mate(17, 9, -11, 11.2, -18), mate(9, -2, -15, 2.6, -20), mate(4, -3, -22, -6, -27.4)],
    opponents: [go(-2, -19, -4.4, -25.6, { presser: true }), go(5, -14, 3.4, -18.2, { cover: 9 }), go(9, -4, 10, -9.5), G],
    expect: 'pass:17',
    lesson: 'Sortie côté fort : le premier attaquant vient de l’autre côté, l’ailier est libre à la bande.',
  },
  {
    id: 'p-u13-sortie-dd', level: 'U13', theme: 'Sortie de zone', title: 'Défenseur à défenseur',
    me: { x: 5, z: -28 },
    teammates: [mate(17, 9, -12, 11.2, -18), mate(9, -2, -16, 2, -20), mate(4, -3, -22, -5.5, -28)],
    opponents: [go(7, -18, 6.3, -24.6, { presser: true }), go(4, -13, 2.7, -18.4, { cover: 9 }), go(9, -9, 10.8, -16.4, { cover: 17 }), G],
    expect: 'pass:4',
    lesson: 'Tout est fermé côté fort : change de côté derrière le but, ton partenaire a de la place.',
  },
  {
    id: 'p-u13-sortie-centre', level: 'U13', theme: 'Sortie de zone', title: 'Le centre en soutien bas',
    me: { x: 3.4, z: -28 }, from: { x: -0.5, z: -28.2 },
    teammates: [mate(17, 9, -12, 11.2, -18), mate(9, -3, -16, 4, -21.6), mate(4, -3, -22, -6, -27.4)],
    opponents: [go(-1, -18, -4.4, -25.8, { presser: true }), go(0, -12, 0.2, -17.6), go(9, -9, 10.8, -16.4, { cover: 17 }), G],
    expect: 'pass:9',
    lesson: 'Bande fermée, partenaire fermé : le centre descend bas pour t’offrir une passe courte.',
  },
  {
    id: 'p-u13-regroupement', level: 'U13', theme: 'Zone neutre', title: 'Le regroupement',
    me: { x: 4, z: -3 },
    teammates: [mate(4, -5, -4, -3, -9), mate(17, 10, -3, 10, 1)],
    opponents: [go(3, 6, 3.6, 0.6, { presser: true }), go(-3, 6, -2, 1.5), go(9, 7, 9, 2.8, { cover: 17 }), G],
    expect: 'pass:4',
    lesson: 'La zone neutre est fermée : ne force pas. Repasse à ton défenseur et l’équipe se regroupe.',
  },
  {
    id: 'p-u13-entree-large', level: 'U13', theme: 'Entrée de zone', title: 'Le mur à la ligne bleue',
    me: { x: -2, z: 4 },
    teammates: [mate(27, 9, -2, 10, 7), mate(10, -9, -2, -9.5, 7)],
    opponents: [go(-3, 13, -1.8, 8.6, { presser: true }), go(4, 13, 2.8, 9.4), go(-8, 12, -8.8, 8.8, { cover: 10 }), G],
    expect: 'pass:27',
    lesson: 'Trois adversaires à la ligne bleue : change d’aile avant la ligne, sans te mettre hors-jeu.',
  },
  {
    id: 'p-u13-trailer', level: 'U13', theme: 'Contre-attaque', title: 'La remise au troisième joueur',
    me: { x: 8, z: 15 },
    teammates: [mate(10, 0, 13, 0, 21.5), mate(21, 2, 5, 1, 13)],
    opponents: [go(4, 18, 6.8, 17.2, { presser: true }), go(0, 18, 0.8, 19.7, { cover: 10 }), go(-7, 6, -4, 11), G],
    expect: 'pass:21',
    lesson: 'Le premier attaquant va au but et emmène un défenseur : le troisième arrive seul, en retrait.',
  },
  {
    id: 'p-u13-cyclique', level: 'U13', theme: 'Cyclique', title: 'Laisse-la en bas',
    me: { x: 11.4, z: 17.6 }, from: { x: 9.6, z: 23.6 },
    teammates: [mate(22, 5, 23, 9.4, 23.8), mate(91, -2, 17, 1, 19), mate(4, 4, 9, 6, 9)],
    opponents: [go(9, 12, 11.2, 14.6, { presser: true }), go(7, 21, 8.7, 18.9), go(-1, 21, 1.8, 20.8, { cover: 91 }), go(5, 13, 6.4, 10.9, { cover: 4 }), G],
    expect: 'pass:22',
    lesson: 'Cyclique : tu montes la bande, un coéquipier prend ta place dans le coin. Laisse-lui le palet en bas.',
  },
  {
    id: 'p-u13-permutation', level: 'U13', theme: 'Permutation', title: 'Le défenseur descend, l’ailier monte',
    me: { x: 10, z: 14 }, from: { x: 8, z: 8.6 },
    teammates: [mate(17, 9, 17, 6, 8.8), mate(91, -2, 17, 0.5, 20)],
    opponents: [go(8, 20, 9.4, 16.6, { presser: true }), go(3, 17, 6, 15.6), go(-2, 22, 1.3, 21.7, { cover: 91 }), G],
    expect: 'pass:17',
    lesson: 'Permutation : tu es descendu, ton ailier a pris ta place à la pointe. Remets-lui le palet.',
  },
  {
    id: 'p-u13-derriere-but', level: 'U13', theme: 'Jeu en zone', title: 'Derrière le but',
    me: { x: 3.2, z: 28 }, from: { x: -2, z: 28.2 },
    teammates: [mate(91, -1, 14, 1.5, 20), mate(8, -7, 19, -4.4, 23)],
    opponents: [go(6, 23, 4.7, 26, { presser: true }), go(-5, 21, -3, 22, { cover: 8 }), G],
    expect: 'pass:91',
    lesson: 'Derrière le but, tout le monde te regarde : le coéquipier qui arrive dans l’enclave est oublié.',
  },
  {
    id: 'p-u13-tir-enclave', level: 'U13', theme: 'Jeu en zone', title: 'Dans l’enclave',
    me: { x: 1, z: 18 },
    teammates: [mate(22, -9, 19, -7, 22), mate(4, 6, 8.5, 5, 9.4)],
    opponents: [go(6, 21, 4.4, 19), go(-5, 14, -2.6, 15.6), go(-5, 20, -5.6, 22.4, { cover: 22 }), go(5, 13, 5, 11.4, { cover: 4 }), G],
    expect: 'shoot',
    lesson: 'Dans l’enclave avec une ligne de tir ouverte : pas de passe de trop, tire tout de suite.',
  },
  {
    id: 'p-u13-relance', level: 'U13', theme: 'Contre-attaque', title: 'Le couloir est ouvert',
    me: { x: -5, z: -5 },
    teammates: [mate(18, 7, -8, 7, 2), mate(10, 1, -9, 2, -3)],
    opponents: [go(4, 7, 6, 3.6, { cover: 18 }), go(6, -4, 3.6, -1.6, { cover: 10 }), go(-12, -6, -11, -2), G],
    expect: 'skate',
    lesson: 'Après la récupération, si le couloir est libre, porte le palet et gagne la ligne bleue.',
  },
];

/**
 * TOI, tu n'as pas le palet : où te placer ? (Lis le jeu, rôle « soutien ».)
 * `ok` : la bonne place ; `ko` : deux erreurs fréquentes. Chaque place dit pourquoi.
 */
export const SUPPORT_PLAYS = [
  // ---------- U9 ----------
  {
    level: 'U9', theme: 'Sortir de la grappe', carrier: { x: -1, z: 12 }, me: { x: 1.6, z: 10.8 },
    mates: [], opps: [go(0, 18, 0, 15), go(5, 8, 2.6, 9.4)],
    ok: { x: 8.5, z: 14.5, why: 'tu t’écartes : ton coéquipier te voit et tu as de la place.' },
    ko: [
      { x: -3, z: 11.2, why: 'tu es collé au porteur : vous vous gênez.' },
      { x: 0.8, z: 18.6, why: 'un adversaire est entre vous deux : la passe est coupée.' },
    ],
  },
  {
    level: 'U9', theme: '2 contre 1', carrier: { x: -4, z: 11 }, me: { x: 0, z: 10 },
    mates: [], opps: [go(-1, 20, -2.2, 15.2)],
    ok: { x: 4.5, z: 17, why: 'de l’autre côté du défenseur : il ne peut pas vous garder tous les deux.' },
    ko: [
      { x: -1.2, z: 18.6, why: 'tu es caché derrière le défenseur : la passe est coupée.' },
      { x: -6.2, z: 12.2, why: 'tu es collé au porteur : un seul défenseur vous garde tous les deux.' },
    ],
  },
  {
    level: 'U9', theme: 'Devant le but', carrier: { x: 9, z: 21.5 }, me: { x: 6, z: 14.5 },
    mates: [], opps: [go(5, 21, 6.6, 23), go(-4, 21, -2.6, 22.4)],
    ok: { x: 0.6, z: 18.8, why: 'devant le but, avec de la place pour tirer.' },
    ko: [
      { x: 3.8, z: 24.4, why: 'le défenseur est entre toi et le palet.' },
      { x: 10.4, z: 19.4, why: 'tu es collé au porteur, et loin du but.' },
    ],
  },
  {
    level: 'U9', theme: 'Le soutien', carrier: { x: 5, z: 15 }, me: { x: 8.5, z: 17.5 },
    mates: [], opps: [go(5, 22, 5, 18), go(0, 20, 2, 17.6)],
    ok: { x: 2, z: 9.8, why: 'derrière lui : bloqué devant, il peut toujours te donner le palet.' },
    ko: [
      { x: 5, z: 21.2, why: 'tu es derrière l’adversaire : la passe est coupée.' },
      { x: 6.9, z: 14, why: 'trop près du porteur : tu ne l’aides pas.' },
    ],
  },

  // ---------- U11 ----------
  {
    level: 'U11', theme: 'Sortie de zone', role: 'Tu es l’ailier', carrier: { x: 4, z: -25 }, me: { x: 6, z: -10 },
    mates: [], opps: [go(2, -15, 3.7, -20.8), go(9, -3, 8.4, -7.6), go(-3, -9, -1, -13)],
    ok: { x: 11.2, z: -16, why: 'le long de la bande, à hauteur des cercles : c’est la sortie de zone la plus sûre.' },
    ko: [
      { x: 3.2, z: -11, why: 'au milieu, derrière l’adversaire : la passe est coupée devant ton but.' },
      { x: 6.2, z: -24, why: 'collé à ton défenseur : tu lui amènes un adversaire de plus.' },
    ],
  },
  {
    level: 'U11', theme: 'Sortie de zone', role: 'Tu es le centre', carrier: { x: 4, z: -25 }, me: { x: -3, z: -11 },
    mates: [mate(11, 9, -11, 11.2, -16)], opps: [go(8, -17, 6.8, -21.4), go(9, -8, 10.7, -14), go(0, -8, 2.6, -14.4)],
    ok: { x: 0, z: -18.6, why: 'bas et au milieu : ton défenseur a une passe courte si la bande est fermée.' },
    ko: [
      { x: 1.6, z: -7.6, why: 'tu montes trop tôt : un adversaire coupe la longue passe.' },
      { x: 9.4, z: -17.4, why: 'tu vas sur ton ailier : un seul adversaire vous garde tous les deux.' },
    ],
  },
  {
    level: 'U11', theme: 'Entrée de zone', role: 'Tu es l’ailier', carrier: go(0, -2, 0, 3), me: { x: 7, z: -1 },
    mates: [mate(21, -9, -1, -9, 5.5)], opps: [go(1, 14, 0.6, 9), go(-5, 13, -6.4, 9)],
    ok: { x: 9.6, z: 6.6, why: 'large et juste avant la ligne bleue : tu entres en même temps que le palet.' },
    ko: [
      { x: 6.5, z: 12.4, why: 'tu es entré avant le palet : hors-jeu !' },
      { x: 2.2, z: 3.8, why: 'collé au porteur : le défenseur vous garde tous les deux.' },
    ],
  },
  {
    level: 'U11', theme: 'Contre-attaque', role: 'Tu es le 3e attaquant', carrier: go(-8.6, 9, -8, 15), me: { x: 2, z: 8.2 },
    mates: [mate(10, 0, 13, 0, 21)], opps: [go(-5, 20, -6.6, 17.2), go(1, 20, 1, 19.4)],
    ok: { x: 0.6, z: 13.2, why: 'en retrait : vous formez un triangle, et tu arrives lancé pour tirer.' },
    ko: [
      { x: -5.2, z: 19.4, why: 'derrière le défenseur : la passe est coupée.' },
      { x: 1.4, z: 22.4, why: 'au même endroit que ton coéquipier devant le but.' },
    ],
  },
  {
    level: 'U11', theme: 'Jeu en zone', role: 'Le palet est dans le coin', carrier: { x: 10, z: 22 }, me: { x: 5, z: 14 },
    mates: [mate(4, 3, 8.4, 5, 8.6)], opps: [go(5, 22, 7.6, 23.4), go(-3, 21, -1.6, 22.6)],
    ok: { x: 2, z: 18, why: 'dans l’enclave, un peu en retrait : tu peux tirer tout de suite.' },
    ko: [
      { x: 4.2, z: 23.4, why: 'trop bas, derrière le défenseur : la passe est coupée.' },
      { x: 5.8, z: 10.2, why: 'tu es sur ton défenseur, à la pointe : il n’y a plus personne devant le but.' },
    ],
  },

  // ---------- U13 ----------
  {
    level: 'U13', theme: 'Sortie de zone', role: 'Tu es l’ailier côté fort', carrier: go(-1.5, -28.2, 2.5, -28), me: { x: 7, z: -10 },
    mates: [mate(4, -3, -22, -6, -27.4), mate(9, -3, -15, 1, -20.6)], opps: [go(-2, -19, -4.2, -25.4), go(4, -12, 2.4, -17.6), go(9, -3, 9.4, -9)],
    ok: { x: 11.3, z: -18, why: 'à la bande, à hauteur des cercles, palette vers ton défenseur.' },
    ko: [
      { x: 2.3, z: -11.4, why: 'dans l’axe, derrière l’adversaire : passe coupée devant ton but.' },
      { x: 2.2, z: -21.8, why: 'à la place de ton centre : la bande est vide et la sortie est fermée.' },
    ],
  },
  {
    level: 'U13', theme: 'Sortie de zone', role: 'Tu es l’autre défenseur', carrier: { x: 5, z: -28 }, me: { x: -3, z: -20 },
    mates: [mate(17, 9, -11, 11.2, -18)], opps: [go(4, -18, 3.2, -25), go(9, -9, 10.6, -16), go(0, -12, -1, -16.6)],
    ok: { x: -5.5, z: -28, why: 'plus bas que le palet, de l’autre côté du but : ton partenaire peut changer de côté.' },
    ko: [
      { x: -0.6, z: -20.4, why: 'devant ton but et la passe est coupée : l’erreur la plus dangereuse.' },
      { x: 9.6, z: -19.6, why: 'sur ton ailier : plus personne de l’autre côté.' },
    ],
  },
  {
    level: 'U13', theme: 'Sortie de zone', role: 'Tu es l’ailier côté faible', carrier: { x: 11, z: -16 }, me: { x: -9, z: -15 },
    mates: [mate(4, 3, -26, 4, -25)], opps: [go(11, -7, 10.6, -12.2), go(3, -12, 4, -17), go(-3, -8, -1.4, -12.6)],
    ok: { x: 3, z: -8, why: 'tu coupes vers le milieu en avant du palet : tu sors de zone lancé.' },
    ko: [
      { x: -11, z: -9.4, why: 'trop loin : la passe traverse toute la glace et un adversaire la coupe.' },
      { x: 9.2, z: -18, why: 'collé au porteur : l’adversaire vous ferme tous les deux.' },
    ],
  },
  {
    level: 'U13', theme: 'Contre-attaque', role: 'Tu es l’attaquant sans palet', carrier: go(7, 6, 8, 12), me: { x: -4, z: 9 },
    mates: [mate(21, 0, 2, 0, 8.2)], opps: [go(7, 20, 7.4, 15.6), go(0, 20, 0.6, 15)],
    ok: { x: -2.6, z: 20.4, why: 'tu fonces au poteau éloigné : tu es une option et tu emmènes un défenseur.' },
    ko: [
      { x: 1.6, z: 9.6, why: 'au même endroit que le troisième attaquant : pas de triangle.' },
      { x: 6.8, z: 19.4, why: 'derrière le défenseur qui prend le porteur : la passe est coupée.' },
    ],
  },
  {
    level: 'U13', theme: 'Entrée de zone', role: 'Tu es l’ailier', carrier: go(-1, -2, -2, 4), me: { x: 6, z: -4 },
    mates: [mate(10, -9, -3, -9.6, 6.8)], opps: [go(-3, 14, -1.6, 8.6), go(4, 14, 3, 10), go(-8, 13, -8.8, 9)],
    ok: { x: 10.4, z: 6.6, why: 'large, lancé, et derrière la ligne bleue : le palet entre avant toi.' },
    ko: [
      { x: 7.6, z: 13.4, why: 'entré avant le palet : hors-jeu !' },
      { x: 0.3, z: 3, why: 'collé au porteur, face au mur : personne n’étire la défense.' },
    ],
  },
  {
    level: 'U13', theme: 'Cyclique', role: 'Ton ailier monte la bande', carrier: go(10, 23, 11.4, 17), me: { x: 3, z: 22 },
    mates: [mate(91, -4, 16, -1, 18.6)], opps: [go(8, 12, 11.2, 14), go(6, 21, 8.8, 18.4), go(-3, 21, -1, 21)],
    ok: { x: 9.4, z: 23.8, why: 'tu prends sa place dans le coin : il te laisse le palet en bas, et ça tourne.' },
    ko: [
      { x: 5.4, z: 20, why: 'derrière l’adversaire : la passe est coupée.' },
      { x: 10, z: 15, why: 'sur le même chemin que lui : vous vous gênez et le coin est vide.' },
    ],
  },
  {
    level: 'U13', theme: 'Permutation', role: 'Ton défenseur descend avec le palet', carrier: go(8, 9, 10, 15), me: { x: 8.6, z: 20.6 },
    mates: [mate(91, -3, 17, 0, 20)], opps: [go(8, 21, 9.4, 17.8), go(3, 17, 5.4, 15), go(-3, 22, 0.8, 21.8)],
    ok: { x: 7, z: 8.8, why: 'tu prends sa place à la pointe : il a une passe en arrière et l’équipe reste couverte.' },
    ko: [
      { x: 8.6, z: 21.4, why: 'derrière l’adversaire : la passe est coupée et la pointe est vide.' },
      { x: -1.6, z: 18.6, why: 'au même endroit que ton coéquipier : si vous perdez le palet, personne derrière.' },
    ],
  },
  {
    level: 'U13', theme: 'Jeu en zone', role: 'Ton centre est derrière le but', carrier: go(-1, 28.2, 3.4, 28), me: { x: 6, z: 15 },
    mates: [mate(8, -7, 18, -5, 21.6)], opps: [go(6, 22, 5.1, 26), go(-4, 21, -2.8, 23)],
    ok: { x: 1.8, z: 19.6, why: 'dans l’enclave, face au but : la passe sort de derrière et tu tires tout de suite.' },
    ko: [
      { x: 6.4, z: 23.7, why: 'derrière l’adversaire : la passe est coupée.' },
      { x: -4.4, z: 19.6, why: 'au même endroit que ton coéquipier : un seul adversaire vous garde.' },
    ],
  },
  {
    level: 'U13', theme: 'Zone neutre', role: 'Tu es le défenseur', carrier: { x: 4, z: -2 }, me: { x: 0, z: -4 },
    mates: [mate(17, 10, -3, 10, 2)], opps: [go(3, 7, 3.6, 1.6), go(-3, 7, -2, 2.4), go(9, 8, 9, 3.6)],
    ok: { x: -2.4, z: -9.4, why: 'en retrait et décalé : il te la remet, et vous vous regroupez.' },
    ko: [
      { x: 3.2, z: 6.4, why: 'derrière l’adversaire : la passe est coupée et ta défense est vide.' },
      { x: 5.6, z: -3.4, why: 'trop près du porteur : tu ne lui donnes aucune sortie.' },
    ],
  },
];
