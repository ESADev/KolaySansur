---
name: gercek-mod
description: "Canlı çekim film/dizi modu (2026-11-25 başladı) — mimari, JoyTag, test verisi kaynağı"
metadata:
  node_type: memory
  type: project
  originSessionId: 57432042-5117-4215-a78b-a5963bc9cde3
  modified: 2026-11-26T06:20:23.496Z
---

Kullanıcı (2026-11-25): aynı projenin ikinci modu, ayrı branch değil; klasörler karışmasın; anime'de oturan
kurallar doğrudan kullanılsın, yalnız muadil modeller seçilsin.

- Mimari: `kolaysansur/mod.py` arka uç (kimlik/yüz/kafa), analysis.json'da `"mod"` alanı; gerçek mod
  kodu `kolaysansur/gercek/`, modeller `models/gercek/`, araştırma `research/gercek/`, çıktılar
  `out/gercek/`, videolar `~/Videos/gercek/`. Anime kararları refactor sonrası birebir aynı (snap.py).
- **JoyTag** (fancyfeast/joytag, Apache-2.0, model.onnx var): danbooru sözlüklü ama fotoğrafta çalışan
  etiketleyici — kural etiketlerinin 203/227'si sözlükte. WD tagger'ın doğrudan muadili. 45 ms/kare CUDA.
- Torrent: nyaa yalnız anime (canlı çekim için boş döner); `https://apibay.org/q.php?q=...` + rqbit çalışıyor.

- **Kafa açma kuralı (kullanıcı, 2026-11-25):** gerçek modda iki ayrı odak.
  (1) `kadin` seviyesi (all_women) = tesettür: her yetişkin kadın, giyimi uygun olsa da, YALNIZ yüz açık
  (saç, kulak, boyun kararır) — piksel yüz maskesi (face parsing), dikdörtgen değil. Anime'de saç önemsizdi,
  gerçekte değil. (2) Alt seviyeler = yalnız kötü giyinenler: uygun giyinene hiç dokunulmaz; kötü giyinenin
  kafası (yüz + saç) açık kalır, gerisi kararır — "uygun giyinenin saçı görünüyor da bunun niye görünmüyor"
  tutarsızlığı olmasın. (3) Öncelik: önce bu, +18 sahne atlama/ses analizi en sona.
- **Çıplaklık gerçek modda birinci öncelik (kullanıcı, 2026-11-26):** anime'de "aşırı explicit'te
  kullanılmaz, cinsel organ algılamaya uğraşma" denmişti; gerçek dizilerde (GoT) açık meme, açık popo,
  full frontal, cinsel organ beklenenden çok sık → bu sahneleri kesinlikle atlamak iyi yapılmalı. Ayrıca
  kısmi açıklık / hatları belli eden dar kıyafet / erotik ses: bir kısmı atlanır, bir kısmı sansürlenir.
  Test: GoT S01E01. Tesettür işi kullanıcı onayıyla bitince başlanır (research/gercek/YAPILACAKLAR.md).
- Kafası görülmeyen iz ≠ kişi olmayan parça (kullanıcı): sırtı dönük kadın da karartılmalı ama yanlış
  kararma artmamalı. SigLIP2 kisi/sirt skoru + iz ≥ 5 örnek (gercek/prep.py).
**Why:** Bu kararlar ve bulgular kodda tam yazmıyor; mod ayrımı kuralı kullanıcı isteği.
**How to apply:** Gerçek mod işinde aynı klasör ayrımını koru; kuralları değil analizciyi değiştir.
İlgili: [[kolaysansur-project]] [[batch-atlama-raporu]]
