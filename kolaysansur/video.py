"""Bölüm işleme: analyze (modeller, bir kez) → render (seviyeye göre karar + video, ucuz).

work/ klasörü:
  analysis.json        meta, sahneler (shot), sahne örnekleri, karakter izleri (track), kare listesi
  masks/NNNNNN.png     karakter etiket haritası (0 = boş, k = o karedeki k. karakter), küçültülmüş

Karar mantığı (gençlere yönelik: kaçırmak, fazla sansürden kötü):
  - Karakter izi, örneklerinden BİRİNDE bile sakıncalıysa tüm izi boyunca karartılır.
  - Sahne, örneklerinden birinde bile tetiklenirse sahnenin tamamına kategori aksiyonu uygulanır.
  - Segmentasyonun bir iki karede karakteri kaçırması sızıntı olmasın diye, işaretli izin kısa
    boşlukları son maskesiyle doldurulur.
"""
from __future__ import annotations

import json
import queue
import shutil
import threading
import subprocess
import sys
import time
from bisect import bisect_right
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

from .analyze import Analyzer
from .decide import character_reasons, gender, is_person, pair_signal, scene_action, scene_reasons
from .render import black_out, blur_frame, body_mask
from .rules import CHILD_MIN, SCENE_NUDITY, MALE_NUDITY_TAGS, NUDITY_RATIO, NUDITY_REPEAT, NUDITY_STRONG, NUDITY_TAGS, get_level

SHOT_CUT = 28.0       # 64x36 gri karede ortalama mutlak fark; üstü = yeni sahne
DUP_EPS = 0.6         # altı = aynı çizim (anime'de 2-3 kare tekrar)
MASK_MAX = 960        # maskeler bu uzun kenara küçültülerek saklanır
TRACK_IOU = 0.3
GAP_FILL = 8          # işaretli izde bu kadar karelik boşluk son maskeyle doldurulur
BATH_LINK = 10.0    # sn
SEQ_GAP = 30.0      # sn: aynı banyo/çıplaklık sekansı sayılacak en uzun boşluk
SCENE_PAD = 0.25      # sahne aksiyonları başa/sona bu kadar saniye taşar


def _small(img: np.ndarray) -> np.ndarray:
    return cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (64, 36), interpolation=cv2.INTER_AREA).astype(np.float32)


def _iou(a: np.ndarray, b: np.ndarray) -> float:
    inter = np.logical_and(a, b).sum()
    return float(inter / (np.logical_or(a, b).sum() + 1e-6))


def _log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def _progress(label: str, done: int, total: int, t0: float, extra: str = "") -> None:
    """Tek satırda güncellenen ilerleme: yüzde, hız, kalan süre."""
    el = time.time() - t0
    rate = done / el if el > 0 else 0
    left = (total - done) / rate if rate > 0 else 0
    eta = f"{int(left // 3600)}:{int(left % 3600 // 60):02d}:{int(left % 60):02d}"
    pct = 100 * done / max(total, 1)
    print(f"\r  {label} %{pct:5.1f}  {done}/{total} kare  {rate:4.1f} kare/sn  kalan {eta}  {extra}   ",
          end="", file=sys.stderr, flush=True)


# ============================================================================ analyze
def _segment_stream(cap, analyzer: Analyzer, mw: int, mh: int, depth: int = 6):
    """Kare okuma + sahne kesimi + segmentasyonu ayrı iş parçacığında yürütür: ana döngü bir karenin
    karakterlerini etiketlerken (GPU) sıradaki kareler segmentlenir. Sonuç sırası ve içeriği seri
    çalışmayla aynıdır. Yield: (img, new_shot, dup, chars, smalls)."""
    q: queue.Queue = queue.Queue(maxsize=depth)
    stop = threading.Event()

    def work():
        prev_small, have_unique = None, False
        try:
            while not stop.is_set():
                ok, img = cap.read()
                if not ok:
                    break
                small = _small(img)
                diff = 255.0 if prev_small is None else float(np.abs(small - prev_small).mean())
                prev_small = small
                new_shot = diff > SHOT_CUT
                if not new_shot and diff < DUP_EPS and have_unique:
                    q.put((None, False, True, None, None))
                    continue
                have_unique = True
                chars = analyzer.segment(img)
                smalls = [cv2.resize(c.mask.astype(np.uint8), (mw, mh), interpolation=cv2.INTER_NEAREST)
                          .astype(bool) for c in chars]
                q.put((img, new_shot, False, chars, smalls))
        except BaseException as e:   # hata ana iş parçacığında yeniden fırlatılır
            q.put(e)
            return
        q.put(None)

    th = threading.Thread(target=work, daemon=True)
    th.start()
    try:
        while True:
            item = q.get()
            if item is None:
                break
            if isinstance(item, BaseException):
                raise item
            yield item
    finally:
        stop.set()
        while th.is_alive():          # üreticiyi kuyruktan boşaltarak serbest bırak
            try:
                q.get(timeout=0.1)
            except queue.Empty:
                pass


