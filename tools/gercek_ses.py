"""Ses taraması: CLAP (laion clap-htsat-unfused, Xenova ONNX, CPU) ile her ADIM sn'de PENCERE sn'lik ses gömmesi.

  python tools/gercek_ses.py WORK [--src VIDEO]   → WORK/ses.npz (t: pencere ortası sn, emb: (N, 512) birim)
Zero-shot: tools/gercek_ses.py içindeki metin() ile istem gömmeleri, skor = emb @ metin.T.
Görsel sinyalin kör kaldığı giyinik/arkadan/karanlık cinsel sahne ve ara kesmeler için (research/gercek/ciplaklik-gece.md).
Öznitelik çıkarımı HF ClapFeatureExtractor (rand_trunc, repeatpad) ile aynı: 48 kHz, n_fft 1024, hop 480, 64 mel
(slaney, 50-14000 Hz), güç → dB.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
import onnxruntime as ort

D = Path(__file__).resolve().parent.parent / "models" / "gercek" / "clap"
SR, NFFT, HOP, NMEL, MAXS = 48000, 1024, 480, 64, 480000
PENCERE, ADIM = 4.0, 2.0


def _hz2mel(f):
    f = np.asarray(f, np.float64)
    m = 3.0 * f / 200.0
    lin = f >= 1000.0
    m[lin] = 15.0 + np.log(f[lin] / 1000.0) * (27.0 / np.log(6.4))
    return m


def _mel2hz(m):
    m = np.asarray(m, np.float64)
    f = 200.0 * m / 3.0
    lin = m >= 15.0
    f[lin] = 1000.0 * np.exp(np.log(6.4) / 27.0 * (m[lin] - 15.0))
    return f


def _mel_filters():
    fft_f = np.linspace(0, SR // 2, NFFT // 2 + 1)
    mpts = np.linspace(_hz2mel([50.0])[0], _hz2mel([14000.0])[0], NMEL + 2)
    fpts = _mel2hz(mpts)
    fd = np.diff(fpts)
    slopes = fpts[None, :] - fft_f[:, None]
    down = -slopes[:, :-2] / fd[:-1]
    up = slopes[:, 2:] / fd[1:]
    fb = np.maximum(0, np.minimum(down, up))
    fb *= (2.0 / (fpts[2:NMEL + 2] - fpts[:NMEL]))[None, :]   # slaney normu
    return fb.astype(np.float32)                                # (513, 64)


FB = _mel_filters()
WIN = (0.5 - 0.5 * np.cos(2 * np.pi * np.arange(NFFT) / NFFT)).astype(np.float32)   # periyodik hann


def features(wav: np.ndarray) -> np.ndarray:
    """Tek pencere (≤ 10 sn) → (1, 1001, 64)."""
    if len(wav) < MAXS:   # repeatpad
        n = int(np.ceil(MAXS / max(len(wav), 1)))
        wav = np.tile(wav, n)[:MAXS]
    else:
        wav = wav[:MAXS]
    x = np.pad(wav, NFFT // 2, mode="reflect")
    nfr = 1 + (len(x) - NFFT) // HOP
    idx = np.arange(NFFT)[None, :] + HOP * np.arange(nfr)[:, None]
    spec = np.abs(np.fft.rfft(x[idx] * WIN, axis=1)) ** 2
    mel = spec.astype(np.float32) @ FB
    return (10.0 * np.log10(np.maximum(mel, 1e-10)))[None].astype(np.float32)


def _sess(name):
    so = ort.SessionOptions()
    so.log_severity_level = 3
    so.intra_op_num_threads = 6
    return ort.InferenceSession(str(D / f"{name}.onnx"), so, providers=["CPUExecutionProvider"])


def metin(texts: list[str]) -> np.ndarray:
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(str(D / "tokenizer.json"))
    s = _sess("text_model")
    out = []
    for t in texts:
        ids = np.array([tok.encode(t).ids], np.int64)
        out.append(s.run(None, {"input_ids": ids})[0][0])
    e = np.stack(out)
    return e / np.linalg.norm(e, axis=1, keepdims=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("--src")
    a = ap.parse_args()
    w = Path(a.work)
    src = a.src or json.loads((w / "analysis.json").read_text())["source"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    wav = np.frombuffer(raw, np.float32)
    s = _sess("audio_model")
    L, H = int(PENCERE * SR), int(ADIM * SR)
    ts, embs, B = [], [], 8
    starts = list(range(0, max(len(wav) - L, 0) + 1, H))
    for k in range(0, len(starts), B):
        x = np.stack([features(wav[i:i + L]) for i in starts[k:k + B]])
        e = s.run(None, {"input_features": x})[0]
        embs.append(e / np.linalg.norm(e, axis=1, keepdims=True))
        ts += [(i + L / 2) / SR for i in starts[k:k + B]]
        if k % 200 == 0:
            print(f"{k}/{len(starts)}", flush=True)
    np.savez(w / "ses.npz", t=np.array(ts, np.float32), emb=np.concatenate(embs).astype(np.float16),
             pencere=PENCERE, adim=ADIM)
    print("bitti", len(ts))


if __name__ == "__main__":
    main()
