# Kullanım: python tools/ab/dec_fark.py film_slug KS_X=1 ... — bir filmde varsayılan ve ortamlı kararlar arasındaki atlama farkı (+ eklenen, - düşen).
import json,sys,os,contextlib,io,numpy as np,importlib
from pathlib import Path
sys.path.insert(0,'.')
import kolaysansur.gercek.disref as DR; DR.araliklar=lambda *a,**k:([],[])
film=sys.argv[1]; env=dict(x.split('=') for x in sys.argv[2:])
K=Path.home()/'Videos/gercek/korpus'/film
def run():
    import kolaysansur.video as V; importlib.reload(V); r={}
    for W in sorted(K.glob('klip_*')):
        an=json.loads((W/'analysis.json').read_text()); c=W/'ccip.npy'
        with contextlib.redirect_stderr(io.StringIO()): d=V.decide(an,'kadin',np.load(c) if c.exists() else None,W)
        r[W.name]=[(round(s['start'],1),round(s['end'],1),s['reasons'][0]) for s in d['scenes'] if s['action']=='skip']
    return r
a=run(); os.environ.update(env); b=run()
for k in a:
    for s in a[k]:
        if s not in b[k]: print(k,"-",s)
    for s in b[k]:
        if s not in a[k]: print(k,'+',s)
