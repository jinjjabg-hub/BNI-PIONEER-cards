import json,numpy as np,cv2,mapbox_earcut as ec,shapely,collections,math
from hgt import G,cen,samp
from geo2 import *
from scipy.ndimage import map_coordinates
hh=np.load('../data/hh.npy'); T=np.load('../data/T.npy'); hj=json.load(open('../scene/h.json'))
ter=lambda e,n:map_coordinates(T,[(hj['oy']-np.asarray(n))/hj['px']-.5,(np.asarray(e)-hj['ox'])/hj['px']-.5],order=1,mode='nearest')
S=json.load(open('stops.json')); P=np.array([L(s['lat'],s['lon']) for s in S])
line=shapely.LineString(P[2:]); c=shapely.points(cen); dl=shapely.distance(c,line); ds=np.min(np.hypot(cen[:,0,None]-P[None,:,0],cen[:,1,None]-P[None,:,1]),1); dl2=shapely.distance(c,shapely.LineString(P[:3]))
near=(dl<2300)|(ds<2300)|(dl2<900)
# avg roof colour from z17-level blocks
D=15; cache={}
def blk(d,x,y):
    k=(d,x,y)
    if k not in cache: cache[k]=cv2.imread(f'../scene/t/{d}_{x}_{y}.jpg')
    return cache[k]
nodes=set(json.load(open('../scene/nodes.json')))
def col(e,n):
    for d in (15,14,13):
        a,b=to_tile(e,n,d); k=f'{d}_{int(a)}_{int(b)}'
        if k in nodes:
            im=blk(d,int(a),int(b)); i,j=int((a%1)*1024),int((b%1)*1024); q=im[max(0,j-2):j+3,max(0,i-2):i+3].reshape(-1,3); return np.median(q,0)[::-1]
    return np.array([150,150,150])
cells=collections.defaultdict(list); sd=16
a,b=to_tile(cen[:,0],cen[:,1],sd)
for i in np.where(near)[0]: cells[(int(a[i]),int(b[i]))].append(i)
rng=np.random.default_rng(3); tot=0; idx={}
for (cx,cy),I in cells.items():
    ox,oy=tile_origin(sd,cx,cy); V=[];Q=[];K=[];C=[];X=[]; nv=0; top=0
    for i in I:
        g=G[i]; 
        for poly in ([g] if g.geom_type=='Polygon' else list(g.geoms)):
            poly=shapely.make_valid(poly.simplify(.35)); 
            if poly.geom_type!='Polygon' or poly.area<12: continue
            poly=shapely.geometry.polygon.orient(poly,1.0); ho=float(hh[i]); rings=[np.array(poly.exterior.coords)[:-1]]+[np.array(r.coords)[:-1] for r in poly.interiors]
            allp=np.vstack(rings); z0=float(ter(allp[:,0],allp[:,1]).min()); zt=z0+ho; top=max(top,zt); sdv=int(rng.integers(0,256)); cc=col(*cen[i]).astype(int)
            hq=min(255,int(ho/1.2))
            for r in rings:
                n=len(r); mxl=0; r2=np.roll(r,-1,0); e=r2-r; ln=np.hypot(e[:,0],e[:,1]); ln[ln==0]=1e-3; mxl=ln.max(); blank=(ho>34)&(n<=8)&(ln<17)&(mxl>2.1*ln); nx,ny=e[:,1]/ln,-e[:,0]/ln; u=0
                for k in range(n):
                    p,q=r[k],r2[k]
                    V+=[(p[0]-ox,z0-6,oy-p[1]),(q[0]-ox,z0-6,oy-q[1]),(q[0]-ox,zt,oy-q[1]),(p[0]-ox,zt,oy-p[1])]
                    Q+=[(u,-6),(u+ln[k],-6),(u+ln[k],ho),(u,ho)]; u+=ln[k]
                    kk=(int(nx[k]*127+128),int(-ny[k]*127+128),(100 if blank[k] else 0),sdv); K+=[kk]*4; C+=[(*cc,hq)]*4
                    X+=[nv,nv+1,nv+2,nv,nv+2,nv+3]; nv+=4
            tri=ec.triangulate_float64(allp,np.cumsum([len(r) for r in rings]).astype('u4')); 
            V+=[(x-ox,zt,oy-y) for x,y in allp]; Q+=[(0,ho)]*len(allp); K+=[(128,128,255,sdv)]*len(allp); C+=[(*cc,hq)]*len(allp); X+=[int(t)+nv for t in tri]; nv+=len(allp)
    if not nv: continue
    f=open(f'../scene/b/{cx}_{cy}.bin','wb'); np.array([nv,len(X)],'u4').tofile(f); np.array(V,'f4').tofile(f); np.array(Q,'f4').tofile(f); np.array(K).clip(0,255).astype('u1').tofile(f); np.array(C).clip(0,255).astype('u1').tofile(f); np.array(X,'u4').tofile(f); f.close()
    idx[f'{cx}_{cy}']=[ox,oy,nv,len(X),round(top,1)]; tot+=nv
json.dump(idx,open('../scene/cells.json','w')); print('cells',len(idx),'buildings',int(near.sum()),'verts',tot)
