"""Ortak arayüz bileşenleri."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import (QColor, QPainter, QPen, QBrush, QFont, QFontMetrics, QIcon, QPixmap, QLinearGradient,
                           QRadialGradient, QPolygonF)
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QSlider, QVBoxLayout, QWidget,
                               QPushButton, QColorDialog, QGridLayout)

from ..i18n import tr
from . import theme


class Card(QFrame):
    """Başlıklı kart."""

    def __init__(self, title: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(16, 14, 16, 14)
        self._layout.setSpacing(10)
        if title:
            t = QLabel(title)
            t.setObjectName("cardTitle")
            self._layout.addWidget(t)
        self.body = QVBoxLayout()
        self.body.setSpacing(8)
        self._layout.addLayout(self.body)

    def add(self, w: QWidget):
        self.body.addWidget(w)
        return w

    def add_layout(self, l):
        self.body.addLayout(l)
        return l


class LabeledSlider(QWidget):
    valueChanged = Signal(int)

    def __init__(self, label: str, lo: int, hi: int, value: int = 0, unit: str = "", parent=None):
        super().__init__(parent)
        self.unit = unit
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        self.label = QLabel(label)
        self.label.setMinimumWidth(130)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(lo, hi)
        self.slider.setValue(value)
        self.value_label = QLabel()
        self.value_label.setMinimumWidth(52)
        self.value_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.value_label.setObjectName("muted")
        lay.addWidget(self.label)
        lay.addWidget(self.slider, 1)
        lay.addWidget(self.value_label)
        self.slider.valueChanged.connect(self._on_change)
        self._on_change(value)

    def _on_change(self, v):
        self.value_label.setText(f"{v}{(' ' + self.unit) if self.unit else ''}")
        self.valueChanged.emit(v)

    def value(self) -> int:
        return self.slider.value()

    def setValue(self, v: int):
        self.slider.setValue(int(v))

    def setRange(self, lo: int, hi: int):
        self.slider.setRange(lo, hi)


class ColorButton(QPushButton):
    colorChanged = Signal(QColor)

    def __init__(self, color=QColor(0, 110, 255), parent=None):
        super().__init__(parent)
        self._color = QColor(color)
        self.setFixedSize(64, 32)
        self.clicked.connect(self._pick)
        self._refresh()

    def _refresh(self):
        self.setStyleSheet(f"QPushButton {{ background: {self._color.name()}; border: 2px solid rgba(255,255,255,60%); border-radius: 10px; }}")

    def _pick(self):
        c = QColorDialog.getColor(self._color, self, tr("Işık çubuğu rengi"))
        if c.isValid():
            self.setColor(c)
            self.colorChanged.emit(c)

    def color(self) -> QColor:
        return QColor(self._color)

    def setColor(self, c: QColor):
        self._color = QColor(c)
        self._refresh()


class Swatch(QPushButton):
    def __init__(self, color: QColor, parent=None):
        super().__init__(parent)
        self.color = QColor(color)
        self.setFixedSize(26, 26)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet(f"QPushButton {{ background: {self.color.name()}; border: 1px solid #00000066; border-radius: 13px; }}"
                           f"QPushButton:hover {{ border: 2px solid white; }}")


class Badge(QLabel):
    def __init__(self, text="", kind="info", parent=None):
        super().__init__(text, parent)
        self.setKind(kind)

    def setKind(self, kind: str):
        self.setObjectName({"ok": "badgeOk", "off": "badgeOff"}.get(kind, "badgeInfo"))
        self.style().unpolish(self)
        self.style().polish(self)


def _font(px: int, bold: bool = False) -> QFont:
    f = QFont("Segoe UI")
    f.setPixelSize(px)
    f.setBold(bold)
    return f


# ---------------------------------------------------------------------------
class StatusStrip(QWidget):
    """Üst çubuk sol: bağlantı durumu, bağlantı türü, pil ve şarj."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(232, 52)
        self._st = (False, "", 0, False, False, False)

    def set_status(self, connected: bool, kind: str, pct: int, charging: bool, full: bool, error: bool):
        st = (bool(connected), kind, int(pct), bool(charging), bool(full), bool(error))
        if st != self._st:
            self._st = st
            self.update()

    def paintEvent(self, ev):
        connected, kind, pct, charging, full, error = self._st
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)

        # 1. satır: nokta + durum + bağlantı türü
        dot = QColor("#3ee08f") if connected else QColor("#ff6b6b")
        g = QRadialGradient(QPointF(8, 11), 9)
        g0 = QColor(dot)
        g0.setAlpha(110)
        g1 = QColor(dot)
        g1.setAlpha(0)
        g.setColorAt(0, g0)
        g.setColorAt(1, g1)
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawEllipse(QPointF(8, 11), 9, 9)
        p.setBrush(dot)
        p.drawEllipse(QPointF(8, 11), 4.2, 4.2)
        text = tr("Bağlı") if connected else tr("Kol aranıyor…")
        f = _font(14, True)
        p.setFont(f)
        p.setPen(QColor(theme.TEXT))
        p.drawText(QRectF(22, 0, 150, 22), Qt.AlignVCenter | Qt.AlignLeft, text)
        if connected and kind:
            tw = QFontMetrics(f).horizontalAdvance(text)
            cf = _font(11, True)
            cw = QFontMetrics(cf).horizontalAdvance(kind) + 16
            chip = QRectF(22 + tw + 10, 2, cw, 18)
            acc = QColor(theme.ACCENT)
            fill = QColor(acc)
            fill.setAlpha(40)
            p.setPen(QPen(acc, 1.0))
            p.setBrush(fill)
            p.drawRoundedRect(chip, 9, 9)
            p.setFont(cf)
            p.setPen(acc.lighter(125))
            p.drawText(chip, Qt.AlignCenter, kind)

        # 2. satır: pil
        by = 29.0
        fg = QColor(255, 255, 255, 210) if connected else QColor(255, 255, 255, 90)
        p.setPen(QPen(fg, 1.6))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(QRectF(1, by, 34, 16), 4.5, 4.5)
        p.setPen(Qt.NoPen)
        p.setBrush(fg)
        p.drawRoundedRect(QRectF(36.5, by + 5, 3, 6), 1.2, 1.2)
        if connected:
            if charging or full:
                col = QColor(theme.ACCENT)
            elif pct > 50:
                col = QColor("#3ee08f")
            elif pct > 20:
                col = QColor("#ffc24a")
            else:
                col = QColor("#ff5c5c")
            w = max(2.0, 28.0 * max(0, min(100, pct)) / 100.0) if pct > 0 else 0
            if w:
                p.setBrush(col)
                p.drawRoundedRect(QRectF(4, by + 3, w, 10), 2.5, 2.5)
            if charging:
                bolt = QPolygonF([QPointF(20, by + 1.5), QPointF(12, by + 9.5), QPointF(17, by + 9.5),
                                  QPointF(15, by + 15), QPointF(25, by + 6.5), QPointF(19.5, by + 6.5)])
                p.setPen(QPen(QColor(0, 0, 0, 150), 0.8))
                p.setBrush(QColor("white"))
                p.drawPolygon(bolt)
            if error:
                info = tr("Pil hatası")
            elif full:
                info = tr("Şarj oldu")
            elif charging:
                info = tr("Şarj oluyor")
            else:
                info = tr("Pil ile çalışıyor")
            label = f"%{pct}  ·  {info}"
            p.setPen(QColor(theme.TEXT))
            p.setFont(_font(13, False))
            p.drawText(QRectF(48, by - 2, 200, 20), Qt.AlignVCenter | Qt.AlignLeft, label)
        else:
            p.setPen(QColor(theme.MUTED))
            p.setFont(_font(12, False))
            p.drawText(QRectF(48, by - 2, 200, 20), Qt.AlignVCenter | Qt.AlignLeft, tr("Pil bilgisi yok"))
        p.end()


