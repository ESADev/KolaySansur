---
name: time-estimates
description: Uzun iş süresi tahmini ilk yüzdelerden değil, aynı tür işin geçmiş toplam sürelerinden verilir
metadata:
  type: feedback
---

2026-11-17: İki kez yanlış süre söylendi. (1) Gece kuyruğu "gece biter, bilgisayar kapanır" denildi, sabah
3 bölüm daha sürüyordu → kullanıcı: "oha sabah olmuş bitmemiş mi", "niye o kadar sürüyo lan oha".
(2) Chainsaw Man analizi için %2'deki anlık hızdan (15 kare/sn) "40 dakika" denildi, 1 sa 40 dk sürdü
(bölüm başı sakin sahneler hızlı, sonu yavaş).

**Why:** Analiz hızı sahneye göre 3 kat oynar; ilk yüzdeler temsil etmez. Kullanıcı planını bu tahmine göre yapıyor (yatmak, bilgisayarı kapatmak).
**How to apply:** Bir bölüm analizi+render ≈ 1.5-2.5 sa (aksiyonlu/MHA üst uç), out/logs/*analyze.log
"Analiz bitti ... sn" satırlarından geçmişe bak. Kuyruk kurarken toplam bitiş saatini baştan söyle; ilerleme
ETA'sını %20'den önce verme, verirsen aralık ver. İlgili: [[analysis-speed-fp16]]

Saat damgası (2026-11-30 gece): GECE_PLANI ve zaman_defteri.tsv'ye saat "tahminle" yazıldı (02:30, 03:10, 03:50,
01:55), gerçek saat 01:30 civarıydı; bağlam sıkıştırmasından sonra iç zaman algısı yanlış. Defterdeki saatler
%80/%20 oranını hesaplıyor → yanlış saat oranı bozar. **Kural:** günlüğe/deftere saat yazmadan önce `date +%H:%M`.
