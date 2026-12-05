# ☕ De'Longhi Alma Rehberi

Tek marka üzerinden kahve makinesi alma rehberi: Türkiye'de **satışta olan** De'Longhi makinelerinin
özellikleri, fiyatları ve "neden bu fiyatta?" açıklaması.

**Canlı sayfa:** https://argedik.github.io/delonghi-alma-rehberi/

## Kaynaklar

- [epey.com](https://www.epey.com/kahve-makinesi/): filtre `DeLonghi` + `Satıştakiler`, sıralama `En Düşük Fiyat`
- [shop.delonghi.com.tr](https://shop.delonghi.com.tr/): resmi fiyat ve teknik özellikler

İki kaynağın çeliştiği özellikler sayfada ⚠ ile işaretlenir.

## İçerik

- Satıştaki **66 De'Longhi** modeli (05.12.2026; yalnız rengi farklı ilanlar tek satırda birleşik, diğer renk ve fiyatı model adının altında): tip, en düşük fiyat, kahve çeşidi (sıcak/soğuk), süt köpürtme (otomatik / buhar çubuğu / yok), soğuk kahve (Cold Brew / buzlu), soğuk süt köpüğü, öğütücü
- Kahve, süt ve soğuk içecek bilgisi resmi sayfalardan: önce shop.delonghi.com.tr "İçecek Menüsü" (37 model), yoksa delonghi.com ürün verisi; ikisinde de yazmayan bilgi `—` (2 model)
- 10 kriterle puanlama (kahve kalitesi, fiyat/performans, kolaylık, süt, bakım, uygun fiyat, güvence, çeşit, kapasite, akıllı özellikler); önem puanları sayfada değiştirilebilir, toplam puan önem ağırlıklı ortalamadır. Kurallar `veri/build.py` içindeki `KRITERLER` ve `puanla()`'da
- "Sırala" kutusu: toplam puan (varsayılan: düşükten yükseğe), tek bir kriter, fiyat ya da kahve çeşidi
- Her satırın altında fark şeridi: bir önceki satıra ve listenin ilk modeline göre puan farkı, fiyat farkı, değişen özellikler (tip, kahve çeşidi, süt, soğuk kahve, soğuk süt köpüğü, öğütücü, basınç, su haznesi, uygulama) ve puan farkını yaratan kriterler
- Tipe göre fiyat merdiveni: filtre → kapsül → manuel espresso → kombi → tam otomatik → barista
- Filtreler: arama, öğütücülü, otomatik süt, uygulama/Wi-Fi, soğuk kahve, soğuk süt köpüğü, üst fiyat; sütunlara tıklayarak sıralama
- Resmi mağazada teknik özelliği olan 31 model için Epey ↔ resmi karşılaştırma (basınç, su haznesi, ağırlık, güç, çekirdek haznesi, fincan); çelişkiler ⚠ ile işaretli
- Her model için detay: fiyatı belirleyen etkenler, en ucuz 4 teklif, Epey'deki tüm özellikler; `#model-id` ile doğrudan bağlantı

## Veri

| Dosya | İçerik |
|---|---|
| `veri/epey.json` | Epey'den toplanan ham özellikler ve teklifler |
| `veri/resmi.txt` | shop.delonghi.com.tr fiyat listesi (`kod\|seri\|fiyat`) |
| `veri/resmi-ozellik.json` | Resmi ürün sayfalarındaki teknik özellikler (36 kod; 6'sında tablo yok) |
| `veri/elle.json` | Resmi sayfadan elle doğrulanan ek bilgiler |
| `veri/resmi-menu.json` | shop.delonghi.com.tr içecek menüleri (`veri/topla_tr_menu.py`) |
| `veri/global.json` | delonghi.com ürün verisi: tarifler, süt sistemi (`veri/topla_global.py`) |
| `data.js` | Sayfanın okuduğu birleşik veri (üretilir) |

```bash
python3 veri/build.py      # data.js'i yeniden üretir
python3 -m http.server 5390
```

Fiyatlar toplandığı tarihe aittir; satın almadan önce satıcıdan doğrulayın.
