"""Kolun parçaları için küçük ağ (mesh) üreticileri. Çıktı: array('f') içinde
köşe başına x, y, z, nx, ny, nz (GL_TRIANGLES)."""
from __future__ import annotations

import base64
import math
import struct
import zlib
from array import array

from . import shape as S


def body() -> array:
    """Önceden üretilmiş gövde ağını açar."""
    from .body_data import DATA, SCALE
    blob = zlib.decompress(base64.b85decode(DATA))
    nv, nf = struct.unpack_from("<II", blob)
    pos = array("h", blob[8:8 + nv * 6])
    nrm = array("b", blob[8 + nv * 6:8 + nv * 9])
    idx = array("H" if nv < 65536 else "I", blob[8 + nv * 9:])
    verts = [array("f", (pos[i] / SCALE, pos[i + 1] / SCALE, pos[i + 2] / SCALE,
                         nrm[i] / 127, nrm[i + 1] / 127, nrm[i + 2] / 127)) for i in range(0, nv * 3, 3)]
    out = array("f")
    for i in idx:
        out += verts[i]
    return out


def _sub(a, b):
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def loops(rows, outward) -> array:
    """Aynı uzunluktaki kapalı halkaları yumuşak bir yüzeyle birleştirir.
    outward(p) o noktada dışarıyı gösteren kaba yöndür (normal yönünü seçer)."""
    n = len(rows[0])
    acc = [[[0.0, 0.0, 0.0] for _ in range(n)] for _ in rows]
    tris = []
    for r in range(len(rows) - 1):
        for i in range(n):
            j = (i + 1) % n
            for tri in (((r, i), (r + 1, i), (r + 1, j)), ((r, i), (r + 1, j), (r, j))):
                a, b, c = (rows[y][x] for y, x in tri)
                u, v = _sub(b, a), _sub(c, a)
                fn = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
                ref = outward(a)
                if fn[0] * ref[0] + fn[1] * ref[1] + fn[2] * ref[2] < 0:
                    fn = (-fn[0], -fn[1], -fn[2])
                for y, x in tri:
                    for k in range(3):
                        acc[y][x][k] += fn[k]
                tris.append(tri)
    out = array("f")
    for tri in tris:
        for y, x in tri:
            nx, ny, nz = acc[y][x]
            ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            out.extend((*rows[y][x], nx / ln, ny / ln, nz / ln))
    return out


