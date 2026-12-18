# Projet TANDEM — Journal de bord

Dec 16, 2026 · @Kuuchara

Cours d’IoT · équipe de 2 · septembre à décembre 2026. **Journal personnel du membre A. Le coéquipier (membre B, responsable du Raspberry Pi) n’apparaît que pour le contexte**.

## Résumé du projet

Un petit robot de bureau sur Raspberry Pi qui se promène sur une table et obéit à la voix. On maintient un bouton, on parle, et le robot envoie la commande par **MQTT** à un **ESP32** qui allume une lampe (une DEL rouge pour la démo). Le robot répond aussi à des questions simples (Wikipédia, météo, heure). La réponse s’affiche sur son écran OLED et est lue à voix haute si un haut-parleur est branché.

Chaîne finale :

```
voix → ReSpeaker 2-Mic HAT → Pi Zero 2 W (robot) → courtier MQTT (portable) → ESP32 → DEL
```

La conception de départ (septembre) visait plus grand : deux robots, un dans chaque maison, qui s’échangent des messages vocaux par un courtier MQTT sur Internet. Le projet a été réduit en cours de route ; les écarts et leurs raisons sont expliqués plus bas.

## Journal semaine par semaine

| Sem. | Dates | Activité principale | Trace écrite |
| --- | --- | --- | --- |
| 1 | 31 août – 6 sept. | Idéation et cadrage | Oui |
| 2 | 7 – 13 sept. | Architecture, document de conception rév. A et B | Oui |
| 3 | 14 – 20 sept. | Version française du document | Oui |
| 4 | 21 – 27 sept. | Inventaire des pièces | Oui |
| 5 | 28 sept. – 4 oct. | Présentation PowerPoint, rév. C | Oui |
| 6 | 5 – 11 oct. | Début de la conception avec génie mécanique, montage en équipe, recherches | Oui |
| 7 | 12 – 18 oct. | Suite du montage, ajustements de l’électronique, recherches | Oui |
| 8 | 19 – 25 oct. | Premier script MQTT, courtier local | Oui |
| 9 | 26 oct. – 1er nov. | Suite de la collaboration avec génie mécanique, rencontres | Oui |
| 10 | 2 – 8 nov. | Rencontres avec génie mécanique | Oui |
| 11 | 9 – 15 nov. | Préparation de la démo | Oui |
| 12 | 16 – 22 nov. | Nœud lampe ESP32, mise en service du Pi, démo de secours, première impression du boîtier | Oui |
| 13 | 23 – 29 nov. | Retours à génie mécanique sur la première impression | Oui |
| 14 | 30 nov. – 6 déc. | Impressions et retours, recherches Google Home | Oui |
| 15 | 7 – 13 déc. | Google Home (abandonné), choix des capteurs IR, réponses aux questions | Oui |
| 16 | 14 – 20 déc. | Journal de bord | Oui |

### Semaine 1 — 31 août au 6 septembre

- **2 sept.** Définition de l’idée : un robot de bureau qui se déplace, ne tombe pas de la table et sert d’assistant vocal.
- Contraintes notées : environ 13 semaines, 2 personnes, budget presque nul, pièces déjà en main (souvent en double).
- Le volet assistant est ajouté parce que le cours exige un **projet connecté**. Objectif : que ce soit intéressant, pas meilleur que Google.
- Nouvelle idée : **deux** robots, un chez chaque coéquipier, qui s’échangent des messages par Wi-Fi.
- **Problème :** aucun énoncé écrit n’a été fourni. On ne sait pas exactement ce que « connecté » doit vouloir dire.

### Semaine 2 — 7 au 13 septembre

- **9 sept.** Choix de **MQTT** avec un courtier infonuagique joignable depuis les deux maisons (pas de redirection de ports).
- Relais vocal simple d’abord (enregistrer, publier, rejouer), compréhension de la parole ensuite.
- Home Assistant et Google Smart Home écartés comme routeurs de commandes : trop de configuration pour un résultat peu visible.
- Détection de vide : capteurs **infrarouges** vers le bas au lieu des ultrasons (zone morte d’environ 2 cm, sortie ECHO en 5 V).
- Déclenchement par bouton plutôt que par mot d’éveil ; le portable fait la reconnaissance vocale, car le Pi Zero W est trop faible.
- **Livrable :** document de conception rév. A, puis rév. B (exigences, architecture, sujets MQTT, schéma d’interconnexion, broches, jalons, pièces manquantes), exporté en Word.

