"""Verilen listedeki klip klasörlerinde konuşma dökümü (anlatim.konusma, CPU) — sözlü süzgeç korpus ölçümü için.
Bozuk klip (ör. 837 baytlık yarım indirme) tüm işi durdurmasın: hata yazılır, sonrakine geçilir."""
import os,sys,time
sys.path.insert(0,'.')
from kolaysansur import anlatim
for k in open(sys.argv[1]).read().split():
    if os.path.exists(k+'/asr.json'):
        continue
    t=time.time()
    try:
        n=len(anlatim.konusma(k, k+'/klip.mkv')); print(k.split('korpus/')[1],n,'satır',round(time.time()-t),'sn',flush=True)
    except Exception as e:
        print(k.split('korpus/')[1],'HATA',type(e).__name__,str(e)[:120],flush=True)
