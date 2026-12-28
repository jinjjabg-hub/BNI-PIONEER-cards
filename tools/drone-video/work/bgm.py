import numpy as np, json, wave
R=48000;P=json.load(open('../scene/path.json'));C=json.load(open('../scene/cam.json'))
off=(len(C['intro'])-24)/30;LIST=json.load(open('../scene/opt.json'))['list'];D=(len(C['intro'])-24+(len(C['main'])+180 if LIST else round((P['JE']+17)*30)))/30;N=int(D*R);rng=np.random.default_rng(3)
L=np.zeros(N+R*8);Rr=np.zeros(N+R*8);S=np.zeros(N+R*8) # S reverb send
hz=lambda m:440*2**((m-69)/12)
def add(x,t,pan=0,send=.3,g=1):
    i=int(t*R)
    if i<0 or i>=N: return
    x=x[:len(L)-i]*g;L[i:i+len(x)]+=x*np.sqrt((1-pan)/2);Rr[i:i+len(x)]+=x*np.sqrt((1+pan)/2);S[i:i+len(x)]+=x*send
def pluck(m,d=1.6,b=1):
    t=np.arange(int(d*R))/R;f=hz(m);x=sum(a*np.sin(2*np.pi*f*k*t)*np.exp(-t*(2.4+1.7*k)) for k,a in [(1,1),(2,.45*b),(3,.22*b),(4,.10*b),(6,.04*b)]);return x*np.minimum(1,t/.004)*np.minimum(1,(d-t)/.05)
def pad(m,d):
    t=np.arange(int(d*R))/R;f=hz(m);x=0
    for dt in(-.12,.0,.11):
        q=f*2**(dt/12);x=x+sum(np.sin(2*np.pi*q*k*t+k*dt*9)/k**1.9 for k in range(1,7))
    return x/3*np.minimum(1,t/.9)*np.minimum(1,(d-t)/1.1)
def kick():
    t=np.arange(int(.32*R))/R;return np.sin(2*np.pi*(46*t+22*(1-np.exp(-t*28))/14))*np.exp(-t*11)
def hat(d=.05):
    n=int(d*4*R);x=rng.standard_normal(n);x=np.diff(x,prepend=0);x=np.diff(x,prepend=0);return x*np.exp(-np.arange(n)/R/d)*.25
def clap():
    n=int(.2*R);x=rng.standard_normal(n);x=x-np.convolve(x,np.ones(24)/24,'same');return x*np.exp(-np.arange(n)/R/.05)
bpm=104;b=60/bpm;bar=4*b
prog=[(50,[62,66,69,73]),(47,[62,66,69,71]),(43,[62,67,71,74]),(45,[61,64,69,71])] # Dmaj7 Bm7 G A
mel=[[74,None,78,76,None,74,None,69],[71,None,74,None,78,None,76,74],[79,None,78,74,None,71,None,74],[76,None,73,None,69,None,71,73]]
nb=int(D/bar)+1;end=D-6.5;fin=off+P['JE'];K=kick();
for i in range(nb):
    t=i*bar;
    if t>end: break
    ro,ch=prog[i%4];sec=t/D;drum=t>=off+6 and t<fin+9;full=t>=off+18 and t<fin+9;br=(i//4)%8==5 # breather
    for k,m in enumerate(ch): add(pad(m-12 if k==0 else m,bar+1.0),t,(-.5,.4,-.2,.5)[k],.35,.050)
    for q in range(8):
        n=ch[[0,2,1,3,2,1,3,2][q]]+12;add(pluck(n,1.2,.6),t+q*b/2,(-.35,.35)[q%2],.45,.060 if drum else .075)
    if drum and not br:
        for q in(0,1,2,3): add(K,t+q*b,0,.02,.36 if full else .24)
        for q in range(8): add(hat(.045 if q%2 else .022),t+q*b/2,.15,.06,.10 if full else .06)
        if full: 
            for q in(1,3): add(clap(),t+q*b,0,.3,.10)
    if drum:
        for q,dn in((0,0),(1.5,0),(2.5,7),(3.5,12)): add(pluck(ro-12+dn,.8,.5),t+q*b,0,.03,.24)
    if full and (i//4)%2==1 or t<off+4:
        for q,m in enumerate(mel[i%4]):
            if m: add(pluck(m,1.9,.9),t+q*b/2,.1,.5,.105)
add(pad(50,6.5),end,0,.5,.09)
for k,m in enumerate([62,66,69,74,78]): add(pluck(m,5,.8),end+k*.09,(-.4,.4,0,-.2,.2)[k],.6,.12)
# soft chime each time a site card opens
prev=-9
for c in P['cards']:
    T=off+c['t0']-.5
    for k,m in enumerate((81,86)): add(pluck(m,1.6,.3),T+k*.09,.25,.7,.05)
n=int(2.4*R);tt=np.arange(n)/R;M=2**int(np.ceil(np.log2(len(S)+n)));FS_=np.fft.rfft(S,M);o=[]
for _ in(0,1):
    ir=rng.standard_normal(n)*np.exp(-tt/.55);ir=np.convolve(ir,np.ones(10)/10,'same');ir/=np.sqrt((ir**2).sum());o.append(np.fft.irfft(FS_*np.fft.rfft(ir,M),M)[:len(S)])
x=np.stack([L+o[0]*.5,Rr+o[1]*.5],1)[:N];x=np.tanh(x*1.3/np.percentile(np.abs(x),99.8)*.7)
f=np.ones(N);a=int(.8*R);f[:a]=np.linspace(0,1,a);z=int(2.2*R);f[-z:]=np.linspace(1,0,z)**1.4;x*=f[:,None];x*=.80/np.abs(x).max()
w=wave.open('bgm.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(R);w.writeframes((x*32767).astype('<i2').tobytes());w.close()
r=lambda a:20*np.log10(np.sqrt((a**2).mean())+1e-9);print('dur',N/R,'peak',np.abs(x).max(),'rms/10s',[round(r(x[i*R*10:(i+1)*R*10]),1) for i in range(int(D/10)+1)])
