---
name: arkadan-uzun-sac-erkek
description: Arkadan görülen uzun saçlı erkek (BB 586) her sinyalde "kadın" — VLM bile 0.91; fazla tarafı, çözüm yok (3 Ara)
metadata:
  type: project
---
BB S01E01 7:27 sınıfta uzun kıvırcık saçlı erkek öğrenci arkadan (586, yüz yok): JoyTag kadin 0.62 + pantyhose,
beden 0.031 → kadın; VLM KADIN_SORU bağlamlı kırpım 0.89-0.92 (gerçek arkadan kadınlar Skyler 186/200/204: 0.4-0.75,
946: 0.01-0.9 karışık). Aynı kişi yüzlü izlerde (587/669/687/697) "yuzlu" VLM ile doğru erkek oluyor; ama 586 yüzsüz ve
CCIP gömmesi yok, renk histogramı erkek yönünde güvensiz (Mentalist saç benzerliği, prep._reverse_shot yorumu).

**Why:** Saç uzunluğu bütün modellerin baskın kadın ipucu; arkadan erkek/kadın ayrımı için PAR (yaya öznitelik tanıma,
PA-100K/PETA/RAP) modelleri tasarlanmış ama hazır ONNX bulunamadı (PP-Human öznitelik modeli Paddle biçiminde, dönüşüm kurulum ister).
**How to apply:** Bu sınıf hata fazla tarafında (kabul). Yeniden ele alınırsa: aynı çekim/sahnede yüzlü-erkek kesin izle
giysi bölgesi (saç hariç) eşleşmesi, ya da kullanıcı onayıyla PP-Human öznitelik modeli dönüşümü. [[ortulu-kisi]] [[genderage-karanlik]]
