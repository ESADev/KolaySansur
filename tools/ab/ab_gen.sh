#!/bin/bash
# Kullanım: tools/ab/ab_gen.sh AD "KS_X=1 KS_Y=2" — tüm korpusu ortam değişkenleriyle ölçer, sonuçları out/ab_gen/AD altına kopyalar.
# ab_gen.sh AD "ENV=DEGER ..." — ölçümü ortamla koşar, sonuçları out/ab_gen/AD'ye kopyalar
cd ~/dev/KolaySansur
mkdir -p out/ab_gen/$1
env $2 .venv/bin/python tools/gercek_korpus.py olc --hepsi > out/ab_gen/$1.log 2>&1
for p in research/gercek/korpus/*/sonuc.json; do d=out/ab_gen/$1/$(basename $(dirname $p)); mkdir -p $d; cp $p $d/; done
