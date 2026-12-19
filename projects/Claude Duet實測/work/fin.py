exec(open("b2.py").read())
out="../Claude Duet實測_字幕版.mp4"; V=open("v17.txt").read().strip(); T=st[-1]/FPS
sil=[]
p=subprocess.run([ff,"-hide_banner","-i","v17.wav","-af","silencedetect=noise=-38dB:d=0.35","-f","null","-"],capture_output=True,text=True).stderr
sil=[float(x) for x in re.findall(r"silence_start: ([0-9.]+)",p)]+[197.9]
se=[float(x) for x in re.findall(r"silence_end: ([0-9.]+)",p)]
subs=[]
for i,(k,t,l) in enumerate(L):
    nx=L[i+1][1] if i+1<len(L) else END
    last=max([x for x in sil if t<x<nx] or [nx])          # last point where speech stops
    a=max(0,t-.12-OFF); b=min(nx-.12,last+.5)-OFF
    if any(last<e<nx-.3 for e in se): b=nx-.12-OFF   # still speaking when next line starts
    if nx-.12-OFF-b<.5: b=nx-.12-OFF
    subs.append((a,min(b,T),l))
assert all(subs[i][1]<=subs[i+1][0]+1e-6 for i in range(len(subs)-1)) and all(b-a>.8 for a,b,_ in subs)
def ts(x): ms=round(x*1000); return f"{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}"
asst=lambda x:f"{int(x//3600)}:{int(x//60%60):02d}:{x%60:05.2f}"
open("../字幕.srt","w").write("".join(f"{i}\n{ts(a)} --> {ts(b)}\n{l}\n\n" for i,(a,b,l) in enumerate(subs,1)))
h=open("s.ass").read(); h=h[:h.index("Dialogue:")]
open("n.ass","w").write(h+"".join(f"Dialogue: 0,{asst(a)},{asst(b)},D,{l}\n" for a,b,l in subs))
pre="highpass=f=70,volume=17dB,alimiter=limit=0.6:level=false"
j=subprocess.run([ff,"-hide_banner","-ss",str(OFF),"-i",V,"-vn","-af",pre+",loudnorm=I=-15:TP=-1.5:LRA=11:print_format=json","-f","null","-"],capture_output=True,text=True).stderr
j=json.loads(j[j.rindex("{"):j.rindex("}")+1])
ln=pre+f",loudnorm=I=-15:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']},afade=t=in:d=0.1,afade=t=out:st={T-.4}:d=0.4,aresample=48000"
subprocess.run([ff,"-v","error","-y","-f","concat","-safe","0","-i","n.txt","-ss",str(OFF),"-i",V,"-map","0:v","-map","1:a","-vf","ass=n.ass:fontsdir=/System/Library/Fonts","-af",ln,"-t",str(T),"-c:v","libx264","-preset","medium","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",out],check=True)
# checks
r=subprocess.run([ff,"-hide_banner","-i",out,"-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr
print(*re.findall(r"Duration.*|Stream.*",r)[:3],sep="\n"); print(r[r.rindex("Summary"):])
subprocess.run([ff,"-v","error","-y","-i",out,"-vn","-ac","1","-ar","16000","fin.wav"],check=True)
fs=[]
for a,b,l in subs:
    subprocess.run([ff,"-v","error","-y","-ss",f"{(a+b)/2:.2f}","-i",out,"-frames:v","1","-vf","scale=480:-1","_c.jpg"],check=True); fs.append(Image.open("_c.jpg").convert("RGB").copy())
w,hh=fs[0].size; s=Image.new("RGB",(w*7,hh*-(-len(fs)//7)))
for q,i in enumerate(fs): s.paste(i,(q%7*w,q//7*hh))
s.save("fin.jpg",quality=88); json.dump(subs,open("subs.json","w"),ensure_ascii=False)
