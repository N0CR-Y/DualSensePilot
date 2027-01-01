"""Fareyle döndürülebilen 3B kol görünümü (OpenGL; ek bağımlılık yok)."""
from __future__ import annotations

import logging
import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (QColor, QImage, QMatrix4x4, QPainter, QPainterPath, QPen, QPolygonF,
                           QSurfaceFormat, QVector3D)
from PySide6.QtOpenGL import (QOpenGLBuffer, QOpenGLShader, QOpenGLShaderProgram, QOpenGLTexture,
                              QOpenGLVertexArrayObject)
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from PySide6.QtWidgets import QSizePolicy

from ...i18n import tr
from ...core import protocol as P
from .. import theme
from . import mesh as M
from . import shape as S

log = logging.getLogger(__name__)

_FLOAT, _TRIANGLES, _DEPTH_TEST = 0x1406, 0x0004, 0x0B71
_COLOR_BIT, _DEPTH_BIT, _MULTISAMPLE = 0x4000, 0x0100, 0x809D

_VS = """#version 120
attribute vec3 pos; attribute vec3 nrm;
uniform mat4 mvp; uniform mat4 model;
varying vec3 vn; varying vec3 vw; varying vec3 vo; varying vec3 von;
void main() {
  vo = pos; von = nrm;
  vw = (model * vec4(pos, 1.0)).xyz;
  vn = mat3(model[0].xyz, model[1].xyz, model[2].xyz) * nrm;
  gl_Position = mvp * vec4(pos, 1.0);
}"""

_FS = """#version 120
varying vec3 vn; varying vec3 vw; varying vec3 vo; varying vec3 von;
uniform vec3 color; uniform float emissive; uniform float gloss;
uniform float isBody; uniform sampler2D mask; uniform vec3 eye; uniform vec3 glow;
vec3 lin(vec3 c) { return pow(c, vec3(2.2)); }
float wrap(vec3 n, vec3 l) { return max((dot(n, l) + 0.3) / 1.3, 0.0); }
void main() {
  vec3 base = color; float g = gloss; float ao = 1.0;
  if (isBody > 0.5) {
    vec4 m = texture2D(mask, vec2((vo.x + 310.0) / 620.0, (255.0 - vo.y) / 520.0));
    base = mix(vec3(0.115, 0.122, 0.145), vec3(0.905, 0.908, 0.918), m.r);
    g = mix(0.30, 0.38, m.r);
    float front = smoothstep(0.15, 0.55, normalize(von).z);
    base = mix(base, vec3(0.02), m.g * front);
    ao = 1.0 - 0.50 * m.b * front;
  }
  vec3 n = normalize(vn);
  vec3 v = normalize(eye - vw);
  if (dot(n, v) < 0.0) n = -n;
  vec3 l1 = normalize(vec3(-0.30, 0.65, 0.70));
  vec3 l2 = normalize(vec3(0.70, 0.05, 0.70));
  vec3 l3 = normalize(vec3(0.20, 0.55, -0.80));
  float amb = mix(0.24, 0.54, n.y * 0.5 + 0.5);
  float diff = amb + 0.53 * wrap(n, l1) + 0.18 * wrap(n, l2) + 0.18 * max(dot(n, l3), 0.0);
  vec3 r = reflect(-v, n);
  float spec = 0.55 * pow(max(dot(r, l1), 0.0), 14.0) + 0.35 * pow(max(dot(r, l2), 0.0), 40.0);
  float fres = pow(1.0 - max(dot(n, v), 0.0), 5.0);
  vec3 c = lin(base) * diff * ao + vec3(spec * g * g * 0.55 + fres * g * 0.22) * ao;
  float vv = 255.0 - vo.y;
  c += lin(glow) * exp(-pow((abs(vo.x) - 103.0) / 9.0, 2.0) - pow((vv - 165.0) / 40.0, 2.0))
       * step(0.0, vo.z) * 0.35;
  c = pow(clamp(c, 0.0, 1.0), vec3(1.0 / 2.2));
  gl_FragColor = vec4(mix(c, color, emissive), 1.0);
}"""

WHITE = (0.905, 0.908, 0.918)
BLACK = (0.095, 0.10, 0.12)
DARK = (0.115, 0.12, 0.14)
RUBBER = (0.175, 0.18, 0.205)
INK = (0.52, 0.54, 0.58)

