"""ÁLEM 24's own sounds, made from nothing with numpy: the ticking intro, three music beds and the lift at the end. Nobody else owns any part of it."""
import numpy as np, wave
from numpy.fft import rfft, irfft, rfftfreq
SR=48000; rng=np.random.default_rng(24)
T=lambda d: np.arange(int(d*SR))/SR
hz=lambda n: 440*2**((n-69)/12)
def filt(x,lo=None,hi=None):
    f=rfftfreq(len(x),1/SR); g=np.ones_like(f)
    if hi: g/=np.sqrt(1+(f/hi)**6)
    if lo: g*=1/np.sqrt(1+(lo/np.maximum(f,1))**4)
    return irfft(rfft(x)*g,len(x))
def saw(n,d,det=.08):
    t=T(d); return sum(2*((hz(n+k)*t+rng.random())%1)-1 for k in (-det,0,det))/3
def env(d,a,r):
    t=T(d); return np.minimum(1,t/a)*np.minimum(1,(d-t)/r).clip(0)
def tick(hi=True):
    t=T(.09); x=rng.standard_normal(len(t))*np.exp(-t*260)+.8*np.sin(2*np.pi*(3100 if hi else 2300)*t)*np.exp(-t*120)+.35*np.sin(2*np.pi*(950 if hi else 720)*t)*np.exp(-t*70); return x*.5
def drum(deep=1.):
    t=T(1.4); f=48+95*np.exp(-t*26); x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*3.6*deep); return x+.25*filt(rng.standard_normal(len(t)),hi=1500)*np.exp(-t*24)
def hat(): t=T(.07); return filt(rng.standard_normal(len(t)),lo=7000)*np.exp(-t*70)
def pluck(n,d=1.1):
    t=T(d); return sum(np.sin(2*np.pi*hz(n)*k*t)/k**1.6*np.exp(-t*(3.2+k*1.5)) for k in (1,2,3,4,5))
def pad(notes,d,bright=1400,a=.5,r=.7): return filt(sum(saw(n,d) for n in notes)/len(notes),lo=90,hi=bright)*env(d,a,r)
def put(L,x,at,g=1.,pan=0.):
    i=int(at*SR); n=min(len(x),L.shape[1]-i)
    if n>0: L[0,i:i+n]+=x[:n]*g*(1-max(0,pan)); L[1,i:i+n]+=x[:n]*g*(1+min(0,pan))
def room(L,d=1.6,g=.22):
    n=int(d*SR); t=np.arange(n)/SR; out=L.copy()
    for c in (0,1):
        h=filt(rng.standard_normal(n)*np.exp(-t*4.2),lo=200,hi=5000); h/=np.sqrt((h**2).sum()); m=L.shape[1]+n; out[c]+=g*irfft(rfft(L[c],m)*rfft(h,m),m)[:L.shape[1]]
    return out
def save(L,f,peak=.9):
    L=np.tanh(L/np.abs(L).max()*1.25)/np.tanh(1.25)*peak; w=wave.open(f,'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((L.T*32767).astype('<i2').tobytes()); w.close()
# the intro: tick, tock, then the deep hit with the chord. D minor with an open fifth: serious and strong
I=np.zeros((2,int(3.6*SR))); put(I,tick(),0,1.1,-.2); put(I,tick(False),.42,1.1,.2)
sw=T(.42); put(I,filt(rng.standard_normal(len(sw)),lo=500,hi=6000)*(sw/.42)**3,.42,.18)
put(I,drum(),.84,1.5); put(I,pad([38,50,57,62,65,69],2.6,3200,.008,1.9),.84,1.1); put(I,pluck(74,2),.84,.35,.2); put(I,pluck(81,2),1.05,.28,-.2)
save(room(I),'intro.wav')
def bed(kind,bpm,chords,bars=8):
    b=60/bpm; L=np.zeros((2,int((bars*4*b+3)*SR)))
    for k in range(bars):
        c=chords[k%len(chords)]; at=k*4*b; up=kind=='up'
        put(L,pad([c[0]-12]+c,4*b+.7,{'calm':1100,'up':2000,'serious':750}[kind]),at,.62)
        put(L,filt(saw(c[0]-24,4*b,.03),hi=260)*env(4*b,.03,.2),at,.42)
        if kind!='serious':
            pat=[0,2,1,3,2,1,3,2] if up else [0,None,2,None,1,None,3,None]; n=c+[c[0]+12]
            for j,x in enumerate(pat):
                if x is not None: put(L,pluck(n[x]+12),at+j*b/2,.26 if up else .2,.35*(-1)**j)
        for j in range(4):
            put(L,tick(j%2==0),at+j*b,.10 if kind!='serious' else .16,.3*(-1)**j)      # the clock runs through all our music
            if up: put(L,drum(2.2)[:int(.5*SR)],at+j*b,.5); put(L,hat(),at+(j+.5)*b,.16,.2)
        if kind=='serious': put(L,drum(.8),at,.5)
        if kind=='calm': put(L,drum(1.6),at,.28)
    L=room(L,2.2,.3); n=int(bars*4*b*SR); L[:,:L.shape[1]-n]+=L[:,n:]; return L[:,:n]      # the tail goes to the start, so it can repeat without a gap
save(bed('calm',84,[[50,57,62,65],[46,53,58,62],[53,57,60,65],[48,55,60,64]]),'calm.wav')
save(bed('up',112,[[50,57,62,65],[46,53,58,62],[53,60,65,69],[48,55,60,64]]),'upbeat.wav')
save(bed('serious',64,[[50,53,57,62],[46,50,53,58],[43,50,55,58],[45,52,57,60]]),'serious.wav')
# the lift at the end: a short rise, then a bright F major chord and the two notes of the intro
E=np.zeros((2,int(5*SR))); t=T(.9); put(E,filt(rng.standard_normal(len(t)),lo=700,hi=8000)*(t/.9)**2.5,0,.22); put(E,drum(),.9,.9); put(E,pad([41,53,57,60,65,72],3.8,3600,.02,2.6),.9,1.0)
for j,n in enumerate((65,69,72,77,81)): put(E,pluck(n,2),.9+j*.11,.34,.4*(-1)**j)
save(room(E,2,.28),'lift.wav')
