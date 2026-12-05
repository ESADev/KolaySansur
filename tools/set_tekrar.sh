#!/bin/bash
# Kullanım: tools/set_tekrar.sh 1 2 16 ... — set.json'da verilen kliplerin render/tarama bayraklarını sıfırlayıp yeniden
# render eder (faststart + tara). ks-gpu'yu durdurur, sonunda yeniden başlatır.
cd "$(dirname "$0")/.."
.venv/bin/python - "$@" <<'P'
import json,sys
p='out/gercek/karartma/set.json'; s=json.load(open(p)); n={int(x) for x in sys.argv[1:]}
for a in s:
    if a['no'] in n:
        a['render']=False
        for k in ('sizinti','sizinti_maks','sizinti_sn'): a.pop(k,None)
json.dump(s,open(p,'w'),ensure_ascii=False,indent=1)
P
systemctl --user stop ks-gpu
L=out/gercek/karartma/render_tekrar_$(date +%H%M).log
.venv/bin/python tools/gercek_karartma_set.py render > $L 2>&1
for no in "$@"; do f=$(printf "out/gercek/karartma/klip/%02d.mp4" $no); [ -f $f ] && ffmpeg -v error -y -i $f -c copy -movflags +faststart /tmp/fs_$$.mp4 && mv /tmp/fs_$$.mp4 $f; done
.venv/bin/python tools/gercek_karartma_set.py tara >> $L 2>&1
systemctl --user start ks-gpu
