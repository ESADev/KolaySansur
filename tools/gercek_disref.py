"""Dış referans: VideoSkip Exchange .skp (insan yapımı atlama listesi) → cinsellik/çıplaklık aralıkları.
  python tools/gercek_disref.py SKP GT.json            → ofset tahmini (GT olaylarıyla en çok örtüşen kayma) ve
                                                          iki referansın karşılıklı kapsaması
  python tools/gercek_disref.py SKP GT.json --karar DECISION.json  → sistemin dış referansa göre ölçümü
Kategori: satırda sex / nudity geçenler (violence, profanity hariç). Zamanlar ±1-2 sn el girişi."""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kolaysansur.gercek.disref import oku  # noqa: E402


def sn(iv):
    return {t for a, b, *_ in iv for t in range(int(a), int(b))}


def ofset(ref, gt):
    ev = sn([e["t"] for e in gt["olaylar"]])
    return max(range(-90, 91), key=lambda o: len(sn([[a + o, b + o] for a, b, *_ in ref]) & ev))


if __name__ == "__main__":
    ref, gt = oku(sys.argv[1]), json.load(open(sys.argv[2]))
    o = int(sys.argv[sys.argv.index("--ofset") + 1]) if "--ofset" in sys.argv else ofset(ref, gt)
    R = [[a + o, b + o, k] for a, b, k in ref]
    ev = sn([e["t"] for e in gt["olaylar"]])
    rs = sn(R)
    print(f"ofset {o:+d} sn; dış {len(rs)} sn, bizim olay {len(ev)} sn, ortak {len(rs & ev)}")
    for a, b, k in R:
        c = len(sn([[a, b]]) & ev) / max(b - a, 1)
        print(f"  dış {int(a//60)}:{a%60:04.1f}-{int(b//60)}:{b%60:04.1f} {k[:30]:30s} bizim olayla örtüşme %{c*100:.0f}")
    for e in gt["olaylar"]:
        a, b = e["t"]
        c = len(sn([[a, b]]) & rs) / max(b - a, 1)
        print(f"  biz {int(a//60)}:{a%60:04.1f}-{int(b//60)}:{b%60:04.1f} {e['kat']:7s} dışla örtüşme %{c*100:.0f}")
    if "--karar" in sys.argv:
        d = json.load(open(sys.argv[sys.argv.index("--karar") + 1]))
        sk = sn([(x["start"], x["end"]) for x in d["scenes"] if x["action"] == "skip"])
        kac = rs - sk
        print(f"SİSTEM / dış referans: kapsanan {len(rs & sk)}/{len(rs)} sn, kaçan {len(kac)} sn")
        for a, b, k in R:
            s = sn([[a, b]])
            print(f"  {int(a//60)}:{a%60:04.1f}-{int(b//60)}:{b%60:04.1f} {k[:24]:24s} %{len(s & sk)/max(len(s),1)*100:.0f}")
