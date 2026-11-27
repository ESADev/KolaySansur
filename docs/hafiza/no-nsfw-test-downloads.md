---
name: no-nsfw-test-downloads
description: "KolaySansur test verisi indirme sınırı — explicit olmayan serbest, explicit en fazla ~5 adet; toplu explicit indirme yok"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 57432042-5117-4215-a78b-a5963bc9cde3
  modified: 2026-11-15T18:21:50.756Z
---

Test verisi indirirken: explicit OLMAYAN anime görselleri (general/sensitive/questionable, bölüm kareleri, karakter önizlemeleri) serbestçe indirilebilir. Explicit içerikten en fazla ~5 adet. Onlarca explicit görsel toplu indirmek yasak.

**Why:** Kullanıcı (2026-11-13) önce "veri setinden bissürü explicit şey indirme... ağ trafiğimi görürler, sapık zannederler" dedi; sonra netleştirdi: "toplu derken 10larca explicit şey indirme dedim. tamamen explicit olmayan şeylerden zaten indirebilirsin, explicit olanlardan da 5 tane daha indirsen bi şey olmaz. kapsamlı test et".

**How to apply:** Kapsamlı test için kaynaklar: HF `BangumiBase/<seri>` önizlemeleri, `Fitsd/anime_video_and_anime_screenshots` zip'lerinden Range ile örnek kare (`tools/fetch_zip_sample.py`). Danbooru Türkiye'de BTK engelli (195.175.254.2) ve cdn.donmai.us 403 — engel aşılmaz. Hedef içerik shounen olduğu için explicit genelde gereksiz. İlgili: [[kolaysansur-project]]

2026-11-15: Kullanıcı "repo'da sansürlenmemiş kötü anime karakteri kalmasın, anime bölümleri hariç (shounen onlar zaten)" dedi. data/samples, data/eval/bangumi, data/eval/frames/{akame,gotoubun,gotoubun2,mushoku}, data/cases/kullanici_yelan.png ve sentetik test videoları silindi. Bu yüzden tools/eval.py ile Bangumi ve sentetik ölçümü artık çalışmaz; yalnız Kimetsu kareleri kaldı. Test için indirilen bölüm-dışı görseller iş bitince silinmeli, diskte tutulmamalı. Git geçmişinde hiç görsel yok (data/ ve out/ gitignore'da).

2026-11-27 (canlı çekim): Kullanıcı VideoSkip korpusu için "listenin her dizi bölümünü veya filmini indirip ilgili
dakika aralıklarını kırpıp yazılımımızı üzerinde çalıştıralım, sürekli loop" dedi → katalogdaki öğeler (explicit
dahil) korpus için indirilebilir. AMA bütçe: "370 gb indirme yapmak istemiyorum. 50 gb ile başla, eğit eğit sonra
sonraki dizi filmlere geç" → tools/gercek_korpus.py BUTCE_GB=50 (out/gercek/korpus/butce_gb); kaynak kesildikten
sonra silinir, yalnız klipler kalır. Bütçe artırımı kullanıcıya sorulur. Kullanıcıya hiçbir kare gösterilmez.
