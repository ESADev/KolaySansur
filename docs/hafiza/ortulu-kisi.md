---
name: ortulu-kisi
description: Başkasının arkasında kalan yüzsüz kadın (BB 1387 parti) — maskeli kırpım + VLM "kadın mı" denendi, ayırt edici değil (3 Ara)
metadata:
  type: project
---
BB S01E01 12:15 parti: sarışın kadın 1387 adamın (1379) arkasında, yalnız saçı görünüyor. Yüz yok, baş kutusu yok,
JoyTag kırpımda öndeki adam yüzünden "1boy 0.8", beden −0.03 → hiçbir VLM aday listesine girmiyor (v13 geri bildirimi I).

Denenen (3 Ara gece): "örtülü aday" = yüzsüz, ≥5 örnek, kişi ≥0, beden <0, sınır kutusunun ≥%30'u başka maske (BB 24 iz);
kırpım iz maskesi dışı gri. KADIN_SORU sonucu: erkek kıyafet parçaları 0.6-0.9, 548 (erkek öğrenci sırtı) 0.85, hedef 1387
0.52-0.82. Kural (≥%75 kırpım ≥0.70) ~10 erkeği karartıp 1387'yi kaçırırdı → REDDEDİLDİ, kod geri alındı.

**Why:** Gri zeminli maskeli kırpım VLM'i "kadın" tarafına itiyor; parça (saç tutamı / kumaş) kimlik için yetersiz.
**How to apply:** Örtülü kişide maskeli kırpım + cinsiyet sorusu yeniden denenmesin. Aday yönler: bulanık arka plan yerine
gerçek bağlamlı kırpım + "arkadaki kişi" sorusu, ya da saç rengi/uzunluğu tabanlı sinyal; önce bu 24 izle pozitif kontrol.
İlgili: [[ccip-identity-limits]], [[genderage-karanlik]].
