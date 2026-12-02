---
name: onplan-sirt-omuz
description: "Odak dışı ön plan sırtı (omuz üstü çekimde arkadan görünen kişi) cinsiyeti — hangi sinyal çalışır, hangisi çalışmaz (2 Ara 2026)"
metadata:
  type: project
---

Omuz üstü (karşılıklı) çekimde ön planda kadrajı boydan kaplayan, yüzsüz, bulanık sırt/ense: BB S01E01 6:07-6:36
Skyler ve 10:44 sarışın kadın açık kalıyordu; ambulansta Walt'ın ensesi ise kadın sayılıyordu (ters yön, fazla).

Çalışmayanlar (ölçüldü, RED):
- Sırt skoru + boy (KS_ONPLAN_H): korpusta 218 iz, ~%10 kadın; erkek ensesi aynı skor bandında.
- VLM "kadın mı" kırpımı (vlm_iz "kafasiz"): Skyler 0.65, koltuk/bacak 0.74 → ayırmıyor.
- Ters çekim renk histogramı (_reverse_shot): bu izler %97 karanlık (RS_DARK eleği); karanlık dilimi atınca kalan
  %2 kütle erkeklere benziyor.

Çalışan (KABUL, KS_OMUZ varsayılan açık): prep._omuz_ustu — sırt, komşu çekimlerdeki yüzlerin cinsiyetini alır
(bu çekimde erkek yüz + ±2'de kadın yüz → kadın) + (D) aynı kamera kurulumu: çözülmemiş aday ±10 çekimdeki kadın
adaya renk ≥0.75 ve kadraj x konumu ≤0.15 ile bağlanır. Korpus 39 iz, atlama farkı 0, kırpımda ~%40 kadın.

**Why:** Bulanık ön plan sırtı tek başına cinsiyet taşımıyor; bilgi kurguda (karşı çekim) — üç kör deneme saatler aldı.
**How to apply:** Yüzsüz iz cinsiyetinde önce sahne yapısını (karşı çekim, aynı kurulum) düşün; yeni piksel sinyali
denemeden önce erkek ense örnekleriyle aynı bantta mı diye bak. Renk histogramı analiz akışında yoktu (tools/gercek_renk.py
elle) — artık __main__ analyze ve bolum_izle'de. Bkz. [[rule-change-verification]], [[atlama-ab-yontemi]].
