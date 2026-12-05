#!/usr/bin/env python3
"""veri/epey.json + veri/resmi.txt + veri/elle.json -> data.js

Çalıştırma (repo kökünden):  python3 veri/build.py
"""
import json, math, re, pathlib

KOK = pathlib.Path(__file__).resolve().parent.parent
VERI = KOK / "veri"
TARIH = "2026-12-05"

ham = json.loads((VERI / "epey.json").read_text(encoding="utf-8"))
anahtarlar = [k.split("|", 1) for k in ham["keys"]]  # [grup, özellik]
elle = json.loads((VERI / "elle.json").read_text(encoding="utf-8"))

resmi = []
for satir in (VERI / "resmi.txt").read_text(encoding="utf-8").splitlines():
    kod, seri, fiyat = satir.split("|")
    resmi.append((kod, seri, int(fiyat)))

norm = lambda s: re.sub(r"[^A-Z0-9]", "", s.upper())

resmi_oz = json.loads((VERI / "resmi-ozellik.json").read_text(encoding="utf-8"))


def sayi(s):
    m = re.search(r"\d+(?:[.,]\d+)?", s or "")
    return float(m.group().replace(",", ".")) if m else None


def litre(s):
    v = sayi(s)
    if v is None:
        return None
    return v / 1000 if re.search(r"\bml\b", s or "", re.I) else v


# (resmi etiket deseni, Epey özellik adları, dönüştürücü, tolerans)
ESLEME = [
    (r"^Pompa bas", ["Basınç Gücü"], sayi, 0),
    (r"^Su (Haznesi|kabı|Tankı) Kapasitesi", ["Su Kapasitesi"], litre, 0.05),
    (r"^Ağırlık", ["Ağırlık"], sayi, 0.35),
    (r"^Giriş g", ["Güç"], sayi, 0),
    (r"^Çekirdek Kapasitesi", ["Çekirdek Haznesi"], sayi, 0),
    (r"^Filtre kahve fincanı", ["Bardak Kapasitesi", "Fincan Kapasitesi"], sayi, 0),
]


def karsilastir(resmi_satirlar, duz):
    """Resmi satırları Epey değerleriyle eşleştir: [etiket, resmi, epey, durum]; durum: ok | catisma | yalniz."""
    satirlar, catisma = [], 0
    for etiket, deger in resmi_satirlar:
        if not deger or deger in ("Belirtilmemiş",):
            continue
        epey, durum = "", "yalniz"
        for desen, adlar, cevir, tol in ESLEME:
            if re.search(desen, etiket, re.I):
                adlar_var = [a for a in adlar if a in duz]
                if adlar_var:
                    epey = " / ".join(duz[a] for a in adlar_var)
                    r, e = cevir(deger), [cevir(duz[a]) for a in adlar_var]
                    durum = "ok" if r is not None and all(x is not None and abs(x - r) <= tol for x in e) else "catisma"
                break
        else:
            if re.search(r"^Filtre Kahve Haznesi", etiket, re.I) and "Cam Hazne" in duz:
                epey = "Cam hazne: " + duz["Cam Hazne"]
                durum = "ok" if (deger.lower() == "cam") == (duz["Cam Hazne"] == "Var") else "catisma"
            elif re.search(r"^Su filtresi", etiket, re.I) and "Su Filtre Sistemi" in duz:
                epey = duz["Su Filtre Sistemi"]
                durum = "ok" if (deger == "✓") == (epey == "Var") else "catisma"
        catisma += durum == "catisma"
        satirlar.append([etiket, deger, epey, durum])
    return satirlar, catisma


def resmi_esle(ad):
    """Epey adındaki model kodunu resmi mağaza kodlarıyla eşleştir (renk son eki atılarak)."""
    n = norm(ad)
    en_iyi = None  # (eşleşen uzunluk, fiyat, kod)
    for kod, _, fiyat in resmi:
        parcalar = kod.split(".")
        for kes in range(len(parcalar), 0, -1):
            # Yalnız harf içeren renk son ekleri atılabilir (.WS, .BK, .SB); sayısal parça (.21) kalır.
            if kes < len(parcalar) and parcalar[kes].isdigit():
                break
            aday = norm(".".join(parcalar[:kes]))
            if aday in n:
                if (en_iyi is None or len(aday) > en_iyi[0]
                        or (len(aday) == en_iyi[0] and fiyat < en_iyi[1])):
                    en_iyi = (len(aday), fiyat, kod)
                break
    return (en_iyi[1], en_iyi[2]) if en_iyi else (None, None)


