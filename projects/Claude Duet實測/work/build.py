import subprocess,glob,os,re
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageFont
ff=open("ff.txt").read().strip(); d=os.path.expanduser("~/Desktop/")
A=glob.glob(d+"*2026-12-19*1.08.57.mov")[0];B=glob.glob(d+"*2026-12-19*1.16.51.mov")[0]
W,H,PH=1920,1080,930
def card(name,title,rows):
    i=Image.new("RGB",(W,PH),(16,20,44)); dr=ImageDraw.Draw(i)
    F=lambda s:ImageFont.truetype("/System/Library/Fonts/STHeiti Medium.ttc",s)
    dr.text((W/2,210),title,font=F(96),fill=(255,190,90),anchor="mm")
    for k,r in enumerate(rows): dr.text((W/2,400+k*130),r,font=F(64),fill="white",anchor="mm")
    i.save(name)
card("c_intro.png","Claude Duet 實測",["看信、草擬回覆、排行程","測試信件為模擬內容"])
card("c_sum.png","實測結論",["優點：不確定會先問，會檢查寄件備份","缺點：第一次寄信沒有成功","重要信件，要自己確認有沒有寄到"])
card("c_end.png","AI 宇航員 Josh",["按讚、訂閱、分享、開啟小鈴鐺"])
C=(900,1560)
# (source,start,end|None=freeze,(x,y,w,h),masks[(x,y,w,h)],lines)
drafts=[(990,688,500,48),(2025,722,420,50),(990,1132,90,48),(1915,1208,90,48)]
S=[
(A,226,236,(900,950,1560,756),[],["我請 AI 幫我寄三封信，也按了傳送","結果它跟我說：三封其實都還沒寄出去"]),
(A,86,96,(900,960,1560,756),[],["我還不小心打出一串亂碼","它居然也看得懂！"]),
("c_intro.png",0,None,None,[],["我是 AI 宇航員 Josh","今天第一手實測 Claude Duet","它能幫你看信、草擬回覆、排行程","要付費方案才能用，我用的是 Pro"]),
(A,4.5,14,(900,1040,1560,756),[],["我準備了三封模擬的鍋貼店信件","叫貨、訂位，還有瓦斯費","我請它草擬回覆，再把時間排進日曆","最重要的一句：不確定的地方先問我"]),
(A,20,28,(900,925,1560,756),[(1005,1390,1185,42)],["它讀完三封信，先幫我整理重點","高麗菜漲五塊、十二個人要聚餐","瓦斯費三千二，期限也抓出來了","然後它沒有亂答，反過來問我五件事","有沒有位子、收不收訂金，信裡沒寫","它就先問清楚"]),
(A,61,79,(900,1046,1560,756),[(1005,1040,1185,44)],["我開始回答，結果第三題沒切輸入法","「可以」打成了 dk3u3"]),
(A,86,96,(900,960,1560,756),[],["它說：我當成注音打的「可以」","真的猜對了！","還提醒我，有兩題沒回答"]),
(A,100,143,(900,1046,1560,756),[],["我補上答案：有位子，也有素食鍋貼","不用訂金，瓦斯也有人收"]),
(A,150,169,(900,500,1560,756),drafts,["三封回覆草稿就出來了","叫貨這封，數量、漲價、時間都寫對","訂位這封，也回答了素食的問題"]),
(A,150,169,(900,960,1560,756),[(1420,1445,320,48),drafts[2],drafts[3]],["瓦斯這封，它還特別提醒我","裡面寫了 12 月 25 號前付款","不想先答應，可以直接改"]),
(A,205.5,None,(900,600,1560,756),[(930,722,190,50),(1552,722,508,50),(1545,1165,90,48)],["看過沒問題，三封我都按了傳送"]),
(A,215,223,(900,1046,1560,756),[],["然後跟它說：都傳送了","它沒有直接相信我，自己去查"]),
(A,226,236,(900,950,1560,756),[],["它查了寄件備份，三封都沒寄出去","一封寄送出錯，一封在權限確認時被拒絕","所以它先停下來，問我要不要重試","它沒有假裝完成，而是老實跟我說"]),
(A,245,264,(900,1046,1560,756),[],["我選了「再試一次寄出」"]),
(A,271,279,(900,1046,1560,756),[(1170,1588,360,48)],["這次，三封都寄出了"]),
(A,301,None,(570,419,1850,240),[],["打開收件匣確認，三封回覆都收到了"]),
(A,307,None,(220,800,2060,998),[(225,1424,100,50)],["點開叫貨這封，內容跟草稿一樣"]),
(B,26,None,(440,950,1700,823),[],["再來看日曆，四個行程都排好了","22 號到貨、23 號聚餐","24 號送瓦斯、25 號付款期限"]),
(B,28.0,None,(440,650,1700,823),[(1735,700,340,64)],["連瓦斯費三千二，都幫我寫在標題上"]),
("c_sum.png",0,None,None,[],["實測下來，優點是不確定會先問","說寄好了，它也會自己再檢查","缺點是第一次寄信沒有成功","所以重要的信，還是要自己確認","很適合每天要回信的小店家","還有文書工作者"]),
("c_end.png",0,None,None,[],["喜歡這支影片的話，別忘了按讚、訂閱","分享，並開啟小鈴鐺","接收第一手 AI 工具實測！"]),
]
def dur(l):
    n=len(re.findall(r"[\u4e00-\u9fff]",l))+1.0*len(re.findall(r"\d",l))+1.6*len(re.findall(r"[A-Za-z]{2,}",re.sub("dk3u3","",l)))+(5 if "dk3u3" in l else 0)
    return round(max(1.6,n/4.4+0.5),2)
