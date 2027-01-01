"""Uygulama çekirdeği: cihaz, çıkış durumu ve profilleri birleştirir.

Sanal kol (emülasyon) yoktur: Windows ve oyunlar kolu olduğu gibi görür
(DualSense ise DualSense, DualShock 4 ise DualShock 4). Uygulama yalnızca
DualSense'e tetik/ışık/LED ayarlarını gönderir."""
from __future__ import annotations

import colorsys
import logging
import os
import threading
import time

from PySide6.QtCore import QObject, QTimer, Signal

from ..i18n import tr
from . import bluetooth
from . import protocol as P
from . import triggers
from .audio import PeakMeter
from .device import DeviceInfo, DeviceWatcher, DualSenseDevice
from .foreground import foreground_is_self, foreground_path
from .games import detect_game
from .profiles import Profile, ProfileStore, TriggerConfig

log = logging.getLogger(__name__)


class ControllerService(QObject):
    device_connected = Signal(str)          # etiket
    device_disconnected = Signal(str)       # neden
    profile_changed = Signal(str)           # etkin profil adı
    auto_profile_changed = Signal(str)      # otomatik geçiş bildirimi ("" = geri dönüldü)
    log_message = Signal(str)
    low_battery = Signal(int)               # yüzde
    combo_profile = Signal(str)             # koldan seçilen profil
    _disconnected_internal = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.store = ProfileStore()
        self.profile: Profile = self.store.active.clone()
        self._manual_profile_name = self.profile.name
        self._auto_profile_name: str | None = None
        self.output = P.OutputState()
        self.device: DualSenseDevice | None = None
        self._dirty = True
        self._lock = threading.Lock()
        self._rumble_test = (0, 0)
        self._rumble_stop_pending = False
        self._rumble_test_until = 0.0
        self._rainbow_phase = 0.0
        self._first_write_pending = True
        self._last_input_time = 0.0
        # pil uyarısı / koldan seçim / boşta kapatma / sese göre efekt
        self._battery_warned = 101
        self._blink_until = 0.0
        self._blink_color = (255, 110, 0)
        self._led_flash_until = 0.0
        self._led_flash = 0
        self._combo_prev = 0
        self._override_exe: str | None = None
        self._last_activity = time.monotonic()
        self._last_sticks = (128, 128, 128, 128)
        self._meter = PeakMeter()
        self._audio_level = 0.0
        self._audio_rumbling = False
        self.watcher = DeviceWatcher(self._on_device_found)
        self._connect_lock = threading.Lock()
        self._pending_info: DeviceInfo | None = None

        self._disconnected_internal.connect(self._handle_disconnect)

        self._flush_timer = QTimer(self)
        self._flush_timer.setInterval(16)
        self._flush_timer.timeout.connect(self._tick)
        self._flush_timer.start()

        self._auto_timer = QTimer(self)
        self._auto_timer.setInterval(1000)
        self._auto_timer.timeout.connect(self._auto_profile_tick)
        self._auto_timer.start()

        self._connect_timer = QTimer(self)
        self._connect_timer.setInterval(100)
        self._connect_timer.timeout.connect(self._maybe_connect)
        self._connect_timer.start()

        self.apply_profile(self.profile, save_active=False)
        self.watcher.start()

    # ------------------------------------------------------------------ cihaz
    def _on_device_found(self, info: DeviceInfo):
        # watcher iş parçacığından gelir; bağlantıyı Qt iş parçacığına ertele
        if self.device is not None and self.device.connected:
            return
        self._pending_info = info

    def _maybe_connect(self):
        info = self._pending_info
        if info is None or (self.device is not None and self.device.connected):
            return
        self._pending_info = None
        self.watcher.pause()
        dev = DualSenseDevice(info, on_input=self._on_input, on_disconnect=self._on_disconnect)
        try:
            dev.open()
        except Exception as e:  # noqa: BLE001
            self.log_message.emit(tr("Kol açılamadı: {}").format(e))
            self.watcher.resume()
            return
        self.device = dev
        self._last_activity = time.monotonic()
        self._battery_warned = 101
        self._first_write_pending = True
        self._dirty = True
        fw = dev.firmware.get("update_version")
        fw_txt = f" FW 0x{fw:04X}" if fw else ""
        self.log_message.emit(tr("Bağlandı: {}").format(info.label + fw_txt))
        self.device_connected.emit(info.label)

    def _on_disconnect(self, err):
        reason = str(err) if err else tr("bağlantı kapandı")
        self._disconnected_internal.emit(reason)

    def _handle_disconnect(self, reason: str):
        if self.device is not None:
            self.device.close()
            self.device = None
        self.log_message.emit(tr("Bağlantı koptu: {}").format(reason))
        self.device_disconnected.emit(reason)
        self.watcher.resume()

    def disconnect_device(self):
        if self.device is not None:
            self._handle_disconnect(tr("kullanıcı tarafından kapatıldı"))

    def _on_input(self, s: P.InputState):
        self._last_input_time = time.monotonic()

    def set_profile_attr(self, key: str, value) -> None:
        """Profildeki tek bir alanı UI iş parçacığından thread-safe değiştirir.

        Çıkış raporunu hazırlayan _push() ile aynı kilidi kullanır, böylece
        yarım güncellenmiş bir profil okunmaz.
        """
        with self._lock:
            setattr(self.profile, key, value)

    @property
    def last_state(self) -> P.InputState | None:
        return self.device.last_state if self.device else None

    @property
    def connected(self) -> bool:
        return self.device is not None and self.device.connected

    # ------------------------------------------------------------------ profil
    def update_outputs(self):
        """Profil alanlarından çıkış durumunu yeniden hesaplar (sinyal yaymaz)."""
        p = self.profile
        self.output.right_trigger = triggers.build_effect(p.right_trigger.mode, p.right_trigger.params)
        self.output.left_trigger = triggers.build_effect(p.left_trigger.mode, p.left_trigger.params)
        self.output.led_brightness = p.lightbar_brightness
        self.output.player_leds = p.player_leds
        self.output.player_led_fade = p.player_led_fade
        self.output.mic_led = p.mic_led
        self.output.mic_mute = p.mic_mute
        self._dirty = True

    def apply_profile(self, p: Profile, save_active: bool = True, from_auto: bool = False):
        self.profile = p
        self.update_outputs()
        if not from_auto:
            self._manual_profile_name = p.name
            self._auto_profile_name = None
            if save_active:
                self.store.settings.active_profile = p.name
                self.store.save_settings()
        self.profile_changed.emit(p.name)

    def refresh_from_profile(self):
        """UI profil nesnesini yerinde değiştirdiğinde çağrılır."""
        self.apply_profile(self.profile, save_active=False)

    def rename_profile(self, old: str, name: str) -> None:
        """Profilin adını değiştirir; serviste adıyla hatırlanan her yeri de günceller."""
        src = self.store.get(old)
        if src is None:
            return
        p = src.clone()
        p.name = name
        # save_profile eski adı silerken etkin profil ayarını başkasına kaydırır
        was_saved_active = self.store.settings.active_profile == old
        self.store.save_profile(p, old_name=old)
        if was_saved_active:
            self.store.settings.active_profile = name
            self.store.save_settings()
        if self.profile.name == old:
            self.profile.name = name
        if self._manual_profile_name == old:
            self._manual_profile_name = name
        if self._auto_profile_name == old:
            self._auto_profile_name = name
        self.profile_changed.emit(self.profile.name)

    def delete_profile(self, name: str) -> None:
        self.store.delete_profile(name)
        if self.profile.name == name:
            self.apply_profile(self.store.active.clone())
            return
        if self._manual_profile_name == name:
            # oyun profili açıkken silindi: çıkışta dönülecek profil kalsın
            self._manual_profile_name = self.store.active.name
        self.profile_changed.emit(self.profile.name)

    def set_trigger(self, side: str, mode: str, params: dict):
        tc = self.profile.left_trigger if side == "left" else self.profile.right_trigger
        tc.mode = mode
        tc.params = dict(params)
        eff = triggers.build_effect(mode, params)
        if side == "left":
            self.output.left_trigger = eff
        else:
            self.output.right_trigger = eff
        self._dirty = True

    def _auto_profile_tick(self):
        if not self.store.settings.auto_switch:
            return
        # Kendi penceremize bakılırken (ayar yapılırken) oyun profili korunur
        if foreground_is_self():
            return
        path = foreground_path()
        exe = os.path.basename(path)
        # bu oyunda koldan elle profil seçildiyse oyundan çıkana kadar karışma
        if self._override_exe is not None:
            if exe.lower() == self._override_exe:
                return
            self._override_exe = None
        match = self.store.find_for_exe(exe)
        if match is None and self.store.settings.auto_create_games:
            match = self._create_game_profile(path, exe)
        if match is not None:
            if match.name != self.profile.name:
                self._auto_profile_name = match.name
                match.exe_path, match.last_used = path, time.time()
                self.store.save_profile(match)
                self.apply_profile(match.clone(), from_auto=True)
                self.auto_profile_changed.emit(match.name)
                self.log_message.emit(tr("Otomatik profil: {}").format(f"{match.name} ({exe})"))
        elif self._auto_profile_name is not None:
            base = self.store.get(self._manual_profile_name)
            self._auto_profile_name = None
            if base is not None:
                self.apply_profile(base.clone(), save_active=False)
                self.auto_profile_changed.emit("")
                self.log_message.emit(tr("Profil geri alındı: {}").format(base.name))


    def _create_game_profile(self, path: str, exe: str) -> Profile | None:
        """Profili olmayan bir oyun öne geldiyse ona profil açar."""
        game = detect_game(path)
        if game is None:
            return None
        name, preset = game
        # Aynı ada gelen dosya adı çakışmasın diye büyük/küçük harf duyarsız ara
        probe = Profile(name=name).file_name.lower()
        p = next((x for x in self.store.profiles.values() if x.file_name.lower() == probe), None)
        if p is None:
            # elle seçilen profilin ışık/LED ayarları korunur
            base = self.store.get(self._manual_profile_name) or self.profile
            p = base.clone()
            p.name = name
            p.exe_names = []
            if preset is not None:
                p.left_trigger = TriggerConfig(preset.left[0], dict(preset.left[1]))
                p.right_trigger = TriggerConfig(preset.right[0], dict(preset.right[1]))
        p.exe_names.append(exe)
        self.store.save_profile(p)
        self.log_message.emit(tr("Yeni oyun profili oluşturuldu: {}").format(p.name))
        return p

    # -------------------------------------------------------------- titreşim
    def test_rumble(self, left: int, right: int, duration_ms: int = 600):
        self._rumble_test = (left, right)
        self._rumble_test_until = time.monotonic() + duration_ms / 1000.0
        self._push(force=True)

    def stop_rumble(self):
        self._rumble_test = (0, 0)
        self._rumble_test_until = 0.0
        self._rumble_stop_pending = True
        self._push(force=True)

    # ------------------------------------------------------- koldan seçim
    def cycle_profile(self, step: int) -> None:
        names = list(self.store.profiles)
        if len(names) < 2:
            return
        cur = names.index(self.profile.name) if self.profile.name in names else 0
        idx = (cur + step) % len(names)
        p = self.store.profiles[names[idx]].clone()
        exe = os.path.basename(foreground_path()).lower()
        if self._auto_profile_name is not None:
            # oyun içinde: seçim bu oyun boyunca geçerli, çıkınca eski profile dönülür
            self._override_exe = exe
            self._auto_profile_name = p.name
            self.apply_profile(p, from_auto=True)
        else:
            self._override_exe = exe
            self.apply_profile(p)
        # oyuncu LED'leri kaçıncı profil olduğunu kısaca gösterir (1-5)
        self._led_flash = P.PLAYER_LED_PATTERNS[idx % 5 + 1]
        self._led_flash_until = time.monotonic() + 2.0
        self._dirty = True
        self.combo_profile.emit(p.name)
        self.log_message.emit(tr("Koldan profil seçildi: {}").format(p.name))

    def _check_combo(self, s: P.InputState) -> None:
        now = 0
        if s.mic_btn:
            now = -1 if s.dpad_left else 1 if s.dpad_right else 0
        if now and now != self._combo_prev and self.store.settings.combo_switch:
            self.cycle_profile(now)
        self._combo_prev = now

    # ------------------------------------------------------- pil ve boşta
    def _check_battery(self, s: P.InputState) -> None:
        if s.charging or s.battery_full:
            self._battery_warned = 101
            if self._blink_until:
                self._blink_until = 0.0
                self._dirty = True      # ışık sönük anında kalmasın
            return
        if s.battery_percent > 25:
            self._battery_warned = 101
            return
        if not self.store.settings.low_battery_warn:
            return
        for level in (5, 15):       # kol pili %10'luk basamaklarla bildirir
            if s.battery_percent <= level < self._battery_warned:
                self._battery_warned = level
                self._blink_color = (255, 0, 0) if level == 5 else (255, 110, 0)
                self._blink_until = time.monotonic() + 6.0
                self.low_battery.emit(s.battery_percent)
                self.log_message.emit(tr("Kol pili azaldı: %{}").format(s.battery_percent))
                return

    def _is_active(self, s: P.InputState) -> bool:
        sticks = (s.lx, s.ly, s.rx, s.ry)
        moved = any(abs(a - b) > 12 for a, b in zip(sticks, self._last_sticks))
        if moved:
            self._last_sticks = sticks
        # kayan (drift) bir çubuk sabit durur: yalnızca belirgin itme ya da hareket sayılır
        return (moved or any(abs(v - 128) > 60 for v in sticks) or s.l2 > 20 or s.r2 > 20
                or bool(s.buttons_pressed()) or any(t.active for t in s.touch))

    def _check_idle(self, s: P.InputState) -> None:
        now = time.monotonic()
        if self._is_active(s):
            self._last_activity = now
            return
        minutes = self.store.settings.idle_off_minutes
        dev = self.device
        if minutes <= 0 or dev is None or not dev.is_bluetooth or s.charging:
            return
        if now - self._last_activity < minutes * 60:
            return
        self._last_activity = now          # başarısız olursa bir süre sonra yeniden dene
        if dev.mac and bluetooth.disconnect(dev.mac):
            self.log_message.emit(tr("Kol {} dakika boşta kaldı, Bluetooth bağlantısı kesildi").format(minutes))
        else:
            self.log_message.emit(tr("Boşta kapatma başarısız: Bluetooth bağlantısı kesilemedi"))

    # ------------------------------------------------------- sese göre efekt
    def _update_audio(self) -> None:
        st = self.store.settings
        if st.audio_mode == "off":
            if self._audio_level or self._audio_rumbling:
                self._audio_level = 0.0
                self._stop_audio_rumble()
                self._dirty = True
            return
        level = min(1.0, self._meter.peak() * max(0, st.audio_gain) / 100.0)
        level = max(level, self._audio_level * 0.85)       # hızlı yüksel, yumuşak in
        if level < 0.04:
            level = 0.0
        if abs(level - self._audio_level) > 0.01 or (level == 0.0 and self._audio_level):
            self._dirty = True
        self._audio_level = level
        if self._audio_rumbling and (level == 0.0 or st.audio_mode == "light"):
            self._stop_audio_rumble()

    def _stop_audio_rumble(self) -> None:
        if self._audio_rumbling:
            self._audio_rumbling = False
            self._rumble_stop_pending = True
            self._dirty = True

    # ------------------------------------------------------------------ çıkış
    def _compute_lightbar(self) -> tuple[int, int, int]:
        left = self._blink_until - time.monotonic()
        if left > 0:
            return self._blink_color if int(left * 3) % 2 else (0, 0, 0)
        color = self._base_lightbar()
        if self.store.settings.audio_mode in ("light", "both"):
            k = 0.12 + 0.88 * self._audio_level
            return tuple(int(c * k) for c in color)
        return color

    def _base_lightbar(self) -> tuple[int, int, int]:
        p = self.profile
        mode = p.lightbar_mode
        if mode == "off":
            return (0, 0, 0)
        if mode == "battery":
            st = self.last_state
            pct = st.battery_percent if st else 50
            if st and st.charging:
                return (255, 200, 0)
            if pct > 60:
                return (0, 220, 60)
            if pct > 30:
                return (255, 170, 0)
            return (255, 30, 30)
        if mode == "rainbow":
            speed = max(1, min(100, p.rainbow_speed)) / 100.0
            self._rainbow_phase = (self._rainbow_phase + 0.004 * speed * 3) % 1.0
            r, g, b = colorsys.hsv_to_rgb(self._rainbow_phase, 1.0, 1.0)
            return (int(r * 255), int(g * 255), int(b * 255))
        c = p.lightbar_color
        return (int(c[0]), int(c[1]), int(c[2]))

    def _tick(self):
        if not self.connected:
            return
        s = self.last_state
        if s is not None:
            self._check_combo(s)
            self._check_battery(s)
            self._check_idle(s)
            if not self.connected:
                return
        self._update_audio()
        now = time.monotonic()
        if self._blink_until:
            if now > self._blink_until:
                self._blink_until = 0.0
                self._dirty = True
            elif self._compute_lightbar() != self.output.lightbar:
                self._dirty = True
        if self._led_flash_until and now > self._led_flash_until:
            self._led_flash_until = 0.0
            self._dirty = True
        p = self.profile
        if p.lightbar_mode == "rainbow":
            self._dirty = True
        elif p.lightbar_mode == "battery":
            lb = self._compute_lightbar()
            if lb != self.output.lightbar:
                self._dirty = True
        if self._rumble_test_until and time.monotonic() > self._rumble_test_until:
            self._rumble_test = (0, 0)
            self._rumble_test_until = 0.0
            self._rumble_stop_pending = True
            self._dirty = True
        if self._dirty:
            self._push()

    def _push(self, force: bool = False):
        dev = self.device
        if dev is None or not dev.connected:
            return
        with self._lock:
            self.output.lightbar = self._compute_lightbar()
            tl, tr_ = self._rumble_test
            st = self.store.settings
            if not (tl or tr_) and st.audio_mode in ("rumble", "both") and self._audio_level > 0:
                tl = int(self._audio_level ** 2 * 210)
                tr_ = int(self._audio_level ** 2 * 90)
                self._audio_rumbling = True
            self.output.motor_left = tl
            self.output.motor_right = tr_
            self.output.player_leds = (self._led_flash if self._led_flash_until > time.monotonic()
                                       else self.profile.player_leds)
            # Motorlara yalnızca test sırasında (ve testi durdururken bir kez)
            # dokun; aksi halde oyunun kendi titreşimini sıfırlarız.
            self.output.rumble_control = bool(tl or tr_) or self._rumble_stop_pending
            if self._first_write_pending:
                # varsayılan mavi ışığı kapat ki renk komutları hemen etkili olsun
                self.output.lightbar_setup = P.LIGHTBAR_SETUP_LIGHT_OUT
            else:
                self.output.lightbar_setup = 0
            ok = dev.write_output(self.output)
            if ok and self._first_write_pending:
                self._first_write_pending = False
                # ikinci bir yazımla normal duruma geç
                self.output.lightbar_setup = 0
                dev.write_output(self.output)
            if ok:
                self._rumble_stop_pending = False
            self._dirty = not ok

    # ------------------------------------------------------------------ kapanış
    def shutdown(self):
        self._flush_timer.stop()
        self._auto_timer.stop()
        self._connect_timer.stop()
        self.watcher.stop()
        self._meter.close()
        if self.device is not None:
            try:
                # Kolu nötr duruma getir: tetikler kapalı, titreşim yok, ışık söndür
                self.output.left_trigger = triggers.off()
                self.output.right_trigger = triggers.off()
                self.output.motor_left = self.output.motor_right = 0
                self.device.write_output(self.output)
            except Exception:  # noqa: BLE001
                pass
            self.device.close()
            self.device = None
