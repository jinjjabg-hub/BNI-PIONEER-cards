import json,math,numpy as np,shapely
from geo2 import *
from scipy.ndimage import map_coordinates,gaussian_filter1d,maximum_filter1d
from hgt import G,cen
FPS=30
hh=np.load('../data/hh.npy'); T=np.load('../data/T.npy'); hj=json.load(open('../scene/h.json'))
def ter(e,n):
    r=map_coordinates(T,[(hj['oy']-np.atleast_1d(n))/hj['px']-.5,(np.atleast_1d(e)-hj['ox'])/hj['px']-.5],order=1,mode='nearest'); return r if np.ndim(e) else float(r[0])
S=json.load(open('stops.json')); tree=shapely.STRtree(G); tall=np.where(hh>35)[0]; ttree=shapely.STRtree(G[tall])
for s in S:
    e,n=L(s['lat'],s['lon']); pt=shapely.Point(e,n); c=tree.query(pt.buffer(60)); c=[i for i in c if G[i].area>60]
    s['b']=int(min(c,key=lambda i:(round(G[i].distance(pt)),-G[i].area))) if c and s['x'] else -1
    if s['b']>=0 and G[s['b']].distance(pt)<45: q=G[s['b']].representative_point(); s['e'],s['nn'],s['h']=q.x,q.y,float(hh[s['b']])
    else: s['e'],s['nn'],s['h'],s['b']=e,n,8.0,-1
    c=tree.query(shapely.Point(s['e'],s['nn']).buffer(35)); s['top']=max([s['h']]+[float(hh[i]) for i in c if G[i].distance(shapely.Point(s['e'],s['nn']))<35])
    s['g']=float(ter(s['e'],s['nn']))
ix={s['n']:s for s in S}
sites=[['이소연'],['심학봉'],['정명수'],['이수민'],['정상현'],['김근우','문성우'],['이상호'],['이채홍'],['박진성'],['이다경','최소은'],['임춘식'],['조진성'],['윤민수','이해경'],['박지형'],['마루이'],['박병준'],['이화춘'],['이훈'],['홍정택'],['오예준'],['챕터']]
C=np.array([[np.mean([ix[k]['e'] for k in s]),np.mean([ix[k]['nn'] for k in s])] for s in sites]); N=len(sites)
u=lambda v:v/max(np.hypot(*v),1e-6)
CARD=4.3
# choose view headings that keep turning small (DP over 10-degree steps)
hd=[math.atan2(*(C[i+1]-C[i])) for i in range(N-1)]; Q_=np.radians(np.arange(0,360,10)); ad=lambda x:np.abs((x+np.pi)%(2*np.pi)-np.pi)
dev=lambda i:.42*((ad(Q_-hd[i-1])/1.2)**2 if i else 0)+.42*((ad(Q_-hd[i])/1.2)**2 if i<N-1 else 0)
cost=dev(0); bk=[]
for i in range(1,N):
    M=cost[:,None]+(ad(Q_[:,None]-Q_[None,:])/.8)**2; bk.append(M.argmin(0)); cost=M.min(0)+dev(i)+(6*ad(Q_-np.radians(-65))**2 if i==N-1 else 0)
j=int(cost.argmin()); TH=[Q_[j]]
for b_ in bk[::-1]: j=int(b_[j]); TH.append(Q_[j])
TH=TH[::-1]; print('headings',[round(math.degrees(x)) for x in TH])
keys=[]; t=1.6; tr=[]; py=None
hdg=lambda v:math.degrees(math.atan2(v[0],v[1]))
for i in range(N):
    f=np.array([math.sin(TH[i]),math.cos(TH[i])]); a=u(C[i]-C[i-1]) if i else f; b=u(C[i+1]-C[i]) if i<N-1 else f
    sd=np.array([-f[1],f[0]])*(1 if (a[0]*b[1]-a[1]*b[0])>0 else -1)*(-1 if i==0 else 1)
    k=len(sites[i]); d0,d1=(400,235) if k==1 else (520,255); D=CARD*k
    hs=max(ix[q]['h'] for q in sites[i]); g=max(ix[q]['g'] for q in sites[i]); zup=max(0,hs-30)*.75
    A=C[i]-f*d0-sd*60; B=C[i]-f*d1+sd*(45 if k==1 else 110)
    if i: d=np.hypot(*(A-prev)); dt=1.35+.86*math.sqrt(d/1000); ty=abs((hdg(C[i]-A)-py+180)%360-180); dt=max(dt,ty/27+.8); tr.append((t,t+dt,d,round(ty))); t+=dt
    keys.append(dict(t0=t,t1=t+D,A=A,B=B,za=g+185+zup,zb=g+165+zup,site=i)); t+=D; prev=B; py=hdg(C[i]-B)
