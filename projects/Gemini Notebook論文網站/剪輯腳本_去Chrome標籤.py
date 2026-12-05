# 去掉 Claude in Chrome 的紅色操作標籤（Scrolling down / Clicking）
# 用法：/opt/anaconda3/bin/python -I 剪輯腳本_去Chrome標籤.py <輸入mp4> <輸出mp4> [--debug 資料夾]
# 做法：逐格找「橘紅色實心膠囊」（含淡入淡出時的半透明版本），前後各延伸 3 格，
#       用標籤外圍的底色整塊補平。只處理網站畫面區（y 370–1215）。
import numpy as np, subprocess, sys, os
from scipy import ndimage
FF="/opt/anaconda3/lib/python3.11/site-packages/imageio_ffmpeg/binaries/ffmpeg-macos-x86_64-v9.0.2"
W,H=1080,1920; Y0,Y1=370,1215; HOLD=3; PAD=6
src,dst=sys.argv[1],sys.argv[2]
dbg=sys.argv[sys.argv.index("--debug")+1] if "--debug" in sys.argv else None

def detect(fr):
    a=fr[Y0:Y1].astype(np.int16); r,g,b=a[...,0],a[...,1],a[...,2]
    rg=r-g; rb=r-b
    ratio=rg/np.maximum(rb,1)
    m=(r>140)&(rg>=28)&(rb>=38)&(ratio>=0.6)&(ratio<=0.9)&(g<225)
    m=ndimage.binary_closing(m,structure=np.ones((5,5)))
    lab,n=ndimage.label(m); out=[]
    for sl in ndimage.find_objects(lab):
        ys,xs=sl; h=ys.stop-ys.start; w=xs.stop-xs.start
        # 被畫面邊緣切掉一半的標籤不處理：邊緣補色會吃到外面的模糊背景，變成灰塊，比標籤更明顯
        if not(12<=h<=70 and 70<=w<=300 and 1.8<=w/h<=8): continue   # 寬度 ≥70 才算，排除紅色標籤文字（約 40–63 寬）
        if m[sl].mean()<0.45: continue
        out.append((xs.start,ys.start+Y0,xs.stop,ys.stop+Y0))
    return out

def fill(fr,box):
    x0,y0,x1,y1=box
    x0=max(0,x0-PAD); x1=min(W,x1+PAD); y0=max(Y0+2,y0-PAD); y1=min(Y1-2,y1+PAD)
    # 用標籤外圍一圈的中位數底色整塊補平（標籤壓在文字上時，逐行內插會拉出條紋）
    xa=max(0,x0-3); xb=min(W,x1+3)
    ring=np.concatenate([fr[y0-3:y0,xa:xb].reshape(-1,3),fr[y1:y1+3,xa:xb].reshape(-1,3),
                         fr[y0:y1,xa:x0].reshape(-1,3),fr[y0:y1,x1:xb].reshape(-1,3)])
    fr[y0:y1,x0:x1]=np.median(ring,axis=0).astype(np.uint8)

# 第一遍：偵測
p=subprocess.Popen([FF,"-v","error","-i",src,"-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
dets=[]
while True:
    buf=p.stdout.read(W*H*3)
    if len(buf)<W*H*3: break
    dets.append(detect(np.frombuffer(buf,np.uint8).reshape(H,W,3)))
N=len(dets)
boxes=[[] for _ in range(N)]
for i,d in enumerate(dets):
    for j in range(max(0,i-HOLD),min(N,i+HOLD+1)): boxes[j]+=d
hit=[i for i in range(N) if dets[i]]
print("frames",N,"detected",len(hit))
# 第二遍：補背景並輸出
p=subprocess.Popen([FF,"-v","error","-i",src,"-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
enc=subprocess.Popen([FF,"-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r","30","-i","-","-i",src,
                      "-map","0:v","-map","1:a","-c:v","libx264","-preset","medium","-crf","17","-pix_fmt","yuv420p","-c:a","copy","-movflags","+faststart",dst],stdin=subprocess.PIPE)
for i in range(N):
    fr=np.frombuffer(p.stdout.read(W*H*3),np.uint8).reshape(H,W,3).copy()
    for bx in boxes[i]: fill(fr,bx)
    enc.stdin.write(fr.tobytes())
enc.stdin.close(); enc.wait()
if dbg:
    os.makedirs(dbg,exist_ok=True)
    open(os.path.join(dbg,"hits.txt"),"w").write("\n".join(f"{i/30:.2f} {dets[i]}" for i in hit))
print("done",dst)
