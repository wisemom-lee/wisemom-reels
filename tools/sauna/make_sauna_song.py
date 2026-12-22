"""'때 빼고 광내고' 목욕 노래 (original melody + lyrics). Usage: python3 make_sauna_song.py OUT_PREFIX [full|short]
Writes OUT_PREFIX.wav and OUT_PREFIX.mp4 (sing-along lyrics). full=3 verses, short=1 verse + ending."""
import sys,os,wave,subprocess,numpy as np,cv2
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from sauna_sounds import *
from PIL import Image,ImageDraw,ImageFont
out=sys.argv[1]; kind=sys.argv[2] if len(sys.argv)>2 else "full"
e=60/138/2; bar=8*e; T0=.12
HOOK=("때 빼고 광내고",[0,1,2,4,5,6],[67,69,72,76,74,72],[1,1,2,1,1,2])
def verse(a,line,k,fx): # (lyric, positions, notes, lengths), key shift, sound effect, chord
    return [((a[:2]+" "+a[2:],[0,1,2,3],[64,67,64,67],[1,1,1,1]),k,fx,0),(HOOK,k,None,5),
            ((line,[0,1,2,4,5],[69,69,72,69,67],[1,1,1,1,2]),k,fx+"2",9),(HOOK,k,None,0)]
V=[verse("풍덩풍덩","걱정도 풍덩",0,"splash"),verse("쓱싹쓱싹","피로도 쓱싹",2,"scrub"),verse("뽀득뽀득","마음도 뽀득",4,"squeak")]
END=[(("개운하다 목욕 끝",[0,1,2,3,4,5,6],[69,69,72,72,74,74,76],[1,1,1,1,1,1,2]),0,None,7),(HOOK,0,None,0)]
INTRO=[(("가자 가자 목욕 가자",[0,1,2,3,4,5,6,7],[67,67,64,64,67,69,67,64],[1]*8),0,None,0),(HOOK,0,None,0)]
sh=4 if kind=="full" else 0
bars=INTRO+(sum(V,[]) if kind=="full" else V[0])+[(l,sh,x,c) for l,_,x,c in END]
dur=T0+len(bars)*bar+1.3
mix=np.zeros(int((dur+2)*SR)); wet=mix.copy()
def add(s,t,v,w=.25):
    i=int(max(t,0)*SR); s=s[:len(mix)-i]; mix[i:i+len(s)]+=s*v; wet[i:i+len(s)]+=s*v*w
