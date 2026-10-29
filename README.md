<div align="center">

<img src="src/vision/ui/assets/vision.svg" alt="Logo Vision" width="88">

# Vision

**De la vidéo aux trajectoires, aux comptages et aux résultats.**

Application de bureau pour analyser des vidéos localement, suivre plusieurs objets et mesurer leurs passages dans des lignes ou des zones.

**Version 1.1.0 · Windows · Python 3.12 · Interface française**

[Démarrer](#installation) · [Interface](#interface) · [Guide utilisateur](docs/manuel-utilisateur.md) · [Architecture](docs/architecture.md)

</div>

![L’atelier vidéo de Vision](docs/captures/refonte-atelier.png)

Vision réunit la préparation, l’analyse et la consultation des résultats dans un même atelier. Une navigation permanente, quatre étapes visibles et des panneaux en glassmorphism donnent des repères tout au long du traitement.

> Les captures et GIFs présentent la vraie application avec une séquence synthétique de référence. Les trajectoires proviennent de ses annotations. Ils illustrent l’interface, le suivi et les règles ; ils ne mesurent pas la précision du détecteur ni ses performances sur une scène réelle.

## Sommaire

- [Démonstrations](#demonstrations)
- [Fonctionnalités](#fonctionnalites)
- [Installation et lancement](#installation)
- [Premier parcours](#premier-parcours)
- [Interface et raccourcis](#interface)
- [Réglages et règles](#reglages)
- [Projets, sessions et confidentialité](#donnees)
- [Exports](#exports)
- [Architecture technique](#architecture)
- [Tests et validation](#validation)
- [Dépannage](#depannage)
- [Limites et évolutions](#limites)
- [Contribuer](#contribuer)
- [Documentation et licences](#documentation)

<a id="demonstrations"></a>
## Démonstrations

### Suivi et comptage

Relecture d’une session enregistrée : les objets traversent la scène, les identifiants et les trajectoires restent visibles, et les règles sont superposées à la vidéo.

![Relecture avec trajectoires et règles spatiales](docs/media/suivi-et-comptage.gif)

### Se repérer dans l’application

Un aperçu animé de la préparation, des réglages d’analyse, des résultats et de l’historique des sessions.

![Navigation entre les écrans de Vision](docs/media/parcours-interface.gif)

La [séquence d’exemple](examples/README.md) contient 110 images à 20 images/seconde, deux objets, une ligne et une zone. Le scénario de référence produit **deux passages, une entrée, un événement de séjour et une sortie**.

<a id="fonctionnalites"></a>
## Fonctionnalités

| Domaine | Ce que propose Vision |
| --- | --- |
| Lecture vidéo | Fichiers MP4, AVI, MKV, MOV et WebM selon les codecs disponibles ; métadonnées, lecture, pause et navigation par image. |
| Détection | Modèle YOLO local `.pt` ; classes, seuil de confiance et taille de traitement réglables. |
| Suivi multiobjets | Identifiants de trajectoire, prédiction de Kalman, association par classe et recouvrement ; alternative IoU pour comparaison. |
| Comptage | Passage d’une ligne orientée ; entrée, séjour et sortie d’une zone polygonale. |
| Édition des règles | Dessin sur la vidéo, déplacement des sommets, nom, classe cible, direction et activation. |
| Résultats | Compteurs, événements filtrables, graphiques et retour à l’image d’un événement. |
| Historique | Sessions SQLite, relecture des positions enregistrées et reprise des paramètres. |
| Laboratoire | Comparaison de sessions compatibles : comptages, erreurs face à une référence manuelle, débit, latence et mémoire. |
| Exports | CSV, JSON, rapport PDF et vidéo annotée H.264. |
| Usage local | Aucun envoi automatique des vidéos ; fonctionnement sans réseau après installation et téléchargement du modèle. |

Les identifiants suivent les objets dans une session. Ils ne représentent pas l’identité d’une personne.

<a id="installation"></a>
## Installation et lancement

### Prérequis

- Windows avec PowerShell.
- Un Python système avec `pip`, pour préparer l’installation initiale.
- Internet pour installer les dépendances et télécharger le modèle.
- De l’espace disponible pour l’environnement Python, les vidéos, les sessions et les exports.

La version validée utilise **Python 3.12.15 et le processeur**. Aucun GPU n’est nécessaire pour ce parcours. Le projet déclare Python `>=3.10,<3.14` ; la préparation automatisée installe 3.12.15.

### 1. Préparer le projet

Récupérez le dépôt, puis ouvrez PowerShell dans son dossier. Si vous utilisez l’archive ZIP de GitHub, décompressez-la d’abord.

~~~powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
~~~

Le script installe `uv` dans `.tools`, Python dans `.runtime` et les bibliothèques dans `.venv`. Il utilise `requirements-lock.txt` pour reproduire les versions du projet. Les caches restent dans `.cache`.

### 2. Télécharger le modèle

~~~powershell
powershell -ExecutionPolicy Bypass -File .\scripts\download-model.ps1
~~~

Le script récupère **YOLO11n** depuis la distribution officielle Ultralytics, vérifie son empreinte SHA-256 et l’enregistre dans `models/yolo11n.pt`. Sa [fiche](models/README.md) précise la provenance et les conditions d’utilisation.

### 3. Ouvrir Vision

Double-cliquez sur **`Vision.cmd`**, ou lancez :

~~~powershell
.\lancer-vision.ps1
~~~

Pour voir les messages dans un terminal :

~~~powershell
.\.venv\Scripts\python.exe -m vision.app
~~~

### 4. Vérifier l’installation

~~~powershell
.\.venv\Scripts\python.exe scripts\check_installation.py
~~~

Ce contrôle charge le modèle local, effectue une inférence et vérifie le traitement de huit images vidéo avec enregistrement en base. Il vérifie l’installation, sans établir une mesure de précision.

<a id="premier-parcours"></a>
## Premier parcours

1. **Source** — Ouvrez ou déposez une vidéo. Vérifiez la durée, la résolution et la lecture.
2. **Préparation** — Dessinez une ligne avec deux clics. Pour une zone, placez les sommets puis cliquez sur **Terminer la zone** ou appuyez sur **Entrée**.
3. **Règles** — Nommez les règles et choisissez la classe cible, le sens de passage ou la durée minimale de séjour.
4. **Analyse** — Choisissez le modèle local et un profil, puis lancez le traitement.
5. **Résultats** — Consultez les compteurs et les événements. Après le traitement, double-cliquez sur un événement pour revoir son image.
6. **Enregistrement** — Sauvegardez le projet pour conserver la source, les règles et les paramètres.
7. **Export** — Générez les tableaux, les données, le rapport et, si souhaité, la vidéo annotée.
8. **Comparaison** — Retrouvez la session dans l’historique et comparez une seconde configuration compatible dans le laboratoire.

Pendant l’analyse, la source, les règles, les réglages et la navigation temporelle sont verrouillés. Les couches d’affichage, la consultation des résultats, la pause et l’arrêt restent accessibles.

### Essayer la séquence fournie

Ouvrez [`examples/reference.vision.json`](examples/reference.vision.json) depuis l’application pour charger la vidéo synthétique et ses règles.

**Ouvrir ce projet ne charge pas les détections de référence dans le modèle.** Une analyse normale utilise YOLO sur les images. Pour reproduire les résultats attendus avec les annotations de référence, utilisez le scénario de recette décrit dans [Tests et validation](#validation).

<a id="interface"></a>
## Interface et raccourcis

L’interface utilise un **glassmorphism clair**, des surfaces à effet de verre, une navigation latérale sombre et des actions principales contrastées.

| Repère | Utilisation |
| --- | --- |
| Navigation de gauche | Atelier vidéo, Résultats, Sessions, Laboratoire et Guide rapide. |
| Étapes en haut | Source → Préparation → Analyse → Résultats, avec l’action suivante indiquée. |
| Zone centrale | Vidéo, objets suivis, règles, zoom et déplacement de la vue. |
| Inspecteur de droite | Source, règles et réglages ; paramètres avancés repliables. |
| Barre sous la vidéo | Timeline, lecture, pause, déplacement par image et arrêt. |
| Indicateurs | Objets confirmés, passages, séjours et débit de traitement. |

Le menu **Affichage** permet de masquer ou d’afficher les boîtes, les classes, les identifiants, les trajectoires et les règles.

<details>
<summary><strong>Voir les écrans en détail</strong></summary>

**Réglages d’analyse**

![Profils, classes et paramètres](docs/captures/refonte-reglages.png)

**Résultats**

![Événements et graphiques](docs/captures/refonte-resultats.png)

**Historique des sessions**

![Sessions enregistrées et actions de relecture](docs/captures/refonte-sessions.png)

</details>

| Raccourci | Action |
| --- | --- |
| `Ctrl + O` | Ouvrir une source. |
| `Ctrl + S` | Enregistrer le projet. |
| `Espace` | Lecture / pause. |
| `←` / `→` | Image précédente / suivante, hors analyse active. |
| `Entrée` | Terminer une zone en cours de dessin. |
| `Échap` | Annuler le dessin. |
| `F11` | Basculer le plein écran. |

Le [manuel utilisateur](docs/manuel-utilisateur.md) détaille les interactions, les filtres et la modification des règles.

<a id="reglages"></a>
## Réglages et règles

### Profils de traitement

| Profil | Confiance minimale | Taille de traitement |
| --- | ---: | ---: |
| Standard | 0,35 | 640 |
| Rapide | 0,40 | 416 |
| Détaillé | 0,30 | 960 |

Les profils changent la confiance et la taille de traitement. Les classes, les règles et le suivi restent indépendants. Une taille plus élevée augmente généralement le travail de calcul ; le résultat dépend de la scène et du matériel.

### Paramètres par défaut

| Paramètre | Valeur | Rôle |
| --- | --- | --- |
| Classes | Personne, vélo, voiture, moto, bus | Objets retenus. |
| Confiance | 0,35 | Seuil de conservation des détections. |
| IoU de suppression | 0,45 | Réduction des détections superposées. |
| Suivi | Kalman | Prédiction et association des positions. |
| IoU d’association | 0,20 | Recouvrement minimal pour l’association. |
| Confirmation | 3 observations | Validation d’une trajectoire. |
| Âge maximal | 15 images | Tolérance à une disparition temporaire. |
| Exécution | CPU | Configuration validée localement. |

### Lignes et zones

**Ligne :** segment défini par deux points. Le comptage tient compte du franchissement du segment, d’une hystérésis et d’un délai entre événements. Le sens peut être bidirectionnel ou limité à une orientation relative à l’ordre des deux points.

**Zone :** polygone d’au moins trois sommets, sans auto-intersection. Les événements couvrent l’entrée, l’atteinte d’une durée de séjour et la sortie. Le seuil de séjour est signalé une fois par présence dans la zone.

Les règles s’appliquent aux observations des trajectoires confirmées. Une perte de visibilité suspend le temps de présence observé ; une disparition définitive ne fabrique pas une sortie de zone.

Les distances sont en **pixels**, les vitesses en **pixels/seconde** et les durées en **secondes**. Les positions prédites pendant une perte ne contribuent pas à la distance ni au temps de visibilité mesurés.

<a id="donnees"></a>
## Projets, sessions et confidentialité

| Élément | Emplacement par défaut | Contenu |
| --- | --- | --- |
| Projet | Fichier choisi, extension `.vision.json` | Référence de la vidéo, configuration et règles. |
| Sessions | `data/vision.sqlite3` | Détections, positions, événements, latences et métadonnées. |
| Sauvegarde de fermeture | `data/autosave.vision.json` | Projet sauvegardé à la fermeture lorsqu’une source est ouverte. |
| Journal | `data/vision.log` | Messages et erreurs, avec rotation. |
| Modèle | `models/yolo11n.pt` | Poids de détection locaux. |

Un projet **référence** la vidéo : il ne l’embarque pas et ne la copie pas. Pour le déplacer, conservez aussi la source et le modèle. Les chemins relatifs sont résolus depuis le dossier du fichier projet ; des chemins absolus peuvent également être enregistrés.

La sauvegarde de fermeture peut être ouverte manuellement ; elle n’est pas restaurée automatiquement au lancement.

Les sessions conservent les paramètres, les versions, l’état du traitement, les règles et les empreintes du modèle et de la source. Leur relecture utilise les positions enregistrées, sans relancer la détection.

Pour changer le dossier de données avant le lancement :

~~~powershell
$env:VISION_DATA_DIR = 'D:\VisionData'
.\lancer-vision.ps1
~~~

Le traitement et les données restent sur la machine. Vision n’envoie pas automatiquement les vidéos vers un service externe. Les téléchargements nécessitent le réseau à l’installation.

Les exports peuvent contenir des images de la source, des chemins locaux et des informations de machine. Vérifiez leur contenu avant de les partager. Chargez uniquement des modèles `.pt` de confiance.

<a id="exports"></a>
## Exports

Un export rassemble les résultats d’une session dans un dossier :

~~~text
export/
├── session.json                 Métadonnées, paramètres et synthèse
├── evenements.csv               Événements horodatés
├── comptages.csv                Comptages par règle, classe, type et direction
├── trajectoires.csv             Positions et états par image
├── mesures-trajectoires.csv     Durées, distances et vitesses en pixels
├── resultats.json               Données structurées complètes
├── rapport.pdf                  Rapport lisible et partageable
├── video-annotee.mp4             Vidéo H.264, si demandée
└── manifest.json                Inventaire et état de l’export
~~~

| Fichier | Champs ou informations principales |
| --- | --- |
| `evenements.csv` | Session, règle, piste, classe, temps, image, type, direction, durée. |
| `trajectoires.csv` | Piste, image, temps, classe, confiance, état et boîte `x1,y1,x2,y2`. |
| `mesures-trajectoires.csv` | Début, fin, durée visible, distance, observations, déplacement, direction et vitesse moyenne. |
| `resultats.json` | `format_version`, session, événements, positions, détections et latences par image, mesures de trajectoires. |
| `manifest.json` | Session, date, statut, caractère partiel, fichiers et absence d’audio vidéo. |

La vidéo conserve les timestamps de la source et **n’inclut pas le son**. Les annotations exportées sont indépendantes des couches masquées à l’écran. Avant d’exporter la vidéo, l’empreinte de la source est vérifiée.

Un fichier `INCOMPLET.txt` marque un export en cours ou échoué ; il est retiré après réussite. Les résultats d’une analyse interrompue peuvent être exportés comme **partiels**. Une session encore en cours ne peut pas être exportée.

<a id="architecture"></a>
## Architecture technique

~~~mermaid
flowchart LR
    V["Vidéo locale"] --> D["Décodage PyAV / timestamps"]
    D --> Y["Détection YOLO"]
    Y --> T["Suivi Kalman + association IoU"]
    T --> R["Règles : lignes et zones"]
    T --> S[("SQLite")]
    R --> S
    D --> I["Interface PySide6"]
    T --> I
    R --> I
    S --> P["Relecture et laboratoire"]
    S --> E["CSV / JSON / PDF / vidéo"]
~~~

### Organisation du dépôt

~~~text
Vision/
├── src/vision/
│   ├── core/           Modèles de données, chemins et empreintes
│   ├── video/          Décodage et navigation temporelle
│   ├── detection/      Interface de détection et adaptateur YOLO
│   ├── tracking/       Kalman, association et référence IoU
│   ├── rules/          Géométrie et moteur d’événements
│   ├── analysis/       Annotations et mesures de trajectoires
│   ├── pipeline/       Chaîne de traitement d’une image
│   ├── storage/        Projets JSON et sessions SQLite
│   ├── exports/        Dossiers de résultats et rapports
│   ├── benchmark/      Comparaison de sessions
│   └── ui/             Fenêtre, composants, thème et tâches
├── tests/              Tests du moteur, des données et de l’interface
├── scripts/            Installation, vérification et captures
├── examples/           Séquence synthétique et projet de référence
├── docs/               Guides, validation, captures et GIFs
├── models/             Modèle et provenance
├── .github/workflows/  Vérifications automatisées Windows
├── pyproject.toml      Métadonnées et dépendances
└── requirements-lock.txt
~~~

| Technologie | Utilisation |
| --- | --- |
| PySide6 / Qt | Interface, signaux et tâches en arrière-plan. |
| PyAV et OpenCV | Lecture vidéo, images et export annoté. |
| Ultralytics / PyTorch | Modèle YOLO local. |
| NumPy et SciPy | Calcul numérique, Kalman et association hongroise. |
| Pydantic | Validation des configurations, projets et règles. |
| SQLite | Persistance locale transactionnelle par image. |
| pyqtgraph | Graphiques. |
| ReportLab | Rapports PDF. |
| psutil | Mesure de mémoire du processus. |

Le décodage, l’analyse, les exports et les requêtes agrégées utilisent des tâches en arrière-plan. L’affichage conserve une seule prévisualisation en attente, une demande de déplacement temporel et un historique de trajectoire limité. Les événements sont paginés par lots de 500.

Le moteur utilise les timestamps pour les durées et la prédiction. Les identifiants ne sont pas réutilisés dans une session. Le débit du moteur exclut le décodage, le rendu et l’écriture : il ne représente pas le débit global de l’application.

Voir [l’architecture détaillée](docs/architecture.md) pour les responsabilités, le stockage et la concurrence.

<a id="validation"></a>
## Tests et validation

La [recette du 12 octobre 2026](docs/validation.md) rapporte **41 tests réussis**, un contrôle Ruff sans erreur et un contrôle mypy sans erreur. Ces résultats sont datés ; ils ne constituent pas un statut de CI en ligne.

~~~powershell
# Tests fonctionnels et interactions Qt
.\.venv\Scripts\python.exe -m pytest -q

# Qualité des sources
.\.venv\Scripts\ruff.exe check src tests scripts
.\.venv\Scripts\mypy.exe src/vision

# Modèle local et traitement vidéo réel
.\.venv\Scripts\python.exe scripts\check_installation.py

# Recette intégrée sur données synthétiques
.\.venv\Scripts\python.exe scripts\validate_workflow.py
~~~

Le scénario intégré génère une vidéo, fournit ses détections de référence, exécute deux configurations de suivi et vérifie les événements, les données et les exports. Ses sorties se trouvent dans `tmp/recette` ; un rapport est aussi produit dans `output/pdf`.

Les tests couvrent notamment les occultations, l’expiration des pistes, les timestamps, l’association par classe, les directions, l’hystérésis, le séjour, les pertes de visibilité, la sérialisation, les erreurs d’export et les coordonnées de dessin.

Le [workflow GitHub Actions](.github/workflows/tests.yml) prévoit les tests, Ruff et mypy sous Windows avec Python 3.12.

### Comparaisons reproductibles

Le laboratoire exige deux sessions terminées avec la même source, le même contenu, la même couverture d’images et les mêmes règles. Les comparaisons conservent configurations, versions et informations de machine.

Une référence manuelle permet de calculer des erreurs de comptage absolues et relatives. La version actuelle ne calcule pas MOTA, IDF1 ou HOTA. Une évaluation de précision exige des vidéos réelles annotées.

### Régénérer les visuels du README

Après préparation de la recette :

~~~powershell
.\.venv\Scripts\python.exe scripts\preview_ui.py
.\.venv\Scripts\python.exe scripts\build_readme_media.py
~~~

Les scripts capturent la vraie fenêtre. Les GIFs utilisent une session de recette enregistrée et sont écrits dans `docs/media`.

<a id="depannage"></a>
## Dépannage

| Symptôme | Vérification ou solution |
| --- | --- |
| `Vision.cmd` indique que l’environnement manque | Exécuter `scripts/setup.ps1`. |
| Un script PowerShell est bloqué | Utiliser les commandes ci-dessus avec `-ExecutionPolicy Bypass` pour cette exécution. |
| Le modèle est absent | Exécuter `scripts/download-model.ps1`, puis choisir le fichier `.pt`. |
| Le modèle ne se charge pas | Vérifier le chemin, la provenance et lancer `check_installation.py`. |
| Une vidéo ne s’ouvre pas | Vérifier le fichier et son codec ; essayer une version MP4/H.264 lisible. |
| Le traitement est lent | Essayer le profil Rapide, limiter les classes et fermer les tâches lourdes. |
| La timeline répond lentement | La recherche exacte redécode depuis le début ; elle peut être lente sur les longs fichiers. |
| La préparation est désactivée | Attendre la fin du traitement ou l’arrêter avant de modifier la source et les règles. |
| Une session n’apparaît plus | Vérifier `VISION_DATA_DIR` et sa base SQLite. |
| Un export reste incomplet | Lire `INCOMPLET.txt` et le journal, vérifier l’espace et les droits, puis exporter à nouveau. |

Pour obtenir les messages de lancement, utilisez `python.exe -m vision.app` depuis l’environnement local. Le journal se trouve par défaut dans `data/vision.log`.

<a id="limites"></a>
## Limites et évolutions

La version 1.1 couvre le parcours du MVP décrit dans le [cahier des charges](<vision cahier des charges.txt>). Le parcours validé concerne des fichiers locaux sous Windows, avec traitement CPU.

- Les performances et la précision dépendent de la vidéo, des objets, du modèle et du matériel ; aucun débit universel ni seuil de précision n’est garanti.
- L’export vidéo ne contient pas d’audio.
- Les déplacements restent en pixels, sans calibration métrique.
- La navigation exacte peut devenir lente sur les vidéos longues.
- Linux et tous les codecs possibles n’ont pas été validés.
- Webcam/RTSP, parcours GPU, homographie, cartes de chaleur, traitement par lots et floutage des exports restent des évolutions.
- ONNX Runtime est installé, mais aucun adaptateur de détection ONNX n’est fourni dans cette version.

La [feuille de route](docs/roadmap.md) distingue les extensions du fonctionnement livré.

<a id="contribuer"></a>
## Contribuer

1. Préparez l’environnement avec les scripts du dépôt.
2. Travaillez dans une branche dédiée.
3. Ajoutez une vérification adaptée si vous modifiez le comportement du moteur ou des données.
4. Exécutez les tests, Ruff et mypy.
5. Mettez à jour les guides et les captures si le parcours change.
6. Décrivez le problème, le résultat obtenu et les vérifications dans votre proposition.

Pour signaler un problème, indiquez les versions de Vision, Windows et Python, les étapes de reproduction et le message du journal. Si une vidéo est nécessaire, privilégiez un petit échantillon que vous êtes autorisé à partager.

<a id="documentation"></a>
## Documentation et licences

| Document | Contenu |
| --- | --- |
| [Manuel utilisateur](docs/manuel-utilisateur.md) | Interface et opérations. |
| [Refonte de l’IHM](docs/refonte-ihm.md) | Navigation et choix visuels. |
| [Architecture](docs/architecture.md) | Modules, tâches et persistance. |
| [Recette](docs/recette.md) | Scénarios et couverture du cahier des charges. |
| [Validation](docs/validation.md) | Résultats datés et limites des mesures. |
| [Dépendances](docs/dependencies.md) | Bibliothèques et licences. |
| [Modèle local](models/README.md) | Provenance, empreinte et téléchargement. |
| [Exemples](examples/README.md) | Séquence et résultats attendus. |
| [Feuille de route](docs/roadmap.md) | Extensions prévues. |

**Aucune licence globale n’est encore définie pour le code du dépôt.** Les dépendances et le modèle conservent leurs propres licences. Ultralytics relève notamment de conditions AGPL ou commerciales ; PySide6 et certains outils ont aussi des conditions spécifiques. Consultez [le relevé des dépendances](docs/dependencies.md) avant une redistribution.
