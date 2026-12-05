---
name: imdb-parents-guide
description: IMDb Parents Guide (film/bölüm) sahne bazlı içerik bilgisi — atlama/bant denetiminde kaynak olarak kullan; harness'a scraper ile (Chrome'suz) ver
metadata:
  type: feedback
---

Kullanıcı (1 Ara 2026 21:50): "imdb'nin parents guide kısmında kıymetli bilgiler oluyor hep ilgili bölümün veya filmin.
onları okuyup onları da kullan. claude code harness kullanan kullanıcımızın harness'i de kullansın. (o verileri çekecek
bi scraper ekleyebiliriz. illa chrome erişimi olmasına gerek kalmasın harness'ın)"

**Why:** Parents Guide "Sex & Nudity" maddeleri sahneyi tarif eder (ör. "a man drives an RV in his underwear"); denetim
kapsamı kurala bağlı kaldığında kör nokta oluşuyor (BB 0:30 kokpit kaçağı), bağımsız bir kanıt kaynağı.
**How to apply:** Her yeni film/bölümde (bolum_izle akışı) Parents Guide'ı çek, maddeleri denetim kontrol listesine
çevir: her maddeye karşılık gelen sahneyi bul ve çıktıda kapalı olduğunu gör. Bu kullanıcı açık izin verdiği için IMDb'ye
istek dış iletişim yasağının istisnası (yalnız IMDb, yalnız başlık kimliği; kişisel veri yok). Scraper repo içinde
(tools/), düz HTTP, Chrome/MCP gerektirmez. Bkz. [[uzun-render-dondur]], [[denetim-pozitif-kontrol]].
