"""Canlı çekim (film/dizi) modu: anime modelleri yerine gerçek görüntüde çalışan muadiller.

Karar ve render katmanı anime ile ortaktır (video.py, decide.py, rules.py). Bu paket yalnız analizi
değiştirir ve çıktıyı aynı biçimde üretir: kişi maskesi + kafa kutuları + danbooru sözlüğünde etiketler
+ bölge kutuları + kimlik vektörü + kare rating'i. Model seçimi ve gerekçesi: research/gercek/.
Modeller models/gercek/ altına indirilir (gitignore).
"""