class AxisBar(QWidget):
    """-1..1 aralığında yatay gösterge (jiroskop/ivmeölçer için)."""

    def __init__(self, label: str, parent=None):
        super().__init__(parent)
        self.label = label
        self.value = 0.0
        self.setFixedHeight(18)

    def set(self, v: float):
        self.value = max(-1.0, min(1.0, v))
        self.update()

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        p.setPen(QColor(theme.MUTED))
        p.setFont(QFont("Segoe UI", 8))
        p.drawText(QRectF(0, 0, 40, h), Qt.AlignVCenter | Qt.AlignLeft, self.label)
        bar = QRectF(44, 4, w - 48, h - 8)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 30))
        p.drawRoundedRect(bar, 4, 4)
        mid = bar.left() + bar.width() / 2
        x = mid + self.value * bar.width() / 2
        p.setBrush(QColor(theme.ACCENT))
        if x >= mid:
            p.drawRoundedRect(QRectF(mid, bar.top(), x - mid, bar.height()), 3, 3)
        else:
            p.drawRoundedRect(QRectF(x, bar.top(), mid - x, bar.height()), 3, 3)
        p.end()


def make_app_icon(color: QColor = QColor(theme.ACCENT), size: int = 64) -> QIcon:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    g = QLinearGradient(0, 0, size, size)
    g.setColorAt(0, color.lighter(120))
    g.setColorAt(1, color.darker(130))
    p.setBrush(QBrush(g))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(QRectF(2, 2, size - 4, size - 4), size * 0.25, size * 0.25)
    p.setBrush(QColor("white"))
    s = size
    p.drawRoundedRect(QRectF(s * 0.18, s * 0.36, s * 0.64, s * 0.30), s * 0.15, s * 0.15)
    p.setBrush(color.darker(140))
    p.drawEllipse(QPointF(s * 0.34, s * 0.51), s * 0.07, s * 0.07)
    p.drawEllipse(QPointF(s * 0.66, s * 0.51), s * 0.07, s * 0.07)
    p.end()
    return QIcon(pm)


def hline():
    f = QFrame()
    f.setFrameShape(QFrame.HLine)
    f.setStyleSheet("color: rgba(255,255,255,30);")
    return f


def grid_two(pairs: list[tuple[str, QWidget]]) -> QGridLayout:
    g = QGridLayout()
    g.setHorizontalSpacing(12)
    g.setVerticalSpacing(8)
    for i, (label, w) in enumerate(pairs):
        lab = QLabel(label)
        lab.setObjectName("muted")
        g.addWidget(lab, i, 0)
        g.addWidget(w, i, 1)
    g.setColumnStretch(1, 1)
    return g

