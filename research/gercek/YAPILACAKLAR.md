# Gerçek mod — kullanıcı geri bildirimi ve plan (2026-11-26 sabah)

Kullanıcı: "dediğim her şeyi planına not et acele etmeden emin adımlarla ilerle testlerini yapa yapa".
Her madde: kullanıcının sözü → kök neden → durum. Test klibi: `~/Videos/gercek/klipler/mentalist_0-8dk.mkv`,
analiz `out/gercek/mentalist_klip`, odak listesi `out/gercek/odak/mentalist.json`.

## 1. Tesettür: arkası dönük / kısmi görünen kadınlar sansürsüz
- 0:18 Lisbon arkadan yürürken açık (iz 216). 0:49 kalabalıkta sırtı dönük kadınların saçı açık (iz 460, 464,
  465). 2:43 kısmi sırt, takip kaybı (iz 637). 3:11 arkası dönük kadın ara sahnede açık.
- Kök nedenler (üçü birden):
  a. JoyTag sırttan kırpıma `no_humans` 0.3-0.44 → kişi eleniyor. ✅ gercek/prep.py: atılıyor.
  b. Kafa dedektörü sırttan kafayı kaçırıyor → kafasız iz eşiği. ✅ video.decide: tesettürde head_ok.
  c. Yüzsüzken JoyTag cinsiyeti güvenilmez (kadına 1boy 0.6-0.8). ⏳ Kuralla zorlamak işaretli izi 112 → 553
     yaptı (sırtı dönük erkekler de kararıyor), 460/464 yine kaçtı. Bedenden cinsiyet modeli araştırılıyor
     (yaya nitelik tanıma PA-100K / CLIP sıfır atış). Model gelince prep.py'deki JoyTag kuralı yerine geçecek.
- Test: odak kesitlerinde bu dört an + erkeklerin gereksiz kararmadığı.

## 2. Tesettür yüz maskesinde boyun ve saç görünüyor (2:41 kadın, ekran görüntüsü)
- Kök: eksen kırpması yalnız boyuna (-1.25..1.85) idi; şakak saçı ve çene altı açık kalıyordu.
- ✅ faceparse.py: göz-ağız eksenine bağlı yüz elipsi (ELL_C 0.28, ELL_A 1.42, ELL_B 1.12). Önden/profil/aşağı
  bakan 5 yüzde denendi. Kalan: yüzün üstüne düşen ince saç teli.

## 3. 3:40 gereksiz sahne atlaması
- ✅ Eski render'daydı (tek kare explicit 0.91). SCENE_MIN_HITS=2 ile güncel kararda sahne yok. Odak kesitiyle
  doğrulanacak.

## 2b. Yüz maskesi taşması (3:11 profil: saç teli, kenarda arka plan, çene altı)
- Kök: genişletme (DILATE +0.03) saç/boyun/arka plan çıkarıldıktan SONRA yapılıyordu.
- ✅ Kullanıcı 4 hali karşılaştırdı (out/gercek/odak/maske_karsilastirma.jpg), "içe çekilmiş az" seçti → DILATE −0.015.
- Kalan: alna yatan saç teli (model cilt sanıyor).

## 2c. Siluet bozma (render.soften) gerçek modda 0.3 (anime 0.6) — kullanıcı seçti
- ⏳ DENETİM (kullanıcı: "unutma"): dar giyimli, silueti belirgin (tahrik edici olabilecek) bir karakter ve çekim
  açısında 0.3'ü kullanıcıya gösterip onaylat. Kötü sahne işiyle birlikte (GoT) uygun sahne seç.
- Yüz maskesi son hali: DILATE −0.0075 (çekmesiz ile az içe çekilmiş ortası, kullanıcı).

## 2d. Tesettürde kadın kolu ve bacağı (kullanıcı 2026-11-26)
- "tesettür modunda gerçek görüntülerde kadın kolunu da sansürlesek iyi olur ... patrick jane kadının elini tutuyor.
  orda sadece kollar gözüküyor ... kolu doğru ayırt edemiyrosak kadın erkek diye, sorun değil" — "bacak kesin
  sansürlenmeli bu tarz bi durumda".
