"""Uzaktaki büyük bir zip'ten (HF) yalnız rastgele seçilen birkaç dosyayı HTTP Range ile indirir.

Zip'in tamamı inmez: önce sondaki merkez dizin okunur, sonra seçilen dosyaların baytları.
  python tools/fetch_zip_sample.py URL out/arsiv/anime_2026-11/data/eval/frames/gotoubun -n 150 --seed 1
"""
import argparse
import io
import random
import sys
import urllib.request
import zipfile
from pathlib import Path


class HTTPFile(io.RawIOBase):
    def __init__(self, url: str):
        self.url, self.pos = url, 0
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "kolaysansur-eval"})
        with urllib.request.urlopen(req, timeout=60) as r:
            self.size = int(r.headers["Content-Length"])
            self.url = r.url          # HF → CDN yönlendirmesi

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = {0: off, 1: self.pos + off, 2: self.size + off}[whence]
        return self.pos

    def read(self, n=-1):
        if n < 0:
            n = self.size - self.pos
        if n == 0 or self.pos >= self.size:
            return b""
        end = min(self.size, self.pos + n) - 1
        req = urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{end}",
                                                        "User-Agent": "kolaysansur-eval"})
        with urllib.request.urlopen(req, timeout=120) as r:
            data = r.read()
        self.pos += len(data)
        return data

    def readinto(self, b):
        data = self.read(len(b))
        b[:len(data)] = data
        return len(data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("out")
    ap.add_argument("-n", type=int, default=100)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    f = io.BufferedReader(HTTPFile(a.url), buffer_size=1 << 20)
    z = zipfile.ZipFile(f)
    names = [i for i in z.infolist() if i.filename.lower().endswith((".jpg", ".png", ".webp")) and i.file_size < 3e6]
    print(f"zip içinde {len(names)} görsel", file=sys.stderr)
    random.Random(a.seed).shuffle(names)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for k, info in enumerate(sorted(names[: a.n], key=lambda i: i.header_offset), 1):
        dst = out / Path(info.filename).name
        if not dst.exists():
            dst.write_bytes(z.read(info))
        if k % 25 == 0:
            print(f"  {k}/{a.n}", file=sys.stderr)


if __name__ == "__main__":
    main()
