# DualSensePilot

PS5 DualSense kolunu Windows'ta özelleştirmek için DualSenseX / DSX benzeri, açık kaynak bir masaüstü uygulaması.
*(EN: open-source Windows app to customize the PS5 DualSense — adaptive triggers with per-game presets, lightbar, LEDs, stick test, profiles. No virtual controller, no drivers. UI in Turkish or English.)*

![Durum sayfası](docs/screenshots/durum.png)

## İndir ve kur

1. [**Releases**](../../releases/latest) sayfasından `DualSensePilot_Setup.exe` dosyasını indir.
2. Çalıştır. Sihirbaz sana **kurulum klasörünü seçtirir** (varsayılan `C:\Program Files\DualSensePilot`). "Yalnızca benim için" seçersen yönetici izni de istemez.
3. Kurulum bitince uygulamayı başlat, kolu USB ile tak ya da Bluetooth ile eşleştir. Hepsi bu.
4. Sonraki sürümler uygulamanın içinden gelir (v1.0.3 ve sonrası): yeni sürüm çıkınca "Şimdi güncelle" demen yeterli.

> Windows "Bilinmeyen yayıncı / SmartScreen" uyarısı gösterebilir: kurulum dosyası dijital olarak **imzalı değil** (kod imzalama sertifikası ücretli). Kaynak kodun tamamı bu depoda; aşağıdaki "Kurmadan önce incele" bölümünden neyi kurduğunu doğrulayabilirsin.

## Kol oyunlara nasıl görünür?

**Olduğu gibi.** Uygulama sanal kol oluşturmaz, sürücü kurmaz. PS5 kolu takılıysa Windows ve oyunlar onu **DualSense**, PS4 kolu takılıysa **DualShock 4** olarak görür. DualSensePilot yalnızca DualSense'e tetik, ışık ve LED ayarlarını gönderir.

- DualSense'i doğrudan destekleyen oyunlar (çoğu yeni PC oyunu) kolu PlayStation kolu olarak tanır, tuş simgeleri de PlayStation olur.
- Steam oyunlarında Steam Input kolu zaten tanır.
- PlayStation kolunu hiç tanımayan eski oyunlar için Steam'e "Steam dışı oyun" olarak ekleyip Steam Input ile oynayabilirsin.

## Kurmadan önce incele

