---
name: checkpoint-outputs
description: KolaySansur'da her checkpoint = git etiketi + out/checkpoints/<tarih>_<ad>/ klasörüne videolar + NOT.md
metadata:
  type: feedback
---

Her checkpoint'te: (1) commit + `git tag -a checkpoint-<ad>`, (2) `runs/<ad>/` anlık görüntü (tools/snapshot_outputs.py), (3) **çıktı videolarını `out/checkpoints/<YYYY-MM-DD>_<açıklayıcı-ad>/` klasörüne kopyala** + NOT.md (etiket, commit, kullanıcının yorumu, geri getirme komutu).

**Why:** Kullanıcı (2026-11-14): "her checkpoint'in çıktısını ismiyle isimlendirip bi klasöre at. ben ilerde o klasörde gezerek bu hali geri getir diyebileyim". Geri dönülebilirlik önemli; videolar git'te yok (mp4 gitignore).
**How to apply:** Kullanıcı "checkpoint al" deyince üçünü birden yap. İlgili: [[rule-change-verification]]
