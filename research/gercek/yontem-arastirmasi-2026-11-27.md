# Yöntem araştırması (2026-11-27, ajan, %20 araştırma payı)

Soru: giyinik ilişki, öpüşme, karanlık alem, küçük figür, arkadan kadın kaçırmaları ve gömleksiz erkek yanlış alarmı için
başkaları ne kullanıyor? Öncelik sırası:

1. **SenBen** (CVPRW 2026; Florence-2 öğrenci, 241M, kare başına 733 ms / 1.2 GB fp32 4090): 157 filmden 14K kare,
   etiketler kissing / sex implied / sexual activity / sexually suggestive / nudity implied / immodesty. Kod+ağırlık MIT
   (README), veri kapılı; HF ağırlıkları 401 (giriş?), çıkarım kodu henüz yok. Etiket bazında F1 yok (makro 0.594).
   https://arxiv.org/html/2604.08819v1 , https://github.com/fcakyon/senben
2. **İki aşamalı VLM**: ön elemeden geçen çekimlere Qwen2.5-VL-3B / Qwen3-VL-4B (4-bit) evet/hayır soruları. SenBen'de
   Qwen3-VL-8B 5.6 sn/kare, F1 0.469 (özel model daha iyi). Ret riski doğrulanamadı; yedek LlavaGuard, JoyCaption.
3. **Video eylem modeli öpüşme sondası**: Kinetics-400 `kissing`, AVA `kiss`; X3D-M / MoViNet-A2 logitleri. Sınıf
   doğruluğu yayımlanmamış.
4. **Kendi zamansal başlığımız**: SigLIP2 + CLAP + NudeNet özellikleri, 1 sn bölüt, VideoSkip etiketleriyle küçük GRU/1D-conv
   (Ziai 2019 kissing-detector F1 0.95; Amazon Coarse2Fine "sex" 10-30 mAP — zor görev). Korpus büyüyünce.
5. **SDH altyazı**: [moaning]/[kissing]/[panting] anahtar kelimeleri; literatür yok, neredeyse bedava.

Elenen: NPDI/Pornography-2k/LSPD (internet pornosu, film bağlamı yok, explicit indirme). Video-CLIP (ViCLIP/InternVideo2)
için sınıf bazında kanıt yok. Ürünler (VidAngel, ClearPlay) insan etiketçi kullanıyor.

## Deneme: 5. SDH altyazı (10:40) — tek başına RED
Anahtar kelimeler (moan, pant, gasp, kiss, sigh, sex, naked...) ±10 sn: Boys SDH 95 satırdan 7'si olay yakınında
(kesinlik ~%7; "(sighs)", "(gasps)" her yerde), olay 3/4; GoT 0/6, HotD 1/4, Spartacus 2/3 (küfür sayesinde, rastlantı).
SDH olmayan altyazıda ses betimlemesi yok. Sonuç: bağımsız sinyal değil; 4. öneri (zamansal başlık) için ek özellik
adayı olarak kalır.

## Sıradaki
- SenBen ağırlıkları yalnız HF kapılı depoda (fcakyon/senben-q2l-bal, -agg; API 401). GitHub v1.0-results arşivleri yalnız test tahminleri (500 KB), ağırlık değil. → kullanıcının HF hesabıyla erişim istemesi + `huggingface-cli login` gerekir. Gemini 3 Pro bu benchmarkta tag F1 .806 (çevrimdışı değil).
- VLM (Qwen2.5-VL-3B 4-bit): korpusta aday çekim birikince; transformers/bitsandbytes kurulumu kullanıcı onayı ister.
- X3D/MoViNet öpüşme sondası: korpustaki VideoSkip öpüşme aralıklarıyla ROC.
- KARAR (kullanıcı, 11:00): SenBen veri seti üzerinde kendimiz eğitim YAPMAYACAĞIZ (lisans: yalnız ticari olmayan
  araştırma, türev paylaşımı yasak; ağırlıklar yayımlanmamış). Yayımlanırsa yeniden değerlendirilir.

