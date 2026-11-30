---
name: insan-benzeri-nesne
description: "Manken başı, maske, oyuncak figür, heykel kişi diye kararıyor (#17 #20); 2026-11-30 gece denenen 5 sinyalin hiçbiri güvenli ayırmadı"
metadata:
  node_type: memory
  type: project
  originSessionId: 57432042-5117-4215-a78b-a5963bc9cde3
  modified: 2026-11-30T01:32:17.142Z
---

Kafasız, kişi skoru ≈ 0 (0..0.008) izlerin bir kısmı nesne (Argo makyaj karavanı manken başları 613/615/618/626,
Princess Bride oyuncak 152, perde, araba), bir kısmı gerçek kadın (GoT 5601/6919, Argo 561, 191, Boys 1917).
Korpusta bu bantta 249 kararan iz; 20'lik örneklemde ~10 nesne / 5 kadın.

Reddedilen (ayrıntı research/gercek/GECE_PLANI.md 30 Kas):
- JoyTag no_humans: yüzsüz beden kırpımlarında da 0.8+.
- VLM "gerçek insan mı" (Qwen3-VL-2B): peruklu manken başlarını insan, gerçek çıplak kol/bacağı insan değil dedi.
- SigLIP2 kişi skoruna manken/heykel/oyuncak/maske negatif istemleri: gerçek kadını da eksiye itti, 615 ve 152 kişi kaldı.
- Hareketsizlik (kamera telafili artık oranı): oturan kadınlar mankenlerle aynı bantta (0.7-0.9).
- Eşikle kesmek (kişi < 0.008): kadınların ~%25'ini açar.

**Why:** Saatler harcandı; hepsi kaçan riski taşıdığı için geri alındı. Hata fazla-karartma yönünde.
**How to apply:** Bu sorunu yeniden açarsan yukarıdakileri tekrarlama. Kalan fikirler: insan-benzeri negatiflerle
küçük bir doğrusal sonda (SigLIP gömmesi üstüne, elle etiketli ~100 iz gerekir) ya da sahne bağlamı (vitrin, raf).
Bkz. [[ccip-identity-limits]], [[rule-change-verification]].
