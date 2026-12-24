import csv, glob, math, os, shutil, subprocess as sp
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ANIMATION_ROOT = Path(__file__).resolve().parent
WORKSPACE_ROOT = Path(os.environ.get("VIDEO_WORKSPACE_ROOT", ANIMATION_ROOT.parents[1])).expanduser().resolve()
ASSET_LIBRARY_ROOT = Path(os.environ.get("ASSET_LIBRARY_ROOT", WORKSPACE_ROOT / "资产库")).expanduser().resolve()
LOCAL_TOOLS_ROOT = Path(os.environ.get("VIDEO_LOCAL_TOOLS", ASSET_LIBRARY_ROOT / ".local")).expanduser().resolve()
ANIMATION_LOCAL_ROOT = Path(os.environ.get("VIDEO_ANIMATION_LOCAL_ROOT", LOCAL_TOOLS_ROOT / "animation")).expanduser().resolve()
TMP_ROOT = Path(os.environ.get("VIDEO_ANIMATION_TMP_ROOT", ANIMATION_LOCAL_ROOT / "tmp")).expanduser().resolve()
OUTPUT_ROOT = Path(os.environ.get("VIDEO_ANIMATION_OUTPUT_ROOT", ANIMATION_LOCAL_ROOT / "output")).expanduser().resolve()
show = Path(os.environ.get("VIDEO_PROGRAM_ROOT", WORKSPACE_ROOT / "节目" / "2026-12-21-快递为什么还没动")).expanduser().resolve()
table=show/"工程/审片切片-v02.csv"
v02=show/"交付/审片-v02.mp4"
srt=show/"交付/审片字幕-v02.srt"
out=OUTPUT_ROOT/"交付/审片/快递为什么还没动-v03.mp4"
fps=29
frames=1270
with table.open(encoding="utf-8-sig") as f:
    rows=list(csv.reader(f))[1:]
    src=table.parent/rows[0][0]
    spans=[list(map(int,r[5:9])) for r in rows]
assert spans==[[0,875,0,875],[919,1279,875,1235],[1318,1353,1235,1270]]
keep="+".join(f"between(n,{a},{b-1})" for a,b,_,_ in spans)
ff=["ffmpeg","-v","error","-xerror","-nostdin"]
read=ff+["-i",src,"-vf",f"select='{keep}',settb=1/29,setpts=N,scale=in_color_matrix=bt709","-pix_fmt","rgb24","-f","rawvideo","-"]
font=ImageFont.truetype(glob.glob("/System/Library/AssetsV2/com_apple_MobileAsset_Font*/**/*PingFang*.ttc",recursive=True)[0],42,index=11)
assert font.getname()==("PingFang SC","Semibold")
subs={}
cues=[]
for i,cue in enumerate(srt.read_text().strip().split("\n\n"),1):
    num,times,line=cue.splitlines()
    a,b=[math.ceil(int(t[-6:].replace(",",""))*fps/1000) for t in times.split(" --> ")]
    assert int(num)==i and (not cues or cues[-1][1]<=a) and a<b<=frames
    img=Image.new("RGBA",(720,91))
    d=ImageDraw.Draw(img)
    pos=(360,44)
    l,u,r,v=d.textbbox(pos,line,font=font,anchor="mm",stroke_width=2)
    assert l>=45 and r<=675 and u>=6 and v<=85
    d.rounded_rectangle((l-15,6,r+15,82),radius=13,fill=(4,19,23,222))
    d.text(pos,line,font=font,anchor="mm",fill="white",stroke_width=2,stroke_fill=(5,20,23))
    cues.append((a,b))
    for n in range(a,b):
        subs[n]=img
assert len(cues)==27

def smooth(t,start,dur):
    a=min(1,max(0,(t-start)/dur))
    return a*a*(3-2*a)

def render(n,base):
    t=n/fps
    with Image.open(TMP_ROOT / f"frames/frame_{n+1:06d}.png") as img:
        if not 6.26<=t<34.88:
            result=base.copy()
            result.paste(img,(0,0),img)
        else:
            result=img.convert("RGB")
            if t<27.95 or t>=34.53:
                p=smooth(t,6.26,.55)
                scale=(1-smooth(t,27.48,.47)) if t<28 else smooth(t,34.53,.35)
                w=round((720-566*p)*scale) if t<28 else round(720*scale)
                if w>1:
                    h=round(w*16/9)
                    x=round((360+233*p if t<28 else 360)-w/2)
                    y=round((640+242*p if t<28 else 640)-h/2)
                    radius=round(min(25,w/5)*p)
                    mask=Image.new("L",(w,h))
                    ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1),radius=radius,fill=255)
                    ImageDraw.Draw(result).rounded_rectangle((x-4,y-4,x+w+3,y+h+3),radius=radius+4,fill="#fff7e4")
                    result.paste(base.resize((w,h),Image.Resampling.LANCZOS),(x,y),mask)
    if n in subs:
        result.paste(subs[n],(0,1031),subs[n])
    return result

if __name__=="__main__":
    assert len(list((TMP_ROOT / "frames").glob("frame_*.png")))==frames
    out.parent.mkdir(parents=True,exist_ok=True)
    tmp=TMP_ROOT / "export.mp4"
    encode=ff+["-y","-f","rawvideo","-pix_fmt","rgb24","-s","720x1280","-framerate","29","-i","-","-i",v02,"-map","0:v","-map","1:a","-map_metadata","-1","-vf","scale=out_color_matrix=bt709,format=yuv420p","-c:v","h264_videotoolbox","-allow_sw","1","-q:v","82","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-c:a","copy","-movflags","+faststart",tmp]
    with sp.Popen(read,stdout=sp.PIPE) as srcpipe, sp.Popen(encode,stdin=sp.PIPE) as dstpipe:
        for n in range(frames):
            base=Image.frombytes("RGB",(720,1280),srcpipe.stdout.read(720*1280*3))
            dstpipe.stdin.write(render(n,base).tobytes())
        dstpipe.stdin.close()
        assert not srcpipe.stdout.read(1) and srcpipe.wait()==0 and dstpipe.wait()==0
    tmp.replace(out)
    shutil.copyfile(srt,out.parent.parent/"字幕-v03.srt")
