# 剪輯三版：依 Josh Chen 1246 審核改開頭與版面
# 用法：python3 剪輯腳本_build_cut_v3.py <工作資料夾> preview|full [行號,行號]
# - 開頭 0–3.1 秒改成成果快閃（首屏→數據卡→時間軸→測驗）
# - 網站裁切改窄（約 1220×938，寬高比 1.3），用慢速橫移代替定格
# - 字幕上移到 y≈1250–1430（底邊不超過 1450），左上小字移到 y=312
# - 第 13 句在原始畫面座標遮掉答案；結尾只留一個 CTA，最後 0.27 秒接回首屏
import subprocess, sys, os, re, math
FF="/opt/anaconda3/lib/python3.11/site-packages/imageio_ffmpeg/binaries/ffmpeg-macos-x86_64-v9.0.2"
D="/Users/apple/Desktop/AI宇航員Josh/Gemini Notebook論文網站"
S=sys.argv[1]; MODE=sys.argv[2]
W=os.path.join(S,"cut3"); os.makedirs(W,exist_ok=True)
R1="/Users/apple/Desktop/螢幕錄影 2026-12-05 下午2.14.37.mov"; R2="/Users/apple/Desktop/螢幕錄影 2026-12-05 下午2.26.17.mov"
FONT="/System/Library/Fonts/STHeiti Medium.ttc"
FPS=30; TOTAL=52.70
FG_TOP=380; FG_W=1080; FG_H=830      # 網站畫面區
SUB_CY=1335                           # 字幕中心 y（兩行時約 1250–1420）

def sec(t): h,m,s=t.split(":"); s,ms=s.split(","); return int(h)*3600+int(m)*60+int(s)+int(ms)/1000
srt_t=open(f"{D}/字幕_緊湊版_對應口播_緊湊版.srt",encoding="utf-8").read()
starts=[sec(a) for a,b in re.findall(r"(\d\d:\d\d:\d\d,\d+) --> (\d\d:\d\d:\d\d,\d+)",srt_t)]
slots=[(starts[i], (starts[i+1] if i+1<len(starts) else TOTAL)) for i in range(len(starts))]
slots[0]=(0.0,slots[0][1])
burn=open(f"{D}/字幕_燒入用_手動換行.srt",encoding="utf-8").read().strip().split("\n\n")
subs=[]
for b in burn:
    ls=b.strip().split("\n"); a,z=ls[1].split(" --> "); subs.append((sec(a),sec(z),"\n".join(ls[2:]).replace("\\N","\n")))

# 裁切框 (x,y,w,h)；pan 用 (起點框, 終點框)，同尺寸只移動
T=(1220,938); TY=322                       # 網站內容區 y 322–1260
def tight(x0,x1=None,y=TY): x1=x0 if x1 is None else x1; return ((x0,y,*T),(x1,y,*T))
# 核心論點頁（R2 128）上方有「約 30% 成本溢價」卡片（未核對數字），裁切框往下移、縮短避開
T2=(1000,770); def_y2=490
def tight_low(x0,x1=None): x1=x0 if x1 is None else x1; return ((x0,def_y2,*T2),(x1,def_y2,*T2))
def st(c): return (c,c)
HEADER_W=st((160,330,1880,930)); QUIZ=st((250,300,1680,960))
PDF_R1=st((40,280,1500,1150)); PROMPT_R1=st((560,1220,1060,815))
CREATING=st((560,280,1500,1150)); GEN_CN=st((640,230,1460,1120)); PDF_R2=st((30,160,1500,1150))
DOWNLOAD=st((1300,120,870,600))
OPT=((880,420,900,692),(800,420,900,692))
# 第 13 句遮答案（原始畫面座標，R2 2174×1504）
MASK13=True
# 亞利桑那 120 億→400 億黃框、最優化黃框（原始座標）
HL_AZ=(370,1005,560,70); HL_OPT=(1088,552,150,88)