| Soru | Cevap |
|---|---|
| **Ne yüklenir?** | Yalnızca uygulamanın kendisi ([PyInstaller](https://pyinstaller.org) ile paketlenmiş bu depodaki kod). Sürücü, servis ya da arka plan hizmeti yok. |
| **Neden yönetici izni (UAC)?** | Yalnızca `Program Files` altına kurmak için. Kurulumun başında "Yalnızca benim için" seçersen hiç istemez. |
| **İnternet kullanır mı?** | **Yalnızca güncelleme denetimi için.** Açılışta GitHub'ın herkese açık API'sinden son sürümü okur (`api.github.com`); kişisel veri ya da telemetri göndermez. Ayarlar → "Açılışta yeni sürümü denetle" kapatılırsa hiç bağlanmaz. Ağ kodunun tamamı [`dsstudio/core/updater.py`](dsstudio/core/updater.py) içinde. |
| **Ne okur/yazar?** | Kolla USB/Bluetooth HID üzerinden konuşur. Ayarlarını `%APPDATA%\DualSensePilot` altına yazar; profil dışa aktarırken yalnızca senin seçtiğin dosyayı yazar. "Sese göre efekt" açıksa ses çıkışının yalnızca seviyesini okur, ses kaydetmez. |
| **Başka program çalıştırır mı?** | Windows'un `tasklist` komutunu (çalışan exe adlarını listelemek için, profil eklerken). Oyuna özel profil için ön plandaki pencerenin exe **adına** bakar; hiçbir yere göndermez. Güncellemeyi onaylarsan indirilen ve SHA-256'sı doğrulanan kurulum dosyasını çalıştırır. |
| **Kaldırma** | Ayarlar → Uygulamalar → DualSensePilot. Geride sürücü kalmaz. |

**Kurulum dosyasını doğrula:** indirdikten sonra PowerShell'de

```powershell
Get-FileHash .\DualSensePilot_Setup.exe -Algorithm SHA256
```

çıktısı release sayfasındaki SHA-256 ile aynı olmalı.

**Kendin derle (tercih edersen hiç hazır exe kullanma):** [Tek EXE üretmek](#tek-exe-üretmek) bölümüne bak; depoyu klonlayıp `kur.bat` ve `build.bat` çalıştırman yeterli.

## Ekran görüntüleri

| Adaptif tetikler | Işık ve LED | Titreşim |
|---|---|---|
| ![](docs/screenshots/adaptif-tetikler.png) | ![](docs/screenshots/isik-led.png) | ![](docs/screenshots/titresim.png) |

## Neler yapar?

| Özellik | Açıklama |
|---|---|
| **Adaptif tetikler** | L2/R2 için 14 efekt modu: direnç, silah tetiği, titreşim, yay, dörtnala, makine, bölgesel efektler ve ham bayt modu. Gruplu 46 hazır ayar (silahlar, araçlar, dokular) ve **29 oyun için önerilen L2/R2 ayarı**; tek tıkla oyunun exe'sine bağlı profil. |
| **Işık çubuğu** | Sabit renk, pil seviyesine göre renk, gökkuşağı ya da kapalı. 3 parlaklık kademesi. |
| **LED'ler** | 5 oyuncu LED'i tek tek, fade seçeneği; mikrofon LED'i (kapalı/açık/yanıp sönen) ve mikrofon susturma. |
| **Titreşim** | Motor testi. Uygulama motorlara yalnızca test sırasında dokunur, oyunun titreşimini ezmez. Yeni yazılımlı kollarda gelişmiş titreşim otomatik. |
| **Profiller** | Sınırsız profil; oyun öne geçtiğinde otomatik uygulanır, profili olmayan oyunlar için kendiliğinden oluşturulur. Oyun simgeli liste, son oynanan üstte; dosyaya dışa/içe aktarma. Sol menüden ve sistem tepsisinden hızlı seçim. |
| **Çubuk testi** | Kayma ölçümü ve dairesellik. Yalnızca gösterir, oyundaki girişi değiştirmez. |
| **Koldan kontrol** | Mikrofon tuşu + yön tuşu sol/sağ ile profil değiştirme; pil azalınca bildirim ve yanıp sönen ışık; Bluetooth'ta boşta kalan kolu kapatma (varsayılan kapalı). |
| **Sese göre efekt** | Bilgisayarın ses seviyesine göre titreşim ve/veya ışık (varsayılan kapalı; açıkken oyunun titreşimini ezer). |
| **Dil** | Türkçe ve İngilizce (Ayarlar → Dil / Language, yeniden başlatınca geçerli). |
| **Güncelleme** | Yeni sürüm çıkınca haber verir; onaylarsan indirir, SHA-256 ile doğrular, kurar ve yeniden açar. Profiller korunur. Ayarlar'dan kapatılabilir. |
| **Durum** | Pil, şarj, yazılım sürümü, MAC, rapor hızı, fareyle döndürülebilen 3B kol üzerinde canlı tuş/çubuk/tetik görünümü, jiroskop ve dokunmatik yüzey. |

USB ve Bluetooth bağlantılarının ikisi de desteklenir (Bluetooth'ta CRC'li tam rapor modu kullanılır).

## Kullanım

1. Kolu USB ile tak **ya da** Bluetooth ile eşleştir (Windows Ayarlar → Bluetooth → "DualSense Wireless Controller"). Kol kapalıysa PS tuşuna bas.
2. Uygulama kolu otomatik bulur; sol üstte "Bağlı" yazar.
3. **Işık ve LED**, **Adaptif tetikler**, **Titreşim** sayfalarındaki her değişiklik anında kola gider.
4. Beğendiğin ayarları **Profiller → Mevcut ayarları kaydet** ile kaydet.
5. Oyuna özel profil: listede olan oyunlar için **Adaptif tetikler → Oyun profili oluştur** yeterli. Diğerleri için Profiller sayfasında profili seç → "Çalışan uygulamadan ekle" → oyunun exe'sini seç → "Ön plandaki uygulamaya göre profili otomatik değiştir" işaretle.

Kapatınca uygulama sistem tepsisinde çalışmaya devam eder (Ayarlar'dan değiştirilebilir). "Windows ile başlat" seçeneği de Ayarlar'da.

## Oyuna göre tetik ayarları

**Adaptif tetikler** sayfasının üstünde bir oyun seç:

- **İki tetiğe uygula**: önerilen L2 ve R2 efektini hemen kola gönderir; altta ince ayar yapabilirsin.
- **Oyun profili oluştur**: bu ayarlarla oyunun adını taşıyan bir profil kaydeder ve oyunun exe'sini bağlar. Oyun öne geçince profil otomatik etkinleşir.

| Tür | Oyunlar |
|---|---|
| Yarış | Forza Horizon 5, Forza Horizon 6, Forza Motorsport, Assetto Corsa Competizione, Assetto Corsa, BeamNG.drive, Need for Speed Unbound, Euro Truck Simulator 2, American Truck Simulator, Rocket League |
| Nişancı | Call of Duty (BO6 / BO7 / Warzone), Battlefield 6, Battlefield 2042, Apex Legends, Fortnite, Overwatch 2, PUBG: Battlegrounds, Destiny 2, Helldivers 2 |
| Aksiyon | GTA V, Red Dead Redemption 2, Elden Ring, Elden Ring Nightreign, Black Myth: Wukong, Monster Hunter Wilds, Skyrim (yay odaklı), Kingdom Come: Deliverance II |
| Spor | EA SPORTS FC 25 / 26, EA SPORTS FC 27 |

Ayarlar türe göre seçildi: yarış oyunlarında fren derine bastıkça sertleşir, gaz hafif kalır. Rekabetçi nişancılarda tetik tıkı kısa ve hafiftir, tepki süreni uzatmaz. Aksiyon oyunlarında ağır silah, güçlü saldırı ve yay hissi daha belirgindir. Bu oyunların çoğu PC'de kendi tetik efektini göndermez; gönderen oyunlarda oyunun efekti geçerli olur.

## Oyunun kendi tetik efektleriyle birlikte

Kola aynı anda iki program yazabilir. Oyun DualSense'in adaptif tetiklerini kendisi kullanıyorsa (ör. Cyberpunk 2077, Returnal, Spider-Man) oyunun efektleri genelde kazanır; bu oyunlarda tetik ayarını **Kapalı** bırakmak en temizi. Steam Input da ışık çubuğunu kendi rengine çekebilir: Steam → Ayarlar → Kumanda → kumandanın ayarlarından ışık davranışını değiştirebilirsin.

## Kaynaktan çalıştırma (geliştiriciler)

Bu klasörde zaten hazır bir sanal ortam (`.venv`) var. Doğrudan:

```
DualSensePilot.bat
```

Başka bir bilgisayara taşırsan ya da `.venv` yoksa önce `kur.bat` çalıştır (Python 3.10+ gerekir; yoksa `winget install Python.Python.3.12`).

## Tek EXE üretmek

```
build.bat
```

`dist\DualSensePilot\DualSensePilot.exe` ve Inno Setup kuruluysa `installer_out\DualSensePilot_Setup.exe` oluşur.

Aynı derleme her push'ta GitHub Actions'ta da çalışır ([`build.yml`](.github/workflows/build.yml), sabit sürümler [`requirements-build.txt`](requirements-build.txt)). Kurulum dosyası ve SHA-256'sı çalıştırmanın "Artifacts" bölümünde. Kod imzalama planı: [docs/SIGNPATH.md](docs/SIGNPATH.md).

## Dosya yapısı

```
dsstudio/
  core/protocol.py   DualSense HID giriş/çıkış raporları (USB 0x01/0x02, BT 0x31 + CRC32)
  core/triggers.py   Adaptif tetik efekt üreteci (Nielk1 TriggerEffectGenerator Python portu, MIT)
  core/device.py     hidapi ile cihaz bulma, okuma iş parçacığı, yazılım/MAC bilgisi
  core/service.py    Tüm parçaları birleştiren Qt servisi (16 ms çıkış, oto-profil)
  core/profiles.py   Profil/ayar JSON deposu  (%APPDATA%\DualSensePilot)
  core/updater.py    Güncelleme denetimi, indirme ve SHA-256 doğrulama (tek ağ kodu)
  core/games.py      Ön plandaki exe'nin oyun olup olmadığını tanır
  ui/                PySide6 arayüz (sayfalar, tema, bileşenler, tepsi)
  ui/pad3d/          3B kol modeli ve OpenGL görünümü (gövde ağı: tools/build_pad_mesh.py)
```

Günlük dosyası: `%APPDATA%\DualSensePilot\dsstudio.log`

## Sorun giderme

- **Kol görünmüyor:** PS tuşuna bas; Bluetooth'ta Windows "Bağlı" demeli. Başka bir uygulama (DS4Windows, DSX) kolu özel olarak açmış olabilir, onları kapat.
- **Tetik efekti çalışmıyor:** Oyun kendi efektlerini gönderiyor olabilir ve bu uygulamanınkini ezer (yukarıdaki bölüme bak). Ayarı yeniden uygulamak için profili tekrar seç.
- **Oyun kolu hiç görmüyor:** Oyun PlayStation kolunu desteklemiyor olabilir; Steam Input ile oyna (bkz. "Kol oyunlara nasıl görünür?").

## Kaynaklar

Linux `hid-playstation` sürücüsü, pydualsense, DS4Windows, Nielk1 TriggerEffectGenerator (MIT).

## Lisans

Bu proje [MIT Lisansı](LICENSE) ile yayınlanmıştır. Adaptif tetik efekt üreteci Nielk1'in MIT lisanslı TriggerEffectGenerator çalışmasının Python portudur. Arayüz PySide6 (LGPL) ile yapılmıştır.
