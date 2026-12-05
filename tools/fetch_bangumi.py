"""BangumiBase (HF) karakter önizlemelerini değerlendirme seti olarak indirir.

Her seride en çok görünen K karakterin 5 önizlemesi (gerçek bölüm karelerinden kırpılmış).
  python tools/fetch_bangumi.py out/arsiv/anime_2026-11/data/eval/bangumi fairytail edenszero ... --top 8
"""
import argparse
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = "https://huggingface.co/datasets/BangumiBase/{s}/resolve/main/{p}"


def get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "kolaysansur-eval"}), timeout=60) as r:
        return r.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("series", nargs="+")
    ap.add_argument("--top", type=int, default=8)
    a = ap.parse_args()
    jobs = []
    for s in a.series:
        readme = get(BASE.format(s=s, p="README.md")).decode()
        rows = re.findall(r"^\|\s*(\d+)\s*\|\s*(\d+)\s*\|", readme, re.M)
        chars = [c for c, _ in sorted(rows, key=lambda r: -int(r[1]))[: a.top]]
        for c in chars:
            for k in range(1, 6):
                dst = Path(a.out) / s / f"c{int(c):03d}_{k}.png"
                if not dst.exists():
                    jobs.append((BASE.format(s=s, p=f"{c}/preview_{k}.png"), dst))
    print(f"{len(jobs)} görsel indirilecek", file=sys.stderr)

    def dl(job):
        url, dst = job
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(get(url))
            return True
        except Exception as e:
            print(f"  hata {url}: {e}", file=sys.stderr)
            return False

    with ThreadPoolExecutor(8) as ex:
        ok = sum(ex.map(dl, jobs))
    print(f"{ok}/{len(jobs)} indirildi", file=sys.stderr)


if __name__ == "__main__":
    main()