## Giyinik cinsellik / öpüşme / iç çamaşırı için yerel aday modeller (13:00 alt ajan araştırması)
Hazır, ince ayarlı bir sınıflandırıcı yok. İki gerçekçi yol:
1. **Küçük VLM, aday çekimlerde evet/hayır, cevap Yes-token logit'inden** (ret metni üretilmez). Aday:
   Qwen3-VL-2B-Instruct (Apache-2.0, llama.cpp GGUF), InternVL3-2B, SmolVLM2-2.2B, Moondream2. Ret oranı
   kanıtı: VModA (arXiv 2505.23386) — DeepSeek-VL/MiniCPM yanlışlarının %70+'ı ret; LLaVA-1.6 ret %0.7.
   Nötr soru ("iki kişinin dudakları temas ediyor mu?") + kişi/kişi çifti kırpımı.
2. **Öpüşme için eylem tanıma**: Kinetics-400 "kissing" (VideoMAE etiketi 176; Qualcomm Video-MAE hazır ONNX),
   AVA v2.2 "kiss (a person)" id 72 (film karelerinden; mmaction2 checkpoint, ONNX zahmetli).
Diğer: ShieldGemma 2 4B (özel politika metni, BF16 8 GB'a sığmaz), EraX-NSFW make_love (muhtemelen çıplak veri),
RAM++ (kiss/bikini/swimwear/strip/nightclub/bed etiketleri; lingerie yok), LlavaGuard 0.5B (öncelik düşük).
Deney sırası: (1) Qwen3-VL-2B Yes-logit, AUC ≥ 0.85 ve ret < %2 hedefi; (2) VideoMAE kissing çekim AUC;
(3) RAM++ etiket AUC. Kare seti: 4 GT bölümü + korpus VideoSkip "kiss" aralıkları, zor negatifler temiz dizi.

### Deney sonucu: VideoMAE-K400 "kissing" (Boys tam bölüm, 679 çekim, CPU) — REDDEDİLDİ
Gerçek öpüşme çekimi (5:34) 0.59; temiz en yüksekler 0.50 (15:20 anne-kız sarılma), 0.46, 0.38 (4:58 yakın duran
çift konuşuyor). Yakın iki yüzü öpüşme sayıyor; ayırmıyor. Aynı bölümde Qwen3-VL "opus" ara sonucu: öpüşme 0.89,
140 temiz çekimde maks 0.05.

### Qwen3-VL-2B ara sonuç (Boys, 400/806 çekim, çekim ortası tek kare)
- opus (öpüşme): olay 0.89, temiz maks 0.22 (30:48, kulüp sonrası). ic: Deep tacizi 0.53, banyo 0.45; temiz maks
  0.78 (30:36, kulüp sahnesi bitişi — büyük olasılıkla aynı sahne, GT sınırı dar).
- Kulüp (29:44-30:19) tüm sorularda ≤ 0.33 (mekan/çıplaklık/aile-uygunluğu, 448 ve 896 px). Kareye baktım: çekim
  ortası karanlık bar, atletli erkekler, çıplaklık görünmüyor → sorun model değil örnekleme; sahne bağlamı tek
  karede yok. Bu tür sahneyi dış ref (VideoSkip) kapatıyor; VLM'in hedefi öpüşme + iç çamaşırı/taciz.

### Qwen3-VL-2B Boys TAM bölüm (696 çekim, çekim ortası kare, CPU ~8 sn/çekim yük altında)
- opus: öpüşme 0.89; 679 temiz çekimde maks 0.22 → 0.5 eşiği temiz ayırıyor (tek öpüşme olayı, GoT bekleniyor).
- ic: taciz 0.53, banyo 0.45; en yüksek "negatif" 30:36 = 0.78 → kareye baktım: güvenlik monitöründe iç çamaşırlı
  kadınlar, kulüp sahnesinin devamı (GT sınırı dar, gerçek pozitif). 23:07 (0.40) tacizin hemen sonrası Deep'in
  ofisi; 31:43 (0.30) Starlight kostüm, omuzlar açık — sınırda.
- Kulüp çekimlerinin ortası temiz göründüğü için VLM görmüyor; çok kareli örnekleme ya da dış ref gerek.
- Entegrasyon taslağı: tara aşamasında aday çekimler (kişi ≥ 1) için 1-3 kare VLM, opus ≥ 0.5 → "opusme" tohumu,
  ic ≥ 0.5 → "yakinlasma" tohumu; mevcut komsu/sekans/devam katmanları genişletir. GPU'da Vulkan/CUDA derlemesi
  ile hız ölçülmeli (CPU tam bölüm ~1.5 sa).

### Qwen3-VL-2B GoT TAM bölüm (968 çekim)
- opus: Tyrion öpüşme 0.60; kule (Jaime-Cersei, giyinik ilişki — dedektörlerin kaçırdığı) 0.92; genelev 0.58.
  Temiz en yüksekler: 40:48 = 0.77 ve 44:47 = 0.28 Kış Hisarı şöleni, kalabalıkta öpüşen çiftler (GT'de yok, büyük
  olasılıkla gerçek); 27:21 = 0.40 Ned-Catelyn sarılma. 793 temizde ≥ 0.5 yalnız 1.
- ic: genelev 0.79, soyma 0.46; temiz maks 0.37. cins: hiçbir olayda ≥ 0.5 değil (işe yaramıyor).
- VideoMAE skoru GoT'ta yok (durduruldu).
- decide'a bağlandı: WORK/vlm.json varsa VLM_OPUS (0.5) → "yakinlasma" tohumu; VLM_IC kapalı (kullanıcı kararı).
- A/B VLM_OPUS (4 bölüm, dış ref kapalı): None → 0.5: GoT 4/6 → 5/6, kaçan 19 → 10 (Tyrion öpüşme %10 → %100),
  fazla 65 → 68 (40:47 şölen öpüşmesi). Boys/HotD/Spartacus aynı. 0.3: +27:21 Ned-Catelyn sarılma. KABUL 0.5.
- AÇIK: vlm.json şimdilik elle (scratchpad/vlm_bolum.py, CPU ~1.5 sa/bölüm). Hattâ almak için: llama.cpp CUDA/
  Vulkan derlemesi + tara aşamasında yalnız kişi içeren çekimler; GPU tek iş kuralı → korpus işçisi içinde sıralı.
- 3 kareli VLM ile HotD (klipler): VLM_OPUS 0.5 → kaçan 28 → 4, fazla 38 aynı. Spartacus aynı (kaçan 0).
- 3 kareli VLM Boys (696 çekim): opus öpüşme 1.0 (temiz maks 0.25). ic: taciz 0.53, KULÜP 0.53 (tek kare 0.01),
  banyo 0.63; temiz ≥ 0.5 yalnız 30:36 (kulüp devamı, güvenlik monitörü). VLM_IC 0.5 Boys'taki 3 kaçan olayı
  kapatır; ama iç çamaşırı/mayo atla-mı-karart-mı kullanıcı kararı → varsayılan kapalı, A/B ile sunulacak.
- 3 kareli VLM, 4 bölüm A/B (tools/gercek_ab.py, out/gercek/ab/): VLM kapalı kaçan 108 / fazla 241 →
  VLM_OPUS 0.5: 75 / 244 (GoT 19→10, HotD 28→4) → + VLM_IC 0.5: 64 / 248 (Boys 61→50, fazla +4).
  VLM_OPUS 0.5 varsayılan kalır; VLM_IC kullanıcı kararına kadar kapalı (karartma inceleme sayfasında sorulacak).

## Dilimli NudeNet (SAHI tarzı) — REDDEDİLDİ (2026-11-28 01:10)
- 1 fps, tam kare vs 3×3 örtüşmeli yarım-boy dilimler (CPU), After Hours iki klip.
- Hedef kaçaklar: pencereden ilişki 21:48 tam 0.00 → dilim 0.10; duvar resmi 37:12 tam 0.01 → dilim 0.14. Yakalanmadı.
- Dışarıda dilim ≥0.3: 10/218 ve 9/118 kare (tam karede 4 ve 0). 20:08-20:17 tepeler zaten yakalanan topless olayı.
- Sonuç: küçük/arka plan içeriğin sorunu çözünürlük değil (pencere/resim içeriği karanlık-bulanık, dilimde de seçilmiyor).
  Bu sınıf dış referansa (VideoSkip) bırakılır; hizalama iyileştirmesi daha verimli.

## VLM "yatak" sorusu — KABUL, eşik 0.3 (2026-11-28 02:50)
- tools/gercek_vlm_soru.py: korpus, iyi hizalanmış listelerde ilişki/yakınlaşma etiketli 127 çekim (in bed, sensual,
  rape, sex scene, "Sex 2"...) + 476 olay dışı çekim, orta kare.
- AUC 0.777. ≥0.3: poz %15, neg %0.6 (3/476). Poz 127'nin 97'si sistemce zaten atlanıyor; kalan 30'dan 4'ünü yeni
  yakalar (A Beautiful Life 14-15. çekim örtülü ilişki 0.44, About Time 0.36-0.60), 2 yeni fazla (en yüksek neg
  About Time 0.76 — listede yok, bakılmadı).
- Düşük duyarlılığın sebebi büyük ölçüde etiket gürültüsü: liste bütün sahneyi işaretler, çekimlerin çoğu yüz/konuşma.
- Uygulama: vlm.SORU["yatak"], video.VLM_YATAK 0.3. Eski vlm.json'lar yalnız eksik soruyla tamamlanır (vlm.bitti
  _sorular'a bakar); korpus işçisi boşta geri doldurur. GT 4 bölümde A/B henüz yok (yatak puanı yok) — SIRADA.
- GT A/B (2026-11-28 02:50, ≥2 kişili çekimler puanlandı): VLM_YATAK None / 0.3 / 0.5 → tek fark GoT 46:59-48:04
  +65 sn fazla (0.3 ve 0.5 aynı; çekim yatak 0.54). Kaçan değişmedi (GT'de örtülü ilişki örneği yok).
  Kare denetimi (ben): Ned-Catelyn yatakta, giyinik, kürk altında sarılı konuşuyor. GT "temiz" demişti; SINIRLAR
  "seks öncesi/sonrası çarşaf altında sakin yatak sahnesi atlanır" ile çatışıyor → KULLANICIYA SORU (yazılı senaryo).
  Karar gelene kadar 0.3 (kaçan fazladan kötü).
- Korpus etkisi (geri doldurma bitti, 2026-11-28 13:00, zayıf hizalılar hariç): None 71/116 kaçan 943 uzak fazla 884
  | 0.3 75/116 kaçan 776 (−167) uzak fazla 914 (+30, After Hours 28) | 0.5 72/116 kaçan 836. 0.3 KALIR.
  Kazananlar: A Beautiful Life −61, Black Bag −58, Allied −30, Alien −10.

## Bağımsız ajan araştırması: arka plan içerik + görsel kanıtsız bağlam (2026-11-28 14:05)
- Öneriler (öncelik sırası): 1) ses: CLAP/PANNs ile ses sürekliliği ve inleme/nefes ipuçları; 2) SDH altyazı
  "[moaning]" regex + diyalog penceresine küçük LLM; 3) tüm çekim sinyallerini ±N çekim penceresinde birleştiren
  küçük model (VideoSkip etiketiyle, film bazlı CV); 4) kişi kırpığı + aydınlatma ile arka plan taraması; 5) çok
  kareli video-VLM (SmolVLM2-2.2B Apache, Qwen3-VL çoklu görüntü), GPU Q4.
