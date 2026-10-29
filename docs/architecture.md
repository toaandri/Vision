# Architecture de Vision 1.1

```mermaid
flowchart LR
    U[Interface Qt] --> W[Worker vidéo]
    V[Décodage PyAV / PTS] --> E[Moteur d'analyse]
    D[Détection locale] --> E
    T[Kalman / IoU / affectation] --> E
    R[Règles spatiales avec état] --> E
    W --> V
    W --> E
    E --> S[SQLite transactionnel]
    E --> U
    S --> X[Worker d'export CSV / JSON / PDF / H.264]
    S --> B[Comparaison de sessions]
```

| Module | Responsabilités |
|---|---|
| core | Données, configuration validée, règles versionnées, chemins, empreintes SHA-256 |
| video | Décodage PyAV, PTS, navigation exacte, fermeture des ressources |
| detection | Contrat Detector et modèle YOLO local, configuration hors ligne |
| tracking | Tracker maison Kalman, cycle de vie, affectation hongroise ; baseline IoU |
| analysis | Géométrie, superpositions, durée visible, déplacements et direction |
| rules | Franchissement de ligne finie, direction, hystérésis, cooldown, entrée/séjour/sortie |
| pipeline | Orchestration détection → suivi → règles et latence |
| storage | SQLite, projets JSON atomiques, lectures paginées, migration additive |
| exports | CSV et JSON complets, PDF, vidéo H.264 avec timestamps et marqueur d'échec |
| benchmark | Comparaison de deux configurations terminées et erreur de comptage manuel |
| ui | Navigation guidée, atelier et inspecteur contextuel, surfaces de verre, éditeur en coordonnées image, résultats, sessions et graphiques |

## Concurrence

Décodage, chargement du modèle, inférence, SHA-256 et SQLite s'exécutent dans un worker.
Le worker possède ses ressources et émet une QImage copiée. Un accusé de réception borne
à un aperçu la file d'affichage. Les exports et requêtes agrégées ont leurs propres
threads. Le thread Qt ne traite que les contrôles et le rendu.

L'arrêt coopératif attend l'opération en cours ; aucun thread n'est tué. La fermeture
demande un arrêt et attend les ressources en continuant de traiter les événements Qt.
Les files de seeks sont bornées, les trajectoires affichées à 80 positions par objet,
les événements à 500 par page et les graphiques à 1000 groupes. Les données complètes
restent dans la base et les exports.

## Vidéo et navigation

PyAV conserve les PTS et les intervalles variables. Un PTS absent ou non croissant utilise
une cadence nominale de secours. La navigation exacte par numéro d'image redécode depuis
le début dans le worker, avec contrôle d'annulation : elle peut être lente sur une longue
vidéo. Une indexation de keyframes est une optimisation future. Le nombre d'images peut
être estimé si le conteneur ne le déclare pas.

## Suivi et règles

Le Kalman utilise les coordonnées des coins et leurs vitesses en pixels/seconde. Le delta
vient du temps vidéo. Le coût IoU est filtré par classe et résolu avec SciPy. Les pistes
tentatives, confirmées, perdues et terminées sont enregistrées ; les IDs ne sont jamais
réutilisés dans une session. La baseline IoU omet la prédiction.

Les règles observent les pistes confirmées. Elles utilisent le centre de la boîte.
Une ligne finie utilise une bande d'hystérésis et un délai par piste. Une zone applique
une tolérance de frontière ; le séjour compte les intervalles visibles. Les frames
perdues ne fabriquent ni séjour ni sortie. Une durée déclenche une seule fois par séjour.
La terminaison libère l'état ; elle ne fabrique pas une sortie dont l'instant serait inconnu.

## Stockage et reproductibilité

Chaque frame écrit positions, détections, événements et latence dans une transaction.
Une session enregistre source, règles, versions, paramètres, matériel, empreintes de
vidéo/modèle et statut final. La navigation des événements ne réexécute pas l'analyse.
Les projets JSON v1 référencent les vidéos sans les copier.

Les exports gardent un marqueur INCOMPLET jusqu'au succès. Les analyses annulées ou en
erreur restent explicitement partielles. La vidéo exportée est H.264, sans audio, et
préserve les timestamps des images analysées. Les sources modifiées sont refusées.

Le comparateur exige deux sessions terminées, même vidéo, contenu, couverture et règles.
L'erreur absolue et relative porte sur un comptage manuel total. Il ne calcule pas MOTA,
IDF1 ou HOTA sans annotations et protocole compatibles.
