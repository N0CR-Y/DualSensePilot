"""Fareyle döndürülebilen 3B kol görünümü (OpenGL; ek bağımlılık yok)."""
from __future__ import annotations

import logging
import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QImage, QMatrix4x4, QPainter, QPainterPath, QPolygonF, QSurfaceFormat, QVector3D
from PySide6.QtOpenGL import (QOpenGLBuffer, QOpenGLShader, QOpenGLShaderProgram, QOpenGLTexture,
                              QOpenGLVertexArrayObject)
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from PySide6.QtWidgets import QSizePolicy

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
void main() {
  vec3 base = color; float g = gloss;
  if (isBody > 0.5) {
    vec4 m = texture2D(mask, vec2((vo.x + 310.0) / 620.0, (255.0 - vo.y) / 520.0));
    base = mix(vec3(0.055, 0.052, 0.068), vec3(0.90, 0.91, 0.94), m.r);
    g = mix(0.22, 0.38, m.r);
    if (normalize(von).z > 0.35) base = mix(base, vec3(0.015), m.g);
  }
  vec3 n = normalize(vn);
  vec3 v = normalize(eye - vw);
  if (dot(n, v) < 0.0) n = -n;
  vec3 l1 = normalize(vec3(-0.45, 0.65, 0.75));
  vec3 l2 = normalize(vec3(0.75, -0.15, 0.45));
  vec3 l3 = normalize(vec3(0.15, 0.60, -0.75));
  float diff = 0.34 + 0.56 * max(dot(n, l1), 0.0) + 0.20 * max(dot(n, l2), 0.0) + 0.22 * max(dot(n, l3), 0.0);
  float spec = pow(max(dot(n, normalize(l1 + v)), 0.0), 48.0) + 0.5 * pow(max(dot(n, normalize(l3 + v)), 0.0), 24.0);
  float rim = pow(1.0 - max(dot(n, v), 0.0), 3.0);
  vec3 c = base * diff + vec3(spec * g) + vec3(rim * 0.16);
  float vv = 255.0 - vo.y;
  c += glow * exp(-pow((abs(vo.x) - 112.0) / 14.0, 2.0) - pow((vv - 142.0) / 38.0, 2.0))
       * step(0.0, vo.z) * 0.22;
  gl_FragColor = vec4(mix(c, color, emissive), 1.0);
}"""

WHITE = (0.93, 0.94, 0.96)
BLACK = (0.055, 0.052, 0.068)
DARK = (0.14, 0.13, 0.17)
RUBBER = (0.23, 0.22, 0.27)
INK = (0.38, 0.37, 0.46)

_DPAD = (0, -177.0, 175.0)
_FACE = (178.0, 176.0, 41.0)
_STICKS = ((-93.0, 243.0), (93.0, 243.0))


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
    groove = [(x * 1.055, 145 + (v - 145) * 1.075) for x, v in pad]
    add(M.puck(groove, 1.2, bevel=1.0, rings=12), BLACK)
    add(M.puck(pad, 7.0, bevel=3.0, rings=12), WHITE, "touchpad", gloss=0.2)
    for side in (-1, 1):
        add(M.ribbon([(side * x, v) for x, v in ((118, 101), (117, 125), (114, 150), (110, 170), (104, 185))],
                     5.0, 3.0), (0.0, 0.43, 1.0), "lightbar", emissive=1.0)

    # yön tuşları
    _, cx, cv = _DPAD
    arm = ((-15, -49), (15, -49), (18, -45), (18, -29), (0, -10), (-18, -29), (-18, -45))
    for key, turn in (("dpad_up", 0), ("dpad_right", 1), ("dpad_down", 2), ("dpad_left", 3)):
        def rot(x, v):
            for _i in range(turn):
                x, v = -v, x
            return cx + x, cv + v
        add(M.puck([rot(*p) for p in arm], 6.0, bevel=2.5), WHITE, key, gloss=0.6)
        add(M.puck([rot(*p) for p in ((0, -41), (6, -32), (-6, -32))], 6.5, bevel=0.3, sink=-5.5, rings=2),
            INK, key)

    # yüz tuşları ve simgeleri
    cx, cv, d = _FACE
    for key, x, v in (("triangle", cx, cv - d), ("circle", cx + d, cv),
                      ("cross", cx, cv + d), ("square", cx - d, cv)):
        add(M.puck(M.circle(x, v, 20), 7.0, bevel=3.0, dome=1.0), WHITE, key, gloss=0.8)
        if key == "triangle":
            strokes = [[(x, v - 10), (x + 9.5, v + 6.5), (x - 9.5, v + 6.5), (x, v - 10)]]
        elif key == "circle":
            strokes = [M.circle(x, v, 9, 20) + M.circle(x, v, 9, 20)[:1]]
        elif key == "cross":
            strokes = [[(x - 8, v - 8), (x + 8, v + 8)], [(x + 8, v - 8), (x - 8, v + 8)]]
        else:
            strokes = [[(x - 8, v - 8), (x + 8, v - 8), (x + 8, v + 8), (x - 8, v + 8), (x - 8, v - 8)]]
        for s in strokes:
            add(M.ribbon(s, 2.6, 8.9), INK, key + "_ink")

    # create / options
    for key, side in (("create", -1), ("options", 1)):
        x, v = side * 134, 118
        outline = [(x + side * 3.5 * (-1 if dv < 0 else 1) + dx, v + dv)
                   for dx, dv in ((-5, -9), (-3, -13), (3, -13), (5, -9), (5, 9), (3, 13), (-3, 13), (-5, 9))]
        add(M.puck(outline, 4.0), WHITE, key, gloss=0.6)

    # PS, mikrofon
    add(M.puck(M.circle(0, 249, 17), 5.0, dome=1.5), DARK, "ps", gloss=0.8)
    for stroke in ([(-8, 255), (-8, 243), (-2, 243), (-2, 249), (-8, 249)],
                   [(9, 244), (6, 243), (3, 244), (2.5, 246.5), (4, 248.5), (7, 249.5), (8.5, 251.5), (8, 254),
                    (5, 255), (2, 254)]):
        add(M.ribbon(stroke, 1.8, 7.0), WHITE, "ps_ink")
    add(M.puck([(-15, 279), (15, 279), (15, 288), (-15, 288)], 3.5), DARK, "mic", gloss=0.6)
    add(M.ribbon([(-7, 297), (7, 297)], 2.5, 1.0), DARK, "mic_led")

    # çubuklar: sabit yuva + hareketli gövde
    ring = M.lathe([(45, -6), (44, 2.5), (41, 4), (38, 1), (30, -4), (0, -4)])
    for side, key in enumerate(("lstick", "rstick")):
        add(ring, BLACK, key + "_well", gloss=0.5)
        add(M.lathe([(19, -8), (16, 4), (16, 15)]), DARK, key)
        add(M.lathe([(16, 14), (27, 15), (32.5, 18), (34, 23), (33, 27), (30, 29.5), (26, 29),
                     (24, 26.5), (15, 23.5), (0, 22.5)]), RUBBER, key + "_cap", gloss=0.22)
        add(M.lathe([(27.5, 29.8), (26.5, 31), (25, 29.2)]), INK, key, gloss=0.5)

    # omuz tuşları ve tetikler
    bumper = ((134, 96), (142, 86), (160, 82), (184, 83), (206, 89), (219, 99), (221, 108), (203, 101),
              (180, 95), (156, 94))
    trigger = ((-30, 92), (-42, 86), (-54, 87), (-63, 93), (-69, 104), (-72, 117), (-71, 130), (-66, 137),
               (-60, 134), (-57, 122), (-50, 112), (-32, 106))
    for side, b_key, t_key in ((-1, "l1", "l2"), (1, "r1", "r2")):
        add(M.prism([(side * x, S.V0 - v) for x, v in bumper], "z", -40, 14), DARK, b_key, gloss=0.6)
        lo, hi = sorted((side * 154, side * 208))
        add(M.prism([(z, S.V0 - v) for z, v in trigger], "x", lo, hi, 11.0), DARK, t_key, gloss=0.6)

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
        self.setToolTip("Sürükle: döndür · Tekerlek: yakınlaştır · Çift tık: önden görünüş")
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
        self.yaw, self.pitch, self.zoom = 0.0, 8.0, 1.0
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
        """Kırmızı = beyaz kapak, yeşil = siyah delik/baskı (ön yüz)."""
        k = 2
        img = QImage(620 * k, 520 * k, QImage.Format_RGB32)
        img.fill(QColor(0, 0, 0))
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(k, k)
        p.translate(310, 0)
        p.setPen(Qt.NoPen)
        for side in (-1, 1):
            path = QPainterPath()
            path.addPolygon(QPolygonF([QPointF(side * x, v) for x, v in S.PLATE]))
            p.setBrush(QColor(255, 0, 0))
            p.drawPath(path)
        p.setBrush(QColor(0, 255, 0))
        for row, count in enumerate((6, 5)):   # hoparlör
            for i in range(count):
                p.drawEllipse(QPointF((i - (count - 1) / 2) * 10, 209 + row * 9), 2.6, 2.6)
        p.drawRoundedRect(QRectF(-20, 323, 40, 4), 2, 2)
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
                    m.translate(0, 0, -3)
                else:
                    color, emissive = acc, 0.25
                    if key in ("l1", "r1"):
                        m.translate(0, -5, 0)
                    else:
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
        cx, cy, cz = 0.0, S.V0 - 249, S.surface_z(0, 249)
        for t in self.state.touch:
            if not t.active:
                continue
            x = -100 + t.x / P.TOUCHPAD_W * 200
            v = 101 + t.y / P.TOUCHPAD_H * 90
            m = QMatrix4x4()
            m.translate(x, S.V0 - v, S.surface_z(x, v) + 7.5)
            m.scale(0.6, 0.6, 0.25)
            m.translate(-cx, -cy, -cz)
            self._draw(dot, vp, spin, m, _rgb(QColor(theme.ACCENT)), 0.8)
