# Consignes de travail

- Répondre en français, avec des mots simples.
- Avant chaque gros chantier (modèles 3D, graphismes, animation, sons, tests), chercher ce qui peut mieux faire le travail : connecteurs déjà branchés, skills, plugins, API et outils gratuits. Les proposer tout de suite, avec leur prix et leurs limites, sans attendre qu'on les demande.
- Tout doit rester gratuit. Demander avant d'installer un outil venu d'ailleurs ou d'utiliser des crédits.
- Garder `src/physics.js` et Three.js r160 sans build. Le jeu doit rester fluide sur téléphone et tablette.
- Lancer `npm test` après chaque changement.
- Tâches annexes longues et indépendantes : les confier à une autre conversation (consigne courte et complète, modèle plus léger si la tâche est simple, archivée une fois finie) pour économiser les crédits. Les petites tâches restent ici : ouvrir une conversation a aussi un coût. Jamais deux conversations sur les mêmes fichiers.

# Priorités (essai Unity)

Une vraie simulation de hockey, crédible à l'œil et physiquement, sur navigateur de téléphone. Une seule mission à la fois, dans cet ordre :
1. gardien, reconstruction graphique (faite, à valider par l'utilisateur) ; 2. joueur, reconstruction graphique (crosse, posture et gants refaits, à valider par l'utilisateur) ; 3. déplacements du joueur, avec une mécanique de tir très réaliste (appuis, flexion du manche, poignets, accompagnement) ; 4. déplacements et lecture du jeu du gardien ; 5. palet et crosse ; 6. glace vivante ; 7. fluidité sur téléphone.
- En pause : public, tribunes, plafond, décor.
- Le gardien ne connaît jamais la trajectoire avant le tir. Ne pas truquer pour obtenir un pourcentage de buts : le mesurer seulement. Ne pas abîmer les commandes au doigt.
- Valider à l'œil : photos avant/après de même cadrage, vidéos à vitesse réelle et au ralenti ; les tests ne suffisent pas.
- Travailler sur une version réversible.
- **Exigence graphique.** Référence du gardien : `tools/unity_art/joueur/planches/gardien.png` (bleu n° 30). Pour chaque pièce : relever les formes sur la référence avant de modeler, comparer côte à côte sous le même angle, noter soi-même les écarts et les corriger, recommencer jusqu'à ce qu'il n'en reste pas de visible. Ne jamais montrer une pièce que l'utilisateur devrait corriger à notre place.

# Mémoire technique (essai Unity)

**Deux jeux, un dépôt.** Jeu complet : three.js r160 à la racine (`src/`). Essai Unity : `unity/Assets/`, publié dans `essai-unity/`. Unity 6000.7.1f1, URP 17.7.0, Input System 6.7.0, Blender 5.3.1 (modèles dans `tools/unity_art/`).
**Cible : navigateur de téléphone (WebGL).** Donc URP ; HDRP, ray tracing et brouillard volumétrique n'y marchent pas. Aucune animation enregistrée, aucun moteur physique Unity : tout est calculé dans les scripts.
**Rendu.** La vraie lumière de la salle est calculée d'avance par Cycles, rangée par sommet ; un panorama HDR sert aux reflets, 8 sondes aux joueurs. Deux profils (`Game.Ultra`) : « ultra » sur ordinateur, léger sur téléphone ; `?ultra` ou `?leger` dans l'adresse force le choix.

| Script | Rôle |
|---|---|
| `Game` | déroulement, patinage (`Skate`), tir, feintes, gardien (`Keep`), caméra (`View`), finesse d'image (`Ease`) |
| `Rig` / `Skater` / `Goalie` | squelette / gestes du joueur, crosse qui plie (`Bend`) / postures du gardien (équipement propre à l'essai Unity ; `src/goalie.js` garde l'ancien) |
| `Puck` / `Cage` | palet par petits pas / filet souple et gourde |
| `Rink` / `Miroir` / `Crowd` | patinoire (`arene.bytes`) / 2e caméra pour le reflet dans la glace / public assis |
| `Shaders/` | `Patinoire.hlsl` (lumière et reflets communs), `Glace`, `Arene`, `Vitre`, `Public`, `Tenue` (tissu, casque, peau), `Lueur` |
| `Replay` | ralenti télé après un but (os, palet, filet rejoués) |
| `Sfx` / `Snow` / `Hud` | sons calculés avec écho / neige et traces / affichage |
| `Editor/HockeyBuild` | `Setup` (matières), `Shots -quoi …` (captures et mesures), `Web` (fabrication) |

