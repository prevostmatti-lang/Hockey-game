# Tête haute ! 🏒

Jeu de hockey sur glace **en vue première personne** pour les enfants de 6 à 12 ans d'un club.
Objectif : apprendre à **lever la tête**, à **lire le jeu** et à **prendre la bonne décision**
(passer, tirer ou patiner) au bon moment.

Le brief complet est dans [`docs/BRIEF.md`](docs/BRIEF.md).

**📅 Programme d'entraînement** : 3 séances de 15 min par semaine, du 9 novembre 2026 à fin avril 2027, fondé sur les recommandations des fédérations et la recherche. Voir [`docs/PROGRAMME.md`](docs/PROGRAMME.md).

## Menus et jeux

- **Accueil** : logo du club, gros bouton **▶ JOUER**, et trois tuiles : 📅 Mon programme, 🎓 Tutoriel, ⚙️ Réglages. Derrière, les joueurs s'échauffent dans une patinoire pleine de public.
- **Choisis ton jeu** (bouton JOUER) : on choisit sa catégorie (U9, U11, U13), puis un jeu, **sans passer par le programme** :
  - 🏒 Sur la glace : ⚔️ **Attaque** et 🛡️ **Défense** (3 situations à étoiles), 🎲 **Situations surprises** (attaque et défense au hasard, toujours renouvelées, 3 vies : une situation est réussie avec 2 étoiles ou plus), 🥅 **Tirs au but** (5 tirs face à un gardien qui change de style à chaque tir ; en U11 et U13, un défenseur te poursuit).
  - 🧠 Cerveau de hockeyeur (2 min) : **Lis le jeu**, **Arrêt sur image**, **Mémoire de glace**.
  - Chaque jeu garde son **record** (sur l'appareil).
- **Réglages** : vue 1re ou 3e personne, palette gaucher ou droitier, son et voix, et « Comment jouer ».

## Comment on joue

Au premier lancement, l'enfant choisit **droitier** (palette à droite) ou **gaucher** (palette à gauche).
Ce choix détermine de quel côté il porte le palet, et quelles passes sont en **coup droit** ou en **revers**.
Le revers est moins fort et moins précis.

Le pouce fonctionne comme un **joystick** autour de l'endroit où il s'est posé (un repère s'affiche dessous) :

L'écran est coupé en deux zones (elles sont montrées au début de la première situation) :

| | Paysage | Portrait |
|---|---|---|
| 🕹️ **Se déplacer** | moitié gauche | moitié basse |
| 👀 **Regarder autour** | moitié droite | moitié haute |

| Geste | Action |
|---|---|
| 🕹️ Pouce dans la zone de déplacement | pousser = marche avant (plus loin = plus vite) ; on tourne du côté où le pouce pointe ; au bord du rond, vitesse et virage sont au maximum. **En portrait**, les virages sont 40 % plus doux et le joueur ralentit un peu en tournant (l'image est étroite). Marche arrière quand le pouce descend nettement sous le point de départ, retour en avant dès qu'il remonte au-dessus ; pouce sur le côté = on garde son sens de marche. Le changement de sens est quasi immédiat. Palet perdu derrière soi : le pouce vers le bas fait demi-tour vers lui. |
| 👀 Glisser (zone de vision) | tourner la tête sans changer de direction ; le regard revient devant quand on lève le doigt |
| ⬆️ Swipe rapide vers le haut (n'importe où) | passe ou tir dans la direction du swipe ; plus le swipe est rapide, plus c'est fort |
| ⬆️ Swipe **long** vers le haut | **passe levée** : le palet passe au-dessus des crosses adverses |
| 🎯 Toucher une cible sur la cage (près du but) | tir dans cette zone : haut gauche, haut droite, bas gauche, bas droite ou entre les jambières |
| Lâcher l'écran | on glisse en ralentissant |
| Double tap | freiner |

### Vue 1re ou 3e personne
Pour **regarder derrière soi**, garder le doigt posé sans bouger dans la zone de vision (côté gauche de la zone = par-dessus l'épaule gauche) ; lever le doigt ramène le regard devant.

Dans les **Réglages**, **Vue : 👁️ 1re personne / 🎥 3e personne / 🛰️ De haut** (par défaut : 3e personne).
- **🛰️ De haut** : caméra en hauteur derrière le joueur, en plongée. La profondeur de la glace occupe la hauteur de l'écran : on voit les joueurs tout autour de soi, même un peu derrière.
- **En portrait**, la 1re personne utilise un objectif « décentré » : le regard reste horizontal (pas de déformation), mais l'horizon est remonté dans le quart supérieur de l'écran et le champ est de 85° au lieu d'une vue « fish-eye » de 110°. Les joueurs paraissent environ 1,5 fois plus grands. En 3e personne, la caméra est juste derrière le joueur, à hauteur d'homme (≈ 4,3 m derrière, 2,2 à 2,6 m de haut) (repéré par un anneau jaune), qui est visible avec sa crosse et le palet ; la zone de vision fait tourner la caméra autour de lui. Les contrôles sont les mêmes. Les exercices courts du programme restent en 1re personne.

### Feintes
Partir d'un côté puis couper vite de l'autre devant un adversaire (à moins de 7 m) peut le mettre à contre-pied : il part du mauvais côté et ne peut plus prendre le palet pendant ≈ 0,7 s (plus long en U9). Devant le gardien (à moins de 12 m), il se décale un peu du mauvais côté et un trou de l'autre côté s'ouvre.

Ça ne marche pas à tous les coups : l'adversaire mord plus souvent si la coupe est vive, franche et à la bonne distance, moins souvent quand le niveau monte (`bite` dans `src/scenarios.js`), et de moins en moins si on répète la même feinte.

### Tutoriel
À l'accueil, **🎓 Tutoriel** : un parcours guidé de 2 minutes. Chaque étape est validée automatiquement quand le geste est réussi : avancer, tourner, reculer, freiner (double tap), regarder autour, faire une passe, tirer dans une cible verte. Le bouton est mis en avant tant que le tutoriel n'a pas été fait.

### Aide à la passe
Un swipe à peu près vers un coéquipier est corrigé vers lui en anticipant sa course (≈ 34° en U9, 22° en U11, 14° en U13), et la passe n'est pas plus forte que ce qu'il peut contrôler. Pour un droitier (palette à droite), une passe vers la gauche est un coup droit et vers la droite un revers ; la crosse fait le geste correspondant à l'écran.

### Retrouver le palet
- **Flèche orange** sur la glace, aux pieds du joueur : elle pointe exactement vers le palet quand il est libre ou hors de l'écran. Un **anneau orange** entoure un palet libre. Dans la vue des yeux, la flèche est posée sur la glace juste devant soi.
- **Aide au palet libre** : si le pouce pousse de son côté, le joueur s'aligne dessus, et freine s'il est trop près pour tourner ; il ne tourne donc plus autour. Le pouce de l'autre côté garde toujours la main.
- **Demi-tour** : si le palet est derrière, le pouce vers le bas fait pivoter vers lui au lieu de reculer.

### Une-deux
Dans certaines situations (signalées 🔁 avant de jouer : U9 « Le copain tout seul », U11 « 2 contre 1 », U13 « Contre-attaque »), le coéquipier à qui tu passes le palet te le **rend** si tu te démarques bien : personne à moins de 3 m de toi, ligne de passe libre, et tu es mieux placé que lui pour aller au but. Sinon il garde le palet ou joue seul.

### Réalisme
Patinoire aux coins arrondis (le palet rebondit le long de la bande), foulées et joueurs penchés en avant selon leur vitesse, lames de patins, ombres des joueurs et du palet (on voit quand il vole). Logo du club peint sous la glace au centre et sur des panneaux aux couleurs du club le long des bandes (`assets/logo-club-detoure.png`, détouré depuis `assets/logo-club.png`).

### Tir et cage
- **Swipe vers le but** : le jeu passe au ralenti et la **cage** apparaît, telle qu'on la voit depuis sa crosse (vraie vue 3D, `renderCage`), avec le gardien et 5 cibles (coins, entre les jambières). **Verte** = trou libre, **rouge** = couvert par le gardien (selon sa position, sa posture debout ou en papillon, le temps qu'il a pour glisser) ou par un défenseur sur la trajectoire. On touche une cible pour tirer dedans.
  Pendant la visée on continue de glisser : l'angle change, le gardien change d'attitude, donc de trous. Une cible qui se referme rétrécit et devient **orange**. Il faut lire son corps : **au sol en papillon**, les coins hauts sont libres ; **décalé vers un poteau**, tout l'autre côté ; **en pleine poussée**, sa crosse se lève et le palet passe entre les jambes ; **debout au centre**, il ne reste que les coins bas. Une passe l'oblige à traverser sa cage : il est en pleine poussée.
- **Coéquipiers** : en attaque, ils patinent vers un espace libre où la passe est possible et tapent la glace pour demander le palet. En U9 et U11, un **anneau vert** montre celui qui est démarqué ; en U13, à l'enfant de le voir. Avec le palet, ils esquivent et le redonnent à un joueur libre.
- **Du temps et de l'espace ?** La meilleure décision est de patiner vers la cage (sans rentrer dans le gardien : à une dizaine de mètres, on tire ou on passe).
- **Selon la catégorie** :

| | U9 | U11 | U13 |
|---|---|---|---|
| Temps pour choisir | 3 s | 2 s | 1,2 s |
| Taille des cibles | grande | moyenne | petite |
| Gardien | plus petit | normal | plus grand |

- **Trop tard** : le tir part là où on a swipé, sans aide.
- **U13 : l'angle de la crosse n'est pas l'angle du regard.** La cage est montrée depuis la palette (de côté, elle paraît plus étroite). Le tir part dans l'axe de la crosse et du corps : si on regarde le but sans s'être tourné vers lui, le tir est beaucoup moins précis, et le jeu l'explique.
- **Visée au swipe** : seule la direction du swipe compte (tout droit = devant, penché = de ce côté), pas l'endroit où le doigt se pose.
- **Le palet vole** : tirs hauts et passes levées (swipe long) montent puis retombent.

Une situation se joue ainsi :
1. Un coéquipier envoie le palet. Avant qu'il arrive, l'enfant se tourne pour repérer ses coéquipiers.
2. Il patine, passe ou tire. Les adversaires défendent : un défenseur vient au contact, d'autres marquent ou coupent les lignes de passe, et le gardien suit le palet.
3. L'action s'arrête sur un but, un arrêt, une interception, une perte de palet ou la fin du temps.
4. Un ralenti vu du dessus montre son trajet, celui du palet, et la meilleure option au moment où il a joué.

Chaque situation rapporte jusqu'à 3 étoiles :
- **👀 Radar** : il avait repéré tous ses coéquipiers avant de jouer le palet.
- **🧠 Décision** : sa passe ou son tir était la meilleure option à ce moment-là.
- **🥅 But** : son équipe a marqué.

| Catégorie | Âge | Défenseur | Aide à la visée | Durée |
|---|---|---|---|---|
| U9 | 6-8 ans | lent, laisse 1,5 s après la réception | forte | 30 s |
| U11 | 9-10 ans | moyen | moyenne | 22 s |
| U13 | 11-12 ans | rapide, presse tout de suite | faible | 18 s |

## Physique

Les lois du mouvement sont dans `src/physics.js` (sans aucune règle de jeu), testées dans `tests/physics.test.mjs`.

- **Palet** : frottement de la glace et de l'air, gravité, rebonds sur les bandes, les coins, les **poteaux** et la barre ; le filet l'avale ; il ricoche sur les corps. Calculé par pas de 3 cm au plus : rien n'est traversé, même à 100 km/h. Un tir bas glisse sur la glace, un tir haut suit un arc ; de trop loin, il retombe avant le but.
- **Tirs** : 54 km/h au maximum en U9, 67 en U11, 79 en U13, comme de vrais enfants. L'élan du patineur s'ajoute.
- **Patineurs** : inertie pour tous. La poussée faiblit avec la vitesse, il faut de la place pour freiner et tourner. En virage serré à pleine vitesse, on dérape un peu avant que les carres accrochent. Un corps pivote, il ne se retourne pas d'un coup.
- **Chocs** : les corps ont une masse et se partagent l'élan.
- **Gardien** : il est solide. Le palet rebondit sur le corps qu'on voit (jambières, bouclier, mitaine, crosse, maillot découpés en boîtes, `near` dans `src/goalie.js`), et une cible n'est verte que si un palet passe vraiment. Sa main ou sa jambe part vers le tir après un temps de réaction (`goalieHands` : 0,6 s en U9, 0,42 s en U11, 0,23 s en U13) : tirer de près, ou après une feinte, marque plus que tirer de loin. Il doit pousser pour partir et freiner. Mitaine et plastron gardent le palet ; jambières et bouclier donnent souvent un **rebond** : l'action continue jusqu'à ce que quelqu'un prenne le palet. Le gardien ne le couvre que s'il traîne devant lui sans attaquant à moins de 2,5 m ; la défense ne le dégage qu'après 1,1 s. Quand l'action s'arrête, il tient toujours le palet. Un tir bloqué par un adversaire (`blockShot`) reste en jeu de la même façon ; un palet libre (rebond, poteau) ricoche aussi sur lui (`bounceOff` dans `src/sim.js`).
- Pas de temps fixe : le résultat est le même sur un téléphone lent ou rapide.
- **Gestes** : foulée continue (glisse, poussée, retour), pas croisés en virage, bras articulés. La crosse suit réellement le palet (dribble, réception, crosse tendue vers le porteur) ; le tir s'arme, frappe, puis accompagne. Tout passe par des ressorts amortis (`gesture` dans `src/world.js`), sans saut d'une image à l'autre.
- **Gardien** : il tient sa crosse d'une seule main, en haut de la partie large, lame à plat devant les patins ; bouclier sur cette main, face au tireur ; mitaine ouverte de l'autre côté. Il prend des attitudes entières (`stances` dans `src/sim.js`) : position de base, décalé, papillon, poussée. Il ne tend jamais un bras ou une jambe seul pour fermer un trou. Gestes repris de vidéos d'entraînement de gardiens : haut et détendu quand le palet est loin, bas et large quand un tir menace ; la jambe arrière se tend et pousse ; il se relève un genou après l'autre ; collé au poteau, une jambière au sol et l'autre levée. Sur un tir haut, la bonne main va vers le palet ; sur un tir bas, il tombe en papillon.
- **Fluidité** : environ 85 000 triangles par image, public peint sauf aux premiers rangs. Réglages → Image : Auto (allège sous ~52 images/s), Fluide ou Belle ; les images par seconde mesurées y sont affichées.

## Mode Défense

Il y a 9 situations défensives (3 par catégorie). C'est l'adversaire qui a le palet et qui attaque **ton** but.
Chaque situation donne une **mission** :

| Mission | Ce qu'il faut faire | Exemples |
|---|---|---|
| Rester entre le porteur et le but | Se placer devant l'attaquant, reculer avec lui, puis piquer le palet avec la crosse | 1 contre 1, repli |
| Couper la passe | Se placer sur la ligne de passe, ou contre le receveur, et laisser le gardien prendre le tir | 2 contre 1, 3 contre 2 |
| Marquer un joueur | Rester près de l'attaquant sans palet, entre lui et le but | l'enclave, le joueur oublié |

Règles qui portent la leçon :
- **Pas de palet par derrière** : impossible de le piquer dans le dos, il faut d'abord se replacer devant l'attaquant.
- **Foncer sur le porteur se paie** : l'attaquant passe à son coéquipier laissé seul, qui marque.

Gestes du défenseur :
- **🏒 Lever la crosse** : un bouton apparaît en défense (en bas à droite en paysage, à droite au-dessus du milieu en portrait). Il s'allume en vert quand le porteur est assez près (moins de 1,8 m). Le porteur perd le palet : à toi de le prendre. Ça marche aussi de côté ou en arrivant derrière lui, quand on le rattrape.
- **🧱 Contact le long de la bande** : arriver de côté, épaule contre épaule, et le coincer contre la bande. Il s'arrête, le palet reste à ses pieds et tu le récupères : c'est le geste le plus valorisé. Le long de la bande, on ne peut pas lui piquer le palet à la crosse (il le protège avec son corps) : il faut le coincer ou lever sa crosse.
- **💪 Contact d'épaule en glace ouverte**, à vitesse raisonnable : il perd le contrôle du palet.
- **🚨 Pénalités**, comme dans les règles jeunesse (pas de mise en échec avant U15, mais le contact est permis) : contact **par derrière** (le plus grave contre la bande), ou **charge à pleine vitesse**. L'action est arrêtée et l'explication dit comment faire proprement.
- On ne traverse pas les autres joueurs.

Les 3 étoiles en défense :
- **👀 Radar** : tous les attaquants repérés avant leur première passe ou leur premier tir.
- **📍 Placement** : la mission est tenue au moins 55 % du temps, ou le palet est récupéré par le joueur lui-même.
- **💪 Récupéré** : l'équipe a récupéré le palet, ou a tenu jusqu'au bout sans encaisser de but. Un arrêt du gardien ne compte pas.

Sur le ralenti, un **rond vert** montre où le joueur aurait dû être au moment clé.

## Lancer le jeu

Aucune installation nécessaire, il suffit d'un petit serveur web local :

```bash
npm start          # ou : python3 -m http.server 8080
```

Puis ouvrir http://localhost:8080. Sur ordinateur : ↑ pour patiner, ↓ pour reculer, ← → pour tourner, B pour freiner, espace pour tirer tout droit. On peut aussi swiper à la souris.

Pour tester sur téléphone ou tablette, le plus simple est d'activer **GitHub Pages** sur ce dépôt
(Settings → Pages → branche, dossier racine). Le jeu peut ensuite être « ajouté à l'écran d'accueil »
et fonctionne **hors ligne**, ce qui est pratique à la patinoire.

## Tests

```bash
npm test
```

Les tests vérifient deux choses :
- le moteur d'évaluation trouve bien la meilleure option prévue pour chaque situation ;
- la simulation se comporte correctement en attaque : passe reçue, but en 2 contre 1, tir dans un coin, arrêt du gardien, palet volé, revers plus faible, patinage ;
- la défense récompense le bon comportement : bien marquer évite le but, foncer sur le porteur laisse l'attaquant seul marquer, rester immobile ne récupère rien, on ne pique pas le palet par derrière.

## Ajouter une situation

Les situations sont de simples données dans [`src/scenarios.js`](src/scenarios.js) : positions du joueur, du passeur,
des coéquipiers et des adversaires, avec un déplacement optionnel (`to`). On indique la meilleure option attendue
dans `expect`, puis `npm test` confirme que le moteur est d'accord.

## Organisation

```
index.html            page unique
css/style.css         interface (menus, HUD, résultats)
src/main.js           déroulement du jeu, contrôles tactiles (patiner, tourner, swipe)
src/goalie.js         gardien : équipement, postures et volumes sur lesquels rebondit le palet
src/sim.js            simulation : patinage, palet, gardien, coéquipiers et adversaires
src/world.js          rendu 3D (three.js) : patinoire, joueurs, caméra
src/evaluate.js       note les options : lignes de passe, marquage, angle de tir, espace
src/scenarios.js      les situations d'attaque et de défense
src/generator.js      variantes de situations (miroir, décalages, numéros), vérifiées
src/program.js        calendrier et contenu des séances du programme
src/drills.js         exercices courts : Lis le jeu (HEADspeed), Arrêt sur image, Mémoire de glace
src/diagram.js        ralenti vu du dessus
src/audio.js          sons synthétisés et voix off française
sw.js                 fonctionnement hors ligne
vendor/               three.js r160 (licence MIT)
```

## Modèles 3D

Les joueurs sont modelés sous Blender d'après les planches générées avec Canva (`tools/unity_art/joueur/planches/`).
`python3 web.py` (dans `tools/unity_art/joueur/`) fabrique les pièces, les allège (15 000 triangles de près, 5 000 de loin),
calcule les ombres fines, puis écrit `player.bin` et ses images bleue et rouge. Le numéro et le logo du club sont posés par
`src/world.js`. S'il ne se charge pas, le jeu garde ses anciens joueurs dessinés.

Le gardien suit la planche `gardien.png` : masque, gants, jambières et crosse sont faits sous Blender
(`python3 atelier.py` puis `python3 web.py` dans `tools/unity_art/gardien/`) ; maillot, culotte et patins sont ceux du joueur,
élargis par les protections (`src/goalie.js`). L'essai Unity garde l'ancien gardien et l'ancien joueur.
Le résultat des deux outils est dans `assets/models/`.

## Essai Unity

Version en cours d'essai, à part du jeu actuel : [essai-unity/](https://prevostmatti-lang.github.io/Hockey-game/essai-unity/).
Le joueur patine vers la cage, swipe vers le haut pour tirer, puis touche un trou ouvert.
Un changement de côté rapide devant la cage est une feinte. Elle ne marche pas à tous les coups (une feinte vive passe environ 1 fois sur 2 en U9, 1 fois sur 3 en U11, 1 fois sur 4 en U13, moins si on répète ; un petit virage ne compte pas) : quand le gardien mord, un trou s'ouvre et l'essai rapporte une ⭐ de plus.
À la fin de la 4e partie, puis des 9e, 13e, 18e…, un message rappelle que rien ne remplace le vrai entraînement (même règle dans le jeu complet : `trainReminder`).
Le gardien est solide, comme dans le jeu complet : le palet rebondit sur le corps qu'on voit (`Near` dans `Goalie.cs`), les cibles montrent la place réelle (`Measure` dans `Game.cs`) et sa main ou sa jambe part après un temps de réaction (`hands` : 0,6 s en U9, 0,5 s en U11, 0,26 s en U13). `HockeyBuild.Shots -quoi arrets` mesure la part de buts et les palets passés à travers (0 attendu, rebonds compris).
Comme dans le jeu complet, l'essai ne s'arrête sur un arrêt que si le gardien tient le palet (mitaine, ou couché dessus) : sinon c'est un rebond (`State.Loose`), avec flèche et anneau orange, aide au palet libre et demi-tour ; un poteau remet aussi le palet en jeu. En portrait, les virages sont 30 % plus doux (moins que dans le jeu complet : ici la caméra ne tourne qu'à moitié, et les feintes doivent rester possibles). `HockeyBuild.Shots -quoi rebonds` les mesure.
Pendant le tir, le temps ralentit et la caméra suit le palet jusqu'au filet (`shotSlow` et `shotSide` dans `src/main.js`, `Slow` et `View` dans `Game.cs`).
Dans un virage appuyé, les joueurs font des pas croisés, d'après la fiche « Entraîneur 1 » de Hockey Canada (trajet des patins : `src/gait.js`, recopié dans `Skater.cs`).

```
unity/Assets/Scripts/Game.cs      déroulement, patinage, tir, arrêts, caméra
unity/Assets/Scripts/Goalie.cs    gardien : équipement et postures
unity/Assets/Scripts/Skater.cs    joueur : équipement et gestes
unity/Assets/Scripts/Cage.cs      poteaux, barre, filet souple, gourde
unity/Assets/Scripts/Puck.cs      physique du palet
unity/Assets/Scripts/Rink.cs      glace, bandes, gradins ; Crowd.cs : public
unity/Assets/WebGLTemplates/      page web : menu, score, messages, lecture des gestes
unity/Assets/Editor/HockeyBuild.cs  Setup (réglages), Shots (captures et test des tirs), Web (fabrication)
unity/Assets/Scripts/Gear.cs      lecture des pièces fabriquées sous Blender
unity/Assets/Shaders/             tissu et équipement (Tenue) ; glace en trois couches : décor reflété (GlaceFond), joueurs à l'envers (Reflet), glace peinte et rayée (Glace)
tools/unity_art/                  dessins : panneaux (signs.html), traces de patins (glace.py), public (public.py : personnes CC0 de mint.gg rendues sous Blender)
tools/unity_art/gardien/          gardien fabriqué sous Blender (module Python `bpy`), dans l'ordre :
                                  tenue.py .016 6 .08 maillot (tissu), habit.py (dessin du maillot),
                                  atelier.py (pièces et planche), voir.py debout (image de contrôle), verif.py (rien ne traverse ni ne dépasse),
                                  ombre.py (ombres fines), export.py (vers Unity).
                                  Visage : corps libre MakeHuman (CC0), dépôt makehumancommunity/mpfb2.
tools/unity_art/joueur/           joueur, avec les mêmes outils. Depuis ce dossier, `SORTIE=<dossier> PYTHONSAFEPATH=1 PYTHONPATH=.:../gardien` puis :
                                  atelier.py (pièces), ../gardien/tenue.py .014 4 .03 maillot, ../gardien/habit.py,
                                  voir.py face (image de contrôle), ../gardien/ombre.py, envoi.py (vers Unity).
```

Fabrication avec Unity 6000.7.1f1 : menu « Hockey » dans l'éditeur, ou `unity run <projet> -- -buildTarget WebGL
-executeMethod HockeyBuild.Web` ; le résultat (`Web/`) se copie dans `essai-unity/`.
