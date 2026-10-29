# Recette du 12 octobre 2026

Windows, Python 3.12.15 local, exécution CPU.

État des contrôles : **41 tests réussis**, Ruff sans erreur, mypy sans erreur sur 44
fichiers source et compatibilité vérifiée de 74 distributions installées.

Les tests couvrent : stabilité des IDs, occultation courte, expiration, association par
classe, timestamps, géométrie, sens de passage, hystérésis, cooldown, entrée/séjour/sortie,
pertes de visibilité, sérialisation, benchmark et erreur de disque.
Les interactions Qt vérifient coordonnées après letterboxing, dessin de ligne et de zone,
annulation, édition des paramètres et contraste du thème.

La recette intégrée utilise une source MP4/H.264 fabriquée localement : détection de
référence → Kalman/IoU → règles → SQLite → CSV/JSON/PDF/vidéo annotée. Les événements CSV
et JSON sont cohérents ; le nombre de frames et les timestamps de la vidéo exportée
sont vérifiés. Une erreur d'export conserve un marqueur INCOMPLET.

Le scénario de démonstration produit 110 images à 20 FPS : deux passages orientés,
une entrée, un seuil de séjour et une sortie. Les deux configurations sont comparables.
Ce scénario emploie des détections synthétiques de référence. Son débit ne représente
pas la vitesse du modèle local sur une vidéo réelle. La vérification de chargement et
d'inférence du modèle est effectuée séparément par `check_installation.py`.
Le même script vérifie aussi le modèle réel dans le worker : huit images H.264 de
320×240 sont analysées et enregistrées sans erreur. Sur cette vérification locale,
à taille de traitement 320, le débit moyen du moteur était de 14,2 FPS ; il ne s'agit
pas d'une mesure de précision ni d'une garantie sur d'autres vidéos ou résolutions.

Les captures de la vraie fenêtre sont examinées à deux tailles. Le rapport PDF est
généré puis rendu en images pour contrôler sa lisibilité et l'absence de débordement.
Ruff et mypy contrôlent les sources ; mypy ignore les imports externes et ne constitue
pas une preuve complète de typage des fonctions sans annotations.

## Limites de la recette

Pas de validation universelle de tous les codecs ni de tous les matériels.
La précision de détection et de comptage sur des scènes réelles doit être évaluée avec
des vidéos autorisées et annotées ; aucun seuil de précision n'est inventé.
Pas de calibration métrique, garantie de temps réel, test Linux ou flux RTSP validé.
La navigation exacte peut être lente sur une longue vidéo. Les sorties de zone après
perte définitive ne sont pas inventées. Les exports vidéo n'incluent pas le son.