# 行 -> [(src, t0, speed, (crop0,crop1), frac, highlight, mask)]
plan={
1:[(R2,122.0,1,HEADER_W,.25,None,0),(R2,128.8,1,tight_low(170),.25,None,0),(R2,157.0,1,tight(170),.25,None,0),(R2,216.0,1,QUIZ,.25,None,0)],
2:[(R2,122.0,1,HEADER_W,1,None,0)],
3:[(R1,0.0,1,PDF_R1,.45,None,0),(R1,0.0,1,PROMPT_R1,.55,None,0)],
4:[(R1,20,"fit18",CREATING,.55,None,0),(R2,101.5,1,GEN_CN,.45,None,0)],
5:[(R2,128.8,1,tight_low(170,1050),1,None,0)],   # 128.8 起：數據卡已捲走，避開 53% 卡片裡的「約 30% 成本溢價」
6:[(R2,157.0,1,tight(170,830),1,None,0)],
7:[(R2,200.2,"freeze",tight(180,240),1,HL_AZ,0)],8:[(R2,200.2,"freeze",tight(240,300),1,HL_AZ,0)],9:[(R2,200.2,"freeze",tight(300,330),1,HL_AZ,0)],
10:[(R2,312.0,1,tight(170,830),1,None,0)],
11:[(R2,213.0,1,tight(170,420),1,None,0)],
12:[(R2,"click_before",1,QUIZ,1,None,0)],
13:[(R2,221.9,1,QUIZ,1,None,1)],
14:[(R2,158.0,1,tight(500,700),1,None,0)],15:[(R2,"after14",1,tight(700,830),1,None,0)],
16:[(R2,160.0,"freeze",OPT,1,HL_OPT,0)],17:[(R2,160.0,"freeze",(OPT[1],(740,420,900,692)),1,HL_OPT,0)],
18:[(R2,154.0,1,tight(170,830),1,None,0)],
19:[(R2,0.3,1,PDF_R2,1,None,0)],
20:[(R2,347.6,1,DOWNLOAD,1,None,0)],
21:[(R2,124.0,1,tight(830,150),1,None,0)],
22:[(R2,216.0,1,QUIZ,.92,None,0),(R2,122.0,1,HEADER_W,.08,None,0)],
}
big={1:"90多頁論文 → 1個網站",2:"90多頁論文 → 1個網站",3:"make me a site",4:"實際等了約3～5分鐘",5:"自動整理核心論點",6:"7個關鍵轉折",
7:"120億 → 400億美元",8:"120億 → 400億美元",9:"120億 → 400億美元",10:"已對照論文原文",11:"5題互動測驗",12:"故意答錯第1題",13:"答錯會解釋原因",
14:"注意用詞",15:"注意用詞",16:"台灣說：最佳化",17:"台灣說：最佳化",18:"期末報告、讀書會",19:"丟一份PDF就能做",20:"可下載成HTML檔",
21:"個人Google帳號、網頁版",22:"你猜答案是？"}
open(f"{W}/corner.txt","w").write("論文出處見說明欄")
open(f"{W}/ans.txt","w").write("（答案留言區公布）")

def ease(a,b,dur): return f"({a}+({b}-{a})*min(t/{dur:.3f},1))"   # 等速移動，跨句連續不頓

