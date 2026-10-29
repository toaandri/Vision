from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)

from vision.analysis.overlay import LABELS
from vision.core.models import SpatialRule


class RuleDialog(QDialog):
    def __init__(self, rule: SpatialRule, parent=None):
        super().__init__(parent)
        self.rule = rule
        self.setWindowTitle("Configurer la règle")
        self.setMinimumWidth(410)
        layout = QVBoxLayout(self)
        caption = QLabel("Ligne de comptage" if rule.kind == "line" else "Zone de présence")
        caption.setObjectName("section")
        layout.addWidget(caption)
        form = QFormLayout()
        self.name = QLineEdit(rule.name)
        self.name.setMaxLength(80)
        form.addRow("Nom", self.name)
        self.target = QComboBox()
        for key in ("all", "person", "car", "bus", "bicycle", "motorcycle"):
            self.target.addItem(LABELS[key], key)
        self.target.setCurrentIndex(max(0, self.target.findData(rule.target)))
        form.addRow("Classe ciblée", self.target)
        self.enabled = QCheckBox("Règle active")
        self.enabled.setChecked(rule.enabled)
        form.addRow("", self.enabled)
        self.direction = QComboBox()
        self.direction.addItem("Les deux sens", "both")
        self.direction.addItem("Sens de la flèche", "negative_to_positive")
        self.direction.addItem("Sens inverse de la flèche", "positive_to_negative")
        self.direction.setCurrentIndex(max(0, self.direction.findData(rule.direction)))
        self.dwell = QDoubleSpinBox()
        self.dwell.setRange(0, 86400)
        self.dwell.setSuffix(" s")
        self.dwell.setValue(rule.dwell_seconds)
        if rule.kind == "line":
            form.addRow("Direction", self.direction)
        else:
            form.addRow("Séjour minimal", self.dwell)
        self.hysteresis = QDoubleSpinBox()
        self.hysteresis.setRange(0, 100)
        self.hysteresis.setSuffix(" px")
        self.hysteresis.setValue(rule.hysteresis)
        form.addRow("Tolérance de frontière", self.hysteresis)
        self.cooldown = QDoubleSpinBox()
        self.cooldown.setRange(0, 3600)
        self.cooldown.setSuffix(" s")
        self.cooldown.setValue(rule.cooldown)
        if rule.kind == "line":
            form.addRow("Délai entre passages", self.cooldown)
        layout.addLayout(form)
        note = QLabel(
            "Sélectionnez une règle, puis faites glisser ses sommets dans la vidéo pour la modifier."
        )
        note.setWordWrap(True)
        note.setObjectName("subtitle")
        layout.addWidget(note)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Enregistrer")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Annuler")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def value(self):
        data = self.rule.model_dump()
        data.update(
            name=self.name.text().strip(),
            target=self.target.currentData(),
            enabled=self.enabled.isChecked(),
            direction=self.direction.currentData(),
            dwell_seconds=self.dwell.value(),
            hysteresis=self.hysteresis.value(),
            cooldown=self.cooldown.value(),
        )
        return SpatialRule.model_validate(data)

    def accept(self):
        try:
            self.value()
        except ValueError:
            QMessageBox.warning(self, "Règle", "Vérifiez le nom et les paramètres de la règle.")
            return
        super().accept()