TIP_ACIKLAMA = {
    "Filtre": "Pompa, öğütücü ve süt sistemi yok; yalnız damla demleme. En basit ve en ucuz sınıf.",
    "Kapsül": "Makine ucuz ve küçük; asıl maliyet her fincanda kapsüle gider.",
    "Manuel espresso": "15 bar pompa ve buhar çubuğu var; kahveyi öğütmek, sütü köpürtmek elle.",
    "Kombi": "Filtre kahve ve espresso tek gövdede; iki makine yerine bir.",
    "Tam otomatik": "Dahili öğütücü ve demleme ünitesi; çekirdekten fincana tek tuş.",
    "Barista": "Dahili öğütücü + portafiltre; elle kontrol, en yüksek espresso kalitesi.",
}
GRUP_AD = {
    "TEMEL ÖZELLİKLER": "Temel özellikler",
    "GENEL ÖZELLİKLER": "Genel özellikler",
    "EMNİYET SİSTEMLERİ": "Emniyet",
    "TASARIM": "Tasarım",
}
TIP_SIRA = ["Filtre", "Kapsül", "Manuel espresso", "Kombi", "Tam otomatik", "Barista"]


def tip_bul(ad, s):
    cihaz = s.get("Cihaz Tipi", "")
    kahve = s.get("Kahve Tipi", "")
    if "Combi" in ad:
        return "Kombi"
    if kahve.strip() == "Kapsül":
        return "Kapsül"
    if cihaz.startswith("Filtre"):
        return "Filtre"
    if "Specialista" in ad:
        return "Barista"
    if cihaz.startswith("Tam Otomatik") or s.get("Kahve Öğütücü") == "Var":
        return "Tam otomatik"
    return "Manuel espresso"


def sut_bul(s):
    diger = s.get("Diğer Özellikler", "")
    if re.search(r"LatteCrema|Süt Haznesi|Süt Sistemi|MyLatte", diger):
        return "Otomatik"
    if s.get("Süt Köpürtücü") == "Var" or "Buhar" in diger or "Süt Sürahisi" in diger:
        return "Buhar çubuğu"
    return "Yok"


modeller = []
for p in ham["P"]:
    ozellik = {}  # grup -> [[ad, değer]]
    duz = {}
    for ki, deger in p["s"].items():
        grup, ad = anahtarlar[int(ki)]
        ozellik.setdefault(GRUP_AD.get(grup, grup), []).append([ad, deger])
        duz[ad] = deger
    ad = re.sub(r"\s*Kahve Makinesi.*$", "", p["a"]).replace("Delonghi", "DeLonghi").strip()
    tip = tip_bul(ad, duz)
    teklifler = [{"site": o[0], "satici": re.sub(r"\s*\|.*$", "", o[1]), "fiyat": o[2], "ucretsizKargo": bool(o[3])} for o in p["o"]]
    fiyat = teklifler[0]["fiyat"]
    rf, rkod = resmi_esle(ad)
    icecek = [x.strip() for x in duz.get("İçecek Türleri", "").split(",") if x.strip()]
    diger = duz.get("Diğer Özellikler", "")
    basinc = int(re.sub(r"\D", "", duz["Basınç Gücü"])) if "Basınç Gücü" in duz else None
    sut = sut_bul(duz)
    uygulama = bool(re.search(r"Mobil Uygulama|Wi-Fi", diger))
    ogutucu = tip in ("Tam otomatik", "Barista")

    etiket = [TIP_ACIKLAMA[tip]]
    if tip in ("Manuel espresso", "Kombi", "Kapsül") and not ogutucu:
        etiket.append("Öğütücü yok: hazır öğütülmüş kahve ya da ayrı öğütücü gerekir.")
    if uygulama:
        etiket.append("Mobil uygulama / Wi-Fi bağlantısı var.")
    if p["n"] == 1:
        etiket.append("Tek satıcı var; fiyat rekabeti yok, fiyat şişkin ya da stok sonu olabilir.")
    if rf:
        fark = round((fiyat / rf - 1) * 100)
        if fark <= -15:
            etiket.append(f"Resmi mağazanın %{-fark} altında ({rf:,} TL)".replace(",", "."))
        elif fark >= 10:
            etiket.append(f"Resmi mağazanın %{fark} üstünde: resmi mağaza daha ucuz ({rf:,} TL).".replace(",", "."))
    else:
        etiket.append("Resmi mağazada listelenmiyor: eski model ya da yalnız 3. taraf satıcıda.")

    kontrol = None
    if p["u"] in elle:
        n_cat = sum("⚠" in s[2] for s in elle[p["u"]]["satirlar"])
        kontrol = {"durum": "elle", "catisma": n_cat}
        if n_cat:
            etiket.append(f"⚠ Epey ile resmi sayfa {n_cat} özellikte çelişiyor; detayda karşılaştırmaya bakın.")
    elif rkod and rkod in resmi_oz:
        ro = resmi_oz[rkod]
        if ro["r"]:
            satirlar, n_cat = karsilastir(ro["r"], duz)
            kontrol = {"durum": "otomatik", "catisma": n_cat, "kod": rkod,
                       "kaynak": "https://shop.delonghi.com.tr" + ro["u"], "satirlar": satirlar}
            if n_cat:
                etiket.append(f"⚠ Epey ile resmi sayfa {n_cat} özellikte çelişiyor; detayda karşılaştırmaya bakın.")
        else:
            kontrol = {"durum": "resmiBos", "catisma": 0, "kod": rkod, "kaynak": "https://shop.delonghi.com.tr" + ro["u"]}

    modeller.append({
        "kontrol": kontrol,
        "id": p["u"],
        "ad": ad,
        "tip": tip,
        "fiyat": fiyat,
        "resmi": rf,
        "resmiKod": rkod,
        "img": "https://resim.epey.com/" + p["i"] if p["i"] else "",
        "url": "https://www.epey.com/kahve-makinesi/" + p["u"] + ".html",
        "saticiSayisi": p["n"],
        "teklifler": teklifler,
        "ozet": {
            "guc": duz.get("Güç"),
            "basinc": basinc,
            "su": duz.get("Su Kapasitesi"),
            "agirlik": duz.get("Ağırlık"),
            "kahveTipi": duz.get("Kahve Tipi"),
            "icecekSayisi": len(icecek),
            "ogutucu": ogutucu,
            "sut": sut,
            "uygulama": uygulama,
        },
        "ozellik": ozellik,
        "etiket": etiket,
        "elle": elle.get(p["u"]),
    })


