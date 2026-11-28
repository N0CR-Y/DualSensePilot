## DualSensePilot v1.0.1

Kol artık bilgisayara **olduğu gibi** görünüyor: sanal kol yok, sürücü yok.

### Değişenler
- **Emülasyon kaldırıldı.** Xbox 360 / DS4 sanal kolu ve ViGEmBus sürücüsü artık kullanılmıyor. PS5 kolu takılıysa Windows ve oyunlar onu DualSense, PS4 kolu takılıysa DualShock 4 olarak görür.
- **HidHide kaldırıldı.** Sanal kol olmadığı için çift giriş sorunu da yok; kolu gizlemeye gerek kalmadı.
- **Kurulum sürücü kurmuyor.** "Yalnızca benim için" seçilirse yönetici izni de istemiyor. Kurulum dosyası 52 MB'tan 35 MB'a indi.
- **Titreşim:** Uygulama motorlara yalnızca test sırasında dokunuyor, oyunun kendi titreşimini ezmiyor.
- Işık çubuğundaki "oyundan gelen renk" seçeneği (emülasyona bağlıydı) kaldırıldı.

Daha önce kurduğun ViGEmBus veya HidHide sürücüleri otomatik silinmez. Başka bir programın kullanmıyorsa Ayarlar → Uygulamalar'dan kaldırabilirsin.

### Kurulum
`DualSensePilot_Setup.exe` dosyasını indir ve çalıştır. Sihirbaz kurulum klasörünü seçtirir. Dosya dijital olarak imzalı değildir, Windows SmartScreen uyarı verebilir ("Ek bilgi" → "Yine de çalıştır"). Neyin kurulduğunu ve nasıl doğrulayacağını [README](https://github.com/N0CR-Y/DualSensePilot#kurmadan-önce-incele) anlatıyor.

### SHA-256
```
86787844ED0FC099CCB5C1C4922848E145CC0FF0792E507A06130D87578306CD  DualSensePilot_Setup.exe
```
PowerShell: `Get-FileHash .\DualSensePilot_Setup.exe -Algorithm SHA256`