def part_cmd(out,src,t0,speed,crops,dur,hl,mask,text):
    (x0,y0,w,h),(x1,y1,_,_)=crops
    if speed=="freeze": inp=["-ss",f"{t0}","-t","0.3","-i",src]; sp=1
    elif isinstance(speed,str) and speed.startswith("fit"): span=float(speed[3:]); sp=span/dur; inp=["-ss",f"{t0}","-t",f"{span}","-i",src]
    else: sp=speed; inp=["-ss",f"{t0}","-t",f"{dur*sp+0.5}","-i",src]
    tf=out+".txt"; open(tf,"w").write(text)
    ch=f"[0:v]setpts=(PTS-STARTPTS)/{sp},fps={FPS},tpad=stop_mode=clone:stop_duration=60,trim=duration={dur:.4f},setpts=PTS-STARTPTS"
    g=[]
    if mask:
        # 遮答案：B 綠框去色＋補左側框線、「正確答案為 B」蓋掉換字、下方解析模糊；答錯畫面出現前不套用
        E="enable='gte(t,0.05)'"
        g.append(ch+",split[m0][c0]")
        g.append("[c0]crop=1640:186:274:614,hue=s=0,curves=all='0/0 0.85/0.97 0.93/1 1/1'[b0]")
        g.append(f"[m0][b0]overlay=274:614:{E},drawbox=x=274:y=614:w=17:h=186:color=white:t=fill:{E},drawbox=x=277:y=620:w=3:h=174:color=0xCFCFCF:t=fill:{E},"
                 f"drawbox=x=527:y=1157:w=315:h=72:color=0xFDEFEE:t=fill:{E},drawtext=fontfile='{FONT}':textfile='{W}/ans.txt':fontsize=48:fontcolor=0xB3261E:x=532:y=1168:{E},split[m1][c1]")
        g.append("[c1]crop=1636:30:276:1233,boxblur=10:2:4:2[b1]")
        g.append(f"[m1][b1]overlay=276:1233:{E}[src]")
        cur="[src]"
    else:
        g.append(ch+"[src]"); cur="[src]"
    f2=cur
    if hl: f2+=f"drawbox=x={hl[0]}:y={hl[1]}:w={hl[2]}:h={hl[3]}:color=0xFFD400@1:t=8:enable='gte(t,0.4)',"
    else: f2+="null,"
    f2+=f"crop={w}:{h}:x='{ease(x0,x1,dur)}':y='{ease(y0,y1,dur)}',split[a][b]"
    g.append(f2)
    g.append("[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=28:2,eq=brightness=-0.18[bg]")
    if w/h >= FG_W/FG_H: fw,fh=FG_W,int(round(FG_W*h/w/2))*2
    else: fh,fw=FG_H,int(round(FG_H*w/h/2))*2
    g.append(f"[b]scale={fw}:{fh}[fg]")
    g.append(f"[bg][fg]overlay=x={(1080-fw)//2}:y={FG_TOP+(FG_H-fh)//2}[o]")
    dt=(f"[o]drawtext=fontfile='{FONT}':textfile='{tf}':fontsize=88:fontcolor=0xFFD400:borderw=7:bordercolor=black:x=(w-text_w)/2:y=200,"
        f"drawtext=fontfile='{FONT}':textfile='{W}/corner.txt':fontsize=34:fontcolor=white@0.9:borderw=3:bordercolor=black:x=40:y=312,format=yuv420p[v]")
    g.append(dt)
    fc=out+".fc"; open(fc,"w").write(";\n".join(g))
    if MODE=="preview":
        cmd=[FF,"-v","error","-y"]+inp+["-/filter_complex",fc,"-map","[v]","-frames:v","1",out+".png"]
    else:
        cmd=[FF,"-v","error","-y"]+inp+["-/filter_complex",fc,"-map","[v]","-an","-c:v","libx264","-preset","veryfast","-crf","16","-r",str(FPS),out+".mp4"]
    r=subprocess.run(cmd,capture_output=True,text=True)
    if r.returncode: print("ERR",out,r.stderr[-900:]); sys.exit(1)

lines=sys.argv[3].split(",") if len(sys.argv)>3 else [str(i) for i in range(1,23)]
d=lambda i: slots[i-1][1]-slots[i-1][0]
parts=[]
for li in map(int,lines):
    a,z=slots[li-1]; fa=round(a*FPS); fz=round(z*FPS); n=fz-fa
    ps=plan[li]; acc=0; cum=0.0
    for pi,(src,t0,speed,crops,frac,hl,mask) in enumerate(ps):
        cum+=frac; nf=(round(cum*n) if pi<len(ps)-1 else n)-acc; acc+=nf; dur=nf/FPS
        if t0=="click_before": t0=221.9-d(12)
        if t0=="after14": t0=158.0+d(14)
        out=f"{W}/L{li:02d}_{pi}"
        part_cmd(out,src,t0,speed,crops,dur,hl,mask,big[li])
        parts.append(out+".mp4")
print("parts",len(parts))
if MODE=="full" and len(lines)==22:
    open(f"{W}/list.txt","w").write("".join(f"file '{p}'\n" for p in parts))
    sf=[]
    for i,(a,z,tx) in enumerate(subs):
        p=f"{W}/sub{i:02d}.txt"; open(p,"w").write(tx)
        sf.append(f"drawtext=fontfile='{FONT}':textfile='{p}':fontsize=78:line_spacing=16:text_align=C:fontcolor=white:borderw=7:bordercolor=black:"
                  f"x=(w-text_w)/2:y={SUB_CY}-text_h/2:enable='between(t,{a:.3f},{z-0.001:.3f})'")
    open(f"{W}/subs.fc","w").write("[0:v]"+",".join(sf)+",format=yuv420p[v]")
    out=f"{D}/剪輯三版_開頭版面_Gemini Notebook論文網站.mp4"
    cmd=[FF,"-v","error","-y","-f","concat","-safe","0","-i",f"{W}/list.txt","-i",f"{D}/口播_緊湊版.m4a",
         "-/filter_complex",f"{W}/subs.fc","-map","[v]","-map","1:a","-c:v","libx264","-preset","medium","-crf","17","-r",str(FPS),
         "-c:a","aac","-b:a","192k","-t",f"{TOTAL}","-movflags","+faststart",out]
    r=subprocess.run(cmd,capture_output=True,text=True)
    if r.returncode: print("ERR final",r.stderr[-900:]); sys.exit(1)
    print("out",out)