- Altyazı: korpusta gömülü İngilizce altyazı yok (0 dosya) → dış servis gerekir, şimdilik dışarıda.
- İnleme CLAP istemi daha önce GoT'ta AUC 0.50-0.62 (zayıf). YENİ: ses SÜREKLİLİĞİ. BHC kulübü CLAP benzerliği
  içeride 0.62-0.96, dışarıda 0.19-0.42 (SigLIP 0.76-0.90 / 0.68-0.78). video.SES_SIM (kapalı) eklendi; GT
  GoT/Boys + korpus A/B için ses.npz toplu çıkarılıyor (HotD/Spartacus klip videoları diskte yok).
- SES_SIM A/B (2026-11-28 15:00): GT GoT 0.8 kaçan aynı, fazla 134 → 161; 0.7 kaçan 10 → 6, fazla 290; Boys aynı.
  Korpus (yeni filmlerle 149 olay): None 92 kaçan 1667 uzak 986 | 0.8 102 kaçan 1310 (−357) uzak 1328 (+342) |
  0.7 105 kaçan 1209 uzak 1685. Kazanan: Blade Runner 2049 −121, About Time −95, Clockwork −68 (+129 fazla),
  Flash Gordon −60. Takas ~1:1 ve temiz GT'de yalnız fazla → KAPALI. Ses sürekliliği tek başına mekân sınırı
  değil (müzik sahneler arasında taşıyor). Belki görsel+ses birlikte (ikisi de ≥ eşik) — sonraki deneme adayı.
