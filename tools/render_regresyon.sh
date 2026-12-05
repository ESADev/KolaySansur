#!/bin/bash
# Render düzeyi regresyon: bilinen kaçak aralıklarını --only ile render eder, render_fark_denetim ile çıktıyı denetler.
# Serit düzeyi regresyon (bant_regresyon.py) render'ın sonraki adımlarını görmüyordu: kimlik bölmesi (54:55) ve dev sahte
# kafa kutusu (3:17) yalnız render çıktısında yakalandı (1-2 Ara). Tek GPU işi: ks-gpu'yu durdurur, sonunda başlatır.
# Kullanım: tools/render_regresyon.sh [WORK]   (varsayılan BB S01E01)   Çıkış kodu: 0 temiz, 1 düşük örtü var.
cd "$(dirname "$0")/.."
W=${1:-$HOME/Videos/gercek/breaking_bad_s01e01/is}
# kaynak kare aralıkları: 0:30 kokpit, 3:17 dev kafa kutusu, 41:30 karavan, 54:12 gömlek+külot, 54:55 kimlik bölmesi
# (50:27 yakın plan yok: kadrajda yalnız kafa+göğüs, tam siluet maskesindeki göğüs açık kalıyor → yanlış alarm)
ONLY=${KS_REG_ONLY:-"723-763,4725-4760,59660-59700,77980-78020,78960-79000"}
O=$(mktemp --suffix=.mkv)
systemctl --user stop ks-gpu
systemd-run --user --unit=ks-render-reg --collect -q --wait -p MemoryMax=7G --working-directory="$PWD" \
    .venv/bin/python -m kolaysansur render "$W" -l kadin --only "$ONLY" -o "$O" > /dev/null 2>&1
systemctl --user start ks-gpu
# --alt: yüz/saç bilerek açılıyor (BANT_KAFA); yakın planda yüz maskenin üstünü tutuyor, yalnız alt %65 ölçülür
.venv/bin/python tools/render_fark_denetim.py "$W" "$O" --only "$ONLY" --alt 2>&1 | grep -v -i warn | grep -v UYARI
r=${PIPESTATUS[0]}
rm -f "$O"
exit $r
