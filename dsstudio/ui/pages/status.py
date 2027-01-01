from __future__ import annotations

from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QProgressBar, QPushButton, QVBoxLayout, QWidget

from ...i18n import tr
from ...core import protocol as P
from ..pad3d.view import Pad3DView
from ..widgets import AxisBar, Badge, Card, ControllerView
from .base import PageBase


class StatusPage(PageBase):
    title = "Durum"
    subtitle = "Kolun bağlantı durumu, pil seviyesi ve canlı giriş verileri."

    def build(self):
        row = QHBoxLayout()
        row.setSpacing(14)

        conn = Card(tr("Bağlantı"))
        self.badge = Badge(tr("Bağlı değil"), "off")
        g = QGridLayout()
        g.setHorizontalSpacing(14)
        g.setVerticalSpacing(6)
        self.lbl_transport = QLabel("-")
        self.lbl_fw = QLabel("-")
        self.lbl_mac = QLabel("-")
        self.lbl_rate = QLabel("-")
        self.lbl_audio = QLabel("-")
        self.battery = QProgressBar()
        self.battery.setRange(0, 100)
        self.battery.setFormat("%p%")
        self.lbl_charge = QLabel("")
        self.lbl_charge.setObjectName("muted")
        rows = [(tr("Durum"), self.badge), (tr("Bağlantı"), self.lbl_transport), (tr("Pil"), self.battery),
                ("", self.lbl_charge), (tr("Yazılım"), self.lbl_fw), ("MAC", self.lbl_mac),
                (tr("Rapor hızı"), self.lbl_rate), (tr("Ses"), self.lbl_audio)]
        for i, (k, w) in enumerate(rows):
            lab = QLabel(k)
            lab.setObjectName("muted")
            g.addWidget(lab, i, 0)
            g.addWidget(w, i, 1)
        g.setColumnStretch(1, 1)
        conn.add_layout(g)
        btns = QHBoxLayout()
        self.btn_disconnect = QPushButton(tr("Bağlantıyı kes"))
        self.btn_disconnect.clicked.connect(self.service.disconnect_device)
        btns.addWidget(self.btn_disconnect)
        btns.addStretch(1)
        conn.add_layout(btns)
        hint = QLabel(tr("Kol görünmüyorsa PS tuşuna basarak uyandır ya da USB ile bağla. "
                      "Bluetooth için Windows ayarlarından 'DualSense Wireless Controller' olarak eşleştir."))
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        conn.add(hint)
        conn.body.addStretch(1)
        conn.setMaximumWidth(380)
        row.addWidget(conn)

        view = Card(tr("Canlı görünüm"))
        self.view = Pad3DView()
        self.view.failed.connect(self._use_flat_view)
        view.add(self.view)
        self.view_card = view
        foot = QHBoxLayout()
        self.lbl_values = QLabel("")
        self.lbl_values.setObjectName("muted")
        foot.addWidget(self.lbl_values, 1)
        self.btn_front = QPushButton(tr("Önden görünüş"))
        self.btn_front.clicked.connect(self.view.reset_view)
        foot.addWidget(self.btn_front)
        view.add_layout(foot)
        row.addWidget(view, 1)
        self.content.addLayout(row)

        sens = Card(tr("Sensörler ve dokunmatik yüzey"))
        sg = QGridLayout()
        sg.setHorizontalSpacing(24)
        self.gyro = [AxisBar(tr("Jir X")), AxisBar(tr("Jir Y")), AxisBar(tr("Jir Z"))]
        self.acc = [AxisBar(tr("İvm X")), AxisBar(tr("İvm Y")), AxisBar(tr("İvm Z"))]
        for i, a in enumerate(self.gyro):
            sg.addWidget(a, i, 0)
        for i, a in enumerate(self.acc):
            sg.addWidget(a, i, 1)
        self.lbl_touch = QLabel(tr("Dokunma: -"))
        self.lbl_touch.setObjectName("muted")
        self.lbl_trig = QLabel(tr("Tetik efekt durumu: -"))
        self.lbl_trig.setObjectName("muted")
        sg.addWidget(self.lbl_touch, 3, 0)
        sg.addWidget(self.lbl_trig, 3, 1)
        sg.setColumnStretch(0, 1)
        sg.setColumnStretch(1, 1)
        sens.add_layout(sg)
        self.content.addWidget(sens)

        self.service.device_connected.connect(self._on_connected)
        self.service.device_disconnected.connect(self._on_disconnected)
        self._on_disconnected("")

    def _use_flat_view(self):
        """OpenGL açılamazsa (ör. uzak masaüstü) düz çizime dönülür."""
        old, self.view = self.view, ControllerView()
        self.view_card.body.replaceWidget(old, self.view)
        old.deleteLater()
        self.btn_front.hide()
        self.lbl_values.hide()

    def _on_connected(self, label: str):
        self.badge.setText(tr("Bağlı"))
        self.badge.setKind("ok")
        self.btn_disconnect.setEnabled(True)
        dev = self.service.device
        if dev:
            self.lbl_transport.setText("Bluetooth" if dev.is_bluetooth else "USB")
            fw = dev.firmware
            if fw.get("update_version"):
                self.lbl_fw.setText(f"0x{fw['update_version']:04X}  ({fw.get('build_date', '')})")
            else:
                self.lbl_fw.setText("-")
            self.lbl_mac.setText(dev.mac or "-")

    def _on_disconnected(self, reason: str):
        self.badge.setText(tr("Bağlı değil"))
        self.badge.setKind("off")
        self.btn_disconnect.setEnabled(False)
        self.lbl_transport.setText("-")
        self.lbl_fw.setText("-")
        self.lbl_mac.setText("-")
        self.lbl_rate.setText("-")
        self.lbl_audio.setText("-")
        self.battery.setValue(0)
        self.lbl_charge.setText("")
        self.view.set_state(None, self.service.output.lightbar)

    def update_live(self):
        dev = self.service.device
        s = self.service.last_state
        self.view.set_state(s, self.service.output.lightbar)
        if dev is None or s is None:
            self.lbl_values.setText(tr("Sürükle: döndür · Tekerlek: yakınlaştır"))
            return
        self.lbl_values.setText(tr("L2 %{l2}   R2 %{r2}   ·   Sol çubuk {lx}, {ly}   Sağ çubuk {rx}, {ry}").format(
            l2=s.l2 * 100 // 255, r2=s.r2 * 100 // 255, lx=s.lx, ly=s.ly, rx=s.rx, ry=s.ry))
        self.lbl_transport.setText("Bluetooth" if dev.is_bluetooth else "USB")
        self.battery.setValue(s.battery_percent)
        if s.battery_error:
            self.lbl_charge.setText(tr("Pil hatası / anormal sıcaklık"))
        elif s.battery_full:
            self.lbl_charge.setText(tr("Dolu"))
        elif s.charging:
            self.lbl_charge.setText(tr("Şarj oluyor"))
        else:
            self.lbl_charge.setText(tr("Pil ile çalışıyor"))
        self.lbl_rate.setText(f"{dev.report_rate:.0f} Hz")
        audio = []
        if s.headphones:
            audio.append(tr("Kulaklık"))
        if s.mic:
            audio.append(tr("Mikrofon"))
        if s.mic_muted:
            audio.append(tr("(sessiz)"))
        self.lbl_audio.setText(" ".join(audio) if audio else tr("Yok"))
        for i in range(3):
            self.gyro[i].set(s.gyro[i] / 32768.0 * 4)
            self.acc[i].set(s.accel[i] / P.ACC_RES_PER_G / 2)
        pts = [f"#{t.id} ({t.x},{t.y})" for t in s.touch if t.active]
        self.lbl_touch.setText(tr("Dokunma: ") + (", ".join(pts) if pts else "-"))
        self.lbl_trig.setText(tr("Tetik efekt durumu: L2 0x{l:02X}  R2 0x{r:02X}").format(l=s.l2_feedback, r=s.r2_feedback))