- YAY_BIRLIKTE (0.8 görsel, 0.7 ses): GoT kaçan 10 → 4 ama fazla 134 → 301; Boys aynı; korpus kaçan 1667 → 1158,
  uzak fazla 986 → 1684. REDDEDİLDİ. Sonuç: çekim düzeyi gömmelerle (görsel, ses, ikisi) yayılım ailesi kapandı —
  fazla maliyeti hep kazanca eşit ya da büyük. Sıradaki aday kişi kırpığı (arka plan kişisi) ya da çok kareli VLM.
- Kişi kırpığı + CLAHE + NudeNet (2026-11-28 15:55, CPU; 3 kare/çekim; güçlü + zayıf ≥0.2 kişi kutuları):
  BHC kulüp 50 çekim: ≥0.5 tam 2 → kırpık 4; ≥0.3 2 → 7. BHC kulüp dışı 0/16. GoT temiz 150 çekim: ≥0.5 0 → 1,
  ≥0.3 0 → 9. Kazanç küçük (kulüp hâlâ %8-14), maliyet kişi başına NudeNet. REDDEDİLDİ (şimdilik).
  Kulüp sınıfı için kalan aday: çok kareli VLM (GPU) — "arka planda çıplak/yarı çıplak dansçı var mı".

## Karartma: maske kararlılığı araştırması (2026-11-28 23:25, ajan)
- Sızıntı kökü adayı: prop_cutie.py tek nesneli döngü (kişiler ayrı izleniyor, birlikte softmax yok) → maskeler
  üst üste binebilir. Öneri 1: Cutie çok nesneli birlikte normalize + RTMDet karelerinde argmax; başka izin SCRFD
  yüz kutusu (+%35 yukarı) kadın maskesinden çıkarılır (örtüşmede siyah tarafı).
- Yüz titremesi: iz bazında histerezis (aç 2-3, kapa 4-6 kare), 5 nokta + One-Euro elips, profil oranı kapısı;
  optik akışla maske taşıma (örtülmede risk). SAM2.1-tiny add_new_mask (Apache) A/B adayı; DEVA CC BY-NC-SA (kod değil
  fikir), XMem++ GPL. Depth-Anything-V2-Small (Apache) derinlik sırası yedek.
- Uygulanan (23:30): FACE_PARSE_HOLD — SCRFD kutusu yerindeyken BiSeNet maskesi < 0.5 × son sağlam ise son sağlam
  maske kutu kaymasıyla taşınır (Allied 22 sn profil: maske 37k → 0.5k px kareden kareye).
- SIRT_KAFALI 0.01 (prep.py, 23:30): kafalı-yüzsüz izde sırt skoru kadın → kadın. Atlama GT dört kümede birebir aynı
  (GoT 5/6 10/134, Boys 2/4 61/40, HotD 4/4 4/38, Spartacus 3/3 0/98). Karartma #3 (About Time) sarışın işaretlendi.
