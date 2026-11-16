"""Ayrı altyazı (softsub) taşıma: kaynaktaki altyazı akışları ve yanındaki .ass/.srt dosyası çıktıya
ayrı katman olarak eklenir. Video karartılır, altyazıya dokunulmaz; atlanan sahneler kesildiği için
satır zamanları kaydırılır, tamamen atlanan aralıktaki satırlar düşer.
"""
from __future__ import annotations

import bisect
import json
import re
import subprocess
import tempfile
from pathlib import Path

SIDE_EXT = (".ass", ".ssa", ".srt")


def sources(src: str) -> list[tuple[str, str]]:
    """[(dosya ya da 'akış:i', dil)] — kaynaktaki metin altyazı akışları + yanındaki dosyalar."""
    out = []
    try:
        probe = json.loads(subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "s", "-show_entries",
             "stream=index,codec_name:stream_tags=language", "-of", "json", src],
            capture_output=True, text=True, check=True).stdout)
        for n, st in enumerate(probe.get("streams", [])):
            if st.get("codec_name") in ("ass", "ssa", "subrip", "srt", "mov_text", "webvtt"):
                out.append((f"akış:{n}", st.get("tags", {}).get("language", "und")))
    except (subprocess.CalledProcessError, json.JSONDecodeError):
        pass
    p = Path(src)
    for ext in SIDE_EXT:
        for f in sorted(p.parent.glob(p.stem + "*" + ext)):
            lang = f.stem[len(p.stem):].strip(".") or "und"
            out.append((str(f), lang))
    return out


class _Map:
    """Kaynak zamanı → çıktı zamanı (atlanan aralıklar çıkarılmış)."""

    def __init__(self, skips: list[tuple[float, float]]):
        self.s = sorted(skips)
        self.starts = [a for a, _ in self.s]
        self.cum = [0.0]
        for a, b in self.s:
            self.cum.append(self.cum[-1] + (b - a))

    def __call__(self, t: float) -> float:
        i = bisect.bisect_right(self.starts, t) - 1
        if i < 0:
            return t
        a, b = self.s[i]
        if t < b:            # atlanan aralığın içinde: aralığın başına yapışır
            return a - self.cum[i]
        return t - self.cum[i + 1]


def _ass_t(s: str) -> float:
    h, m, rest = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(rest)


def _ass_fmt(t: float) -> str:
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def _srt_t(s: str) -> float:
    h, m, rest = s.strip().replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(rest)


def _srt_fmt(t: float) -> str:
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def retime_ass(text: str, skips: list[tuple[float, float]]) -> str:
    mp, out = _Map(skips), []
    for line in text.splitlines():
        if line.startswith("Dialogue:"):
            head, rest = line.split(":", 1)
            parts = rest.split(",", 9)
            a, b = mp(_ass_t(parts[1])), mp(_ass_t(parts[2]))
            if b - a < 0.05:
                continue     # tamamı atlanan sahnede
            parts[1], parts[2] = _ass_fmt(a), _ass_fmt(b)
            line = head + ":" + ",".join(parts)
        out.append(line)
    return "\n".join(out) + "\n"


def retime_srt(text: str, skips: list[tuple[float, float]]) -> str:
    mp, out, n = _Map(skips), [], 0
    for block in re.split(r"\n\s*\n", text.replace("\r", "").strip()):
        lines = block.split("\n")
        k = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if k is None:
            continue
        a_s, b_s = lines[k].split("-->")
        a, b = mp(_srt_t(a_s)), mp(_srt_t(b_s.split()[0]))
        if b - a < 0.05:
            continue
        n += 1
        out.append(f"{n}\n{_srt_fmt(a)} --> {_srt_fmt(b)}\n" + "\n".join(lines[k + 1:]))
    return "\n\n".join(out) + "\n"


def mux(src: str, video: Path, skips: list[tuple[float, float]]) -> int:
    """Altyazıları zamanlarını kaydırıp video'ya ekler (yerinde). Eklenen katman sayısını döndürür."""
    subs = sources(src)
    if not subs:
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="softsub_"))
    files = []
    for n, (s, lang) in enumerate(subs):
        if s.startswith("akış:"):
            i = int(s.split(":")[1])
            raw = tmp / f"{n}.ass"
            r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-map", f"0:s:{i}", str(raw)])
            if r.returncode != 0:
                continue
        else:
            raw = Path(s)
        text = raw.read_text(encoding="utf-8-sig", errors="replace")
        is_srt = raw.suffix.lower() == ".srt"
        fixed = tmp / f"{n}_kaydirilmis{'.srt' if is_srt else '.ass'}"
        fixed.write_text(retime_srt(text, skips) if is_srt else retime_ass(text, skips), encoding="utf-8")
        files.append((fixed, lang))
    if not files:
        return 0
    out = video.with_name(video.stem + ".altyazili" + video.suffix)
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(video)]
    for f, _ in files:
        cmd += ["-i", str(f)]
    cmd += ["-map", "0:v", "-map", "0:a?"]
    for n in range(len(files)):
        cmd += ["-map", f"{n + 1}:0"]
    # mp4 yalnız mov_text taşır (ASS biçimlendirmesi düşer); mkv'de ASS olduğu gibi kalır
    cmd += ["-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text" if video.suffix.lower() == ".mp4" else "copy"]
    for n, (_, lang) in enumerate(files):
        cmd += [f"-metadata:s:s:{n}", f"language={lang}"]
    subprocess.run(cmd + [str(out)], check=True)
    out.replace(video)
    return len(files)
