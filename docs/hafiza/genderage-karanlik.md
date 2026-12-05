---
name: genderage-karanlik
description: insightface genderage karanlık yüzde erkeğe "kadın" diyor (BB Jesse 0.05); parlaklık normalizasyonu çözüm değil — genç kadınlara da ham 1.0 "erkek" diyor
metadata:
  type: project
---
BB S01E01 30:02 (iz 2122, yüz ortalaması ~20): genderage erkek olasılığı 0.05-0.18, yüz parlaklığı 110'a normalize
edilince 0.99. Ama 584 yüzlük BB taramasında normalizasyon 49 cevabı iki yöne de bozdu (kadın→erkek 0.60-0.77, erkek→
kadın), ve kadın işaretli izlerde ham genderage sınıftaki genç kadınlara 1.0 "erkek" diyor (568/631/637/578).
"Normalize ≥ 0.9 → kadın vetosu" bu kadınları açardı → reddedildi (2 Ara). JoyTag facial_hair/mustache da ayırmıyor
(gerçek kadınlarda 0.22-0.35).

**Why:** Kullanıcı v13 26:28 "adamın bıyığı var nasıl kadın sandı"; ucuz yüz düzeltmeleri kaçan üretir.
**How to apply:** Kadın kararını yüz modeliyle düzeltmeye çalışma; yüzlü kadın izleri için VLM "erkek mi kadın mı"
doğrulaması (GPU) doğru yol. Betikler: scratchpad ga_norm.py / yuz_norm.py mantığı. Bağlı: [[erkek-ic-camasiri-ayirt]]
