"""ISH=... python3 vositalar/kes.py chiqish.png asl|lotin|yangi_lotin|kirill p046:1000,60,1450,330 ... - rasmdan bo'laklar"""
import os,sys;sys.path.insert(0,'.');ISH=os.environ['ISH']
import sys,glob,re
from PIL import Image,ImageDraw
P=Image.new('RGB',(1600,1600),'gray');x=y=h=0
src=ISH+('/rasmlar' if sys.argv[2]=='asl' else '/natija/'+sys.argv[2])
for a in sys.argv[3:]:
    p,b=a.split(':');b=tuple(map(int,b.split(',')))
    im=Image.open(glob.glob(f'{src}/*- {p}[- .]*')[0]).convert('RGB').crop(b);im.thumbnail((390,390))
    if x+im.width>1600:x=0;y+=h+14;h=0
    P.paste(im,(x,y+12));ImageDraw.Draw(P).text((x,y),a,fill='yellow');x+=im.width+6;h=max(h,im.height)
P.crop((0,0,1600,min(1600,y+h+14))).save(sys.argv[1])