- Durum: yalnız el/kol görünen kırpım kişi skorunda "el" → kişi değil (Mentalist 660/661 büyük ihtimalle bu sahne).
- ✅ uzuv_skor/uzuv_kadin (gender.py) + prep.py: kafasız iz, "el/kol/bacak" ve kadın uzvu → kadın. Mentalist +3 iz,
  üçü de doğru (0:56 yüzüklü eller + hırka, 5:04 eller, 7:23 uzaktaki kırmızı giysili). 3:13 el tutma (iki el tek
  parça) kaçıyor. Bacak örneği Mentalist'te yok → GoT'ta denetle.
- Kullanıcı: "kadının sadece eli gözüküyorsa sansüre gerek yok. kolu önemli" → el_skor ("el" − max(kol, bacak));
  ağırlıkla el olan kırpımda uzuv kuralı yok. ⏳ el_skor analizlere eklenecek (zincirden sonra), 495/715 denetlenecek.
- (eski plan) SigLIP2'ye "a woman's hand/arm/legs" vs "a man's hand/arm/legs" cümleleriyle ölç; bacak için kaçırmama
  yönünde eşik. Aynı çekimde kadının kendisi görünüyorsa kol zaten onun maskesinde. Başka çekimle iz bağlama zor.

## 4. Yüz titremesi (0:31 kalabalık)
- Kullanıcı önerisi: yüz maskesine de Cutie yayması. Kök: 40-60 px yüzlerde ayrıştırma kareden kareye farklı
  (ardışık IoU çoğu kez < 0.3, ara ara boş), dedektör ara ara kaçırıyor.
- Ölçüm (yüz başına maske alanı/kutu oranı sıçraması, 0:31, 48 kare): yüzler 90-150 px (küçük değil);
  ayrıştırmada eşleşen çiftlerin %30-35'inde sıçrama. 5 noktadan elips (SMALL_FACE_PX=160): %0, ama profil/aşağı
  bakan yüzde kenarda biraz saç/arka plan açıyor. Dedektör kaçırması için FACE_MISS_HOLD=3 kare (video.py) eklendi.
- ⏳ Kullanıcıya 3 sürüm: out/gercek/odak/titreme_A_ayristirma / B_elips / C_kucuk_elips (SMALL_FACE_PX şimdilik 90).

## 4b. Odak videosu geri bildirimi (out/gercek/odak/mentalist_kadin.mp4, kullanıcı izledi)
- 1. sahne: adamın taşıdığı kamera karartılmış.
- Odak videosu 0:23: camda bir şey karartılıyor.
- 4. sahne sonu: arkası dönük Patrick Jane kadın sanılmış.
- Şüphe: prep.py geçici kuralı (yüzsüz → kadın, no_humans atıldı). Jane → bedenden cinsiyet modeli.
  Kamera/cam → yanlış kişi segmenti artık elenmiyor; kişi güveni (RTMDet skoru, kafa, SigLIP "person" yok?)
  ile ayrı bir güvence gerek.
- ✅ SigLIP2-so400m bedenden cinsiyet (gercek/gender.py, ajan ölçümü: yüzsüz kadın kaçırma %0, erkek doğru %88;
  iz 464 kadın sanılmıştı, erkek muhabir). Eski analize tools/gercek_cinsiyet.py ekler (Mentalist 40 sn).
- ✅ Kafası hiç görülmeyen ve skoru < 0.02 iz kadın sayılmaz (parça/el/kâğıt/kamera). İşaretli iz 553 → 206.
  Kayıp: 445 (koyu saçlı ense, kafa hiç bulunmamış).
- SigLIP kişi/kişi değil (kadın+erkek ortalaması) ayırmadı, denendi.

## 4c. v3 odak (out/gercek/odak/mentalist_kadin_v3.mp4) — kendi kontrolüm
- Kullanıcı: "kişi olmayan parçalar != kafası olmayan parçalar. arkası dönük kadın da sansürlenmeli. ama bunu
  yapcaz diye diğerlerini bozmayalım".
- Kaçan: karşı çekimde kadrajın kenarındaki bulanık kadın omzu. 2:45: RTMDet hiç kişi bulmamış. 3:45 (iz 678):
  kafasız, skor −0.004 → "kafasız parça" kuralına takıldı. Çözüm adayı: omuz üstü çekimde karşı çekimin kadını
  (aynı sahnede yüzü görülen kadın + kadraj kenarında kafasız büyük parça) → kadın. ⏳

