"""Clip + Hook + Songzeile + Logo + optional Refrain -> Reel 1080x1920.
python3 reel.py CLIP OUT --hook "TEXT" [--zeile "A|B"] [--audio song.wav --start 62.0 --drop 3.0] [--logo schwarz|weiss]"""
import argparse, subprocess, os, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter
B=os.path.join(os.path.dirname(os.path.abspath(__file__)),"")
p=argparse.ArgumentParser()
p.add_argument("clip");p.add_argument("out");p.add_argument("--hook",required=True);p.add_argument("--zeile")
p.add_argument("--audio");p.add_argument("--start",type=float,default=0);p.add_argument("--drop",type=float,default=3.0)
p.add_argument("--leise",type=float,default=-6);p.add_argument("--logo",default="schwarz");p.add_argument("--y",type=int,default=310)
a=p.parse_args()
W,H=1080,1920;t=tempfile.mkdtemp()
def text(s,fn):
    lines=s.upper().split("|");size=84
    while True:
        f=ImageFont.truetype(B+"Montserrat-SemiBold.woff",size)
        if max(f.getlength(l) for l in lines)<=W*0.80: break
        size-=2
    im=Image.new("RGBA",(W,H),(0,0,0,0));sh=im.copy()
    for d,c in((ImageDraw.Draw(sh),(0,0,0,170)),(ImageDraw.Draw(im),(255,255,255,255))):
        for i,l in enumerate(lines):
            d.text((W/2,a.y+(i-(len(lines)-1)/2)*size*1.3),l,font=f,fill=c,anchor="mm")
    band=Image.new("L",(1,H));band.putdata([int(190*max(0,1-abs(y-a.y)/330)**1.2) for y in range(H)])
    sc=Image.new("RGBA",(W,H),(11,17,20,0));sc.putalpha(band.resize((W,H)))
    im=Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)),im);Image.alpha_composite(sc,im).save(fn)
text(a.hook,t+"/hook.png")
lg=Image.open(B+f"vom-logo-{a.logo}.png").convert("RGBA");lg=lg.crop(lg.getbbox());w=W//4
lg=lg.resize((w,round(lg.height*w/lg.width)),Image.LANCZOS)
c=Image.new("RGBA",(W,H),(0,0,0,0));c.paste(lg,(W-w-43,H-lg.height-43));c.save(t+"/logo.png")
dur=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",a.clip]))
mid=dur/2
cmd=["ffmpeg","-v","error","-y","-i",a.clip,"-loop","1","-t",str(dur),"-i",t+"/hook.png","-loop","1","-t",str(dur),"-i",t+"/logo.png"]
he=mid if a.zeile else dur+1
fc=f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps=30[v];[1:v]format=rgba,fade=in:st=1:d=0.3:alpha=1,fade=out:st={he-0.3}:d=0.3:alpha=1[h];[v][h]overlay[x];[x][2:v]overlay[y]"
last="y";n=3
if a.zeile:
    text(a.zeile,t+"/z.png");cmd+=["-loop","1","-t",str(dur),"-i",t+"/z.png"]
    fc+=f";[3:v]format=rgba,fade=in:st={mid+0.2}:d=0.4:alpha=1[z];[y][z]overlay[o]";last="o";n=4
m=[]
if a.audio:
    cmd+=["-ss",str(a.start),"-t",str(dur),"-i",a.audio];d=a.drop
    fc+=(f";[{n}:a]aresample=48000,asplit[p][q];[p]lowpass=f=500,volume={a.leise}dB,volume='if(lt(t,{d}),1,max(0,1-(t-{d})/0.15))':eval=frame[l];"
         f"[q]volume='clip((t-{d})/0.15,0,1)':eval=frame[u];[l][u]amix=2:normalize=0,afade=out:st={dur-0.8}:d=0.8,alimiter=limit=0.89[a]")
    m=["-map","[a]","-c:a","aac","-b:a","192k"]
cmd+=["-filter_complex",fc,"-map",f"[{last}]",*m,"-t",str(dur),"-c:v","libx264","-preset","medium","-crf","18","-pix_fmt","yuv420p","-map_metadata","-1","-movflags","+faststart",a.out]
subprocess.run(cmd,check=True)
