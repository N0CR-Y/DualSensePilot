from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtGui import QStandardItemModel
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QLabel, QMessageBox, QProgressBar, QPushButton,
                               QVBoxLayout, QWidget, QGridLayout)

from ...i18n import tr
from ...core import triggers as T
from ...core.profiles import TriggerConfig
from ..graphs import TriggerGraph
from ..widgets import Card, LabeledSlider
from .base import PageBase


def _add_header(combo: QComboBox, text: str):
    """Seçilemeyen grup başlığı ekler."""
    combo.addItem(f"— {tr(text)} —", None)
    model = combo.model()
    if isinstance(model, QStandardItemModel):
        model.item(combo.count() - 1).setEnabled(False)


def _describe(mode: str, params: dict) -> str:
    for name, m, p in T.PRESETS:
        if m == mode and p == params:
            return tr(name)
    spec = T.MODES.get(mode)
    return tr(spec.label) if spec else mode


class TriggerPanel(Card):
    changed = Signal(str, dict)   # mode, params
    copy_requested = Signal()

    def __init__(self, title: str, parent=None):
        super().__init__(title, parent)
        self._loading = False
        self.mode = "off"
        self.params: dict = {}
        self._sliders: dict[str, LabeledSlider] = {}
        self._array_sliders: list[LabeledSlider] = []

        top = QHBoxLayout()
        top.addWidget(QLabel(tr("Hazır ayar")))
        self.cb_preset = QComboBox()
        self.cb_preset.setMaxVisibleItems(20)
        self.cb_preset.addItem(tr("Seç…"), None)
        for group, items in T.PRESET_GROUPS:
            _add_header(self.cb_preset, group)
            for name, mode, params in items:
                self.cb_preset.addItem(tr(name), (mode, params))
        self.cb_preset.currentIndexChanged.connect(self._preset_selected)
        top.addWidget(self.cb_preset, 1)
        self.add_layout(top)

        mrow = QHBoxLayout()
        mrow.addWidget(QLabel(tr("Mod")))
        self.cb_mode = QComboBox()
        for key, spec in T.MODES.items():
            self.cb_mode.addItem(tr(spec.label), key)
        self.cb_mode.currentIndexChanged.connect(self._mode_selected)
        mrow.addWidget(self.cb_mode, 1)
        self.add_layout(mrow)

        self.lbl_desc = QLabel("")
        self.lbl_desc.setObjectName("muted")
        self.lbl_desc.setWordWrap(True)
        self.add(self.lbl_desc)

        self.params_box = QWidget()
        self.params_layout = QVBoxLayout(self.params_box)
        self.params_layout.setContentsMargins(0, 0, 0, 0)
        self.params_layout.setSpacing(6)
        self.add(self.params_box)

        self.graph = TriggerGraph()
        self.add(self.graph)
        self.changed.connect(self.graph.set_effect)

        live = QHBoxLayout()
        live.addWidget(QLabel(tr("Tetik değeri")))
        self.bar = QProgressBar()
        self.bar.setRange(0, 255)
        self.bar.setObjectName("rumble")
        self.bar.setFormat("%v")
        live.addWidget(self.bar, 1)
        self.lbl_fb = QLabel("")
        self.lbl_fb.setObjectName("muted")
        live.addWidget(self.lbl_fb)
        self.add_layout(live)

        brow = QHBoxLayout()
        self.btn_copy = QPushButton(tr("Diğer tetiğe kopyala"))
        self.btn_copy.clicked.connect(self.copy_requested.emit)
        brow.addWidget(self.btn_copy)
        brow.addStretch(1)
        self.add_layout(brow)

    # -- durum -----------------------------------------------------------
    def set_config(self, mode: str, params: dict):
        self._loading = True
        self.mode = mode if mode in T.MODES else "off"
        self.params = dict(params or {})
        idx = self.cb_mode.findData(self.mode)
        self.cb_mode.setCurrentIndex(max(0, idx))
        self._rebuild_params()
        self.cb_preset.setCurrentIndex(0)
        self._loading = False
        self.graph.set_effect(self.mode, self.params)

    def _mode_selected(self, idx):
        if self._loading:
            return
        key = self.cb_mode.itemData(idx)
        if key == self.mode:
            return
        self.mode = key
        spec = T.MODES[key]
        self.params = {ps.key: ps.default for ps in spec.params}
        if spec.array_param:
            self.params[spec.array_param] = ([5] + [0] * 10) if key == "raw" else [0] * 10
        self._loading = True
        self._rebuild_params()
        self._loading = False
        self._emit()

    def _preset_selected(self, idx):
        data = self.cb_preset.itemData(idx)
        if self._loading or not data:
            return
        mode, params = data
        self._loading = True
        self.mode = mode
        self.params = dict(params)
        self.cb_mode.setCurrentIndex(max(0, self.cb_mode.findData(mode)))
        self._rebuild_params()
        self._loading = False
        self._emit()

    def _rebuild_params(self):
        while self.params_layout.count():
            item = self.params_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._sliders.clear()
        self._array_sliders.clear()
        spec = T.MODES[self.mode]
        self.lbl_desc.setText(tr(spec.description))
        for ps in spec.params:
            val = self.params.get(ps.key, ps.default)
            s = LabeledSlider(tr(ps.label), ps.min, ps.max, int(val), ps.unit)
            s.valueChanged.connect(lambda v, k=ps.key: self._param_changed(k, v))
            self._sliders[ps.key] = s
            self.params_layout.addWidget(s)
            self.params.setdefault(ps.key, ps.default)
        if spec.array_param:
            lab = QLabel(tr(spec.array_label))
            lab.setObjectName("muted")
            self.params_layout.addWidget(lab)
            n = 11 if self.mode == "raw" else 10
            arr = list(self.params.get(spec.array_param) or [])
            arr = (arr + [0] * n)[:n]
            self.params[spec.array_param] = arr
            grid = QGridLayout()
            grid.setHorizontalSpacing(10)
            for i in range(n):
                label = tr("Bayt {}").format(i) if self.mode == "raw" else tr("Bölge {}").format(i + 1)
                s = LabeledSlider(label, 0, spec.array_max, int(arr[i]))
                s.label.setMinimumWidth(60)
                s.valueChanged.connect(lambda v, i=i: self._array_changed(i, v))
                self._array_sliders.append(s)
                grid.addWidget(s, i % 6, i // 6)
            self.params_layout.addLayout(grid)

    def _param_changed(self, key, v):
        if self._loading:
            return
        self.params[key] = v
        self._emit()

    def _array_changed(self, i, v):
        if self._loading:
            return
        spec = T.MODES[self.mode]
        arr = list(self.params.get(spec.array_param) or [])
        if i < len(arr):
            arr[i] = v
            self.params[spec.array_param] = arr
            self._emit()

    def _emit(self):
        self.changed.emit(self.mode, dict(self.params))

    def set_live(self, value: int, feedback: int):
        self.bar.setValue(value)
        self.graph.set_value(value)
        self.lbl_fb.setText(tr("durum 0x{:02X}").format(feedback))


class TriggersPage(PageBase):
    title = "Adaptif tetikler"
    subtitle = ("L2 ve R2 için direnç, silah tetiği, titreşim gibi efektler. "
                "Değişiklikler anında kola uygulanır; kalıcı olması için profili kaydet.")

    def build(self):
        game = Card(tr("Oyuna göre hazır ayar"))
        grow = QHBoxLayout()
        grow.addWidget(QLabel(tr("Oyun")))
        self.cb_game = QComboBox()
        self.cb_game.setMaxVisibleItems(20)
        self.cb_game.addItem(tr("Oyun seç…"), None)
        genres: list[str] = []
        for gp in T.GAME_PRESETS:
            if gp.genre not in genres:
                genres.append(gp.genre)
        for genre in genres:
            _add_header(self.cb_game, genre)
            for i, gp in enumerate(T.GAME_PRESETS):
                if gp.genre == genre:
                    self.cb_game.addItem(tr(gp.name), i)
        self.cb_game.currentIndexChanged.connect(self._game_selected)
        grow.addWidget(self.cb_game, 1)
        self.btn_game_apply = QPushButton(tr("İki tetiğe uygula"))
        self.btn_game_apply.setObjectName("primary")
        self.btn_game_apply.clicked.connect(self._game_apply)
        grow.addWidget(self.btn_game_apply)
        self.btn_game_profile = QPushButton(tr("Oyun profili oluştur"))
        self.btn_game_profile.setToolTip(tr("Bu ayarlarla, oyunun exe'sine bağlı bir profil kaydeder. "
                                         "Oyun öne geçince profil otomatik etkinleşir."))
        self.btn_game_profile.clicked.connect(self._game_profile)
        grow.addWidget(self.btn_game_profile)
        game.add_layout(grow)
        self.lbl_game = QLabel("")
        self.lbl_game.setObjectName("muted")
        self.lbl_game.setWordWrap(True)
        game.add(self.lbl_game)
        self.content.addWidget(game)
        self._game_selected(0)

        row = QHBoxLayout()
        row.setSpacing(14)
        self.left = TriggerPanel(tr("L2 (Sol tetik)"))
        self.right = TriggerPanel(tr("R2 (Sağ tetik)"))
        self.left.changed.connect(lambda m, p: self._changed("left", m, p))
        self.right.changed.connect(lambda m, p: self._changed("right", m, p))
        self.left.copy_requested.connect(lambda: self._copy("left"))
        self.right.copy_requested.connect(lambda: self._copy("right"))
        row.addWidget(self.left, 1)
        row.addWidget(self.right, 1)
        self.content.addLayout(row)

        info = QLabel(tr("İpucu: Konum değerleri 0-9 arasında tetik yolunu temsil eder (0 = en üst). "
                      "Kuvvet 0-8 arasıdır. Oyun kendi tetik efektlerini gönderiyorsa (ör. Sony'nin PC "
                      "oyunları, Cyberpunk 2077) oyunun efektleri geçerli olur; oyun ön ayarları en çok "
                      "tetik desteği olmayan oyunlarda işe yarar."))
        info.setObjectName("muted")
        info.setWordWrap(True)
        self.content.addWidget(info)

    # -- oyun ön ayarları ------------------------------------------------
    def _current_game(self) -> T.GamePreset | None:
        i = self.cb_game.currentData()
        return T.GAME_PRESETS[i] if isinstance(i, int) else None

    def _game_selected(self, _idx):
        gp = self._current_game()
        self.btn_game_apply.setEnabled(gp is not None)
        self.btn_game_profile.setEnabled(gp is not None)
        if gp is None:
            self.lbl_game.setText(tr("{} oyun için önerilen L2/R2 ayarı. Seçtiğin ayarları aşağıdan ince ayar "
                                     "yapabilirsin.").format(len(T.GAME_PRESETS)))
            return
        txt = (f"L2: {_describe(*gp.left)}   ·   R2: {_describe(*gp.right)}\n{tr(gp.note)}")
        if gp.exe_names:
            txt += f"\nExe: {', '.join(gp.exe_names)}"
        self.lbl_game.setText(txt)

    def _game_apply(self):
        gp = self._current_game()
        if gp is None:
            return
        for side, (mode, params) in (("left", gp.left), ("right", gp.right)):
            self.service.set_trigger(side, mode, dict(params))
        self.refresh()
        self.window().statusBar().showMessage(tr("Uygulandı: {}").format(gp.name), 3000)

    def _game_profile(self):
        gp = self._current_game()
        if gp is None:
            return
        store = self.service.store
        existing = store.get(gp.name)
        if existing is not None:
            r = QMessageBox.question(self, tr("Oyun profili"),
                                     tr("'{}' profili zaten var. Tetik ayarları güncellensin mi?").format(gp.name))
            if r != QMessageBox.Yes:
                return
            p = existing.clone()
        else:
            p = self.service.profile.clone()
            p.name = gp.name
            p.exe_names = []
        p.left_trigger = TriggerConfig(gp.left[0], dict(gp.left[1]))
        p.right_trigger = TriggerConfig(gp.right[0], dict(gp.right[1]))
        for exe in gp.exe_names:
            if exe.lower() not in (e.lower() for e in p.exe_names):
                p.exe_names.append(exe)
        store.save_profile(p)
        self.service.apply_profile(p.clone())
        msg = tr("Profil kaydedildi: {}").format(gp.name)
        if not gp.exe_names:
            msg += tr(" (exe'yi Profiller sayfasından ekle)")
        self.window().statusBar().showMessage(msg, 5000)

    def refresh(self):
        p = self.profile
        self.left.set_config(p.left_trigger.mode, p.left_trigger.params)
        self.right.set_config(p.right_trigger.mode, p.right_trigger.params)

    def _changed(self, side, mode, params):
        self.service.set_trigger(side, mode, params)

    def _copy(self, src):
        p = self.profile
        s = p.left_trigger if src == "left" else p.right_trigger
        dst = "right" if src == "left" else "left"
        self.service.set_trigger(dst, s.mode, dict(s.params))
        panel = self.right if dst == "right" else self.left
        panel.set_config(s.mode, s.params)

    def update_live(self):
        s = self.service.last_state
        if s is None:
            return
        self.left.set_live(s.l2, s.l2_feedback)
        self.right.set_live(s.r2, s.r2_feedback)
