---
name: batch-atlama-raporu
description: Toplu render sonrası her atlamanın kare ızgarasını otomatik çıkar; yanlış atlamaları kullanıcıdan önce gör
metadata:
  type: feedback
---

Haikyuu S1 gece kuyruğunda 8 bölüm bitti; E01'deki 21 sn atlamanın tamamı yanlış alarmdı ve bunu
kullanıcı sordu ("ilk bölümde nereyi atlamış yahu"). Bakınca S1'de 10 atlamanın çoğu yanlıştı
(erkek şortu → etek odak, bulanık kollar → nude, iki erkek → kiss).

**Why:** Toplu işte kalite kontrolü insan gözüne kalmıştı; her bölüm bitince atlamalara bakan mekanizma yoktu.
**How to apply:** Kuyruk betiğine bölüm bitince `decision_orta.json`'daki her atlama için kaynak
kareden 2-3 karelik ızgara + sebep yazan adım koy (out/<seri>/atlamalar/), raporlarken önce bunu gözden geçir.
