---
name: atlama-ab-yontemi
description: "Atlama kuralı değişikliği nasıl sınanır ve kabul edilir — tools/ab betikleri, kabul ölçütü, set klibi kontrolü (30 Kas gecesi 7 kabul / 8 red)"
metadata:
  node_type: memory
  type: project
  originSessionId: 57432042-5117-4215-a78b-a5963bc9cde3
  modified: 2026-11-30T05:22:38.335Z
---

Atlama (decide) kuralı değişikliği için akış:
1. Kuralı ortam değişkenine bağla, varsayılan kapalı (KS_*).
2. Önce tek filmde `python tools/ab/dec_fark.py film_slug KS_X=...` ile hedef boşluğun kapandığını ve neyin eklendiğini gör.
3. Tüm korpus: `tools/ab/ab_gen.sh taban ""` + `tools/ab/ab_gen.sh ad "KS_X=..."`, sonra `tools/ab/ab_kars.py taban ad`.
   Taban, aynı kod durumunda yeniden koşulmalı (varsayılan değişince eski taban geçersiz).
4. Kabul ölçütü: kaçan düşüşü ≥ uzak fazla artışı (30 Kas kabulleri: −56/+26, −83/+29, −59/+34, −76/0, −72/0, −132/+33).
   Tek filme yaran kural reddedilir (zayıf yoğunluk: −27 hep CHL). Eklenen fazlanın en büyüğüne kendin bak.
5. Kabulde set.json kliplerinin pencere içi atlamasını eski decision_kadin.json ile karşılaştır; değiştiyse yeniden render.

Tuzaklar: "uzak fazla" listenin kaçırdığı gerçek içeriği de sayar (After Hours sütyen, Allied karanlık soyunma).
Kopuş hakkı / süre sınırı / tohuma benzerlik, meşru ve temiz tolere çekimi ayırmıyor (Cinema Paradiso vs As Good As It Gets).

**Why:** Gece 15 A/B bu akışla 3 saatte koşuldu; betikler önce scratchpad'deydi (reboot'ta kaybolur).
**How to apply:** Yeni atlama kuralında bu sırayı izle; sonuçları research/gercek/GECE_PLANI.md'ye KABUL/RED satırıyla yaz.
Bkz. [[rule-change-verification]], [[arastirma-orani]].