# ---------------------------------------------------------------- İçecekler ve süt (resmi kaynak)
# 1) shop.delonghi.com.tr ürün sayfasındaki "İçecek Menüsü" (veri/resmi-menu.json, kod -> menü)
# 2) yoksa delonghi.com global ürün verisi (veri/global.json, model id -> alanlar)
# 3) ikisi de söylemiyorsa ICECEK_ELLE; o da yoksa alan boş kalır (uydurulmaz).
tr_menu = json.loads((VERI / "resmi-menu.json").read_text(encoding="utf-8"))
glob = json.loads((VERI / "global.json").read_text(encoding="utf-8"))
KAHVE_DEGIL = re.compile(r"(?i)^(buhar|steam|sıcak süt|hot milk|soğuk süt|cold milk|foamed milk|köpürtülmüş süt|süt|sıcak su|hot water|babyccino|tea.*|çay.*|chocolate.*|mug to go)$")
ICECEK_ELLE = {
    # Resmi sayfalarda içecek listesi yok; yalnız resmi metinde geçenler yazıldı.
    "delonghi-nespresso-essenza-mini-en85": {"sicak": ["Espresso", "Lungo"], "kaynakNot": "delonghi.com: 'programmable Espresso and Lungo buttons'"},
    "delonghi-icm-2-1b": {"sicak": ["Filtre kahve"], "kaynakNot": "delonghi.com: filtre kahve makinesi"},
    "delonghi-combi-bco-421": {"sicak": ["Espresso", "Filtre kahve"], "kaynakNot": "delonghi.com: 'pump espresso or filter coffee'"},
    "delonghi-combi-bco431-s": {"sicak": ["Espresso", "Filtre kahve"], "kaynakNot": "delonghi.com: 'pump espresso or filter coffee'"},
    "delonghi-combi-bco-420": {"sicak": ["Espresso", "Filtre kahve"], "kaynakNot": "delonghi.com: 'pump espresso or filter coffee'"},
    "delonghi-combi-bco411-b": {"sicak": ["Espresso", "Filtre kahve"], "kaynakNot": "delonghi.com: 'pump espresso or filter coffee'"},
}
SUT_ELLE = {
    # Resmi sayfada süt alanı boş; resmi açıklama metninden.
    "delonghi-dedica-duo-ec890": ("Buhar çubuğu", "", "delonghi.com: 'Froth milk barista-style with the attached steam wand'"),
    "delonghi-combi-bco411-b": ("Buhar çubuğu", "Manuel Cappuccino System", "delonghi.com: 'Manual Cappuccino System'"),
    "delonghi-combi-bco-420": ("Buhar çubuğu", "Manuel Cappuccino System", "delonghi.com: 'Manual Cappuccino System'"),
    "delonghi-combi-bco431-s": ("Buhar çubuğu", "Manuel Cappuccino System", "delonghi.com: 'Manual Cappuccino System'"),
    "delonghi-combi-bco-421": ("Buhar çubuğu", "Manuel Cappuccino System", "delonghi.com: 'Manual Cappuccino System'"),
    "delonghi-magnifica-start-ecam220-50": ("Buhar çubuğu", "Geleneksel süt köpürtücü", "shop.delonghi.com.tr: 'geleneksel süt köpürtme sistemi'; delonghi.com: 'Manual hot milk frothing'"),
    "delonghi-rivelia-exam440-55": ("Otomatik", "LatteCrema Hot (soğuk köpük için ayrı satılan Cool seti)", "delonghi.com: 'LatteCrema Cool Upgrade Set, unlocking 6 ... cold milk-based delights'"),
    "delonghi-nespresso-essenza-mini-en85": ("Ayrı köpürtücü", "Aeroccino", "delonghi.com EN85.B: 'Aeroccino Milk System' (makinede değil, ayrı cihaz; pakete göre değişir)"),
}


def sogukmu(x):
    return bool(re.search(r"(?i)iced|cold|cool|soğuk|over ice|tonic|fizz", x))


