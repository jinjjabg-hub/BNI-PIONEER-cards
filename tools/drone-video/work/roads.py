import pyarrow.parquet as pq, numpy as np, re, shapely, heapq
from shapely import wkb
from collections import defaultdict
LA0,LO0=35.15,129.05; KX=111320*np.cos(np.radians(LA0)); KY=110940
xy=lambda lo,la:((lo-LO0)*KX,(la-LA0)*KY); ll=lambda x,y:(round(y/KY+LA0,6),round(x/KX+LO0,6))
r=pq.read_table('../data/r.parquet',columns=['names','geometry','class'])
nm=[(q or {}).get('primary') for q in r['names'].to_pylist()]; g=r['geometry'].to_pylist()
def lines(n,near=None,R=4000):
    o=[]
    for a,b in zip(nm,g):
        if a==n:
            c=[xy(*p[:2]) for p in wkb.loads(b).coords]
            if near is None or np.hypot(c[0][0]-near[0],c[0][1]-near[1])<R: o.append(c)
    return o
p=pq.read_table('../data/p.parquet',columns=['names','addresses','bbox']).to_pylist()
def poi(road,near,R=4000):
    o=[]
    for q in p:
        for z in (q['addresses'] or []):
            m=re.search(re.escape(road)+r' ?(\d+)(?:-\d+)?(?!번길|\d)',z.get('freeform') or '')
            if m:
                c=xy(q['bbox']['xmin'],q['bbox']['ymin'])
                if np.hypot(c[0]-near[0],c[1]-near[1])<R: o.append((int(m[1]),*c))
    return sorted(set(o))
def graph(ls):
    G=defaultdict(list)
    for c in ls:
        d=[]
        for a,b in zip(c,c[1:]):
            n=max(1,int(np.hypot(b[0]-a[0],b[1]-a[1])/5))
            d+=[(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n) for i in range(n)]
        d.append(c[-1]); k=[(round(u),round(v)) for u,v in d]
        for u,v in zip(k,k[1:]):
            if u!=v: w=np.hypot(u[0]-v[0],u[1]-v[1]); G[u].append((v,w)); G[v].append((u,w))
    return G
def dist(G,s):
    D={s:0}; h=[(0,s)]
    while h:
        d,u=heapq.heappop(h)
        if d>D[u]: continue
        for v,w in G[u]:
            if d+w<D.get(v,1e18): D[v]=d+w; heapq.heappush(h,(d+w,v))
    return D
def branch(par,ch,num,near):
    P=lines(par,near); C=lines(ch,near); G=graph(C); 
    if not G: return print(ch,'no geom')
    pl=shapely.unary_union([shapely.LineString(c) for c in P])
    s=min(G,key=lambda k:pl.distance(shapely.Point(k))); D=dist(G,s); L=max(D.values())
    k=min(D,key=lambda k:abs(D[k]-num*10)); print(f'{ch} {num}: start {ll(*s)} parent-gap {pl.distance(shapely.Point(s)):.0f}m len {L:.0f} -> {ll(*k)} err {abs(D[k]-num*10):.0f}'); 
    for a in poi(ch,near)[:14]: print('    poi',a[0],ll(*a[1:]))
def main(road,num,near,R=6000):
    Q=poi(road,near,R); L=[shapely.LineString(c) for c in lines(road,near,R)]; U=shapely.unary_union(L)
    print(road,num,'len',round(U.length)); Q=[q for q in Q if U.distance(shapely.Point(q[1:]))<60]
    for a in sorted(Q,key=lambda q:abs(q[0]-num))[:12]: print('    poi',a[0],ll(*a[1:]))
if __name__=='__main__':
    branch('재반로','재반로270번길',5,xy(129.134,35.2015)); branch('무학로','무학로21번길',78,xy(129.1167,35.164)); branch('쇠미로','쇠미로129번길',100,xy(129.0588,35.2046))
    branch('황령대로','황령대로319번길',120,xy(129.0915,35.149)); branch('월드컵대로','월드컵대로145번길',48,xy(129.079,35.1838)); branch('장대골로','장대골로7번길',50,xy(129.112,35.1572)); branch('명지국제13로','명지국제13로가길',1,xy(128.922,35.1087)); branch('광안해변로','광안해변로295번길',54,xy(129.125,35.158))
    main('유엔로',127,xy(129.084,35.128)); main('수영로',455,xy(129.11,35.147)); main('중앙대로',627,xy(129.0588,35.1486)); main('중앙대로',1080,xy(129.0805,35.185)); main('APEC로',17,xy(129.134,35.168)); main('가락로',26,xy(128.885,35.228)); main('민락본동로',54,xy(129.128,35.158))
