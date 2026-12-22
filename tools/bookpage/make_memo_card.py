"""End card for picture reels: 간호사의 메모 + 오늘의 한 문장, soft watercolor look.
make_card(cfg, bg_rgb) -> PIL image 1080x1920. cfg: title, author, memo [[line,..],[line,..]], quote [line,..]"""
import os, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
FD=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","fonts")
W,H=1080,1920
def make_card(cfg,bg,seed=1):
    rng=np.random.default_rng(seed); im=np.full((H,W,3),bg,np.float32)
    def noise(cell):
        return cv2.resize(rng.normal(0,1,(H//cell+2,W//cell+2)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)
    warp=noise(90)*9+noise(28)*4; tone=noise(120)*.05+noise(24)*.03
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    def wash(x0,y0,x1,y1,col,a,r=70):
        nonlocal im
        qx=np.abs(xx-(x0+x1)/2)-(x1-x0)/2+r; qy=np.abs(yy-(y0+y1)/2)-(y1-y0)/2+r
        dist=np.hypot(np.maximum(qx,0),np.maximum(qy,0))+np.minimum(np.maximum(qx,qy),0)-r+warp
        m=np.clip(.5-dist/5,0,1); edge=np.exp(-(dist+7)**2/90)*.16
        al=np.clip(m*(a+tone+edge),0,1)[...,None]; im=im*(1-al)+np.array(col,np.float32)*al
    G,P,Y=(178,196,140),(243,178,152),(247,212,130)
    wash(60,430,1020,1090,G,.42); wash(300,385,780,495,G,.95,55)
    wash(60,1200,1020,1640,P,.42); wash(300,1155,780,1265,Y,.95,55)
    img=Image.fromarray(np.clip(im,0,255).astype(np.uint8)); d=ImageDraw.Draw(img)
    F=lambda s:ImageFont.truetype(os.path.join(FD,"Jua-Regular.ttf"),s)
    ink=(48,38,30); sub=(122,104,84); T=lambda xy,s,z,c=ink:d.text(xy,s,font=F(z),fill=c,anchor="mm")
    def fit(ls,z,w=850):
        while max(F(z).getlength(l) for l in ls)>w: z-=2
        return z
    T((W/2,225),cfg["title"],fit([cfg["title"]],84,940)); T((W/2,310),cfg["author"],40,sub)
    T((W/2,440),"간호사의 메모",60); T((W/2,1210),"오늘의 한 문장",60)
    ls=cfg["memo"]; z=fit(sum(ls,[]),62); lh=z*1.4; gap=46
    y=800-(sum(len(m) for m in ls)*lh+gap*(len(ls)-1))/2+lh/2
    for k,m in enumerate(ls):
        for l in m: T((W/2,y),l,z); y+=lh
        if k<len(ls)-1:
            for dx in (-26,0,26): d.ellipse([W/2+dx-5,y-lh/2+gap/2-5,W/2+dx+5,y-lh/2+gap/2+5],fill=(150,165,110))
        y+=gap
    q=cfg["quote"]; z=fit(q,78); lh=z*1.35; y=1450-(len(q)-1)*lh/2
    for l in q: T((W/2,y),l,z); y+=lh
    d.text((W/2,1770),"@nurse_bookpage",font=ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc",30,index=1),fill=sub,anchor="mm")
    return img
