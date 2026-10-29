# Séquence de référence

Ces médias synthétiques sont créés par `scripts/validate_workflow.py` à partir de formes
géométriques, sans images ou vidéos de tiers. Ils peuvent servir à la démonstration locale.

- `sequence-reference.mp4` : source H.264, 110 frames, 20 FPS, 1280×720.
- `annotations.json` : positions et classes de référence par frame.
- `reference.vision.json` : ligne de comptage et zone à recharger dans Vision.
- `reference-annotee.mp4` : résultat attendu du suivi alimenté par les annotations.

Attendus : une voiture et une personne, deux passages dans des sens opposés ; pour
la voiture, une entrée de zone, un séjour supérieur à une seconde et une sortie.

Les objets sont des dessins : le détecteur photo installé n'est pas censé retrouver
leurs classes de façon fiable. Utiliser le scénario de recette pour vérifier le tracking
sur ces annotations. Utiliser une vidéo réelle autorisée pour évaluer la détection.
