"""Ayrı altyazı (softsub) taşıma: kaynaktaki altyazı akışları ve yanındaki .ass/.srt dosyası çıktıya
ayrı katman olarak eklenir. Video karartılır, altyazıya dokunulmaz; atlanan sahneler kesildiği için
satır zamanları kaydırılır, tamamen atlanan aralıktaki satırlar düşer.
"""
from __future__ import annotations

import bisect
import json
import re
import subprocess
import shutil
import tempfile
from pathlib import Path

SIDE_EXT = (".ass", ".ssa", ".srt")
IMAGE_CODECS = ("hdmv_pgs_subtitle", "dvd_subtitle", "dvb_subtitle")   # resim altyazı (BD/DVD)


def sources(src: str) -> list[tuple[str, str]]:
    """[(dosya ya da 'akış:i', dil)] — kaynaktaki metin altyazı akışları + yanındaki dosyalar."""
    out = []
    try:
        probe = json.loads(subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "s", "-show_entries",
             "stream=index,codec_name:stream_tags=language", "-of", "json", src],
            capture_output=True, text=True, check=True).stdout)
        for n, st in enumerate(probe.get("streams", [])):
            lang = st.get("tags", {}).get("language", "und")
            if st.get("codec_name") in ("ass", "ssa", "subrip", "srt", "mov_text", "webvtt"):
                out.append((f"akış:{n}", lang))
            elif st.get("codec_name") in IMAGE_CODECS:
                out.append((f"resim:{n}", lang))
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


def sustur(text: str, spans: list[tuple[float, float]], is_srt: bool) -> str:
    """spans ile örtüşen satırları siler (anlatım kartı sırasında atlanan sahnenin altyazısı görünmesin)."""
    if not spans:
        return text
    ort = lambda a, b: any(a < y and b > x for x, y in spans)
    if not is_srt:
        out = []
        for line in text.splitlines():
            if line.startswith("Dialogue:"):
                p_ = line.split(":", 1)[1].split(",", 9)
                if ort(_ass_t(p_[1]), _ass_t(p_[2])):
                    continue
            out.append(line)
        return "\n".join(out) + "\n"
    out = []
    for block in re.split(r"\n\s*\n", text.replace("\r", "").strip()):
        lines = block.split("\n")
        k = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if k is not None:
            a_s, b_s = lines[k].split("-->")
            if ort(_srt_t(a_s), _srt_t(b_s.split()[0])):
                continue
        out.append(block)
    return "\n\n".join(out) + "\n"


def mux(src: str, video: Path, skips: list[tuple[float, float]], susturulan: list | None = None) -> int:
    """Altyazıları zamanlarını kaydırıp video'ya ekler (yerinde). Eklenen katman sayısını döndürür.
    susturulan: kaynak zamanında satırları silinecek aralıklar (anlatım kartı)."""
    subs = sources(src)
    if not subs:
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="softsub_"))
    try:
        return _mux(src, video, skips, subs, tmp, susturulan or [])
    finally:
        # Geçici klasör her çağrıda 100+ MB (resim altyazı); silinmeyince odak render /tmp'yi dolduruyordu
        shutil.rmtree(tmp, ignore_errors=True)


def _mux(src: str, video: Path, skips: list[tuple[float, float]], subs: list, tmp: Path, sus: list = ()) -> int:
    files = []
    mkv = video.suffix.lower() == ".mkv"
    for n, (s, lang) in enumerate(subs):
        if s.startswith("resim:"):
            # Resim altyazı metin gibi kaydırılamaz: korunan her aralık kesilip uç uca eklenir.
            # mp4 resim altyazı taşıyamaz, o durumda atlanır.
            if not mkv:
                continue
            f = _cut_image_sub(src, int(s.split(":")[1]), skips, tmp / f"{n}_resim.mkv")
            if f is not None:
                files.append((f, lang))
            continue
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
        text = sustur(text, list(sus), is_srt)
        from . import kelime
        if kelime.ACIK:      # küfür/cinsel kelime → #$@! (kolaysansur/kelime.py)
            text = kelime.suz_srt(text) if is_srt else kelime.suz_ass(text)
        fixed = tmp / f"{n}_kaydirilmis{'.srt' if is_srt else '.ass'}"
        body = retime_srt(text, skips) if is_srt else retime_ass(text, skips)
        # Korunan aralıkta hiç satır kalmadıysa katman eklenmez: boş dosya ffmpeg'de akış olarak açılmıyor,
        # birleştirme hata veriyordu (odak render, 1 sn'lik sahne)
        if ("-->" not in body) if is_srt else ("\nDialogue:" not in "\n" + body):
            continue
        fixed.write_text(body, encoding="utf-8")
        files.append((fixed, lang))
    if not files:
        return 0
    out = video.with_name(video.stem + ".altyazili" + video.suffix)
    # -copyts: ffmpeg eklenen altyazıyı ilk satırı 0 sn olacak şekilde kaydırıyordu (.sup 72.8 sn → 0)
    cmd = ["ffmpeg", "-y", "-v", "error", "-copyts", "-i", str(video)]
    for f, _ in files:
        cmd += ["-i", str(f)]
    cmd += ["-map", "0:v", "-map", "0:a?"]
    for n in range(len(files)):
        cmd += ["-map", f"{n + 1}:0"]
    # mp4 yalnız mov_text taşır (ASS biçimlendirmesi düşer); mkv'de ASS olduğu gibi kalır
    cmd += ["-c:v", "copy", "-c:a", "copy", "-c:s", "copy" if mkv else "mov_text"]
    if not mkv:
        cmd += ["-movflags", "+faststart"]   # yeniden paketleme render'ın faststart'ını bozmasın (telefonda akış)
    for n, (_, lang) in enumerate(files):
        cmd += [f"-metadata:s:s:{n}", f"language={lang}"]
    subprocess.run(cmd + [str(out)], check=True)
    out.replace(video)
    return len(files)


def _cut_image_sub(src: str, i: int, skips: list[tuple[float, float]], out: Path) -> Path | None:
    """Resim altyazı (PGS) akışını .sup olarak çıkarıp her parçanın zaman damgasını kaydırır.
    Kesip birleştirme (concat) zamanlamayı bozuyordu (MHA S1E1: 225 sn kayma); .sup başlığındaki
    pts/dts doğrudan yeniden yazılır. Atlanan aralığa düşen parça aralığın başına yapışır."""
    raw = out.with_suffix(".ham.sup")
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-map", f"0:s:{i}", "-c", "copy", str(raw)])
    if r.returncode != 0 or not raw.exists():
        return None
    data, mp = bytearray(raw.read_bytes()), _Map(skips)
    k = 0
    while k + 13 <= len(data):
        if data[k:k + 2] != b"PG":
            return None   # .sup değil
        pts = int.from_bytes(data[k + 2:k + 6], "big")
        dts = int.from_bytes(data[k + 6:k + 10], "big")
        size = int.from_bytes(data[k + 11:k + 13], "big")
        new = max(0, int(round(mp(pts / 90000) * 90000)))
        data[k + 2:k + 6] = new.to_bytes(4, "big")
        if dts:
            data[k + 6:k + 10] = max(0, new - (pts - dts)).to_bytes(4, "big")
        k += 13 + size
    out = out.with_suffix(".sup")
    out.write_bytes(bytes(data))
    return out
