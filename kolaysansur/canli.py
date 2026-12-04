"""Canlı (gerçek zamanlı) mod: ekran kuralı — sistem geleceği görmez, yalnız GECIKME_SN kadar önden bakar.

Ekran koruma vizyonunda görüntü ekrana 0,5 sn gecikmeli yansır: bir kare gösterilirken sistem 12 kare (24 fps) ilerisini
analiz etmiş olur. Çevrimdışı modda karar tüm filmi görerek verilir (bir izin herhangi bir örneği işaretliyse izin
TAMAMI karartılır); canlı modda bir kare, yalnız o kare + gecikme payına kadar görülenle verilen kararla çizilir.

Bu dosya canlı modu aynı boru hattı üstünde BENZETİR (tools/profil_gercek.py --canli):
  1. analiz: anahtar kare + yayma (K_MAX 8, hareket bütçesi 30), örnek 12 karede bir, kişi kırpımı iz başına en çok
     saniyede bir, kesme TransNet yerine kare farkı (TransNet ~1 sn ileri bakar), seçili CNN'ler TensorRT fp16
     (tools/fp16_ab.py ile açılma %0,086 ölçülen anahtarlar), VLM yok (CPU'da çekim başına saniyeler).
  2. karar: her ADIM karede bir, analiz o anki bilinen kareye (kare + gecikme) kırpılıp decide yeniden çalışır; çıkan
     işaretli izler yalnız o adımın karelerine uygulanır. İz, işaretlendiği andan GECIKME kadar öncesinden itibaren
     karartılır; daha önceki kareleri ekranda çoktan geçmiştir (canlı modun güvenlik bedeli, rapor §12).
  3. render: Cutie yayması yok, NVENC; sahne atlaması ekranda yapılamaz → o kareler tam bulanıklaştırılır.

Gerçek bir canlı oynatıcıda üç aşama aynı anda koşar (analiz GPU'da, karar CPU iş parçacığında, çizim + kodlama
NVENC'te); benzetim onları sırayla çalıştırıp her birinin süresini ayrı ölçer.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

GECIKME_SN = 0.5
ADIM = 6                    # kare: karar bu sıklıkla yenilenir (gerçek oynatıcıda sürekli)
K_MAX, BUTCE = 8, 30.0      # anahtar kare (kolaysansur/keyframe.py, tools/kf_sim.py ızgarası)
ORNEK = 12                  # kare: dönemsel örnek (çevrimdışı 6)
IZ_ORNEK = 24               # kare: aynı izin kişi kırpımı en sık bu kadar karede bir sınıflanır
FP16 = {"g_puan", "g_kafa", "g_yuz", "g_kimlik", "g_yas"}
OFF = 1_000_000
PENCERE_SN = 60.0           # karar penceresi: son bu kadar sn'de yaşayan izler (kimlik yayması, sahne devamı yeter)             # işaretli iz parçası numarası = özgün iz + OFF


def ayarla() -> None:
    """Canlı mod ayarlarını süreç içinde uygular (model oturumları açılmadan önce çağrılmalı)."""
    from . import gpu, keyframe
    from .gercek.backend import GercekBackend
    gpu.FP16 = set(FP16)
    keyframe.K_MAX, keyframe.MOTION_BUDGET = K_MAX, BUTCE
    GercekBackend.TRANSNET = False
    GercekBackend.VLM = False


def analiz(video, work, analyzer) -> dict:
    from .video import analyze_video
    return analyze_video(video, work, analyzer, sample_every=ORNEK, keyframe=True, track_resample=IZ_ORNEK)


def _kirp(a: dict, T: int, lo: int = 0) -> dict:
    """Analizi ilk T kareye kırpar; lo'dan önce biten izler ve örnekler düşer (kayan pencere: karar süresi film
    uzunluğundan bağımsız kalır). Kare listesi mutlak indeksli kalır; decide izleri yerinde böldüğü için penceredeki
    karakter kayıtları kopyalanır."""
    frames = list(a["frames"][:T])
    for f in range(lo, T):
        fr = frames[f]
        if "chars" in fr:
            frames[f] = {**fr, "chars": [dict(c) for c in fr["chars"]]}
    tracks = {}
    for k, tr in a["tracks"].items():
        if tr["first"] >= T or tr["last"] < lo:
            continue
        tracks[k] = {**tr, "last": min(tr["last"], T - 1), "samples": [s for s in tr["samples"] if s["frame"] < T]}
    return {**a, "frames": frames, "frames_total": T, "tracks": tracks,
            "shots": [[s, min(e, T - 1)] for s, e in a["shots"] if s < T],
            "scene_samples": [s for s in a["scene_samples"] if lo <= s["frame"] < T]}


def nedensel_karar(work, level: str) -> tuple[dict, dict, dict]:
    """Ekran kuralıyla karar. Dönüş: (render için analiz, karar, istatistik)."""
    from .video import decide
    work = Path(work)
    a = json.loads((work / "analysis.json").read_text())
    cc_p = work / "ccip.npy"
    cc = np.load(cc_p) if cc_p.exists() else None
    fps, N = a["fps"], a["frames_total"]
    L = int(round(GECIKME_SN * fps))
    tara_p, tam_p = work / "tara.npz", work / "tara_tam.npz"
    tara = None
    if tara_p.exists() or tam_p.exists():
        if not tam_p.exists():
            tara_p.replace(tam_p)
        z = np.load(tam_p)
        tara = {k: z[k] for k in z.files}
    per_frame: list[dict | None] = [None] * N
    sahne: list[dict | None] = [None] * N
    sureler = []
    try:
        for c in range(0, N, ADIM):
            T = min(N, c + L + 1)
            at = _kirp(a, T, max(0, T - int(PENCERE_SN * fps)))
            if tara is not None:
                keep = tara["frame"] < T
                np.savez(tara_p, **{k: (v[keep] if v.ndim and len(v) == len(keep) and k not in ("nn_classes",) else v)
                                    for k, v in tara.items()})
            t0 = time.perf_counter()
            d = decide(at, level, cc, work)
            sureler.append(time.perf_counter() - t0)
            fl = d["flagged_tracks"]
            for f in range(c, min(c + ADIM, N)):
                fr = at["frames"][f]
                if "chars" in fr:
                    per_frame[f] = {k: fl[str(ch["track"])] for k, ch in enumerate(fr["chars"])
                                    if str(ch["track"]) in fl}
            for s in d["scenes"]:
                a_, b_ = max(c, int(s["start"] * fps)), min(c + ADIM, N, int(np.ceil(s["end"] * fps)))
                for f in range(a_, b_):
                    sahne[f] = s
    finally:
        if tara is not None:
            tam_p.replace(tara_p)

    # Render girdisi: işaretli karelerdeki karakter iz numarası özgün + OFF (işaretsiz kısım özgün numarada kalır)
    out = json.loads((work / "analysis.json").read_text())
    flagged, span = {}, {}
    for f, fl in enumerate(per_frame):
        if not fl:
            continue
        for k, info in fl.items():
            ch = out["frames"][f]["chars"][k]
            new = ch["track"] + OFF
            ch["track"] = new
            flagged[str(new)] = info
            lo, hi = span.get(new, (f, f))
            span[new] = (min(lo, f), max(hi, f))
    for new, (lo, hi) in span.items():
        tr = out["tracks"][str(new - OFF)]
        out["tracks"][str(new)] = {**tr, "first": lo, "last": hi,
                                   "samples": [s for s in tr["samples"] if lo <= s["frame"] <= hi]}
        flagged[str(new)] = {**flagged[str(new)], "first": lo, "last": hi}
    scenes, f = [], 0
    while f < N:
        if sahne[f] is None:
            f += 1
            continue
        g = f
        while g + 1 < N and sahne[g + 1] is not None:
            g += 1
        s = sahne[f]
        scenes.append({**s, "start_frame": f, "end_frame": g, "start": round(f / fps, 3), "end": round((g + 1) / fps, 3),
                       "action": "blur", "mute": bool(s.get("mute") or s.get("action") == "skip")})
        f = g + 1
    karar = {"level": level, "scenes": scenes, "flagged_tracks": flagged, "canli": True}
    ist = {"karar_cagri": len(sureler), "karar_ort_sn": round(float(np.mean(sureler)), 3) if sureler else 0,
           "karar_max_sn": round(float(np.max(sureler)), 3) if sureler else 0, "karar_top_sn": round(sum(sureler), 2),
           "adim_sn": round(ADIM / fps, 3), "iz": len(flagged), "sahne": len(scenes)}
    return out, karar, ist


def render(work, level: str, out_path, analysis: dict, karar: dict, encoder: str = "nvenc"):
    from .video import render_video
    return render_video(work, level, out_path, quiet=True, propagate=False, hardsub="off", encoder=encoder,
                        analysis=analysis, decision=karar)
