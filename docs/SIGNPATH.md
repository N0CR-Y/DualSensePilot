# Kod imzalama: SignPath Foundation

Amaç: `DualSensePilot.exe` ve `DualSensePilot_Setup.exe` dosyalarını açık kaynak projelere ücretsiz verilen **SignPath Foundation** sertifikasıyla imzalamak. Böylece Windows "Bilinmeyen yayıncı" yazmaz. SmartScreen uyarısı da, imzalı dosyalar indirildikçe biriken itibarla kısa sürede kalkar.

İmzalama tamamen GitHub Actions üzerinden yapılır ([`.github/workflows/build.yml`](../.github/workflows/build.yml)). Sertifika hiçbir zaman bizim bilgisayarımıza ya da depoya gelmez. SignPath yalnızca GitHub'da, bu depodaki koddan derlenmiş dosyaları imzalar.

## 1. Başvuru (bir kez, elle)

1. <https://signpath.org/apply> adresindeki formu doldur. İstenenler:
   - Depo: `https://github.com/N0CR-Y/DualSensePilot`
   - Lisans: MIT (OSI onaylı)
   - Derleme: GitHub Actions, `windows-latest` (bu depodaki `build.yml`)
   - İmzalanacak dosyalar: `DualSensePilot.exe` (PyInstaller) ve `DualSensePilot_Setup.exe` (Inno Setup)
2. SignPath'in koşulları:
   - Proje bakımı yapılıyor olmalı.
   - Release'ler herkese açık olmalı.
   - Kötü amaçlı ya da gizli işlev olmamalı.
   - Depoda bir **kod imzalama politikası** bulunmalı (aşağıdaki 4. adım).
3. Onay gelince SignPath bir organizasyon ve proje açar ve GitHub'ı "trusted build system" olarak bağlar. Bunun için SignPath'in GitHub uygulamasını depoya kurman istenir.

## 2. SignPath tarafındaki ayarlar

Projede iki **artifact configuration** gerekir (slug'lar iş akışındaki varsayılanlarla aynı):

**`app`**: uygulama klasörü (zip olarak gelir), içinden yalnızca kendi exe'miz imzalanır:

```xml
<?xml version="1.0" encoding="utf-8"?>
<artifact-configuration xmlns="http://signpath.io/artifact-configuration/v1">
  <zip-file>
    <pe-file path="DualSensePilot.exe">
      <authenticode-sign />
    </pe-file>
  </zip-file>
</artifact-configuration>
```

**`installer`**: kurulum dosyası:

```xml
<?xml version="1.0" encoding="utf-8"?>
<artifact-configuration xmlns="http://signpath.io/artifact-configuration/v1">
  <zip-file>
    <pe-file path="DualSensePilot_Setup.exe">
      <authenticode-sign />
    </pe-file>
  </zip-file>
</artifact-configuration>
```

İmzalama politikaları: `test-signing` (main dalı, test sertifikası) ve `release-signing` (v* etiketleri, gerçek sertifika, SignPath'te elle onay).

## 3. GitHub ayarları

Depo → Settings → Secrets and variables → Actions:

| Tür | Ad | Değer |
|---|---|---|
| Secret | `SIGNPATH_API_TOKEN` | SignPath'te oluşturulan CI kullanıcısının API anahtarı |
| Variable | `SIGNPATH_ORGANIZATION_ID` | SignPath organizasyon kimliği |
| Variable (isteğe bağlı) | `SIGNPATH_PROJECT_SLUG` | Varsayılan `DualSensePilot` |
| Variable (isteğe bağlı) | `SIGNPATH_APP_CONFIG` / `SIGNPATH_INSTALLER_CONFIG` | Varsayılan `app` / `installer` |
| Variable (isteğe bağlı) | `SIGNPATH_RELEASE_POLICY` / `SIGNPATH_TEST_POLICY` | Varsayılan `release-signing` / `test-signing` |

`SIGNPATH_ORGANIZATION_ID` tanımlı değilse iş akışı imzalama adımlarını atlar ve imzasız derler. Yani bu ayarlar yapılmadan da her şey çalışır.

## 4. Kod imzalama politikası (README'ye eklenecek)

SignPath Foundation, onaydan sonra README'de şu türde bir bölüm ister:

> **Kod imzalama politikası.** Ücretsiz kod imzalama [SignPath.io](https://signpath.io) tarafından, sertifika [SignPath Foundation](https://signpath.org) tarafından sağlanmaktadır.
> - Yazarlar ve onaylayanlar: [N0CR-Y](https://github.com/N0CR-Y)
> - İmzalanan dosyalar yalnızca bu depodaki koddan GitHub Actions ile derlenir.
> - Gizlilik: Uygulama yalnızca güncelleme denetimi için `api.github.com`'a bağlanır; kişisel veri göndermez. Ayarlardan kapatılabilir.

## 5. Sürüm çıkarma akışı (imza ayarlandıktan sonra)

1. `dsstudio/__init__.py` ve `installer.iss` içindeki sürümü yükselt, `docs/release-notes-vX.Y.Z.md` yaz (SHA bölümünü yazmana gerek yok; iş akışı ekler).
2. `git tag vX.Y.Z && git push origin vX.Y.Z`
3. İş akışı derler, SignPath'e gönderir. SignPath'te release imzasını onayla.
4. İmzalı kurulum dosyasıyla **taslak** release oluşur. Kontrol et, "Publish release" de. Uygulama içi güncelleme yalnızca yayınlanmış release'leri görür.
