# Klasör düzeni (2 Ara 2026)

**İzlenecek çıktılar `~/Videos/izle/` altında** (`out/izle` aynı yere bağlantı):

| Yol | Ne |
|---|---|
| `~/Videos/izle/<Dizi>.SxxEyy.kolaysansur.vN.mp4` | Bölümün **son hazır** sürümü (yalnız bu üstte durur) |
| `~/Videos/izle/eski/` | Önceki sürümler (karşılaştırma için; silinmez, yer gerekirse buradan) |
| `~/Videos/izle/<slug>/is/` | Bölümün çalışma klasörü: analiz, önbellek, render logları, denetim raporları |

**`out/` — üretilen her şey (git dışında):**

| Yol | Ne | Canlı mı |
|---|---|---|
| `out/gercek/karartma/` | İnceleme sayfası (`:8765/set`) klipleri, set.json, yorumlar | **evet** (ks-inceleme) |
| `out/gercek/korpus/` | Korpus sırası: gpu.sh, indirici.sh, loglar | **evet** (ks-gpu, ks-indir) |
| `out/gercek/…` | Diğer gerçek mod deneyleri (got, hotd, kesit…) | hayır |
| `out/bb/` | Bölüm render betikleri (`bb_vN.sh`) | — |
| `out/ab/` | Atlama/bant A/B sonuçları (`gen/` = tools/ab) | — |
| `out/anlatim/` | Atlanan sahne anlatımı denemeleri | — |
| `out/log/` | Tek seferlik iş logları | — |
| `out/arsiv/anime_2026-11/` | Anime dönemi (13-26 Kas): cg, mha, kny, haikyu, checkpoints, eski `data/` ve `runs/` | hayır |

Kurallar:
- Yeni bölüm render'ı: betik `out/bb/`, çıktı `~/Videos/izle/` üstü; bir önceki sürüm aynı anda `eski/`'ye.
- Tek seferlik log `out/log/`'a; `out/` köküne dosya bırakılmaz.
- `out/gercek/karartma` ve `out/gercek/korpus` taşınmaz (systemd servisleri yolu sabit kullanıyor).