def temizle(lst):
    out = []
    for x in lst:
        x = re.sub(r",$", "", x.strip())
        if not x or KAHVE_DEGIL.match(x) or re.match(r"(?i)^2x ", x):
            continue
        if x.lower() not in [o.lower() for o in out]:
            out.append(x)
    return out


def icecek_bul(m, duz):
    r = {"sicak": [], "soguk": [], "sut": "Yok", "sutAd": "", "sogukSut": False, "kaynak": "", "kaynakUrl": "", "kaynakNot": ""}
    g = glob.get(m["id"]) or {}
    ek = g.get("_ek") or {}
    facm = " ".join(g.get("c_milkSolutionFacm") or [])
    sistem = g.get("c_autocappucinoSystemAvailble") or ""
    menu = tr_menu.get(m["resmiKod"] or "")
    if menu and menu["kartlar"]:
        for sicaklik, _tur, chips in menu["kartlar"]:
            (r["soguk"] if sicaklik == "Soğuk" else r["sicak"]).extend(chips)
        r["sogukSut"] = any(c[0] == "Soğuk" and "Sütlü" in c[1] for c in menu["kartlar"]) or any("soğuk süt" in e.lower() for e in menu["ekstra"])
        r["kaynak"], r["kaynakUrl"] = "shop.delonghi.com.tr", menu["u"]
    elif g and (g.get("c_coffeeRecipes") or g.get("c_milkRecipes") or ek.get("c_coldCoffeeDrinks")):
        tum = (g.get("c_coffeeRecipes") or []) + (g.get("c_milkRecipes") or []) + [x for x in (g.get("c_otherRecipes") or []) if "Cold Coffee" in x]
        r["sicak"] = [x for x in tum if not sogukmu(x)]
        r["soguk"] = [x for x in tum if sogukmu(x)] + (ek.get("c_coldCoffeeDrinks") or []) + (ek.get("c_coldMilkDrinks") or [])
        r["sogukSut"] = "cold milk" in facm.lower() or bool(ek.get("c_coldMilkDrinks")) or any("Cold milk foam" in x for x in g.get("c_otherRecipes") or [])
        r["kaynak"], r["kaynakUrl"] = "delonghi.com", g["_url"]
    elif m["id"] in ICECEK_ELLE:
        e = ICECEK_ELLE[m["id"]]
        r["sicak"], r["kaynakNot"] = e["sicak"], e["kaynakNot"]
        r["kaynak"], r["kaynakUrl"] = "delonghi.com", g.get("_url", "")
    elif g and g.get("c_automaticDrinks"):
        r["sicak"] = [x for x in g["c_automaticDrinks"] if not re.search(r"(?i)drinks$", x)]
        r["kaynak"], r["kaynakUrl"] = "delonghi.com", g["_url"]
    r["sicak"], r["soguk"] = temizle(r["sicak"]), temizle(r["soguk"])
    if menu and any("soğuk süt" in e.lower() for e in menu["ekstra"]):
        r["sogukSut"] = True

    # Süt köpürtme
    aciklama = (menu or {}).get("aciklama", "")
    if m["id"] in SUT_ELLE:
        r["sut"], r["sutAd"], r["sutNot"] = SUT_ELLE[m["id"]]
    elif "Automatic" in facm or re.search(r"LatteCrema|Auto LatteArt", sistem):
        r["sut"] = "Otomatik"
        r["sutAd"] = sistem if sistem and sistem != "None" else ""
    elif "anual" in facm or re.search(r"Cappuccino System|Manual", sistem):
        r["sut"], r["sutAd"] = "Buhar çubuğu", ""
    elif re.search(r"LatteCrema", aciklama):
        r["sut"], r["sutAd"] = "Otomatik", "LatteCrema"
    elif re.search(r"(?i)buhar çubuğu|cappuccino sistemi|süt köpürtme sistemi", aciklama):
        r["sut"] = "Buhar çubuğu"
    elif m["tip"] == "Filtre":
        r["sut"] = "Yok"
    elif duz.get("Süt Köpürtücü") == "Var":
        r["sut"], r["sutNot"] = "Buhar çubuğu", "Resmi sayfada yok; Epey: 'Süt Köpürtücü: Var'"
    ozet_metin = aciklama + " " + sistem + " " + (g.get("c_summary") or "")
    if r["sut"] == "Otomatik" and (not r["sutAd"] or r["sutAd"] == "Cappuccino System"):
        mm = re.search(r"LatteCrema ?(Hot ?(?:&|and|/) ?(?:Cold|Cool)|Hot|Cool|System)?", ozet_metin, re.I)
        r["sutAd"] = ("LatteCrema " + (mm.group(1) or "").strip()).strip() if mm else r["sutAd"]
    if m["id"] == "delonghi-rivelia-exam440-55":
        r["sogukSut"] = False
    if r["sogukSut"] and r["sut"] == "Otomatik" and not re.search(r"(?i)cold|cool", r["sutAd"]):
        mix = any("Mix Carafe" in x for x in g.get("c_otherRecipes") or [])
        r["sutAd"] = (r["sutAd"] + (" · soğuk köpük (Mix karafla)" if mix else " · soğuk köpük")).strip(" ·")
    sg = r["soguk"]
    r["sogukKahve"] = "Cold Brew" if any("cold brew" in x.lower() for x in sg) else "Buzlu" if sg else "Yok"
    r["kahveSayisi"] = len(r["sicak"]) + len(r["soguk"]) if r["kaynak"] else None
    return r


