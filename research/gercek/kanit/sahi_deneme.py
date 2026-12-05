import json,cv2,numpy as np,sys
from pathlib import Path; sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from kolaysansur.gercek.segment import PersonSeg
W=str(Path.home()/'Videos/gercek/korpus/film_amadeus/klip_940')
an=json.load(open(W+'/analysis.json'));cap=cv2.VideoCapture(an['source'])
ps=PersonSeg()
out=[]
for t in (299.2,299.6,300.0):
    cap.set(1,int(t*an['fps']));ok,img=cap.read();h,w=img.shape[:2]
    def ciz(insts,ofs,vis,renk):
        for k,x in enumerate(insts):
            m=np.zeros((h,w),np.uint8);y0,x0=ofs;mh,mw=x.mask.shape;m[y0:y0+mh,x0:x0+mw]=x.mask
            cnt,_=cv2.findContours(m,0,2);c=tuple(int(v) for v in np.random.RandomState(k+len(ofs)*7+y0+x0).randint(80,255,3))
            cv2.drawContours(vis,cnt,-1,c if renk is None else renk,3)
    a=(img*0.6).astype(np.uint8);ciz(ps(img),(0,0),a,None)
    b=(img*0.6).astype(np.uint8)
    th,tw=int(h*0.6),int(w*0.6)
    for y0 in (0,h-th):
        for x0 in (0,w-tw):
            ciz(ps(img[y0:y0+th,x0:x0+tw]),(y0,x0),b,None)
    print(t,len(ps(img)))
    out.append(np.hstack([cv2.resize(a,(640,360)),cv2.resize(b,(640,360))]))
cv2.imwrite(sys.argv[1],np.vstack(out))
