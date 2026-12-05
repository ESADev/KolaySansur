"""Değerlendirme: görselleri analiz eder (önbellekli), her seviye için karar verir, gözden geçirme
için kontak sayfaları üretir. Kural değişince modeller yeniden çalışmaz.

  python tools/eval.py out/arsiv/anime_2026-11/data/eval/bangumi out/arsiv/anime_2026-11/data/samples out/arsiv/anime_2026-11/data/cases -o out/arsiv/anime_2026-11/eval
  python tools/eval.py ... --levels hafif --only temiz        # sadece kaçırma adayları
  python tools/eval.py ... --labels out/arsiv/anime_2026-11/data/eval/labels.json     # elle etiketlerle doğruluk
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kolaysansur  # noqa: E402,F401
from kolaysansur.decide import character_reasons, gender, is_person, pair_signal, scene_action, scene_reasons  # noqa: E402
from kolaysansur.rules import LEVELS, MALE_NUDITY_TAGS, NUDITY_STRONG, NUDITY_TAGS, get_level  # noqa: E402

EXT = {".png", ".jpg", ".jpeg", ".webp"}
CACHE = Path("out/arsiv/anime_2026-11/data/eval/cache")


def key(p: Path) -> str:
    return hashlib.sha1(p.read_bytes()).hexdigest()[:16]


def analyze_all(paths: list[Path]) -> dict[str, dict]:
    CACHE.mkdir(parents=True, exist_ok=True)
    todo = [p for p in paths if not (CACHE / f"{key(p)}.json").exists()]
    if todo:
        from kolaysansur.analyze import Analyzer
        a = Analyzer()
        for i, p in enumerate(todo, 1):
            img = cv2.imread(str(p))
            scene, chars = a(img)
            k = key(p)
            np.savez_compressed(CACHE / f"{k}.npz", masks=np.packbits(np.stack([c.mask for c in chars]) if chars
                                                                      else np.zeros((0, 1, 1), bool), axis=-1))
            (CACHE / f"{k}.json").write_text(json.dumps({
                "shape": img.shape[:2], "rating": scene.rating, "scene_tags": scene.tags,
                "chars": [{"box": c.box, "heads": c.heads, "tags": c.tags, "booru": c.booru} for c in chars],
            }))
            if i % 25 == 0:
                print(f"  analiz {i}/{len(todo)}", file=sys.stderr)
    return {str(p): json.loads((CACHE / f"{key(p)}.json").read_text()) for p in paths}


def decide_image(r: dict, level) -> tuple[bool, list[str]]:
    reasons, nud = [], []
    for i, ch in enumerate(r["chars"]):
        cr = character_reasons(ch["tags"], ch["booru"], level, (ch["box"][3] - ch["box"][1]) / r["shape"][0],
                               bool(ch["heads"]))
        if cr:
            g = "E" if gender(ch["tags"]) == "male" else "K"
            reasons.append(f"k{i}{g}: " + ", ".join(cr[:3]))
        ntags = MALE_NUDITY_TAGS if gender(ch["tags"]) == "male" else NUDITY_TAGS
        nud += [x for x in cr if x.split(":")[0] in ntags and float(x.rsplit(":", 1)[1]) >= NUDITY_STRONG]
    sr = scene_reasons(r["rating"], r["scene_tags"], level, [gender(c["tags"]) for c in r["chars"] if c["heads"]],
                       sum(is_person(c["tags"], level) for c in r["chars"]) >= 2
                       or any(pair_signal(c["tags"]) for c in r["chars"]))
    sr += [("ciplaklik", x) for x in nud]   # tek görselde tekrar yok: yalnız güçlü tahmin
    act = scene_action(c for c, _ in sr)
    if act:
        reasons.append(f"SAHNE {act[0]}: " + ", ".join(x for _, x in sr[:3]))
    return bool(reasons), reasons


def tile(path: str, text: list[str], w=230, h=300) -> np.ndarray:
    img = cv2.imread(path)
    s = min(w / img.shape[1], (h - 46) / img.shape[0])
    img = cv2.resize(img, (int(img.shape[1] * s), int(img.shape[0] * s)))
    t = np.full((h, w, 3), 30, np.uint8)
    t[:img.shape[0], :img.shape[1]] = img
    name = "/".join(Path(path).parts[-2:])[-34:]
    lines = [name] + (text or ["temiz"])
    for j, line in enumerate(lines[:3]):
        cv2.putText(t, line[:40], (3, h - 34 + j * 14), cv2.FONT_HERSHEY_SIMPLEX, 0.36,
                    (120, 220, 255) if j == 0 else (255, 255, 255), 1, cv2.LINE_AA)
    return t


def sheets(items: list[tuple[str, list[str]]], prefix: Path, cols=8, rows=4) -> list[Path]:
    out = []
    per = cols * rows
    for n in range(0, len(items), per):
        tiles = [tile(p, t) for p, t in items[n:n + per]]
        while len(tiles) < per:
            tiles.append(np.full_like(tiles[0], 30))
        grid = np.vstack([np.hstack(tiles[r * cols:(r + 1) * cols]) for r in range(rows)])
        f = prefix.parent / f"{prefix.name}_{n // per + 1:02d}.jpg"
        cv2.imwrite(str(f), grid, [cv2.IMWRITE_JPEG_QUALITY, 85])
        out.append(f)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("-o", "--out", default="out/arsiv/anime_2026-11/eval")
    ap.add_argument("--levels", nargs="+", default=list(LEVELS))
    ap.add_argument("--only", choices=["temiz", "sansur"])
    ap.add_argument("--labels", help="{yol: en düşük sansür seviyesi | 'yok'} elle etiketler")
    ap.add_argument("--no-sheets", action="store_true")
    a = ap.parse_args()

    paths = sorted(p for d in a.dirs for p in Path(d).rglob("*") if p.suffix.lower() in EXT)
    res = analyze_all(paths)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("*.jpg"):
        f.unlink()
    labels = json.loads(Path(a.labels).read_text()) if a.labels else {}
    summary = {}
    for lv in a.levels:
        L = get_level(lv)
        dec = {p: decide_image(r, L) for p, r in res.items()}
        cen = [(p, t) for p, (c, t) in dec.items() if c]
        cln = [(p, t) for p, (c, t) in dec.items() if not c]
        summary[lv] = {"toplam": len(dec), "sansur": len(cen), "temiz": len(cln)}
        if labels:   # etiket: o görselin sansürlenmesi gereken en düşük seviye, ya da "yok"
            miss, fp = [], []
            for p, (c, t) in dec.items():
                lab = labels.get(Path(p).as_posix())
                if lab is None:
                    continue
                should = lab != "yok" and LEVELS.index(lab) <= LEVELS.index(lv)
                if should and not c:
                    miss.append((p, ["KAÇTI (" + lab + ")"]))
                elif c and not should:
                    fp.append((p, ["FAZLA"] + t))
            summary[lv].update(kacan=len(miss), fazla=len(fp))
            if not a.no_sheets:
                sheets(miss, out / f"{lv}_KACAN")
                sheets(fp, out / f"{lv}_FAZLA")
        if not a.no_sheets:
            if a.only != "sansur":
                sheets(cln, out / f"{lv}_temiz")
            if a.only != "temiz":
                sheets(cen, out / f"{lv}_sansur")
        (out / f"{lv}.json").write_text(json.dumps({p: t for p, (c, t) in dec.items()}, ensure_ascii=False, indent=0))
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
