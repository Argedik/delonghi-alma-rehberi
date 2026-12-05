#!/usr/bin/env python3
"""veri/epey.json + veri/resmi.txt + veri/elle.json -> data.js

Çalıştırma (repo kökünden):  python3 veri/build.py
"""
import json, re, pathlib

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
    if sut == "Otomatik":
        etiket.append("Otomatik süt sistemi (tek tuşla cappuccino/latte) fiyatı yukarı çeker.")
    elif sut == "Buhar çubuğu" and tip != "Barista":
        etiket.append("Süt elle, buhar çubuğuyla köpürtülür.")
    if uygulama:
        etiket.append("Mobil uygulama / Wi-Fi bağlantısı var.")
    if len(icecek) >= 12:
        etiket.append(f"{len(icecek)} içecek tarifi: üst segment.")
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

modeller.sort(key=lambda m: m["fiyat"])
cikti = {
    "tarih": TARIH,
    "kaynak": "epey.com (DeLonghi · Satıştakiler) + shop.delonghi.com.tr",
    "tipSira": TIP_SIRA,
    "tipAciklama": TIP_ACIKLAMA,
    "modeller": modeller,
}
(KOK / "data.js").write_text(
    "// Otomatik üretildi: python3 veri/build.py — elle düzenlemeyin.\nwindow.REHBER = "
    + json.dumps(cikti, ensure_ascii=False, separators=(",", ":")) + ";\n",
    encoding="utf-8",
)
esles = sum(1 for m in modeller if m["resmi"])
print(f"{len(modeller)} model, {esles} resmi fiyat eşleşti")
from collections import Counter
print(Counter(m["tip"] for m in modeller))
print(Counter((m["kontrol"] or {}).get("durum", "yok") for m in modeller))
for m in modeller:
    k = m["kontrol"]
    if k and k.get("satirlar"):
        for s in k["satirlar"]:
            if s[3] == "catisma":
                print(f"  ⚠ {m['ad']}: {s[0]} resmi={s[1]} epey={s[2]}")
