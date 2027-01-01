"""Ortak arayüz bileşenleri."""
from __future__ import annotations

import math

from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import (QColor, QPainter, QPen, QBrush, QFont, QFontMetrics, QIcon, QPixmap, QLinearGradient,
                           QRadialGradient, QPainterPath, QPolygonF,
                           QTransform)
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QSlider, QVBoxLayout, QWidget,
                               QPushButton, QColorDialog, QSizePolicy, QGridLayout)

from ..i18n import tr
from ..core import protocol as P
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


# ---------------------------------------------------------------------------
#  Gerçekçi DualSense çizimi
# ---------------------------------------------------------------------------
CW, CH = 620.0, 422.0
_MIRROR_AXIS = 620.0


def _mx(pt):
    return (_MIRROR_AXIS - pt[0], pt[1])


def _symmetric(start, segs) -> QPainterPath:
    """Sağ yarıyı bezier ile alır, aynalayarak simetrik kapalı yol üretir.
    Başlangıç ve bitiş noktası orta eksende (x = 310) olmalıdır."""
    path = QPainterPath(QPointF(*start))
    starts = [start] + [s[2] for s in segs]
    for c1, c2, e in segs:
        path.cubicTo(QPointF(*c1), QPointF(*c2), QPointF(*e))
    for i in range(len(segs) - 1, -1, -1):
        c1, c2, _e = segs[i]
        path.cubicTo(QPointF(*_mx(c2)), QPointF(*_mx(c1)), QPointF(*_mx(starts[i])))
    path.closeSubpath()
    return path


def _path(start, segs) -> QPainterPath:
    path = QPainterPath(QPointF(*start))
    for c1, c2, e in segs:
        path.cubicTo(QPointF(*c1), QPointF(*c2), QPointF(*e))
    return path


def _mirrored(path: QPainterPath) -> QPainterPath:
    return QTransform(-1, 0, 0, 1, _MIRROR_AXIS, 0).map(path)


def _build_body() -> QPainterPath:
    """Kolun dış silueti (siyah alt gövde)."""
    return _symmetric((310.0, 96.0), [
        ((356, 96), (398, 91), (436, 88)),       # üst kenar
        ((482, 83), (518, 92), (536, 118)),      # omuz
        ((560, 152), (580, 232), (592, 298)),    # sap dış kenarı
        ((602, 356), (590, 390), (558, 392)),    # sap ucu
        ((530, 394), (514, 372), (500, 342)),
        ((482, 302), (466, 278), (434, 272)),    # sap iç kenarı
        ((398, 270), (362, 282), (310, 282)),    # alt orta
    ])


def _build_plate() -> QPainterPath:
    """Sağ beyaz yan kapak (sol kapak bunun aynasıdır)."""
    path = _path((392.0, 95.0), [
        ((408, 92), (422, 89), (436, 88)),
        ((482, 83), (518, 92), (536, 118)),
        ((560, 152), (580, 232), (592, 298)),
        ((602, 356), (590, 390), (558, 392)),
        ((536, 393), (521, 381), (511, 362)),
        ((499, 322), (484, 270), (452, 240)),    # siyah gövdeyle dikiş
        ((432, 222), (424, 204), (408, 191)),
        ((390, 176), (386, 158), (389, 136)),
    ])
    path.closeSubpath()
    return path


def _build_shoulder() -> QPainterPath:
    """Sağ R1 (üst kenarı izleyen kavisli tuş)."""
    path = _path((420.0, 90.0), [
        ((422, 76), (436, 70), (466, 69)),
        ((502, 68), (524, 80), (532, 108)),
        ((500, 92), (462, 86), (420, 90)),
    ])
    path.closeSubpath()
    return path


def _build_trigger() -> QPainterPath:
    """Sağ R2."""
    path = _path((432.0, 84.0), [
        ((432, 50), (442, 34), (466, 33)),
        ((494, 32), (512, 52), (516, 86)),
        ((490, 74), (460, 74), (432, 84)),
    ])
    path.closeSubpath()
    return path


