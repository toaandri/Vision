# Manuel utilisateur

## Organisation de l'écran

À gauche, le rail reste visible : Atelier vidéo, Résultats, Sessions et Laboratoire.
En haut, quatre étapes situent le travail : Source, Préparation, Analyse et Résultats.
Le bandeau indique l'action suivante. La vidéo occupe l'espace central et l'inspecteur
à droite regroupe Source, Règles et Réglages. Les compteurs sont regroupés sous l'atelier.

Résultats affiche les événements avec leur règle, leur classe et leur direction.
Sessions retrouve les analyses enregistrées. Le Guide rapide explique le parcours.
Le style de verre clair conserve des contrôles opaques et un contraste lisible.

## Édition

Une ligne exige deux clics ; la flèche perpendiculaire indique le sens configuré.
Une zone exige trois sommets ou plus ; **Terminer la zone**, Entrée ou clic droit la termine.
Le bouton Annuler ou Échap annule le dessin. Ligne et Zone sont disponibles directement
au-dessus de la vidéo ; l'inspecteur bascule alors sur Règles.
Nommer la règle, sélectionner une classe ou toutes, choisir la direction ou le séjour
minimal. La tolérance évite les oscillations de frontière. Le délai de ligne limite
les déclenchements rapprochés d'une même piste.

Sélectionner une règle pour voir ses poignées et glisser ses sommets. Double-cliquer
sur son nom pour la configurer, la renommer ou la désactiver. Supprimer la règle avec
le bouton dédié. Une géométrie vide ou croisée est refusée. Modifier une règle ne change
pas les événements d'une session précédente : relancer une analyse.

## Lecture et inspection

Lecture/pause, image suivante/précédente et timeline sont disponibles hors analyse.
La pause pendant analyse conserve son état. Une navigation temporelle n'est pas autorisée
pendant analyse, car elle casserait le suivi. Les événements restent conservés après arrêt.
La molette zoome ; le bouton central déplace la vidéo. Recentrer remet l'image à sa taille
ajustée. **Affichage** contient les cinq couches à afficher ou masquer.

## Profils et réglages

Standard utilise une confiance de 0,35 et une taille de traitement de 640.
Rapide utilise 0,40 et 416 ; Détaillé utilise 0,30 et 960. Une taille plus grande demande
plus de calculs et peut aider sur les petits objets. Ces profils ne modifient pas les
classes ou le suivi. Une confiance ou une taille différente affiche Personnalisé.
Réglages avancés permet de modifier fichier de détection, doublons, résolution et tracker.
Replier ce panneau conserve les valeurs. Aucun profil ne promet un débit universel.

Après analyse, double-cliquer sur un événement relance une lecture d'inspection avec les
positions enregistrées. Le filtre comprend noms de règles et classes, ainsi que Passage,
Entrée, Sortie et Séjour. Les pages permettent de parcourir au-delà de 500 événements.

## Mesures

Trajectoires : pistes ayant été confirmées. Objets visibles : pistes confirmées sur l'image.
Passages : événements de ligne, toutes règles actives confondues. Séjours : seuils de
présence déclenchés. Un objet franchissant deux lignes produit deux passages distincts.
Les CSV détaillent règle, classe et direction.

Le débit moteur mesure détection + tracking + règles. L'affichage est mesuré séparément.
Le FPS source décrit la vidéo, pas la vitesse du processeur. Les mesures de trajectoire
sont en pixels et secondes. Les prédictions perdues ne comptent pas comme observations.

## Sessions et projets

Un projet JSON contient la configuration et les règles ; une session SQLite contient
les résultats. Sauvegarder le projet ne déplace pas la vidéo. Réouvrir une session ne
réexécute pas le modèle. « Reprendre ses paramètres » prépare une nouvelle analyse.
L'application conserve également `data/autosave.vision.json` à la fermeture ; ce fichier
peut être ouvert comme un projet. Les journaux locaux sont dans `data/vision.log`.

## Export

Choisir données/rapport ou inclure la vidéo. Un sous-dossier unique contient événements,
comptages, positions, mesures de déplacement, résultats JSON, paramètres et rapport PDF.
La vidéo annotée est sans audio. Les couches d'export comprennent toutes les annotations,
indépendamment des cases de visibilité de l'écran. Les résultats arrêtés sont marqués partiels.
En cas d'erreur, ne pas utiliser le dossier signalé par INCOMPLET.txt comme export terminé.

## Raccourcis

| Action | Raccourci |
|---|---|
| Ouvrir une vidéo | Ctrl+O |
| Enregistrer un projet | Ctrl+S |
| Lecture/pause | Espace |
| Image suivante/précédente | Flèche droite/gauche |
| Plein écran | F11 |
| Terminer une zone | Entrée ou clic droit |
| Annuler un dessin | Échap |

## Référence de démonstration

`examples` contient une séquence synthétique et ses annotations, créées localement.
Elles permettent une recette reproductible du suivi et du comptage avec les détections
de référence. Les objets dessinés ne sont pas un test représentatif du détecteur photo.
Pour évaluer celui-ci, utiliser une vidéo réelle autorisée et des annotations manuelles.
