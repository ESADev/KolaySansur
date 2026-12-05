---
name: heredoc-tirnakli
description: Kabukta not/günlük dosyasına metin eklerken heredoc tırnaklı olmalı — ters tırnaklı komut adı çalışır
metadata:
  type: feedback
---
Günlüğe (GECE_PLANI.md vb.) `cat >> f <<EOF` ile yazarken metindeki `komut` ters tırnakları komut olarak çalışır.
30 Kas 22:45'te notta geçen "`codex login`" gerçekten çalıştı (OAuth sunucusu açtı), not yazılmadı; durduruldu.

**Why:** tırnaksız heredoc'ta $(), `` ve $DEGISKEN genişler; dış servise giriş gibi yan etkili komut tetiklenebilir.
**How to apply:** metin bloklarında her zaman `<<'EOF'`; değişken gerekiyorsa (saat gibi) ayrı `echo` satırıyla ekle.

Yan etki (2 Ara, 3 kez): tırnaklı heredoc'ta $(date) çalışmadığı için GECE_PLANI not saatini ELLE yazdım ve hepsi ileri
tarihli çıktı (20:35 yazdım, saat 20:05'ti). Saat damgası her zaman ayrı satırla: `printf "  (%s) " "$(date +%H:%M)" >> dosya`,
sonra gövde `cat >> dosya <<'EOF'`. Saati asla tahmin etme.
