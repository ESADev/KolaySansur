"""Çıktı anlık görüntüsü: büyük dosyalar (video, maskeler) git dışında kalır; kararlar, özet ve
manifest (yol, boyut, sha256, üreten commit) out/arsiv/anime_2026-11/runs/<ad>/ altına yazılır ve git'e girer.

    python tools/snapshot_outputs.py <ad> <analiz klasörü> [video ...] [--not "açıklama"]
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    args = [a for i, a in enumerate(sys.argv) if a != "--not" and (i == 0 or sys.argv[i - 1] != "--not")]
    name, work, videos = args[1], Path(args[2]), [Path(v) for v in args[3:]]
    dst = ROOT / "out/arsiv/anime_2026-11/runs" / name
    dst.mkdir(parents=True, exist_ok=True)
    for f in sorted(work.glob("decision_*.json")) + sorted(work.glob("censors_*.json")):
        shutil.copy2(f, dst / f.name)
    for log in sorted(work.parent.glob(work.name + "*.log")):
        shutil.copy2(log, dst / log.name)
    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
                            capture_output=True, text=True).stdout.strip()
    analysis = json.loads((work / "analysis.json").read_text())
    manifest = {
        "not": sys.argv[sys.argv.index("--not") + 1] if "--not" in sys.argv else "",
        "olusturma": datetime.now().isoformat(timespec="seconds"),
        "kod_commit": commit,
        "kaynak": analysis["source"],
        "analiz": {"yol": str(work), "sha256": sha256(work / "analysis.json"),
                   "kare": analysis["frames_total"], "sahne": len(analysis["shots"]),
                   "iz": len(analysis["tracks"]), "surum": analysis.get("version")},
        "videolar": [{"yol": str(v), "boyut": v.stat().st_size, "sha256": sha256(v)} for v in videos],
    }
    (dst / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
    print(dst)


if __name__ == "__main__":
    main()
