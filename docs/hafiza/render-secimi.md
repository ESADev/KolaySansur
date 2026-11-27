---
name: render-secimi
description: Uzun/tam film render etme; kısa, seçilmiş kesitler render et, çok iterasyon yap
metadata:
  type: feedback
---
Tam film ya da uzun bölüm render'ı yok. Değerlendirilecek yerler (atlama sınırları, karartma zor sahneleri,
çeşitlilik matrisi hücreleri) için 10 sn - 2 dk kesitler seç (kullanıcı: "2 dk.lık da kesit alabilirsin"), onları render et; bir kural değişikliğinde aynı
kesit setini yeniden render edip karşılaştır.

**Why:** Kullanıcı (2026-11-27 gece, 2 günlük çalışma öncesi): "çok uzun şeyler render'lamaya başlayıp 4 saat tek
bir film renderlayıp vaktini boşa harcama. akıllı seç nereleri renderladığını ve olabildiğince iterasyon yap."

**How to apply:** Karartma klip seti: analysis.json'dan aday kesitleri seç (çok kişi/az kişi, renk, hareket, zor
sahne), yalnız o aralıkları render et (render --only / kırpılmış girdi). Bir render işi ~15 dk'yı geçecekse böl
ya da kesiti küçült. İlgili: [[render-performance]], [[rule-change-verification]], [[kalici-servisler]]
