from hgt import *
from scipy.spatial import cKDTree
A=shapely.area(G); mr=shapely.minimum_rotated_rectangle(G); 
def sides(q):
    c=shapely.get_coordinates(q)
    if len(c)<4: return (1,1)
    a=np.hypot(*(c[1]-c[0]));b=np.hypot(*(c[2]-c[1])); return max(a,b),max(min(a,b),.5)
LS=np.array([sides(q) for q in mr]); el=LS[:,0]/LS[:,1]; fill=A/(LS[:,0]*LS[:,1])
cl=np.array([(x or '') for x in b['class'].to_pylist()]); st=np.array([(x or '') for x in b['subtype'].to_pylist()])
known=np.isfinite(f)|np.isfinite(h); F=np.where(np.isfinite(f),f,h/3.2)
def heur():
    r=np.where(A<130,2.4,np.where(A<260,3.6,np.where(A<600,5.0,np.where(A<1500,5.5,3.5))))
    apt=(A>330)&(A<1800)&(el>1.9)&(LS[:,1]<24)&(LS[:,1]>9); r=np.where(apt,14,r)
    r=np.where(np.isin(cl,['apartments'])|((st=='residential')&(A>330)),np.maximum(r,15),r)
    r=np.where(np.isin(cl,['industrial','warehouse','factory','hangar','retail','supermarket','greenhouse','barn']),np.minimum(r,3),r)
    r=np.where(np.isin(cl,['school','university','college','kindergarten']),4.5,r); r=np.where(np.isin(cl,['roof','shed','garage','garages','carport']),1.3,r)
    return r
H0=heur(); X=np.c_[cen/260,np.log(np.maximum(A,5))*2.2,np.log(el)*2.0]; kI=np.where(known)[0]; tr=cKDTree(X[kI])
def knn(q,k,skip=False):
    d,j=tr.query(X[q],k=k+skip); 
    if skip: d,j=d[:,1:],j[:,1:]
    w=np.exp(-d**2/1.6); lf=np.log(F[kI[j]]); s=w.sum(1); return np.exp((w*lf).sum(1)/np.maximum(s,1e-9)),s
p,s=knn(kI,6,True); a=np.clip(s/1.5,0,1); est=np.exp(a*np.log(p)+(1-a)*np.log(H0[kI])); T_=F[kI]; m=A[kI]>60
for nm,e in [('heur',H0[kI]),('blend',est)]: print(nm,'corr(log) %.2f'%np.corrcoef(np.log(e[m]),np.log(T_[m]))[0,1],'median ratio err %.2f'%np.exp(np.median(np.abs(np.log(e[m]/T_[m])))))
if __name__=='__main__':
    p,s=knn(np.arange(len(G)),6); a=np.clip(s/1.5,0,1); E=np.exp(a*np.log(p)+(1-a)*np.log(H0)); rng=np.random.default_rng(1); E=E*np.exp(rng.normal(0,.13,len(E))); E=np.minimum(E,np.minimum(27,36000/np.maximum(A,50))); E=np.minimum(E,np.maximum(2,LS[:,1]*5/3.1)); mk=np.array(L(35.2150,129.1220)); E=np.where(np.hypot(*(cen-mk).T)<420,np.minimum(E,2.5),E)
    fl=np.where(np.isfinite(f),f,E); hh=np.where(np.isfinite(h),h,np.maximum(1,fl)*3.1+1); np.save('../data/hh.npy',hh.astype('f4')); print(np.percentile(hh,[5,50,90,99,100]),'known',known.sum(),len(G))