## 5. Bellek (GoT render OOM) — ✅
- tesettür face_hold birikmesi; Packed zlib; Cutie yaymada uzun çekim (6672 kare) kareleri → PNG/uint8/üreteç;
  yayma önbelleği 10 dk'da bir diske. GoT kuyruğu DUR ile durduruldu, kararlar oturunca yeniden.

## Sonra (kullanıcı: "en son"; şu anki iş bitip kullanıcı onaylayınca)
- Kullanıcı (2026-11-26): "kötü ve explicit veya erotic veya kısmi popo/meme açık veya dar giyindiği için belli eden
  kıyafetli veya erotik ses içeren sahneleri ... bi kısmını atlamak ve bi kısmını sansürlemek üzere. GOT render'ı
  bunun için biçilmiş kaftan." — "yavaş yavaş ve emin adımlarla"; önce mevcut iş bitip teyit edilecek.
- Kullanıcı (2026-11-26): animede "aşırı explicit'te kullanılmayacak, cinsel organ algılamaya uğraşma" demişti; gerçek
  dizilerde (GoT) açık meme, açık popo, full frontal ve cinsel organ görünen sahneler beklenenden çok fazla →
  "bu kısımları özellikle kesinlikle atlamayı iyi yapmamız lazım". Çıplaklık atlaması bu işin en önemli parçası.
- Plan: GoT S01E01 (analiz hazır) üzerinde atlama/sansür ayrımı, kısmi açıklık + dar kıyafet kuralları, ses
  analizi (erotik ses modeli; ajan durdurulmuştu). The Boys S01E01 de indirildi.

## 2026-11-26 öğleden sonra (GoT odak v1 sonrası)
- GoT odak v1 (out/gercek/odak/got_kadin_v1.mp4, kullanıcıya gösterilmedi): Bran (uzun saçlı oğlan) ve Arya (çocuk)
  karartılıyordu. Düzeltmeler (prep.py):
  - İz düzeyi yüz cinsiyeti: tek "kesin" kare yerine (1girl − 1boy) ortalaması, |ort| ≥ 0.3.
  - cocuk_skor (SigLIP2 çocuk − yetişkin cümleleri), YALNIZ yüzlü örneklerden; ≥ 0.012 → child (tesettürden muaf).
    Arkadan saç kırpımında yetişkin kadın da +0.012..+0.019 alıyor → yüzsüz örnek sayılmaz.
    ⏳ GoT'ta Arya/Sansa/Bran eşik kontrolü (Sansa 13 yaş: kullanıcıya sor?).
- el_skor: yalnız el görünen kadın sansürlenmez (kullanıcı), kol/bacak sansürlenir.
- Küçük figür eşiği gerçek tesettürde 0.15 → 0.10 (Mentalist 0:31 375/410 arkadan saçı görünen kadınlar kaçıyordu).
- Mentalist v6'ya göre: −6 erkek (24, 200, 232, 320, 323, 431), −422 genç erkek, +4/+46/+924 kadın, +16 küçük figür.
- Titreme 0:31: asıl sebep (1) arkasını dönen kafada yanak/kulak kırıntısı yüz maskesi → FACE_MIN_FILL 0.15;
  (2) SIZINTI: segmentasyon kadının başını öndeki adamın izine katıyor, adamın "kendi pikseli" açılınca kadının saçı
  açılıyordu → tesettürde iki kafalı işaretsiz iz açılmaz. Tek kafalı birleşmede hâlâ olabilir (izle).
  FACE_MISS_HOLD kapatıldı (örtülmede önüne geçeni açma riski). Elips (B/C) karşılaştırması kullanıcıya gösterilecek.
- Hız (kullanıcı: "oha çok fazla... önceliğimiz kalite. sonradan hızlandırmaya bakarız"): 40 dk bölüm ≈ analiz 2-2.5 sa
  + render 1.5 sa (Mentalist 8 dk: 21 + 15 dk; GoT 60 dk analiz 3 sa 50 dk). Kalite oturunca: fp16/TRT, karar önbelleği
  (odak kesitlerinde decide tekrar), Cutie uzun çekim. Odak iterasyonu: kısa (8-15 sn) senaryo kesitleri.
