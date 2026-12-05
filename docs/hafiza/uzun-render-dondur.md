---
name: uzun-render-dondur
description: Tam bölüm render'ından önce aday denetim araçlarını koşup kural setini dondur; render sürerken bulunan kural ikinci sürüme kalır
metadata:
  type: feedback
---
Tam bölüm render'ı (BB ~50 dk, poz GPU'da bile 30-80 dk) başlamadan önce: `tools/erkek_bant_denetim.py WORK` aday 0 olana
kadar CPU'da kural düzelt (Serit önbellekten anında kurulur, render gerekmez), SONRA render. Render başladıktan sonra
bulunan kural düzeltmesi bir sonraki sürüme kalır; yalnız kullanıcıya açık haram gösterecek bir kaçak render'ı durdurur.

**Why:** 1 Ara 2026'da BB v4 14:27, 14:42, 15:02, 15:42'de dört kez başlatıldı (her seferinde yeni bant kuralı) —
~1 saat GPU ve 18:00 karar penceresi boşa gitti. Kuralların hepsi önbellek üzerinde dakikalar içinde sınanabiliyordu.
**How to apply:** Sıra: önbellek hazırla (avret.hazirla) → denetim aracı + "yeni açık iz" kare tablosu → düzelt/tekrarla →
dondur → render → acilan_denetim. Bkz. [[rule-change-verification]], [[erkek-bant-son-care]].

**Ek (1 Ara 20:50):** "Dondur" adımı artık `tools/ic_sahne_tarama.py WORK KARAR --kaynak ONEK` ile yapılır: kaynak kare +
Serit maskesi, render gerekmez, ~10 dk. Kapsam ±1 komşu çekim (kaçakların ikisi komşudaydı: 701, 738). v1→v7 her kaçak
bununla render'dan önce görülebilirdi.

**Ek (1 Ara 22:45, kullanıcı):** "tüm bölümü render etmek yerine o önemli kısımları kırpıp onları sokup emin olsana önce".
Akış: (1) kaynak taraması BAĞIMSIZ kapsamla (kuralın seçtiği çekimler + etiket kanıtlı çekimler; kural kendi kör noktasını
seçemez: 0:30 çekim 7 ve 54:12 çekim 749 böyle kaçtı), (2) kilit çekimler `render --only a-b,c-d`, (3) sonra tam render.
