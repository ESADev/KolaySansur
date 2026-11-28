---
name: bosta-bekleme
description: GPU işi kullanıcı yüzünden durdurulunca saatlerce boş bekleme; CPU işine geç, kullanıcının yokluğunu sinyallerden çıkar
metadata:
  type: feedback
---
GPU işçisini kullanıcı masaüstünde diye durdurduğumda "gidiyorum" demesini bekleyip 2,5 saat yalnız durum kontrolü
yaptım; kullanıcı "kaç saattir çalışmıyor musun... oha yuh ciddi misin?" dedi (2026-11-28). Oysa "uzaktan ssh
yapamıyorum" demişti, yani bilgisayar başında değildi.

**Why:** Kullanıcı 2 günlük otonom çalışma bekliyor; boş geçen her saat kayıp, ve tek GPU kısıtı CPU işini engellemez.
**How to apply:** GPU durdurulduysa hemen CPU'da yapılabilecek bir sıradaki işe geç (analiz, ölçüm, sayfa, notlar).
Kullanıcının varlığı belirsizse kendi mesajındaki ipuçlarını oku ya da bir cümleyle sor; "başlatayım mı?" diye
saatlerce bekleme. İlgili: [[process-kill-and-gpu-jobs]], [[arastirma-orani]].