for m in modeller:
    duz = {k: v for rows in m["ozellik"].values() for k, v in rows}
    m["icecek"] = icecek_bul(m, duz)
    m["ozet"]["sut"] = {"Otomatik": "Otomatik", "Buhar çubuğu": "Buhar çubuğu"}.get(m["icecek"]["sut"], "Yok")
    m["ozet"]["icecekSayisi"] = m["icecek"]["kahveSayisi"] or 0
    ic = m["icecek"]
    ek = []
    if ic["sut"] == "Otomatik":
        ek.append("Otomatik süt köpürtme (tek tuşla cappuccino/latte) fiyatı yukarı çeker.")
    elif ic["sut"] == "Buhar çubuğu" and m["tip"] != "Barista":
        ek.append("Süt elle, buhar çubuğuyla köpürtülür.")
    if ic["sogukSut"]:
        ek.append("Soğuk süt köpüğü yapar (buzlu latte/cappuccino).")
    if (ic["kahveSayisi"] or 0) >= 20:
        ek.append(f"{ic['kahveSayisi']} kahve tarifi: üst segment.")
    m["etiket"][1:1] = ek

# ---------------------------------------------------------------- Puanlama
# Her kriter 0–100. Önem (ağırlık) 0–100; toplam = Σ ağırlık·puan / Σ ağırlık (sayfada değiştirilebilir).
KRITERLER = [
    ("kahve", "Kahve kalitesi", 95, "Tip: barista 100 › tam otomatik 80 › manuel espresso 60 › kombi 50 › kapsül 45 › filtre 25; aroma/sertlik ayarı +5."),
    ("kolaylik", "Kullanım kolaylığı", 80, "Kapsül 95 › tam otomatik 90 › filtre 80 › kombi 55 › manuel 45 › barista 40; ekran/dokunmatik +5, tek tuş/kişiselleştirme +5."),
    ("sut", "Süt köpürtme", 70, "Otomatik (sıcak + soğuk köpük) 100 › otomatik 90 › buhar çubuğu 55 › ayrı köpürtücü 40 › yok 0. Kaynak: resmi sayfa."),
    ("bakim", "Bakım kolaylığı", 60, "Otomatik temizleme 25, çıkarılabilir demleme ünitesi 20, kireç uyarısı 15, su filtresi 15, otomatik durulama 10, çıkarılabilir tepsi 10, bulaşık makinesi 5."),
    ("cesit", "Kahve çeşidi", 45, "Resmi menüdeki kahve sayısı (20+ = 80) + soğuk kahve 10 + Cold Brew 10."),
    ("kapasite", "Kapasite", 35, "Su haznesi (1 L = 30, 2 L+ = 100) %70 + çekirdek haznesi (500 g = 100) %30."),
    ("akilli", "Akıllı özellikler", 20, "Mobil uygulama/Wi-Fi 100; renkli/LCD/dokunmatik ekran 50; yok 0."),
]
TIP_KAHVE = {"Barista": 100, "Tam otomatik": 80, "Manuel espresso": 60, "Kombi": 50, "Kapsül": 45, "Filtre": 25}
TIP_KOLAY = {"Kapsül": 95, "Tam otomatik": 90, "Filtre": 80, "Kombi": 55, "Manuel espresso": 45, "Barista": 40}
lmin, lmax = math.log(5000), math.log(260000)


glob_tum = json.loads((VERI / "global-tum.json").read_text(encoding="utf-8"))
SUT_METIN = {"Otomatik": "otomatik: sütü makine köpürtür ve döker, tek tuş",
             "Buhar çubuğu": "buhar çubuğu: sütü sen köpürtürsün (elle)",
             "Ayrı köpürtücü": "ayrı köpürtücü cihazla",
             "Yok": "süt köpürtemez"}


def kaynaklar(m):
    """Resmi yapılandırılmış alanlar (delonghi.com), resmi metin (TR + EN), resmi TR teknik tablo, Epey."""
    G = glob_tum.get(m["id"]) or {}
    g = glob.get(m["id"]) or {}
    menu = tr_menu.get(m["resmiKod"] or "") or {}
    ro = resmi_oz.get(m["resmiKod"] or "") or {}
    tr_spec = {}
    for satir in menu.get("spec") or []:
        if ":" in satir:
            k, v = satir.split(":", 1)
            tr_spec[k.strip()] = v.strip()
    for k, v in ro.get("r") or []:
        tr_spec.setdefault(k, v)
    tr = re.sub(r"<[^>]+>|role=\"tabpanel\">", " ", menu.get("aciklama") or "")
    en = " ".join(str(g.get(x) or "") for x in ["c_summary", "c_seoLongDescription", "c_PLPkeyFeature1", "c_PLPkeyFeature2", "c_PLPkeyFeature3", "c_productSubtitle"])
    en = re.sub(r"<[^>]+>", " ", en)
    duz = {k: v for rows in m["ozellik"].values() for k, v in rows}
    return G, tr_spec, tr, en, duz, duz.get("Diğer Özellikler", "")


