from html import escape

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from vision.analysis.overlay import KINDS, LABELS
from vision.core.time import display_time


def create_report(path, info):
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="VisionTitle",
            fontName="Helvetica-Bold",
            fontSize=28,
            leading=32,
            textColor=colors.HexColor("#0f172a"),
            spaceAfter=14,
        )
    )
    styles["BodyText"].leading = 15
    styles["BodyText"].fontSize = 10
    doc = SimpleDocTemplate(
        str(path),
        pagesize=(21 * cm, 29.7 * cm),
        rightMargin=1.8 * cm,
        leftMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
    )
    story = [
        Paragraph("VISION", styles["VisionTitle"]),
        Paragraph("Rapport d'analyse vidéo", styles["Heading2"]),
        Paragraph(
            f"Session : {escape(info['id'])}<br/>Créée le : {display_time(info['created_at'])}",
            styles["BodyText"],
        ),
        Spacer(1, 0.4 * cm),
    ]

    def paragraph(text):
        return Paragraph(escape(str(text)), styles["BodyText"])

    protocol = info["details"].get("detector_protocol", "Modèle local sélectionné")
    story.extend([paragraph("Protocole : " + protocol), Spacer(1, 0.3 * cm)])

    def table(rows, widths=None):
        t = Table(
            [[paragraph(c) for c in row] for row in rows],
            colWidths=widths,
            repeatRows=1,
            hAlign="LEFT",
        )
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                    ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ]
            )
        )
        return t

    metrics = info["metrics"]
    story.append(
        table(
            [
                ["Indicateur", "Valeur"],
                [
                    "Statut",
                    {"completed": "Terminée", "cancelled": "Partielle", "failed": "Erreur"}.get(
                        info["status"], info["status"]
                    ),
                ],
                ["Source", info["source"]],
                ["Images traitées", metrics["frames"]],
                ["Trajectoires confirmées", metrics["tracks"]],
                ["Débit du moteur", f"{metrics['fps']:.2f} images/s"],
                ["Latence moyenne", f"{metrics['mean_latency_ms']:.2f} ms"],
                [
                    "Mémoire maximale",
                    f"{info['details']['peak_memory_mb']:.1f} Mo"
                    if info["details"].get("peak_memory_mb", 0) > 0
                    else "Non mesurée",
                ],
            ],
            [6 * cm, 11.2 * cm],
        )
    )
    story.extend([Spacer(1, 0.4 * cm), Paragraph("Comptages et événements", styles["Heading2"])])
    rows = [["Règle", "Classe", "Événement / direction", "Nombre"]]
    for c in info["counts"]:
        direction = {"negative_to_positive": "A vers B", "positive_to_negative": "B vers A"}.get(
            c["direction"], ""
        )
        rows.append(
            [
                c["rule"],
                LABELS.get(c["label"], c["label"]),
                KINDS.get(c["kind"], c["kind"]) + (" / " + direction if direction else ""),
                c["count"],
            ]
        )
    if len(rows) == 1:
        rows.append(["Aucun événement enregistré", "", "", "0"])
    story.append(table(rows, [5 * cm, 3 * cm, 7 * cm, 2.2 * cm]))
    config = info["config"]
    names = {
        "model_path": "Fichier de détection",
        "confidence": "Confiance minimale",
        "nms_iou": "Seuil des doublons",
        "classes": "Classes sélectionnées",
        "device": "Matériel",
        "max_age": "Perte tolérée (images)",
        "min_hits": "Confirmation (images)",
        "association_iou": "Seuil d’association",
        "tracker": "Méthode de suivi",
        "image_size": "Taille de traitement",
    }
    config_rows = [["Paramètre", "Valeur"]] + [[names.get(k, k), v] for k, v in config.items()]
    story.append(
        KeepTogether(
            [
                Spacer(1, 0.4 * cm),
                Paragraph("Paramètres reproductibles", styles["Heading2"]),
                table(config_rows, [6 * cm, 11.2 * cm]),
            ]
        )
    )
    story.extend(
        [
            Spacer(1, 0.4 * cm),
            Paragraph("Conditions et limites", styles["Heading2"]),
            paragraph(
                "Le débit du moteur inclut détection, suivi et règles. Il exclut décodage, "
                "écriture disque et affichage. Les positions sont exprimées en pixels. "
                "Les identifiants sont temporaires, propres à cette session. "
                "Une analyse annulée ou en erreur contient des résultats partiels. "
                "Aucune précision universelle n’est garantie : vérifier les événements "
                "sur la vidéo source et comparer aux annotations de référence."
            ),
        ]
    )

    def footer(canvas, document):
        canvas.setFont("Helvetica", 9)
        canvas.setFillColor(colors.HexColor("#64748b"))
        canvas.drawString(1.8 * cm, 1 * cm, "Vision - Analyse locale")
        canvas.drawRightString(19.2 * cm, 1 * cm, f"Page {document.page}")

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
