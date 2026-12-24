import json, hashlib
from PIL import ImageChops, ImageStat
from compose import *

def probe(path,*args):
    return json.loads(sp.check_output(["ffprobe","-v","error","-of","json",*args,path]))
def packets(path):
    return probe(path,"-select_streams","a","-show_packets","-show_data_hash","sha256","-show_entries","packet=pts,dts,duration,data_hash")
assert list(out.parent.iterdir())==[out]
assert srt.read_bytes()==(out.parent.parent/"字幕-v03.srt").read_bytes()
v,a=probe(out,"-show_streams")["streams"]
assert (v["width"],v["height"],v["r_frame_rate"],a["codec_name"])==(720,1280,"29/1","aac")
assert a["start_time"]==v["start_time"]=="0.000000"
assert abs(float(a["duration"])-float(v["duration"]))<.007
pts=probe(out,"-select_streams","v","-show_frames","-show_entries","frame=pts_time")["frames"]
assert len(pts)==1270 and all(abs(float(p["pts_time"])-n/fps)<.000001 for n,p in enumerate(pts))
original=packets(v02)
assert len(original["packets"])>1800 and original==packets(out)
sp.run(ff+["-i",out,"-map","0","-f","null","-"],check=True)
print("完整解码通过，视频",v["duration"],"音频",a["duration"],"秒，1270 帧时间戳通过，AAC 包载荷哈希和时间戳一致",len(original["packets"]))
print("原片与输出帧区间（含入不含出）",spans)
print("字幕与 v02 一致，27 条无重叠且未越界。")
folder=OUTPUT_ROOT/"核验"
folder.mkdir(exist_ok=True)
moments=[1,2.3,2.62,5.4,6.54,8.3,10,12.65,13.78,15.2,17,17.8,19.2,20.9,22.16,23.4,24.4,26.7,28.8,31.5,33.22,33.6,34.35,35.8,37.48,39,41.6,43.43]
sets={"分镜":[round(t*fps) for t in moments],"剪点":[873,874,875,876,1233,1234,1235,1236]}
shots={n:None for ns in sets.values() for n in ns}
checks={n for start,end in cues for n in (start,(start+end)//2,end-1)}
errors=[]
suberrors=[]
with sp.Popen(read,stdout=sp.PIPE) as source, sp.Popen(ff+["-i",out,"-pix_fmt","rgb24","-f","rawvideo","-"],stdout=sp.PIPE) as movie:
    for n in range(frames):
        raw=source.stdout.read(720*1280*3)
        cooked=movie.stdout.read(720*1280*3)
        if n not in shots and n not in checks:continue
        actual=Image.frombytes("RGB",(720,1280),cooked)
        goal=render(n,Image.frombytes("RGB",(720,1280),raw))
        diff=ImageChops.difference(actual.convert("L"),goal.convert("L"))
        errors.append(ImageStat.Stat(diff).mean[0])
        if n in checks:
            glyphs=subs[n].getchannel("R").point(lambda x:255 if x>200 else 0)
            suberrors.append(ImageStat.Stat(diff.crop((0,1031,720,1122)),glyphs).mean[0])
        if n in shots:shots[n]=actual.resize((270,480),Image.Resampling.LANCZOS)
    assert source.wait()==0 and movie.wait()==0
for name,ns in sets.items():
    sheet=Image.new("RGB",(1080,510*(len(ns)//4)),"#0a1e25")
    for i,n in enumerate(ns):
        x,y=i%4*270,i//4*510
        sheet.paste(shots[n],(x,y))
        ImageDraw.Draw(sheet).text((x+9,y+482),f"{n/fps:06.3f} s    /    #{n}",fill="white",font=font.font_variant(size=16))
    sheet.save(folder/(name+".jpg"),quality=94)
print("分镜、剪点及字幕样本",len(errors),"帧，亮度平均绝对误差最大",round(max(errors),3),"字幕首中末",len(suberrors),"帧白字误差最大",round(max(suberrors),3),"（满量程 255）")
assert max(errors)<6 and len(suberrors)==81 and max(suberrors)<15
print("MP4 SHA-256",hashlib.sha256(out.read_bytes()).hexdigest())
