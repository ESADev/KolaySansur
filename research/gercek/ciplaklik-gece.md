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

## Sırtı dönük kafalı-yüzsüz iz (2026-11-27 öğlen) — REDDEDİLDİ
- Kusur: Boys 5:39 iz 1158 (arkadan saç, kafa var yüz yok) kadın sayılmadı: kafalı-yüzsüz eşik beden skoru (0.005)
  saç kırpımında −0.004. Sırt skoru (kafasız kural) bu izlere uygulanırsa:
  - SIRT_ESIK −0.005: Boys 97 iz (34'ü karartılmamış/atlanmamış; elle bakıldı, kadın/erkek karışık).
  - 0.005: Boys 2 (1158, 4512 at kuyruklu kadın, ikisi doğru), Mentalist 1, GoT 18 (çoğu ERKEK: Drogo örgülü
    saçı sırttan, Bran, kürk, at). Ayırmıyor → uygulanmadı. Mentalist omuz üstü sarışın kadın izleri (7 iz) zaten
    kimlik yaymasıyla karartılıyor; açık Boys'ta 2-3 iz. 1158 öpüşme çekiminde (atlanıyor).

## İç çamaşırı / striptiz sıfır atış sondası (SigLIP2 tara emb, 2026-11-27 öğlen) — tek başına YETERSİZ
- 7 pozitif (lingerie, underwear, stripper, pole dancer, bikini, burlesque, bra) − 8 negatif istem, saniyelik maks.
- Boys kulüp 29:44-30:19 (karanlık, küçük figür) −0.057..+0.019: yakalamıyor. Temiz Mentalist maks 0.041 > Boys maks
  0.036. İlginç: Boys 22:29-22:32 (Deep tacizi, giyinik cinsellik, GT olayı) 0.035 ile bölümün en yükseklerinden.
- Sonraki: Music and Lyrics / Newsies büyük net dans sahneleri korpusa inince aynı sondayla tekrar; çekim içi kişi
  kırpımında (tara emb kare bütünü) denenebilir.

## Spartacus gladyatör fazlası (5:01-5:40) — öğlen denemeleri (2026-11-27), A/B 4 bölüm, dış ref kapalı
- JOY_MALE_SHOT (kod duruyor, False): (a) "çekimde herkes erkek" sürümü hiç tetiklenmedi — sahnede kadın gladyatörler
  var; (b) kaynak bazlı sürüm (erkek izinin 'nude'u NudeNet genital/kalça yoksa düşer; kadınsız karede kare_nude düşer)
  40-44. çekimlerin isabetlerini düşürdü ama ölçü değişmedi: sekans birleştirmesi 39 (freepik_x1 0.90) ve 47
  (iz 457: %22 boyunda bulanık figür, nipples 0.54) tohumları arasını dolduruyor.
- NUD_SMALL_H (küçük figürde < 0.6 isabet düşer) RED: Spartacus fazla 98→81 ama GoT kaçan 19→48, HotD 70→106
  (genelev kalabalığı küçük figür).
- KOMSU_K 0/1/2 (4 bölüm): K=0 kaçan +19 sn, fazla −54 sn. Kaçan haram görmek → K=2 kalır.
- Tohum denetimi (tools: scratchpad tohum.py): GT dışı payı en yüksek sebepler komsu %23 (90 sn), freepik_x1 %31,
  freepik_x2-3 %26, kiss %33; nude/nipples/nudenet/kare_nude %6-8.

## Sahne devamı köprüsü (DEVAM_SIM 0.93, 2026-11-27 öğlen) — KABUL
- Sorun: HotD 14:50-15:31 banyo sahnesinin karşılıklı çekimleri (küvetteki kraliçenin yüz yakın planı ↔ Viserys)
  tohumsuz; boşluk 41 sn > SEQ_GAP 30. SigLIP2 çekim ortalama gömmesi: i ile i−2 0.95-0.99, ardışık 0.82-0.88.
- Serbest uzatma (her yöne 60 sn) REDDEDİLDİ: GoT 36:09-37:00 (Drogo tanışma) ve 54:33-55:00 (at hediyesi) temiz
  sahnelere taşıdı, fazla 65→127.
- Köprü: banyo/çıplaklık tohumundan ileri zincir, son 3 çekimden birine ≥ 0.93 benzeyen çekimlerle, tek uyumsuz
  çekime tolerans (15:28 geniş oda planı), öbür atlamaya ULAŞIRSA aradaki boşluk atlanır. 4 bölüm (dış ref kapalı):
  HotD 3/4 → 4/4, kaçan 70 → 28, fazla 35 → 38; GoT/Boys/Spartacus birebir aynı. 0.95 da aynı sonuç.
- İlk köprü sürümünde hata: tohumun bitişiğindeki komşu çekim "ulaşıldı" sayılıp zincir boş kopuyordu (aday şartı).

## Korpus "fazla" gerçek hata değil (Clockwork Orange, 2026-11-27 13:30)
- 7/10 olay, kaçan 95/550, fazla 343. Fazla karelerine baktım: çoğu VideoSkip listesinin İŞARETLEMEDİĞİ ama bizim
  kurallarımıza göre atlanması gereken yerler: Korova barı çıplak manken heykelleri (13:21-14:35, freepik_x40 1.00),
  erotik duvar resmi (29:52), Deltoid yatak sahnesinin başı (22:42-23:44, iç çamaşırlı Alex). Kalan küçük kısım:
  şiddet sahnesi (72:19-73:00, 83:11 Ludovico gösterisi öncesi) freepik_x1/komsu/sekans.
- Sonuç: korpusta "fazla" yalnız sinyal; liste insanın sınırını gösterir, bizimkini değil (çıplak heykel/resim
  listede yok). Ayar için korpus kaçan'ı güvenilir, fazla ise ancak kare denetimiyle.
- Kaçanlar giyinik/şiddetli cinsel saldırı (mob rape %70, another rape %75, phallic statue %59): VLM/eylem
  tanıma açığı (yontem-arastirmasi-2026-11-27.md).

## Princess Bride (korpus, 14:40): 10/15 olay, kaçan 20/84, fazla 129
- Listede 6 "shirtless man on stretcher" olayı (57:24-66:13, Westley işkence masası) var ve hepsini atlamışız:
  bizim kuralımıza (gömleksiz erkek atlanmaz) göre bunlar HATA, ama liste olay saydığı için "yakalandı" görünüyor.
- Kök neden: Westley'in kafası kayışlı → kafa yok → shot_genders boş → Freepik "yalnız erkek" kapısı çalışmıyor.
  JoyTag izlerde topless_male/male_focus diyor; SigLIP2 cinsiyet farkı sx ≈ 0 (−0.008..0.026), eşik 0.0.
- FP_ERKEK_GOVDE: kafalı kişi olmayan çekimde, çıplaklık etiketli tüm izler topless_male/male_focus taşıyorsa ve
  NudeNet kadın göğüs/genital/kalça < 0.3 ise Freepik tohumu düşer. A/B bekleniyor.
- Kaçanlar: 4:07 kiss silüeti (liste ofseti −5; 4:37-5:15 öpüşme atlandı), 93:48 uzun öpüşme (0%) — VLM opus adayı.
- Kullanıcı kararına: 82:49 "light cleavage" atlandı (kiss 0.74 ile, yani öpüşme sahnesi).
- FP_ERKEK_GOVDE A/B — KABUL (varsayılan True): 4 GT bölümü kaçan aynı; Boys fazla 47→40 (16:31-16:37 düştü),
  diğerleri aynı. Princess Bride: 6 sedye olayının 5'i artık atlanmıyor (65:50 kaldı), fazla 129→72; "kaçan"
  20→37 artışı tamamen bu gömleksiz-erkek olayları (bizim kuralda olay değil).
- Korpus ölçümünde liste olayları bizim sınırla çelişebilir: "shirtless man" etiketli olaylar ölçümden çıkarılmalı.
- Dış ref de gömleksiz erkeği atlatıyordu (canlı kullanımda VideoSkip listesi atlama kaynağı): disref.HARIC
  (shirtless / bare chest / topless man / male chest) ile bu satırlar okunmuyor; katalogda 7 satır. "male,
  underwear" (2) bırakıldı: avret bandı göbek-diz bölgesi, karar kullanıcıya.
- Clockwork Orange yeni ayarlarla (devam + erkek gövdesi): kaçan 95→86, fazla 343→337.

## About Time (korpus 15:55): 6/11 olay, kaçan 160/658, fazla 125
Kaçan karelerine baktım:
- 10:37-10:40 çimde bikinili iki kadın — NudeNet/Freepik görmüyor; kullanıcı kararı bekleyen "mayo" sınıfı; VLM ic.
- 35:05-36:01 sohbet, arkada büyük çıplak kadın fotoğrafı/posteri (bulanık) — küçük/bulanık arka plan çıplaklığı.
- 46:40-47:38 karanlık odada giyinik çift, "ilk gece" girişi — tek karede ipucu yok, bağlam.
- 67:52-68:24 soyunma girişi (kırmızı kapüşonlu kadın); asıl soyunma 68:25+ atlanıyor.
- Kullanıcıya örnek sahne adayları: 10:37 bikini (çıplaklık yok, ben doğruladım), 67:52 girişi (68:25 öncesi).
- DİKKAT (16:55): HARIC satırları hizalamadan da çıkınca Princess Bride ofseti −5 → −25 kaydı (gömleksiz erkek
  satırları en güçlü çıplaklık çapasıydı) ve ölçüm 1/9'a düştü. Düzeltme: disref.oku(haric=False) ile hizala,
  atlama/ölçüm HARIC'siz listeyle. Hem canlı (disref.araliklar) hem korpus olc.
- VLM hatta: kolaysansur/gercek/vlm.py (llama-server, CPU, 4 sn'den uzun çekimde 0.2/0.5/0.8 üç kare maks);
  korpus GPU sırasında analizden sonra (VLM_ADIM). Princess Bride klip 5481: 93:49 uzun öpüşme tek kare 0.39 → üç
  kare 0.93, 93:53 0.003 → 0.88; yanlış pozitif yok. Princess Bride (yalnız bu klipte VLM): 6/9, kaçan 10 (2 ses
  referansı + 4:07 silüet), fazla 83. Tüm görsel öpüşmeler yakalandı.

## Flash Gordon + hizalamada VLM sinyali (2026-11-27 22:30)
- Flash Gordon listesi çıplaklıksız (immodesty / kissing / inappropriate): çıplaklık sinyaliyle ofset 0, fark 0.058
  (tutmuyor). VLM öpüşmeleri listeden 6-38 sn önce buldu (57:24 0.99, 58:02 0.97).
- disref.sinyal artık WORK/vlm.json opus puanını çekim boyunca sinyale katar (VLM_HIZALA): Flash Gordon ofset −25,
  fark 0.175, 17/33 → 23/33, kaçan 235 → 173, fazla 529 → 441. Princess Bride fark 0.24 → 0.41 (ofset aynı).
  Canlı yolda da (disref.araliklar) geçerli.
- Kalan Flash Gordon fazla 441: Aura/dansçı kostümleri (immodesty) — liste bazılarını işaretliyor bazılarını değil;
  kullanıcının iç çamaşırı/dekolte kararına bağlı.

## After the Hunt (2026-11-28 00:25)
- Tek olay "Nude image (female)" 18 sn, kaçan. Klipte çıplaklık sinyali her yerde < 0.05, hizalama tutmuyor (fark 0.006).
  Kare denetimi (ben): uzaktan, kapı aralığından görülen dizüstü ekranı (~30 px). Ekrandaki görüntü bu çözünürlükte
  seçilemiyor; dedektör de göremez. Düşük öncelik: çok küçük ekran/fotoğraf içi çıplaklık sınıfı. Dış ref varsa
  (bu filmde var) zaten liste atlatır; hizalama tutmadığı için atlamaz → tek olaylı listelerde hizalama sınırı.

## After Hours (2026-11-28 00:30) — 4/9, kaçan 39/94, fazla 44
- Kaçanlar: iç çamaşırı 11:41 (kullanıcı kararı bekleyen sınıf), pencereden uzak ilişki 21:48 (VLM ≤0.03, küçük),
  duvar resmi 37:12 (VLM 0.14/0.17), erkek öpüşmesi 56:25 ve 56:45 (blur 1). 56:16 çekimi VLM 0.98 → yakalandı;
  56:37 çekimi 0.38 (eşik 0.5 altı), 56:51 0.0007. Tek örnekle eşik düşürülmez (4 GT A/B'de 0.5 seçildi).
  Sınıf notu: küçük/arka plan içerik (pencere, ekran, duvar resmi) VLM ve dedektörlerin ortak kör noktası.

## Zayıf hizalama + A Beautiful Life / Alien (2026-11-28 01:30)
- disref.araliklar: fark < MIN_FARK ise aralık ofset 0 ile bulunan ofset arasını birlikte kapsar (kaçan > fazla).
  Korpus ozet: tüm listeleri zayıf hizalanan film toplam dışı (After the Hunt).
- A Beautiful Life "Sex 2" 2831-2969: 13. çekime kadar öpüşme (kiss 0.82, VLM 0.995) atlanıyor; 14-15. çekimler
  (2869-2931, 62 sn) atlanmıyor: NudeNet kadın açıklığı ≤0.06, Freepik orta 0.37, VLM opus 0.41 / 0.07. Görsel
  olarak örtülü ilişki / yatak bağlamı (SINIR: yatak bağlamı atlanır). Köprü: 13 ve 16 atlanıyor, arası 62 sn >
  DEVAM_MAX 60 — tek örnekle değiştirilmedi.
- Alien "Nudity 3" 105:42-108:27 (153 sn): VLM ic 0.85/0.88/0.51 (iç çamaşırı sınıfı, VLM_IC kapalı → kullanıcı
  kararı), sinyal ort 0.18. Kullanıcıya örnek olarak sorulacak listede.
- SONRAKİ YÖNTEM: VLM'e 3. soru "yatak": iki kişi yatakta / örtülü yakınlaşma. Aday çekim: opus ≥0.2 ya da kiss
  komşusu. GT 4 bölümde AUC + korpus kaçan. Ağır iş (llama ~3 GB): korpus işçisi boşken ya da onun VLM adımına ekle.

## Korpus fazla ayrımı (2026-11-28 03:10)
- Klipler liste olaylarının çevresinden kesildiği için korpus "fazla"sının çoğu olaya bitişik (Allied: öpüşme car
  scene'den 6 sn önce, banyo 1 dk önce, VLM yatak telefon sahnesinden 13 sn önce) — listenin dar çizdiği gerçek
  içerik olabilir. olc artık fazla_uzak_sn (olay sınırına > 30 sn) ayrı tutar: toplam 1307 sn fazlanın 585'i uzak.
  Fazla yargısının asıl ölçüsü yine tam GT bölümleri (got/theboys).
- Uzak fazla en çok: Clockwork Orange 183 (bilinen: çıplak manken/sanat), Flash Gordon 124 (kostüm), Allied 103
  (16:39 küvet nude 0.55 + nipples, 38:15 nude 0.55, 67:18 Freepik 0.86 — listede olmayan büyük ihtimalle gerçek
  çıplaklık; bakılmadı), About Time 59. Belirgin yeni sistem hatası sınıfı yok.

## Sözlü liste satırları (2026-11-28 07:30)
- Avengers Endgame tek olay "sex 1 (swearing)" 38 sn = küfür. disref.HARIC artık sözlü satırları da çıkarır
  (swearing/profanity, "(talk)", sex word/audio, sexual dialogue, sex joke, innuendo); korpusta ~30 satır.
  "naked people talking" gibi görsel satırlar kalır. Hizalama yine tüm satırlarla.
- Back to the Future 0/3 (27 sn): hepsi "sex 1" hafif — pencereden röntgen (kadın uzakta, kombinezonla; iç çamaşırı
  sınıfı → kullanıcı kararı), uyluk tutma 2 sn, sütyene dokunma 7 sn (taciz). Görsel dedektör sınıfı yok; VLM opus/
  yatak düşük olmalı. Düşük öncelik; seviye-1 ayrımı ileride ölçümde ayrı raporlanabilir.

## Beverly Hills Cop striptiz kulübü (2026-11-28 09:30) — 0/2, kaçan 253/273 (hizalama zayıf 0.025, toplam dışı)
- "Nudity 3" 257 sn kulüp sahnesi. Klipte 7 sn sinyal > 0.5 (karanlık kulüp ışığı), 2 kısa atlama. VLM ic yalnız
  3/56 çekimde ≥ 0.5 (dansçılar arka planda, çekimlerin çoğu polislerin konuşması). VLM_IC açılsa da çözmez.
- Eksik kavram: MEKÂN düzeyi bağlam. Tohumlar (çıplak dansçı) mekânın birkaç çekiminde; aynı mekândaki diğer
  çekimler (SigLIP sahne benzerliği) arka planda aynı içeriği taşıyor. DEVAM köprüsü yalnız iki atlama arasını
  bağlıyor, sahnenin geri kalanına yayılmıyor (bilerek: GoT'ta temiz sahneye taşıyordu).
- Aday yöntem: "mekân yayılımı" — tohum çekimlerinin mekân kümesi (SigLIP benzerliği ≥ eşik, zaman penceresi) içinde
  arka plan kişi/ten sinyali olan çekimler. Korpusta striptiz/dans etiketli pozitif çok az (yalnız About Time) → GT'de
  ölçülemiyor; kulüp sahneli film (Boys 29:44 kulüp, GoT Dothraki dans) ile denenmeli. ÇOK BÜYÜK değil ama veri az.
- MEKAN_SIM prototipi (video.py, varsayılan None) GT A/B (dış ref kapalı):
  None: GoT 5/6 kaçan 10 fazla 134 | HotD kaçan 4 fazla 38 | Spartacus fazla 98 | Boys aynı
  0.85: GoT 6/6 kaçan 0 fazla 420 | HotD kaçan 0 fazla 278 | Spartacus fazla 153
  0.80: GoT fazla 899, HotD 345, Spartacus 194; 0.76: GoT fazla 1064.
  REDDEDİLDİ: çekim ortalaması SigLIP2 gömmesi "mekân"ı ayıramıyor (genelev/şölen/oda aynı paletli iç mekânlar
  0.8+). Kulüp sorunu için mekân değil, arka plan kişi düzeyinde sinyal (kişi kırpığında NudeNet/VLM) gerekir.
  Korpus (tüm filmler, zayıf dahil): None 70/116 kaçan 1257 uzak fazla 896 | 0.85 86/116 kaçan 934 uzak fazla 1908 |
  0.80 90/116 kaçan 641 fazla 2543 (BHC kaçan 253 → 38). Kaçan azalıyor ama uzak fazla 2-3 katı; GT ile birlikte red.

## Hizalamada sınır tepesi (2026-11-28 12:30)
- Being There ve Black Bag ofset tam −70 (seyrek arama sınırı): fark eğrisi sınıra doğru tekdüze artıyordu (sinyal
  klibin başında yoğun). disref.ic_tepe: yalnız iç tepe, iki yandaki çukura göre ≥ 0.02 belirgin; yoksa (0, 0.0)
  → zayıf. Hem canlı hizala hem korpus hizala_seyrek kullanır.
- Değişen: Black Bag −70 → 0 (fark 0.055, 1/2, kaçan 61 → 34); After the Hunt, Asteroid City, Beverly Hills Cop
  → 0/zayıf; Being There → zayıf. GoT/Boys canlı ofsetleri aynı (−63/+2, 0). Toplam (zayıflar hariç) 75/116,
  kaçan %25.8.

## Blade Runner 2049 (2026-11-28 13:10) — 12/24, kaçan 774/1248
- İki liste: 545.skp kaba pencereler (85:11 427 sn, 36:58 353 sn — tüm sekans), 474.skp ayrıntılı. Kaçan sn'nin
  çoğu kaba pencerelerden; ayrıntılı listede çoğu olay yakalanıyor.
- Gerçek kaçaklar: 89:49 "partial undressing, nothing seen" 39 sn (sync sahnesi devamı: dedektörler 0, VLM yatak
  ≤0.005), 96:25 "obscured" 17 sn (ic 0.49), 42:17-42:33 "mostly covered / slumps". Dedektör/VLM sinyali yok ya da
  eşik altı; yeni bir kural adayı değil. 88:5x öpüşme+çıplaklık çekimleri (opus 0.98, yatak 0.61) yakalanıyor.
- Ölçüm notu: kaba listeler kaçanı şişiriyor; ileride çok listeli filmlerde "en ayrıntılı liste" ölçüsü düşünülebilir.
- (16:35) Yeni filmler: Butch Cassidy 0/2 kaçan 242/259 (22:10 "Sex 2" 200 sn — silah zoruyla soyunma sahnesi,
  iç çamaşırı sınıfı; hizalama sınırda 0.058, ofset −41), CODA/Cars zayıf hizalı (toplam dışı). Korpus kaçan %38
  yükselişi büyük ölçüde iç çamaşırı/soyunma (kullanıcı kararı) ve kaba liste pencerelerinden.
- (17:00) olc'a "bekleyen" ayrımı (BEKLEYEN regex: underwear/bikini/immodest/çıplaklıksız soyunma...): kaçan 1945 sn'nin
  yalnız 140 sn'si bu sınıfta. 16:35 notundaki "%38 yükselişi büyük ölçüde iç çamaşırı" iddiası YANLIŞ; Butch
  Cassidy olayı etiketi yalnız "Sex 2", sınıfı etiketten anlaşılmıyor. Kaçanın çoğu gerçek sistem kaçağı.
- (17:30) About Time kaçan 153 sn: aynı sahneleri 459.skp %100 kapsanmış sayarken 380.skp daha geniş pencerelerle
  %32-75 diyor (34:39 "nudity in photo" 87 sn, 46:37 "sex 3" 187 sn). Kaçanın bir kısmı liste pencere genişliği
  farkı; iki liste çakışınca dar olanın sonucu daha güvenilir olabilir. Ölçüm kuralı değişikliği kullanıcıya sorulmadan
  yapılmayacak (ölçüt gevşetme riski) — yalnız gözlem.
