"""Kol gövdesinin ölçüleri (saf Python; hem model üretimi hem çalışma anı kullanır).

2B koordinatlar önden görünüştedir: X = 0 orta eksen, v = yukarıdan aşağıya
(üst kenar 92, sap ucu ~478). 3B'de y = 255 - v, z ise oyuncuya doğrudur.
Oranlar kolun önden çekilmiş fotoğraflarından ölçüldü."""
from __future__ import annotations

import math

V0 = 255.0      # 3B'de y = 0'a denk gelen v
ROUND = 34.0    # gövde kenarlarının yuvarlaklık yarıçapı


def _bezier(start, segs, n=14):
    pts, p0 = [start], start
    for c1, c2, p1 in segs:
        for i in range(1, n + 1):
            t = i / n
            u = 1 - t
            pts.append(tuple(u ** 3 * p0[k] + 3 * u * u * t * c1[k] + 3 * u * t * t * c2[k] + t ** 3 * p1[k]
                             for k in (0, 1)))
        p0 = p1
    return pts


def _mirror_closed(right):
    """Orta eksende başlayıp biten sağ yarıdan tam kapalı çokgen üretir."""
    return right + [(-x, v) for x, v in reversed(right[1:-1])]


# Gövde silueti (sağ yarı)
OUTLINE = _mirror_closed(_bezier((0, 94), [
    ((50, 94), (90, 91), (128, 92)),
    ((176, 88), (212, 97), (228, 120)),
    ((250, 152), (268, 230), (276, 300)),
    ((288, 380), (290, 468), (250, 478)),     # sap ucu
    ((216, 486), (204, 462), (192, 434)),
    ((172, 388), (150, 340), (118, 330)),     # sap iç kenarı
    ((80, 322), (40, 328), (0, 328)),
]))

# Sağ beyaz yan kapak (sol kapak aynasıdır). Dış kenarı gövdeyi taşar; gövde kırpar.
PLATE = _bezier((113, 80), [
    ((113, 120), (104, 172), (108, 188)),
    ((122, 205), (132, 212), (142, 229)),     # siyah orta bölümle dikiş
    ((160, 252), (170, 268), (176, 292)),
    ((192, 340), (210, 400), (220, 500)),
]) + [(330, 500), (330, 60), (113, 60)]

TOUCHPAD = _mirror_closed(_bezier((0, 93), [
    ((45, 93), (90, 94), (111, 97)),
    ((110, 130), (105, 165), (99, 180)),
    ((92, 196), (80, 196), (60, 196)),
    ((40, 196), (20, 196), (0, 196)),
]))


def smooth(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def half_thickness(x: float, v: float) -> float:
    return 42.0 + 13.0 * smooth((abs(x) - 130) / 90) * smooth((v - 190) / 120)


def z_center(v: float) -> float:
    """Saplar geriye doğru kıvrılır."""
    return -78.0 * smooth((v - 225) / 250)


def inside_distance(x: float, v: float) -> float:
    """Siluetin içindeyken kenara uzaklık (dışarıda negatif)."""
    best, inside = 1e18, False
    j = len(OUTLINE) - 1
    for i, (xi, vi) in enumerate(OUTLINE):
        xj, vj = OUTLINE[j]
        dx, dv = xj - xi, vj - vi
        ll = dx * dx + dv * dv
        t = 0.0 if ll == 0 else max(0.0, min(1.0, ((x - xi) * dx + (v - vi) * dv) / ll))
        best = min(best, (x - xi - t * dx) ** 2 + (v - vi - t * dv) ** 2)
        if (vi > v) != (vj > v) and x < xi + (v - vi) * dx / dv:
            inside = not inside
        j = i
    d = math.sqrt(best)
    return d if inside else -d


def surface_z(x: float, v: float) -> float:
    """Gövdenin ön yüzünün (x, v) noktasındaki z değeri."""
    t = half_thickness(x, v)
    r = min(ROUND, t)
    d = max(0.0, inside_distance(x, v))
    lift = r if d >= r else math.sqrt(max(0.0, r * r - (r - d) ** 2))
    return z_center(v) + t - r + lift
