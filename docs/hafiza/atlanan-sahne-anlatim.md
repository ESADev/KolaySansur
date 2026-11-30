---
name: atlanan-sahne-anlatim
description: Atlanan sahneyi yazı/ses ile anlatma özelliği — harness-agnostik LLM, Piper TTS, karartılmış ekran + ses modu (2026-11-30 talimatı, ~22:30'da başlanacak)
metadata:
  type: project
---
Kullanıcı 2026-11-30 10:25: 24 saat aralıksız geliştirme; 12 saat sonra (~22:30) atlanan sahnelerin yazıya ve sese
dökülmesine geç. Kararlar/fikirler:
- Anlatımı bir LLM yapar ama yerel olması gerekmez: kullanıcının kendi harness'ı (Claude Code, Codex, opencode) bağlanır.
  Harness'ı olmayana anlatım yok. Kolay bağlanacak sistem kurulacak; önce araştırma ajanı.
- Ses için Piper (yerel TTS) aday.
- Ek mod: atlamak yerine ekranı karart, konuşma + altyazı kalsın; erotik ses algılanırsa ses de kapanır.
- Harness'a sahne illüstrasyonu ürettirme fikri (abartı olabilir, değerlendir).
- Örnek çıkar, jüri alt ajanlarına onaylat.

**Why:** Atlama hikâyeyi koparıyor; kullanıcı izleyicinin ne kaçırdığını haramı görmeden bilmesini istiyor.
**How to apply:** Ayrıntılı talimat research/gercek/GECE_PLANI.md "KULLANICI TALİMATI (30 Kas ~10:25)". Bkz. [[atlama-sinirlari]], [[kullaniciya-haram-gosterme]].
