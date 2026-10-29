# Refonte de l'interface : atelier optique

## Direction retenue

Glassmorphism clair pour les surfaces de travail, rail de navigation sombre et accent
sarcelle. L'effet de verre vient des surfaces translucides, liserés lumineux et ombres
douces au-dessus d'un fond diffus. La vidéo conserve ses couleurs originales.

Palette : encre `#142d38`, rail `#102d35`, sarcelle `#087f8c`, papier `#edf5f6`,
verre blanc translucide et ambre `#b77917` pour les états nécessitant une action.
Titres Bahnschrift, texte Segoe UI, tailles lisibles et alignement à gauche.

## Organisation

```text
Navigation fixe | Projet / emplacement actuel          Actions du projet
               | Source → Préparation → Analyse → Résultats
               | Consigne de l'étape et prochaine action
               | Grande vidéo           | Inspecteur contextuel
               | Lecture et annotations | Source / Règles / Réglages
               | Mesures de l'analyse, regroupées en une bande
```

Résultats et sessions ont leur propre page ; la vidéo peut être retrouvée en un clic.
Les paramètres avancés sont repliables. Les noms de règles et classes apparaissent
directement dans les événements. Les écrans vides expliquent l'action à effectuer.

## Relecture du parti pris

La version précédente juxtaposait paramètres, vidéo et événements dans trois colonnes,
avec cinq cartes identiques. La refonte privilégie une vraie séquence d'analyse et un
atelier vidéo dominant. Le verre est réservé aux surfaces de travail ; le contraste
reste opaque sur les contrôles et les textes. Les numéros correspondent à de vraies
étapes. Aucun élément décoratif n'est ajouté aux données de la vidéo.

## Vérification prévue

Navigation sans perte de vidéo/session, activation correcte des commandes pendant analyse,
visibilité de l'étape, raccourcis préservés, filtres, profils, petits et grands écrans,
captures de la vraie fenêtre et tests de non-régression du moteur.

## Vérification réalisée

41 tests réussis. Les nouveaux tests couvrent la correspondance étape/inspecteur,
les écrans vides, la conservation de l'image entre pages, les profils et réglages
repliés, les étapes verrouillées pendant l'analyse, le bouton de fin de zone,
l'accès aux couches, la visibilité des sessions et le retour à la bonne frame depuis un événement.
Six captures réelles vérifient accueil, atelier, réglages, résultats, sessions
et une fenêtre compacte de 1100 × 760. Les contrôles ne chevauchent pas la vidéo.
Le thème reste entièrement local, sans police ou ressource graphique téléchargée
par l'application et sans bibliothèque supplémentaire.

La compétence frontend-design d'Anthropic a été installée pour guider la hiérarchie
et la revue visuelle ; ses principes ont été adaptés à PySide6.
Source : https://github.com/anthropics/skills/tree/main/skills/frontend-design
