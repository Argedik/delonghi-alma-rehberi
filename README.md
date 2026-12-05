# ☕ De'Longhi Alma Rehberi

Tek marka üzerinden kahve makinesi alma rehberi: Türkiye'de **satışta olan** De'Longhi makinelerinin
özellikleri, fiyatları ve "neden bu fiyatta?" açıklaması.

**Canlı sayfa:** https://argedik.github.io/delonghi-alma-rehberi/

## Kaynaklar

- [epey.com](https://www.epey.com/kahve-makinesi/): filtre `DeLonghi` + `Satıştakiler`, sıralama `En Düşük Fiyat`
- [shop.delonghi.com.tr](https://shop.delonghi.com.tr/): resmi fiyat ve teknik özellikler

İki kaynağın çeliştiği özellikler sayfada ⚠ ile işaretlenir.

## İçerik

- Satıştaki De'Longhi makineleri (05.12.2026): 71 ilan, **54 satır**. Yalnız rengi farklı ilanlar ve tablodaki tüm özellikleri (tip, içecekler, süt, soğuk kahve, soğuk köpük, öğütücü, basınç, su haznesi, ekran, uygulama) aynı olan modeller tek satırda; en ucuzu kalır, diğerleri ve fiyatları model adının altında: tip, en düşük fiyat, kahve çeşidi (sıcak/soğuk), süt köpürtme (otomatik / buhar çubuğu / yok), soğuk kahve (Cold Brew / buzlu), soğuk süt köpüğü, öğütücü
- Kahve, süt ve soğuk içecek bilgisi resmi sayfalardan: önce shop.delonghi.com.tr "İçecek Menüsü" (37 model), yoksa delonghi.com ürün verisi; ikisinde de yazmayan bilgi `—` (2 model)
- 7 kriterle puanlama; fiyat ve satın alma güvencesi puana girmez (kahve kalitesi, kolaylık, süt, bakım, çeşit, kapasite, akıllı özellikler); önem puanları sayfada değiştirilebilir, toplam puan önem ağırlıklı ortalamadır. Her puan özellik özellik hesaplanır ve kaynağı yazılır: önce delonghi.com yapılandırılmış alanları (`veri/global-tum.json`, `veri/topla_global_tum.py`), sonra resmi sayfa metni ve TR teknik tablosu, ikisinde de yoksa Epey. Kurallar `veri/build.py` içindeki `KRITERLER` ve `puanla()`'da; detay penceresinde "Puanın dayanağı" tablosu
- "Hepsinde ortak olan ve üstüne eklenenler": tüm makinelerin ortak tabanı (sıcak kahve → espresso) ve üstüne eklenen her özelliğin kaç makinede olduğu, en ucuz sahibi
- "Kahve çeşitleri ne demek?": listedeki makinelerin yaptığı tüm kahveler, dört kapalı başlık altında (sıcak/soğuk × sade/sütlü), en çok çeşitli makinede olmayanlar işaretli; her biri için ne olduğu ve bardaktaki kaba oranı (`veri/icecek-rehber.json`; oranlar genel tariftir, De'Longhi ml tablosu kullanılmadı)
- "Sırala" kutusu: toplam puan (varsayılan: düşükten yükseğe), tek bir kriter, fiyat ya da kahve çeşidi
- En üstte sabit iki karşılaştırma makinesi (varsayılan ECAM330.80.BXB ve ECAM320.70.TB; detay penceresinden değiştirilir, tarayıcıda hatırlanır); diğerleri puana göre yüksekten düşüğe
- Her satırın altında fark şeridi: sabit makinelerin her birine göre puan farkı; puanı değiştiren her kriter altında hangi özelliğin bu makinede var/yok olduğu ve kaynağı (resmi/Epey)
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
| `veri/icecek-rehber.json` | İçecek açıklamaları, bardak oranları, ad eşlemeleri ve kaynak türü |
| `veri/global.json` | delonghi.com ürün verisi: tarifler, süt sistemi (`veri/topla_global.py`) |
| `data.js` | Sayfanın okuduğu birleşik veri (üretilir) |

```bash
python3 veri/build.py      # data.js'i yeniden üretir
python3 -m http.server 5390
```

Fiyatlar toplandığı tarihe aittir; satın almadan önce satıcıdan doğrulayın.
