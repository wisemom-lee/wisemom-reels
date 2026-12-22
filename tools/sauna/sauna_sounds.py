"""Instrument and bathhouse sounds for 오늘도 사우나 songs (all synthesized, original)."""
import numpy as np
from scipy.signal import lfilter, butter, fftconvolve
SR=44100; rng=np.random.default_rng(7); f=lambda n:440*2**((n-69)/12)
def T(l): return np.arange(int(l*SR))/SR
def marimba(n,l=1.0):
    t=T(l); w=2*np.pi*f(n)*t
    return (np.sin(w)*np.exp(-t*6)+.28*np.sin(3.93*w)*np.exp(-t*16)+.08*np.sin(9.2*w)*np.exp(-t*40))*np.minimum(1,t/.002)
def pluck(n,l=2.0,soft=.5,bend=0):
    P=SR/f(n); N=int(P-.5); m=int(l*SR*1.05); x=np.zeros(m)
    b=rng.uniform(-1,1,N); b=lfilter([1-soft],[1,-soft],b); x[:N]=b-b.mean()
    a=np.zeros(N+2); a[0]=1; a[N]=a[N+1]=-.4985
    y=lfilter([1],a,x); t=T(l); r=(N+.5)/P*(1+bend*np.exp(-t*9)*np.sin(2*np.pi*5.5*t))
    y=np.interp(np.cumsum(r),np.arange(m),y); y/=np.abs(y).max()+1e-9
    return y*np.exp(-t*1.2)*np.minimum(1,(l-t)/.05)
def keys(n,l=2.2):
    t=T(l); w=2*np.pi*f(n)*t
    return np.sin(w+.9*np.exp(-t*4)*np.sin(w)+.12*np.exp(-t*20)*np.sin(14*w))*np.exp(-t*1.7)*np.minimum(1,t/.008)*(1+.12*np.sin(2*np.pi*4.5*t))*np.minimum(1,(l-t)/.05)
def bell(n,l=2.2):
    t=T(l); w=2*np.pi*f(n)*t; return (np.sin(w)+.3*np.sin(2.76*w)*np.exp(-t*5))*np.exp(-t*2.6)*np.minimum(1,t/.003)
def bass(n,l=.7):
    t=T(l); w=2*np.pi*f(n)*t; return (np.sin(w)+.25*np.sin(2*w))*np.exp(-t*3)*np.minimum(1,t/.01)*np.minimum(1,(l-t)/.05)
def drop(p=1.):   # water drop: quick upward chirp
    t=T(.16); fr=(520+1500*(t/.16)**1.6)*p; return np.sin(2*np.pi*np.cumsum(fr)/SR)*np.exp(-t*26)*np.minimum(1,t/.004)
def wood(p=1.):   # wooden basin knock
    t=T(.14); return (np.sin(2*np.pi*430*p*t)+.5*np.sin(2*np.pi*1010*p*t))*np.exp(-t*42)
def drum(p=1.):
    t=T(.45); return np.sin(2*np.pi*np.cumsum(70*p+50*np.exp(-t*30))/SR)*np.exp(-t*8)
_hp=butter(2,6000/(SR/2),"high")
def shake(): t=T(.07); return lfilter(*_hp,rng.normal(0,.5,len(t)))*np.exp(-t*50)*np.minimum(1,t/.01)

def whistle(n,l):
    t=T(l); vib=1+.006*np.sin(2*np.pi*5.5*t)*np.minimum(1,t/.25); scoop=1-.03*np.exp(-t*45)
    ph=2*np.pi*np.cumsum(f(n)*vib*scoop)/SR
    return (np.sin(ph)+.12*np.sin(2*ph))*np.minimum(1,t/.025)*np.minimum(1,(l-t)/.05)
def _noise(l,lo,hi): return lfilter(*butter(2,[lo/(SR/2),hi/(SR/2)],"band"),rng.normal(0,1,int(l*SR)))
def splash():   # 풍덩
    t=T(.55); fr=170+520*np.exp(-t*3)*(t/.55)**.6*2
    p=np.sin(2*np.pi*np.cumsum(fr)/SR)*np.exp(-t*9)*np.minimum(1,t/.006); n=_noise(.55,900,5000)
    return .8*p+.7*n*np.exp(-((t-.09)/.09)**2)+.3*n*np.exp(-t*7)
def scrub(up=1): # 쓱 / 싹
    t=T(.17); n=_noise(.17,1800 if up else 2800,5200 if up else 8000); return 1.6*n*np.sin(np.pi*t/.17)**1.3*(1+.5*np.sin(2*np.pi*70*t))
def squeak(up=1): # 뽀득
    t=T(.13); fr=900+(700 if up else -250)*t/.13; ph=2*np.pi*np.cumsum(fr*(1+.03*np.sin(2*np.pi*60*t)))/SR
    return (np.sin(ph)+.4*np.sin(2*ph))*np.sin(np.pi*t/.13)
def clap():
    t=T(.15); n=_noise(.15,900,3800); return n*(np.exp(-t*45)+.6*np.exp(-np.abs(t-.012)*300))*1.3