### Semaine 3 — 14 au 20 septembre

- **15 sept.** Traduction complète du document de conception en français.
- Noms des robots remplacés par des noms de code : système **TANDEM**, **nœud A** et **nœud B**.

### Semaine 4 — 21 au 27 septembre

- **Inventaire des pièces** disponibles pour le robot, à comparer avec la liste des pièces manquantes du document de conception (micro, audio, capteurs IR, batteries, nœud lampe).

### Semaine 5 — 28 septembre au 4 octobre

- **30 sept.** Présentation PowerPoint au ton « pitch professionnel » pour l’enseignant, tirée de la rév. C du document. La diapositive des coûts est retirée de l’ouverture.
- **Précision de portée :** le robot A allume une lampe de son propre côté par la voix. Agir dans l’autre maison exige un robot B là-bas : c’est un bonus.
- **Réaction de l’enseignant :** projet approuvé, avec un commentaire : s’assurer d’utiliser **Home Assistant**.
- **Décision de l’équipe :** ne pas utiliser Home Assistant, en raison des complications.

### Semaine 6 — 5 au 11 octobre

- **Début de la conception du robot** avec l’étudiant de génie mécanique.
- **Montage du robot en équipe**, avec le coéquipier. Branchement des composants électroniques au Pi.
- **Recherches personnelles.** **Sujets variés : les pièces, les technologies du projet et la résolution de problèmes.**

### Semaine 7 — 12 au 18 octobre

- **Ajustements de l’électronique** pour améliorer son fonctionnement.
- **Suite du montage du robot en équipe**, avec le coéquipier. Le ReSpeaker, le pont en H DRV8833, les moteurs, l’écran OLED et l’UPS-Lite sont branchés, mais pas encore installés dans le boîtier.
- **Recherches personnelles.** **Sujets variés : les pièces, les technologies du projet et la résolution de problèmes.**

### Semaine 8 — 19 au 25 octobre

- **21 oct.** Premier script Python : écoute une commande vocale et la publie sur un courtier MQTT (paho-mqtt). Essai de la synthèse vocale.
- Découverte de HiveMQ, courtier public gratuit.
- **Problème :** le Wi-Fi de l’école bloque les ports MQTT, donc HiveMQ est injoignable en classe.
- **Solution :** courtier **Mosquitto** sur le portable, en réseau local. En présentation, on explique qu’il serait normalement en ligne ; changer l’adresse suffit pour y passer.
- Script `broker.sh` (démarrer, arrêter, surveiller) et tests manuels avec `mosquitto_pub` et `mosquitto_sub`.

### Semaine 9 — 26 octobre au 1er novembre

- **Suite de la collaboration avec les étudiants de génie mécanique.**
- Rencontres et discussions pour présenter le projet et s’entendre sur leur rôle. Sujets abordés en semaines 9 et 10 : dimensions du boîtier, emplacement des composants, fixation des roues et des moteurs, ouvertures et accès.

### Semaine 10 — 2 au 8 novembre

- **Suite des rencontres avec les étudiants de génie mécanique.**
- Suite des discussions sur la conception du robot, sur les mêmes sujets qu’en semaine 9.

### Semaine 11 — 9 au 15 novembre

- **11 nov.** Objectif de démo fixé : le courtier en place et au moins une commande vocale, « open the light ».
- Décision : la lampe sera pilotée par un **ESP32**, pas par le Pi.

### Semaine 12 — 16 au 22 novembre

- **16 nov.** Câblage : GPIO 23 → résistance 220 Ω → DEL rouge → GND, avec un schéma pour éviter les erreurs.
- Programme Arduino de l’ESP32 (PubSubClient) : écoute `home/robot/light/set`, publie l’état sur `home/robot/light/state` et sa présence sur `home/robot/status`.
- Script `set_wifi.sh` pour garder le mot de passe Wi-Fi hors du code partagé.
- **Test réussi :** voix → courtier → ESP32 → la DEL s’allume et s’éteint.
- Paquet complet avec instructions (« Voice Light Project ») envoyé au coéquipier, qui a le Pi.

