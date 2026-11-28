from __future__ import annotations

from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QPushButton

from ..widgets import Card, LabeledSlider
from .base import PageBase


class RumblePage(PageBase):
    title = "Titreşim"
    subtitle = "Kolun motorlarını test et. Oyun içi titreşimi oyun doğrudan kola gönderir."

    def build(self):
        test = Card("Motor testi")
        self.sl_left = LabeledSlider("Sol motor (güçlü)", 0, 255, 180)
        self.sl_right = LabeledSlider("Sağ motor (hafif)", 0, 255, 120)
        test.add(self.sl_left)
        test.add(self.sl_right)
        brow = QHBoxLayout()
        b1 = QPushButton("Kısa test (0.6 s)")
        b1.setObjectName("primary")
        b1.clicked.connect(lambda: self.service.test_rumble(self.sl_left.value(), self.sl_right.value(), 600))
        b2 = QPushButton("Uzun test (3 s)")
        b2.clicked.connect(lambda: self.service.test_rumble(self.sl_left.value(), self.sl_right.value(), 3000))
        b3 = QPushButton("Durdur")
        b3.clicked.connect(self.service.stop_rumble)
        brow.addWidget(b1)
        brow.addWidget(b2)
        brow.addWidget(b3)
        brow.addStretch(1)
        test.add_layout(brow)
        self.cb_live = QCheckBox("Kaydırıcıyı sürüklerken canlı titreştir")
        test.add(self.cb_live)
        self.sl_left.valueChanged.connect(self._live)
        self.sl_right.valueChanged.connect(self._live)
        note = QLabel("Uygulama motorlara yalnızca test sırasında dokunur; oyunun kendi titreşimini ezmez. "
                      "Yeni yazılımlı kollarda 'gelişmiş titreşim' (v2) otomatik kullanılır.")
        note.setObjectName("muted")
        note.setWordWrap(True)
        test.add(note)
        test.setMaximumWidth(620)
        self.content.addWidget(test)

    def _live(self, *_):
        if self.cb_live.isChecked():
            self.service.test_rumble(self.sl_left.value(), self.sl_right.value(), 400)