def circle(cx, v, r, n=36):
    return [(cx + r * math.cos(2 * math.pi * i / n), v + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _densify(outline, step=7.0):
    out = []
    for i, (x0, v0) in enumerate(outline):
        x1, v1 = outline[(i + 1) % len(outline)]
        k = max(1, int(math.hypot(x1 - x0, v1 - v0) / step))
        out += [(x0 + (x1 - x0) * t / k, v0 + (v1 - v0) * t / k) for t in range(k)]
    return out


def puck(outline, height, bevel=2.0, dome=0.0, sink=6.0, rings=5) -> array:
    """Gövde yüzeyine oturan kabartma (tuş, dokunmatik yüzey...). outline: (x, v)."""
    pts = _densify(outline)
    cx = sum(p[0] for p in pts) / len(pts)
    cv = sum(p[1] for p in pts) / len(pts)

    def at(p, s, lift):
        x, v = cx + (p[0] - cx) * s, cv + (p[1] - cv) * s
        return x, S.V0 - v, S.surface_z(x, v) + lift

    size = max(4.0, sum(math.hypot(p[0] - cx, p[1] - cv) for p in pts) / len(pts))
    inner = max(0.5, 1.0 - bevel / size)
    top = [[at(p, inner * i / rings, height + dome * (1 - (i / rings) ** 2)) for p in pts]
           for i in range(rings + 1)]
    mesh = loops(top, lambda _p: (0, 0, 1))
    side = [top[-1], [at(p, 1.0, height - bevel) for p in pts], [at(p, 1.0, -sink) for p in pts]]
    ox, oy = cx, S.V0 - cv
    mesh += loops(side, lambda p: (p[0] - ox, p[1] - oy, 1.0))
    return mesh


def ribbon(points, width, lift) -> array:
    """Yüzeyin üstüne ince şerit (tuş simgesi, ışık çubuğu). points: (x, v)."""
    out = array("f")
    for (x0, v0), (x1, v1) in zip(points, points[1:]):
        length = math.hypot(x1 - x0, v1 - v0) or 1.0
        ux, uv = (x1 - x0) / length, (v1 - v0) / length
        x0, v0 = x0 - ux * width * 0.4, v0 - uv * width * 0.4
        x1, v1 = x1 + ux * width * 0.4, v1 + uv * width * 0.4
        nx, nv = -uv * width / 2, ux * width / 2
        k = max(1, int(length / 6))
        for i in range(k):
            quad = []
            for t in (i / k, (i + 1) / k):
                x, v = x0 + (x1 - x0) * t, v0 + (v1 - v0) * t
                z = S.surface_z(x, v) + lift
                quad += [(x + nx, S.V0 - v - nv, z), (x - nx, S.V0 - v + nv, z)]
            for q in (0, 1, 2, 1, 3, 2):
                out.extend((*quad[q], 0.0, 0.0, 1.0))
    return out


def lathe(profile, n=48) -> array:
    """z ekseni çevresinde döndürülmüş profil. profile: (yarıçap, z) listesi."""
    out = array("f")
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        dr, dz = r1 - r0, z1 - z0
        ln = math.hypot(dr, dz) or 1.0
        nr, nz = dz / ln, -dr / ln
        if nz < 0 or (abs(nz) < 1e-6 and nr < 0):
            nr, nz = -nr, -nz
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            quad = [(r * math.cos(t), r * math.sin(t), z, nr * math.cos(t), nr * math.sin(t), nz)
                    for r, z, t in ((r0, z0, a), (r1, z1, a), (r0, z0, b), (r1, z1, b))]
            for q in (0, 1, 2, 1, 3, 2):
                out.extend(quad[q])
    return out


def _chaikin(pts, rounds=2):
    """Köşeleri keserek kapalı çokgeni yumuşatır."""
    for _ in range(rounds):
        out = []
        for i, (u0, w0) in enumerate(pts):
            u1, w1 = pts[(i + 1) % len(pts)]
            out += [(u0 * 0.75 + u1 * 0.25, w0 * 0.75 + w1 * 0.25),
                    (u0 * 0.25 + u1 * 0.75, w0 * 0.25 + w1 * 0.75)]
        pts = out
    return pts


def prism(outline, axis, lo, hi, bevel=4.0, steps=6) -> array:
    """2B çokgeni bir eksen boyunca kalınlaştırır, köşe ve kenarlarını yuvarlar.
    axis 'z': outline = (x, y); axis 'x': outline = (z, y)."""
    outline = _chaikin(list(outline))
    cu = sum(p[0] for p in outline) / len(outline)
    cw = sum(p[1] for p in outline) / len(outline)
    size = max(8.0, sum(math.hypot(u - cu, w - cw) for u, w in outline) / len(outline))
    bevel = min(bevel, (hi - lo) / 2)

    def ring(scale, depth):
        pts = [(cu + (u - cu) * scale, cw + (w - cw) * scale) for u, w in outline]
        return [(u, w, depth) if axis == "z" else (depth, w, u) for u, w in pts]

    arc = [(1.0 - bevel * (1 - math.sin(a)) / size, bevel * (1 - math.cos(a)))
           for a in (math.pi / 2 * i / steps for i in range(steps + 1))]
    rows = ([ring(0.0, lo)] + [ring(s, lo + d) for s, d in arc]
            + [ring(s, hi - d) for s, d in reversed(arc)] + [ring(0.0, hi)])
    mid = (lo + hi) / 2
    center = (cu, cw, mid) if axis == "z" else (mid, cw, cu)
    return loops(rows, lambda p: _sub(p, center))
