# Couverture des scénarios du cahier des charges

| Scénario | Couverture et preuve |
|---|---|
| T-01 Import/lecture/analyse | MP4/H.264 synthétique, worker, persistance et exports testés |
| T-02 Vidéo corrompue | Erreur explicite du lecteur, worker remonte l'erreur |
| T-03 Piste stable | Déplacements simples et ID stable testés |
| T-04 Occultation courte | Perte et réassociation, séjour suspendu lors de perte |
| T-05 Ligne orientée | Coût directionnel, franchissement fini et filtrage du sens testés |
| T-06 Oscillations | Hystérésis et délai entre passages testés |
| T-07 Zone | Entrée, séjour et sortie horodatés testés |
| T-08 Seuil de durée | Déclenchement unique et pas de temps perdu ajouté |
| T-09 Exports | Cohérence CSV/JSON, PDF et nombre/timestamps des images exportées |
| T-10 Réouverture | Sérialisation des zones/règles/configurations ; UI d'ouverture fournie |
| T-11 Benchmark | Deux trackers, même source/règles, erreurs de comptage calculées |
| T-12 Forte densité | Architecture bornée ; test de charge représentatif restant à mener |
| T-13 Webcam/RTSP | Extension facultative non implémentée |
| T-14 Confidentialité | Modèle local, mode hors ligne, sync désactivée, aucun envoi vidéo ajouté |

Pour une recette finale académique, compléter avec vidéos réelles autorisées, annotations
et performances mesurées sur le matériel de soutenance. Cette table distingue les preuves
synthétiques des évaluations terrain qui nécessitent ces entrées.
