---
name: commit-sir-kapisi
description: Saatlik commit'te sır/kişisel yol grep'i commit'i DURDURMALI (bulgu yazdırıp devam etmek yetmez); 2 Ara e2708f4 ev klasörü yolu push edildi
metadata:
  type: feedback
---
Saatlik commit komutu `git diff --cached | grep ...; git commit ...` biçimindeydi: grep 23 ev klasörü yolu satırı
buldu, çıktı ekrana düştü ama commit + push sürdü (2 Ara, research/gercek/geri13_sahneler.json, odak listesi).
Düzeltme 5ba8849 (liste `~/...`, odak.py expanduser); geçmişte e2708f4'te kaldı (force-push kullanıcı kararı).

**Why:** Kullanıcının kişisel verisi dış servise (GitHub) gitmemeli; tarama yapılıp sonucu okunmadan geçmek taramasızlıkla aynı.
**How to apply:** Kapı biçimi: `if git diff --cached | grep -qE "^\+.*(<SIR_DESENI>)"; then echo DUR; else git commit ... && git push; fi` (desen: kullanıcı adı, e-posta alanı, ev kökü — nabız komutundaki liste).
Yalnız eklenen satırlara (`^\+`) bak. İş dışı yol gereken listelerde `~/` + expanduser kullan.
