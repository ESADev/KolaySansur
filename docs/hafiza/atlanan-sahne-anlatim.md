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

Durum 30 Kas 22:50: araştırma raporu research/anlatim/ARASTIRMA.md (6 adımlı prototip planı). Adım 1 kuyruk
(kolaysansur/anlatim.py: olaylar/hazirla/kareler) bitti. Piper tr_TR-dfki-medium models/piper'da; faster-whisper CPU int8
(CUDA 13 ↔ ctranslate2 CUDA 12 uyumsuz; ses ffmpeg ile dizi olarak verilir). claude -p --json-schema çalışıyor (8 sn);
opencode yavaş (208 sn); codex yeniden giriş istiyor. Tuzak: piper-tts onnxruntime CPU çekip onnxruntime-gpu'yu bozar →
`uv pip uninstall onnxruntime` + `--reinstall onnxruntime-gpu==1.31.1`.

KARAR 30 Kas 23:25 (kullanıcı, Piper örneklerini dinledikten sonra): "idare eder ama seslendirmeye gerek yok aslında.
kullanıcılar ekrandaki açıklamayı okusun daha iyi olur." → TTS/Piper YOK; anlatım yalnız ekranda yazı kartı.

Durum 1 Ara 04:40: SÖZLÜ İÇERİK SÜZGECİ (kolaysansur/sozlu.py) varsayılan açık (A/B kaçan −19, uzak +6). Döküm metni
~5 dk pencerelerle `claude -p --model sonnet --tools ""` şemalı; sınıf saf_erotik/hayal_ettiren → atla + yazı kartı
(sozlu.json "anlatim"), ima_hafif atlanmaz (kullanıcı kararı /yeni sozlu_esik kartında bekliyor). Film başı ~15 çağrı/79 sn.
Kelime listesi yedeği işe yaramaz (hayal ettiren konuşma açık kelime kullanmıyor, küfürler yanlış vuruyor).
ASR TUZAĞI: faster-whisper large-v3-turbo 20 klibin 13'ünde tek parçayı 20-100 sn'ye yayıp sonrasını düşürüyordu →
anlatim.konusma'da UZUN_PARCA_SN=20 üstü parça VAD'siz + condition_on_previous_text=False yeniden dökülür.
