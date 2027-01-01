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


# Aşağıdaki ölçüler kolun 826 px genişliğindeki önden fotoğrafından okundu:
# px = orta eksenden uzaklık, py = fotoğrafın üstünden aşağıya.
SCALE_PX = 0.767


def px(x: float, py: float) -> tuple[float, float]:
    """Fotoğraf pikselini gövde koordinatına (x, v) çevirir."""
    return x * SCALE_PX, 92.0 + (py - 18) * SCALE_PX


def _path(start, segs, n=14):
    return [px(*p) for p in _bezier(start, segs, n)]


# Gövde silueti (sağ yarı)
OUTLINE = _mirror_closed(_path((0, 20), [
    ((60, 19), (120, 18), (152, 22)),
    ((185, 30), (225, 26), (250, 34)),
    ((278, 42), (296, 66), (303, 96)),
    ((322, 170), (345, 270), (355, 345)),
    ((366, 430), (360, 507), (313, 508)),     # sap ucu
    ((281, 509), (262, 478), (240, 452)),
    ((208, 405), (180, 356), (146, 340)),     # sap iç kenarı
    ((120, 330), (60, 338), (0, 338)),
]))

# Sağ beyaz yan kapak (sol kapak aynasıdır). Dış kenarı gövdeyi taşar; gövde kırpar.
PLATE = _path((154, 5), [
    ((147, 60), (138, 120), (130, 160)),
    ((127, 178), (150, 183), (168, 197)),     # siyah orta bölümle dikiş
    ((190, 215), (192, 238), (198, 270)),
    ((214, 345), (254, 425), (308, 487)),
    ((314, 495), (320, 505), (322, 530)),
]) + [px(400, 530), px(400, -10), px(154, -10)]

TOUCHPAD = _mirror_closed(_path((0, 12), [
    ((55, 12), (115, 13), (148, 15)),
    ((143, 70), (135, 125), (128, 157)),
    ((123, 176), (112, 180), (92, 180)),
    ((62, 181), (30, 181), (0, 181)),
]))

# Tuş yerleşimi (fotoğraftan)
DPAD = px(-219, 148)
FACE = px(222, 149)
FACE_GAP = 53 * SCALE_PX
STICKS = (px(-117, 249), px(117, 249))
CREATE = px(170, 70)        # |x|, v
PS = px(-3, 239)
MIC = px(-3, 285)
SPEAKER = px(0, 196)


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
