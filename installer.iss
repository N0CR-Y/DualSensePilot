; DualSensePilot kurulum sihirbazi (Inno Setup 6)
#define AppName "DualSensePilot"
#define AppVersion "1.0.4"
#define AppExe "DualSensePilot.exe"

[Setup]
AppId={{B7D3C9A2-5E41-4F6B-9A0C-DS5STUDIO0001}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=DualSensePilot
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
; Kullanici kurulum klasorunu secebilsin
DisableDirPage=no
DisableProgramGroupPage=yes
AllowNoIcons=yes
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
SetupIconFile=assets\app.ico
OutputDir=installer_out
OutputBaseFilename=DualSensePilot_Setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Surucu kurulmaz. Program Files'a kurmak icin yonetici izni istenir;
; kullanici "yalnizca benim icin" secerse UAC olmadan kendi klasorune kurar.
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "Masaüstüne kısayol oluştur"; GroupDescription: "Ek görevler:"
Name: "autostart"; Description: "Windows ile birlikte başlat (tepside küçültülmüş)"; GroupDescription: "Ek görevler:"; Flags: unchecked

[Files]
Source: "dist\DualSensePilot\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{group}\{#AppName} kaldır"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "DualSensePilot"; ValueData: """{app}\{#AppExe}"" --minimized"; Flags: uninsdeletevalue; Tasks: autostart

[Run]
Filename: "{app}\{#AppExe}"; Description: "{#AppName} uygulamasını başlat"; Flags: nowait postinstall skipifsilent runasoriginaluser
; Uygulama içi güncelleme sessiz kurar ve /RELAUNCH=1 verir: bitince uygulamayı yeniden aç
Filename: "{app}\{#AppExe}"; Flags: nowait runasoriginaluser; Check: IsUpdateRelaunch

[UninstallRun]
; Calisan uygulamayi kapat
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM {#AppExe}"; Flags: runhidden; RunOnceId: "KillApp"

[Code]
function IsUpdateRelaunch(): Boolean;
begin
  Result := ExpandConstant('{param:RELAUNCH|0}') = '1';
end;
