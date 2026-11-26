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
- Plan: SigLIP2'ye "a woman's hand/arm/legs" vs "a man's hand/arm/legs" cümleleriyle ölç; bacak için kaçırmama
  yönünde eşik. Aynı çekimde kadının kendisi görünüyorsa kol zaten onun maskesinde. Başka çekimle iz bağlama zor.

## 4. Yüz titremesi (0:31 kalabalık)
- Kullanıcı önerisi: yüz maskesine de Cutie yayması. Kök: 40-60 px yüzlerde ayrıştırma kareden kareye farklı
  (ardışık IoU çoğu kez < 0.3, ara ara boş), dedektör ara ara kaçırıyor.
- ⏳ Değerlendirme / öneri: bkz. sohbet; ölç → seç → odakta test.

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
