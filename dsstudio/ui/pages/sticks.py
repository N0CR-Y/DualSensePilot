from __future__ import annotations

import math
import time

from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton

from ...i18n import tr
from ..graphs import StickView
from ..widgets import Card
from .base import PageBase


class SticksPage(PageBase):
    title = "Çubuk testi"
    subtitle = ("Çubukları birkaç tur çevirince dış sınır ve dairesellik görünür. Bu ekran yalnızca gösterir; "
                "oyundaki kaymayı değiştirmez.")

    MEASURE_S = 1.5

    def build(self):
        row = QHBoxLayout()
        row.setSpacing(14)
        self.views, self.labels = [], []
        for title in (tr("Sol çubuk"), tr("Sağ çubuk")):
            card = Card(tr(title))
            view = StickView()
            view.setMaximumHeight(380)
            label = QLabel("-")
            label.setObjectName("muted")
            label.setWordWrap(True)
            card.add(view)
            card.add(label)
            row.addWidget(card, 1)
            self.views.append(view)
            self.labels.append(label)
        self.content.addLayout(row)

        tools = QHBoxLayout()
        self.btn_drift = QPushButton(tr("Kaymayı ölç"))
        self.btn_drift.setObjectName("primary")
        self.btn_drift.clicked.connect(self._start_measure)
        clear = QPushButton(tr("Sıfırla"))
        clear.clicked.connect(self._reset)
        tools.addWidget(self.btn_drift)
        tools.addWidget(clear)
        self.lbl_drift = QLabel(tr("Ölçerken çubuklara dokunma."))
        self.lbl_drift.setObjectName("muted")
        self.lbl_drift.setWordWrap(True)
        tools.addWidget(self.lbl_drift, 1)
        self.content.addLayout(tools)
        self._until = 0.0
        self._samples: list[tuple[int, int, int, int]] = []

    def _reset(self):
        for v in self.views:
            v.reset()
        self._until = 0.0
        self.lbl_drift.setText(tr("Ölçerken çubuklara dokunma."))

    def _start_measure(self):
        if not self.service.connected:
            self.lbl_drift.setText(tr("Kol bağlı değil."))
            return
        self._samples = []
        self._until = time.monotonic() + self.MEASURE_S
        self.lbl_drift.setText(tr("Ölçülüyor…"))

    def update_live(self):
        s = self.service.last_state
        if s is None:
            return
        left, right = self.views
        left.set_position(s.lx, s.ly, s.l3)
        right.set_position(s.rx, s.ry, s.r3)
        for view, label in zip(self.views, self.labels):
            text = tr("Konum: x {x}  y {y}").format(x=f"{view.x:+.2f}", y=f"{view.y:+.2f}")
            error = view.circularity_error()
            text += "\n" + (tr("Dairesellik hatası: %{}").format(f"{error:.1f}") if error is not None
                            else tr("Dairesellik için çubuğu tam tur çevir"))
            label.setText(text)
        if self._until:
            self._samples.append((s.lx, s.ly, s.rx, s.ry))
            if time.monotonic() >= self._until:
                self._finish_measure()

    def _finish_measure(self):
        self._until = 0.0
        n = len(self._samples)
        mean = [sum(v[i] for v in self._samples) / n for i in range(4)]
        parts = []
        for name, i in ((tr("Sol çubuk"), 0), (tr("Sağ çubuk"), 2)):
            off = math.hypot(mean[i] - 127.5, mean[i + 1] - 127.5) / 127.5 * 100
            verdict = tr("normal") if off < 6 else tr("hafif kayma") if off < 12 else tr("belirgin kayma")
            parts.append(f"{tr(name)}: %{off:.1f} ({verdict})")
        self.lbl_drift.setText("   ·   ".join(parts))