- Elips (SMALL_FACE_PX) kapatıldı: sahte yüz kutusunda (ense) saçı daire olarak açıyor; ayrıştırma + FACE_MIN_FILL bunu eliyor.

## Kullanıcı geri bildirimi: got_kadin_v2 + titreme_B2_elips (2026-11-26)
Kullanıcı: "titreme_B2_Elips videosu çok iyi bu arada şu anda" → elips kapatıldı ama kullanıcı beğendi; elipsi sahte yüz
eleyerek (FACE_MIN_FILL benzeri doğrulama) geri getirmeyi değerlendir.
- G1 GoT 21:20 (sahne 1): Eddard Stark'ın kolu sürekli kararıyor.
- G2 GoT 24:00: Bran yakın planda açık (çocuk), ama önceki sahnede arkadan görünürken karartıldı. Sol kenarda kararan kim?
- G3 GoT 25:09 (karşılama): Catelyn (kızıl saç, ortada) hiç kapanmamış: saçı ve bedeni açık. Ned'in kafasının sağında
  havada kara leke.
- G4 odak 02:14-02:16 (GoT 33:24): erkek, önce kendisi/elindeki şey, sonra eli ve havlu karartılıyor.
- G5 odak 02:20 (GoT 58:26): Bran yine kararmış (uzak/arkadan).
- G6 titreme_B2 Mentalist 0:31: sağdan ikinci kadın muhabirin saçı dikdörtgen olarak açıldı, hemen öncesinde kapalıydı.
- G7 titreme_B2 GoT 26:08: arkası dönük adamın kafası hariç her yeri kararıyor; kararmamalı.
### Geri bildirim teşhisleri (sizinti.py / teshis.py: scratchpad/teshis)
- G2/G5 Bran: yüz modeli uzun saçlı Bran'ı kız sanıyor → kadın giyim kuralı 'pantyhose' (tayt) + kimlik yayması.
  ✅ Gerçek modda çocuk izinde pantyhose düşer. G2'de soldaki kararan 1934 = Catelyn'in sırtı (doğru).
- G3 Catelyn: kırpımına Ned'in yüzü giriyor, yüz ortalaması karışık, _split_identity_switch izi böldü, ikinci yarı
  erkek sayıldı. Asıl kök: GoT'ta yüz modeli kadınları sık erkek sanıyor (yüzü erkek + beden ≥ 0.02 olan 129 iz,
  bakılan 36'nın neredeyse hepsi kadın). ✅ prep BODY_OVER_FACE=0.02 (GoT +144 iz, birkaç erkek de giriyor).
  Bölmeyi beden skoruyla engelleme denendi: 3 kadını açtı → kapalı (SPLIT_BODY_SURE=9).
- G6 muhabir: iz 361 (işaretli) 755'te bitiyor, aynı kadın 756'da iz 377 (tek yüz örneği arkadaki adamın, beden
  nötr −0.002). Devam bağı geometriden tutmuyor (oran 3.2, IoU 0.21). FEW_FACES kuralı eklendi ama yetmedi. ⏳ AÇIK:
  zayıf kanıtlı yeni iz, aynı yerde biten işaretli izi devralsın (çekim içi, 1-8 kare).
- G7 arkası dönük adam: segmentasyon kafa (2724, erkek) + kürk gövde (2731, yüzsüz, beden +0.012) diye bölmüş.
  "Erkek kafası altındaki gövde" kuralı denendi: 32 açılanın 3-4'ü kadın → KAPALI. ⏳ Doğru çözüm: yüzsüz parçanın
  beden skorunu üstündeki kafa kutusuyla birlikte kırpıp hesaplamak (skor yeniden hesap gerekir).
- G1 Ned kolu, G4 Viserys havlu: ⏳ teşhis edilecek (G4 kesiti listeden çıkarıldı: çıplaklık atlamalarına çok yakın).

