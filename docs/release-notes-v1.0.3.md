## DualSensePilot v1.0.3

Uygulama içi güncelleme geldi: bundan sonraki sürümler uygulamanın içinden kurulur.

### Yenilikler
- **Uygulama içi güncelleme.** Açılışta GitHub'daki son sürüme bakar. Yeni sürüm varsa sorar; "Şimdi güncelle" dersen:
  1. Kurulum dosyasını indirir,
  2. SHA-256 özetini GitHub'ın bildirdiği değerle karşılaştırır (tutmazsa kurmaz),
  3. Sessiz kurulum yapar ve uygulamayı yeniden açar. Profillerin korunur.
  - Program Files'a kurduysan Windows bir kez yönetici izni (UAC) ister.
- **Ayarlar → Güncellemeler:** "Açılışta yeni sürümü denetle" kutusu ve "Şimdi denetle" butonu. Açılıştaki bildirimde "Bu sürümü atla" da var.

### İnternet kullanımı
Uygulama artık yalnızca güncelleme denetimi için internete bağlanıyor: `api.github.com` ve release dosyasının indirme adresi. Kişisel veri ya da telemetri gönderilmez. Denetimi Ayarlar'dan kapatırsan hiç bağlanmaz. Ağ kodunun tamamı `dsstudio/core/updater.py` içinde.

### Kurulum
Bu sürümü **bir kez elle** kurman gerekiyor (önceki sürümlerde güncelleyici yoktu): `DualSensePilot_Setup.exe` dosyasını indir ve çalıştır. Önceki sürümün üzerine kurulur, profillerin korunur. Dosya dijital olarak imzalı değildir, Windows SmartScreen uyarı verebilir ("Ek bilgi" → "Yine de çalıştır").

### SHA-256
```
1361FBAAA3CA335C35B37A832E2411DDB35C9615089EA1A6557C55FEC1CB9D7C  DualSensePilot_Setup.exe
```
PowerShell: `Get-FileHash .\DualSensePilot_Setup.exe -Algorithm SHA256`
