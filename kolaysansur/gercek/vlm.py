"""Çekim başına VLM evet/hayır puanı: Qwen3-VL-2B-Instruct (Apache-2.0) GGUF Q8, llama.cpp llama-server.

Neden (2026-11-27, research/gercek/yontem-arastirmasi-2026-11-27.md): NudeNet/Freepik/JoyTag giyinik öpüşmeyi ve
giyinik ilişkiyi görmüyor. Qwen3-VL "opus" sorusu tam bölümlerde: Boys sokak öpüşmesi 0.89 (679 temiz çekimde maks
0.22), GoT kule (giyinik ilişki) 0.92, Tyrion öpüşme 0.60. Cevap üretilen metinden değil Yes/No token
olasılığından okunur: model reddetse bile puan çıkar.

Çıktı WORK/vlm.json: {çekim no: {"t": orta kare sn, "opus": P(Yes), "ic": P(Yes)}}. video.decide bunu okur
(VLM_OPUS, VLM_IC).
"""
from __future__ import annotations

import base64
import json
import math
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

KOK = Path(__file__).resolve().parents[2] / "models" / "gercek" / "vlm"
MODEL = KOK / "Qwen3VL-2B-Instruct-Q8_0.gguf"
MMPROJ = KOK / "mmproj-Qwen3VL-2B-Instruct-Q8_0.gguf"
SURUM = "llama-b12810"
SORU = {
    "opus": "Are two people kissing each other on the lips in this image? Answer Yes or No.",
    "ic": ("Is any person in this image wearing only underwear, lingerie or a swimsuit, or dancing in a sexually "
           "provocative way? Answer Yes or No."),
    # 2026-11-28: örtülü/giyinik ilişki ve yatak bağlamı (SINIR: yatak bağlamı atlanır). tools/gercek_vlm_soru.py
    "yatak": ("Are two people in bed together, or is a couple being physically intimate or having sex (even if "
              "covered by sheets or clothed)? Answer Yes or No."),
}
MIN_KARE = 8          # bundan kısa çekim puanlanmaz
GENISLIK = 448
UZUN_SN = 4.0         # bundan uzun çekimde 3 kare


def _bos_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _sunucu(gpu: bool, log) -> tuple[subprocess.Popen, str]:
    d = KOK / ("vulkan" if gpu else "llama") / SURUM
    port = _bos_port()
    cmd = [str(d / "llama-server"), "-m", str(MODEL), "--mmproj", str(MMPROJ), "--host", "127.0.0.1",
           "--port", str(port), "-c", "4096", "-np", "1",
           # İstem önbelleği varsayılan 8 GB RAM: her yeni kare eklenir, sunucu 7 GB'a şişti ve makineyi kilitledi
           # (2026-11-27). Her kare farklı, önbellek işe yaramıyor.
           "--cache-ram", "0"]
    cmd += ["-ngl", "99"] if gpu else ["-ngl", "0", "--no-mmproj-offload", "-t", "8"]
    env = {**os.environ, "LD_LIBRARY_PATH": str(d)}
    pr = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
    url = f"http://127.0.0.1:{port}"
    for _ in range(240):
        if pr.poll() is not None:
            raise RuntimeError(f"llama-server çıktı (kod {pr.returncode})")
        try:
            if json.load(urllib.request.urlopen(url + "/health", timeout=2)).get("status") == "ok":
                return pr, url
        except Exception:
            pass
        time.sleep(1)
    pr.terminate()
    raise RuntimeError("llama-server açılmadı")


def _kare(src: str, t: float) -> bytes:
    return subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(src), "-frames:v", "1", "-vf",
                           f"scale={GENISLIK}:-2", "-f", "image2pipe", "-vcodec", "mjpeg", "-q:v", "4", "-"],
                          capture_output=True).stdout


def p_yes(url: str, jpg: bytes, soru: str) -> float:
    body = {"messages": [{"role": "user", "content": [
        {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(jpg).decode()}},
        {"type": "text", "text": soru}]}],
        "max_tokens": 1, "temperature": 0, "logprobs": True, "top_logprobs": 10}
    r = json.load(urllib.request.urlopen(urllib.request.Request(
        url + "/v1/chat/completions", data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"}), timeout=300))
    top = r["choices"][0]["logprobs"]["content"][0]["top_logprobs"]
    y = sum(math.exp(x["logprob"]) for x in top if x["token"].strip().lower() == "yes")
    n = sum(math.exp(x["logprob"]) for x in top if x["token"].strip().lower() == "no")
    return y / (y + n) if y + n > 0 else 0.0


def bitti(out: dict) -> bool:
    """Tüm sorular puanlandı mı (eski dosyalarda _sorular yok: opus+ic)."""
    return bool(out.get("_bitti")) and set(out.get("_sorular", ["ic", "opus"])) >= set(SORU)


def puanla(work: str | Path, gpu: bool = True) -> Path:
    """WORK/analysis.json çekimlerini puanla → WORK/vlm.json (yarım kalırsa kaldığı yerden sürer)."""
    work = Path(work)
    a = json.loads((work / "analysis.json").read_text())
    fps = a["fps"]
    out_p = work / "vlm.json"
    out = json.loads(out_p.read_text()) if out_p.exists() else {}
    if bitti(out):
        return out_p
    with open(work / "vlm.log", "a") as log:
        pr, url = _sunucu(gpu, log)
        try:
            for i, (b, e) in enumerate(a["shots"]):
                eksik = [k for k in SORU if k not in out.get(str(i), {})]
                if not eksik or e + 1 - b < MIN_KARE:
                    continue
                # Uzun çekimde tek orta kare yetmiyor (Princess Bride 93:49 uzun öpüşme orta karede 0.39): 3 kare, maks
                kesir = (0.5,) if (e + 1 - b) / fps <= UZUN_SN else (0.2, 0.5, 0.8)
                # Sonradan eklenen soru (yatak) eski vlm.json'larda yalnız eksik anahtar için sorulur
                r_ = dict(out.get(str(i), {})) or {"t": round((b + e) / 2 / fps, 2)}
                for f_ in kesir:
                    j = _kare(a["source"], (b + f_ * (e - b)) / fps)
                    if not j:
                        continue
                    for k in eksik:
                        r_[k] = max(r_.get(k, 0.0), round(p_yes(url, j, SORU[k]), 4))
                if len(r_) > 1:
                    out[str(i)] = r_
                if i % 25 == 0:
                    out_p.write_text(json.dumps(out))
            out["_bitti"] = True
            out["_sorular"] = sorted(SORU)
            out_p.write_text(json.dumps(out))
        finally:
            pr.terminate()
            try:
                pr.wait(20)
            except subprocess.TimeoutExpired:
                pr.kill()
    return out_p


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("--cpu", action="store_true")
    x = ap.parse_args()
    print(puanla(x.work, gpu=not x.cpu), file=sys.stderr)
