---
name: analysis-speed-fp16
description: Analiz neden yavaş (GPU-bound), TensorRT kurulumu tuzakları, fp16 ölçümleri ve yarım kalan A/B doğrulaması
metadata:
  type: project
---

Analiz benzersiz kare başına ~170 ms (tools/profil.py), ~%85'i saf GPU hesabı: kare atlama/thread düzeni
optimizasyonu en fazla %10-15 getirir. Süreyi belirleyen benzersiz kare sayısı (aksiyon), kalabalık değil
(karakter başına ~15 ms). 2026-11-17 ölçümü.

TensorRT: venv CUDA 13 → `tensorrt-cu13` (uv pip ile kuruldu, kullanıcı onayladı). Yükleme sırası şart:
önce `ort.preload_dlls()`, sonra tensorrt_libs içindeki libnvinfer/plugin/onnxparser RTLD_GLOBAL; ters sıra
CUDA EP'yi de düşürüp CPU'ya geçirir. kolaysansur/gpu.py bunu yapıyor, KS_FP16 env ile model seçiliyor
(boş = eski davranış). EVA02 motor derlemesi 7 GB RAM sınırında OOM oldu, 9-10 GB ver.

Model başına (CUDA → TRT fp16): etiket 83→18 ms, inceltme 30→25, tespit 21→11, kafa 15→6.
TRT fp32 kazanç yok (bazen yavaş) ve bit-exact değil.

A/B (tools/fp16_ab.py, sonuçlar out/prof/): MHA klibinde hepsi-fp16 açılma %0.12 px (gürültü %0.003),
en kötü kare 158 %1.1 — gözle bakılmadı. CSM klibi yarıda kaldı: `out/prof/ab.sh` yeniden çalıştır
(bitmiş koşuları atlar). fp16 hız ölçümü henüz yok (ilk koşu motor derlemesini içeriyordu).

**Why:** kullanıcı "kaliteden ödün vermeyelim, açılmalar olmasın ama hızlandıralım" dedi.
**How to apply:** fp16'yı varsayılan yapmadan önce açılmayı kare bazında incele; geçemeyen model CUDA'da kalsın
(muhtemelen yalnız etiket modeli fp16 büyük kazancın çoğunu verir). Food Wars render'ı hızlandırma sonrasına ertelendi.