JE=t; FIN=20.0; END=t+FIN; print('journey',round(t,1),'s total main',round(END,1))
# --- sample
n=int(END*FPS)+1; tt=np.arange(n)/FPS; pos=np.zeros((n,3)); 
def herm(p0,v0,p1,v1,s,dt):
    s=s[:,None]; return (2*s**3-3*s**2+1)*p0+(s**3-2*s**2+s)*dt*v0+(-2*s**3+3*s**2)*p1+(s**3-s**2)*dt*v1
vel=[(np.r_[k['B'],k['zb']]-np.r_[k['A'],k['za']])/(k['t1']-k['t0']) for k in keys]
for i,k in enumerate(keys):
    m=(tt>=k['t0'])&(tt<=k['t1']); s=((tt[m]-k['t0'])/(k['t1']-k['t0']))[:,None]; pos[m]=np.r_[k['A'],k['za']]*(1-s)+np.r_[k['B'],k['zb']]*s
    if i<N-1:
        q=keys[i+1]; m=(tt>k['t1'])&(tt<q['t0']); dt=q['t0']-k['t1']; s=(tt[m]-k['t1'])/dt
        pos[m]=herm(np.r_[k['B'],k['zb']],vel[i],np.r_[q['A'],q['za']],vel[i+1],s,dt); d=np.hypot(*(q['A']-k['B'])); pos[m,2]+=min(2600,.13*max(0,d-700))*(np.sin(np.pi*s)**2)
m=tt<keys[0]['t0']; pos[m]=np.r_[keys[0]['A'],keys[0]['za']]+vel[0]*(tt[m]-keys[0]['t0'])[:,None]*2.2
m=tt>JE; s=(tt[m]-JE); k=keys[-1]; p0=np.r_[k['B'],k['zb']]; e=np.clip(s/11.5,0,1); e=e*e*e*(e*(6*e-15)+10)
c0=np.array(L(35.071,129.072)); Pf=np.r_[c0,5200.]
q=p0+(Pf-p0)*e[:,None]; q[:,2]=p0[2]+(Pf[2]-p0[2])*e**.8; q+=(vel[-1]*.9)[None,:]*(1-np.exp(-s/.9))[:,None]*.9*(1-e[:,None]); q[:,0]+=np.clip(s-11.5,0,9)*0+ s*6; pos[m]=q
# clearance over terrain / buildings
mn=ter(pos[:,0],pos[:,1])+95
for j in range(0,n):
    c=ttree.query(shapely.Point(pos[j,0],pos[j,1]).buffer(75)); 
    if len(c): mn[j]=max(mn[j],float(ter(pos[j,0],pos[j,1]))+hh[tall[c]].max()+45)
need=np.maximum(0,mn-pos[:,2]); need=gaussian_filter1d(maximum_filter1d(need,45),14); pos[:,2]+=need
for a in range(3): pos[:,a]=gaussian_filter1d(pos[:,a],7,mode='nearest')
# --- aim
def look(p,q): d=q-p; return np.array([np.arctan2(d[...,0],d[...,1]),np.arctan2(d[...,2],np.hypot(d[...,0],d[...,1]))]).T
vec=lambda y,p:np.stack([np.sin(y)*np.cos(p),np.cos(y)*np.cos(p),np.sin(p)],-1)
aim=np.zeros((n,3)); sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
tgt=[]; cards=[]
for i,k in enumerate(keys):
    ks=sites[i]
    for j,q in enumerate(ks): cards.append(dict(name=q,t0=k['t0']+j*CARD,t1=k['t0']+(j+1)*CARD))
    P=np.array([[ix[q]['e'],ix[q]['nn'],ix[q]['g']+ix[q]['h']*.7] for q in ks]); w=sm((tt-k['t0']-CARD+.6)/1.2)[:,None] if len(ks)>1 else np.zeros((n,1)); tgt.append(P[0]*(1-w)+P[-1]*w)
