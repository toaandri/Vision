# Modèles locaux

Le premier adaptateur accepte des modèles YOLO de détection `.pt` locaux.
Le lancement de Vision ne télécharge pas de modèle automatiquement.
YOLO11n est le modèle de départ ; classes COCO : personne (0), vélo (1), voiture (2),
moto (3), bus (5). Les poids peuvent être sélectionnés dans l'interface.

Origine : https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n.pt
SHA-256 du fichier téléchargé :
`0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1`
Licence et conditions : https://www.ultralytics.com/license
Les fichiers `.pt` doivent provenir d'une source de confiance.
Le runtime ONNX est installé pour la prochaine étape ; l'adaptateur ONNX reste à développer.
