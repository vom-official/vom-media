import sys, cv2, numpy as np, cover
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
W,H=1080,1350
src=np.asarray(Image.open(sys.argv[1]).convert('RGB'))
src=cover.remove_old_logo(src.copy(), sys.argv[2])
src=src[cover.find_band_end(cv2.cvtColor(src,cv2.COLOR_RGB2GRAY))+2:]
img=Image.fromarray(src)
s=max(W/img.width,H/img.height); img=img.resize((round(img.width*s),round(img.height*s)),Image.LANCZOS)
l=(img.width-W)//2; t=(img.height-H)//2; img=img.crop((l,t,l+W,t+H))
img=img.filter(ImageFilter.GaussianBlur(14)); img=ImageEnhance.Brightness(img).enhance(0.42)
d=ImageDraw.Draw(img)
lines=sys.argv[3].split('|'); credit=sys.argv[4]
f=ImageFont.truetype('Montserrat-SemiBold.woff',52); fc=ImageFont.truetype('Montserrat-SemiBold.woff',26)
def tw(s,font,tr): return sum(d.textlength(c,font=font) for c in s)+tr*(len(s)-1)
def draw(s,y,font,tr,fill):
    x=(W-tw(s,font,tr))/2
    for c in s: d.text((x,y),c,font=font,fill=fill); x+=d.textlength(c,font=font)+tr
cap=f.getbbox('H'); ch=cap[3]-cap[1]; gap=34
block=len(lines)*ch+(len(lines)-1)*gap
y=(H-block)/2-cap[1]-40
for ln in lines: draw(ln,y,f,3,'white'); y+=ch+gap
y+=50; d.line([(W/2-40,y),(W/2+40,y)],fill=(232,165,75),width=3)
draw(credit,y+34,fc,4,(235,225,210))
logo=Image.open('vom-logo-weiss.png'); lw=round(W*0.25); logo=logo.resize((lw,round(logo.height*lw/logo.width)),Image.LANCZOS)
m=round(W*0.04); img.paste(logo,(W-m-lw,H-m-logo.height),logo)
img.save(sys.argv[5],'JPEG',quality=95)
