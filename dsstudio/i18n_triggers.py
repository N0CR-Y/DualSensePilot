"""core/triggers.py içindeki mod, hazır ayar ve oyun notlarının İngilizceleri."""

EN_TRIGGERS: dict[str, str] = {
    # modlar
    "Kapalı (Normal)": "Off (normal)", "Efekt yok, tetik serbest.": "No effect, the trigger is free.",
    "Direnç (Feedback)": "Resistance (Feedback)",
    "Belirlenen konumdan sonra sabit direnç uygular.": "Constant resistance after the chosen position.",
    "Silah tetiği (Weapon)": "Weapon trigger",
    "Başlangıç ile bitiş arasında direnç; bitişte 'tetik düşmesi' hissi.":
        "Resistance between start and end, with a break at the end.",
    "Titreşim (Vibration)": "Vibration",
    "Belirlenen konumdan sonra tetik titreşir (otomatik silah hissi).":
        "The trigger vibrates after the chosen position (automatic weapon feel).",
    "Rampa direnç (Slope)": "Slope resistance",
    "Direnç başlangıçtan bitişe doğrusal olarak değişir.": "Resistance changes linearly from start to end.",
    "Yay (Bow)": "Bow", "Gerilen yay hissi; bırakınca geri tepme.": "Drawing a bow; snaps back on release.",
    "Dörtnala (Galloping)": "Galloping",
    "Ritmik, at koşusu gibi tetik hareketi (düşük frekansta belirgin).":
        "Rhythmic, horse-like motion (clearest at low frequency).",
    "Makine (Machine)": "Machine", "İki şiddet arasında salınan titreşim.": "Vibration swinging between two strengths.",
    "Bölgesel direnç (10 bölge)": "Zoned resistance (10 zones)",
    "Her tetik bölgesi için ayrı direnç kuvveti.": "A separate force for every zone.",
    "Bölge kuvvetleri": "Zone forces",
    "Bölgesel titreşim (10 bölge)": "Zoned vibration (10 zones)",
    "Her bölge için ayrı titreşim şiddeti, tek frekans.": "A separate strength per zone, one frequency.",
    "Bölge şiddetleri": "Zone strengths",
    "Basit direnç (eski mod)": "Simple resistance (legacy)",
    "Ham parametreli eski direnç modu (0-255).": "Legacy resistance mode with raw values (0-255).",
    "Basit silah (eski mod)": "Simple weapon (legacy)",
    "Ham parametreli eski silah modu (0-255).": "Legacy weapon mode with raw values (0-255).",
    "Basit titreşim (eski mod)": "Simple vibration (legacy)",
    "Ham parametreli eski titreşim modu.": "Legacy vibration mode with raw values.",
    "Ham baytlar (Uzman)": "Raw bytes (expert)",
    "11 baytlık efekt bloğunu doğrudan gir.": "Enter the 11-byte effect block directly.",
    "Baytlar (mod + 10 parametre)": "Bytes (mode + 10 parameters)",
    # parametreler
    "Başlangıç konumu": "Start position", "Kuvvet": "Force", "Başlangıç": "Start", "Bitiş": "End",
    "Şiddet": "Strength", "Frekans": "Frequency", "Başlangıç kuvveti": "Start force", "Bitiş kuvveti": "End force",
    "Geri tepme": "Snap back", "1. adım": "Step 1", "2. adım": "Step 2", "Şiddet A": "Strength A",
    "Şiddet B": "Strength B", "Periyot": "Period",
    # gruplar ve hazır ayarlar
    "Genel": "General", "Silahlar": "Weapons", "Araçlar": "Vehicles", "Doku ve efekt": "Texture and effects",
    "Normal (efekt yok)": "Normal (no effect)", "Hafif direnç": "Light resistance",
    "Orta direnç": "Medium resistance", "Sert direnç": "Hard resistance", "Yarı yolda direnç": "Resistance halfway",
    "Sona yakın direnç": "Resistance near the end", "Tam basış tıkı (sonda)": "Full-press click",
    "Yanlış basma koruması": "Accidental press guard", "Rampa (artan)": "Ramp (rising)",
    "Rampa (azalan)": "Ramp (falling)", "Kademeli (merdiven)": "Stairs",
    "İki kademe (yarım / tam)": "Two stage (half / full)", "Tabanca": "Pistol", "Tabanca (hafif)": "Pistol (light)",
    "Revolver (ağır horoz)": "Revolver (heavy hammer)", "Yarı otomatik tüfek": "Semi-auto rifle",
    "Keskin nişancı (sert tık)": "Sniper (hard click)", "Pompalı": "Shotgun", "Tetik stop (kısa)": "Trigger stop",
    "Otomatik tüfek": "Assault rifle", "SMG (hızlı)": "SMG (fast)", "Ağır makineli": "Heavy machine gun",
    "Lazer / enerji silahı": "Laser / energy weapon", "Alev silahı": "Flamethrower",
    "Tutukluk / boş şarjör": "Jam / empty magazine", "Nişan alma (L2)": "Aiming (L2)", "Yay": "Bow",
    "Uzun yay (tam germe)": "Longbow (full draw)", "Arbalet": "Crossbow", "Gaz pedalı": "Throttle",
    "Gaz pedalı (hafif)": "Throttle (light)", "Fren": "Brake", "Fren (progresif, sim)": "Brake (progressive, sim)",
    "Fren + ABS titreşimi": "Brake + ABS pulse", "Motor titreşimi (gaz)": "Engine rumble (throttle)",
    "Kamyon freni": "Truck brake", "El freni / drift": "Handbrake / drift", "Motosiklet gazı": "Motorbike throttle",
    "Dörtnala": "Gallop", "Kalp atışı": "Heartbeat", "Makine": "Machine", "Matkap / testere": "Drill / saw",
    "Kum / çakıl": "Sand / gravel", "Çamur / su (ağır)": "Mud / water (heavy)", "Yay gerginliği (zıplama)":
        "Spring tension (jump)",
    # oyun türleri ve notlar
    "Yarış": "Racing", "Nişancı": "Shooter", "Aksiyon": "Action", "Spor": "Sports",
    "Skyrim (yay odaklı)": "Skyrim (archery)",
    "Fren derine bastıkça sertleşir, gaz hafif rampa. Arcade sürüş için dengeli.":
        "Brake stiffens as you press, throttle ramps lightly. Balanced for arcade driving.",
    "Forza Horizon 5 ile aynı denge; exe adını Profiller'den ekleyebilirsin.":
        "Same balance as Forza Horizon 5; add the exe name on the Profiles page.",
    "Simülasyona yakın: frende geniş ve sert rampa, gazda hassas kontrol için hafif direnç.":
        "Sim-like: a wide hard brake ramp, light throttle for fine control.",
    "Sim fren: kilitlenme noktasına yaklaştıkça direnç tavana çıkar. Gaz hafif, trail-braking kolay.":
        "Sim brake: resistance peaks near lock-up. Light throttle, easy trail braking.",
    "ACC ile aynı sim ayarı.": "Same sim setting as ACC.",
    "Gazda hafif motor titreşimi, frende progresif direnç.": "Light engine rumble on throttle, progressive brake.",
    "Arcade: drift için fren kısa ve net, gaz yumuşak.": "Arcade: short crisp brake for drifting, soft throttle.",
    "Ağır araç hissi: iki pedal da sert, fren daha ağır.": "Heavy vehicle: both pedals stiff, brake heavier.",
    "ETS2 ile aynı ağır araç ayarı.": "Same heavy vehicle setting as ETS2.",
    "Rekabetçi: çok hafif direnç, hız kaybettirmez.": "Competitive: very light resistance.",
    "Rekabetçi: kısa ve hafif tetik tıkı, tepki süresini uzatmaz.": "Competitive: short light click.",
    "Otomatik tüfek hissi; araçta da rahatsız etmeyecek kadar hafif.":
        "Assault rifle feel, light enough for vehicles too.",
    "Battlefield 6 ile aynı.": "Same as Battlefield 6.", "Rekabetçi: hafif tık.": "Competitive: light click.",
    "Rekabetçi: hafif tık; inşa ederken de rahat.": "Competitive: light click, comfortable while building.",
    "Hafif titreşim; yetenek tuşlarını yavaşlatmaz.": "Light vibration that does not slow abilities.",
    "Tek atış ve seri atışta belirgin tetik noktası.": "A clear break point for single and burst fire.",
    "El topu / tüfek karışımı için orta sertlikte tetik.": "Medium trigger for hand cannons and rifles.",
    "Ağır makineli hissi; stratagem atarken L2 hafif kalır.": "Heavy gun feel; L2 stays light for stratagems.",
    "R2 hem ateş hem gaz: orta sertlikte tık, sürüşü zorlaştırmaz.":
        "R2 is fire and throttle: a medium click that does not hamper driving.",
    "Revolver / tüfek horozu gibi ağır tetik.": "Heavy trigger like a revolver or rifle hammer.",
    "R2 güçlü saldırı: basılı tuttukça ağırlaşır. L2 kalkan/skill için tık.":
        "R2 heavy attack gets stiffer as you hold. L2 clicks for shield/skill.",
    "Elden Ring ile aynı.": "Same as Elden Ring.",
    "Ağır saldırı yüklemesi rampa; savunmada hafif direnç.": "Charging ramps up; light resistance for defence.",
    "Silah eylemleri için net tetik noktası.": "A crisp break point for weapon actions.",
    "Okçu oynayanlar için: R2 yay gibi gerilir, bırakınca geri teper.":
        "For archers: R2 draws like a bow and snaps back.",
    "Yay ve arbalet için ağır germe hissi.": "Heavy draw for bows and crossbows.",
    "R2 depar: bastıkça hafifçe ağırlaşır, yorulmayı hissettirir.":
        "R2 sprint gets slightly heavier, like tiring legs.",
}
