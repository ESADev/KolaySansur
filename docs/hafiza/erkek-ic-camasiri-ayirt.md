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
Uygulanan yol (1 Ara): vlm.ic_kadin_puanla + KS_IC_KADIN=0.5 → A/B KABUL (kaçan 0, uzak −12), varsayılan.

ATLAMAYI KALDIRMAK BANDI AÇAR — ikinci yarı (1 Ara, BB v2 denetimi): atlama düşen erkekte avret bandı da düşüyordu.
Bant giysi modeline (ATR) bağlı, ATR'de iç çamaşırı sınıfı yok → külot şeridi kaplayınca ten oranı 0.04 < 0.08 = "giyinik";
kalça güveni 0 olan karede (önlük, bulanık, arkadan) poligon boş. Üstelik v1'de zaten görünen karavan çekimi de bantsızdı
ve v1 denetiminde 30 sn'lik ızgara örneklemesi bunu kaçırdı. Düzeltme avret.py KS_AVRET_IC / KS_AVRET_KALCA / KS_AVRET_ALT.

**Why:** Statik etiketçiler (danbooru sözlüklü) iç çamaşırını kadın bağlamıyla öğrenmiş; iç çamaşırlı erkeğe "1girl" diyor.
**How to apply:** Bir atlama kuralını gevşetince (erkek kapısı, ic_kadin) açılan aralıkları ayrıca listele ve ÇIKTI
videoda o anların karelerine bak (bant var mı) — ızgara örneklemesi yetmez. İç çamaşırı/çıplaklık kuralında cinsiyet gerekiyorsa JoyTag/NudeNet/SigLIP'e güvenme, çekime doğrudan VLM
sorusu sor ve A/B'de CHL 1138 (kadın) + BB Walt (erkek) ikilisini kontrol örneği yap. Bkz. [[atlama-ab-yontemi]], [[atlama-sinirlari]].

**1 Ara 17:00 (v4 denetimi):** erkek_bant_denetim yalnız *bantsız iz* arar; "iz açık ama bant kaymış" ve "kişi kısa izlere
bölünmüş, parçalar bantsız" durumlarını görmez. Bunlar ancak çıktıdan iç çamaşırı sahnelerini saniyede 4 kare tarayınca
çıktı (BB 41:24-41:35 kaynak). Teslim öncesi: iç çamaşırlı erkek sahnelerini çıktıdan yoğun tara. Çekim yayılımı kuralında
JoyTag ten etiketi tek başına yetmez (sınıf/parti kalabalığı); alt gövde etiketi (ALT_ETIKET ≥ ALT_ESIK) şartı gerekir.