def analyze_video(src: str | Path, work: str | Path, analyzer: Analyzer, sample_every: int = 6) -> dict:
    src, work = Path(src), Path(work)
    (work / "masks").mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(src))
    if not cap.isOpened():
        raise RuntimeError(f"Video açılamadı: {src}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    ms = min(1.0, MASK_MAX / max(w, h))
    mw, mh = int(round(w * ms)), int(round(h * ms))

    shots: list[list[int]] = []
    scene_samples: list[dict] = []
    tracks: dict[int, dict] = {}
    frames: list[dict] = []
    ccips: list[np.ndarray] = []                   # örnek["ccip"] → bu listedeki indeks (ccip.npy)
    active: list[tuple[int, np.ndarray]] = []      # (track id, küçük maske)
    last_unique, last_classified = -1, -10**9
    next_tid, t0, idx = 0, time.time(), -1
    best_h: dict[int, float] = {}                  # iz → CCIP alınmış en büyük boy

    for img, new_shot, dup, chars, smalls in _segment_stream(cap, analyzer, mw, mh):
        idx += 1
        if new_shot:
            if shots:
                shots[-1][1] = idx - 1
            shots.append([idx, idx])
            active = []
        shots[-1][1] = idx
        shot_no = len(shots) - 1

        if dup:
            frames.append({"dup": last_unique})
            continue
        last_unique = idx

        # İz eşleştirme: aynı sahnede önceki karedeki maskelerle IoU (açgözlü)
        ids, used = [], set()
        for sm in smalls:
            best, best_iou = None, TRACK_IOU
            for tid, prev in active:
                if tid in used:
                    continue
                v = _iou(sm, prev)
                if v > best_iou:
                    best, best_iou = tid, v
            if best is None:
                best = next_tid
                next_tid += 1
                tracks[best] = {"shot": shot_no, "first": idx, "last": idx, "samples": []}
            used.add(best)
            tracks[best]["last"] = idx
            ids.append(best)
        active = list(zip(ids, smalls)) + [(t, m) for t, m in active if t not in used]

        new_track = any(tracks[t]["first"] == idx for t in ids)
        if new_shot or new_track or idx - last_classified >= sample_every:
            last_classified = idx
            # CCIP yalnız iz kadrajda şimdiye dek görülenden büyükse (karar o kareyi kullanır)
            want = []
            for tid, ch in zip(ids, chars):
                rh = (ch.box[3] - ch.box[1]) / h
                want.append(bool(ch.heads) and rh > best_h.get(tid, -1.0))
                if want[-1]:
                    best_h[tid] = rh
            scene = analyzer.classify(img, chars, want)
            scene_samples.append({"frame": idx, "shot": shot_no, "rating": scene.rating, "tags": scene.tags})
            for tid, ch in zip(ids, chars):
                smp = {"frame": idx, "tags": ch.tags, "booru": ch.booru, "h": round((ch.box[3] - ch.box[1]) / h, 3)}
                if ch.ccip is not None:
                    smp["ccip"] = len(ccips)
                    ccips.append(ch.ccip.astype(np.float16))
                tracks[tid]["samples"].append(smp)

        entry = {"chars": [{"track": tid, "heads": [[round(v, 1) for v in hb] for hb in ch.heads]}
                           for tid, ch in zip(ids, chars)]}
        if chars:
            label = np.zeros((mh, mw), np.uint8)
            for k, sm in enumerate(smalls):
                label[sm] = k + 1
            cv2.imwrite(str(work / "masks" / f"{idx:06d}.png"), label)
        frames.append(entry)

        if idx % 25 == 0:
            _progress("analiz", idx, total, t0, f"sahne {len(shots)}  karakter izi {len(tracks)}")

    cap.release()
    analysis = {
        "version": 2,   # 2: tüm etiketler + ccip.npy
        "source": str(src.resolve()),
        "fps": fps, "frames_total": len(frames), "width": w, "height": h, "mask_size": [mw, mh],
        "sample_every": sample_every,
        "shots": shots, "scene_samples": scene_samples,
        "tracks": {str(k): v for k, v in tracks.items()},
        "frames": frames,
    }
    np.save(work / "ccip.npy", np.stack(ccips) if ccips else np.zeros((0, 768), np.float16))
    (work / "analysis.json").write_text(json.dumps(analysis, ensure_ascii=False))
    _progress("analiz", len(frames), len(frames), t0, f"sahne {len(shots)}  karakter izi {len(tracks)}")
    print(file=sys.stderr)
    _log(f"  Analiz bitti: {len(frames)} kare, {len(shots)} sahne, {len(tracks)} karakter izi, "
         f"{time.time() - t0:.0f} sn")
    return analysis


# ============================================================================ decide
def _dedupe(reasons) -> list[str]:
    """'etiket:skor' listesini etiket başına en yüksek skora indirger, skora göre sıralar."""
    best: dict[str, float] = {}
    for r in reasons:
        key, score = r.rsplit(":", 1)
        best[key] = max(best.get(key, 0.0), float(score))
    return [f"{k}:{v:.2f}" for k, v in sorted(best.items(), key=lambda x: -x[1])]


def decide(analysis: dict, level_name: str, ccip: np.ndarray | None = None) -> dict:
    """ccip: analiz klasöründeki ccip.npy (örnek["ccip"] indeksleri); varsa aynı karakter hatırlanır."""
    level = get_level(level_name)
    fps = analysis["fps"]

    # Sahne kararları
    frame_genders: dict[int, list] = defaultdict(list)     # örnek kare → karakter cinsiyetleri
    for tr in analysis["tracks"].values():
        for smp in tr["samples"]:
            if smp.get("h", 1.0) >= level.min_char_height and is_person(smp["tags"], level):
                frame_genders[smp["frame"]].append(gender(smp["tags"]))
    # Kafası görünmeyen 'karakter' (yakın plan el, segmentasyon hatası) rating'i taşımasın:
    # yalnız kafası bulunan karakterlerin cinsiyeti sayılır.
    for f in list(frame_genders):
        tids = {c["track"] for c in analysis["frames"][f].get("chars", []) if c["heads"]}
        frame_genders[f] = [gender(smp["tags"]) for tid in tids
                            for smp in analysis["tracks"][str(tid)]["samples"] if smp["frame"] == f
                            if smp.get("h", 1.0) >= level.min_char_height and is_person(smp["tags"], level)]
    # Kadın varlığı sahne (shot) bazında: banyo çekiminde kafasız ayak planı da, kafalı plan da
    # aynı sahnenin parçası.
    shot_genders: dict[int, list] = defaultdict(list)
    for s in analysis["scene_samples"]:
        shot_genders[s["shot"]] += frame_genders.get(s["frame"], [])
    # Sahnedeki farklı insan (iz) sayısı ve iki kişilik kırpım — yakınlaşma için (decide.pair_signal)
    shot_people: dict[int, set] = defaultdict(set)
    shot_pair: dict[int, bool] = defaultdict(bool)
    starts_ = [a for a, _ in analysis["shots"]]
    for tid, tr in analysis["tracks"].items():
        for smp in tr["samples"]:
            if not (smp.get("h", 1.0) >= level.min_char_height and is_person(smp["tags"], level)):
                continue
            n_ = bisect_right(starts_, smp["frame"]) - 1
            shot_people[n_].add(tid)
            shot_pair[n_] |= pair_signal(smp["tags"])
    shot_cats: dict[int, list] = defaultdict(list)
    bath_only: dict[int, list] = defaultdict(list)    # kadın görünmediği için düşen banyo adayları
    for s in analysis["scene_samples"]:
        shot_cats[s["shot"]] += scene_reasons(s["rating"], s["tags"], level, shot_genders[s["shot"]],
                                              len(shot_people[s["shot"]]) >= 2 or shot_pair[s["shot"]])
        bath_only[s["shot"]] += [x for x in scene_reasons({}, s["tags"], level, None) if x[0] == "banyo"]
    # Banyo sahnesi çoğu kez kafasız ayak/küvet planlarıyla bölünür: onaylı bir banyo sahnesine
    # BATH_LINK saniye yakın düşen adaylar da sahneye dahil edilir.
    confirmed = [analysis["shots"][n] for n, c in shot_cats.items() if any(k == "banyo" for k, _ in c)]
    for n, cands in bath_only.items():
        if not cands or any(k == "banyo" for k, _ in shot_cats[n]):
            continue
        a, b = analysis["shots"][n]
        if any(a - cb <= BATH_LINK * fps and ca - b <= BATH_LINK * fps for ca, cb in confirmed):
            shot_cats[n] += cands
    # Çıplaklık: karakter örneklerinden çekim bazında. Tek örnekte yüksek skor ya da normal
    # eşikte tekrar eden tahmin (gürültü tek tük çıkar, gerçek çıplaklık çekim boyunca sürer).
    starts = [a for a, _ in analysis["shots"]]
    nud: dict[int, list] = defaultdict(list)          # çekim → [(skor, sebep)] çıplak örnekler
    nsamples: dict[int, int] = defaultdict(int)       # çekim → karakter örneği sayısı
    for tid, tr in analysis["tracks"].items():
        for smp in tr["samples"]:
            shot_no = bisect_right(starts, smp["frame"]) - 1
            nsamples[shot_no] += 1
            head = any(c["heads"] for c in analysis["frames"][smp["frame"]].get("chars", [])
                       if c["track"] == int(tid))
            tags_ = MALE_NUDITY_TAGS if gender(smp["tags"]) == "male" else NUDITY_TAGS
            r = [x for x in character_reasons(smp["tags"], smp["booru"], level, smp.get("h", 1.0), head)
                 if x.split(":")[0] in tags_]
            if r:
                nud[shot_no].append((max(float(x.rsplit(":", 1)[1]) for x in r), r))
    for s in analysis["scene_samples"]:
        v = max(s["tags"].get("nude", 0), s["tags"].get("completely_nude", 0))
        if v >= SCENE_NUDITY and shot_people[s["shot"]]:
            nud[s["shot"]].append((v, [f"kare_nude:{v:.2f}"]))
            nsamples[s["shot"]] += 1
    for shot_no, hits in nud.items():
        strong = max(s for s, _ in hits) >= NUDITY_STRONG
        repeat = len(hits) >= NUDITY_REPEAT or len(hits) / nsamples[shot_no] >= NUDITY_RATIO
        if strong or repeat:
            shot_cats[shot_no] += [("ciplaklik", x) for _, r in hits for x in r]

    scenes = []
    for shot_no, cats in sorted(shot_cats.items()):
        act = scene_action(c for c, _ in cats)
        if act is None:
            continue
        a, b = analysis["shots"][shot_no]
        scenes.append({
            "shot": shot_no, "start_frame": a, "end_frame": b,
            "start": round(max(0.0, a / fps - SCENE_PAD), 3), "end": round((b + 1) / fps + SCENE_PAD, 3),
            "action": act[0], "mute": act[1],
            "categories": sorted({c for c, _ in cats}), "reasons": _dedupe(r for _, r in cats),
        })

    # Sekans birleştirme: banyo/çıplaklık atlamaları arasında SEQ_GAP'ten kısa boşluk kalırsa o da
    # atlanır. Kesme dedektörü sekansı onlarca kısa çekime böler; arada tek tük temiz görünen çekim
    # (MHA S3E02 16:10–16:37 Mineta duvarda) sekansı delik deşik bırakmasın.
    seq = sorted((s for s in scenes if s["action"] == "skip" and {"banyo", "ciplaklik"} & set(s["categories"])),
                 key=lambda s: s["start"])
    for prev, nxt in zip(seq, seq[1:]):
        if 0 < nxt["start"] - prev["end"] <= SEQ_GAP:
            scenes.append({
                "shot": None, "start_frame": prev["end_frame"] + 1, "end_frame": nxt["start_frame"] - 1,
                "start": prev["end"], "end": nxt["start"], "action": "skip", "mute": False,
                "categories": ["sekans"], "reasons": [f"sekans:{prev['start']:.0f}-{nxt['end']:.0f}sn"],
            })
    scenes.sort(key=lambda s: s["start"])

    # Karakter kararları
    flagged = {}
    for tid, tr in analysis["tracks"].items():
        raw, genders, hits, hits_other, sample_genders = [], set(), 0, 0, []
        for smp in tr["samples"]:
            head = any(c["heads"] for c in analysis["frames"][smp["frame"]].get("chars", [])
                       if c["track"] == int(tid))
            r = character_reasons(smp["tags"], smp["booru"], level, smp.get("h", 1.0), head)
            raw += r
            hits += bool(r)
            hits_other += any(not x.startswith("kadin:") for x in r)
            genders.add(gender(smp["tags"]))
            sample_genders.append(gender(smp["tags"]))
        # Uzun izde tek örneklik tetik çoğu kez gürültü (bir karede 'nude:0.3'); iz örneklerinin
        # en az dörtte biri ya da 3 örnek tetiklemeli. Kısa izlerde (1-3 örnek) tek örnek yeter.
        n = len(tr["samples"])
        female_share = sum(g == "female" for g in sample_genders) / max(n, 1)
        if level.all_women and raw and female_share < 0.5:
            # Kırpıma kız giren erkek izi (Deku + Pixie-Bob) tek tük 'kadin' alır: iz çoğunlukla kadın olmalı
            raw = [r for r in raw if not r.startswith("kadin:")]
            hits = hits_other
        if level.all_women and raw:
            # Çocuk mu: tek kare gürültülü (komşu çocuğun kafası kırpıma girer) → iz medyanı
            child = float(np.median([s["tags"].get("child", 0) for s in tr["samples"]]))
            if child >= CHILD_MIN:   # çocuksa yalnız normal orta kuralları geçerli
                raw = [r for r in raw if not r.startswith("kadin:")]
                hits = hits_other
        if raw and (hits >= 3 or hits / max(n, 1) >= 0.25):
            reasons = _dedupe(raw)
            flagged[tid] = {"reasons": reasons, "gender": "/".join(sorted(genders)),
                            "first": tr["first"], "last": tr["last"]}
    if ccip is not None and len(ccip):
        _propagate_identity(analysis, flagged, ccip)
    return {"level": level_name, "scenes": scenes, "flagged_tracks": flagged}


IDENTITY_MIN_TRACKS = 2   # karakter en az bu kadar ayrı izde sansürlendiyse diğer izleri de karartılır
# Küçük/bulanık kırpımın CCIP vektörü herkese benziyor (MHA klibi: 21-28 px kafalı uzak öğrenciler
# Jirou/Mandalay ile eşleşti, fark 0.15-0.18 — doğru eşleşmelerle aynı aralık).
IDENTITY_MIN_HEAD = 0.08  # kafa yüksekliği / kare yüksekliği (720p'de ~58 px)
IDENTITY_MIN_H = 0.3      # karakter yüksekliği / kare yüksekliği


def _propagate_identity(analysis: dict, flagged: dict, ccip: np.ndarray) -> None:
    """Aynı karakteri sahneler arası hatırla (CCIP): yakın planda vücudu görünmediği için temiz
    kalan izler, o karakter başka izlerde sansürlendiyse karartılır. Kıyafet bölüm içinde nadiren
    değişir (kullanıcı, 2026-11-13); yanlış eşleşmeye karşı en az IDENTITY_MIN_TRACKS ayrı iz şartı."""
    from imgutils.metrics import ccip_batch_differences, ccip_default_threshold
    H = analysis["height"]
    rep: dict[str, int] = {}          # iz → temsilci örneğin ccip indeksi (kadrajda en büyük göründüğü kare)
    major: dict[str, str] = {}        # iz → örneklerin çoğunluk cinsiyeti
    for tid, tr in analysis["tracks"].items():
        def head_ok(s):
            heads = [hb for c in analysis["frames"][s["frame"]].get("chars", []) if c["track"] == int(tid)
                     for hb in c["heads"]]
            return heads and max(hb[3] - hb[1] for hb in heads) / H >= IDENTITY_MIN_HEAD
        cands = [s for s in tr["samples"] if "ccip" in s and s.get("h", 0) >= IDENTITY_MIN_H and head_ok(s)]
        if cands:
            rep[tid] = max(cands, key=lambda s: s.get("h", 0))["ccip"]
            g = [gender(s["tags"]) for s in tr["samples"]]
            major[tid] = "female" if g.count("female") * 2 >= len(g) else "male"
    tids = list(rep)
    if not tids or not any(t in flagged for t in tids):
        return
    feats = [ccip[rep[t]].astype(np.float32) for t in tids]
    diff = ccip_batch_differences(feats)
    same = diff < ccip_default_threshold()
    is_flag = np.array([t in flagged for t in tids])
    for i, tid in enumerate(tids):
        if is_flag[i]:
            continue
        # Cinsiyet uyuşmalı: sarışın erkek öğrenci Pixie-Bob ile eşleşti (fark 0.177)
        matches = [tids[j] for j in np.flatnonzero(same[i] & is_flag) if major[tids[j]] == major[tid]]
        if len(matches) >= IDENTITY_MIN_TRACKS:
            tr = analysis["tracks"][tid]
            src = flagged[matches[0]]
            flagged[tid] = {"reasons": [f"ayni_karakter:{','.join(matches[:3])}"] + src["reasons"][:2],
                            "gender": src["gender"], "first": tr["first"], "last": tr["last"],
                            "propagated": True}


def to_guvenli_izle(decision: dict) -> list[dict]:
    """GuvenliIzle sansür kayıtları (orijinal videonun zaman çizelgesine göre)."""
    out = []
    for i, s in enumerate(decision["scenes"]):
        out.append({
            "id": f"ks{i:04d}", "start": s["start"], "end": s["end"], "action": s["action"],
            "mute": s["mute"] if s["action"] != "skip" else False, "region": None, "blur": 60,
            "note": f"KolaySansur ({decision['level']}): {', '.join(s['categories'])} — "
                    f"{', '.join(s['reasons'][:4])}"[:200],
        })
    return out


# ============================================================================ render
def _frame_plan(analysis: dict, flagged: dict) -> dict[int, list[tuple[int, int, list]]]:
    """kare → [(maske karesi, etiket, kafalar)] yalnızca işaretli izler için, boşluklar doldurulmuş."""
    frames = analysis["frames"]
    resolve = lambda i: frames[i]["dup"] if "dup" in frames[i] else i  # noqa: E731
    seen: dict[str, list[tuple[int, int, int, list]]] = defaultdict(list)   # tid → [(kare, maske karesi, etiket, kafalar)]
    for i in range(len(frames)):
        src = resolve(i)
        for k, ch in enumerate(frames[src]["chars"]):
            if str(ch["track"]) in flagged:
                seen[str(ch["track"])].append((i, src, k + 1, ch["heads"]))
    plan: dict[int, list] = defaultdict(list)
    for tid, occ in seen.items():
        for j, (i, src, lab, heads) in enumerate(occ):
            plan[i].append((src, lab, heads))
            nxt = occ[j + 1][0] if j + 1 < len(occ) else None
            if nxt is not None and 1 < nxt - i <= GAP_FILL:
                for g in range(i + 1, nxt):
                    plan[g].append((src, lab, heads))
    return plan


def _has_audio(src: str) -> bool:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                        "-of", "csv=p=0", src], capture_output=True, text=True)
    return bool(r.stdout.strip())


