"""KS_ERKEK_YUZ A/B öncesi: korpusta erkek_yuz adayı sayısı (decision_kadin.json işaretli izlerden, decide koşmadan)."""
import json, sys, glob, numpy as np
from pathlib import Path
sys.path.insert(0, '.')
from kolaysansur.gercek.prep import _face_gender, BODY_OVER_FACE
yollar = sorted({str(Path(p).parent) for p in glob.glob('out/gercek/*/decision_kadin.json') + glob.glob('out/gercek/*/*/decision_kadin.json')})
yollar += [str(Path.home() / f'Videos/gercek/breaking_bad_s01e0{i}/is') for i in (1, 2)]
top = 0
for w in yollar:
    w = Path(w)
    if not (w / 'analysis.json').exists(): continue
    an = json.loads((w / 'analysis.json').read_text()); fl = json.loads((w / 'decision_kadin.json').read_text())['flagged_tracks']
    out = []
    for t in fl:
        ss = an['tracks'].get(t, {}).get('samples', [])
        if len(ss) < 5 or not any('yas' in x['tags'] for x in ss) or _face_gender(ss) is not None: continue
        b = [x['tags']['kadin_skor'] for x in ss if 'kadin_skor' in x['tags']]
        if b and float(np.median(b)) < BODY_OVER_FACE: out.append((t, len(ss), round(float(np.median(b)), 3)))
    top += len(out)
    print(w.name if w.name != 'is' else w.parent.name, len(fl), 'aday', len(out), out[:6])
print('TOPLAM', top)
