"""Tetik direnci grafiği ve çubuk test göstergesi."""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from ..core import triggers as T
from ..i18n import tr
from . import theme


class TriggerGraph(QWidget):
    """Tetik yolu (yatay) boyunca direnç (dikey); tetiğin anlık yeri çizgiyle gösterilir."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(110)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._data: tuple[list[float], bool] | None = ([0.0] * 10, False)
        self._value = 0

    def set_effect(self, mode: str, params: dict):
        self._data = T.preview(mode, params)
        self.update()

    def set_value(self, value: int):
        if value != self._value:
            self._value = value
            self.update()

    def paintEvent(self, _ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        muted = QColor(theme.MUTED)
        plot = QRectF(8, 6, self.width() - 16, self.height() - 24)
        grid = QColor(muted)
        grid.setAlpha(45)
        p.setPen(QPen(grid, 1))
        for i in range(11):
            x = plot.left() + plot.width() * i / 10
            p.drawLine(QPointF(x, plot.top()), QPointF(x, plot.bottom()))
        p.drawLine(plot.bottomLeft(), plot.bottomRight())
        if self._data is None:
            p.setPen(muted)
            p.drawText(plot, Qt.AlignCenter, tr("Bu modun önizlemesi yok"))
        else:
            levels, vib = self._data
            accent = QColor(theme.ACCENT)
            fill = QColor(accent)
            fill.setAlpha(150)
            w = plot.width() / 10
            for i, level in enumerate(levels):
                if level <= 0:
                    continue
                h = plot.height() * level
                bar = QRectF(plot.left() + i * w + 1, plot.bottom() - h, w - 2, h)
                p.setPen(Qt.NoPen)
                p.setBrush(fill)
                p.drawRoundedRect(bar, 3, 3)
                if vib:
                    p.setPen(QPen(QColor(theme.ACCENT_HI), 1.4))
                    path = QPainterPath(QPointF(bar.left(), bar.top()))
                    for k in range(1, 9):
                        path.lineTo(bar.left() + bar.width() * k / 8, bar.top() + (3 if k % 2 else -3))
                    p.setBrush(Qt.NoBrush)
                    p.drawPath(path)
        x = plot.left() + plot.width() * self._value / 255
        p.setPen(QPen(QColor("white"), 2))
        p.drawLine(QPointF(x, plot.top()), QPointF(x, plot.bottom()))
        p.setPen(muted)
        label = QRectF(8, plot.bottom() + 2, plot.width(), 16)
        p.drawText(label, Qt.AlignLeft, tr("serbest"))
        p.drawText(label, Qt.AlignRight, tr("tam basılı"))


class StickView(QWidget):
    """Bir çubuğun yeri, ulaştığı dış sınır ve dairesellik hatası."""

    BINS = 72

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(280, 280)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.x = self.y = 0.0
        self.pressed = False
        self.reach = [0.0] * self.BINS

    def reset(self):
        self.reach = [0.0] * self.BINS
        self.update()

    def set_position(self, raw_x: int, raw_y: int, pressed: bool = False):
        x = max(-1.0, min(1.0, (raw_x - 127.5) / 127.5))
        y = max(-1.0, min(1.0, (raw_y - 127.5) / 127.5))
        radius = math.hypot(x, y)
        if radius > 0.5:
            i = int((math.atan2(y, x) % (2 * math.pi)) / (2 * math.pi) * self.BINS) % self.BINS
            self.reach[i] = max(self.reach[i], radius)
        if (x, y, pressed) != (self.x, self.y, self.pressed):
            self.x, self.y, self.pressed = x, y, pressed
            self.update()

    def circularity_error(self) -> float | None:
        """Dış sınırın birim daireden ortalama sapması (%); tur tamamlanmadıysa None."""
        done = [r for r in self.reach if r > 0]
        if len(done) < self.BINS * 0.9:
            return None
        return sum(abs(r - 1.0) for r in done) / len(done) * 100

    def paintEvent(self, _ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = QPointF(self.width() / 2, self.height() / 2)
        # köşelere taşabilen kare aralık için yarıçap biraz küçük tutulur
        r = min(self.width(), self.height()) / 2 / 1.18
        muted = QColor(theme.MUTED)
        grid = QColor(muted)
        grid.setAlpha(80)
        p.setPen(QPen(grid, 1))
        p.setBrush(QColor(theme.BG3))
        p.drawEllipse(c, r, r)
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(c, r / 2, r / 2)
        p.drawLine(QPointF(c.x() - r, c.y()), QPointF(c.x() + r, c.y()))
        p.drawLine(QPointF(c.x(), c.y() - r), QPointF(c.x(), c.y() + r))

        p.setPen(QPen(QColor(theme.ACCENT_HI), 2))
        for i, reach in enumerate(self.reach):
            j = (i + 1) % self.BINS
            if reach > 0 and self.reach[j] > 0:
                a = [(c + QPointF(math.cos(t), math.sin(t)) * (r * v)) for t, v in
                     ((2 * math.pi * (i + 0.5) / self.BINS, reach),
                      (2 * math.pi * (j + 0.5) / self.BINS, self.reach[j]))]
                p.drawLine(a[0], a[1])

        dot = c + QPointF(self.x, self.y) * r
        p.setPen(QPen(QColor(theme.ACCENT), 2))
        p.drawLine(c, dot)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(theme.ACCENT_HI) if self.pressed else QColor("white"))
        p.drawEllipse(dot, 8, 8)
