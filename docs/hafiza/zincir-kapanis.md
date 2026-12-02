---
name: zincir-kapanis
description: Render arkasına zincirlenen işler (denetim, taşıma) makine kapanınca sessizce kaybolur; oturum başında yarım zinciri kontrol et
metadata:
  type: project
---
Uzun render'ın arkasına systemd-run ile zincir kurulursa (render → faststart → denetim → klasör taşıma) ve kullanıcı makineyi
kapatırsa, zincirin kalanı yeniden başlamaz. 2 Ara 10:44'te omarchy shutdown: BB v13 HAZIR olmuştu, denetim_v13.txt yalnız uyarı
satırlarıyla kaldı, tasi_gercek.sh hiç çalışmadı. 16:43'te fark edildi.

**Why:** Zincir adımları başarı işareti bırakıyor (HAZIR, DENETIM_BITTI, TASINDI) ama kimse oturum başında bunlara bakmıyordu;
yarım denetim dosyası "var" göründüğü için kolayca bitmiş sanılabilirdi.
**How to apply:** Oturum ya da nabız başında son zincirin işaretlerini kontrol et (render log'unda HAZIR, denetim dosyasında
DENETIM_BITTI, taşıma günlüğünde TASINDI); eksik olan adımı yeniden koş. Zincir betiğinde her adım tamamlanma işareti yazsın ve
yeniden koşulabilir olsun (taşıma: hedef varsa atla; mtime anahtarlı önbellekleri korumak için os.utime). Bkz. [[uzun-render-dondur]].