def render_video(work: str | Path, level_name: str, out: str | Path, crf: int = 18, quiet: bool = False) -> dict:
    work, out = Path(work), Path(out)
    analysis = json.loads((work / "analysis.json").read_text())
    ccip_path = work / "ccip.npy"
    decision = decide(analysis, level_name, np.load(ccip_path) if ccip_path.exists() else None)
    (work / f"decision_{level_name}.json").write_text(json.dumps(decision, ensure_ascii=False, indent=1))
    (work / f"censors_{level_name}.json").write_text(
        json.dumps(to_guvenli_izle(decision), ensure_ascii=False, indent=1))

    src, fps = analysis["source"], analysis["fps"]
    w, h = analysis["width"], analysis["height"]
    skip = np.zeros(analysis["frames_total"], bool)
    blur = np.zeros_like(skip)
    for s in decision["scenes"]:
        a = max(0, int(s["start"] * fps))
        b = min(len(skip), int(np.ceil(s["end"] * fps)))
        (skip if s["action"] == "skip" else blur)[a:b] = True
    plan = _frame_plan(analysis, decision["flagged_tracks"])

    # Ses: atlanan aralıklar kesilir, mute aralıkları kısılır
    def spans(flags):
        out_, start = [], None
        for i, f in enumerate(list(flags) + [False]):
            if f and start is None:
                start = i
            elif not f and start is not None:
                out_.append((start / fps, i / fps))
                start = None
        return out_
    skip_spans = spans(skip)
    mute_flags = np.zeros_like(skip)
    for s in decision["scenes"]:
        if s["action"] != "skip" and s["mute"]:
            mute_flags[max(0, int(s["start"] * fps)):int(np.ceil(s["end"] * fps))] = True
    mute_spans = spans(mute_flags)

    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
           "-r", f"{fps}", "-i", "-"]
    if _has_audio(src):
        cmd += ["-i", src]
        filt = []
        if mute_spans:
            expr = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in mute_spans)
            filt.append(f"volume=enable='{expr}':volume=0")
        if skip_spans:
            expr = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in skip_spans)
            filt += [f"aselect='not({expr})'", "asetpts=N/SR/TB"]
        if filt:
            cmd += ["-filter_complex", f"[1:a:0]{','.join(filt)}[a]", "-map", "0:v", "-map", "[a]"]
        else:
            cmd += ["-map", "0:v", "-map", "1:a:0"]
        cmd += ["-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    cap = cv2.VideoCapture(src)
    mask_cache: dict[int, np.ndarray] = {}
    t0, idx, written = time.time(), -1, 0
    while True:
        ok, img = cap.read()
        if not ok:
            break
        idx += 1
        if idx >= len(skip) or skip[idx]:
            continue
        if idx in plan:
            region = np.zeros((h, w), bool)
            for src_frame, lab, heads in plan[idx]:
                if src_frame not in mask_cache:
                    mask_cache.clear()
                    small = cv2.imread(str(work / "masks" / f"{src_frame:06d}.png"), cv2.IMREAD_GRAYSCALE)
                    mask_cache[src_frame] = cv2.resize(small, (w, h), interpolation=cv2.INTER_NEAREST)
                region |= body_mask(mask_cache[src_frame] == lab, heads)
            img = black_out(img, region)
        if blur[idx]:
            img = blur_frame(img)
        proc.stdin.write(img.tobytes())
        written += 1
        if idx % 50 == 0:
            _progress("video", idx, len(skip), t0)
    cap.release()
    _progress("video", len(skip), len(skip), t0)
    print(file=sys.stderr)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg hata verdi")

    summary = {
        "level": level_name, "output": str(out), "frames_in": len(skip), "frames_out": written,
        "skipped_seconds": round(float(skip.sum()) / fps, 2), "blurred_seconds": round(float(blur.sum()) / fps, 2),
        "flagged_tracks": len(decision["flagged_tracks"]), "tracks_total": len(analysis["tracks"]),
        "scenes": [(s["start"], s["end"], s["action"], s["categories"]) for s in decision["scenes"]],
    }
    if not quiet:
        _log(json.dumps(summary, ensure_ascii=False, indent=1))
    return summary


def ensure_ffmpeg() -> None:
    for tool in ("ffmpeg", "ffprobe"):
        if shutil.which(tool) is None:
            raise RuntimeError(f"{tool} bulunamadı")
