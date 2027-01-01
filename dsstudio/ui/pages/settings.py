from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtWidgets import QCheckBox, QComboBox, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton

from ... import APP_NAME, __version__
from ...core.profiles import APP_DIR
from ...i18n import tr
from ..widgets import Card
from .base import PageBase

STARTUP_DIR = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
STARTUP_FILE = STARTUP_DIR / "DualSensePilot.cmd"


def _launch_command() -> str:
    if getattr(sys, "frozen", False):
        return f'start "" "{sys.executable}"'
    root = Path(__file__).resolve().parents[3]
    pyw = Path(sys.executable).with_name("pythonw.exe")
    exe = pyw if pyw.exists() else Path(sys.executable)
    return f'start "" "{exe}" "{root / "run.py"}" --minimized'


class SettingsPage(PageBase):
    title = "Ayarlar"
    subtitle = "Uygulama davranışı ve bilgi."

    def build(self):
        gen = Card(tr("Genel"))
        s = self.service.store.settings
        self.cb_tray = QCheckBox(tr("Kapatınca sistem tepsisine küçült"))
        self.cb_tray.setChecked(s.minimize_to_tray)
        self.cb_tray.toggled.connect(lambda on: self._set("minimize_to_tray", on))
        self.cb_min = QCheckBox(tr("Küçültülmüş başlat"))
        self.cb_min.setChecked(s.start_minimized)
        self.cb_min.toggled.connect(lambda on: self._set("start_minimized", on))
        self.cb_startup = QCheckBox(tr("Windows ile başlat"))
        self.cb_startup.setChecked(STARTUP_FILE.exists())
        self.cb_startup.toggled.connect(self._startup_toggled)
        for cb in (self.cb_tray, self.cb_min, self.cb_startup):
            gen.add(cb)
        lrow = QHBoxLayout()
        lrow.addWidget(QLabel("Dil / Language"))
        self.cb_lang = QComboBox()
        self.cb_lang.addItem("Türkçe", "tr")
        self.cb_lang.addItem("English", "en")
        self.cb_lang.setCurrentIndex(max(0, self.cb_lang.findData(s.language)))
        self.cb_lang.currentIndexChanged.connect(self._language_changed)
        lrow.addWidget(self.cb_lang)
        self.lbl_lang = QLabel("")
        self.lbl_lang.setObjectName("muted")
        lrow.addWidget(self.lbl_lang, 1)
        gen.add_layout(lrow)
        row = QHBoxLayout()
        b = QPushButton(tr("Profil klasörünü aç"))
        b.clicked.connect(lambda: os.startfile(str(APP_DIR)))
        row.addWidget(b)
        row.addStretch(1)
        gen.add_layout(row)
        self.content.addWidget(gen)

        pad = Card(tr("Kol"))
        self.cb_battery = QCheckBox(tr("Pil azalınca uyar (bildirim ve yanıp sönen ışık)"))
        self.cb_battery.setChecked(s.low_battery_warn)
        self.cb_battery.toggled.connect(lambda on: self._set("low_battery_warn", on))
        pad.add(self.cb_battery)
        self.cb_combo = QCheckBox(tr("Koldan profil değiştir: mikrofon tuşu + yön tuşu sol / sağ"))
        self.cb_combo.setChecked(s.combo_switch)
        self.cb_combo.toggled.connect(lambda on: self._set("combo_switch", on))
        pad.add(self.cb_combo)
        cnote = QLabel(tr("Oyuncu LED'leri seçilen profilin sırasını kısaca gösterir. Yön tuşu basışı oyuna da gider."))
        cnote.setObjectName("muted")
        cnote.setWordWrap(True)
        pad.add(cnote)
        irow = QHBoxLayout()
        irow.addWidget(QLabel(tr("Boşta kalınca kolu kapat (yalnızca Bluetooth)")))
        self.cb_idle = QComboBox()
        for minutes in (0, 5, 10, 15, 30):
            self.cb_idle.addItem(tr("{} dakika").format(minutes) if minutes else tr("Kapalı"), minutes)
        self.cb_idle.setCurrentIndex(max(0, self.cb_idle.findData(s.idle_off_minutes)))
        self.cb_idle.currentIndexChanged.connect(
            lambda _: self._set("idle_off_minutes", self.cb_idle.currentData()))
        irow.addWidget(self.cb_idle)
        irow.addStretch(1)
        pad.add_layout(irow)
        self.content.addWidget(pad)

        upd = Card(tr("Güncellemeler"))
        self.cb_updates = QCheckBox(tr("Açılışta yeni sürümü denetle"))
        self.cb_updates.setChecked(s.check_updates)
        self.cb_updates.toggled.connect(lambda on: self._set("check_updates", on))
        upd.add(self.cb_updates)
        urow = QHBoxLayout()
        self.btn_check = QPushButton(tr("Şimdi denetle"))
        self.btn_check.setEnabled(False)
        urow.addWidget(self.btn_check)
        self.lbl_update = QLabel(tr("Kurulu sürüm: v{}").format(__version__))
        self.lbl_update.setObjectName("muted")
        urow.addWidget(self.lbl_update, 1)
        upd.add_layout(urow)
        unote = QLabel(tr("Denetim yalnızca GitHub'daki sürümler sayfasına bakar; kişisel veri gönderilmez. "
                       "Güncelleme indirilince SHA-256 özeti doğrulanır, sonra kurulur ve uygulama "
                       "yeniden açılır."))
        unote.setObjectName("muted")
        unote.setWordWrap(True)
        upd.add(unote)
        self.content.addWidget(upd)

        info = Card(tr("Hakkında"))
        try:
            import PySide6
            qt = PySide6.__version__
        except Exception:  # noqa: BLE001
            qt = "?"
        txt = QLabel(f"{APP_NAME} v{__version__}\n"
                     f"Python {sys.version.split()[0]} · PySide6 {qt}\n"
                     + tr("Ayar klasörü: {}").format(APP_DIR) + "\n\n"
                     + tr("Protokol referansları: Linux hid-playstation, pydualsense, DS4Windows, Nielk1 TriggerEffectGenerator (MIT).\n"
                     "Kol Windows'a olduğu gibi görünür; sanal kol/sürücü kullanılmaz.\n"
                     "İnternet yalnızca güncelleme denetimi için kullanılır (kapatılabilir)."))
        txt.setObjectName("muted")
        txt.setWordWrap(True)
        info.add(txt)
        self.content.addWidget(info)

        logc = Card(tr("Günlük"))
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(500)
        self.log.setMinimumHeight(180)
        logc.add(self.log)
        self.content.addWidget(logc)
        self.service.log_message.connect(self.append_log)

    def _language_changed(self, _i):
        self._set("language", self.cb_lang.currentData())
        self.lbl_lang.setText("Uygulamayı yeniden başlatınca geçerli olur. / Applies after restart.")

    def attach_updates(self, updates):
        self.btn_check.setEnabled(True)
        self.btn_check.clicked.connect(lambda: updates.check(silent=False))
        updates.status.connect(lambda t: self.lbl_update.setText(tr("Kurulu sürüm: v{} · {}").format(__version__, t)))

    def append_log(self, msg: str):
        from datetime import datetime
        self.log.appendPlainText(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")

    def _set(self, key, val):
        setattr(self.service.store.settings, key, val)
        self.service.store.save_settings()

    def _startup_toggled(self, on):
        try:
            if on:
                STARTUP_DIR.mkdir(parents=True, exist_ok=True)
                STARTUP_FILE.write_text("@echo off\r\n" + _launch_command() + "\r\n", encoding="utf-8")
            else:
                STARTUP_FILE.unlink(missing_ok=True)
        except Exception as e:  # noqa: BLE001
            self.append_log(tr("Başlangıç ayarı değiştirilemedi: {}").format(e))
