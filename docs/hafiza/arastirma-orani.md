---
name: arastirma-orani
description: Zamanın ~%80'i elindeki yöntemle ilerleme, ~%20'si yöntem/araç araştırması, retro, başka ajanlara danışma, sıfırdan deep research
metadata:
  type: feedback
---

Elimizdeki modelleri (NudeNet, Freepik, JoyTag, SigLIP2, CLAP...) en iyisi varsayıp hep onların eşik/kuralını
cilalamakla tıkanma. Zamanın ~%80'i mevcut yöntemle ilerleme, ~%20'si: yeni yöntem/model/araç araştırması,
retrospektif, başka ajanlara (red-team, Codex, farklı model) danışma, sıfırdan deep research yaptırma.

**Why:** Kullanıcı (2026-11-27): "elimizdeki modellerin en iyi olduğunu varsayıp hep bunları mükemmelleştirmeye
çalışmakla tıkanıp kalmamaya da dikkat et. prensip olarak yaz hafızana." Gece boyunca eşik/kapı ayarlarıyla uğraşıldı;
asıl büyük sıçramayı ise araştırmayla bulunan VideoSkip dış referansı getirdi (GoT kaçan 19 → 2 sn).

**How to apply:** Uzun döngülerde (korpus iyileştirme, gece planı) her ~4-5 iyileştirme adımında bir araştırma adımı
koy: "bu sorunu başkaları hangi modelle/yöntemle çözüyor?" (video NSFW / sahne sınıflandırma / VLM / ses), alternatif
modeli küçük örnekte dene, ya da bağımsız bir ajana sıfırdan araştırma yaptır. Aynı sinyale üçüncü eşik ayarı
denemeden önce dur ve araştır. İlgili: [[gercek-mod]], [[rule-change-verification]]
