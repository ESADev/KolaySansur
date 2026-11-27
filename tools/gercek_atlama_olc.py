"""Atlama kararını referans olaylara (research/gercek/gt/<ad>.json) göre ölçer.

  python tools/gercek_atlama_olc.py out/gercek/got_s01e01/decision_kadin.json research/gercek/gt/got_s01e01.json
Ölçüler (1 sn çözünürlük):
  - olay kapsamı: her olayın atlanan saniye oranı (olay "yakalandı" ≥ %80)
  - kaçan sn: olaylarda atlanmayan saniye toplamı (asıl hedef: 0)
  - fazla sn: olay/kısmi ± PAY sn dışında atlanan saniye (izleme kaybı)
  - kısmi sn: kısmi (zaten karartılan) bölgelerde atlanan saniye — bedava değil, ayrı raporlanır
  - delik: olay içinde atlanmayan ayrı parça sayısı; gecikme: olay başı → ilk atlanan saniye (izleyici ne geldiğini görür)
"""
import json, sys

PAY = 3


def secs(iv):
    return {s for a, b in iv for s in range(int(a), int(b + 0.999))}


def olc(skips, gt, quiet=False):
    sk = secs(skips)
    ev = gt["olaylar"]
    rows, kacan, delik = [], 0, 0
    for e in ev:
        s = secs([e["t"]])
        c = len(s & sk) / max(len(s), 1)
        kacan += len(s - sk)
        miss = sorted(s - sk)
        d = sum(1 for i, x in enumerate(miss) if i == 0 or x - miss[i - 1] > 1)
        delik += d
        hit = sorted(s & sk)
        gec = (hit[0] - int(e["t"][0])) if hit else None
        rows.append((e, c, d, gec))
    izin = secs([[a - PAY, b + PAY] for a, b in [e["t"] for e in ev] + gt.get("kismi", [])])
    fazla = sorted(sk - izin)
    if not quiet:
        for e, c, d, g in rows:
            a, b = e["t"]
            print(f"  {a // 60:2d}:{a % 60:02d}-{b // 60:2d}:{b % 60:02d} {e['kat']:7s} {c * 100:5.1f}%  delik {d}  "
                  f"gecikme {g if g is not None else '-'}  {e['not'][:40]}")
        # fazla saniyeleri aralık olarak yaz
        grp = []
        for s in fazla:
            if grp and s - grp[-1][1] <= 1:
                grp[-1][1] = s
            else:
                grp.append([s, s])
        print("  fazla:", ", ".join(f"{a // 60}:{a % 60:02d}-{b // 60}:{b % 60:02d}" for a, b in grp))
    yak = sum(r[1] >= 0.8 for r in rows)
    kismi = len(sk & secs(gt.get("kismi", [])) - secs([e["t"] for e in ev]))
    print(f"  yakalanan {yak}/{len(rows)}  kaçan {kacan} sn  delik {delik}  fazla {len(fazla)} sn  kısmi {kismi} sn")
    return yak, kacan, len(fazla)


if __name__ == "__main__":
    d = json.load(open(sys.argv[1]))
    gt = json.load(open(sys.argv[2]))
    olc([(x["start"], x["end"]) for x in d["scenes"] if x["action"] == "skip"], gt)
