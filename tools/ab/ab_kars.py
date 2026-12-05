# Kullanım: python tools/ab/ab_kars.py TABAN AD1 [AD2...] — kaçan/fazla/uzak toplamları ve değişen filmler.
import json,glob,sys
def top(d):
    r={}
    for p in glob.glob(d+'/*/sonuc.json'):
        s=json.load(open(p))
        if s['skp'] and all(v.get('zayif') for v in s['skp'].values()): continue
        r[s['slug']]=(s['kacan_sn'],s['fazla_sn'],s['fazla_uzak_sn'])
    return r
t=top('out/ab/gen/'+sys.argv[1])
for ad in sys.argv[2:]:
    b=top('out/ab/gen/'+ad); ks=sorted(set(t)&set(b)); S=lambda r,i:sum(r[k][i] for k in ks)
    print(ad,len(ks),'kaçan',S(t,0),'→',S(b,0),' fazla',S(t,1),'→',S(b,1),' uzak',S(t,2),'→',S(b,2))
    for k in ks:
        if t[k]!=b[k]: print('   ',k,t[k],'→',b[k])
