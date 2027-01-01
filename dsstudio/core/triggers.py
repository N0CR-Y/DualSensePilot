"""Adaptif tetik efekt üreticileri.

Nielk1'in TriggerEffectGenerator (MIT) çalışmasının Python portu:
https://gist.github.com/Nielk1/6d54cc2c00d2201ccb8c2720ad7538db
Her fonksiyon 11 baytlık efekt bloğu döner (mod + 10 parametre).
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Mod baytları
MODE_OFF = 0x05
MODE_FEEDBACK = 0x21
MODE_WEAPON = 0x25
MODE_VIBRATION = 0x26
MODE_BOW = 0x22
MODE_GALLOPING = 0x23
MODE_MACHINE = 0x27
MODE_SIMPLE_FEEDBACK = 0x01
MODE_SIMPLE_WEAPON = 0x02
MODE_SIMPLE_VIBRATION = 0x06
MODE_LIMITED_FEEDBACK = 0x11
MODE_LIMITED_WEAPON = 0x12


def _block(mode: int, *params: int) -> bytes:
    b = bytearray(11)
    b[0] = mode & 0xFF
    for i, p in enumerate(params[:10]):
        b[1 + i] = int(p) & 0xFF
    return bytes(b)


def off() -> bytes:
    return _block(MODE_OFF)


def feedback(position: int, strength: int) -> bytes:
    """Başlangıç bölgesinden sonra sabit direnç. position 0-9, strength 0-8."""
    position = _clamp(position, 0, 9)
    strength = _clamp(strength, 0, 8)
    if strength == 0:
        return off()
    force = (strength - 1) & 0x07
    force_zones = 0
    active = 0
    for i in range(position, 10):
        force_zones |= force << (3 * i)
        active |= 1 << i
    return _block(MODE_FEEDBACK, active & 0xFF, (active >> 8) & 0xFF,
                  force_zones & 0xFF, (force_zones >> 8) & 0xFF,
                  (force_zones >> 16) & 0xFF, (force_zones >> 24) & 0xFF, 0, 0, 0, 0)


def weapon(start: int, end: int, strength: int) -> bytes:
    """Silah tetiği: start 2-7, end start+1..8, strength 0-8."""
    start = _clamp(start, 2, 7)
    end = _clamp(end, start + 1, 8)
    strength = _clamp(strength, 0, 8)
    if strength == 0:
        return off()
    zones = (1 << start) | (1 << end)
    return _block(MODE_WEAPON, zones & 0xFF, (zones >> 8) & 0xFF, strength - 1)


def vibration(position: int, amplitude: int, frequency: int) -> bytes:
    """Titreşim: position 0-9, amplitude 0-8, frequency 0-255 Hz."""
    position = _clamp(position, 0, 9)
    amplitude = _clamp(amplitude, 0, 8)
    frequency = _clamp(frequency, 0, 255)
    if amplitude == 0 or frequency == 0:
        return off()
    sv = (amplitude - 1) & 0x07
    amp_zones = 0
    active = 0
    for i in range(position, 10):
        amp_zones |= sv << (3 * i)
        active |= 1 << i
    return _block(MODE_VIBRATION, active & 0xFF, (active >> 8) & 0xFF,
                  amp_zones & 0xFF, (amp_zones >> 8) & 0xFF,
                  (amp_zones >> 16) & 0xFF, (amp_zones >> 24) & 0xFF, 0, 0, frequency, 0)


def multiple_position_feedback(strengths: list[int]) -> bytes:
    """10 bölge için ayrı direnç (her biri 0-8)."""
    strengths = list(strengths)[:10] + [0] * max(0, 10 - len(strengths))
    if not any(s > 0 for s in strengths):
        return off()
    force_zones = 0
    active = 0
    for i, s in enumerate(strengths):
        s = _clamp(s, 0, 8)
        if s > 0:
            force_zones |= ((s - 1) & 0x07) << (3 * i)
            active |= 1 << i
    return _block(MODE_FEEDBACK, active & 0xFF, (active >> 8) & 0xFF,
                  force_zones & 0xFF, (force_zones >> 8) & 0xFF,
                  (force_zones >> 16) & 0xFF, (force_zones >> 24) & 0xFF, 0, 0, 0, 0)


def slope_feedback(start: int, end: int, start_strength: int, end_strength: int) -> bytes:
    """Doğrusal artan/azalan direnç. start 0-8, end start+1..9, kuvvetler 1-8."""
    start = _clamp(start, 0, 8)
    end = _clamp(end, start + 1, 9)
    start_strength = _clamp(start_strength, 1, 8)
    end_strength = _clamp(end_strength, 1, 8)
    strengths = [0] * 10
    slope = (end_strength - start_strength) / (end - start)
    for i in range(start, 10):
        if i <= end:
            strengths[i] = int(round(start_strength + slope * (i - start)))
        else:
            strengths[i] = end_strength
    return multiple_position_feedback(strengths)


def multiple_position_vibration(frequency: int, amplitudes: list[int]) -> bytes:
    amplitudes = list(amplitudes)[:10] + [0] * max(0, 10 - len(amplitudes))
    frequency = _clamp(frequency, 0, 255)
    if frequency == 0 or not any(a > 0 for a in amplitudes):
        return off()
    zones = 0
    active = 0
    for i, a in enumerate(amplitudes):
        a = _clamp(a, 0, 8)
        if a > 0:
            zones |= ((a - 1) & 0x07) << (3 * i)
            active |= 1 << i
    return _block(MODE_VIBRATION, active & 0xFF, (active >> 8) & 0xFF,
                  zones & 0xFF, (zones >> 8) & 0xFF, (zones >> 16) & 0xFF, (zones >> 24) & 0xFF,
                  0, 0, frequency, 0)


def bow(start: int, end: int, strength: int, snap_force: int) -> bytes:
    """Yay: start 0-8, end start+1..8, strength 0-8, snap_force 0-8."""
    start = _clamp(start, 0, 7)
    end = _clamp(end, start + 1, 8)
    strength = _clamp(strength, 0, 8)
    snap_force = _clamp(snap_force, 0, 8)
    if strength == 0 or snap_force == 0:
        return off()
    zones = (1 << start) | (1 << end)
    pair = ((strength - 1) & 0x07) | (((snap_force - 1) & 0x07) << 3)
    return _block(MODE_BOW, zones & 0xFF, (zones >> 8) & 0xFF, pair & 0xFF, (pair >> 8) & 0xFF)


def galloping(start: int, end: int, first_foot: int, second_foot: int, frequency: int) -> bytes:
    """Dörtnala: start 0-8, end start+1..9, first 0-6, second first+1..7, frequency 0-255."""
    start = _clamp(start, 0, 8)
    end = _clamp(end, start + 1, 9)
    first_foot = _clamp(first_foot, 0, 6)
    second_foot = _clamp(second_foot, first_foot + 1, 7)
    frequency = _clamp(frequency, 0, 255)
    if frequency == 0:
        return off()
    zones = (1 << start) | (1 << end)
    time_ratio = (second_foot & 0x07) | ((first_foot & 0x07) << 3)
    return _block(MODE_GALLOPING, zones & 0xFF, (zones >> 8) & 0xFF, time_ratio & 0xFF, frequency)


def machine(start: int, end: int, amp_a: int, amp_b: int, frequency: int, period: int) -> bytes:
    """Makine: start 0-8, end start+1..9, amp 0-7, frequency 0-255, period 0-255 (0.1 s)."""
    start = _clamp(start, 0, 8)
    end = _clamp(end, start + 1, 9)
    amp_a = _clamp(amp_a, 0, 7)
    amp_b = _clamp(amp_b, 0, 7)
    frequency = _clamp(frequency, 0, 255)
    period = _clamp(period, 0, 255)
    if frequency == 0:
        return off()
    zones = (1 << start) | (1 << end)
    pair = (amp_a & 0x07) | ((amp_b & 0x07) << 3)
    return _block(MODE_MACHINE, zones & 0xFF, (zones >> 8) & 0xFF, pair & 0xFF, frequency, period)


def simple_feedback(position: int, strength: int) -> bytes:
    return _block(MODE_SIMPLE_FEEDBACK, _clamp(position, 0, 255), _clamp(strength, 0, 255))


def simple_weapon(start: int, end: int, strength: int) -> bytes:
    return _block(MODE_SIMPLE_WEAPON, _clamp(start, 0, 255), _clamp(end, 0, 255), _clamp(strength, 0, 255))


def simple_vibration(position: int, amplitude: int, frequency: int) -> bytes:
    if frequency <= 0 or amplitude <= 0:
        return off()
    return _block(MODE_SIMPLE_VIBRATION, _clamp(frequency, 0, 255), _clamp(amplitude, 0, 255), _clamp(position, 0, 255))


def raw(values: list[int]) -> bytes:
    return _block(*([int(v) & 0xFF for v in values[:11]] + [0] * max(0, 11 - len(values))))


def _clamp(v, lo, hi):
    try:
        v = int(v)
    except (TypeError, ValueError):
        v = lo
    return max(lo, min(hi, v))


# ---------------------------------------------------------------------------
# Mod tanımları (UI ve profil için)
# ---------------------------------------------------------------------------

@dataclass
class ParamSpec:
    key: str
    label: str
    min: int
    max: int
    default: int
    unit: str = ""


@dataclass
class ModeSpec:
    key: str
    label: str
    description: str
    params: list[ParamSpec] = field(default_factory=list)
    builder: object = None
    array_param: str | None = None   # 10 değerli dizi alanı (ör. bölgeler)
    array_label: str = ""
    array_max: int = 8


MODES: dict[str, ModeSpec] = {}


def _reg(spec: ModeSpec):
    MODES[spec.key] = spec
    return spec


_reg(ModeSpec("off", "Kapalı (Normal)", "Efekt yok, tetik serbest.", [], lambda p: off()))
_reg(ModeSpec("feedback", "Direnç (Feedback)",
              "Belirlenen konumdan sonra sabit direnç uygular.",
              [ParamSpec("position", "Başlangıç konumu", 0, 9, 0),
               ParamSpec("strength", "Kuvvet", 0, 8, 5)],
              lambda p: feedback(p.get("position", 0), p.get("strength", 5))))
_reg(ModeSpec("weapon", "Silah tetiği (Weapon)",
              "Başlangıç ile bitiş arasında direnç; bitişte 'tetik düşmesi' hissi.",
              [ParamSpec("start", "Başlangıç", 2, 7, 2),
               ParamSpec("end", "Bitiş", 3, 8, 5),
               ParamSpec("strength", "Kuvvet", 0, 8, 8)],
              lambda p: weapon(p.get("start", 2), p.get("end", 5), p.get("strength", 8))))
_reg(ModeSpec("vibration", "Titreşim (Vibration)",
              "Belirlenen konumdan sonra tetik titreşir (otomatik silah hissi).",
              [ParamSpec("position", "Başlangıç konumu", 0, 9, 2),
               ParamSpec("amplitude", "Şiddet", 0, 8, 6),
               ParamSpec("frequency", "Frekans", 0, 255, 30, "Hz")],
              lambda p: vibration(p.get("position", 2), p.get("amplitude", 6), p.get("frequency", 30))))
_reg(ModeSpec("slope", "Rampa direnç (Slope)",
              "Direnç başlangıçtan bitişe doğrusal olarak değişir.",
              [ParamSpec("start", "Başlangıç", 0, 8, 0),
               ParamSpec("end", "Bitiş", 1, 9, 9),
               ParamSpec("start_strength", "Başlangıç kuvveti", 1, 8, 1),
               ParamSpec("end_strength", "Bitiş kuvveti", 1, 8, 8)],
              lambda p: slope_feedback(p.get("start", 0), p.get("end", 9),
                                       p.get("start_strength", 1), p.get("end_strength", 8))))
_reg(ModeSpec("bow", "Yay (Bow)",
              "Gerilen yay hissi; bırakınca geri tepme.",
              [ParamSpec("start", "Başlangıç", 0, 7, 1),
               ParamSpec("end", "Bitiş", 1, 8, 6),
               ParamSpec("strength", "Kuvvet", 0, 8, 6),
               ParamSpec("snap_force", "Geri tepme", 0, 8, 6)],
              lambda p: bow(p.get("start", 1), p.get("end", 6), p.get("strength", 6), p.get("snap_force", 6))))
_reg(ModeSpec("galloping", "Dörtnala (Galloping)",
              "Ritmik, at koşusu gibi tetik hareketi (düşük frekansta belirgin).",
              [ParamSpec("start", "Başlangıç", 0, 8, 0),
               ParamSpec("end", "Bitiş", 1, 9, 9),
               ParamSpec("first_foot", "1. adım", 0, 6, 2),
               ParamSpec("second_foot", "2. adım", 1, 7, 4),
               ParamSpec("frequency", "Frekans", 0, 255, 8, "Hz")],
              lambda p: galloping(p.get("start", 0), p.get("end", 9), p.get("first_foot", 2),
                                  p.get("second_foot", 4), p.get("frequency", 8))))
_reg(ModeSpec("machine", "Makine (Machine)",
              "İki şiddet arasında salınan titreşim.",
              [ParamSpec("start", "Başlangıç", 0, 8, 1),
               ParamSpec("end", "Bitiş", 1, 9, 9),
               ParamSpec("amp_a", "Şiddet A", 0, 7, 7),
               ParamSpec("amp_b", "Şiddet B", 0, 7, 2),
               ParamSpec("frequency", "Frekans", 0, 255, 40, "Hz"),
               ParamSpec("period", "Periyot", 0, 255, 5, "x0.1s")],
              lambda p: machine(p.get("start", 1), p.get("end", 9), p.get("amp_a", 7), p.get("amp_b", 2),
                                p.get("frequency", 40), p.get("period", 5))))
_reg(ModeSpec("multi_feedback", "Bölgesel direnç (10 bölge)",
              "Her tetik bölgesi için ayrı direnç kuvveti.",
              [],
              lambda p: multiple_position_feedback(p.get("zones", [0] * 10)),
              array_param="zones", array_label="Bölge kuvvetleri", array_max=8))
_reg(ModeSpec("multi_vibration", "Bölgesel titreşim (10 bölge)",
              "Her bölge için ayrı titreşim şiddeti, tek frekans.",
              [ParamSpec("frequency", "Frekans", 0, 255, 30, "Hz")],
              lambda p: multiple_position_vibration(p.get("frequency", 30), p.get("zones", [0] * 10)),
              array_param="zones", array_label="Bölge şiddetleri", array_max=8))
_reg(ModeSpec("simple_feedback", "Basit direnç (eski mod)",
              "Ham parametreli eski direnç modu (0-255).",
              [ParamSpec("position", "Başlangıç", 0, 255, 0),
               ParamSpec("strength", "Kuvvet", 0, 255, 180)],
              lambda p: simple_feedback(p.get("position", 0), p.get("strength", 180))))
_reg(ModeSpec("simple_weapon", "Basit silah (eski mod)",
              "Ham parametreli eski silah modu (0-255).",
              [ParamSpec("start", "Başlangıç", 0, 255, 0x45),
               ParamSpec("end", "Bitiş", 0, 255, 0xA0),
               ParamSpec("strength", "Kuvvet", 0, 255, 255)],
              lambda p: simple_weapon(p.get("start", 0x45), p.get("end", 0xA0), p.get("strength", 255))))
_reg(ModeSpec("simple_vibration", "Basit titreşim (eski mod)",
              "Ham parametreli eski titreşim modu.",
              [ParamSpec("position", "Başlangıç", 0, 255, 0),
               ParamSpec("amplitude", "Şiddet", 0, 255, 200),
               ParamSpec("frequency", "Frekans", 0, 255, 30, "Hz")],
              lambda p: simple_vibration(p.get("position", 0), p.get("amplitude", 200), p.get("frequency", 30))))
_reg(ModeSpec("raw", "Ham baytlar (Uzman)",
              "11 baytlık efekt bloğunu doğrudan gir.",
              [],
              lambda p: raw(p.get("bytes", [5] + [0] * 10)),
              array_param="bytes", array_label="Baytlar (mod + 10 parametre)", array_max=255))


def build_effect(mode: str, params: dict) -> bytes:
    spec = MODES.get(mode)
    if spec is None:
        return off()
    try:
        return spec.builder(params or {})
    except Exception:
        return off()


def preview(mode: str, params: dict) -> tuple[list[float], bool] | None:
    """Tetik yolunun 10 bölgesindeki kuvvet (0..1) ve titreşimli mi. Bilinemiyorsa None."""
    spec = MODES.get(mode)
    if spec is None or mode == "raw":
        return None
    q = {ps.key: ps.default for ps in spec.params}
    q.update(params or {})

    def span(start, end, level):
        return [level if start <= i < end else 0.0 for i in range(10)]

    def zones():
        z = list(q.get("zones") or [])[:10]
        return [_clamp(v, 0, 8) / 8 for v in z + [0] * (10 - len(z))]

    if mode == "off":
        return [0.0] * 10, False
    if mode in ("feedback", "vibration"):
        vib = mode == "vibration"
        level = _clamp(q["amplitude" if vib else "strength"], 0, 8) / 8
        if vib and not q["frequency"]:
            level = 0.0
        return span(_clamp(q["position"], 0, 9), 10, level), vib
    if mode in ("weapon", "bow"):
        start = _clamp(q["start"], 2 if mode == "weapon" else 0, 7)
        return span(start, _clamp(q["end"], start + 1, 8), _clamp(q["strength"], 0, 8) / 8), False
    if mode == "slope":
        start = _clamp(q["start"], 0, 8)
        end = _clamp(q["end"], start + 1, 9)
        a, b = _clamp(q["start_strength"], 1, 8), _clamp(q["end_strength"], 1, 8)
        return [0.0 if i < start else (a + (b - a) * min(1.0, (i - start) / (end - start))) / 8
                for i in range(10)], False
    if mode in ("galloping", "machine"):
        start = _clamp(q["start"], 0, 8)
        level = 0.5 if mode == "galloping" else max(_clamp(q["amp_a"], 0, 7), _clamp(q["amp_b"], 0, 7)) / 7
        if not q["frequency"]:
            level = 0.0
        return span(start, _clamp(q["end"], start + 1, 9) + 1, level), True
    if mode in ("multi_feedback", "multi_vibration"):
        return zones(), mode == "multi_vibration"

    def zone(raw_value):
        return _clamp(raw_value, 0, 255) * 10 // 256

    if mode == "simple_feedback":
        return span(zone(q["position"]), 10, _clamp(q["strength"], 0, 255) / 255), False
    if mode == "simple_weapon":
        return span(zone(q["start"]), zone(q["end"]) + 1, _clamp(q["strength"], 0, 255) / 255), False
    if mode == "simple_vibration":
        level = _clamp(q["amplitude"], 0, 255) / 255 if q["frequency"] else 0.0
        return span(zone(q["position"]), 10, level), True
    return None


# ---------------------------------------------------------------------------
# Hazır ayarlar
# ---------------------------------------------------------------------------
# Tek tetik için genel efektler, gruplu: (grup, [(ad, mod, parametreler), ...])
PRESET_GROUPS: list[tuple[str, list[tuple[str, str, dict]]]] = [
    ("Genel", [
        ("Normal (efekt yok)", "off", {}),
        ("Hafif direnç", "feedback", {"position": 0, "strength": 2}),
        ("Orta direnç", "feedback", {"position": 0, "strength": 5}),
        ("Sert direnç", "feedback", {"position": 0, "strength": 8}),
        ("Yarı yolda direnç", "feedback", {"position": 5, "strength": 8}),
        ("Sona yakın direnç", "feedback", {"position": 7, "strength": 6}),
        ("Tam basış tıkı (sonda)", "weapon", {"start": 6, "end": 8, "strength": 8}),
        ("Yanlış basma koruması", "weapon", {"start": 2, "end": 3, "strength": 4}),
        ("Rampa (artan)", "slope", {"start": 0, "end": 9, "start_strength": 1, "end_strength": 8}),
        ("Rampa (azalan)", "slope", {"start": 0, "end": 9, "start_strength": 8, "end_strength": 1}),
        ("Kademeli (merdiven)", "multi_feedback", {"zones": [1, 1, 3, 3, 5, 5, 7, 7, 8, 8]}),
        ("İki kademe (yarım / tam)", "multi_feedback", {"zones": [0, 0, 0, 4, 4, 0, 0, 8, 8, 8]}),
    ]),
    ("Silahlar", [
        ("Tabanca", "weapon", {"start": 2, "end": 5, "strength": 8}),
        ("Tabanca (hafif)", "weapon", {"start": 2, "end": 4, "strength": 4}),
        ("Revolver (ağır horoz)", "weapon", {"start": 3, "end": 7, "strength": 8}),
        ("Yarı otomatik tüfek", "weapon", {"start": 3, "end": 5, "strength": 6}),
        ("Keskin nişancı (sert tık)", "weapon", {"start": 4, "end": 6, "strength": 8}),
        ("Pompalı", "weapon", {"start": 4, "end": 8, "strength": 8}),
        ("Tetik stop (kısa)", "weapon", {"start": 3, "end": 4, "strength": 8}),
        ("Otomatik tüfek", "vibration", {"position": 2, "amplitude": 6, "frequency": 35}),
        ("SMG (hızlı)", "vibration", {"position": 2, "amplitude": 5, "frequency": 50}),
        ("Ağır makineli", "vibration", {"position": 1, "amplitude": 8, "frequency": 20}),
        ("Minigun", "machine", {"start": 1, "end": 9, "amp_a": 7, "amp_b": 4, "frequency": 60, "period": 2}),
        ("Lazer / enerji silahı", "vibration", {"position": 1, "amplitude": 3, "frequency": 120}),
        ("Alev silahı", "multi_vibration", {"frequency": 90, "zones": [0, 2, 3, 3, 4, 4, 5, 5, 6, 6]}),
        ("Tutukluk / boş şarjör", "feedback", {"position": 1, "strength": 8}),
        ("Nişan alma (L2)", "feedback", {"position": 2, "strength": 3}),
        ("Yay", "bow", {"start": 1, "end": 6, "strength": 6, "snap_force": 6}),
        ("Uzun yay (tam germe)", "bow", {"start": 0, "end": 8, "strength": 7, "snap_force": 8}),
        ("Arbalet", "bow", {"start": 2, "end": 5, "strength": 8, "snap_force": 8}),
    ]),
    ("Araçlar", [
        ("Gaz pedalı", "slope", {"start": 0, "end": 9, "start_strength": 2, "end_strength": 5}),
        ("Gaz pedalı (hafif)", "slope", {"start": 1, "end": 9, "start_strength": 1, "end_strength": 3}),
        ("Fren", "feedback", {"position": 3, "strength": 7}),
        ("Fren (progresif, sim)", "slope", {"start": 1, "end": 8, "start_strength": 2, "end_strength": 8}),
        ("Fren + ABS titreşimi", "multi_vibration", {"frequency": 18, "zones": [0, 0, 0, 0, 0, 3, 5, 6, 7, 8]}),
        ("Motor titreşimi (gaz)", "machine", {"start": 2, "end": 9, "amp_a": 3, "amp_b": 1, "frequency": 30, "period": 3}),
        ("Kamyon freni", "slope", {"start": 0, "end": 9, "start_strength": 4, "end_strength": 8}),
        ("El freni / drift", "weapon", {"start": 4, "end": 6, "strength": 6}),
        ("Motosiklet gazı", "slope", {"start": 0, "end": 7, "start_strength": 1, "end_strength": 4}),
    ]),
    ("Doku ve efekt", [
        ("Dörtnala", "galloping", {"start": 0, "end": 9, "first_foot": 2, "second_foot": 4, "frequency": 8}),
        ("Kalp atışı", "galloping", {"start": 0, "end": 9, "first_foot": 1, "second_foot": 3, "frequency": 2}),
        ("Makine", "machine", {"start": 1, "end": 9, "amp_a": 7, "amp_b": 2, "frequency": 40, "period": 5}),
        ("Matkap / testere", "vibration", {"position": 1, "amplitude": 7, "frequency": 70}),
        ("Kum / çakıl", "multi_vibration", {"frequency": 45, "zones": [2, 2, 3, 3, 3, 4, 4, 4, 5, 5]}),
        ("Çamur / su (ağır)", "slope", {"start": 0, "end": 9, "start_strength": 3, "end_strength": 6}),
        ("Yay gerginliği (zıplama)", "slope", {"start": 0, "end": 6, "start_strength": 1, "end_strength": 8}),
    ]),
]

# Düz liste (geriye dönük uyumluluk)
PRESETS: list[tuple[str, str, dict]] = [item for _, items in PRESET_GROUPS for item in items]


@dataclass
class GamePreset:
    """Bir oyun için L2 + R2 önerisi. exe_names oto-profil geçişi içindir."""
    name: str
    genre: str
    left: tuple[str, dict]
    right: tuple[str, dict]
    note: str = ""
    exe_names: list[str] = field(default_factory=list)


def _g(name, genre, left, right, note="", exe=()):
    return GamePreset(name, genre, left, right, note, list(exe))


_GAS = ("slope", {"start": 0, "end": 9, "start_strength": 2, "end_strength": 5})
_GAS_LIGHT = ("slope", {"start": 1, "end": 9, "start_strength": 1, "end_strength": 3})
_BRAKE_SIM = ("slope", {"start": 1, "end": 8, "start_strength": 2, "end_strength": 8})
_BRAKE_ARCADE = ("feedback", {"position": 3, "strength": 6})
_AIM = ("feedback", {"position": 2, "strength": 3})
_AIM_LIGHT = ("feedback", {"position": 2, "strength": 2})

# Oyuna göre öneriler. Çoğu, oyunun kendisi PC'de adaptif tetik göndermeyen
# popüler oyunlar içindir; oyun kendi efektini gönderiyorsa onunki geçerli olur.
GAME_PRESETS: list[GamePreset] = [
    # -- Yarış ----------------------------------------------------------------
    _g("Forza Horizon 5", "Yarış", _BRAKE_SIM, _GAS,
       "Fren derine bastıkça sertleşir, gaz hafif rampa. Arcade sürüş için dengeli.",
       ["ForzaHorizon5.exe"]),
    _g("Forza Horizon 6", "Yarış", _BRAKE_SIM, _GAS,
       "Forza Horizon 5 ile aynı denge; exe adını Profiller'den ekleyebilirsin."),
    _g("Forza Motorsport", "Yarış",
       ("slope", {"start": 1, "end": 8, "start_strength": 3, "end_strength": 8}), _GAS_LIGHT,
       "Simülasyona yakın: frende geniş ve sert rampa, gazda hassas kontrol için hafif direnç.",
       ["forza_gaming.desktop.x64_release_final.exe"]),
    _g("Assetto Corsa Competizione", "Yarış",
       ("multi_feedback", {"zones": [0, 2, 3, 4, 5, 6, 7, 8, 8, 8]}), _GAS_LIGHT,
       "Sim fren: kilitlenme noktasına yaklaştıkça direnç tavana çıkar. Gaz hafif, trail-braking kolay.",
       ["AC2-Win64-Shipping.exe"]),
    _g("Assetto Corsa", "Yarış",
       ("multi_feedback", {"zones": [0, 2, 3, 4, 5, 6, 7, 8, 8, 8]}), _GAS_LIGHT,
       "ACC ile aynı sim ayarı.", ["acs.exe"]),
    _g("BeamNG.drive", "Yarış", _BRAKE_SIM,
       ("machine", {"start": 2, "end": 9, "amp_a": 3, "amp_b": 1, "frequency": 30, "period": 3}),
       "Gazda hafif motor titreşimi, frende progresif direnç.", ["BeamNG.drive.x64.exe"]),
    _g("Need for Speed Unbound", "Yarış", _BRAKE_ARCADE,
       ("slope", {"start": 0, "end": 9, "start_strength": 1, "end_strength": 4}),
       "Arcade: drift için fren kısa ve net, gaz yumuşak.", ["NeedForSpeedUnbound.exe"]),
    _g("Euro Truck Simulator 2", "Yarış",
       ("slope", {"start": 0, "end": 9, "start_strength": 4, "end_strength": 8}),
       ("slope", {"start": 0, "end": 9, "start_strength": 3, "end_strength": 6}),
       "Ağır araç hissi: iki pedal da sert, fren daha ağır.", ["eurotrucks2.exe"]),
    _g("American Truck Simulator", "Yarış",
       ("slope", {"start": 0, "end": 9, "start_strength": 4, "end_strength": 8}),
       ("slope", {"start": 0, "end": 9, "start_strength": 3, "end_strength": 6}),
       "ETS2 ile aynı ağır araç ayarı.", ["amtrucks.exe"]),
    _g("Rocket League", "Yarış", _AIM_LIGHT,
       ("slope", {"start": 0, "end": 9, "start_strength": 1, "end_strength": 3}),
       "Rekabetçi: çok hafif direnç, hız kaybettirmez.", ["RocketLeague.exe"]),
    # -- Nişancı --------------------------------------------------------------
    _g("Call of Duty (BO6 / BO7 / Warzone)", "Nişancı", _AIM_LIGHT,
       ("weapon", {"start": 2, "end": 4, "strength": 4}),
       "Rekabetçi: kısa ve hafif tetik tıkı, tepki süresini uzatmaz.", ["cod.exe"]),
    _g("Battlefield 6", "Nişancı", _AIM,
       ("vibration", {"position": 2, "amplitude": 5, "frequency": 35}),
       "Otomatik tüfek hissi; araçta da rahatsız etmeyecek kadar hafif."),
    _g("Battlefield 2042", "Nişancı", _AIM,
       ("vibration", {"position": 2, "amplitude": 5, "frequency": 35}),
       "Battlefield 6 ile aynı.", ["BF2042.exe"]),
    _g("Apex Legends", "Nişancı", _AIM_LIGHT,
       ("weapon", {"start": 2, "end": 4, "strength": 3}),
       "Rekabetçi: hafif tık.", ["r5apex.exe", "r5apex_dx12.exe"]),
    _g("Fortnite", "Nişancı", _AIM_LIGHT,
       ("weapon", {"start": 2, "end": 4, "strength": 3}),
       "Rekabetçi: hafif tık; inşa ederken de rahat.", ["FortniteClient-Win64-Shipping.exe"]),
    _g("Overwatch 2", "Nişancı", _AIM_LIGHT,
       ("vibration", {"position": 2, "amplitude": 3, "frequency": 45}),
       "Hafif titreşim; yetenek tuşlarını yavaşlatmaz.", ["Overwatch.exe"]),
    _g("PUBG: Battlegrounds", "Nişancı", _AIM,
       ("weapon", {"start": 3, "end": 5, "strength": 6}),
       "Tek atış ve seri atışta belirgin tetik noktası.", ["TslGame.exe"]),
    _g("Destiny 2", "Nişancı", _AIM,
       ("weapon", {"start": 3, "end": 6, "strength": 6}),
       "El topu / tüfek karışımı için orta sertlikte tetik.", ["destiny2.exe"]),
    _g("Helldivers 2", "Nişancı", _AIM,
       ("vibration", {"position": 2, "amplitude": 7, "frequency": 25}),
       "Ağır makineli hissi; stratagem atarken L2 hafif kalır.", ["helldivers2.exe"]),
    # -- Aksiyon / açık dünya ---------------------------------------------------
    _g("GTA V", "Aksiyon", _AIM,
       ("weapon", {"start": 3, "end": 6, "strength": 5}),
       "R2 hem ateş hem gaz: orta sertlikte tık, sürüşü zorlaştırmaz.",
       ["GTA5.exe", "GTA5_Enhanced.exe"]),
    _g("Red Dead Redemption 2", "Aksiyon", _AIM,
       ("weapon", {"start": 3, "end": 7, "strength": 8}),
       "Revolver / tüfek horozu gibi ağır tetik.", ["RDR2.exe"]),
    _g("Elden Ring", "Aksiyon",
       ("weapon", {"start": 3, "end": 6, "strength": 5}),
       ("slope", {"start": 2, "end": 9, "start_strength": 2, "end_strength": 7}),
       "R2 güçlü saldırı: basılı tuttukça ağırlaşır. L2 kalkan/skill için tık.",
       ["eldenring.exe"]),
    _g("Elden Ring Nightreign", "Aksiyon",
       ("weapon", {"start": 3, "end": 6, "strength": 5}),
       ("slope", {"start": 2, "end": 9, "start_strength": 2, "end_strength": 7}),
       "Elden Ring ile aynı.", ["nightreign.exe"]),
    _g("Black Myth: Wukong", "Aksiyon",
       ("feedback", {"position": 3, "strength": 4}),
       ("slope", {"start": 1, "end": 9, "start_strength": 2, "end_strength": 8}),
       "Ağır saldırı yüklemesi rampa; savunmada hafif direnç.", ["b1-Win64-Shipping.exe"]),
    _g("Monster Hunter Wilds", "Aksiyon",
       ("feedback", {"position": 2, "strength": 4}),
       ("weapon", {"start": 3, "end": 6, "strength": 7}),
       "Silah eylemleri için net tetik noktası.", ["MonsterHunterWilds.exe"]),
    _g("Skyrim (yay odaklı)", "Aksiyon",
       ("feedback", {"position": 3, "strength": 4}),
       ("bow", {"start": 0, "end": 8, "strength": 7, "snap_force": 8}),
       "Okçu oynayanlar için: R2 yay gibi gerilir, bırakınca geri teper.", ["SkyrimSE.exe"]),
    _g("Kingdom Come: Deliverance II", "Aksiyon",
       ("feedback", {"position": 3, "strength": 4}),
       ("bow", {"start": 1, "end": 7, "strength": 8, "snap_force": 7}),
       "Yay ve arbalet için ağır germe hissi."),
    _g("EA SPORTS FC 25 / 26", "Spor", _AIM_LIGHT,
       ("slope", {"start": 2, "end": 9, "start_strength": 1, "end_strength": 4}),
       "R2 depar: bastıkça hafifçe ağırlaşır, yorulmayı hissettirir.", ["FC25.exe", "FC26.exe"]),
    _g("EA SPORTS FC 27", "Spor", _AIM_LIGHT,
       ("slope", {"start": 2, "end": 9, "start_strength": 1, "end_strength": 4}),
       "R2 depar: bastıkça hafifçe ağırlaşır, yorulmayı hissettirir.", ["FC27.exe"]),
]
