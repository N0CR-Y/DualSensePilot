"""Güncelleme denetimi ve kurulumu için arayüz denetleyicisi."""
from __future__ import annotations

import logging
import threading

from PySide6.QtCore import QObject, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QMessageBox, QProgressDialog

from ..i18n import tr
from .. import __version__
from ..core import updater

log = logging.getLogger(__name__)


class UpdateController(QObject):
    status = Signal(str)                       # Ayarlar sayfasındaki durum satırı
    _checked = Signal(object, str, bool)       # info | None, hata, sessiz
    _progress = Signal(int, int)
    _downloaded = Signal(object, str)          # yol | None, hata

    def __init__(self, window, store):
        super().__init__(window)
        self.window = window
        self.store = store
        self._busy = False
        self._cancel = False
        self._dlg: QProgressDialog | None = None
        self._checked.connect(self._on_checked, Qt.QueuedConnection)
        self._progress.connect(self._on_progress, Qt.QueuedConnection)
        self._downloaded.connect(self._on_downloaded, Qt.QueuedConnection)

    # -- denetim ---------------------------------------------------------
    def check_on_startup(self, delay_ms: int = 4000):
        if self.store.settings.check_updates:
            QTimer.singleShot(delay_ms, lambda: self.check(silent=True))

    def check(self, silent: bool = False):
        if self._busy:
            return
        self._busy = True
        self.status.emit(tr("Güncellemeler denetleniyor…"))

        def work():
            try:
                info = updater.check_latest()
                self._checked.emit(info, "", silent)
            except Exception as e:  # noqa: BLE001
                self._checked.emit(None, str(e), silent)

        threading.Thread(target=work, name="update-check", daemon=True).start()

    def _on_checked(self, info, err, silent):
        self._busy = False
        if info is None:
            log.info("güncelleme denetimi başarısız: %s", err)
            self.status.emit(tr("Denetlenemedi: {}").format(err))
            if not silent:
                QMessageBox.warning(self.window, tr("Güncelleme"), tr("Güncellemeler denetlenemedi.\n\n{}").format(err))
            return
        if not info.is_newer:
            self.status.emit(tr("En yeni sürüm kullanılıyor."))
            if not silent:
                QMessageBox.information(self.window, tr("Güncelleme"),
                                        tr("En yeni sürümü kullanıyorsun (v{}).").format(__version__))
            return
        self.status.emit(tr("Yeni sürüm var: v{}").format(info.version))
        if silent and self.store.settings.skipped_version == info.version:
            return
        self._offer(info, silent)

    def _offer(self, info: updater.ReleaseInfo, silent: bool):
        box = QMessageBox(self.window)
        box.setWindowTitle(tr("Güncelleme var"))
        box.setIcon(QMessageBox.Information)
        if updater.can_self_update():
            box.setText(tr("DualSensePilot v{new} hazır (şu an v{cur}).\n\n"
                           "Şimdi güncellersen kurulum dosyası indirilir, doğrulanır ve kurulur; "
                           "uygulama kapanıp yeni sürümle yeniden açılır. Profillerin korunur.").format(
                            new=info.version, cur=__version__))
            b_now = box.addButton(tr("Şimdi güncelle"), QMessageBox.AcceptRole)
        else:
            box.setText(tr("DualSensePilot v{new} hazır (şu an v{cur}).\n\n"
                           "Kaynaktan çalıştırıyorsun; yeni sürümü sürümler sayfasından indirebilirsin.").format(
                            new=info.version, cur=__version__))
            b_now = box.addButton(tr("Sürümler sayfasını aç"), QMessageBox.AcceptRole)
        b_skip = box.addButton(tr("Bu sürümü atla"), QMessageBox.RejectRole) if silent else None
        box.addButton(tr("Sonra"), QMessageBox.RejectRole)
        if info.notes:
            box.setDetailedText(info.notes)
        self.window.show_normal()
        box.exec()
        clicked = box.clickedButton()
        if clicked is b_now:
            if updater.can_self_update():
                self._start_download(info)
            else:
                QDesktopServices.openUrl(QUrl(info.page_url))
        elif b_skip is not None and clicked is b_skip:
            self.store.settings.skipped_version = info.version
            self.store.save_settings()

    # -- indirme ve kurulum ----------------------------------------------
    def _start_download(self, info: updater.ReleaseInfo):
        self._busy = True
        self._cancel = False
        dlg = QProgressDialog(tr("Güncelleme indiriliyor…"), tr("İptal"), 0, 100, self.window)
        dlg.setWindowTitle(tr("Güncelleme"))
        dlg.setWindowModality(Qt.WindowModal)
        dlg.setMinimumDuration(0)
        dlg.setAutoClose(False)
        dlg.setAutoReset(False)
        dlg.canceled.connect(self._on_cancel)
        dlg.show()
        self._dlg = dlg

        def work():
            try:
                path = updater.download(info, progress=lambda d, t: self._progress.emit(d, t),
                                        cancelled=lambda: self._cancel)
                self._downloaded.emit(path, "")
            except Exception as e:  # noqa: BLE001
                self._downloaded.emit(None, str(e))

        threading.Thread(target=work, name="update-download", daemon=True).start()

    def _on_cancel(self):
        self._cancel = True

    def _on_progress(self, done, total):
        if self._dlg is None:
            return
        if total > 0:
            self._dlg.setValue(min(100, int(done * 100 / total)))
            self._dlg.setLabelText(tr("Güncelleme indiriliyor…") + f" {done / 1048576:.1f} / {total / 1048576:.1f} MB")
        else:
            self._dlg.setLabelText(tr("Güncelleme indiriliyor…") + f" {done / 1048576:.1f} MB")

    def _on_downloaded(self, path, err):
        self._busy = False
        if self._dlg is not None:
            self._dlg.close()
            self._dlg = None
        if path is None:
            self.status.emit(err)
            if not self._cancel:
                QMessageBox.warning(self.window, tr("Güncelleme"), err)
            return
        try:
            updater.launch_installer(path)
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self.window, tr("Güncelleme"), str(e))
            return
        self.status.emit(tr("Kurulum başlatıldı, uygulama kapanıyor…"))
        QTimer.singleShot(300, self.window.quit_app)
