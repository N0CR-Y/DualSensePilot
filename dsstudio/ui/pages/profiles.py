from __future__ import annotations

import os
import threading
import time

from PySide6.QtCore import QFileInfo, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (QApplication, QCheckBox, QHBoxLayout, QInputDialog, QLabel, QListWidget,
                               QMessageBox, QPushButton, QVBoxLayout, QComboBox, QDialog, QDialogButtonBox,
                               QFileDialog, QFileIconProvider)

from ...core.foreground import running_process_names
from ...core.profiles import Profile
from ...i18n import tr
from ..widgets import Card
from .base import PageBase


class ProfilesPage(PageBase):
    title = "Profiller"
    subtitle = ("Ayar setlerini profil olarak kaydet. Bir profile oyun exe'si bağlarsan oyun öne geçtiğinde "
                "otomatik olarak o profil uygulanır.")

    # "tasklist" çağrısı (~birkaç yüz ms, bazen daha uzun) UI thread'ini
    # dondurmasın diye arka planda çalışır; sonuç bu sinyalle geri döner.
    _running_names_ready = Signal(list)

    def build(self):
        row = QHBoxLayout()
        row.setSpacing(14)

        lst = Card(tr("Profiller"))
        self.list = QListWidget()
        self.list.setMinimumHeight(260)
        self.list.setIconSize(QSize(28, 28))
        self._icons: dict[tuple, QIcon] = {}
        self.list.itemDoubleClicked.connect(lambda _: self._activate())
        lst.add(self.list)
        b1 = QHBoxLayout()
        self.btn_activate = QPushButton(tr("Etkinleştir"))
        self.btn_activate.setObjectName("primary")
        self.btn_activate.clicked.connect(self._activate)
        self.btn_save = QPushButton(tr("Mevcut ayarları kaydet"))
        self.btn_save.clicked.connect(self._save_current)
        b1.addWidget(self.btn_activate)
        b1.addWidget(self.btn_save)
        b1.addStretch(1)
        lst.add_layout(b1)
        b2 = QHBoxLayout()
        for label, fn in [(tr("Yeni"), self._new), (tr("Kopyala"), self._duplicate), (tr("Yeniden adlandır"), self._rename), (tr("Sil"), self._delete)]:
            b = QPushButton(label)
            if label == tr("Sil"):
                b.setObjectName("danger")
            b.clicked.connect(fn)
            b2.addWidget(b)
        b2.addStretch(1)
        lst.add_layout(b2)
        b4 = QHBoxLayout()
        for label, fn in [(tr("Dışa aktar"), self._export), (tr("İçe aktar"), self._import)]:
            b = QPushButton(label)
            b.clicked.connect(fn)
            b4.addWidget(b)
        b4.addStretch(1)
        lst.add_layout(b4)
        self.lbl_active = QLabel("")
        self.lbl_active.setObjectName("muted")
        lst.add(self.lbl_active)
        row.addWidget(lst, 1)

        auto = Card(tr("Otomatik profil (oyuna göre)"))
        self.cb_auto = QCheckBox(tr("Ön plandaki uygulamaya göre profili otomatik değiştir"))
        self.cb_auto.toggled.connect(self._auto_toggled)
        auto.add(self.cb_auto)
        self.cb_create = QCheckBox(tr("Yeni oyun açılınca profilini kendiliğinden oluştur"))
        self.cb_create.setToolTip(tr("Hazır listedeki oyunlar önerilen tetik ayarıyla, Steam / Epic / Xbox / GOG / "
                                  "EA / Ubisoft klasöründen açılan diğer oyunlar mevcut ayarlarınla kaydedilir."))
        self.cb_create.toggled.connect(self._create_toggled)
        auto.add(self.cb_create)
        auto.add(QLabel(tr("Seçili profile bağlı uygulamalar (exe adı):")))
        self.exe_list = QListWidget()
        self.exe_list.setMinimumHeight(160)
        auto.add(self.exe_list)
        b3 = QHBoxLayout()
        ba = QPushButton(tr("Çalışan uygulamadan ekle"))
        ba.clicked.connect(self._add_running)
        bm = QPushButton(tr("Elle ekle"))
        bm.clicked.connect(self._add_manual)
        br = QPushButton(tr("Kaldır"))
        br.clicked.connect(self._remove_exe)
        b3.addWidget(ba)
        b3.addWidget(bm)
        b3.addWidget(br)
        b3.addStretch(1)
        auto.add_layout(b3)
        note = QLabel(tr("Örnek: 'eldenring.exe', 'cs2.exe'. Oyun kapanınca elle seçtiğin profile geri dönülür."))
        note.setObjectName("muted")
        note.setWordWrap(True)
        auto.add(note)
        row.addWidget(auto, 1)
        self.content.addLayout(row)

        self.list.currentItemChanged.connect(lambda *_: self._load_exe_list())
        self.service.profile_changed.connect(lambda _: self._reload_list())
        self._running_names_ready.connect(self._show_running_dialog)
        self._running_query_active = False
        self._reload_list()

    # ------------------------------------------------------------------
    def refresh(self):
        self._reload_list()
        self.cb_auto.setChecked(self.service.store.settings.auto_switch)
        self.cb_create.setChecked(self.service.store.settings.auto_create_games)

    def _reload_list(self):
        cur = self._selected_name()
        self.list.blockSignals(True)
        self.list.clear()
        # son oynananlar üstte, diğerleri eski sırasıyla
        profiles = list(self.service.store.profiles.values())
        for p in sorted(profiles, key=lambda p: -p.last_used):
            self.list.addItem(p.name)
            item = self.list.item(self.list.count() - 1)
            item.setIcon(self._icon(p))
            if p.last_used:
                when = time.strftime("%d.%m.%Y %H:%M", time.localtime(p.last_used))
                item.setToolTip(tr("Son oynama: {}").format(when))
        target = cur or self.service.profile.name
        items = self.list.findItems(target, Qt.MatchExactly)
        if items:
            self.list.setCurrentItem(items[0])
        elif self.list.count():
            self.list.setCurrentRow(0)
        self.list.blockSignals(False)
        self.lbl_active.setText(tr("Etkin profil: {}").format(self.service.profile.name))
        self._load_exe_list()

    def _icon(self, p: Profile) -> QIcon:
        """Oyunun kendi simgesi; yoksa adın baş harfi."""
        key = (p.name, p.exe_path)
        icon = self._icons.get(key)
        if icon is not None:
            return icon
        if p.exe_path and os.path.isfile(p.exe_path):
            icon = QFileIconProvider().icon(QFileInfo(p.exe_path))
        if icon is None or icon.isNull():
            pm = QPixmap(64, 64)
            pm.fill(Qt.transparent)
            q = QPainter(pm)
            q.setRenderHint(QPainter.Antialiasing)
            q.setPen(Qt.NoPen)
            q.setBrush(QColor.fromHsv(sum(map(ord, p.name)) * 37 % 360, 130, 150))
            q.drawRoundedRect(2, 2, 60, 60, 16, 16)
            font = QFont()
            font.setPixelSize(32)
            font.setBold(True)
            q.setFont(font)
            q.setPen(QColor("white"))
            q.drawText(pm.rect(), Qt.AlignCenter, p.name[:1].upper())
            q.end()
            icon = QIcon(pm)
        self._icons[key] = icon
        return icon

    def _export(self):
        p = self._selected_profile()
        if p is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, tr("Profili dışa aktar"), p.file_name,
                                              tr("Profil dosyası (*.json)"))
        if not path:
            return
        try:
            self.service.store.export_profile(p.name, path)
        except OSError as e:
            QMessageBox.warning(self, tr("Profil"), tr("Dışa aktarılamadı: {}").format(e))
            return
        self.window().statusBar().showMessage(tr("Dışa aktarıldı: {}").format(p.name), 3000)

    def _import(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("Profili içe aktar"), "", tr("Profil dosyası (*.json)"))
        if not path:
            return
        try:
            p = self.service.store.import_profile(path)
        except (OSError, ValueError) as e:
            QMessageBox.warning(self, tr("Profil"), tr("İçe aktarılamadı: {}").format(tr(str(e))))
            return
        # sol menü ve tepsi listesi de yenilensin
        self.service.profile_changed.emit(self.service.profile.name)
        self.list.setCurrentItem(self.list.findItems(p.name, Qt.MatchExactly)[0])
        self.window().statusBar().showMessage(tr("İçe aktarıldı: {}").format(p.name), 3000)

    def _selected_name(self) -> str | None:
        it = self.list.currentItem()
        return it.text() if it else None

    def _selected_profile(self) -> Profile | None:
        n = self._selected_name()
        return self.service.store.get(n) if n else None

    def _activate(self):
        p = self._selected_profile()
        if p is None:
            return
        self.service.apply_profile(p.clone())
        self.window().statusBar().showMessage(tr("Profil etkinleştirildi: {}").format(p.name), 3000)

    def _save_current(self):
        p = self.service.profile
        self.service.store.save_profile(p.clone())
        self.service.store.settings.active_profile = p.name
        self.service.store.save_settings()
        self._reload_list()
        self.window().statusBar().showMessage(tr("Kaydedildi: {}").format(p.name), 3000)

    def _new(self):
        name, ok = QInputDialog.getText(self, tr("Yeni profil"), tr("Profil adı:"))
        name = (name or "").strip()
        if not ok or not name:
            return
        if name in self.service.store.profiles:
            QMessageBox.warning(self, tr("Profil"), tr("Bu adda bir profil zaten var."))
            return
        p = Profile(name=name)
        self.service.store.save_profile(p)
        self.service.apply_profile(p.clone())
        self._reload_list()

    def _duplicate(self):
        src = self._selected_profile()
        if src is None:
            return
        name, ok = QInputDialog.getText(self, tr("Profili kopyala"), tr("Yeni ad:"), text=src.name + tr(" (kopya)"))
        name = (name or "").strip()
        if not ok or not name or name in self.service.store.profiles:
            return
        p = src.clone()
        p.name = name
        self.service.store.save_profile(p)
        self._reload_list()

    def _rename(self):
        src = self._selected_profile()
        if src is None:
            return
        name, ok = QInputDialog.getText(self, tr("Yeniden adlandır"), tr("Yeni ad:"), text=src.name)
        name = (name or "").strip()
        if not ok or not name or name == src.name or name in self.service.store.profiles:
            return
        self.service.rename_profile(src.name, name)
        self._reload_list()

    def _delete(self):
        src = self._selected_profile()
        if src is None:
            return
        if QMessageBox.question(self, tr("Sil"), tr("'{}' profili silinsin mi?").format(src.name)) != QMessageBox.Yes:
            return
        self.service.delete_profile(src.name)
        self._reload_list()

    # -- exe listesi -----------------------------------------------------
    def _load_exe_list(self):
        self.exe_list.clear()
        p = self._selected_profile()
        if p:
            for n in p.exe_names:
                self.exe_list.addItem(n)

    def _add_exe(self, name: str):
        name = (name or "").strip()
        p = self._selected_profile()
        if not name or p is None:
            return
        if not name.lower().endswith(".exe"):
            name += ".exe"
        if name.lower() in [n.lower() for n in p.exe_names]:
            return
        p.exe_names.append(name)
        self.service.store.save_profile(p)
        if self.service.profile.name == p.name:
            self.service.profile.exe_names = list(p.exe_names)
        self._load_exe_list()

    def _add_manual(self):
        name, ok = QInputDialog.getText(self, tr("Uygulama ekle"), tr("Exe adı (ör. oyun.exe):"))
        if ok:
            self._add_exe(name)

    def _add_running(self):
        if self._running_query_active:
            return
        self._running_query_active = True
        QApplication.setOverrideCursor(Qt.WaitCursor)

        def _worker():
            try:
                names = running_process_names()
            except Exception:  # noqa: BLE001
                names = []
            self._running_names_ready.emit(names)

        threading.Thread(target=_worker, daemon=True, name="proc-list").start()

    def _show_running_dialog(self, names):
        self._running_query_active = False
        QApplication.restoreOverrideCursor()
        if not names:
            QMessageBox.information(self, tr("Uygulama"), tr("Çalışan uygulama listesi alınamadı."))
            return
        dlg = QDialog(self)
        dlg.setWindowTitle(tr("Çalışan uygulamadan ekle"))
        lay = QVBoxLayout(dlg)
        lay.addWidget(QLabel(tr("Önce oyunu başlat, sonra listeden seç:")))
        cb = QComboBox()
        cb.setEditable(True)
        cb.addItems(names)
        lay.addWidget(cb)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(dlg.accept)
        bb.rejected.connect(dlg.reject)
        lay.addWidget(bb)
        if dlg.exec() == QDialog.Accepted:
            self._add_exe(cb.currentText())

    def _remove_exe(self):
        it = self.exe_list.currentItem()
        p = self._selected_profile()
        if it is None or p is None:
            return
        p.exe_names = [n for n in p.exe_names if n != it.text()]
        self.service.store.save_profile(p)
        if self.service.profile.name == p.name:
            self.service.profile.exe_names = list(p.exe_names)
        self._load_exe_list()

    def _create_toggled(self, on):
        self.service.store.settings.auto_create_games = on
        self.service.store.save_settings()

    def _auto_toggled(self, on):
        self.service.store.settings.auto_switch = on
        self.service.store.save_settings()