_DPAD = S.DPAD
_STICKS = S.STICKS
_DPAD_ARM = ((-15, -59), (15, -59), (21, -53), (21, -32), (0, -11), (-21, -32), (-21, -53))


def _pts(pairs):
    return [S.px(x, py) for x, py in pairs]


def _rgb(c: QColor):
    return c.redF(), c.greenF(), c.blueF()


class _Part:
    def __init__(self, data, color, key=None, gloss=0.35, emissive=0.0):
        self.data, self.color, self.key = data, color, key
        self.gloss, self.emissive = gloss, emissive
        self.count = len(data) // 6
        self.vbo = self.vao = None


def _build_parts() -> list[_Part]:
    parts = [_Part(M.body(), WHITE, "body")]
    add = lambda data, color, key=None, **kw: parts.append(_Part(data, color, key, **kw))

    # dokunmatik yüzey, yuvası ve iki yanındaki ışık çubuğu
    pad = S.TOUCHPAD
    mid = S.px(0, 96)[1]
    groove = [(x * 1.04, mid + (v - mid) * 1.045) for x, v in pad]
    add(M.puck(groove, 0.8, bevel=0.8, rings=14), BLACK, gloss=0.3)
    add(M.puck(pad, 6.0, bevel=3.5, rings=14), WHITE, "touchpad", gloss=0.4)
    for side in (-1, 1):
        add(M.ribbon(_pts([(side * x, py) for x, py in
                           ((148.5, 58), (145.5, 88), (141, 115), (136.5, 140), (132, 161))]),
                     3.4, 2.6), (0.0, 0.43, 1.0), "lightbar", emissive=1.0)
    add(M.ribbon(_pts([(-7, 186), (7, 186)]), 2.2, 1.0), (0.93, 0.95, 1.0), emissive=0.9)

    # yön tuşları
    cx, cv = _DPAD
    k = S.SCALE_PX
    for key, turn in (("dpad_up", 0), ("dpad_right", 1), ("dpad_down", 2), ("dpad_left", 3)):
        def rot(x, v):
            for _i in range(turn):
                x, v = -v, x
            return cx + x * k, cv + v * k
        add(M.puck([rot(*p) for p in _DPAD_ARM], 5.5, bevel=2.5, rings=7), WHITE, key, gloss=0.75)
        add(M.puck([rot(*p) for p in ((0, -50), (7, -41), (-7, -41))], 6.0, bevel=0.3, sink=-5.0, rings=2),
            INK, key, gloss=0.4)

    # yüz tuşları ve simgeleri
    (cx, cv), d = S.FACE, S.FACE_GAP
    for key, x, v in (("triangle", cx, cv - d), ("circle", cx + d, cv),
                      ("cross", cx, cv + d), ("square", cx - d, cv)):
        add(M.puck(M.circle(x, v, 20.5, 48), 6.5, bevel=3.0, dome=1.5, rings=8), WHITE, key, gloss=0.85)
        if key == "triangle":
            strokes = [[(x, v - 11), (x + 10, v + 6.5), (x - 10, v + 6.5), (x, v - 11)]]
        elif key == "circle":
            strokes = [M.circle(x, v, 9.5, 36) + M.circle(x, v, 9.5, 36)[:1]]
        elif key == "cross":
            strokes = [[(x - 8, v - 8), (x + 8, v + 8)], [(x + 8, v - 8), (x - 8, v + 8)]]
        else:
            strokes = [[(x - 8, v - 8), (x + 8, v - 8), (x + 8, v + 8), (x - 8, v + 8), (x - 8, v - 8)]]
        for s in strokes:
            add(M.ribbon(s, 1.9, 8.5), INK, key + "_ink")

    # create / options ve üstlerindeki küçük baskılar
    x0, v0 = S.CREATE
    for key, side in (("create", -1), ("options", 1)):
        x, v = side * x0, v0
        outline = [(x + dx + side * dv * -0.13, v + dv) for dx, dv in
                   ((-6, -8), (-4.5, -11.5), (0, -13), (4.5, -11.5), (6, -8), (6, 8), (4.5, 11.5), (0, 13),
                    (-4.5, 11.5), (-6, 8))]
        add(M.puck(outline, 3.5), WHITE, key, gloss=0.75)
    for dx, dv in ((-6, -4), (0, -6), (6, -4)):      # create simgesi
        add(M.ribbon([(-x0 + dx * 0.6, v0 - 18), (-x0 + dx, v0 - 23 + dv * 0.3)], 1.4, 1.0), INK)
    for dv in (-24, -20, -16):                       # options simgesi
        add(M.ribbon([(x0 - 5, v0 + dv), (x0 + 5, v0 + dv)], 1.4, 1.0), INK)

    # PS logosu ve mikrofon tuşu
    x, v = S.PS
    add(M.puck(M.circle(x, v + 1, 16, 40), 1.0, bevel=0.8), BLACK, "ps", gloss=0.5)
    logo = ([(-2, 12), (-2, -15), (6, -12), (9, -7), (8, -1), (4, -2), (4, -8)],
            [(-5, 2), (-16, 7), (-14, 11), (-5, 13)],
            [(6, 4), (13, 2), (17, 5), (13, 8), (5, 11)])
    for stroke in logo:
        add(M.ribbon([(x + a, v + b) for a, b in stroke], 2.6, 2.0), (0.36, 0.38, 0.43), "ps_ink")
    x, v = S.MIC
    add(M.puck([(x - 12, v - 2), (x - 10, v - 4), (x + 10, v - 4), (x + 12, v - 2), (x + 12, v + 2),
                (x + 10, v + 4), (x - 10, v + 4), (x - 12, v + 2)], 2.5, bevel=1.5),
        (0.30, 0.31, 0.35), "mic", gloss=0.7)
    add(M.ribbon([(x - 2, v + 13), (x + 2, v + 13)], 3.5, 1.0), (0.30, 0.31, 0.35), "mic_led")

    # çubuklar: sabit yuva + hareketli gövde
    ring = M.lathe([(44, -6), (43, 1.5), (41, 3), (38.5, 1.5), (34, -4), (0, -4)], 72)
    for side, key in enumerate(("lstick", "rstick")):
        add(ring, BLACK, key + "_well", gloss=0.75)
        add(M.lathe([(19, -8), (16, 4), (16, 15)]), DARK, key, gloss=0.6)
        add(M.lathe([(16, 14), (26, 15), (31.5, 17.5), (33.5, 22), (33, 26), (31, 28.5), (27.5, 29),
                     (25.5, 27.5), (22, 24.5), (12, 23), (0, 22.5)], 72), RUBBER, key + "_cap", gloss=0.35)
        add(M.lathe([(30.5, 28.6), (29, 30.2), (27.5, 29)], 72), (0.30, 0.31, 0.35), key, gloss=0.7)

    # omuz tuşları ve tetikler
    bumper = _pts(((174, 50), (177, 17), (192, 5), (238, 4), (264, 11), (276, 24), (279, 52), (240, 40),
                   (205, 34)))
    trigger = ((-30, 92), (-42, 86), (-54, 87), (-63, 93), (-69, 104), (-72, 117), (-71, 130), (-66, 137),
               (-60, 134), (-57, 122), (-50, 112), (-32, 106))
    for side, b_key, t_key in ((-1, "l1", "l2"), (1, "r1", "r2")):
        add(M.prism([(side * x, S.V0 - v) for x, v in bumper], "z", -36, 14, 12.0), DARK, b_key, gloss=0.8)
        lo, hi = sorted((side * 147, side * 201))
        add(M.prism([(z, S.V0 - v) for z, v in trigger], "x", lo, hi, 18.0), DARK, t_key, gloss=0.8)

    # üstte USB-C, altta kulaklık girişi
    add(M.prism([(-17, 164.5), (17, 164.5), (17, 158), (-17, 158)], "z", -7, 7, 2.0), INK, "usb")
    add(M.prism([(x, S.V0 - v) for x, v in M.circle(0, 320, 7, 20)], "z", -8, 8, 2.0), BLACK, "jack")
    return parts