| Problème | Solution |
| --- | --- |
| Téléversement échoue à 921 600 bauds | Vitesse à 115 200 |
| Port USB occupé | Fermer le moniteur série de l’IDE |
| ESP32 bloqué à la connexion Wi-Fi | 3 essais, puis redémarrage automatique |
| Réseau invisible pour l’ESP32 | Utiliser un réseau **2,4 GHz** |
| Script qui plante sans courtier | Vérifier la connexion avant d’envoyer, attendre 10 s au démarrage |

- **18 nov.** Changement de réseau : nouveau Wi-Fi et nouvelle adresse du courtier, nouveau téléversement. La broche 23 n’est pas accessible sur ma carte, donc la DEL passe sur la **GPIO 32**.
- Le même jour, le coéquipier pousse le code complet du robot (Pi Zero 2 W : déplacement, moteurs, écran, push-to-talk).
- **Problème :** impossible de joindre le Pi en SSH ; il n’apparaît pas sur le partage de connexion.
- **Décision :** pour la présentation, le **portable capte la voix** et commande l’ESP32 par MQTT. La chaîne MQTT est démontrée même sans le Pi.
- **Résultat de la présentation :** démo réussie, la commande vocale a allumé et éteint la DEL.
- **Première impression du boîtier reçue** de l’étudiant de génie mécanique au cours de la semaine.

**Contexte : mise en service du Pi par le membre B (17 et 18 nov.)**

- **17 nov., soir.** Réparation de Raspberry Pi Imager sur son PC, pour préparer la carte SD.
- **18 nov., de 0 h 50 à 6 h 40 environ.** Écriture du programme du robot (déplacement, commandes vocales, visage, batterie), d’abord testé en simulation, puis installation sur le Pi.
- À ce stade, le robot est câblé, mais **ni le boîtier ni les roues ne sont installés** : les moteurs tournent à vide.
- **Vers 5 h 23 :** premier accès SSH au Pi, par le Wi-Fi de la maison. Le partage de connexion reste configuré pour la démo.
- **Vers 5 h 55 :** remplacement du Pi Zero W par un **Pi Zero 2 W**, avec la même carte SD.
- **Vers 6 h 10 :** premier essai complet sur le Pi. Le robot démarre seul, se connecte au courtier et obéit à `stop` et `spin` envoyés du PC.
- **Vers 6 h 15 :** commandes vocales réussies sur le Pi (« spin », « stop », « turn on the light »). Le courtier reçoit bien `ON` sur `home/robot/light/set` ; la lampe n’était pas branchée pendant cet essai.
- **Vers 6 h 20 :** dépôt Git créé et classé par appareil. Le Pi récupère ensuite la dernière version du code à chaque démarrage.

| Problème (Pi) | Cause | Solution ou état |
| --- | --- | --- |
| Un moteur tourne à pleine vitesse au démarrage | Pas établie avec certitude ; le moteur droit était sur GPIO 12/13 et non sur les broches prévues | Broches corrigées dans le code et gardées à l’état bas dès l’allumage |
| Installation automatique au premier démarrage : plusieurs échecs | Bibliothèque d’écran impossible à compiler sur le Pi Zero, puis service d’installation qui ne démarre pas | Abandonnée ; installation à la main par SSH, écran piloté directement |
| Pi injoignable en SSH | Le PC n’a pas de Wi-Fi et le partage de connexion isole le Pi ; l’essai par câble USB échoue aussi | Pi placé sur le même réseau que le PC |
| Écran, jauge et puce audio absents du bus I²C | Broches I²C du Pi Zero W probablement endommagées (bus bloqué même sans aucune carte) | Passage au Pi Zero 2 W |
| « turn on the light » entendu « turn on the » | Enregistrement coupé dès que le bouton est relâché | Enregistrement prolongé de 0,6 s |
| Les moteurs ne tournent que dans un sens | Connexions IN1 et IN4 du DRV8833 brisées | Soudure à refaire au 18 nov. |
| Écran OLED sans réponse fiable | Soudures ou écran défectueux | Non réglé au 18 nov. |
| Jauge de batterie non détectée | Contacts à ressort I²C de l’UPS-Lite | Non réglé au 18 nov. ; l’alimentation par batterie fonctionne |

### Semaine 13 — 23 au 29 novembre

Semaine chargée.