**Réglages validés.** Ligne droite 8 m/s, virage appuyé 6,2. Accroche 11,5 m/s² portrait, 13,5 paysage : vitesse de rotation = accroche / vitesse, au plus 1,8 et 2,6 rad/s. Palet : glace 0,7 m/s², air 0,0034 v², rebond de bande 0,65 (lent) à 0,42 (fort), frottement 0,2. Rebond sur le gardien : 4 à 7 m/s, sinon le palet sort de la zone. Gardien : il vise où le palet sera dans 0,15 s, réagit au tir en 0,41 / 0,35 / 0,28 s (U9, U11, U13), avec des gestes plus lents et une lecture moins juste chez les petits (`quick`, `misread`).
**Refaire les images.** `tools/unity_art/arene/` : `arene.py` (Blender : lumière, reflets), puis `sortie.py`, `usure.py`, `glace2.py`. **Joueur** : `patineur/` : `tenue.py` (tissu, ~1 min), `tenue.py dessin` et `tenue.py dessin gaucher`, `crosse.py`, `tete.py`, `faire.py` (pièces sculptées), `gant3d.py`, `unity.py` (export) ; contrôle : `voir_tout.sh` (à côté de `planches/position.png`). **Gardien** : `portier/` : `atelier.py` (pièces dures), `crosse.py` puis `prise.py` (inclinaison, à garder égale à `Goalie.cs`), `tenue.py` puis `tenue.py dessin` (maillot en tissu simulé), `mains.py` (filet), `tete.py` (grille), `unity.py` (export, bleu changé en rouge). Contrôle : `entier.py` et `gros.sh` (à côté de la planche), `plie.py` (habits au papillon). Dossier de travail : variable `SORTIE`.
**Mesures à refaire après un changement :** `physique,arrets,rebonds,bandes,croise,ralenti,vitesse`, `lecture` pour le retard du gardien sur le palet et ses temps de réaction, `film` pour cinq arrêts image par image, `video` pour le joueur suivi de face (droitier, gaucher), et `reference` pour les photos (`-telephone` : profil léger). Attendu : 0 tir à travers le gardien (au plus un palet lent bousculé par une jambière sur 200 tirs), rebonds repris presque tous, buts dans un trou ouvert ≈ 45 % à tous les âges (les grands tirent plus fort, leur gardien réagit plus vite ; surtout but à moins de 11 m, surtout arrêt au-delà), feintes vives 10 à 30 %, feintes molles 0 %, image ≈ 20 à 25 ms sur le Mac en ultra, miroir compris (à remesurer Mac au repos).
**Joueur.** Tout est calculé pour un droitier ; le gaucher est le même en miroir (`Skater.Shape`), avec une deuxième image où numéro et écusson sont retournés. Prise : pouces vers la palette, paumes face à face, manchettes vers le haut. Taille et grosseur de tête selon l'âge : `size`, `skull` dans `Game.Levels`.
**Gants.** `patineur/gant3d.py` (15 s) : modèle généré par TRELLIS.2 à partir de `images/gant-dos.png` (`modeles/gant.npz`, main ouverte), refermé par calcul sur le manche ; pouce et dessous de manchette ajoutés d'après la planche ; même image pour les deux mains ; `gants.py` ne garde que le repère de la main. Contrôle : `voir_gant.py L|R`, puis `voir_tout.sh` de près côté paume. Pour une autre pièce : une vue nette, entière, sans objet tenu, détourée par `detoure.py` ; un poing fermé donne un résultat inutilisable. Générateur : la page `Upsampler/trellis-2` avec le compte de l'utilisateur (celle de Microsoft dépasse la durée gratuite) ; `generer3d.py` demande une clé dans les « Network secrets » ; le connecteur Hugging Face ne peut pas lancer de générateur. Le modèle brut a des parois doubles : reconstruire la peau extérieure avant d'alléger. Reste : en virage penché à gauche, le coude du haut monte au-dessus de l'épaule ; le reculer casse le poignet (essayé).
**Pièges.** Les gants et le maillot du joueur sont faits dans la posture `patineur/os-joueur.txt` : si la prise ou la posture change dans `Skater.cs`, relancer `Shots -quoi patineur`, recopier `Captures/os-joueur.txt` (ligne `joueur/crosse` nommée `stick`) et refaire les pièces. Le maillot du gardien est cousu dans la posture `portier/os-debout.txt` : si la position de base change dans `Goalie.cs`, recopier `Captures/os-*.txt` et refaire `tenue.py`. Les filtres audio d'Unity ne marchent pas en WebGL (l'écho est dans les sons). Un effet d'image presque nul mais pas nul brouille tout l'écran : le mettre à 0. Resserrer ou élargir les virages change les feintes.
Une image non compressée passe inaperçue : lire la liste des poids à la fin du journal `web*.log`.
**Pas encore fait.** Déplacements du gardien au poteau (RVH) et en poussée, contacts entre joueurs, autres types de tirs, usure de la glace entre les essais, essai sur un vrai téléphone.
