"""Odak render: önemli test sahnelerini tam bölüm analizlerinden render edip tek videoda birleştirir.

Sahneler tools/odak_sahneler.json'da. Kaynak klipler birleştirilip yeniden analiz edilmez: kimlik
yayması gibi kararlar bölümün diğer sahnelerine dayandığı için kararlar tam analizden çıkar.
  python tools/odak.py -l orta -o out/odak_orta.mp4
"""
import argparse, json, subprocess, sys, tempfile
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kolaysansur.video import render_video  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("-l", "--level", default="orta")
p.add_argument("-o", "--out", required=True)
p.add_argument("--tmp", help="Ara klasör; içindeki hazır parçalar yeniden kullanılır")
p.add_argument("--list", default=str(Path(__file__).with_name("odak_sahneler.json")))
p.add_argument("--pad", type=float, default=0.0, help="Sahne başına/sonuna eklenecek bağlam (sn)")
args = p.parse_args()

scenes = json.loads(Path(args.list).read_text())
by_work = defaultdict(list)
for n, s in enumerate(scenes):
    a = json.loads((Path(s["work"]) / "analysis.json").read_text())
    if s.get("all"):
        rng = (0, a["frames_total"] - 1)
    elif "range" in s:
        rng = tuple(s["range"])
    else:
        sh = [x for f in s["frames"] for x in a["shots"] if x[0] <= f <= x[1]]
        rng = (min(x[0] for x in sh), max(x[1] for x in sh))
    pad = int(args.pad * a["fps"])
    rng = (max(0, rng[0] - pad), min(a["frames_total"] - 1, rng[1] + pad))
    by_work[s["work"]].append((n, rng))

# Sahne numarası kutusu her sahnede farklı renk (döngü): kullanıcı geri bildirimi numarayla verir
PALETTE = ["red", "blue", "green", "orange", "purple", "deeppink", "teal", "saddlebrown", "navy", "darkgoldenrod"]
tmp = Path(args.tmp) if args.tmp else Path(tempfile.mkdtemp(prefix="odak_"))
tmp.mkdir(parents=True, exist_ok=True)
parts = {}
for work, items in by_work.items():
    # Bölüm başına tek render: video bir kez okunur, yayma yalnız seçili sahnelerde çalışır
    for n, rng in items:
        out = tmp / f"{n:02d}.mp4"
        if not out.exists():
            summ = render_video(work, args.level, tmp / f"{n:02d}.part.mp4", only=[rng], quiet=True)
            if summ["frames_out"] == 0:
                # Sahnenin tamamı atlandı: numarası kaybolmasın diye 2 sn'lik kart
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=1280x720:d=2:r=24000/1001",
                                "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "2", "-vf",
                                "drawtext=text='SAHNE TAMAMEN ATLANDI':x=(w-tw)/2:y=(h-th)/2:fontsize=48:fontcolor=white",
                                "-c:v", "libx264", "-c:a", "aac", str(tmp / f"{n:02d}.part.mp4")], check=True)
            (tmp / f"{n:02d}.part.mp4").rename(out)
        parts[n] = out

lst = tmp / "list.txt"
segs = []
for n in sorted(parts):
    lab = scenes[n]["label"].replace(":", "\\:").replace("'", "")
    col = PALETTE[n % len(PALETTE)]
    seg = tmp / f"s{n:02d}.mp4"
    segs.append(seg)
    if seg.exists() and seg.stat().st_mtime >= parts[n].stat().st_mtime:
        continue
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(parts[n]), "-vf",
                    f"scale=1280:720,fps=24000/1001,"
                    f"drawtext=text='{n + 1}':x=12:y=10:fontsize=54:fontcolor=white:borderw=3:bordercolor=black:box=1:boxcolor={col}@0.9:boxborderw=12,"
                    f"drawtext=text='{lab}':x=12:y=92:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=6",
                    "-c:v", "libx264", "-crf", "20", "-c:a", "aac", "-ar", "48000", "-ac", "2", str(seg)], check=True)
lst.write_text("".join(f"file '{s.resolve()}'\n" for s in segs))
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", args.out], check=True)
print(args.out)