- **Retours à l’étudiant de génie mécanique** sur la première impression, reçue en semaine 12. À corriger : les dimensions, l’emplacement des ouvertures, et la qualité ou la solidité de l’impression.

### Semaine 14 — 30 novembre au 6 décembre

Semaine chargée.

- **Suite des tests d’impression et des retours** avec l’étudiant de génie mécanique.
- **Recherches sur Google Home** : comment y brancher le robot et ce que ça demande. Aucun code à ce moment-là ; le pont a été codé en semaine 15.

### Semaine 15 — 7 au 13 décembre

- **9 déc.** Intégration Google Home, promise par l’équipe pour que le projet ait l’air d’un vrai assistant : pont entre Google Home et MQTT, exposé par un tunnel Cloudflare. Test local réussi avec un faux ESP32.
- **9 déc., soir (membre B).** Recherche du capteur de vide : **2 modules TCRT5000** à sortie numérique, aux coins avant, vers le bas, à 2–10 mm de la table et alimentés en 3,3 V. Pour une table noire ou lustrée, plutôt un Sharp GP2Y0D805Z0F.
- **13 déc.** Configuration dans la console Google Home. **Problèmes :** console figée, adresse du tunnel qui change à chaque redémarrage, « domicile » obligatoire dans l’application.
- **Décision :** abandon de Google Home, comme le document de conception le recommandait. Retour au dépôt du coéquipier, fichiers de l’essai retirés.
- **13 déc.** Nouvelle fonction : le robot répond aux questions (même geste que pour la lampe) :
  - « What is a black hole? », « Who is Marie Curie? » → Wikipédia ;
  - « What’s the weather (in Paris)? » → Open-Meteo ;
  - « What time is it? », « What can you do? » → sans Internet.
- La réponse défile sur l’écran OLED, est publiée sur `robot/<nom>/answer` et est lue avec espeak-ng si un haut-parleur est branché.
- Testé sur le portable, **pas encore sur le Pi**. Demande de fusion (PR) envoyée et fusionnée le soir même dans le dépôt de l’équipe.

### Semaine 16 — 14 au 20 décembre

- **16 déc.** Rédaction du journal de bord à partir des notes, du document de conception et de l’historique Git.
- **État du montage au 16 déc. :** l’impression des pièces n’est pas terminée, donc les composants ne sont pas encore installés dans le châssis. Ils sont débranchés temporairement pour tester le Pi seul : il démarre, rejoint le Wi-Fi et lance le programme du robot à jour.
- **Reste à faire au 16 déc. :** finir d’imprimer les pièces, rebrancher et installer les composants, tester les réponses aux questions sur le vrai robot et faire la présentation finale.

## État du système

| Fonction | État |
| --- | --- |
| Commande vocale « turn on / off the light » → ESP32 | ✅ Fonctionne (chaîne complète testée sur portable ; sur le Pi, testée le 18 nov. jusqu’au courtier) |
| Courtier MQTT Mosquitto local | ✅ Fonctionne |
| Déplacement autonome (marche aléatoire chronométrée) | 🟡 Codé par le membre B ; moteurs testés sur le Pi le 18 nov., sans roues ni châssis |
| Commandes robot `roam`, `stop`, `spin` (voix ou MQTT) | ✅ `stop` et `spin` testées sur le Pi par la voix et par MQTT |
| Visage animé sur OLED, DEL d’état du ReSpeaker | 🟡 Codé ; écran OLED défectueux lors des essais du 18 nov. |
| Surveillance batterie, arrêt propre à 5 % | 🟡 Codé ; jauge non détectée sur le Pi le 18 nov. |
| Réponses aux questions (Wikipédia, météo, heure) | 🟡 Codé et testé sur portable, pas sur le Pi |
| Voix de sortie (haut-parleur) | 🟡 Prévu, dépend d’un haut-parleur |
| Installation des composants dans le châssis | ❌ Pas encore faite au 16 déc. : impression des pièces à terminer |
| Détection de vide (capteurs IR) | ❌ Non réalisée : modèle de capteur choisi le 9 déc., broches libres prévues |
| Deuxième robot et messages vocaux entre maisons | ❌ Non réalisés |
| Courtier en ligne avec TLS | ❌ Remplacé par un courtier local (Wi-Fi de l’école) |

## Sujets MQTT