def var_mi(G, alanlar, tr, tr_desen, en, en_desen, epey_var):
    """Resmi yapılandırılmış alan (True/False kesin) > resmi metin > Epey. Döner: (var, kaynak)."""
    for a in alanlar:
        v = G.get(a)
        if isinstance(v, bool) or str(v).lower() in ("true", "false"):
            return str(v).lower() == "true", "resmi"
    if tr_desen and re.search(tr_desen, tr, re.I):
        return True, "resmi"
    if en_desen and re.search(en_desen, en, re.I):
        return True, "resmi"
    if epey_var:
        return True, "Epey"
    return False, ""


def sayi_al(*adaylar):
    for deger, kaynak, ust in adaylar:
        v = sayi(deger) if isinstance(deger, str) else deger
        if isinstance(v, (int, float)) and 0 < v <= ust:
            return float(v), kaynak
    return None, ""


def puanla(m):
    G, tr_spec, tr, en, duz, diger = kaynaklar(m)
    o, ic, tip = m["ozet"], m["icecek"], m["tip"]
    ger = {k: [] for k, *_ in KRITERLER}
    ekle = lambda kr, k, ad, d, p, y: ger[kr].append({"k": k, "ad": ad, "d": d, "p": p, "y": y})

    # Ortak sayısal değerler (resmi önce)
    su, su_y = sayi_al((G.get("c_waterTankCapacityl"), "resmi", 5), (G.get("c_waterContainerCapacityL"), "resmi", 5),
                       (tr_spec.get("Su Haznesi Kapasitesi (L)"), "resmi", 5), (litre(o["su"]), "Epey", 5))
    cek, cek_y = sayi_al((G.get("c_beanHopperCapacityG"), "resmi", 2000), (tr_spec.get("Çekirdek Kapasitesi (g)"), "resmi", 2000),
                         (duz.get("Çekirdek Haznesi"), "Epey", 2000))
    bas, bas_y = sayi_al((G.get("c_pumpPressureBar"), "resmi", 30), (tr_spec.get("Pompa Basıncı (bar)"), "resmi", 30), (o["basinc"], "Epey", 30))
    ekran_r = G.get("c_display") or tr_spec.get("Ekran") or ""
    EKRAN = r"(?i)ekran|display|tft|lcd|led|touch|dokunmatik"
    if ekran_r:
        ekran, ekran_y = bool(re.search(EKRAN, ekran_r)), "resmi"
    else:
        ekran, ekran_y = (True, "Epey") if re.search(r"Dokunmatik|LCD|LED Ekran|Dijital Kontrol", diger) else (False, "")
    if G.get("c_controls") and "Touch" in G["c_controls"] and not ekran_r:
        ekran, ekran_y, ekran_r = True, "resmi", "dokunmatik panel"
    app, app_y = var_mi(G, ["c_mobileApp"], tr, r"mobil uygulama|akıllı telefon|wi-?fi|bluetooth|coffee link", en, r"\bapp\b|wi-?fi|bluetooth|coffee link", o["uygulama"])
    o["su"] = f"{su:g} litre" if su else o["su"]
    o["basinc"] = int(bas) if bas else o["basinc"]
    o["uygulama"] = app
    o["kaynak"] = {"su": su_y, "basinc": bas_y, "uygulama": app_y}

    # Kahve kalitesi
    ekle("kahve", "tip", "Makine tipi", tip, TIP_KAHVE[tip], "tip")
    aroma, aroma_y = var_mi(G, ["c_aromaFunction"], tr, r"aroma (ayar|yoğunluğ|seviye|şiddet)|sertlik", en, r"aroma|coffee strength|intensity", re.search(r"Aroma|Kahve Sertlik", diger))
    if tip != "Filtre":
        ekle("kahve", "aroma", "Aroma/sertlik ayarı", aroma, 5 if aroma else 0, aroma_y)
    # Kullanım kolaylığı
    ekle("kolaylik", "tip", "Makine tipi", tip, TIP_KOLAY[tip], "tip")
    ekle("kolaylik", "ekran", "Ekran / dokunmatik panel" + (f" ({ekran_r})" if ekran_r else ""), ekran, 5 if ekran else 0, ekran_y)
    m["ekranAd"] = ekran_r
    kis, kis_y = var_mi(G, [], tr, r"tek dokunuş|tek tuş|kişiselleştir|kullanıcı profil", en, r"one[- ]touch|personali[sz]|user profile",
                        re.search(r"Tek Tuşla|Kişiselleştirme", diger) or (G.get("c_numberOfUserProfiles") or 0))
    if G.get("c_numberOfUserProfiles"):
        kis, kis_y = True, "resmi"
    ekle("kolaylik", "kisisel", "Tek tuşla hazırlama / kişiselleştirme", kis, 5 if kis else 0, kis_y)
    # Süt köpürtme
    sp = {"Otomatik": 100 if ic["sogukSut"] else 90, "Buhar çubuğu": 55, "Ayrı köpürtücü": 40, "Yok": 0}[ic["sut"]]
    ekle("sut", "sut", "Süt köpürtme" + (f" ({ic['sutAd']})" if ic["sutAd"] else ""), SUT_METIN[ic["sut"]], sp, "resmi")
    ekle("sut", "sogukSut", "Soğuk süt köpüğü", ic["sogukSut"], 0, "resmi")
    # Kahve çeşidi
    n = ic["kahveSayisi"] or 0
    ekle("cesit", "sayi", "Kahve çeşidi", f"{n} kahve" if ic["kahveSayisi"] is not None else "liste yok", round(min(n, 20) / 20 * 80), "resmi")
    ekle("cesit", "soguk", "Soğuk kahve", bool(ic["soguk"]), 10 if ic["soguk"] else 0, "resmi")
    ekle("cesit", "coldbrew", "Cold Brew", ic["sogukKahve"] == "Cold Brew", 10 if ic["sogukKahve"] == "Cold Brew" else 0, "resmi")
    # Bakım kolaylığı
    for k, ad, puan, alan, trd, end, epd in [
        ("otoTemiz", "Otomatik temizleme", 25, ["c_selfClean", "c_cleaningProgram"], r"otomatik temizle|kendi kendini temizle", r"self[- ]clean|automatic clean", r"Otomatik Temizleme"),
        ("demleme", "Çıkarılabilir demleme ünitesi", 20, [], r"demleme ünitesi|demleme grubu", r"brew(ing)? unit|removable brew", r"Çıkarılabilir Demleme"),
        ("kirec", "Kireç uyarısı", 15, ["c_cleaningAndDescalingAlarm"], r"kireç", r"descal", r"Kireç"),
        ("filtre", "Su filtresi takılabilir", 15, ["c_possibilityToUseWaterFilter", "c_waterFilter"], r"su filtre", r"water filter", None),
        ("durulama", "Otomatik durulama", 10, [], r"durula", r"\brins", r"Otomatik Durulama"),
        ("tepsi", "Çıkarılabilir damlama tepsisi", 10, ["c_removableDripTray"], r"damlama tepsi", r"drip tray", r"Çıkarılabilir Damlama"),
        ("bulasik", "Bulaşık makinesinde yıkanabilir parça", 5, [], r"bulaşık makine", r"dishwasher", r"Bulaşık Makinesi"),
    ]:
        ep = re.search(epd, diger) if epd else (duz.get("Su Filtre Sistemi") == "Var" or "Su Filtresi" in diger)
        v, y = var_mi(G, alan, tr, trd, en, end, ep)
        ekle("bakim", k, ad, v, puan if v else 0, y)
    # Kapasite
    su_p = 0 if not su else max(0, min(100, 30 + (su - 1) * 70))
    ekle("kapasite", "su", "Su haznesi", (f"{su:g} L".replace(".", ",")) if su else "bilinmiyor", round(0.7 * su_p), su_y)
    ekle("kapasite", "cek", "Çekirdek haznesi", f"{cek:g} g".replace(".", ",") if cek else ("yok" if not o["ogutucu"] else "bilinmiyor"), round(0.3 * min(100, (cek or 0) / 500 * 100)), cek_y)
    # Akıllı özellikler
    ekle("akilli", "app", "Uygulama / Wi-Fi", app, 100 if app else 0, app_y)
    if not app:
        ekle("akilli", "ekran", "Ekran / dokunmatik panel", ekran, 50 if ekran else 0, ekran_y)
    m["gerekce"] = ger
    m["digerOz"] = [{"k": "ogutucu", "ad": "Öğütücü", "d": bool(o["ogutucu"]), "y": "Epey"},
                    {"k": "basinc", "ad": "Pompa basıncı", "d": f"{o['basinc']} bar" if o["basinc"] else "bilinmiyor", "y": bas_y}]
    return {kr: min(100, sum(x["p"] for x in xs)) for kr, xs in ger.items()}


