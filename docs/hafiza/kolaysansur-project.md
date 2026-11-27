---
name: kolaysansur-project
description: "KolaySansur'un amacı, kapsamı ve GuvenliIzle ile ilişkisi (kodda yazmayan bağlam)"
metadata:
  node_type: memory
  type: project
  originSessionId: 57432042-5117-4215-a78b-a5963bc9cde3
  modified: 2026-11-13T08:49:14.338Z
---

KolaySansur: gençler için İslami hassasiyete (tesettür/avret) göre anime karakter ve sahne sansürü. Hedef içerik normal shounen seriler; genital/hentai kapsam dışı (zaten izletilmez), ama ara sıra açık meme ucu olabilir.

- İlk hedef offline: bölüm önceden analiz edilip sansürlü video üretilir. Canlı tespit sonraki hedef.
- Kullanıcının tercihi: sakıncalı karakter → yüz hariç tüm vücut siyah. Öpüşme/yakınlaşma/banyo sahneleri sansürlemek yerine **atlanır** (görüntü ve ses kırpılır); sansürlenirse ses de kapatılmalı.
- Kardeş proje `~/dev/GuvenliIzle`: elle denetimli Node video sitesi (skip/blur/black + mute). KolaySansur'un sahne kararları onun formatında `censors_<seviye>.json` yazar. Kullanıcı (2026-11-13): "ilerde birleştirebiliriz ama çok açgözlü olmayalım, şu an çalışması daha önemli." Birleştirmeyi kullanıcı istemeden başlatma.
- Lisans kararı (AGPL açık kaynak mı, kapalı/ticari mi) henüz verilmedi; KARARLAR.md'de açık karar olarak duruyor.

**Why:** Bunlar kullanıcının sohbette verdiği kapsam kararları, kodda yazmıyor.
**How to apply:** Yeni özellik/eşik önerirken bu kapsamla kıyasla; testte [[no-nsfw-test-downloads]] kuralına uy.
