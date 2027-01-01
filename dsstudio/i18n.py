"""Arayüz dili. Anahtar Türkçe metnin kendisidir; karşılığı yoksa Türkçesi gösterilir."""
from __future__ import annotations

_language = "tr"


def set_language(code: str) -> None:
    global _language
    _language = code if code in ("tr", "en") else "tr"


def tr(text: str) -> str:
    return EN.get(text, text) if _language == "en" else text


EN: dict[str, str] = {
    # -- menü, tepsi, ortak
    "Durum": "Status", "Işık ve LED": "Light and LED", "Adaptif tetikler": "Adaptive triggers",
    "Titreşim": "Vibration", "Çubuk testi": "Stick test", "Profiller": "Profiles", "Ayarlar": "Settings",
    "Hazır": "Ready", "Göster": "Show", "Çıkış": "Quit", "Profil": "Profile", "Etkin profil": "Active profile",
    "Oyunlar kolu olduğu gibi görür": "Games see the controller as it is",
    "DualSense bekleniyor": "Waiting for DualSense",
    "Arka planda çalışmaya devam ediyor. Çıkmak için tepsi simgesine sağ tıkla.":
        "Still running in the background. Right-click the tray icon to quit.",
    "şarj oluyor": "charging", "şarj oldu": "charged", "pil ile": "on battery",
    "Kol bağlandı: {}": "Controller connected: {}", "Kol pili azaldı: %{}": "Controller battery low: {}%",
    "Etkin profil: {}": "Active profile: {}",
    "{app} · {kind} · Pil %{pct} ({info})": "{app} · {kind} · Battery {pct}% ({info})",
    "Uygulama zaten çalışıyor (sistem tepsisine bak).": "The app is already running (check the system tray).",
    "Bağlı": "Connected", "Bağlı değil": "Not connected", "Kol aranıyor…": "Searching…",
    "Pil hatası": "Battery error", "Şarj oldu": "Charged", "Şarj oluyor": "Charging",
    "Pil ile çalışıyor": "On battery", "Pil bilgisi yok": "No battery data",
    "Işık çubuğu rengi": "Light bar colour",
    "Kol bağlı değil. PS tuşuna bas ya da USB ile tak.": "No controller. Press PS or plug it in with USB.",
    "Sol çubuk {lx}, {ly}      Sağ çubuk {rx}, {ry}": "Left stick {lx}, {ly}      Right stick {rx}, {ry}",
    # -- servis günlüğü
    "Kol açılamadı: {}": "Could not open the controller: {}", "Bağlandı: {}": "Connected: {}",
    "bağlantı kapandı": "connection closed", "Bağlantı koptu: {}": "Disconnected: {}",
    "kullanıcı tarafından kapatıldı": "closed by user", "Otomatik profil: {}": "Auto profile: {}",
    "Profil geri alındı: {}": "Profile restored: {}", "Yeni oyun profili oluşturuldu: {}": "New game profile: {}",
    "Koldan profil seçildi: {}": "Profile picked on controller: {}",
    "Kol {} dakika boşta kaldı, Bluetooth bağlantısı kesildi":
        "Controller idle for {} minutes, Bluetooth disconnected",
    "Boşta kapatma başarısız: Bluetooth bağlantısı kesilemedi": "Idle power-off failed: could not disconnect",
    # -- durum sayfası
    "Kolun bağlantı durumu, pil seviyesi ve canlı giriş verileri.":
        "Connection, battery level and live input data.",
    "Bağlantı": "Connection", "Bağlantıyı kes": "Disconnect",
    "Kol görünmüyorsa PS tuşuna basarak uyandır ya da USB ile bağla. Bluetooth için Windows ayarlarından "
    "'DualSense Wireless Controller' olarak eşleştir.":
        "If the controller does not show up, press PS to wake it or connect with USB. For Bluetooth, pair it "
        "as 'DualSense Wireless Controller' in Windows settings.",
    "Canlı görünüm": "Live view", "Önden görünüş": "Front view",
    "Sensörler ve dokunmatik yüzey": "Sensors and touchpad", "Dokunma: -": "Touch: -", "Dokunma: ": "Touch: ",
    "Tetik efekt durumu: -": "Trigger effect state: -",
    "Tetik efekt durumu: L2 0x{l:02X}  R2 0x{r:02X}": "Trigger effect state: L2 0x{l:02X}  R2 0x{r:02X}",
    "Pil": "Battery", "Yazılım": "Firmware", "Rapor hızı": "Report rate", "Ses": "Audio",
    "Jir X": "Gyro X", "Jir Y": "Gyro Y", "Jir Z": "Gyro Z", "İvm X": "Acc X", "İvm Y": "Acc Y", "İvm Z": "Acc Z",
    "Sürükle: döndür · Tekerlek: yakınlaştır": "Drag: rotate · Wheel: zoom",
    "Sürükle: döndür · Tekerlek: yakınlaştır · Çift tık: önden görünüş":
        "Drag: rotate · Wheel: zoom · Double-click: front view",
    "L2 %{l2}   R2 %{r2}   ·   Sol çubuk {lx}, {ly}   Sağ çubuk {rx}, {ry}":
        "L2 {l2}%   R2 {r2}%   ·   Left stick {lx}, {ly}   Right stick {rx}, {ry}",
    "Pil hatası / anormal sıcaklık": "Battery error / abnormal temperature", "Dolu": "Full",
    "Kulaklık": "Headphones", "Mikrofon": "Microphone", "(sessiz)": "(muted)", "Yok": "None",
    # -- ışık
    "Işık çubuğu rengi, parlaklık, oyuncu LED'leri ve mikrofon LED'i.":
        "Light bar colour, brightness, player LEDs and microphone LED.",
    "Işık çubuğu": "Light bar", "Kırmızı": "Red", "Yeşil": "Green", "Mavi": "Blue",
    "Gökkuşağı hızı": "Rainbow speed", "Oyuncu LED'leri": "Player LEDs", "Yumuşak geçiş (fade)": "Fade",
    "Mikrofonu sustur": "Mute microphone", "Sabit renk": "Solid colour",
    "Pil seviyesi (yeşil → kırmızı)": "Battery level (green → red)", "Gökkuşağı": "Rainbow", "Kapalı": "Off",
    "Renk": "Colour", "Parlaklık": "Brightness", "Yüksek": "High", "Orta": "Medium", "Düşük": "Low",
    "Hepsi": "All", "Mikrofon LED'i": "Microphone LED", "Açık": "On", "Yanıp sönen": "Blinking",
    # -- tetik sayfası
    "L2 ve R2 için direnç, silah tetiği, titreşim gibi efektler. Değişiklikler anında kola uygulanır; "
    "kalıcı olması için profili kaydet.":
        "Resistance, weapon trigger, vibration and other effects for L2 and R2. Changes apply immediately; "
        "save the profile to keep them.",
    "Seç…": "Pick…", "Diğer tetiğe kopyala": "Copy to other trigger", "Oyuna göre hazır ayar": "Game presets",
    "Oyun seç…": "Pick a game…", "İki tetiğe uygula": "Apply to both", "Oyun profili oluştur": "Create game profile",
    "Bu ayarlarla, oyunun exe'sine bağlı bir profil kaydeder. Oyun öne geçince profil otomatik etkinleşir.":
        "Saves a profile with these settings, linked to the game's exe. It activates when the game is in front.",
    "L2 (Sol tetik)": "L2 (left trigger)", "R2 (Sağ tetik)": "R2 (right trigger)",
    "İpucu: Konum değerleri 0-9 arasında tetik yolunu temsil eder (0 = en üst). Kuvvet 0-8 arasıdır. Oyun "
    "kendi tetik efektlerini gönderiyorsa (ör. Sony'nin PC oyunları, Cyberpunk 2077) oyunun efektleri "
    "geçerli olur; oyun ön ayarları en çok tetik desteği olmayan oyunlarda işe yarar.":
        "Tip: positions 0-9 cover the trigger travel (0 = top). Force is 0-8. If a game sends its own trigger "
        "effects (Sony's PC games, Cyberpunk 2077) those win; presets help most in games without support.",
    " (exe'yi Profiller sayfasından ekle)": " (add the exe on the Profiles page)",
    "Hazır ayar": "Preset", "Mod": "Mode", "Tetik değeri": "Trigger value", "Oyun": "Game",
    "Oyun profili": "Game profile", "durum 0x{:02X}": "state 0x{:02X}",
    "{} oyun için önerilen L2/R2 ayarı. Seçtiğin ayarları aşağıdan ince ayar yapabilirsin.":
        "Suggested L2/R2 settings for {} games. You can fine-tune them below.",
    "Uygulandı: {}": "Applied: {}", "Profil kaydedildi: {}": "Profile saved: {}",
    "'{}' profili zaten var. Tetik ayarları güncellensin mi?": "Profile '{}' exists. Update its triggers?",
    "Bayt {}": "Byte {}", "Bölge {}": "Zone {}",
    "serbest": "released", "tam basılı": "fully pressed", "Bu modun önizlemesi yok": "No preview for this mode",
    # -- titreşim ve ses
    "Kolun motorlarını test et. Oyun içi titreşimi oyun doğrudan kola gönderir.":
        "Test the motors. In-game vibration is sent to the controller by the game itself.",
    "Motor testi": "Motor test", "Sol motor (güçlü)": "Left motor (strong)", "Sağ motor (hafif)": "Right motor (light)",
    "Kısa test (0.6 s)": "Short test (0.6 s)", "Uzun test (3 s)": "Long test (3 s)", "Durdur": "Stop",
    "Kaydırıcıyı sürüklerken canlı titreştir": "Vibrate while dragging a slider",
    "Uygulama motorlara yalnızca test sırasında dokunur; oyunun kendi titreşimini ezmez. Yeni yazılımlı "
    "kollarda 'gelişmiş titreşim' (v2) otomatik kullanılır.":
        "The app only touches the motors during a test and does not override game vibration. Newer firmware "
        "uses improved vibration (v2) automatically.",
    "Sese göre efekt": "Sound reactive", "Duyarlılık": "Sensitivity", "Efekt": "Effect", "Işık": "Light",
    "Titreşim ve ışık": "Vibration and light",
    "Bilgisayarın ses çıkışının seviyesine göre titretir ya da ışığı parlatır. Ses kaydedilmez. Titreşim "
    "açıkken oyunun kendi titreşimini ezer; ışık seçiliyse parlaklık sesle değişir.":
        "Vibrates or lights up with the level of the PC's audio output. Nothing is recorded. Vibration "
        "overrides the game's own vibration while on; light brightness follows the sound.",
    # -- çubuk testi
    "Çubukları birkaç tur çevirince dış sınır ve dairesellik görünür. Bu ekran yalnızca gösterir; oyundaki "
    "kaymayı değiştirmez.":
        "Rotate the sticks a few times to see the outer range and circularity. This screen only shows; it "
        "does not change drift in games.",
    "Sol çubuk": "Left stick", "Sağ çubuk": "Right stick", "Kaymayı ölç": "Measure drift", "Sıfırla": "Reset",
    "Ölçerken çubuklara dokunma.": "Don't touch the sticks while measuring.",
    "Kol bağlı değil.": "No controller.", "Ölçülüyor…": "Measuring…",
    "Konum: x {x}  y {y}": "Position: x {x}  y {y}", "Dairesellik hatası: %{}": "Circularity error: {}%",
    "Dairesellik için çubuğu tam tur çevir": "Rotate a full circle to measure circularity",
    "normal": "normal", "hafif kayma": "slight drift", "belirgin kayma": "clear drift",
    # -- profiller
    "Ayar setlerini profil olarak kaydet. Bir profile oyun exe'si bağlarsan oyun öne geçtiğinde otomatik "
    "olarak o profil uygulanır.":
        "Save settings as profiles. Link a game's exe to a profile and it applies when the game is in front.",
    "Etkinleştir": "Activate", "Mevcut ayarları kaydet": "Save current settings",
    "Otomatik profil (oyuna göre)": "Auto profile (per game)",
    "Ön plandaki uygulamaya göre profili otomatik değiştir": "Switch profile with the app in front",
    "Yeni oyun açılınca profilini kendiliğinden oluştur": "Create a profile for new games automatically",
    "Hazır listedeki oyunlar önerilen tetik ayarıyla, Steam / Epic / Xbox / GOG / EA / Ubisoft klasöründen "
    "açılan diğer oyunlar mevcut ayarlarınla kaydedilir.":
        "Listed games get suggested triggers; other games from Steam / Epic / Xbox / GOG / EA / Ubisoft "
        "folders are saved with your current settings.",
    "Çalışan uygulamadan ekle": "Add from running apps", "Elle ekle": "Add manually", "Kaldır": "Remove",
    "Örnek: 'eldenring.exe', 'cs2.exe'. Oyun kapanınca elle seçtiğin profile geri dönülür.":
        "Example: 'eldenring.exe', 'cs2.exe'. When the game closes, your chosen profile returns.",
    "Yeni profil": "New profile", "Profil adı:": "Profile name:", "Profili kopyala": "Duplicate profile",
    "Yeni ad:": "New name:", "Yeniden adlandır": "Rename", "Uygulama ekle": "Add application",
    "Exe adı (ör. oyun.exe):": "Exe name (e.g. game.exe):", "Yeni": "New", "Kopyala": "Duplicate", "Sil": "Delete",
    "Dışa aktar": "Export", "İçe aktar": "Import",
    "Seçili profile bağlı uygulamalar (exe adı):": "Apps linked to the selected profile (exe name):",
    "Profili dışa aktar": "Export profile", "Profili içe aktar": "Import profile",
    "Profil dosyası (*.json)": "Profile file (*.json)", "Bu adda bir profil zaten var.": "That name is taken.",
    "Uygulama": "Application", "Çalışan uygulama listesi alınamadı.": "Could not list running apps.",
    "Önce oyunu başlat, sonra listeden seç:": "Start the game first, then pick it:", " (kopya)": " (copy)",
    "Dışa aktarıldı: {}": "Exported: {}", "İçe aktarıldı: {}": "Imported: {}", "Son oynama: {}": "Last played: {}",
    "Dışa aktarılamadı: {}": "Export failed: {}", "İçe aktarılamadı: {}": "Import failed: {}",
    "Profil etkinleştirildi: {}": "Profile activated: {}", "Kaydedildi: {}": "Saved: {}",
    "'{}' profili silinsin mi?": "Delete profile '{}'?",
    "dosya çok büyük": "file is too large", "DualSensePilot profil dosyası değil": "not a DualSensePilot profile",
    # -- ayarlar
    "Uygulama davranışı ve bilgi.": "App behaviour and information.", "Genel": "General",
    "Kapatınca sistem tepsisine küçült": "Minimise to tray on close", "Küçültülmüş başlat": "Start minimised",
    "Windows ile başlat": "Start with Windows", "Profil klasörünü aç": "Open profile folder", "Kol": "Controller",
    "Pil azalınca uyar (bildirim ve yanıp sönen ışık)": "Warn on low battery (notification and blinking light)",
    "Koldan profil değiştir: mikrofon tuşu + yön tuşu sol / sağ":
        "Switch profiles on the controller: mute button + D-pad left / right",
    "Oyuncu LED'leri seçilen profilin sırasını kısaca gösterir. Yön tuşu basışı oyuna da gider.":
        "Player LEDs briefly show the profile number. The D-pad press also reaches the game.",
    "Boşta kalınca kolu kapat (yalnızca Bluetooth)": "Turn off when idle (Bluetooth only)",
    "{} dakika": "{} minutes", "Güncellemeler": "Updates",
    "Açılışta yeni sürümü denetle": "Check for updates at startup", "Şimdi denetle": "Check now",
    "Denetim yalnızca GitHub'daki sürümler sayfasına bakar; kişisel veri gönderilmez. Güncelleme indirilince "
    "SHA-256 özeti doğrulanır, sonra kurulur ve uygulama yeniden açılır.":
        "The check only looks at the GitHub releases page; no personal data is sent. The download's SHA-256 "
        "is verified before it is installed and the app restarts.",
    "Hakkında": "About", "Günlük": "Log", "Kurulu sürüm: v{}": "Installed version: v{}",
    "Kurulu sürüm: v{} · {}": "Installed version: v{} · {}", "Ayar klasörü: {}": "Settings folder: {}",
    "Protokol referansları: Linux hid-playstation, pydualsense, DS4Windows, Nielk1 TriggerEffectGenerator (MIT)."
    "\nKol Windows'a olduğu gibi görünür; sanal kol/sürücü kullanılmaz.\nİnternet yalnızca güncelleme "
    "denetimi için kullanılır (kapatılabilir).":
        "Protocol references: Linux hid-playstation, pydualsense, DS4Windows, Nielk1 TriggerEffectGenerator "
        "(MIT).\nWindows sees the controller as it is; no virtual pad or driver is used.\nThe internet is only "
        "used for the update check (can be turned off).",
    "Başlangıç ayarı değiştirilemedi: {}": "Could not change the startup setting: {}",
    # -- güncelleme
    "Güncelleme": "Update", "Güncelleme var": "Update available", "Sonra": "Later", "İptal": "Cancel",
    "Güncellemeler denetleniyor…": "Checking for updates…", "Güncelleme indiriliyor…": "Downloading update…",
    "Kurulum başlatıldı, uygulama kapanıyor…": "Installer started, closing…",
    "En yeni sürüm kullanılıyor.": "You have the latest version.", "Şimdi güncelle": "Update now",
    "Sürümler sayfasını aç": "Open releases page", "Bu sürümü atla": "Skip this version",
    "Yeni sürüm var: v{}": "New version available: v{}", "Denetlenemedi: {}": "Check failed: {}",
    "DualSensePilot v{new} hazır (şu an v{cur}).\n\nŞimdi güncellersen kurulum dosyası indirilir, doğrulanır "
    "ve kurulur; uygulama kapanıp yeni sürümle yeniden açılır. Profillerin korunur.":
        "DualSensePilot v{new} is ready (you have v{cur}).\n\nUpdating now downloads, verifies and installs it; "
        "the app closes and reopens. Your profiles are kept.",
    "DualSensePilot v{new} hazır (şu an v{cur}).\n\nKaynaktan çalıştırıyorsun; yeni sürümü sürümler "
    "sayfasından indirebilirsin.":
        "DualSensePilot v{new} is ready (you have v{cur}).\n\nYou are running from source; download it from the "
        "releases page.",
    "Güncellemeler denetlenemedi.\n\n{}": "Could not check for updates.\n\n{}",
    "En yeni sürümü kullanıyorsun (v{}).": "You have the latest version (v{}).",
    "GitHub'a ulaşılamadı: {}": "Could not reach GitHub: {}", "İndirme başarısız: {}": "Download failed: {}",
    "Bu sürümde kurulum dosyası bulunamadı.": "This release has no installer.",
    "Beklenmeyen indirme adresi.": "Unexpected download address.",
    "Sürümün SHA-256 özeti yok; güvenlik için indirilmedi.": "No SHA-256 for this release; not downloaded.",
    "İndirilen dosyanın SHA-256 özeti tutmuyor; kurulum yapılmadı.": "SHA-256 mismatch; not installed.",
    "Kurulum başlatılamadı (izin verilmemiş olabilir).": "Could not start the installer (permission denied?).",
    "İndirme iptal edildi.": "Download cancelled.",
}

from .i18n_triggers import EN_TRIGGERS  # noqa: E402

EN.update(EN_TRIGGERS)