# ---------------------------------------------------------------- Renk varyantları
# Resmi sayfada içecek listesi ve teknik özellikleri aynı, yalnız kod soneki (renk) farklı ilanlar
# tek satırda birleşir; en ucuzu kalır, diğerleri "varyant" olarak listelenir.
VARYANT = [
    (["delonghi-magnifica-evo-ecam310-60-b-next", "delonghi-magnifica-evo-next-ecam310-60"], "aynı model (ECAM310.60.B), Epey'de iki ayrı ilan"),
    (["delonghi-primadonna-aromatic-ecam630-75-tsm", "delonghi-primadonna-aromatic-ecam630-75-tm"], "renk farkı"),
    (["delonghi-la-specialista-arte-evo-ec9255-m", "delonghi-la-specialista-arte-evo-ec9255-t"], "renk farkı"),
    (["delonghi-eletta-explore-cold-brew-ecam450-65-s", "delonghi-eletta-explore-ecam450-86-t"], "renk farkı"),
    (["delonghi-magnifica-evo-next-ecam-310-80-sb", "delonghi-evo-next-ecam312-80-tb"], "renk farkı"),
]
_idx = {m["id"]: m for m in modeller}
for ids, neden in VARYANT:
    grup = sorted((_idx[i] for i in ids), key=lambda m: m["fiyat"])
    ana = grup[0]
    ana["varyant"] = [{"id": v["id"], "ad": v["ad"], "fiyat": v["fiyat"], "url": v["url"], "neden": neden} for v in grup[1:]]
    for v in grup[1:]:
        modeller.remove(v)

