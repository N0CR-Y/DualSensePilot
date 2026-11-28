## DualSensePilot v1.0.2

Oyuna göre adaptif tetik ayarları ve çok daha fazla hazır efekt.

### Yenilikler
- **Oyuna göre hazır ayar:** 28 oyun için önerilen L2/R2 ayarı. Adaptif tetikler sayfasının üstünden oyunu seç:
  - **İki tetiğe uygula** ayarı hemen kola gönderir.
  - **Oyun profili oluştur** oyunun exe'sine bağlı bir profil kaydeder; oyun öne geçince otomatik devreye girer.
  - Yarış: Forza Horizon 5/6, Forza Motorsport, Assetto Corsa, ACC, BeamNG.drive, NFS Unbound, Euro Truck Simulator 2, American Truck Simulator, Rocket League
  - Nişancı: Call of Duty, Battlefield 6 / 2042, Apex Legends, Fortnite, Overwatch 2, PUBG, Destiny 2, Helldivers 2
  - Aksiyon: GTA V, Red Dead Redemption 2, Elden Ring, Elden Ring Nightreign, Black Myth: Wukong, Monster Hunter Wilds, Skyrim (yay), Kingdom Come: Deliverance II
  - Spor: EA SPORTS FC 25 / 26
- **Hazır ayarlar 16'dan 46'ya çıktı** ve gruplandı:
  - Genel: iki kademe, merdiven, yanlış basma koruması, tam basış tıkı…
  - Silahlar: revolver, keskin nişancı, SMG, minigun, lazer, alev silahı, tutukluk, arbalet…
  - Araçlar: progresif sim fren, fren + ABS titreşimi, motor titreşimi, el freni, motosiklet gazı…
  - Doku ve efekt: kalp atışı, matkap, kum/çakıl, çamur…

Oyun kendi tetik efektlerini gönderiyorsa (ör. Sony'nin PC oyunları, Cyberpunk 2077) oyunun efekti geçerli olur. Bu ön ayarlar en çok PC'de tetik desteği olmayan oyunlarda işe yarar.

### Kurulum
`DualSensePilot_Setup.exe` dosyasını indir ve çalıştır. Önceki sürümün üzerine kurulur, profillerin korunur. Dosya dijital olarak imzalı değildir, Windows SmartScreen uyarı verebilir ("Ek bilgi" → "Yine de çalıştır"). Neyin kurulduğunu ve nasıl doğrulayacağını [README](https://github.com/N0CR-Y/DualSensePilot#kurmadan-önce-incele) anlatıyor.

### SHA-256
```
6A21B572BB1D7B76C2616A507F812E800E8131CCBB0705DF1DC63757475AE70D  DualSensePilot_Setup.exe
```
PowerShell: `Get-FileHash .\DualSensePilot_Setup.exe -Algorithm SHA256`
