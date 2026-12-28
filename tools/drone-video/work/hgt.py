import pyarrow.parquet as pq, numpy as np, cv2, glob, os, shapely
from geo2 import *
b=pq.read_table('../data/b.parquet',columns=['geometry','height','num_floors','class','subtype'])
G=shapely.from_wkb(b['geometry'].to_pylist()); G=shapely.transform(G,lambda c:np.stack(L(c[:,1],c[:,0]),1))
h=np.array([np.nan if v is None else v for v in b['height'].to_pylist()],float); f=np.array([np.nan if v is None else v for v in b['num_floors'].to_pylist()],float)
Z=17; T=[tuple(map(int,os.path.basename(p)[:-4].split('_'))) for p in glob.glob('../data/img/17_*.jpg')]
x0=min(t[1] for t in T);x1=max(t[1] for t in T);y0=min(t[2] for t in T);y1=max(t[2] for t in T)
im=np.full(((y1-y0+1)*256,(x1-x0+1)*256),255,np.uint8)
for z,x,y in T: im[(y-y0)*256:(y-y0+1)*256,(x-x0)*256:(x-x0+1)*256]=cv2.imread(f'../data/img/17_{x}_{y}.jpg',0)
px=tsize(17)/256; print(im.shape,px)
im=cv2.GaussianBlur(im,(3,3),0)
cen=shapely.get_coordinates(shapely.centroid(G)); u,v=to_tile(cen[:,0],cen[:,1],17); inn=(u>x0+1)&(u<x1)&(v>y0+1)&(v<y1)
idx=np.where(inn)[0]; idx=idx[im[((v[idx]-y0)*256).astype(int),((u[idx]-x0)*256).astype(int)]!=255]
def samp(e,n):
    a,c=to_tile(e,n,17); a=((a-x0)*256).astype(int).clip(0,im.shape[1]-1); c=((c-y0)*256).astype(int).clip(0,im.shape[0]-1); return im[c,a]
def run(i,az,thr,mx=110):
    d=np.array([np.sin(az),np.cos(az)]); g=G[i]; g=g if g.geom_type=='Polygon' else max(g.geoms,key=lambda q:q.area)
    r=shapely.get_coordinates(g.exterior); 
    # boundary samples whose outward side faces d
    n=max(8,int(g.length/3)); P=shapely.get_coordinates(shapely.line_interpolate_point(g.exterior,np.linspace(0,1,n,endpoint=False),normalized=True))
    out=~shapely.contains_xy(g,P[:,0]+d[0]*2.5,P[:,1]+d[1]*2.5); P=P[out]
    # keep only the points farthest along d
    if len(P)<2: return 0
    s=np.arange(2,mx,1.0); V=samp(P[:,0:1]+d[0]*s,P[:,1:2]+d[1]*s)<thr
    k=np.where(V.all(1),len(s),np.argmin(V,1)); return float(np.percentile(k,70))
if __name__=='__main__':
    rng=np.random.default_rng(0); K=[i for i in idx if np.isfinite(f[i]) and f[i]>=8]; K=rng.choice(K,min(900,len(K)),replace=False); fl=f[K]; print('calib',len(K))
    for thr in (55,70):
        for az in range(-40,41,10):
            r=np.array([run(i,np.radians(az),thr) for i in K]); ok=(r>3)&(r<105); print(thr,az,'corr %.2f'%np.corrcoef(r[ok],fl[ok])[0,1],'n',ok.sum(),'m/floor %.2f'%np.median(r[ok]/fl[ok]))
