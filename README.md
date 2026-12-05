# ☕ De'Longhi Alma Rehberi

Tek marka üzerinden kahve makinesi alma rehberi: Türkiye'de **satışta olan** De'Longhi makinelerinin
özellikleri, fiyatları ve "neden bu fiyatta?" açıklaması.

**Canlı sayfa:** https://argedik.github.io/delonghi-alma-rehberi/

## Kaynaklar

- [epey.com](https://www.epey.com/kahve-makinesi/): filtre `DeLonghi` + `Satıştakiler`, sıralama `En Düşük Fiyat`
- [shop.delonghi.com.tr](https://shop.delonghi.com.tr/): resmi fiyat ve teknik özellikler

İki kaynağın çeliştiği özellikler sayfada ⚠ ile işaretlenir.

## Durum

- [x] En ucuz model (ICM 16210) için tam özellik sayfası
- [ ] Satıştaki tüm modeller
- [ ] Tip / fiyat / özellik filtreleri

## Yerelde açma

```bash
python3 -m http.server 5390
```

Veriler `data.js` içindedir. Fiyatlar toplandığı tarihe aittir; satın almadan önce satıcıdan doğrulayın.
