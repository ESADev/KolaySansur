"""Atlanan sahne özeti (prototip): atlama bloklarının altyazısından yerel küçük dil modeliyle (llama.cpp + Qwen2.5-3B,
CPU) kısa Türkçe özet. Modele görüntü verilmez; yalnız altyazı. Çıktı WORK/ozet_<seviye>.json.

  python tools/gercek_ozet.py out/gercek/got_s01e01 kadin
Model ve llama.cpp: ~/.local/share/kolaysansur/llama (KS_LLAMA ile değiştirilebilir).
"""
import json, os, re, subprocess, sys
from pathlib import Path

LL = Path(os.environ.get("KS_LLAMA", Path.home() / ".local/share/kolaysansur/llama"))
BIN = next(LL.glob("llama-*/llama-completion"))
MODEL = next(LL.glob("*.gguf"))
MERGE_GAP = 15.0     # sn: bu kadar yakın atlamalar tek blok (izleyici tek kesinti görür)
CTX = 20.0           # sn: bloğun öncesi/sonrası bağlam altyazısı
MIN_LEN = 4.0        # sn: daha kısa blok için özet yazılmaz (kart da yok)

SYS = ("Sen bir dizi izleme yardımcısısın. İzleyici, uygunsuz içerik yüzünden bir sahneyi atladı. Sana o sahnenin "
       "altyazısı ve öncesi/sonrası veriliyor. Görevin: izleyicinin hikâyeyi kaçırmaması için sahnede OLAY olarak ne "
       "olduğunu ve konuşulan önemli bilgiyi Türkçe, en fazla 2 kısa cümleyle anlatmak. Kurallar: cinsellik, çıplaklık "
       "ya da beden tarifi YAPMA, imada bulunma; yalnız hikâye bilgisi (kim kime ne dedi, ne karar verildi, ne oldu). "
       "Altyazıda önemli bilgi yoksa sadece 'Hikâyeye etkisi olmayan bir sahne.' yaz. Bilmediğin şeyi uydurma. YALNIZ TÜRKÇE yaz, başka dil kullanma.")


def srt(path):
    out = []
    for blk in re.split(r"\n\s*\n", Path(path).read_text(errors="ignore")):
        m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", blk)
        if not m:
            continue
        g = list(map(int, m.groups()))
        t0 = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        t1 = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        txt = " ".join(blk[m.end():].split())
        txt = re.sub(r"<[^>]+>", "", txt)
        if txt:
            out.append((t0, t1, txt))
    return out


def ask(prompt):
    p = (f"<|im_start|>system\n{SYS}<|im_end|>\n<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n")
    r = subprocess.run([str(BIN), "-m", str(MODEL), "-p", p, "-n", "160", "--temp", "0.2", "-t", "12", "-c", "4096",
                        "-no-cnv", "--no-display-prompt"],
                       capture_output=True, text=True, timeout=600)
    return r.stdout.replace("<|im_end|>", "").replace("[end of text]", "").strip()


def main():
    work, level = Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "kadin"
    a = json.loads((work / "analysis.json").read_text())
    d = json.loads((work / f"decision_{level}.json").read_text())
    sub = work / "altyazi.srt"
    if not sub.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a["source"], "-map", "0:s:0", str(sub)], check=True)
    lines = srt(sub)
    blocks = []
    for s in sorted((x for x in d["scenes"] if x["action"] == "skip"), key=lambda x: x["start"]):
        if blocks and s["start"] - blocks[-1][1] <= MERGE_GAP:
            blocks[-1][1] = max(blocks[-1][1], s["end"])
        else:
            blocks.append([s["start"], s["end"]])
    out = []
    for b0, b1 in blocks:
        if b1 - b0 < MIN_LEN:
            continue
        pick = lambda lo, hi: [t for t0, t1, t in lines if t1 > lo and t0 < hi]  # noqa: E731
        inside, before, after = pick(b0, b1), pick(b0 - CTX, b0), pick(b1, b1 + CTX)
        if inside:
            prompt = ("ÖNCESİ (izlendi):\n" + "\n".join(before or ["-"]) + "\n\nATLANAN SAHNE altyazısı:\n"
                      + "\n".join(inside) + "\n\nSONRASI (izlenecek):\n" + "\n".join(after or ["-"])
                      + "\n\nAtlanan sahnede hikâye açısından ne oldu? En fazla 2 kısa cümle, Türkçe.")
            text = ask(prompt)
        else:
            text = "Bu sahnede konuşma yok."
        out.append({"start": b0, "end": b1, "n_lines": len(inside), "ozet": text})
        print(f"{b0 / 60:5.1f}-{b1 / 60:5.1f} dk ({len(inside)} satır): {text}", flush=True)
    (work / f"ozet_{level}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
