# terrain heightmap + quadtree texture blocks
import glob,os,json,hashlib,cv2,numpy as np,concurrent.futures as cf
from scipy.ndimage import gaussian_filter,map_coordinates
from geo2 import *
z=12; fs=[tuple(map(int,os.path.basename(p)[:-4].split('_'))) for p in glob.glob('../data/el/*.png')]
x0=min(t[1] for t in fs);x1=max(t[1] for t in fs);y0=min(t[2] for t in fs);y1=max(t[2] for t in fs)
H=np.zeros(((y1-y0+1)*256,(x1-x0+1)*256),'f4')
for _,x,y in fs:
    a=cv2.imread(f'../data/el/12_{x}_{y}.png').astype('f4'); H[(y-y0)*256:(y-y0+1)*256,(x-x0)*256:(x-x0+1)*256]=a[...,2]*256+a[...,1]+a[...,0]/256-32768
ox,oy=tile_origin(12,x0,y0); px=tsize(12)/256
sea=(H<-.4).astype('f4'); sea=np.clip(gaussian_filter(sea,1.0)*1.6-.3,0,1)
low=gaussian_filter(np.maximum(H,0),3.2); hi=gaussian_filter(np.maximum(H,0),1.0); w=np.clip((low-25)/45,0,1)   # flatten city noise, keep mountains
T=(low*(1-w)+hi*w)*(1-sea); T.astype('f4').tofile('../scene/h.bin'); (sea*255).astype('u1').tofile('../scene/sea.bin')
json.dump(dict(w=T.shape[1],h=T.shape[0],ox=ox,oy=oy,px=px),open('../scene/h.json','w')); np.save('../data/T.npy',T); print('terrain',T.shape,px,T.max())
bad='f27d9de7f80c13501f470595e327aa6d'
tiles={}
for p in glob.glob('../data/img/*.jpg'):
    if os.path.getsize(p)<4000 and hashlib.md5(open(p,'rb').read()).hexdigest()==bad: continue
    a=tuple(map(int,os.path.basename(p)[:-4].split('_'))); tiles.setdefault(a[0],set()).add(a[1:])
nodes={d:set() for d in range(11,18)}
for zz,s in tiles.items(): nodes[zz-2]|={(x>>2,y>>2) for x,y in s}
for d in range(17,11,-1): nodes[d-1]|={(x>>1,y>>1) for x,y in nodes[d]}
for d in range(12,18): nodes[d]={(2*(x>>1)+i,2*(y>>1)+j) for x,y in nodes[d] for i in(0,1) for j in(0,1)}
for d in range(17,11,-1): nodes[d-1]|={(x>>1,y>>1) for x,y in nodes[d]}
print({d:len(n) for d,n in nodes.items()})
rd=lambda z,x,y:cv2.imread(f'../data/img/{z}_{x}_{y}.jpg')
def make(d,x,y):
    if d==11: im=np.full((1024,1024,3),(70,50,25),'u1')
    else:
        P=cv2.imread(f'../scene/t/{d-1}_{x>>1}_{y>>1}.jpg'); q=P[(y&1)*512:(y&1)*512+512,(x&1)*512:(x&1)*512+512]; im=cv2.resize(q,(1024,1024),interpolation=cv2.INTER_CUBIC)
    z=d+2
    for i in range(4):
        for j in range(4):
            t=(x*4+i,y*4+j)
            if z in tiles and t in tiles[z]: im[j*256:j*256+256,i*256:i*256+256]=rd(z,*t)
            elif z==14 and all((2*t[0]+a,2*t[1]+b) in tiles[15] for a in(0,1) for b in(0,1)):
                g=np.vstack([np.hstack([rd(15,2*t[0]+a,2*t[1]+b) for a in(0,1)]) for b in(0,1)]); im[j*256:j*256+256,i*256:i*256+256]=cv2.resize(g,(256,256),interpolation=cv2.INTER_AREA)
    cv2.imwrite(f'../scene/t/{d}_{x}_{y}.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,88])
for d in range(11,18):
    with cf.ThreadPoolExecutor(4) as ex: list(ex.map(lambda n:make(d,*n),nodes[d]))
json.dump([f'{d}_{x}_{y}' for d in nodes for x,y in nodes[d]],open('../scene/nodes.json','w'))
