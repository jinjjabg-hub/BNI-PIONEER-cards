import math,os,json,numpy as np,concurrent.futures as cf,requests,sys
D='../data/img'; os.makedirs(D,exist_ok=True); os.makedirs('../data/el',exist_ok=True)

def tx(la,lo,z): n=2**z; return (lo+180)/360*n,(1-math.asinh(math.tan(math.radians(la)))/math.pi)/2*n
def near(z,rad_m,pts):
    s=set(); m=40075016*math.cos(math.radians(35.17))/2**z; r=rad_m/m
    for la,lo in pts:
        x,y=tx(la,lo,z)
        for i in range(int(x-r),int(x+r)+1):
            for j in range(int(y-r),int(y+r)+1):
                if math.hypot(i+.5-x,j+.5-y)<=r+.7: s.add((z,i,j))
    return s
def dens(P,step=.002):
    o=[]
    for a,b in zip(P,P[1:]):
        n=max(1,int(math.hypot(a[0]-b[0],a[1]-b[1])/step)); o+=[(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n) for i in range(n)]
    return o+[tuple(P[-1])]
S=[(s['lat'],s['lon']) for s in json.load(open('stops.json'))]
R=dens(S); B=[p for p in R if p[1]>128.915]
T=set()
for i in range(int(tx(0,128.42,13)[0]),int(tx(0,129.45,13)[0])+1):
    for j in range(int(tx(35.42,0,13)[1]),int(tx(34.90,0,13)[1])+1): T.add((13,i,j))
T|=near(15,5000,R)|near(16,1500,R)|near(17,1400,B)|near(18,480,S)|near(19,230,S)
from collections import Counter
print(Counter(t[0] for t in T),len(T))
s=requests.Session(); s.mount('https://',requests.adapters.HTTPAdapter(pool_maxsize=16,max_retries=3))
def get(t):
    z,x,y=t; f=f'{D}/{z}_{x}_{y}.jpg'
    if os.path.exists(f): return 0
    r=s.get(f'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',timeout=30)
    if r.ok: open(f,'wb').write(r.content); return 0
    return 1
def el(t):
    z,x,y=t; f=f'../data/el/{z}_{x}_{y}.png'
    if not os.path.exists(f):
        r=s.get(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png',timeout=30); r.raise_for_status(); open(f,'wb').write(r.content)
z=12; E=[(z,i,j) for i in range(int(tx(0,128.42,z)[0]),int(tx(0,129.45,z)[0])+1) for j in range(int(tx(35.42,0,z)[1]),int(tx(34.90,0,z)[1])+1)]
with cf.ThreadPoolExecutor(16) as ex: list(ex.map(el,E)); print('elev',len(E),flush=True); print('fail',sum(ex.map(get,sorted(T))))
