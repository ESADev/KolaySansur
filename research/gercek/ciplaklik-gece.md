# Çıplaklık / cinsel içerik atlaması — gece çalışması (2026-11-27)

## Ölçüm düzeni
- Referans: `research/gercek/gt/<bölüm>.json`. Claude tüm bölümü 2 sn aralıklı küçük karelerle gözden geçirdi;
  kullanıcıya hiçbir kare gösterilmedi. Kategoriler: ciplak / cinsel / yakin (olay), kismi (şeffaf/çok açık giysi;
  tesettür seviyesinde zaten karartılır), erkek_ust (atlama gerekmez).
- `tools/gercek_atlama_olc.py DECISION GT`: olay kapsamı (≥ %80 = yakalandı), kaçan sn, fazla sn (olay/kısmi ±3 sn
  dışı).
- `tools/gercek_tara.py WORK`: 2 fps özellik önbelleği `tara.npz` (NudeNet 640m sınıf güveni ve alanı, Freepik
  4 sınıf, SigLIP2-so400m görüntü gömmesi). Kural/istem/sonda denemeleri GPU'suz yapılır.
- `tools/siglip_metin.py`: SigLIP2 metin kulesi (ONNX, CPU, models/gercek/siglip2_text). Zero-shot istemler için.

## Başlangıç (JoyTag tabanlı mevcut karar, GoT S01E01, kadin seviyesi)
- 6 olaydan 3'ü yakalanıyor, 89 sn kaçıyor, 59 sn fazla.
- Kaçanlar: kule 59:40-59:58 (giyinik ilişki, JoyTag 'sex' 0.1-0.2, tek karede explicit 0.8+), öpüşme girizgâhı
  30:42, soyma başlangıcı 34:18-34:27, Dothraki düğününde aralar.
- Fazla: 23:06 (çıplak gövdeli erkekler), 35:51-36:22 (bahçe), 54:10-54:29, 55:05-55:20.
- Komşu çekim genişletmesi (kullanıcı önerisi, ±1-3 çekim) mevcut kararın üstünde: kaçan 89 → 48-58 sn ama fazla
  59 → 117-224 sn. Önce dedektör iyileşmeli.

