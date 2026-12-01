"""Verilen listedeki klip klasörlerinde konuşma dökümü (anlatim.konusma, CPU) — sözlü süzgeç korpus ölçümü için."""
import sys,time
sys.path.insert(0,'.')
from kolaysansur import anlatim
for k in open(sys.argv[1]).read().split():
    t=time.time(); n=len(anlatim.konusma(k, k+'/klip.mkv')); print(k.split('korpus/')[1],n,'satır',round(time.time()-t),'sn',flush=True)
