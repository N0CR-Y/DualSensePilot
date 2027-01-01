"""Kolun canlı durumunu hazır görselin üzerine çizer: basılan tuşlar parlar, çubuklar oynar.

Koordinatlar özgün görsele (1344x756) göredir; görsel ondan (170, 70) noktasından kırpılmıştır.
"""
from __future__ import annotations

import base64

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QFont, QFontMetricsF, QImage, QLinearGradient, QPainter, QPainterPath, QPen,
                           QPixmap, QPolygonF, QRadialGradient, QTransform)
from PySide6.QtWidgets import QSizePolicy, QWidget

from ..core import protocol as P
from ..i18n import tr
from . import theme
from .controller_art import JPEG

OX, OY = 170, 70                 # kırpma başlangıcı
AW, AH = 1004, 595               # görsel boyutu
CH = AH + 30                     # altta çubuk değerleri
AXIS = 672.0                     # kolun dikey simetri ekseni
FEATHER = 30                     # kenarların karta karışması
STAGE = "#181623"                # görselin zemin rengi; kart da bu renge boyanır

PRESS = QColor("#6fa8ff")
BAR_FROM, BAR_TO = QColor("#6f8dff"), QColor("#c98bff")
STICKS = ((552.0, 402.0, QColor("#b57bff")), (791.0, 402.0, QColor("#55d6f5")))
FACE = {"triangle": (904, 245), "circle": (957, 299), "cross": (904, 352), "square": (850, 299)}
# yön tuşları: merkez (440, 298) çevresinde döndürülen tek beşgen
DPAD = (("dpad_up", 0), ("dpad_right", 90), ("dpad_down", 180), ("dpad_left", 270))
TOUCH_RECT = QRectF(532, 180, 280, 136)


def _poly(*points) -> QPainterPath:
    path = QPainterPath()
    path.addPolygon(QPolygonF([QPointF(*pt) for pt in points]))
    path.closeSubpath()
    return path


def _mirror(path: QPainterPath) -> QPainterPath:
    return QTransform(-1, 0, 0, 1, 2 * AXIS, 0).map(path)


def _curve(start, *segs) -> QPainterPath:
    path = QPainterPath(QPointF(*start))
    for c1, c2, end in segs:
        path.cubicTo(QPointF(*c1), QPointF(*c2), QPointF(*end))
    return path


def _font(px: int, bold: bool = False) -> QFont:
    f = QFont("Segoe UI")
    f.setPixelSize(px)
    f.setBold(bold)
    return f


def _load_art() -> QPixmap:
    img = QImage.fromData(base64.b64decode(JPEG), "JPG").convertToFormat(QImage.Format_ARGB32_Premultiplied)
    p = QPainter(img)
    p.setCompositionMode(QPainter.CompositionMode_DestinationIn)
    w, h = img.width(), img.height()
    for rect, start, end in ((QRectF(0, 0, FEATHER, h), (0, 0), (FEATHER, 0)),
                             (QRectF(w - FEATHER, 0, FEATHER, h), (w, 0), (w - FEATHER, 0)),
                             (QRectF(0, 0, w, FEATHER), (0, 0), (0, FEATHER)),
                             (QRectF(0, h - FEATHER, w, FEATHER), (0, h), (0, h - FEATHER))):
        g = QLinearGradient(QPointF(*start), QPointF(*end))
        g.setColorAt(0, QColor(0, 0, 0, 0))
        g.setColorAt(1, QColor(0, 0, 0, 255))
        p.fillRect(rect, g)
    p.end()
    return QPixmap.fromImage(img)