## Araştırma ajanı özeti (yöntem)
- Giyinik cinsel eylemi tek bir kare modeli güvenilir yakalamaz. Çok sinyalli aday üretici + aday çekimde küçük VLM
  doğrulayıcı (ShieldGemma 2 4B; LlavaGuard 0.5B; SafeWatch-8B video ama 8 GB VRAM'e sığması doğrulanmadı).
- Aday üretimi: SigLIP2 istem seti + az örnekli sonda (lojistik); EraX-NSFW `make_love` sınıfı (torch ile export);
  CLAP ses ("moaning, heavy breathing"); ritmik hareket (optik akış periyodikliği, hazır model yok).
- VideoMAE/X-CLIP önerilmiyor (Kinetics'te cinsel sınıf yok).
- Değerlendirme: olay geri çağırma ana metrik, yanlış atlama dk/saat; temiz bölümlerde negatif kontrol; dış referans
  VideoSkip Exchange. NudeNet erkek göğsünü kadın sanabiliyor.
- Lisans: NudeNet/EraX/Ultralytics türevleri AGPL riski (kişisel kullanımda sorun değil).

## Gece iterasyonu (02:00-03:30)
- decide(): `_tara_seeds` (NudeNet açık ≥0.6 çekimde ≥2 kare; Freepik m+h ≥0.85 yalnız-erkek olmayan çekimde) +
  komşu çekim (`komsu` kategorisi, ±KOMSU_K, ≤4 sn, SEQ_GAP birleştirmesine girmez). tara.npz yoksa uyarı.
- GoT: eski 3/6, kaçan 89, fazla 59 → K=1: 4/6, 22, 54 → **K=2 (seçilen): 4/6, kaçan 15, fazla 65** → K=3: 11/99.
  Kalan kaçan: 30:42 öpüşme girizgâhı (9.6 sn'lik tek çekim, sinyal yok), kule 59:40-59:43 ve 59:51+.
- Ölçüye delik, gecikme, kısmi-sn eklendi (red-team önerisi).
- Ses (CLAP htsat-unfused ONNX, CPU, tools/gercek_ses.py → ses.npz): GoT'ta "inleme" istemleri AUC 0.50-0.62.
  Kule 59:44'te 0.17 (temiz q99 0.08) ama Dothraki/genelev müzikli, ses ayırt etmiyor. Şimdilik karara girmedi;
  yalnız görsel adaya yakın yükseltici olarak denenebilir.
- Red-team eleştirisi (özet): tek bölüm + 6 olay + 8 parametre = aşırı uyum riski; referans ±2 sn gürültüsü
  22 sn'lik farkla aynı büyüklükte. Yapılacak: eşikleri dondur, yeni bölümleri dedektörden ÖNCE etiketle, dondurulmuş
  kuralı ölç; negatif kontrol (plaj, güreş, ameliyat, heykel); bir bölümü son teste sakla; ses yalnız-ses olayları için
  ayrı sütun; atlanan altyazı satırı = fazlanın gerçek bedeli.
- Altyapı hataları (gerçek mod analizi 1080p'de GPU OOM): analyzer.backend her çağrıda yeni arka uç → yüz modelleri
  tekrar tekrar yükleniyordu (düzeltildi); JoyTag 8'lik parçalar.

## SigLIP2 lojistik sonda (LOEO, 03:10)
- Kare düzeyi, eğitimde görülmeyen bölüm: GoT AUC 0.82 (poz>%99.5neg %16.5), Boys 0.78 (%1.4), HotD 0.89 (%38.4).
  HotD'de en iyi hazır sinyal Freepik m+h AUC 0.875 / %8.6, NudeNet max 0.79 / %11.3 → sonda kare düzeyinde üstün.
- Olay düzeyi (tara kuralı + sonda tohumu, eşik = eğitim negatiflerinin q'su, çekimde ≥k kare): GoT'ta yeni olay yok
  (kaçan 144→142), Boys'ta fazla 20→49 (q.999,k3) / 136 (q.995,k2). Eğitim negatiflerinden alınan eşik yeni bölüme
  taşınmıyor (bölümler arası skor kayması). Karara girmedi.

## HotD dondurulmuş ölçüm ve çekim içi benzerlik (03:20)
- Tara-only dondurulmuş kural HotD'de: 0/4 olay, kaçan 199 sn, fazla 39 sn (banyo %34, genelev %51, alem %41/%0).
  Nedenler: (1) 23:21-24:02 tek 41 sn çekim, isabet başta → ±3 sn kırpma kalanını bırakıyor; (2) 49-51 dk karanlık alem,
  kısa çekimler, tohum yalnız başta.
- (1) için TARA_SPAN_SIM=0.85: uzun çekimde isabet aralığı, SigLIP2 gömmesi isabet ortalamasına benzeyen bitişik
  örneklere uzar. GoT kaçan 144→136, Boys fazla 20→31, HotD 0→1 olay, kaçan 199→163, fazla 39→45. GoT tam karar
  değişmedi (4/6, 15/65). decide()'a girdi (_tara_seeds span'i).
- (2) için tohumdan komşu çekimlere sahne yayılımı (çekim ortalama gömmesi benzerliği ≥ τ, ≤ maxyay sn): τ 0.85/30 sn
  HotD kaçan 37 ama GoT fazla 98, Boys 43; τ 0.8 fazla 100-285 sn. Ortalama gömme sahneyi ayırmakta kaba → reddedildi.
  Alem sahnesi gibi karanlık çok-çekimli sahne açık sorun.
- Histerezis (güçlü tohumun ±30 sn'sinde nn ≥0.3 / fp ≥0.5, çekimde ≥2 kare): tara-only'de GoT kaçan 136→56 (fazla
  61→127), HotD 163→74 (45→59). Ama GoT TAM kararda (JoyTag tabanıyla) kaçan 15→14, fazla 65→138 → JoyTag zaten
  aynı yerleri kapsıyor, ek değer yok. Reddedildi; HotD/Boys tam analizi gelince yeniden bakılabilir.

## Spartacus dondurulmuş ölçüm ve cinsiyet kapısı (03:45)
- Tara-only (TARA_SPAN_SIM dahil): 1/3 olay, kaçan 124 sn, **fazla 555 sn**. Kök: NudeNet FEMALE_BREAST_EXPOSED kaslı
  gladyatör göğsünde (olay dışı 105 kare ≥0.6, olay içi 13); Freepik de çıplak gövdeli erkeklerde (dış 45 / iç 34).
  NudeNet'in kendi MALE_BREAST/FACE_* kapıları zayıf (en iyi FACE_MALE<FACE_FEMALE: 105→66).
- SigLIP2 zero-shot kapı: s = max(kadın çıplaklık istemleri) − max(erkek çıplak gövde istemleri), isabet karesi
  s > −0.02 ise sayılır (TARA_SEX_NN/FP, istemler kolaysansur/gercek/siglip2_ciplak_cinsiyet_metin.npz).
  Kare: Spartacus nn yanlış 105→6, doğruların hepsi kalır; GoT nn 47/48 kalır.
  Olay: Spartacus fazla 555→134 (1/3 korunur), GoT tara-only kaçan 136→144, Boys/HotD değişmedi, GoT tam karar
  değişmedi (4/6, 15/65). s > 0 Spartacus havuz olayını düşürüyor (1/3→0/3) → −0.02 seçildi.
- Uyarı: eşik Spartacus görülerek seçildi; Westworld bunu da doğrulamalı.

## Red-team eleştirisi ve düzeltmeler (04:05)
- Eleştiri: (1) kapı erkek çıplaklığını siliyordu ("a naked man" istemi + kapı MALE_GENITALIA/BUTTOCKS'a da
  uygulanıyordu); (2) −0.02 eşiği ve "gladyatör" istemleri Spartacus'a uydurulmuş; (3) SPAN_SIM pratikte "uzun
  tutarlı çekimi kırpma"; (4) her kural tek bölüme göre seçildi, bağımsız doğrulama yok; (5) tara-only Freepik'in
  erkek filtresini (shot_genders) kapatıyor, tam karar yalnız GoT'ta ölçüldü.
- Düzeltme: kapı yalnız FEMALE_BREAST + Freepik; istemler genel ("a shirtless man", "a man without a shirt",
  "a bare-chested man", "a shirtless muscular man"), eşik 0. 4 bölüm tara-only: kaçan hiçbirinde artmadı
  (GoT 136, Boys 63, HotD 163, Spart 124), fazla GoT 61→44, Boys 31, HotD 45, Spart 555→170. Spartacus koğuş (erkek)
  olayı korunuyor. GoT tam karar değişmedi. Bölüm yüzdeliği eşiği (q .05-.2) Spartacus'ta 285-548 → reddedildi.
- SPAN_SIM açık/kapalı farkı: GoT +8 olay içi/+8 dışı, Boys 0/+11, HotD +36/+6, Spart 0/0 → tutuldu (kaçan maliyeti
  yüksek), anlamı koda yazıldı.
- Açık: bağımsız doğrulama (Westworld inmiyor), negatif kontrol bölümleri (plaj/güreş) GPU boşalınca, The Boys tam
  karar 2×2 (kapı × SPAN_SIM).

## The Boys tam karar (JoyTag dahil) 2×2, 06:30
- kapı × SPAN_SIM: dört kombinasyonda 1/3 olay, kaçan 53 sn; fazla span kapalı 49, açık 60 (43:36-43:58 toplantı:
  aynı odada kesmeler, gömme ayırt edemiyor). Kapının etkisi yok.
- Olaylar: öpüşme 5:30 %100 (JoyTag), Deep tacizi 22:08-22:42 %23.5 (giyinik, 12 sn gecikme), izleme ekranlarında
  striptiz 30:27-30:54 %0 (küçük figürler). Giyinik cinsel taciz ve ekran içi küçük figür açık sorun.
- Westworld inmedi (0 bayt, 34/35 ölü eş, indir-gece 04:56 zaman aşımı) → saklı test yok.
- Negatif kontrol başladı: B99 S01E01 ve Mentalist S01E01 tara+çekim (gece-gpu3).
- Negatif kontrol (tara-only, dondurulmuş kural): B99 S01E01 0 sn atlama; Mentalist S01E01 27 sn (4 çekim, hepsi
  Freepik tek/birkaç kare). TARA_FP_K=2 Mentalist 27→10, Spart 170→77, HotD 45→15 ama GoT kaçan 136→212 → reddedildi.

## Sabah özeti (06:45)
| Bölüm | Ölçüm | Olay | Kaçan | Fazla |
|---|---|---|---|---|
| GoT | tam karar | 4/6 | 15 sn | 65 sn |
| The Boys | tam karar | 1/3 | 53 sn | 60 sn |
| HotD | yalnız tara | 1/4 | 163 sn | 45 sn |
| Spartacus | yalnız tara | 1/3 | 124 sn | 170 sn |
| B99 (temiz) | yalnız tara | – | – | 0 sn |
| Mentalist (temiz) | yalnız tara | – | – | 27 sn |
- Bu gece decide()'a girenler: tara tohumları + komşu çekim (KOMSU_K=2), uzun çekim kırpma + SPAN_SIM, cinsiyet kapısı.
- Açık sorunlar: giyinik cinsel sahne (GoT kule, Boys taciz), karanlık çok-çekimli alem (HotD 49-51 dk), ekran içi
  küçük figür (Boys 30:27), banyo/omuz (HotD 14-16 dk). HotD/Spartacus tam analizi (JoyTag) yapılmadı → tara-only
  rakamlar üründen kötümser olabilir. Saklı test (Westworld) inmedi; eşiklerin bağımsız doğrulaması yok.
- Sıradaki öneri: HotD + Spartacus tam analizi (~3 sa/bölüm GPU); giyinik cinsellik için aday çekimde VLM doğrulayıcı.

## Dış referans: VideoSkip Exchange (07:55)
- İnsan yapımı .skp atlama listeleri, ücretsiz/hesapsız (research/gercek/disref/, araç tools/gercek_disref.py).
  GoT 5791 (ofset +2) ve 384 (−64, HBO Max önizlemesi), The Boys 4998 (ofset 0: şiddet 6:26-6:39 bizim notla aynı),
  HotD 381 (ofset −2). Spartacus Ashur yok.
- Etiket uyumu: HotD banyo %95, genelev %99/96, alem %76-100 → etiketlerimizin ilk bağımsız doğrulaması.
- Etiket düzeltmeleri (1 sn aydınlatılmış ızgarayla doğrulandı, v1 yedekleri gt/*.v1.json):
  - Boys +29:44-30:19 süper kahraman seks kulübü (karanlık, küçük figür; 2 sn ızgarada görülmemişti)
  - Boys +32:07-32:16 arka planda çıplak figür (sistem zaten atlıyordu, eskiden "fazla" sayılıyordu)
  - GoT öpüşme 30:42 → 30:38. GoT 54:08-54:42 dış ref "nudity" ama yalnız çıplak gövdeli erkekler → erkek_ust.
- Sistem (tam karar) dış referansa göre: GoT 316/385 sn (%82, 5791) ve 395/523 (%76, 384); kaçan: genelev girizgâhı
  30:26-30:51, kule 59:22-59:52 (%27-37). Boys 13/59 sn: kalça %80, arka plan çıplak %90, kulüp %0.
- Boys güncel etiketle: 2/5 olay, kaçan 88 sn, fazla 47 sn (eski etiketle 1/3, 53, 60).

## Dış referans çalışma zamanında (08:30)
- kolaysansur/gercek/disref.py: WORK/disref/*.skp ya da <video>.skp okunur; cinsellik/çıplaklık/öpüşme aralıkları
  ±1 sn pad ile "disref" atlama sahnesi olur, sekans birleştirmeye katılır. decision["disref"] bilgi satırları.
- Kayma etiketsiz bulunur: tara sinyali (NudeNet açık ∨ Freepik orta+yüksek, saniyelik maks) için aralık içi −
  dışı ortalama farkını en büyükleyen ofset (±150 sn). Elle bulunan ofsete göre: GoT 5791 +2/+2, 384 −63/−64,
  Boys 4998 0/0, HotD 381 −2/−2. Küfür aralığı ↔ altyazı yolu denendi: listelerin çoğunda küfür yok.
- Tam karar: GoT 4/6 → 6/6, kaçan 19 → 2 sn, fazla 65 → 165 sn (384'ün geniş tuttuğu girizgâhlar: 33:30-34:14,
  59:13-59:36). Boys 2/5 → 3/5, kaçan 88 → 50 sn, fazla 47 → 54 sn (kulüp yakalandı; taciz ve ekran
  dansçıları listede yok).
- DİKKAT döngüsellik: Boys 29:44 ve 32:07 olayları bu listeyle bulunup GT'ye eklendi; o kazanç kısmen kendini doğrulama.
  Listesi olmayan bölümde (Spartacus Ashur) bu katman hiçbir şey katmaz.
- HotD klip bazlı tam karar (JoyTag'li, 3 klip 700 sn): 3/4, kaçan 70 sn, fazla 35 sn (yalnız tarama 1/4, 163 sn).
  Banyo %63. + VideoSkip 381 (otomatik ofset −2): 4/4, kaçan 1 sn, fazla 41 sn. HotD GT listeden ÖNCE yazıldı →
  döngüsel değil.
- Spartacus klip bazlı tam karar (2 klip 442 sn, dış ref yok): 3/3, kaçan 0, fazla 113 sn (yalnız tarama 1/3,
  124 sn kaçan). Fazla: 3:50-4:02, 4:59-5:40 (yatak sahnesinin çevresi), 26:05-27:02 (GT'de erkek_ust bölgesi:
  gömleksiz gladyatörler) — incelenecek.
- Spartacus fazla atlama incelemesi (1 sn ızgara, yalnız ben): 3:53-4:06 aslında yatak sahnesinin başı → GT 4:06 → 3:53
  düzeltildi (doğru atlamaydı). 5:00-5:40 gladyatör eğitimi ve 26:02-27:02 koğuş: gömleksiz erkekler, gerçek fazla.
- RED: JoyTag çıplaklık etiketlerine SigLIP cinsiyet kapısı (JOY_SEX_GATE=0, dış ref kapalı A/B):
  Spartacus fazla 98 → 81 sn, ama GoT 4/6 → 3/6, kaçan 19 → 67 sn (düğün gecesi %100 → %65, öpüşme %100 → %10).
  Boys/HotD değişmedi. 26:05-27:02 Freepik kaynaklı, kapı dokunmuyor. Kod duruyor, JOY_SEX_GATE=None.

## VideoSkip kataloğu (10:00)
- tools/gercek_vs_topla.py: 685 başlık, 956 video sayfası (388 dizi bölümü / 55 dizi, 568 film), 776 .skp
  (research/gercek/disref/vs/, katalog.json, aday_bolumler.md). Bağımsız çift referans yalnız GoT S1E1-E10, Chernobyl
  S1E3, Breaking Bad S3E4/5.
- Kategori kuralı (eklenti content2.js): parantez DIŞI kök sex/nud; seviye 1 öpüşme/uzaktan-arkadan çıplaklık, 2 ima
  edilen seks/önden çıplaklık, 3 açık seks. Ayrıştırıcı düzeltildi: "profane word 1 (sex)" artık cinsellik sayılmıyor;
  "Sexual 1", "Nudity2", "Nuduty" yakalanıyor. 4 test dosyasının aralık sayısı değişmedi.
- (10:20) Boys GT v3: 30:27-30:54 "ekranda striptiz" YANLIŞ etiketti (büyük karede güvenlik kamerasında locada oturan
  iki erkek) → kaldırıldı. Boys tam karar + dış ref: 3/4, kaçan 23 sn, fazla 54 sn. Ders: 2 sn küçük ızgarada ekran
  içi/küçük figürleri etiketleme; büyük kareyle doğrula.
- DİKKAT: render_video WORK/decision_<seviye>.json'u ezer; atlamasız gösterim render'ı asıl kararı silmişti
  (yeniden üretildi). Gösterim betiği artık yedekleyip geri yazıyor.
