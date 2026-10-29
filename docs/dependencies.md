# Dépendances et licences

| Dépendance | Usage | Licence déclarée / référence |
|---|---|---|
| Python / SQLite | Runtime et stockage | PSF / SQLite domaine public |
| NumPy, SciPy | Matrices, Kalman, hongrois | BSD |
| OpenCV | Lecture, annotation vidéo | Apache-2.0 ; codecs et binaires ont leurs propres notices |
| PyAV / FFmpeg | Décodage PTS et encodage H.264 | BSD PyAV ; conserver les notices FFmpeg et codecs de la distribution |
| ReportLab | Rapports PDF | BSD |
| PyMuPDF | Vérification visuelle des PDF (développement) | AGPL ou licence commerciale du fournisseur |
| PySide6, PyQtGraph | Desktop et futurs graphiques | LGPL/GPL/commercial Qt ; MIT PyQtGraph |
| Pydantic | Validation des configurations | MIT |
| psutil | Mesures système | BSD |
| ONNX Runtime | Futur adaptateur ONNX CPU | MIT |
| Ultralytics, poids YOLO | Détection locale | AGPL-3.0 ou licence commerciale Ultralytics |
| PyTorch, torchvision | Backend YOLO CPU | BSD ; conserver les notices transitives |
| pytest, pytest-qt | Tests moteur et Qt | MIT |
| Ruff, mypy | Qualité du code | MIT (Ruff), MIT (mypy) |
| motmetrics, matplotlib | Futures évaluations MOT et graphiques | MIT ; licence Matplotlib |

Sources : https://pypi.org/ et fichiers de licence des distributions installées.
Qt : https://doc.qt.io/qtforpython-6/licenses.html
YOLO : https://www.ultralytics.com/license
PyMuPDF : https://pymupdf.readthedocs.io/en/latest/faq/index.html
PyAV : https://pypi.org/project/av/

L'intégration YOLO et ses poids implique les conditions Ultralytics ; le projet n'a pas
encore de licence globale choisie. Vérifier ces conditions avant distribution.
Le runtime GPU n'est pas installé : il dépend du matériel et de la compatibilité CUDA.
NumPy reste en version 1.x pour la compatibilité avec motmetrics 1.4.
Les modules installés pour étapes futures (ONNX, graphiques, MOT) ne sont pas annoncés
comme fonctionnalités déjà disponibles dans l'interface.
