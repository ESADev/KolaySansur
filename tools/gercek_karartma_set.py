"""Karartma inceleme seti (gün 2 planı): seçilen kesitleri render et, sızıntı tara, denetim ızgarası çıkar.

  python tools/gercek_karartma_set.py render [--n 30]    # adaylar.json "secilen" → out/gercek/karartma/klip/NN.mp4
  python tools/gercek_karartma_set.py tara                # her render'da NudeNet+Freepik (gercek_tara) → sizinti
  python tools/gercek_karartma_set.py izgara              # NN.jpg: 4×4 kare ızgarası (yalnız Claude denetimi için)

Durum out/gercek/karartma/set.json'da; her adım kaldığı yerden sürer. Render tek GPU işidir: ks-gpu durdurulmuş
olmalı (çağıran systemd-run ile MemoryMax verir). Sızıntılı klip ("sizinti": true) inceleme sayfasına girmez.
Kural (memory kullaniciya-haram-gosterme, render-secimi): kısa kesitler, kullanıcıya gitmeden önce her klip
otomatik taranır ve Claude ızgarayı görür.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import kolaysansur.gercek.disref as DR  # noqa: E402

OUT = ROOT / "out/gercek/karartma"
KLIP = OUT / "klip"
SET = OUT / "set.json"
SEVIYE = "kadin"
SIZINTI = 0.35       # render içinde saniyelik çıplaklık sinyali (NudeNet açık / Freepik orta+yüksek) eşiği


def yukle() -> list[dict]:
    if SET.exists():
        return json.loads(SET.read_text())
    sec = json.loads((OUT / "adaylar.json").read_text())["secilen"]
    return [dict(a, no=i + 1) for i, a in enumerate(sec)]


def kaydet(s):
    SET.write_text(json.dumps(s, ensure_ascii=False, indent=1))


def render(s, n):
    KLIP.mkdir(parents=True, exist_ok=True)
    korpus = Path.home() / "Videos/gercek/korpus"
    for a in s[:n]:
        o = KLIP / f"{a['no']:02d}.mp4"
        if a.get("render") and o.exists():
            continue
        w = korpus / a["film"] / a["klip"]
        fps = json.loads((w / "analysis.json").read_text())["fps"]
        f0, f1 = int(a["t0"] * fps), int(a["t1"] * fps) - 1
        print(f"#{a['no']} {a['film']} {a['t0']:.0f}-{a['t1']:.0f} sn", flush=True)
        r = subprocess.run([sys.executable, "-m", "kolaysansur", "render", str(w), "-l", SEVIYE, "-o", str(o),
                            "--only", f"{f0}-{f1}"], cwd=ROOT, capture_output=True, text=True)
        a["render"] = r.returncode == 0 and o.exists()
        if a["render"]:     # faststart (sayfada akış; 2 Ara: #9 mdat önde çıktı)
            t_ = o.with_suffix(".fs.mp4")
            if subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(o), "-c", "copy", "-movflags", "+faststart",
                               str(t_)]).returncode == 0:
                t_.replace(o)
        if not a["render"]:
            a["hata"] = r.stderr[-500:]
        kaydet(s)


def tara(s):
    for a in s:
        o = KLIP / f"{a['no']:02d}.mp4"
        if not a.get("render") or "sizinti" in a:
            continue
        w = OUT / "tara" / f"{a['no']:02d}"
        w.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, "tools/gercek_tara.py", str(w), "--src", str(o)], cwd=ROOT,
                       capture_output=True)
        v = DR.sinyal(w / "tara.npz")
        a["sizinti_maks"] = round(float(v.max()), 3)
        a["sizinti_sn"] = [int(t) for t in np.nonzero(v >= SIZINTI)[0]]
        a["sizinti"] = bool(a["sizinti_sn"])
        print(f"#{a['no']} sızıntı maks {a['sizinti_maks']} {a['sizinti_sn'][:10]}", flush=True)
        kaydet(s)
        shutil.rmtree(w / "masks", ignore_errors=True)


def izgara(s):
    for a in s:
        o = KLIP / f"{a['no']:02d}.mp4"
        j = OUT / "izgara" / f"{a['no']:02d}.jpg"
        if not a.get("render") or j.exists():
            continue
        j.parent.mkdir(parents=True, exist_ok=True)
        sn = max(a["t1"] - a["t0"], 1)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(o), "-vf",
                        f"fps={16 / sn:.4f},scale=320:-2,tile=4x4", "-frames:v", "1", str(j)])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("komut", choices=["render", "tara", "izgara"])
    ap.add_argument("--n", type=int, default=99)
    x = ap.parse_args()
    s = yukle()
    {"render": lambda: render(s, x.n), "tara": lambda: tara(s), "izgara": lambda: izgara(s)}[x.komut]()
