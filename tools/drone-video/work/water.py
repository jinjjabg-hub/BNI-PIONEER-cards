
import pyarrow.parquet as pq,numpy as np,cv2,shapely,json,collections
from geo2 import *
t=pq.read_table('../data/w.parquet',columns=['geometry','class','subtype']); G=shapely.from_wkb(t['geometry'].to_pylist()); print(collections.Counter(t['subtype'].to_pylist()).most_common(8))
x0,y1=L(35.33,128.62); x1,y0=L(34.97,129.38); r=9.0; W_,H_=int((x1-x0)/r),int((y1-y0)/r); m=np.zeros((H_,W_),'u1'); print(W_,H_)
for g in G:
    if g.geom_type not in('Polygon','MultiPolygon'): continue
    for p in ([g] if g.geom_type=='Polygon' else g.geoms):
        f=lambda q:(np.stack([(L(q[:,1],q[:,0])[0]-x0)/r,(y1-L(q[:,1],q[:,0])[1])/r],1).clip(-30000,30000)*16).astype('i4')
        k=np.zeros_like(m) if p.interiors else m; cv2.fillPoly(k,[f(np.array(p.exterior.coords)[:,:2])],255,shift=4)
        for h in p.interiors: cv2.fillPoly(k,[f(np.array(h.coords)[:,:2])],0,shift=4)
        if p.interiors: m|=k
m=cv2.GaussianBlur(m,(3,3),0); cv2.imwrite('../scene/water.png',m); json.dump(dict(x=x0,z=-y1,sx=W_*r,sz=H_*r),open('../scene/water.json','w')); cv2.imwrite('../test/w.png',cv2.resize(m,(1000,int(1000*H_/W_)),interpolation=cv2.INTER_AREA)); print((m>127).mean())