fwd=np.gradient(pos,axis=0); hs=np.hypot(fwd[:,0],fwd[:,1]); 
nv=lambda v:v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9)
for i,k in enumerate(keys):
    m=(tt>=k['t0'])&(tt<=k['t1']); aim[m]=nv(tgt[i][m]-pos[m])
    if i<N-1:
        q=keys[i+1]; m=(tt>k['t1'])&(tt<q['t0']); s=(tt[m]-k['t1'])/(q['t0']-k['t1']); m0=np.where(tt<=k['t1'])[0][-1]; m1=np.where(tt>=q['t0'])[0][0]
        a0=nv((tgt[i][m0]-pos[m0])[None])[0]; a1=nv((tgt[i+1][m1]-pos[m1])[None])[0]; y0,y1=math.atan2(a0[0],a0[1]),math.atan2(a1[0],a1[1]); dy=(y1-y0+math.pi)%(2*math.pi)-math.pi
        d=np.hypot(*(q['A']-k['B'])); w=sm(s); yy=y0+dy*w; pm=-.40 if d>2500 else -.36; p0_,p1_=math.asin(a0[2]),math.asin(a1[2]); pp=p0_+(p1_-p0_)*w; bl=np.sin(np.pi*s)**2*.85; pp=pp*(1-bl)+pm*bl
        aim[m]=vec(yy,pp)
m=tt<keys[0]['t0']; aim[m]=nv(tgt[0][m]-pos[m])
m=tt>JE; s=sm((tt[m]-JE)/9)[:,None]; far=np.array([*L(35.205,129.074),0.]); aim[m]=nv((tgt[-1][m]*(1-s)+far*s)-pos[m])
yaw=np.unwrap(np.arctan2(aim[:,0],aim[:,1])); pit=np.arcsin(aim[:,2]); 
yaw=gaussian_filter1d(yaw,11,mode='nearest'); pit=gaussian_filter1d(pit,11,mode='nearest')
rate=np.abs(np.gradient(yaw))*FPS*57.3; print('max yaw rate deg/s',rate.max().round(),'at',tt[rate.argmax()].round(1)); 
roll=gaussian_filter1d(np.gradient(yaw)*FPS,14,mode='nearest')*.10
OFF=np.radians(7.5)  # target sits right of the text column
out=dict(fps=FPS,stops=S,sites=sites,cards=cards,keys=[dict(t0=k['t0'],t1=k['t1']) for k in keys])
yaw=yaw-.152*(1-sm((tt-JE-1)/6))
cam=np.c_[pos[:,0],pos[:,2],-pos[:,1],yaw,pit,np.clip(roll,-.12,.12)]
ni=int(7.6*FPS); si=np.arange(ni)/FPS/7.6; ea=si*si*(3-2*si)*.75+si*.25
a=np.array([*L(35.1352,129.1420),75.]); b=np.array([*L(35.1415,129.1345),190.]); pi_=a+(b-a)*ea[:,None]; tg=np.array([*L(35.1500,129.1238),45.]); ai=nv(tg-pi_)
cam_i=np.c_[pi_[:,0],pi_[:,2],-pi_[:,1],np.arctan2(ai[:,0],ai[:,1]),np.arcsin(ai[:,2]),np.zeros(ni)]
json.dump(dict(intro=cam_i.round(5).tolist(),main=cam.round(5).tolist()),open('../scene/cam.json','w'))
out['JE']=JE; out['END']=END
for q_ in S:
    if q_['b']>=0:
        gg=G[q_['b']]; gg=gg if gg.geom_type=='Polygon' else max(gg.geoms,key=lambda z:z.area); q_['poly']=[[round(x,2),round(y,2)] for x,y in list(gg.exterior.coords)[:-1]]
print('segs',[(round(x[0],1),round(x[1]-x[0],1),round(x[2]),x[3]) for x in tr]); json.dump(out,open('../scene/path.json','w'),ensure_ascii=False)
for i,k in enumerate(keys): m=int((k['t0']+k['t1'])/2*FPS); print(sites[i],round(k['t0'],1),'alt',round(pos[m,2]-float(ter(pos[m,0],pos[m,1]))),'pitch',round(np.degrees(pit[m])),'bldg h',[round(ix[q]['h']) for q in sites[i]])
if __name__=='__main__': pass