subs=[];t=0;jobs=[]
for k,(src,a,b,crop,m,ls) in enumerate(S):
    D=0
    for l in ls: x=dur(l); subs.append((t,t+x,l,k)); t+=x; D+=x
    D=round(D,2); out=f"seg{k:02d}.mp4"
    vf=[f"drawbox={x}:{y}:{w}:{h}:color=0xC9CDD6:t=fill" for x,y,w,h in m]
    if crop: vf.append("crop=%d:%d:%d:%d"%(crop[2],crop[3],crop[0],crop[1]))
    vf.append(f"scale={W}:{PH}:force_original_aspect_ratio=decrease:flags=lanczos,pad={W}:{PH}:(ow-iw)/2:(oh-ih)/2:color=white")
    if b is None:
        if crop:
            p=f"fr{k}.png"; subprocess.run([ff,"-v","error","-y","-ss",str(a),"-i",src,"-frames:v","1",p],check=True); src=p
        inp=["-loop","1","-framerate","30","-t",str(D),"-i",src]
    else:
        inp=["-ss",str(a),"-t",str(b-a),"-i",src]; vf.append(f"setpts=(PTS-STARTPTS)*{D/(b-a):.5f},fps=30,tpad=stop_mode=clone:stop_duration=2")
    vf.append(f"pad={W}:{H}:0:0:color=0x10142C,setsar=1,format=yuv420p")
    jobs.append([ff,"-v","error","-y",*inp,"-vf",",".join(vf),"-an","-t",str(D),"-r","30","-c:v","libx264","-threads","3","-preset","veryfast","-crf","18",out])
with ThreadPoolExecutor(3) as ex: list(ex.map(lambda j:subprocess.run(j,check=True),jobs))
open("list.txt","w").write("".join(f"file 'seg{k:02d}.mp4'\n" for k in range(len(S))))
def ts(x,c=","): ms=round(x*1000); return f"{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d}{c}{ms%1000:03d}"
open("../字幕.srt","w").write("".join(f"{i}\n{ts(a)} --> {ts(b)}\n{l}\n\n" for i,(a,b,l,_) in enumerate(subs,1)))
asst=lambda x:f"{int(x//3600)}:{int(x//60%60):02d}:{x%60:05.2f}"
open("s.ass","w").write(f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\n\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV\nStyle: D,Heiti TC,68,&H00FFFFFF,&H00000000,&H00000000,-1,1,2,0,2,40,40,38\n\n[Events]\nFormat: Layer,Start,End,Style,Text\n"+"".join(f"Dialogue: 0,{asst(a)},{asst(b)},D,{l}\n" for a,b,l,_ in subs))
subprocess.run([ff,"-v","error","-y","-f","concat","-safe","0","-i","list.txt","-vf","ass=s.ass:fontsdir=/System/Library/Fonts","-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p","-movflags","+faststart","../Duet配音練習版.mp4"],check=True)
md="# Claude Duet 實測：旁白稿\n\n總長約 %d 分 %d 秒。對著「Duet配音練習版.mp4」的字幕念，每段時間如下。\n"%(t//60,t%60)
cur=None
for a,b,l,k in subs:
    if k!=cur: md+=f"\n**{int(a//60)}:{int(a%60):02d}**\n\n"; cur=k
    md+=l+"  \n"
open("../旁白稿.md","w").write(md)
# check sheet: middle of every segment
fr=[];st={}
for a,b,l,k in subs: st.setdefault(k,[a,b])[1]=b
for k,(a,b) in st.items():
    for q in (.12,.9):
        p="_c.jpg";subprocess.run([ff,"-v","error","-y","-ss",f"{a+(b-a)*q:.2f}","-i","../Duet配音練習版.mp4","-frames:v","1","-vf","scale=800:-1",p],check=True);fr.append(Image.open(p).convert("RGB").copy())
w,h=fr[0].size
for n in range(0,len(fr),12):
    g=fr[n:n+12]; s=Image.new("RGB",(w*3,h*4))
    for j,i in enumerate(g): s.paste(i,(j%3*w,j//3*h))
    s.save(f"chk{n//12}.jpg",quality=88)
print("total",round(t,1),"last sub",subs[-1][1])

fr=[]
for k,(a,b) in st.items():
    if not S[k][4] : continue
    n=max(2,int((b-a)/1.5))
    for q in range(n+1):
        x=min(b-.05,a+.03+(b-a)*q/n); subprocess.run([ff,"-v","error","-y","-ss",f"{x:.2f}","-i","../Duet配音練習版.mp4","-frames:v","1","-vf","scale=560:-1","_c.jpg"],check=True); fr.append(Image.open("_c.jpg").convert("RGB").copy())
for nm in ("c_intro.png","c_end.png"): fr.append(Image.open(nm).resize(fr[0].size))
w,h=fr[0].size; s=Image.new("RGB",(w*6,h*-(-len(fr)//6)))
for j,i in enumerate(fr): s.paste(i,(j%6*w,j//6*h))
s.save("mask.jpg",quality=88); print(len(fr),"mask frames")