class ControllerView(QWidget):
    """set_state(durum, ışık rengi) ile canlı güncellenir."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.state: P.InputState | None = None
        self.lightbar = QColor(0, 110, 255)
        self._art = _load_art()
        left = _curve((522, 188), ((524, 215), (534, 265), (542, 298)), ((545, 310), (548, 315), (553, 319)))
        self._lightbar_paths = (left, _mirror(left))
        trigger = _poly((395, 194), (398, 182), (420, 170), (446, 164), (486, 163), (492, 176), (445, 181))
        bumper = _curve((384, 199), ((420, 186), (455, 178), (492, 175)))
        self._triggers = (trigger, _mirror(trigger))
        self._bumpers = (bumper, _mirror(bumper))
        bar = _curve((393, 142), ((422, 129), (458, 124), (491, 126)))
        # iki çubuk da soldan sağa dolar
        self._bars = (bar, _curve((853, 126), ((886, 124), (922, 129), (951, 142))))
        self._dpad_key = _poly((-21, -58), (-16, -63), (16, -63), (21, -58), (21, -30), (0, -9), (-21, -30))
        self.setMinimumSize(520, 324)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_state(self, s: P.InputState | None, lightbar=None):
        self.state = s
        if lightbar is not None:
            self.lightbar = QColor(*lightbar)
        self.update()

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
        k = min(self.width() / AW, self.height() / CH)
        p.translate((self.width() - AW * k) / 2, (self.height() - CH * k) / 2)
        p.scale(k, k)
        s = self.state or P.InputState()
        p.setOpacity(1.0 if self.state is not None else 0.6)

        p.drawPixmap(0, 0, self._art)
        p.save()
        p.translate(-OX, -OY)
        self._draw_lightbar(p)
        self._draw_triggers(p, s)
        self._draw_buttons(p, s)
        self._draw_touch(p, s)
        for i, (ax, ay, pressed) in enumerate(((s.lx, s.ly, s.l3), (s.rx, s.ry, s.r3))):
            self._draw_stick(p, i, ax, ay, pressed)
        self._draw_mic(p, s)
        p.restore()

        p.setOpacity(1.0)
        text = (tr("Sol çubuk {lx}, {ly}      Sağ çubuk {rx}, {ry}").format(lx=s.lx, ly=s.ly, rx=s.rx, ry=s.ry)
                if self.state is not None else tr("Kol bağlı değil. PS tuşuna bas ya da USB ile tak."))
        p.setFont(_font(19))
        p.setPen(QColor(theme.MUTED))
        p.drawText(QRectF(0, AH, AW, 28), Qt.AlignCenter, text)
        p.end()

    # -- parçalar -------------------------------------------------------------
    def _draw_lightbar(self, p: QPainter):
        """Görseldeki mavi şeritlerin üstüne profilin ışık rengini bindirir."""
        lb = QColor(self.lightbar)
        off = lb.red() + lb.green() + lb.blue() < 12
        p.setBrush(Qt.NoBrush)
        for path in self._lightbar_paths:
            for width, alpha in ((16, 40), (9, 110), (5, 255)):
                c = QColor("#262833") if off else QColor(lb)
                c.setAlpha(alpha)
                p.setPen(QPen(c, width, Qt.SolidLine, Qt.RoundCap))
                p.drawPath(path)

    def _draw_triggers(self, p: QPainter, s: P.InputState):
        values = ((s.l2, s.l1, "L2"), (s.r2, s.r1, "R2"))
        for i, (value, bumper, label) in enumerate(values):
            frac = max(0.0, min(1.0, value / 255.0))
            if frac > 0:
                c = QColor(PRESS)
                c.setAlpha(60 + int(150 * frac))
                p.fillPath(self._triggers[i], c)
            if bumper:
                p.setBrush(Qt.NoBrush)
                for width, alpha in ((14, 70), (6, 255)):
                    c = QColor(PRESS)
                    c.setAlpha(alpha)
                    p.setPen(QPen(c, width, Qt.SolidLine, Qt.RoundCap))
                    p.drawPath(self._bumpers[i])

            bar = self._bars[i]
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(255, 255, 255, 38), 11, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(bar)
            if frac > 0:
                g = QLinearGradient(bar.pointAtPercent(0), bar.pointAtPercent(1))
                g.setColorAt(0, BAR_FROM)
                g.setColorAt(1, BAR_TO)
                part = QPainterPath(bar.pointAtPercent(0))
                for step in range(1, 25):
                    part.lineTo(bar.pointAtPercent(frac * step / 24))
                p.setPen(QPen(g, 9, Qt.SolidLine, Qt.RoundCap))
                p.drawPath(part)

            # "L2 71%": ad beyaz, değer mor
            value_text = f"{round(frac * 100)}%"
            p.setFont(_font(27, True))
            fm = QFontMetricsF(p.font())
            x = bar.boundingRect().center().x() - (fm.horizontalAdvance(label + "  " + value_text)) / 2
            p.setPen(QColor(theme.TEXT))
            p.drawText(QPointF(x, 110), label)
            p.setPen(BAR_TO)
            p.drawText(QPointF(x + fm.horizontalAdvance(label + "  "), 110), value_text)

    @staticmethod
    def _glow(p: QPainter, center: QPointF, radius: float):
        g = QRadialGradient(center, radius * 1.45)
        for stop, alpha in ((0.0, 120), (0.62, 150), (1.0, 0)):
            c = QColor(PRESS)
            c.setAlpha(alpha)
            g.setColorAt(stop, c)
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawEllipse(center, radius * 1.45, radius * 1.45)

    @staticmethod
    def _highlight(p: QPainter, path: QPainterPath):
        fill = QColor(PRESS)
        fill.setAlpha(130)
        p.setPen(QPen(PRESS, 3))
        p.setBrush(fill)
        p.drawPath(path)

    def _draw_buttons(self, p: QPainter, s: P.InputState):
        for name, (x, y) in FACE.items():
            if getattr(s, name):
                self._glow(p, QPointF(x, y), 25)
        for name, angle in DPAD:
            if getattr(s, name):
                self._highlight(p, QTransform().translate(440, 298).rotate(angle).map(self._dpad_key))
        for x, angle, pressed in ((498, -12, s.create), (846, 12, s.options)):
            if pressed:
                path = QPainterPath()
                path.addRoundedRect(QRectF(-9, -18, 18, 36), 9, 9)
                self._highlight(p, QTransform().translate(x, 219).rotate(angle).map(path))
        if s.ps:
            self._glow(p, QPointF(672, 396), 28)

    def _draw_touch(self, p: QPainter, s: P.InputState):
        pad = _poly((529, 181), (600, 173), (744, 173), (815, 181), (797, 300), (780, 319), (564, 319), (546, 300))
        if s.touch_btn:
            self._highlight(p, pad)
        p.setPen(Qt.NoPen)
        for tp in s.touch:
            if not tp.active:
                continue
            c = QPointF(TOUCH_RECT.left() + tp.x / P.TOUCHPAD_W * TOUCH_RECT.width(),
                        TOUCH_RECT.top() + tp.y / P.TOUCHPAD_H * TOUCH_RECT.height())
            self._glow(p, c, 18)

    def _draw_stick(self, p: QPainter, index: int, ax: int, ay: int, pressed: bool):
        cx, cy, ring = STICKS[index]
        dx, dy = (ax - 128) / 128.0 * 10, (ay - 128) / 128.0 * 10
        if abs(dx) > 0.6 or abs(dy) > 0.6:
            # başlığı görselden kesip kaydırarak çizer
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#14151b"))
            p.drawEllipse(QPointF(cx, cy), 37, 37)
            p.save()
            clip = QPainterPath()
            clip.addEllipse(QPointF(cx + dx, cy + dy), 35, 35)
            p.setClipPath(clip)
            p.drawPixmap(QRectF(cx - 35 + dx, cy - 35 + dy, 70, 70), self._art,
                         QRectF(cx - OX - 35, cy - OY - 35, 70, 70))
            p.restore()
        if pressed:
            p.setBrush(Qt.NoBrush)
            for width, alpha in ((16, 80), (6, 255)):
                c = QColor(ring).lighter(140)
                c.setAlpha(alpha)
                p.setPen(QPen(c, width))
                p.drawEllipse(QPointF(cx, cy), 46, 46)

    def _draw_mic(self, p: QPainter, s: P.InputState):
        """Görselde ışık yanık çizilmiş; sessiz değilken söndürülür."""
        if s.mic_muted or s.mic_btn:
            return
        p.setPen(Qt.NoPen)
        for grow, alpha in ((6, 90), (3, 170), (1, 255)):
            p.setBrush(QColor(27, 28, 36, alpha))
            r = QRectF(654, 437, 36, 9).adjusted(-grow, -grow, grow, grow)
            p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
