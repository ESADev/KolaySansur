---
name: erkek-bant-son-care
description: Kullanıcı kararı (1 Ara 2026 ~13:50) — iç çamaşırlı erkekte göbek-diz bandı 18:00'e kadar güvenilir olmazsa son çare baş hariç tüm beden karartması
metadata:
  type: project
---
Kullanıcı (2026-12-01 ~13:50): "eğer erkek iç çamaşırlıysa ve güvenilir şekilde göbek-diz kapağı altını kapatamıyorsak o
zaman erkeğe de kafa hariç tüm vücut sansürü koyabiliriz" + "ama yine de zorla göbek-diz bandını. en son çare olsun yani
18.00'a kadar güvenilir seviyede düzeltemediysek".

Kullanıcı ek (~13:55): "erkekte saçı kapatmaya da gerek yok" → son çarede baş SAÇ DAHİL açık kalır; genel olarak erkek
başı/saçı hiç kararmamalı (Spartacus'ta bazı erkek başlarının kararması zaten hata olarak bildirilmişti).

**Why:** BB S01E01'de Walt'ın külotlu karelerinde bant düşüyordu (ATR iç çamaşırını etek/üst giysi sanıyor); kaçan,
fazladan kötü. Kullanıcı bandın düzelmesini tercih ediyor, tam beden yalnız yedek.
**How to apply:** 18:00'e kadar bant düzeltmelerine (KS_AVRET_ETEK, IC, KALCA, ALT) devam; 18:00'de BB açılan aralık
denetiminde (tools/acilan_denetim.py) hâlâ bantsız erkek avreti varsa iç çamaşırlı erkek çekiminde baş hariç tüm beden
karartmasını aç. Tetikleyici adayı vlm.json ic≥0.5 & ic_kadin<0.5 — ama ic_kadin Walt'a da 0.75 diyebiliyor (çekim 4),
tetikleyiciyi de denetle. Bkz. [[erkek-ic-camasiri-ayirt]], [[atlama-sinirlari]].

**Uygulandı (1 Ara 18:07):** Genel KS_ERKEK_TAM değil, dar hâli KS_AVRET_CEKIM_TAM=1 (varsayılan açık): yalnız alt gövde
kanıtlı çekimlerde (çıplak gövdeli bir izin örneğinde ALT_ETIKET ≥ ALT_ESIK) çıplak gövdeli/iç çamaşırlı izler baş hariç
tüm gövde. Sebep: iç çamaşırı yakın planlarında poz yok, şerit boş kalıyor (BB 41:27 iz 2767). Kaçağı bulan:
erkek_bant_denetim "kayık/eksik bant" sınıfı (bel-diz örtüm < 0.5). Bkz. [[erkek-ic-camasiri-ayirt]].