## Fikir (kullanıcı, 2026-11-26): atlanan sahnenin özeti
"kötü sahneleri atlıyoruz ya. atladığımız sahnede neler yaşandığını altyazıdan veya speech to text ile veya görsel
yorumlamayla bi şekilde çıkarıp llm ile özetleyerek kısa bi siyah arkaplanda açıklama yazısı çıkararak yapabiliriz.
böylece bağlam kayboldu hikayeyi anlamadım ya diyenler susar."
- Kaynaklar: gömülü/harici altyazı (en ucuz, en doğru), yoksa STT (Whisper, offline), gerekirse temiz karelerden görsel
  açıklama. Özet: yerel LLM (offline ilk hedef) ya da isteğe bağlı API. Çıktı: odak.py'deki ATLANDI kartı gibi siyah
  kart, 1-2 cümle, müstehcen ayrıntı YOK (yalnız hikâye: "X ile Y evlendi, Z şehri terk etti").
- Dikkat: özet metni de temiz olmalı (LLM'e "cinsel içeriği anlatma, yalnız olay örgüsü" talimatı + filtre).
- Sıra: tesettür + çıplaklık atlama oturduktan sonra.
- G1 Ned kolu: KÖK = çekim kesmesi kaçıyor (anime eşiği 28; GoT karşılıklı çekim kesmeleri 24.5-26.4, çekim içi < 3).
  Cutie Catelyn maskesini Ned'in karelerine taşıyordu. ✅ Göreli kesme (fark ≥ 10 ve önceki 6 karenin ortancasının 6
  katı; gercek/backend.py CUT_*), analiz döngüsünde + tools/gercek_kesme.py ile eski analizlere (GoT +235 kesme, 807 iz
  parçası; Mentalist +10). Rastgele 24 adayın 22'si gerçek kesme. Yedek: analysis.json.kesme_bak.
- G6 muhabir: ✅ _link_head_trail (video.py, yalnız gerçek mod): zayıf kanıtlı yeni iz, son 8 karede işaretli izin
  kafasıyla ya da başka ize 'ikinci kafa' olarak geçmiş kafayla IoU ≥ 0.3 → devam. Mentalist 377 ✓, GoT +12 bağ.
- ⏳ GoT açılış jeneriği: harita parçası (iz 369, kafalı+yüzsüz) kadın işaretli. kisi_skor kafalı izlerde ayırmıyor
  (kadınlar −0.018..+0.007, çöp −0.034..0; denendi, Mentalist 8 kadın düştü → geri alındı). Başka sinyal: RTMDet kişi
  güveni, jenerik aralığı (bölümler arası tekrar eden açılış), ateş/harita gibi sahnelerde kare etiketi.