class Pad3DView(QOpenGLWidget):
    """ControllerView ile aynı arayüz: set_state(durum, ışık rengi)."""

    failed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        fmt = QSurfaceFormat()
        fmt.setDepthBufferSize(24)
        fmt.setSamples(8)
        self.setFormat(fmt)
        self.setMinimumSize(520, 380)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setCursor(Qt.OpenHandCursor)
        self.setToolTip(tr("Sürükle: döndür · Tekerlek: yakınlaştır · Çift tık: önden görünüş"))
        self.state: P.InputState | None = None
        self.lightbar = QColor(0, 110, 255)
        self.background = QColor("#2a2233")
        self._drag: QPointF | None = None
        self._seen = None
        self._parts: list[_Part] = []
        self._ok = False
        self.reset_view()

    # -- dış arayüz ------------------------------------------------------
    def reset_view(self):
        self.yaw, self.pitch, self.zoom = 0.0, 6.0, 1.0
        self.update()

    def set_view(self, yaw: float, pitch: float):
        self.yaw, self.pitch = yaw, pitch
        self.update()

    def set_state(self, s: P.InputState | None, lightbar=None):
        if lightbar is not None:
            self.lightbar = QColor(*lightbar)
        self.state = s
        sig = None
        if s is not None:
            sig = (s.lx >> 1, s.ly >> 1, s.rx >> 1, s.ry >> 1, s.l2 >> 1, s.r2 >> 1, s.cross, s.circle, s.square,
                   s.triangle, s.dpad_up, s.dpad_down, s.dpad_left, s.dpad_right, s.l1, s.r1, s.l3, s.r3,
                   s.create, s.options, s.ps, s.touch_btn, s.mic_btn, s.mic_muted,
                   tuple((t.active, t.x >> 3, t.y >> 3) for t in s.touch))
        sig = (sig, self.lightbar.rgb())
        if sig != self._seen:
            self._seen = sig
            self.update()

    # -- fare ------------------------------------------------------------
    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton:
            self._drag = ev.position()
            self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self, ev):
        if self._drag is None:
            return
        d = ev.position() - self._drag
        self._drag = ev.position()
        self.yaw = (self.yaw + d.x() * 0.5) % 360
        self.pitch = (self.pitch + d.y() * 0.5) % 360
        self.update()

    def mouseReleaseEvent(self, ev):
        self._drag = None
        self.setCursor(Qt.OpenHandCursor)

    def mouseDoubleClickEvent(self, ev):
        self.reset_view()

    def wheelEvent(self, ev):
        self.zoom = max(0.6, min(1.8, self.zoom * (1.1 if ev.angleDelta().y() > 0 else 1 / 1.1)))
        self.update()
        ev.accept()

    # -- OpenGL ----------------------------------------------------------
    def initializeGL(self):
        try:
            self._init_gl()
            self._ok = True
        except Exception:  # noqa: BLE001
            log.exception("3B görünüm açılamadı")
            QTimer.singleShot(0, self.failed.emit)

    def _init_gl(self):
        self._f = self.context().functions()
        prog = QOpenGLShaderProgram(self)
        if not (prog.addShaderFromSourceCode(QOpenGLShader.Vertex, _VS)
                and prog.addShaderFromSourceCode(QOpenGLShader.Fragment, _FS) and prog.link()):
            raise RuntimeError(prog.log())
        self._prog = prog
        self._loc = {n: prog.uniformLocation(n)
                     for n in ("mvp", "model", "color", "emissive", "gloss", "isBody", "mask", "eye", "glow")}
        self._parts = _build_parts()
        for part in self._parts:
            part.vao = QOpenGLVertexArrayObject(self)
            part.vao.create()
            part.vao.bind()
            part.vbo = QOpenGLBuffer(QOpenGLBuffer.VertexBuffer)
            part.vbo.create()
            part.vbo.bind()
            raw = part.data.tobytes()
            part.vbo.allocate(raw, len(raw))
            prog.bind()
            for name, offset in (("pos", 0), ("nrm", 12)):
                prog.enableAttributeArray(name)
                prog.setAttributeBuffer(name, _FLOAT, offset, 3, 24)
            part.vao.release()
            part.vbo.release()
            part.data = None
        self._mask = QOpenGLTexture(self._mask_image())
        self._mask.setWrapMode(QOpenGLTexture.ClampToEdge)
        self._mask.setMinMagFilters(QOpenGLTexture.LinearMipMapLinear, QOpenGLTexture.Linear)

    @staticmethod
    def _mask_image() -> QImage:
        """Kırmızı = beyaz kapak, yeşil = siyah delik, mavi = temas gölgesi (ön yüz)."""
        k = 2

        def layer():
            img = QImage(620 * k, 520 * k, QImage.Format_RGB32)
            img.fill(QColor(0, 0, 0))
            p = QPainter(img)
            p.setRenderHint(QPainter.Antialiasing)
            p.scale(k, k)
            p.translate(310, 0)
            p.setPen(Qt.NoPen)
            return img, p

        def poly(points):
            path = QPainterPath()
            path.addPolygon(QPolygonF([QPointF(x, v) for x, v in points]))
            path.closeSubpath()
            return path

        plates = [poly([(side * x, v) for x, v in S.PLATE]) for side in (-1, 1)]
        img, p = layer()
        p.setBrush(QColor(255, 0, 0))
        for path in plates:
            p.drawPath(path)
        p.setCompositionMode(QPainter.CompositionMode_Plus)
        p.setBrush(QColor(0, 255, 0))
        sx, sv = S.SPEAKER
        for row, count in enumerate((6, 5)):   # hoparlör
            for i in range(count):
                p.drawEllipse(QPointF(sx + (i - (count - 1) / 2) * 8, sv + row * 8), 2.1, 2.1)

        # yumuşak temas gölgeleri: ayak izlerini çiz, küçültüp büyüterek bulanıklaştır
        shade, q = layer()
        q.setBrush(QColor(0, 0, 255))
        drop = 3.0
        for side in (-1, 1):
            x, v = S.STICKS[0 if side < 0 else 1]
            q.drawEllipse(QPointF(x, v + drop), 49, 49)
            q.drawEllipse(QPointF(side * S.CREATE[0], S.CREATE[1] + drop), 9, 16)
        (fx, fv), d = S.FACE, S.FACE_GAP
        for dx, dv in ((0, -d), (d, 0), (0, d), (-d, 0)):
            q.drawEllipse(QPointF(fx + dx, fv + dv + drop), 23, 23)
        dx0, dv0 = S.DPAD
        for turn in range(4):
            arm = []
            for x, v in _DPAD_ARM:
                for _i in range(turn):
                    x, v = -v, x
                arm.append((dx0 + x * S.SCALE_PX * 1.14, dv0 + v * S.SCALE_PX * 1.14 + drop))
            q.drawPath(poly(arm))
        q.end()
        w, h = shade.width(), shade.height()
        blurred = shade.scaled(w // 14, h // 14, Qt.IgnoreAspectRatio, Qt.SmoothTransformation).scaled(
            w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        p.resetTransform()
        p.drawImage(0, 0, blurred)

        # kapak dikişi
        p.scale(k, k)
        p.translate(310, 0)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(0, 0, 120), 2.2))
        for path in plates:
            p.drawPath(path)
        # tuş yuvalarının ince çizgisi
        p.setPen(QPen(QColor(0, 0, 85), 1.6))
        for dx, dv in ((0, -d), (d, 0), (0, d), (-d, 0)):
            p.drawEllipse(QPointF(fx + dx, fv + dv), 22.2, 22.2)
        for turn in range(4):
            arm = []
            for x, v in _DPAD_ARM:
                for _i in range(turn):
                    x, v = -v, x
                arm.append((dx0 + x * S.SCALE_PX * 1.09, dv0 + v * S.SCALE_PX * 1.09))
            p.drawPath(poly(arm))
        p.end()
        return img

    def _placement(self, part: _Part):
        """Parçanın o anki (konum matrisi, renk, ışıma) değeri."""
        s = self.state or P.InputState()
        m = QMatrix4x4()
        color, emissive = part.color, part.emissive
        key = part.key or ""
        acc = _rgb(QColor(theme.ACCENT))
        if key == "lightbar":
            lb = self.lightbar
            color = _rgb(lb) if lb.red() + lb.green() + lb.blue() > 12 else (0.2, 0.2, 0.24)
        elif key in ("l2", "r2"):
            value = getattr(s, key) / 255.0
            pivot = QVector3D(0, S.V0 - 90, -30)
            m.translate(pivot)
            m.rotate(-17 * value, 1, 0, 0)
            m.translate(-pivot)
            color = tuple(a + (b - a) * value for a, b in zip(color, acc))
        elif key.startswith(("lstick", "rstick")):
            left = key.startswith("l")
            x, v = _STICKS[0 if left else 1]
            ax, ay, down = (s.lx, s.ly, s.l3) if left else (s.rx, s.ry, s.r3)
            base = S.surface_z(x, v)
            if key.endswith("_well"):
                m.translate(x, S.V0 - v, base)
            else:
                m.translate(x, S.V0 - v, base - 14)
                m.rotate((ay - 128) / 128.0 * 19, 1, 0, 0)
                m.rotate((ax - 128) / 128.0 * 19, 0, 1, 0)
                m.translate(0, 0, 14 - (3 if down else 0))
                if down and key.endswith("_cap"):
                    color = acc
        else:
            name = key.removesuffix("_ink")
            attr = {"touchpad": "touch_btn", "mic": "mic_btn", "mic_led": "mic_muted"}.get(name, name)
            if name and getattr(s, attr, False):
                if key == "mic_led":
                    color, emissive = (1.0, 0.6, 0.22), 1.0
                elif key.endswith("_ink"):
                    color, emissive = (1.0, 1.0, 1.0), 0.8
                    if key != "ps_ink":
                        m.translate(0, 0, -3)
                else:
                    color, emissive = acc, 0.25
                    if key in ("l1", "r1"):
                        m.translate(0, -5, 0)
                    elif key != "ps":          # PS düz yüzeyde: içeri kayarsa kaybolur
                        m.translate(0, 0, -3 if key != "touchpad" else -2)
        return m, color, emissive

    def paintGL(self):
        if not self._ok:
            return
        f, prog = self._f, self._prog
        bg = self.background
        f.glClearColor(bg.redF(), bg.greenF(), bg.blueF(), 1.0)
        f.glClear(_COLOR_BIT | _DEPTH_BIT)
        f.glEnable(_DEPTH_TEST)
        f.glEnable(_MULTISAMPLE)

        aspect = self.width() / max(1, self.height())
        fov = 24.0
        half = math.tan(math.radians(fov / 2))
        dist = max(265.0 / half, 340.0 / (half * aspect)) / self.zoom
        proj = QMatrix4x4()
        proj.perspective(fov, aspect, 10.0, 6000.0)
        view = QMatrix4x4()
        view.translate(0, 0, -dist)
        spin = QMatrix4x4()
        spin.rotate(self.pitch, 1, 0, 0)
        spin.rotate(self.yaw, 0, 1, 0)
        spin.translate(0, 30, 8)      # dönme merkezi: kolun ortası

        prog.bind()
        self._mask.bind(0)
        prog.setUniformValue1i(self._loc["mask"], 0)
        prog.setUniformValue(self._loc["eye"], QVector3D(0, 0, dist))
        lit = self.lightbar
        prog.setUniformValue(self._loc["glow"], QVector3D(*_rgb(lit)))
        for part in self._parts:
            self._draw(part, proj * view, spin, *self._placement(part))
        self._draw_touches(proj * view, spin)
        prog.release()

    def _draw(self, part, vp, spin, local, color, emissive):
        prog, loc = self._prog, self._loc
        model = spin * local
        prog.setUniformValue(loc["mvp"], vp * model)
        prog.setUniformValue(loc["model"], model)
        prog.setUniformValue(loc["color"], QVector3D(*color))
        prog.setUniformValue1f(loc["emissive"], float(emissive))
        prog.setUniformValue1f(loc["gloss"], float(part.gloss))
        prog.setUniformValue1f(loc["isBody"], 1.0 if part.key == "body" else 0.0)
        part.vao.bind()
        self._f.glDrawArrays(_TRIANGLES, 0, part.count)
        part.vao.release()

    def _draw_touches(self, vp, spin):
        """Parmakların dokunmatik yüzeydeki yeri: yüzeydeki tuş parçasını küçültüp kullanır."""
        if self.state is None:
            return
        dot = next(p for p in self._parts if p.key == "ps")
        px, pv = S.PS
        cx, cy, cz = px, S.V0 - pv - 1, S.surface_z(px, pv)
        for t in self.state.touch:
            if not t.active:
                continue
            x = -95 + t.x / P.TOUCHPAD_W * 190
            v = 100 + t.y / P.TOUCHPAD_H * 100
            m = QMatrix4x4()
            m.translate(x, S.V0 - v, S.surface_z(x, v) + 7.5)
            m.scale(0.6, 0.6, 0.25)
            m.translate(-cx, -cy, -cz)
            self._draw(dot, vp, spin, m, _rgb(QColor(theme.ACCENT)), 0.8)