| Sujet | Émetteur | Valeurs |
| --- | --- | --- |
| `home/robot/light/set` | Robot (voix) | ON, OFF, TOGGLE |
| `home/robot/light/state` | ESP32 | ON, OFF |
| `home/robot/status` | ESP32 | online, offline (testament) |
| `robot/<nom>/cmd` | N’importe qui | roam, stop, spin |
| `robot/<nom>/state` | Robot, aux 5 s | JSON : mode, batterie, signal Wi-Fi, dernière phrase |
| `robot/<nom>/status` | Robot | online, offline (testament) |
| `robot/<nom>/heard` | Robot | Chaque phrase reconnue, en texte |
| `robot/<nom>/answer` | Robot | Réponse à une question |

## Matériel final

- **Raspberry Pi Zero 2 W** (le Pi Zero W v1 avait des broches I²C endommagées).
- **UPS-Lite** avec batterie LiPo 1000 mAh et jauge MAX17040, sous le Pi.
- **ReSpeaker 2-Mic Pi HAT** (Keyestudio) : 2 micros, codec WM8960, 3 DEL APA102, bouton.
- **DRV8833** (pont en H double) et 2 petits moteurs CC 3,3 V.
- **Écran OLED** I²C 128×64.
- **ESP32** + DEL rouge + résistance 220 Ω (nœud lampe).
- Portable : courtier Mosquitto.

**Contraintes respectées dans le code**

- Les moteurs sont alimentés en 5 V mais prévus pour 3,3 V : le rapport cyclique PWM est plafonné à 0,65.
- Une seule batterie alimente tout : les moteurs accélèrent progressivement (0,25 s) pour éviter qu’une chute de tension fasse redémarrer le Pi.
- Les moteurs s’arrêtent à la sortie du programme, sur une erreur ou sur un signal d’arrêt, et pendant qu’on parle (pour garder leur bruit hors de l’enregistrement).

## Écarts entre la conception et la réalisation

| Conception (sept.) | Réalisation (déc.) | Raison |
| --- | --- | --- |
| Deux robots dans deux maisons | Un robot | Temps et accès au matériel ; le relais entre maisons restait un bonus |
| Courtier en ligne, TLS | Mosquitto local sur le portable | Le Wi-Fi de l’école bloque MQTT |
| Pi Zero W v1 | Pi Zero 2 W | I²C du premier Pi endommagé |
| Micro I²S + ampli MAX98357A | ReSpeaker 2-Mic HAT | Pièce déjà disponible, micros intégrés |
| Reconnaissance vocale sur le portable | Service Google sur le Pi (Internet requis) | Plus simple, le Pi Zero 2 W suffit |
| Détection de vide par IR | Non réalisée | Capteurs pas encore achetés en novembre, la priorité allant à la démo ; modèle choisi le 9 déc. seulement |
| Ruban DEL 5 V | DEL rouge sur ESP32 | Suffisant pour démontrer |
| Deux rails d’alimentation | Une batterie, rampe moteur et PWM plafonné | Matériel disponible (UPS-Lite) |
| Phrase « allume la lampe de la maison B » | Commandes en anglais (« turn on the light ») | Reconnaissance en anglais |
| Google Home écarté | Essayé en décembre, puis abandonné | Promesse faite ; la console et le « domicile » ont bloqué |

## Leçons apprises

- **Vérifier le réseau du lieu de démo tôt.** Le blocage de MQTT par l’école a changé l’architecture.
- **Prévoir un plan B pour la démo.** Le portable qui remplace le Pi a sauvé la présentation de novembre.
- **Garder les secrets hors du dépôt.** Le mot de passe Wi-Fi est dans `config.h`, que Git ignore.
- **Tester chaque pièce seule avant de tout assembler.** Chaque module matériel a son propre test.
- **Les intégrations commerciales coûtent cher.** Google Home confirme ce que la conception prévoyait.

## Répartition du travail

**Heures (estimation) :** de 30 à 50 h par membre, réparties à peu près également.

Tâches d’après les traces : le membre A a fait la conception, le courtier, l’ESP32, l’essai Google Home et les réponses aux questions ; le membre B a fait le montage du robot et le code du Pi (déplacement, moteurs, écran, batterie, voix), la mise en service et le diagnostic du Pi, le dépôt Git avec mise à jour automatique et le choix des capteurs IR.
