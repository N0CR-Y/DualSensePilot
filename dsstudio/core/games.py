"""Ön plandaki exe bir oyun mu? (profili olmayan oyunlara otomatik profil açmak için)

Saf mantık: Windows API'si ya da Qt kullanmaz."""
from __future__ import annotations

from .triggers import GAME_PRESETS, GamePreset

# Yolda bu klasör dizilerinden biri varsa, ardından gelen klasör oyunun adıdır.
_LIBRARY_MARKERS = (
    ("steamapps", "common"),
    ("epic games",),
    ("xboxgames",),
    ("gog galaxy", "games"),
    ("gog games",),
    ("ea games",),
    ("origin games",),
    ("ubisoft game launcher", "games"),
)

# Oyun kütüphanelerinde duran ama oyun olmayan klasör ve exe'ler
_IGNORED_FOLDERS = {
    "steamworks shared", "steamvr", "wallpaper_engine", "launcher", "epic online services",
    "directxredist",
}
_IGNORED_WORDS = ("launcher", "crashreport", "crashhandler", "unins", "setup", "redist",
                  "webhelper", "overlay", "easyanticheat", "beservice")


def find_preset(exe_name: str) -> GamePreset | None:
    exe = (exe_name or "").lower()
    for gp in GAME_PRESETS:
        if exe and exe in (e.lower() for e in gp.exe_names):
            return gp
    return None


def _library_folder(path: str) -> str | None:
    parts = [p for p in path.replace("/", "\\").split("\\") if p]
    low = [p.lower() for p in parts]
    for marker in _LIBRARY_MARKERS:
        n = len(marker)
        # -1: işaretten sonra en az bir oyun klasörü ve exe olmalı
        for i in range(len(low) - n - 1):
            if tuple(low[i:i + n]) == marker:
                return parts[i + n]
    return None


def detect_game(path: str) -> tuple[str, GamePreset | None] | None:
    """(profil adı, hazır ayar ya da None) döner; oyun değilse None."""
    if not path:
        return None
    exe = path.replace("/", "\\").rsplit("\\", 1)[-1]
    gp = find_preset(exe)
    if gp is not None:
        return gp.name, gp
    folder = _library_folder(path)
    if folder is None or folder.lower() in _IGNORED_FOLDERS:
        return None
    if any(w in exe.lower() for w in _IGNORED_WORDS):
        return None
    # Klasör adı bir hazır ayarın adıyla aynıysa (exe'si listede olmasa da) onu kullan
    key = _key(folder)
    for preset in GAME_PRESETS:
        if _key(preset.name) == key:
            return preset.name, preset
    return folder, None


def _key(name: str) -> str:
    return "".join(c for c in name.lower() if c.isalnum())