for m in modeller:
    m["puan"] = puanla(m)

modeller.sort(key=lambda m: m["fiyat"])

# ---------------------------------------------------------------- İçecek rehberi
rehber = json.loads((VERI / "icecek-rehber.json").read_text(encoding="utf-8"))
es_ad = {e: r["ad"] for r in rehber["icecek"] for e in r["es"]}
for m in modeller:
    m["icecek"]["normal"] = sorted({es_ad.get(x, x) for x in m["icecek"]["sicak"] + m["icecek"]["soguk"]})

# Aynı özellikli modeller: tablodaki her özellik (tip, içecekler, süt, soğuk kahve, soğuk köpük, öğütücü,
# basınç, uygulama) + su haznesi + ekran/kolaylık puanı aynıysa en ucuzu kalır, diğerleri "varyant" olur.
def _imza(m):
    i, o = m["icecek"], m["ozet"]
    return (m["tip"], tuple(i["normal"]), i["sut"], i["sogukSut"], i["sogukKahve"], o["ogutucu"], o["uygulama"],
            o["basinc"], round(litre(o["su"]), 2) if litre(o["su"]) else None, m["puan"]["akilli"], m["puan"]["kolaylik"])
_gruplar = {}
for m in modeller:
    _gruplar.setdefault(_imza(m), []).append(m)
for grup in _gruplar.values():
    if len(grup) < 2:
        continue
    grup.sort(key=lambda m: m["fiyat"])
    ana = grup[0]
    ana.setdefault("varyant", [])
    for v in grup[1:]:
        ana["varyant"].append({"id": v["id"], "ad": v["ad"], "fiyat": v["fiyat"], "url": v["url"], "neden": "aynı özellik"})
        ana["varyant"].extend(v.get("varyant", []))
        modeller.remove(v)
print("Aynı özellikli birleşen:", sum(len(g) - 1 for g in _gruplar.values()))

eksik = sorted({x for m in modeller for x in m["icecek"]["sicak"] + m["icecek"]["soguk"] if x not in es_ad})
if eksik:
    print("Rehberde olmayan içecek adları:", eksik)
for r in rehber["icecek"]:
    r["makine"] = sum(1 for m in modeller if r["ad"] in m["icecek"]["normal"])
en_cesit = max(modeller, key=lambda m: (len(m["icecek"]["normal"]), -m["fiyat"]))
rehber["enCesit"] = en_cesit["id"]

cikti = {
    "tarih": TARIH,
    "kaynak": "fiyat: epey.com · içecek ve süt: De'Longhi resmi sayfaları",
    "tipSira": TIP_SIRA,
    "tipAciklama": TIP_ACIKLAMA,
    "kriterler": [{"key": k, "ad": a, "agirlik": w, "aciklama": d} for k, a, w, d in KRITERLER],
    "modeller": modeller,
    "icecekRehber": rehber,
}
(KOK / "data.js").write_text(
    "// Otomatik üretildi: python3 veri/build.py — elle düzenlemeyin.\nwindow.REHBER = "
    + json.dumps(cikti, ensure_ascii=False, separators=(",", ":")) + ";\n",
    encoding="utf-8",
)
# Tarayıcı/GitHub Pages önbelleği eski data.js'i vermesin: index.html'deki adrese içerik özeti yaz.
import hashlib
surum = hashlib.sha1((KOK / "data.js").read_bytes()).hexdigest()[:10]
sayfa = KOK / "index.html"
html = sayfa.read_text(encoding="utf-8")
yeni = re.sub(r'src="data\.js(\?v=[0-9a-f]+)?"', f'src="data.js?v={surum}"', html)
if yeni != html:
    sayfa.write_text(yeni, encoding="utf-8")
print("data.js sürümü:", surum)

esles = sum(1 for m in modeller if m["resmi"])
print(f"{len(modeller)} model, {esles} resmi fiyat eşleşti")
from collections import Counter
print(Counter(m["tip"] for m in modeller))
print(Counter((m["kontrol"] or {}).get("durum", "yok") for m in modeller))
toplam = lambda m: sum(w * m["puan"][k] for k, _, w, _ in KRITERLER) / sum(w for _, _, w, _ in KRITERLER)
for m in sorted(modeller, key=toplam, reverse=True)[:12]:
    print(f"  {toplam(m):5.1f}  {m['fiyat']:>9.0f}  {m['tip']:15} {m['ad']}  {m['puan']}")
