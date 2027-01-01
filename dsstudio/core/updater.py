"""Uygulama içi güncelleme.

Yalnızca GitHub'ın herkese açık API'sine bağlanır (api.github.com + release
dosyasının indirme adresi). Kişisel veri gönderilmez. Akış:

1. ``check_latest()`` son release'i okur, sürümü karşılaştırır.
2. ``download()`` kurulum dosyasını indirir ve GitHub'ın bildirdiği SHA-256
   özetiyle doğrular; tutmazsa dosyayı siler.
3. ``launch_installer()`` Inno Setup kurulumunu sessiz modda başlatır; kurulum
   bitince uygulamayı yeniden açar (/RELAUNCH=1).
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import ssl
import sys
import tempfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from ..i18n import tr
from .. import __version__

log = logging.getLogger(__name__)

REPO = "N0CR-Y/DualSensePilot"
API_LATEST = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_PAGE = f"https://github.com/{REPO}/releases/latest"
ASSET_NAME = "DualSensePilot_Setup.exe"
USER_AGENT = f"DualSensePilot/{__version__} (+https://github.com/{REPO})"
_ALLOWED_DOWNLOAD_HOSTS = ("https://github.com/", "https://objects.githubusercontent.com/",
                           "https://release-assets.githubusercontent.com/")


class UpdateError(Exception):
    pass


@dataclass
class ReleaseInfo:
    version: str          # "1.0.3"
    tag: str              # "v1.0.3"
    notes: str
    page_url: str
    asset_url: str = ""
    asset_size: int = 0
    sha256: str = ""      # küçük harf hex; GitHub bildirmezse boş

    @property
    def is_newer(self) -> bool:
        return parse_version(self.version) > parse_version(__version__)


def parse_version(v: str) -> tuple[int, ...]:
    nums = re.findall(r"\d+", v or "")
    return tuple(int(n) for n in nums[:4]) or (0,)


def _open(url: str, timeout: float):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                               "Accept": "application/vnd.github+json"})
    return urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context())


def check_latest(timeout: float = 10.0) -> ReleaseInfo:
    try:
        with _open(API_LATEST, timeout) as r:
            data = json.load(r)
    except Exception as e:  # noqa: BLE001
        raise UpdateError(tr("GitHub'a ulaşılamadı: {}").format(e)) from e
    tag = str(data.get("tag_name") or "")
    info = ReleaseInfo(version=tag.lstrip("vV"), tag=tag, notes=str(data.get("body") or ""),
                       page_url=str(data.get("html_url") or RELEASES_PAGE))
    for a in data.get("assets") or []:
        if a.get("name") == ASSET_NAME:
            info.asset_url = str(a.get("browser_download_url") or "")
            info.asset_size = int(a.get("size") or 0)
            digest = str(a.get("digest") or "")
            if digest.lower().startswith("sha256:"):
                info.sha256 = digest.split(":", 1)[1].lower()
            break
    if not info.sha256:
        # Eski release'lerde özet yoksa notlardaki SHA-256 satırından al
        m = re.search(r"\b([0-9a-fA-F]{64})\s+" + re.escape(ASSET_NAME), info.notes)
        if m:
            info.sha256 = m.group(1).lower()
    return info


def can_self_update() -> bool:
    """Yalnızca kurulmuş (PyInstaller) sürüm kendini güncelleyebilir."""
    return bool(getattr(sys, "frozen", False)) and sys.platform == "win32"


def download(info: ReleaseInfo, progress=None, cancelled=None) -> Path:
    """Kurulum dosyasını indirir ve doğrular. progress(okunan, toplam)."""
    if not info.asset_url:
        raise UpdateError(tr("Bu sürümde kurulum dosyası bulunamadı."))
    if not info.asset_url.startswith(_ALLOWED_DOWNLOAD_HOSTS):
        raise UpdateError(tr("Beklenmeyen indirme adresi."))
    if not info.sha256:
        raise UpdateError(tr("Sürümün SHA-256 özeti yok; güvenlik için indirilmedi."))
    out_dir = Path(tempfile.gettempdir()) / "DualSensePilot_update"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"DualSensePilot_Setup_{info.version}.exe"
    part = out.with_suffix(".part")
    h = hashlib.sha256()
    done = 0
    try:
        with _open(info.asset_url, 30.0) as r, open(part, "wb") as fh:
            total = int(r.headers.get("Content-Length") or info.asset_size or 0)
            while True:
                if cancelled and cancelled():
                    raise UpdateError(tr("İndirme iptal edildi."))
                chunk = r.read(256 * 1024)
                if not chunk:
                    break
                fh.write(chunk)
                h.update(chunk)
                done += len(chunk)
                if progress:
                    progress(done, total)
    except UpdateError:
        part.unlink(missing_ok=True)
        raise
    except Exception as e:  # noqa: BLE001
        part.unlink(missing_ok=True)
        raise UpdateError(tr("İndirme başarısız: {}").format(e)) from e
    got = h.hexdigest()
    if got != info.sha256:
        part.unlink(missing_ok=True)
        raise UpdateError(tr("İndirilen dosyanın SHA-256 özeti tutmuyor; kurulum yapılmadı."))
    out.unlink(missing_ok=True)
    part.rename(out)
    log.info("güncelleme indirildi ve doğrulandı: %s (%s)", out, got)
    return out


def _installed_for_all_users() -> bool:
    exe_dir = str(Path(sys.executable).resolve().parent).lower()
    for var in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432"):
        base = os.environ.get(var)
        if base and exe_dir.startswith(base.lower().rstrip("\\") + "\\"):
            return True
    return False


def launch_installer(path: Path) -> None:
    """Kurulumu sessiz başlatır. Program Files kurulumlarında Windows UAC sorar."""
    import ctypes
    mode = "/ALLUSERS" if _installed_for_all_users() else "/CURRENTUSER"
    params = f'/SILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS {mode} /RELAUNCH=1'
    shell_execute = ctypes.windll.shell32.ShellExecuteW
    shell_execute.restype = ctypes.c_void_p
    rc = shell_execute(None, "open", str(path), params, None, 1) or 0
    if rc <= 32:
        raise UpdateError(tr("Kurulum başlatılamadı (izin verilmemiş olabilir)."))
    log.info("güncelleme kurulumu başlatıldı: %s %s", path, params)
