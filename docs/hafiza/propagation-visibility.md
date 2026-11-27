---
name: propagation-visibility
description: KolaySansur kimlik yayması — taşınan sebep ancak hedef sahnede o bölge görünüyorsa geçerli; aşırı karartma denetimi
metadata:
  type: project
---

Kimlik yayması (ayni_karakter) başka sahnedeki sebebi (kisa_etek, bodysuit, large_breasts) bel üstü / yüz yakın planındaki aynı karaktere taşıyordu → MHA S3E02 5:05 otobüs ortası ve 6:06 yüz+kol yakın planı karardı (2026-11-16, kullanıcı fark etti). Çözüm: bacak sebepleri LEGS_SEEN, boyut sebepleri TORSO_SEEN kanıtı ister; gömlek+kravatlı üniforma UPPER_COVER sayılır ve 'bodysuit' etiketini düşürür. Kullanıcı ilkesi: "sadece yüzü gözüküyorsa sansürlemeyiz".

**Why:** Önceki doğrulamalar yalnız "kalkan izler doğru mu"ya bakıyordu; "karartılan kısım gerçekten görünen sorunlu bölge mi" hiç ölçülmedi, aşırı karartmayı kullanıcı izleyerek yakaladı.

**How to apply:** Karar kuralı değişince [[rule-change-verification]] adımlarına ek olarak: işaretli izlerden sebebi yalnız `ayni_karakter` ile gelen ve karede alanı büyük (>%15) olanları listele, ızgarada sebebin o karede görünüp görünmediğine bak. İlgili: [[ccip-identity-limits]]
