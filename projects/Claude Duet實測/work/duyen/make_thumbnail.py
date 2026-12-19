# 用法：python3 make_thumbnail.py  → 輸出到上兩層資料夾的 縮圖A.jpg / 縮圖B.jpg（會覆寫這兩個檔）
import glob, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.dirname(os.path.dirname(HERE))
S=2; W,H=1280*S,720*S
PF=glob.glob('/System/Library/AssetsV2/com_apple_MobileAsset_Font8/*/AssetData/PingFang.ttc')
def font(z): return ImageFont.truetype(PF[0],int(z*S),index=10) if PF else ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',int(z*S))
Y=(255,214,0); WH=(255,255,255); RED=(229,32,40); DK=(17,20,38)
def grad(a,b):
    g=Image.new('RGB',(1,H)); 
    for y in range(H): g.putpixel((0,y),tuple(int(a[i]+(b[i]-a[i])*y/H) for i in range(3)))
    return g.resize((W,H)).convert('RGBA')
def sc(*v): return [x*S for x in v]
def shadow(im,layer,off=8,blur=10,op=170):
    a=layer.split()[3].point(lambda v:v*op//255)
    sh=Image.new('RGBA',im.size,(0,0,0,0)); sh.paste((0,0,0,255),(0,off*S),a)
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur*S))); im.alpha_composite(layer)
def L(): 
    l=Image.new('RGBA',(W,H),(0,0,0,0)); return l,ImageDraw.Draw(l)
def width(segs,z): return sum(font(z).getlength(t) for t,_ in segs)/S
def title(im,segs,x,y,z,center=False,stroke=12):
    if center: x=(1280-width(segs,z))/2
    l,d=L(); f=font(z)
    for p in (0,1):   # 先全部描邊再填色，描邊不會壓到隔壁字
        cx=x*S
        for t,c in segs:
            d.text((cx,y*S),t,font=f,fill=c if p else (0,0,0),stroke_width=0 if p else stroke*S,stroke_fill=(0,0,0),anchor='lm'); cx+=f.getlength(t)
    shadow(im,l)
def box(im,x0,y0,x1,y1,r,fill,tail=None,text=None,z=0,tc=DK):
    l,d=L(); d.rounded_rectangle(sc(x0,y0,x1,y1),r*S,fill=fill)
    if tail: d.polygon([v*S for v in tail],fill=fill)
    if text: d.text(((x0+x1)/2*S,(y0+y1)/2*S),text,font=font(z),fill=tc,anchor='mm')
    shadow(im,l)
def robot(im,cx,cy,k):
    l,d=L(); q=lambda *v:[(v[i]*k+(cx if i%2==0 else cy))*S for i in range(len(v))]
    d.line(q(0,-60,0,-92),fill=WH,width=int(9*k*S)); d.ellipse(q(-13,-112,13,-86),fill=Y)
    d.rounded_rectangle(q(-98,-25,98,30),18*k*S,fill=(120,150,190))
    d.rounded_rectangle(q(-82,-66,82,72),34*k*S,fill=WH)
    d.rounded_rectangle(q(-64,-42,64,40),24*k*S,fill=DK)
    for s in (-1,1): d.ellipse(q(s*30-13,-20,s*30+13,12),fill=(80,220,255))
    d.arc(q(-18,0,18,28),20,160,fill=(80,220,255),width=int(6*k*S))
    shadow(im,l)
def pill(im,x,y,z=40):
    t='Claude Duet 實測'; w=width([(t,0)],z)+56
    box(im,x,y,x+w,y+z*1.6,z*.8,(37,99,235),text=t,z=z,tc=WH)
def save(im,n):
    im=im.convert('RGB').resize((1280,720),Image.LANCZOS); p=f'{OUT}/{n}.jpg'; im.save(p,quality=93,subsampling=0)
    im.resize((168,94),Image.LANCZOS).save(f'{HERE}/{n}_168.png'); print(p,im.size,os.path.getsize(p)); return im

def A():
    im=grad((72,6,16),(14,8,24))
    title(im,[('信根本',WH),('沒寄',Y),('!',Y)],0,128,204,center=True)
    box(im,770,268,1220,408,66,(253,199,178),(1150,396,1200,380,1225,444),'都傳送了',92)
    robot(im,140,540,1.12)
    box(im,285,460,1150,620,66,WH,(310,504,310,569,256,552),'其實都還沒寄出去',96,RED)
    pill(im,56,300,50)
    return save(im,'縮圖A')

def envelope(im,cx,cy,w,ang):
    l,d=L(); h=w*.66; x0,y0,x1,y1=cx-w/2,cy-h/2,cx+w/2,cy+h/2
    d.rounded_rectangle(sc(x0,y0,x1,y1),16*S,fill=WH,outline=DK,width=6*S)
    d.line(sc(x0+8,y1-10,cx-w*.1,cy+4),fill=(150,165,190),width=6*S); d.line(sc(x1-8,y1-10,cx+w*.1,cy+4),fill=(150,165,190),width=6*S)
    d.polygon(sc(x0+6,y0+8,x1-6,y0+8,cx,cy+h*.16),fill=(255,226,120)); d.line(sc(x0+6,y0+8,cx,cy+h*.16,x1-6,y0+8),fill=DK,width=7*S,joint='curve')
    shadow(im,l.rotate(ang,Image.BICUBIC,center=(cx*S,cy*S)))
def B():
    im=grad((10,58,140),(8,14,44))
    pill(im,56,44,50)
    title(im,[('AI幫我',WH)],50,250,206)
    title(im,[('回信',Y)],50,480,256)
    # 日曆：22-25 為片中排好的四個行程
    l,d=L(); x0,y0,x1,y1=790,262,1226,560
    d.rounded_rectangle(sc(x0,y0,x1,y1),26*S,fill=WH)
    d.rounded_rectangle(sc(x0,y0,x1,y0+84),26*S,fill=RED); d.rectangle(sc(x0,y0+50,x1,y0+84),fill=RED)
    d.text(((x0+x1)/2*S,(y0+42)*S),'12月',font=font(54),fill=WH,anchor='mm')
    for i,n in enumerate((22,23,24,25)):
        a=x0+18+i*101; d.rounded_rectangle(sc(a,y0+104,a+97,y1-20),14*S,fill=(255,236,160))
        d.text(((a+48)*S,(y0+146)*S),str(n),font=font(56),fill=DK,anchor='mm')
        c,e=a+48,y0+222; d.line(sc(c-24,e,c-7,e+18,c+26,e-20),fill=(5,150,105),width=13*S,joint='curve')
    shadow(im,l)
    for a in ((1120,130,200,-10),(1010,126,200,6),(890,140,220,-6)): envelope(im,*a)
    robot(im,680,580,.95)
    return save(im,'縮圖B')
a,b=A(),B()
s=Image.new('RGB',(1280,1560),(128,128,128)); s.paste(a,(0,0)); s.paste(b,(0,720))
for i,t in enumerate((a,b)): s.paste(t.resize((168,94),Image.LANCZOS),(20+i*200,1453))
s.save(f'{HERE}/check.png')
