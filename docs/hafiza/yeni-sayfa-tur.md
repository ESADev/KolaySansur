---
name: yeni-sayfa-tur
description: /yeni geri bildirim sayfasında yalnız güncel turun kartları gösterilir (TUR sabiti, kart "tur" alanı)
metadata:
  type: feedback
---
Kullanıcı 30 Kas 23:10: "her yeni turda feedback istediklerini koy sadece kafam karışıyor".
**Why:** cevaplanmış eski kartlar sayfayı kalabalıklaştırıp neyin yeni istendiğini karıştırıyor.
**How to apply:** tools/gercek_inceleme.py'de yeni tur açınca TUR'u artır, yalnız o turda sorulacak kartlara "tur": TUR ver.
Cevaplanmamış ama hâlâ gereken kartı yeni tura taşı. Bkz. [[atlanan-sahne-anlatim]].
