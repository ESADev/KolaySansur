---
name: erkek-ic-camasiri-ayirt
description: İç çamaşırlı erkeği kadından ayırmada statik sinyallerin hepsi başarısız (JoyTag 1girl, NudeNet yüz, SigLIP2) — VLM ic_kadin sorusu yolu
metadata:
  type: project
---
Breaking Bad 1x01'de Walt'ın beyaz külotu JoyTag'de 'panties' 0.51-0.69 → ic_seksi kuralı açılış/çöl sahnelerini (~80 sn)
atlıyordu (kullanıcı kuralı: erkekte bant karartılır, atlanmaz). "Çekimde işaretli kadın izi yoksa düşür" kapısı A/B'de
RED (CHL araba yıkayan kadının izi işaretli değil, kaçan +10). Ayırıcı arandı, hiçbiri ayırmıyor: JoyTag 1girl Walt'ta
0.61-0.93 (!), NudeNet FACE_FEMALE Walt ≤0.57 / kadın 0.16, SigLIP2 kare kadın−erkek farkı karışık, vlm_iz Walt'a sorulmamış.
Uygulanan yol (1 Ara, koşulmadı): vlm.ic_kadin_puanla + KS_IC_KADIN kapısı.

**Why:** Statik etiketçiler (danbooru sözlüklü) iç çamaşırını kadın bağlamıyla öğrenmiş; iç çamaşırlı erkeğe "1girl" diyor.
**How to apply:** İç çamaşırı/çıplaklık kuralında cinsiyet gerekiyorsa JoyTag/NudeNet/SigLIP'e güvenme, çekime doğrudan VLM
sorusu sor ve A/B'de CHL 1138 (kadın) + BB Walt (erkek) ikilisini kontrol örneği yap. Bkz. [[atlama-ab-yontemi]], [[atlama-sinirlari]].