- Elips geri açıldı (kullanıcı B2'yi beğendi): SMALL_FACE_PX=160, yalnız ayrıştırma ≥ %15 yüz derisi bulduysa
  (ELL_MIN_FILL); bulmadıysa yüz açılmaz → ensedeki sahte yüz dairesi olmamalı. ⏳ 752-753 karelerinde doğrula.
- G7 arkası dönük adam: ✅ _under_male_head yeniden açıldı (pay 0.3) ama sıkı şartlarla:
  - erkek izi yalnız-kafa parçası olmalı (maske yüksekliği ≤ 1.6 × kafa kutusu);
  - kafa gövdenin üst bandının üstünde olmalı;
  - izin kendi kafası örneklerin < %25'inde görünmeli (3814 Cersei arkadan açılıyordu);
  - iz ≥ 5 örnek olmalı (7372 Daenerys'in omzu, 1 örnek).
  GoT'ta 4 iz açılıyor (2731, 2838, 3189, 7353), dördü de erkek. Mentalist'te 0.
- ⏳ Kişi olmayan parça (meşale ateşi, jenerik harita, beyaz örtü) kadın diye kararıyor. Kafalı-yüzsüz iz, beden
  0..0.018. Kalabalıkta bulanık kadınlar da 0.003..0.059: kadin_skor, kisi_skor ve no_humans ayırmıyor. Fazla
  kararma güvenli taraf, şimdilik bırakıldı. Aday çözüm: ayrı bir "insan mı" sınıflayıcısı (ör. RTMDet kişi güveni
  analize yazılsın).

## Atlanan sahne özeti — keşif (2026-11-26)
- GoT mkv'de İngilizce SRT akışı var: 521 satır. 77 atlama çekim parçası; ~10 atlama bloğu halinde birleşir
  (aralık < 10 sn). Satır sayısı:
  - 30:47-32:24 ve 34:27-36:22: diyalog var (3-4 satır / 8 sn);
  - 50:01-52:40 ve 54:10-54:29: diyalog neredeyse hiç yok (yalnız görüntü).
  Yalnız altyazı yetmez. Ek bağlam:
  - atlamadan önceki ve sonraki altyazı satırları;
  - sahnedeki karakterler (yüz/kimlik izleri);
  - konuşma tanıma (altyazısız dosya için).
- Kurulu araç yok: ollama, llama.cpp, whisper. RTX 4070 8 GB. Paket kurulumu kullanıcı onayı ister.
  Aday: llama.cpp + 3-4B instruct (Qwen2.5-3B Q4 ~2 GB), faster-whisper small.
- Temizlik:
  - LLM'e görüntü verilmez, yalnız metin (altyazı + karakter adları);
  - istem: tek-iki cümle, olay örgüsü, cinsellik/çıplaklık betimlemesi yok ("yakınlaştılar" düzeyi bile yok);
  - çıktı bir kara liste ile süzülür; şüphede genel kart ("Bu bölümde X ile Y arasında uygunsuz bir sahne
    atlandı").
- Akış:
  1. atlama bloklarını birleştir;
  2. her blok için: önceki 3 satır + içteki satırlar + sonraki 3 satır + karakter listesi → LLM;
  3. 3-4 sn siyah kart (render.py'deki ATLANDI kartı genişler).
- Çocuk kararı kimlik düzeyinde (prep._identity_child, ArcFace ortalama bağlantı kümeleri, kosinüs < 0.5,
  küme ≥ 20 yüz örneği). GoT'ta Arya, Bran ve Sansa kümeleri temiz çıktı; küme ortancaları Sansa −0.008,
  Arya 0.011, Bran 0.035. KIMLIK_COCUK_ESIK = 0.005 → Arya muaf, Sansa kapalı.
  ⏳ KULLANICI KARARI: Arya kapansın mı? Kapanacaksa 0.016 (örnekler: out/gercek/odak/ergenlik_ornek.jpg).
  - Bilinen sınır: 2422 Sansa'nın sırtı açılıyor. Kırpımdaki yüz Arya'nınki (yanında duruyor); kimlik de yüz
    örneği de Arya. Yüz-iz eşlemesi (yüz kutusu izin maskesinde mi) analizde kaydedilmeli.
  - Track düzeyi eşik 0.012 → 0.016: Sansa'nın 3 izi daha kapandı (11320, 11399, 11413).
- ⏳ G7 ilk yarı (37602-37717): aynı adamın kafası arkadan (kıvırcık saç) ayrı iz 2688. Yüz yok, beden 0.032 →
  kadın. Sonraki erkek yüzlü ize (2724) zincirleme denendi: GoT'ta 7 aday çıktı, 5'ine bakıldı; 2'sinde öndeki
  kadının saçı kafa kutusundaydı (1710, 5200) → uygulanmadı. Doğru çözüm yüz-iz eşlemesinin analizde kaydı.
- Komşu yüz: gercek/analyze.py FACE_IN_MASK = 0.4 (yüz kutusunun ≥ %40'ı kişinin maskesinde olmalı).
  tools/gercek_yuz_maske.py eski analizlere uyguladı: Mentalist 42/2538, GoT 478/29567 örnek. Rastgele 300 örnekte
  oran %1, 2422'nin iki örneği yakalandı. 2422 Sansa yeniden kapalı.
- Kafalı-yüzsüz iz eşiği 0.005 (KAFALI_YUZSUZ_ESIK; önceden −0.0009). GoT 13:00 infaz sahnesinde firarinin bedeni
  ve adamlar kararıyordu. Düşen: Mentalist 16, GoT 170. 50 örneğin ~45'i erkek ya da kişi olmayan parça (ateş,
  harita, sırtı dönük adam). Kalanı uzaktaki, cinsiyeti seçilmeyen küçük figürler.
- Karşılıklı çekim (prep._reverse_shot + tools/gercek_renk.py): omuz üstü çekimde öndeki kişi arkadan görünüyor.
  Renk histogramıyla (HSV 12x4x4, kesişim) ters çekimdeki yüzü kesin ize bağlanıyor; yüzsüz izler üzerinden en
  geniş yol, ±4 çekim, ±30 sn.
  - YALNIZ kadın yönü: erkek yönünde Mentalist'te 4 kadının saçı Jane'in saçı/takımı kadar benzedi (0.67 ↔ 0.65).
  - Karanlık izler (kütlenin > %60'ı en düşük V diliminde) ve kız çocuk kaynakları dışarıda. GoT açılışında ~40
    korucu parçası kadına bağlanıyordu.
  - Sonuç: Mentalist +14 (öndeki kadının sarı saçı 710 vb., fotoğraflar), GoT +31.
  - ⏳ Mentalist 699 (Jane'in arkadan kıvırcık saçı) hâlâ kararıyor; erkek yönü için daha iyi bir tanımlayıcı
    gerek (SigLIP gömmesi?).
- FEW_FACES_BODY = 0.015: az yüzlü (< 3) 'erkek' kararı yalnız beden ≥ 0.015 ise bozulur (önceden −0.0009).
  GoT −62 iz, çoğu arka plan adamı / sırtı dönük adam; 855 (infaz). Mentalist 377 artık _link_head_trail ile kapanıyor.
- SIRT_ESIK 0'a çekilmedi: GoT −86 iz, çoğu adamların sırtı ama 3808 (kızıl saç, Sansa/Catelyn sırtı, sirt −0.0023)
  açılıyordu. Adamlarınki −0.002..−0.005, ayrılmıyor. ⏳ Kafasız gövde için daha iyi sinyal: kafa + gövde kırpımı,
  saç rengi/uzunluğu?
- Erkek yönü (karşılıklı çekim, prep._reverse_shot_male + tools/gercek_gomme.py SigLIP2 maskeli kırpım gömmesi):
  - Mentalist'te Jane'in sırtını kadınlardan net ayırdı (pay 0.07-0.14, kadınlar ≤ 0). Kalabalıkta ise sahneyi ve
    ölçeği eşliyor: 273 kalabalıktaki kadın ↔ yürüyen adam 0.948. Bu yüzden yalnız ön plan izi (boy ≥ 0.8, ≥ 3
    örnek).
  - GoT'ta 0.85 eşiği kızıl/sarı saçlı kadın sırtlarını açtı (3680, 3725, 3735). Erkek aday çok olunca en yüksek
    benzerlik şişiyor; paylar örtüşüyor (kadın 0.07-0.15, erkek 0.06-0.09).
  - Eşik 0.93'e çekildi (≈ aynı kişi): Mentalist 1, GoT 6 iz açılıyor. Jane'in sırtlarının çoğu hâlâ kararıyor
    (güvenli taraf).
  - ⏳ Daha iyisi: aday sayısına göre düzeltme (en iyi k'nın ortalaması / z-skoru) ya da kimlik modeli (ReID).
- Atlanan sahne özeti (tools/gercek_ozet.py, llama.cpp b12779 CPU + Qwen2.5-3B, ~/.local/share/kolaysansur/llama):
  ERTELENDİ (kullanıcı 2026-11-27: "öncelikli değil"). Bulgular:
  - GoT bloklarının çoğunda altyazı 0-5 satır. Bu bloklar için kartta sabit metin yeter.
  - Dolu blokta (30.8 dk, 26 satır) Qwen 3B "etkisi yok" dedi ve Çince karıştırdı. Daha güçlü model gerekiyor
    (Gemma 3 4B denenmedi).
  - Altyazıda konuşanın adı yok; yüz kimliğine isim eşlemesi lazım.
  - `--log-disable` llama-completion çıktısını da kapatıyor.
- Ormandaki gereksiz karartmalar (GoT 17:30: kurt yavrusu 1256, arkadaki adam 1266, Bran'ın başı 8104). Denenen
  iki kural da reddedildi:
  - "±20 sn içinde yetişkin kadın yüzü yoksa yüzsüz iz erkek": GoT'ta 103 iz açıyor, aralarında Jon Arryn'in
    başındaki kukuletalı figürler (Sessiz Rahibeler) var.
  - "Tek örnekli kafalı yüzsüz iz kadın sayılmaz": 95 iz açıyor, aralarında kadın saçları var (2222, 2427, 4864).
  - Ateş/meşale parçaları (12, 38, 46, 61) ayrı bir süzgeç ister.
