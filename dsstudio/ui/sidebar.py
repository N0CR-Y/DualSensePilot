"""Sol menü: uygulama adı, kol durumu, profil seçici ve dikey sayfa listesi."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QButtonGroup, QComboBox, QFrame, QLabel, QToolButton, QVBoxLayout, QWidget

from ..i18n import tr
from .. import APP_NAME, __version__
from . import theme
from .widgets import StatusStrip, make_app_icon

WIDTH = 256


def _glyph(kind: str, p: QPainter):
    """24x24 alana çizgi simge çizer."""
    if kind == "status":          # kol
        path = QPainterPath(QPointF(7, 7))
        path.lineTo(17, 7)
        path.cubicTo(22, 7, 23, 18, 20, 18)
        path.cubicTo(18, 18, 17, 15, 15, 15)
        path.lineTo(9, 15)
        path.cubicTo(7, 15, 6, 18, 4, 18)
        path.cubicTo(1, 18, 2, 7, 7, 7)
        p.drawPath(path)
        p.drawLine(QPointF(7, 10), QPointF(7, 12))
        p.drawPoint(QPointF(17, 11))
    elif kind == "light":         # ampul
        p.drawEllipse(QPointF(12, 10), 6, 6)
        p.drawLine(QPointF(10, 18), QPointF(14, 18))
        p.drawLine(QPointF(10.5, 21), QPointF(13.5, 21))
    elif kind == "trigger":       # dalga
        path = QPainterPath(QPointF(2, 13))
        for x, y in ((6, 13), (9, 5), (14, 20), (17, 10), (19, 13), (22, 13)):
            path.lineTo(x, y)
        p.drawPath(path)
    elif kind == "rumble":
        p.drawRoundedRect(QRectF(8, 5, 8, 14), 3, 3)
        for x in (4.0, 20.0):
            p.drawLine(QPointF(x, 9), QPointF(x, 15))
    elif kind == "sticks":        # analog çubuk
        p.drawEllipse(QPointF(12, 12), 9, 9)
        p.drawEllipse(QPointF(14, 10), 3.5, 3.5)
    elif kind == "profiles":      # kartlar
        p.drawRoundedRect(QRectF(3, 8, 14, 12), 3, 3)
        p.drawPolyline([QPointF(7, 4), QPointF(21, 4), QPointF(21, 16)])
    else:                         # ayar: kaydırıcılar
        for y, x in ((6.0, 15.0), (12.0, 8.0), (18.0, 13.0)):
            p.drawLine(QPointF(3, y), QPointF(x - 3, y))
            p.drawLine(QPointF(x + 3, y), QPointF(21, y))
            p.drawEllipse(QPointF(x, y), 2.4, 2.4)


def nav_icon(kind: str) -> QIcon:
    icon = QIcon()
    for state, color in ((QIcon.Off, theme.MUTED), (QIcon.On, theme.ACCENT_HI)):
        pm = QPixmap(48, 48)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(2, 2)
        p.setPen(QPen(QColor(color), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        _glyph(kind, p)
        p.end()
        icon.addPixmap(pm, QIcon.Normal, state)
    return icon


class Sidebar(QWidget):
    page_selected = Signal(int)
    profile_picked = Signal(str)

    def __init__(self, items: list[tuple[str, str]], parent=None):
        """items: (etiket, simge türü) listesi. Son öğe en alta yerleştirilir."""
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFixedWidth(WIDTH)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 16, 12, 14)
        lay.setSpacing(4)

        title = QLabel()
        title.setObjectName("brand")
        title.setText(APP_NAME)
        ver = QLabel(f"v{__version__}")
        ver.setObjectName("muted")
        head = QWidget()
        from PySide6.QtWidgets import QHBoxLayout
        hl = QHBoxLayout(head)
        hl.setContentsMargins(4, 0, 4, 8)
        logo = QLabel()
        logo.setPixmap(make_app_icon().pixmap(26, 26))
        hl.addWidget(logo)
        hl.addWidget(title)
        hl.addWidget(ver, 0, Qt.AlignBottom)
        hl.addStretch(1)
        lay.addWidget(head)

        device = QFrame()
        device.setObjectName("sideCard")
        dl = QVBoxLayout(device)
        dl.setContentsMargins(0, 8, 0, 8)
        self.status_strip = StatusStrip()
        self.status_strip.setFixedSize(WIDTH - 36, 50)
        dl.addWidget(self.status_strip, 0, Qt.AlignHCenter)
        lay.addWidget(device)

        prof = QFrame()
        prof.setObjectName("sideCard")
        pl = QVBoxLayout(prof)
        pl.setContentsMargins(10, 8, 10, 10)
        pl.setSpacing(4)
        cap = QLabel(tr("Etkin profil"))
        cap.setObjectName("muted")
        pl.addWidget(cap)
        self.cb_profile = QComboBox()
        self.cb_profile.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.cb_profile.setMinimumContentsLength(16)
        self.cb_profile.textActivated.connect(self.profile_picked.emit)
        pl.addWidget(self.cb_profile)
        lay.addWidget(prof)
        lay.addSpacing(10)

        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        for i, (label, kind) in enumerate(items):
            if i == len(items) - 1:
                lay.addStretch(1)
            b = QToolButton()
            b.setObjectName("nav")
            b.setText("  " + label)
            b.setIcon(nav_icon(kind))
            b.setIconSize(QSize(22, 22))
            b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedSize(WIDTH - 24, 42)
            b.clicked.connect(lambda _=False, idx=i: self.page_selected.emit(idx))
            self.group.addButton(b, i)
            lay.addWidget(b)
        self.group.button(0).setChecked(True)

        self.lbl_hint = QLabel(tr("DualSense bekleniyor"))
        self.lbl_hint.setObjectName("muted")
        self.lbl_hint.setWordWrap(True)
        self.lbl_hint.setContentsMargins(6, 8, 6, 0)
        lay.addWidget(self.lbl_hint)

    def set_profiles(self, names, active: str):
        self.cb_profile.blockSignals(True)
        self.cb_profile.clear()
        self.cb_profile.addItems(list(names))
        self.cb_profile.setCurrentText(active)
        self.cb_profile.blockSignals(False)
