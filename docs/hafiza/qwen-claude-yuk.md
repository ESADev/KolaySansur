---
name: qwen-claude-yuk
description: Toplu görsel kararlar yerel Qwen3-VL 2B'de kalır; kullanıcının Claude Code'u yalnız az sayıda iş (anlatım, belki kararsız kırpımlar) için
metadata:
  type: feedback
---
Kullanıcı 30 Kas 23:05: "qwen kalsın... claude'a az yük yükleyelim". Qwen film başına binlerce kırpım kararı veriyor;
Claude Code çağrısı ~8 sn ve kullanıcının kotasından yer, harness'ı olmayan kullanıcı da karartma almalı.

**Why:** hacim ve kota; harness opsiyonel.
**How to apply:** Claude/harness'a yalnız film başına az sayıda iş gönder (anlatım olayları; ileride Qwen'in kararsız
kaldığı ≤50 kırpım için ikinci görüş, önce uyum oranı ölçülerek). Bkz. [[atlanan-sahne-anlatim]].

Güncelleme 30 Kas 23:20 (kullanıcı): harness zekâsı daha iyi karartma/atlama için de kullanılsın ("bissürü sorunu
çözebilir") AMA harness'sız kullanıcı da iyi deneyim almalı ve abonelik token'ı sömürülmemeli. İlke: Claude kare başına
değil film başına/şüpheli küme başına çağrılır; metin (altyazı) ucuz, görsel pahalı → görseller ızgarada toplu, küçük;
sonuç film hash'iyle önbelleğe; film başına bütçe tavanı (ayarlanabilir). Önce Qwen↔Claude uyum ölçümü.
