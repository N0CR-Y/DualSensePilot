from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QCheckBox, QComboBox, QHBoxLayout, QLabel, QPushButton

from ...i18n import tr
from ..widgets import Card, LabeledSlider
from .base import PageBase


class RumblePage(PageBase):
    title = "Titreşim"
    subtitle = "Kolun motorlarını test et. Oyun içi titreşimi oyun doğrudan kola gönderir."

    def build(self):
        test = Card(tr("Motor testi"))
        self.sl_left = LabeledSlider(tr("Sol motor (güçlü)"), 0, 255, 180)
        self.sl_right = LabeledSlider(tr("Sağ motor (hafif)"), 0, 255, 120)
        # kaydırıcı sürüklenirken her adımda dosyaya yazma
        self._save_gain = QTimer(self)
        self._save_gain.setSingleShot(True)
        self._save_gain.setInterval(500)
        self._save_gain.timeout.connect(self.service.store.save_settings)
        test.add(self.sl_left)
        test.add(self.sl_right)
        brow = QHBoxLayout()
        b1 = QPushButton(tr("Kısa test (0.6 s)"))
        b1.setObjectName("primary")
        b1.clicked.connect(lambda: self.service.test_rumble(self.sl_left.value(), self.sl_right.value(), 600))
        b2 = QPushButton(tr("Uzun test (3 s)"))
        b2.clicked.connect(lambda: self.service.test_rumble(self.sl_left.value(), self.sl_right.value(), 3000))
        b3 = QPushButton(tr("Durdur"))
        b3.clicked.connect(self.service.stop_rumble)
        brow.addWidget(b1)
        brow.addWidget(b2)
        brow.addWidget(b3)
        brow.addStretch(1)
        test.add_layout(brow)
        self.cb_live = QCheckBox(tr("Kaydırıcıyı sürüklerken canlı titreştir"))
        test.add(self.cb_live)
        self.sl_left.valueChanged.connect(self._live)
        self.sl_right.valueChanged.connect(self._live)
        note = QLabel(tr("Uygulama motorlara yalnızca test sırasında dokunur; oyunun kendi titreşimini ezmez. "
                      "Yeni yazılımlı kollarda 'gelişmiş titreşim' (v2) otomatik kullanılır."))
        note.setObjectName("muted")
        note.setWordWrap(True)
        test.add(note)
        test.setMaximumWidth(620)
        self.content.addWidget(test)

        st = self.service.store.settings
        audio = Card(tr("Sese göre efekt"))
        arow = QHBoxLayout()
        arow.addWidget(QLabel(tr("Efekt")))
        self.cb_audio = QComboBox()
        for key, label in (("off", tr("Kapalı")), ("rumble", tr("Titreşim")), ("light", tr("Işık")),
                           ("both", tr("Titreşim ve ışık"))):
            self.cb_audio.addItem(label, key)
        self.cb_audio.setCurrentIndex(max(0, self.cb_audio.findData(st.audio_mode)))
        self.cb_audio.currentIndexChanged.connect(self._audio_changed)
        arow.addWidget(self.cb_audio)
        arow.addStretch(1)
        audio.add_layout(arow)
        self.sl_gain = LabeledSlider(tr("Duyarlılık"), 20, 300, st.audio_gain, "%")
        self.sl_gain.valueChanged.connect(self._gain_changed)
        audio.add(self.sl_gain)
        anote = QLabel(tr("Bilgisayarın ses çıkışının seviyesine göre titretir ya da ışığı parlatır. Ses kaydedilmez. "
                       "Titreşim açıkken oyunun kendi titreşimini ezer; ışık seçiliyse parlaklık sesle değişir."))
        anote.setObjectName("muted")
        anote.setWordWrap(True)
        audio.add(anote)
        audio.setMaximumWidth(620)
        self.content.addWidget(audio)

    def _audio_changed(self, _i):
        self.service.store.settings.audio_mode = self.cb_audio.currentData()
        self.service.store.save_settings()
        self.service.update_outputs()

    def _gain_changed(self, v):
        self.service.store.settings.audio_gain = v
        self._save_gain.start()

    def _live(self, *_):
        if self.cb_live.isChecked():
            self.service.test_rumble(self.sl_left.value(), self.sl_right.value(), 400)