TRI={0:[60,64,67],5:[60,65,69],9:[60,64,69],7:[59,62,67]}
events=[]
for b,((ly,ps,ns,ls),k,fx,ch) in enumerate(bars):
    t=T0+b*bar; events.append((t,ly,[t+p*e for p in ps],(3 if b<2 or b>=len(bars)-2 else (b-2)//4),ly==HOOK[0]))
    for p,n,l in zip(ps,ns,ls):
        add(whistle(n+k+12,l*e*.92),t+p*e,.15,.5); add(marimba(n+k+12),t+p*e,.34,.3); add(marimba(n+k),t+p*e,.12,.2)
    r=36+ch+k-(12 if ch>7 else 0)+(0 if ch else 0)
    for p,q in ((0,0),(1,12),(2,0),(3,12),(4,7),(5,12),(6,7),(7,12)): add(bass(r+q+(12 if r<36 else 0)-(12 if q==12 and r>=43 else 0),.24),t+p*e,.32 if p%2 else .26,.03)
    for p in (1,3,5,7):
        for j,n in enumerate(TRI[ch]): add(pluck(n+k+(12 if b>1 and p in(3,7) else 0),.25,.45),t+p*e+j*.005,.095,.2)
    for p in range(16): add(shake(),t+p*e/2,(.05,.04,.13,.05)[p%4],.1)
    for p in (0,2,4,6): add(drum(),t+p*e,.38,.03)
    for p in (2,6): add(clap(),t+p*e,.26,.35)
    if b%4==1 or b==len(bars)-2:
        for q,z in enumerate((.8,.95,1.1,1.3)): add(wood(z),t+(6+q*.5)*e,.20+.05*q,.3)
    if ly==HOOK[0]: add(clap(),t+3*e,.30,.4); add(clap(),t+7*e,.34,.4); [add(bell(n+k+24,.9),t+p*e,.05,.6) for p,n in zip(ps,ns)]
    for q in ([4,6] if fx and not fx.endswith("2") else [7] if fx else []):
        x=(fx or "").rstrip("2")
        if x=="splash": add(splash(),t+q*e,.30,.4)
        if x=="scrub": add(scrub(1),t+q*e,.30); add(scrub(0),t+(q+.55 if q==7 else q+1)*e,.30)
        if x=="squeak": add(squeak(1),t+q*e,.14); add(squeak(0),t+(q+.55 if q==7 else q+1)*e,.14)
t=T0+len(bars)*bar
for j,n in enumerate([36,48,60,64,67,72]): add(pluck(n+sh,1.4,.5),t+j*.02,.12,.5)
add(drum(),t,.35); add(wood(),t+2*e,.3,.4); add(wood(1.25),t+3*e,.34,.5)
def room(s):
    L=int(.9*SR); r=np.random.default_rng(s).normal(0,1,L)*np.exp(-np.arange(L)/SR*6.5); r=lfilter(*butter(1,5000/(SR/2)),r); r/=np.sqrt((r**2).sum()); return fftconvolve(wet,r)[:len(mix)]
st=np.tanh(np.stack([mix+.5*room(1),mix+.5*room(2)],1)[:int(dur*SR)]*1.3); n=int(.3*SR); st[-n:]*=np.linspace(1,0,n)[:,None]; st*=.75/np.abs(st).max()
with wave.open(out+".wav","wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st*32767).astype("<i2").tobytes())
# ---------- sing-along video
W,H=1080,1920; FD=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","fonts")
F=lambda s:ImageFont.truetype(os.path.join(FD,"Jua-Regular.ttf"),s)
SD=[(226,72,66),(247,190,60),(74,150,98),(58,110,176),(240,150,170)]; ACC=[(58,120,186),(214,74,66),(52,140,92),(214,74,66)]; INK=(58,44,36)
def base():
    im=Image.new("RGB",(W*2,H*2),(253,249,240)); d=ImageDraw.Draw(im)
    for y in (0,H*2-120):
        for i in range(18): d.rectangle([i*120,y,i*120+119,y+119],fill=SD[i%5])
    # wooden basin with bubbles
    for x,y,r in ((760,2690,90),(920,2630,120),(1110,2650,140),(1300,2630,110),(1430,2700,85),(1010,2720,110),(1220,2730,110)): d.ellipse([x-r,y-r,x+r,y+r],fill=(255,255,255),outline=(196,220,232),width=7)
    d.polygon([(610,2760),(1550,2760),(1460,3180),(700,3180)],fill=(214,164,108)); d.ellipse([700,3130,1460,3230],fill=(214,164,108))
    for x in (780,930,1080,1230,1380): d.line([x+(x-1080)*.12,2770,x-(x-1080)*.04,3215],fill=(188,136,84),width=6)
    d.rounded_rectangle([590,2735,1570,2800],32,fill=(232,186,130)); 
    for y,c in ((2880,SD[0]),(2912,SD[1]),(2944,SD[2]),(2976,SD[3])):
        u=(y-2760)/420*90; d.rectangle([610+u,y,1550-u,y+31],fill=c)
    for x in (960,1200): d.ellipse([x-20,3050,x+20,3090],fill=INK)
    d.arc([1030,3040,1130,3120],20,160,fill=INK,width=12)
    for x in (890,1270): d.ellipse([x-38,3085,x+38,3125],fill=(240,150,140))
    d.text((W,3560),"@sauna.unni",font=F(62),fill=(150,128,108),anchor="mm")
    d.text((W,330),"♨",font=F(1),fill=(253,249,240),anchor="mm")
    return im.resize((W,H),Image.LANCZOS)
B=base(); B_BGR=cv2.cvtColor(np.asarray(B),cv2.COLOR_RGB2BGR)
def layout(ly,size=150):
    while F(size).getlength(ly)>960: size-=4
    x=W/2-F(size).getlength(ly)/2; c=[]
    for i,ch in enumerate(ly):
        x0=x+F(size).getlength(ly[:i]); 
        if ch!=" ": c.append((ch,x0,x0+F(size).getlength(ch)))
    return size,c
cache={}
def frame_img(i,on):
    if (i,on) not in cache:
        cache.clear(); t,ly,ts,v,hk=events[i]; im=B.copy(); d=ImageDraw.Draw(im); s,c=layout(ly)
        for j,(ch,x0,x1) in enumerate(c): d.text((x0,860),ch,font=F(s),fill=ACC[v] if j<on else (206,194,180),anchor="lm")
        if i+1<len(events):
            d.text((W/2,1060),events[i+1][1],font=F(66),fill=(196,182,166),anchor="mm")
        cache[(i,on)]=(cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2BGR),[(a+b)/2 for _,a,b in c])
    return cache[(i,on)]
FPS=30; p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r","30","-i","-","-i",out+".wav","-af","loudnorm=I=-15:TP=-1.5","-ar","44100","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart",out+".mp4"],stdin=subprocess.PIPE)
for n in range(int(dur*FPS)):
    t=n/FPS; i=max([0]+[j for j,ev in enumerate(events) if ev[0]-.03<=t]); ts=events[i][2]; on=sum(t>=x-.02 for x in ts); on=max(on,1)
    img,xs=frame_img(i,on); img=img.copy()
    j=on-1; nx=ts[j+1] if j+1<len(ts) else ts[j]+2*e; u=min(max((t-ts[j])/(nx-ts[j]),0),1); x=xs[j]+((xs[j+1] if j+1<len(xs) else xs[j])-xs[j])*u; y=730-90*4*u*(1-u)
    c=(int(x*16),int(y*16)); cv2.circle(img,c,38*16,(250,236,214),-1,cv2.LINE_AA,4); cv2.circle(img,c,38*16,(200,170,120),4,cv2.LINE_AA,4); cv2.circle(img,(c[0]-13*16,c[1]-13*16),8*16,(255,255,255),-1,cv2.LINE_AA,4)
    hop=int(26*abs(np.cos(np.pi*(t-T0)/(2*e)))) if T0<t<T0+len(bars)*bar else 0  # basin dances on the beat
    if hop: k0=B_BGR[1210:1640].copy(); img[1210-hop:1640-hop]=k0; img[1640-hop:1640]=B_BGR[1640:1641]
    for q in range(9):  # rising bubbles
        ph=(t*.16+q*.111)%1; bx=170+q*93+22*np.sin(t*1.3+q); by=1300-ph*160 if False else 1330-ph*190; r=int((9+q%4*5)*(1-ph*.4)); cv2.circle(img,(int(bx*16),int(by*16)),r*16,(214,196,168),3,cv2.LINE_AA,4)
    p.stdin.write(img.tobytes())
p.stdin.close(); p.wait(); print(out,round(dur,2))