def _font(px: int, bold: bool = False) -> QFont:
    f = QFont("Segoe UI")
    f.setPixelSize(px)
    f.setBold(bold)
    return f


class ControllerView(QWidget):
    """Kolun canlı durumunu gerçekçi biçimde çizer."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.state: P.InputState | None = None
        self.lightbar = QColor(0, 110, 255)
        self._body = _build_body()
        self._plate = _build_plate()
        # omuz tuşları önden yalnızca ince bir şerit olarak görünür
        squash = QTransform().translate(0, 90).scale(1.0, 0.45).translate(0, -90)
        self._shoulder = squash.map(_build_shoulder())
        self._trigger = QTransform().translate(0, 14).map(squash.map(_build_trigger()))
        self._pad = _symmetric((310.0, 99.0), [
            ((352, 99), (384, 100), (385, 110)),
            ((384, 140), (376, 176), (362, 180)),
            ((348, 184), (330, 184), (310, 184)),
        ])
        self.setMinimumSize(520, 336)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_state(self, s: P.InputState | None, lightbar=None):
        self.state = s
        if lightbar is not None:
            self.lightbar = QColor(*lightbar)
        self.update()

    # -- yardımcılar -------------------------------------------------------
    @staticmethod
    def _accent() -> QColor:
        return QColor(theme.ACCENT)

    @staticmethod
    def _text(p: QPainter, rect: QRectF, text: str, px=12, bold=False, color=None, align=Qt.AlignCenter):
        p.setFont(_font(px, bold))
        p.setPen(color or QColor(theme.TEXT))
        p.drawText(rect, align, text)

    # -- ana çizim ----------------------------------------------------------
    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
        w, h = self.width(), self.height()
        k = min(w / CW, h / CH)
        p.translate((w - CW * k) / 2, (h - CH * k) / 2)
        p.scale(k, k)
        connected = self.state is not None
        s = self.state or P.InputState()
        p.setOpacity(1.0 if connected else 0.5)

        self._draw_shadow(p)
        self._draw_triggers(p, s)
        self._draw_shoulders(p, s)
        self._draw_body(p)
        self._draw_touchpad(p, s)
        self._draw_lightbar(p)
        self._draw_dpad(p, s)
        self._draw_face(p, s)
        self._draw_sticks(p, s)
        self._draw_center(p, s)

        p.setOpacity(1.0)
        muted = QColor(theme.MUTED)
        if connected:
            self._text(p, QRectF(0, 402, CW, 18),
                       tr("Sol çubuk {lx}, {ly}      Sağ çubuk {rx}, {ry}").format(lx=s.lx, ly=s.ly, rx=s.rx, ry=s.ry), 12, False, muted)
        else:
            self._text(p, QRectF(0, 402, CW, 18),
                       tr("Kol bağlı değil. PS tuşuna bas ya da USB ile tak."), 12, False, muted)
        p.end()

    # -- parçalar ---------------------------------------------------------
    def _draw_shadow(self, p: QPainter):
        p.save()
        p.translate(310, 394)
        p.scale(1.0, 0.09)
        g = QRadialGradient(QPointF(0, 0), 270)
        g.setColorAt(0.0, QColor(0, 0, 0, 150))
        g.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawEllipse(QPointF(0, 0), 270, 270)
        p.restore()

    def _draw_triggers(self, p: QPainter, s: P.InputState):
        acc = self._accent()
        for path, val, label in ((_mirrored(self._trigger), s.l2, "L2"), (self._trigger, s.r2, "R2")):
            r = path.boundingRect()
            g = QLinearGradient(r.topLeft(), r.bottomLeft())
            g.setColorAt(0.0, QColor("#57525f"))
            g.setColorAt(0.25, QColor("#2c2834"))
            g.setColorAt(1.0, QColor("#0d0b11"))
            p.setPen(QPen(QColor(255, 255, 255, 55), 1.1))
            p.setBrush(g)
            p.drawPath(path)
            frac = max(0.0, min(1.0, val / 255.0))
            if frac > 0:
                p.save()
                p.setClipPath(path)
                p.fillRect(QRectF(r.left(), r.top(), r.width(), r.height() * frac), acc)
                p.restore()
            self._text(p, QRectF(r.center().x() - 48, r.top() - 20, 96, 18), f"{label}  {int(round(frac * 100))}%", 12, True)

    def _draw_shoulders(self, p: QPainter, s: P.InputState):
        acc = self._accent()
        for path, pressed in ((_mirrored(self._shoulder), s.l1), (self._shoulder, s.r1)):
            r = path.boundingRect()
            g = QLinearGradient(r.topLeft(), r.bottomLeft())
            if pressed:
                g.setColorAt(0, acc.lighter(130))
                g.setColorAt(1, acc)
            else:
                g.setColorAt(0.0, QColor("#4d4857"))
                g.setColorAt(0.3, QColor("#24202b"))
                g.setColorAt(1.0, QColor("#0e0c12"))
            p.setPen(QPen(QColor(255, 255, 255, 65), 1.1))
            p.setBrush(g)
            p.drawPath(path)

    def _draw_body(self, p: QPainter):
        body = self._body
        # siyah alt gövde
        g = QLinearGradient(0, 90, 0, 390)
        g.setColorAt(0.0, QColor("#34303c"))
        g.setColorAt(0.45, QColor("#1c1922"))
        g.setColorAt(1.0, QColor("#0b0a0e"))
        p.setPen(QPen(QColor(255, 255, 255, 45), 1.2))
        p.setBrush(g)
        p.drawPath(body)

        # beyaz yan kapaklar
        for plate, side in ((_mirrored(self._plate), -1), (self._plate, 1)):
            def x(v, side=side):
                return 310 + side * (v - 310)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(0, 0, 0, 120))
            p.drawPath(plate.translated(-side * 2.0, 2.5))
            lg = QLinearGradient(x(440), 90, x(570), 392)
            lg.setColorAt(0.0, QColor("#ffffff"))
            lg.setColorAt(0.55, QColor("#e4e5ec"))
            lg.setColorAt(1.0, QColor("#a9adbc"))
            p.setPen(QPen(QColor(40, 36, 56, 200), 1.2))
            p.setBrush(lg)
            p.drawPath(plate)
            p.save()
            p.setClipPath(plate)
            # kenar gölgesi: yuvarlatılmış hacim
            p.setBrush(Qt.NoBrush)
            for step in range(16):   # ince adımlar: bantlanmasız geçiş
                p.setPen(QPen(QColor(45, 40, 72, 5), 32 - step * 2))
                p.drawPath(plate)
            # sap ve omuz parlaması
            for cx, cy, rx, ry, a in ((540, 270, 30, 92, 190), (480, 112, 56, 20, 210)):
                p.save()
                p.translate(x(cx), cy)
                p.rotate(-side * 12)
                p.scale(rx, ry)
                rg = QRadialGradient(QPointF(0, 0), 1)
                rg.setColorAt(0, QColor(255, 255, 255, a))
                rg.setColorAt(1, QColor(255, 255, 255, 0))
                p.setPen(Qt.NoPen)
                p.setBrush(rg)
                p.drawEllipse(QPointF(0, 0), 1, 1)
                p.restore()
            p.restore()

    def _draw_touchpad(self, p: QPainter, s: P.InputState):
        pad = self._pad
        rect = pad.boundingRect()
        # dokunmatik yüzeyin çevresindeki yuva
        p.setPen(QPen(QColor("#0c0a10"), 8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawPath(pad)
        g = QLinearGradient(0, rect.top(), 0, rect.bottom())
        g.setColorAt(0.0, QColor("#ffffff"))
        g.setColorAt(0.6, QColor("#e6e7ee"))
        g.setColorAt(1.0, QColor("#c2c5d1"))
        p.setPen(QPen(QColor(12, 8, 20, 140), 1.0))
        p.setBrush(g)
        p.drawPath(pad)
        if s.touch_btn:
            c = self._accent()
            c.setAlpha(110)
            p.setPen(Qt.NoPen)
            p.setBrush(c)
            p.drawPath(pad)
        p.save()
        p.setClipPath(pad)
        # ince mat doku
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(60, 55, 90, 22))
        for row in range(int(rect.height() // 5) + 1):
            for col in range(int(rect.width() // 5) + 1):
                p.drawEllipse(QPointF(rect.left() + col * 5 + (row % 2) * 2.5, rect.top() + row * 5), 0.7, 0.7)
        for tp in s.touch:
            if not tp.active:
                continue
            tx = rect.left() + tp.x / P.TOUCHPAD_W * rect.width()
            ty = rect.top() + tp.y / P.TOUCHPAD_H * rect.height()
            c = self._accent()
            rg = QRadialGradient(QPointF(tx, ty), 22)
            rg.setColorAt(0, c)
            c2 = QColor(c)
            c2.setAlpha(0)
            rg.setColorAt(1, c2)
            p.setPen(Qt.NoPen)
            p.setBrush(rg)
            p.drawEllipse(QPointF(tx, ty), 22, 22)
        p.restore()

    def _draw_lightbar(self, p: QPainter):
        lb = QColor(self.lightbar)
        dark = lb.red() + lb.green() + lb.blue() < 12
        if dark:
            lb = QColor(255, 255, 255, 30)
        else:
            amb = QRadialGradient(QPointF(310, 140), 150)
            c0 = QColor(lb)
            c0.setAlpha(60)
            c1 = QColor(lb)
            c1.setAlpha(0)
            amb.setColorAt(0, c0)
            amb.setColorAt(1, c1)
            p.save()
            p.setClipPath(self._body)
            p.setPen(Qt.NoPen)
            p.setBrush(amb)
            p.drawRect(QRectF(150, 60, 320, 240))
            p.restore()
        for sign in (0, 1):
            path = QPainterPath()
            if sign == 0:
                path.moveTo(225, 106)
                path.quadTo(227, 148, 242, 178)
            else:
                path.moveTo(395, 106)
                path.quadTo(393, 148, 378, 178)
            if not dark:
                for width, alpha in ((18, 28), (11, 60)):
                    c = QColor(lb)
                    c.setAlpha(alpha)
                    p.setPen(QPen(c, width, Qt.SolidLine, Qt.RoundCap))
                    p.setBrush(Qt.NoBrush)
                    p.drawPath(path)
            p.setPen(QPen(lb, 4.5, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)

    def _draw_dpad(self, p: QPainter, s: P.InputState):
        acc = self._accent()
        cx, cy = 154.0, 160.0
        # yuva
        p.setPen(QPen(QColor(20, 15, 35, 35), 1.0))
        p.setBrush(QColor(30, 25, 50, 22))
        p.drawEllipse(QPointF(cx, cy), 43, 43)
        for angle, pressed in ((0, s.dpad_up), (90, s.dpad_right), (180, s.dpad_down), (270, s.dpad_left)):
            p.save()
            p.translate(cx, cy)
            p.rotate(angle)
            key = QPainterPath(QPointF(0, -7))
            key.lineTo(10, -17)
            key.lineTo(10, -33)
            key.quadTo(10, -38, 5, -38)
            key.lineTo(-5, -38)
            key.quadTo(-10, -38, -10, -33)
            key.lineTo(-10, -17)
            key.closeSubpath()
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(0, 0, 0, 45))
            p.drawPath(key.translated(1, 2))
            p.setPen(QPen(QColor(30, 25, 55, 130), 1.1))
            p.setBrush(acc if pressed else QColor("#f4f5f9"))
            p.drawPath(key)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("white") if pressed else QColor("#6d6a7c"))
            p.drawPolygon(QPolygonF([QPointF(0, -32), QPointF(-4, -26), QPointF(4, -26)]))
            p.restore()
    def _glass_circle(self, p: QPainter, c: QPointF, r: float, pressed: bool, glow: QColor):
        if pressed:
            gc = QColor(glow)
            gc.setAlpha(90)
            rg = QRadialGradient(c, r + 12)
            rg.setColorAt(0.6, gc)
            gc2 = QColor(glow)
            gc2.setAlpha(0)
            rg.setColorAt(1.0, gc2)
            p.setPen(Qt.NoPen)
            p.setBrush(rg)
            p.drawEllipse(c, r + 12, r + 12)
        # koyu yuva, şeffaf kapak ve üstte yansıma
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(40, 34, 62, 75))
        p.drawEllipse(QPointF(c.x(), c.y() + 1.8), r + 1.2, r + 1.2)
        g = QRadialGradient(QPointF(c.x(), c.y() + r * 0.35), r * 1.35)
        if pressed:
            g.setColorAt(0, glow.lighter(140))
            g.setColorAt(1, glow)
        else:
            g.setColorAt(0, QColor("#ffffff"))
            g.setColorAt(0.7, QColor("#eceef4"))
            g.setColorAt(1, QColor("#b9bdcb"))
        p.setPen(QPen(QColor(50, 44, 76, 150), 1.1))
        p.setBrush(g)
        p.drawEllipse(c, r, r)
        shine = QLinearGradient(c.x(), c.y() - r, c.x(), c.y())
        shine.setColorAt(0, QColor(255, 255, 255, 230))
        shine.setColorAt(1, QColor(255, 255, 255, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(shine)
        p.drawEllipse(QPointF(c.x(), c.y() - r * 0.45), r * 0.68, r * 0.45)

    def _draw_face(self, p: QPainter, s: P.InputState):
        cx, cy, d, r = 466.0, 160.0, 30.0, 15.5
        p.setPen(QPen(QColor(20, 15, 35, 35), 1.0))
        p.setBrush(QColor(30, 25, 50, 22))
        p.drawEllipse(QPointF(cx, cy), 48, 48)
        items = [
            ("tri", QPointF(cx, cy - d), s.triangle, QColor("#17b88c")),
            ("cir", QPointF(cx + d, cy), s.circle, QColor("#ec4a60")),
            ("cro", QPointF(cx, cy + d), s.cross, QColor("#3f86f7")),
            ("squ", QPointF(cx - d, cy), s.square, QColor("#d95fc8")),
        ]
        for kind, c, pressed, col in items:
            self._glass_circle(p, c, r, pressed, col)
            sym = QColor("white") if pressed else QColor("#6f6c80")
            p.setPen(QPen(sym, 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            x, y = c.x(), c.y()
            if kind == "tri":
                p.drawPolygon(QPolygonF([QPointF(x, y - 7.5), QPointF(x + 7.5, y + 5.5), QPointF(x - 7.5, y + 5.5)]))
            elif kind == "cir":
                p.drawEllipse(c, 7, 7)
            elif kind == "cro":
                p.drawLine(QPointF(x - 6.5, y - 6.5), QPointF(x + 6.5, y + 6.5))
                p.drawLine(QPointF(x + 6.5, y - 6.5), QPointF(x - 6.5, y + 6.5))
            else:
                p.drawRect(QRectF(x - 6.5, y - 6.5, 13, 13))

    def _draw_sticks(self, p: QPainter, s: P.InputState):
        acc = self._accent()
        for cx, cy, ax, ay, pressed in ((240.0, 232.0, s.lx, s.ly, s.l3), (380.0, 232.0, s.rx, s.ry, s.r3)):
            c = QPointF(cx, cy)
            # yuva ve metalik halka
            ring = QLinearGradient(cx, cy - 37, cx, cy + 37)
            ring.setColorAt(0, QColor("#05040700"))
            ring.setColorAt(0.0, QColor("#050407"))
            ring.setColorAt(1.0, QColor("#55505f"))
            p.setPen(Qt.NoPen)
            p.setBrush(ring)
            p.drawEllipse(c, 37, 37)
            p.setBrush(QColor("#09080c"))
            p.drawEllipse(c, 33, 33)
            dx = (ax - 128) / 128.0 * 11
            dy = (ay - 128) / 128.0 * 11
            cap = QPointF(cx + dx, cy + dy)
            # çubuk boynu ve gölgesi
            p.setBrush(QColor("#1d1a23"))
            p.drawEllipse(QPointF(cx + dx * 0.4, cy + dy * 0.4), 20, 20)
            p.setBrush(QColor(0, 0, 0, 150))
            p.drawEllipse(QPointF(cap.x() + 1.0, cap.y() + 4), 27, 27)
            # tutma halkası
            g = QLinearGradient(cap.x(), cap.y() - 27, cap.x(), cap.y() + 27)
            g.setColorAt(0, QColor("#625d6d"))
            g.setColorAt(0.5, QColor("#2a2732"))
            g.setColorAt(1, QColor("#15131a"))
            p.setPen(QPen(acc if pressed else QColor(0, 0, 0, 190), 3.0 if pressed else 1.2))
            p.setBrush(g)
            p.drawEllipse(cap, 27, 27)
            # tırtıklar
            p.setPen(QPen(QColor(255, 255, 255, 34), 1.1, Qt.SolidLine, Qt.RoundCap))
            for i in range(48):
                a = math.radians(i * 7.5)
                p.drawLine(QPointF(cap.x() + math.cos(a) * 23, cap.y() + math.sin(a) * 23),
                           QPointF(cap.x() + math.cos(a) * 25.5, cap.y() + math.sin(a) * 25.5))
            # içbükey tepe: üstü karanlık, altı ışık alır
            dg = QLinearGradient(cap.x(), cap.y() - 19, cap.x(), cap.y() + 19)
            dg.setColorAt(0, QColor("#121016"))
            dg.setColorAt(1, QColor("#4a4654"))
            p.setPen(QPen(QColor(255, 255, 255, 40), 1.2))
            p.setBrush(dg)
            p.drawEllipse(cap, 19, 19)

    def _draw_center(self, p: QPainter, s: P.InputState):
        acc = self._accent()
        # create / options
        for x, angle, pressed in ((208.0, -16, s.create), (412.0, 16, s.options)):
            p.save()
            p.translate(x, 114)
            p.rotate(angle)
            p.setPen(QPen(QColor(30, 25, 55, 140), 1.0))
            p.setBrush(acc if pressed else QColor("#eef0f5"))
            p.drawRoundedRect(QRectF(-4, -10, 8, 20), 4, 4)
            p.restore()
        # hoparlör delikleri
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 60))
        for row, count in enumerate((7, 6, 5)):
            for i in range(count):
                p.drawEllipse(QPointF(310 + (i - (count - 1) / 2) * 7, 200 + row * 6), 1.4, 1.4)
        # PS
        c = QPointF(310, 236)
        g = QRadialGradient(QPointF(c.x() - 4, c.y() - 5), 18)
        if s.ps:
            g.setColorAt(0, acc.lighter(140))
            g.setColorAt(1, acc)
        else:
            g.setColorAt(0, QColor("#55505f"))
            g.setColorAt(1, QColor("#17141d"))
        p.setPen(QPen(QColor(255, 255, 255, 80), 1.2))
        p.setBrush(g)
        p.drawEllipse(c, 11, 11)
        self._text(p, QRectF(c.x() - 11, c.y() - 11, 22, 22), "PS", 9, True,
                   QColor(theme.ACCENT_TEXT) if s.ps else QColor(255, 255, 255, 220))
        # mikrofon tuşu + LED
        muted = s.mic_muted
        r = QRectF(298, 258, 24, 8)
        p.setPen(QPen(QColor(255, 255, 255, 60), 1.0))
        p.setBrush(QColor("#ff9d3d") if (muted or s.mic_btn) else QColor("#34303d"))
        p.drawRoundedRect(r, 4, 4)
        if muted:
            rg = QRadialGradient(r.center(), 18)
            rg.setColorAt(0, QColor(255, 157, 61, 120))
            rg.setColorAt(1, QColor(255, 157, 61, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(rg)
            p.drawEllipse(r.center(), 18, 18)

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

