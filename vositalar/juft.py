"""ISH=... python3 vositalar/juft.py chiqish.png p034:x0,y0,x1,y1 ... - asl va natija bo'lagi yonma-yon, 2 barobar, koordinata chizig'i bilan"""
import sys,glob,os
from PIL import Image,ImageDraw
P=Image.new('RGB',(1800,1800),'gray');x=y=h=0
for a in sys.argv[2:]:
    p,b=a.split(':');b=tuple(map(int,b.split(',')))
    for src in ('rasmlar','natija/lotin'):
        im=Image.open(glob.glob(os.environ['ISH']+f'/{src}/*- {p}[- .]*')[0]).convert('RGB').crop(b);im=im.resize((im.width*2,im.height*2));d=ImageDraw.Draw(im)
        if src=='rasmlar':
            for v in range(b[0]//20*20+20,b[2],20): d.line([((v-b[0])*2,0),((v-b[0])*2,8 if v%100 else im.height)],fill='red');v%40==0 and d.text(((v-b[0])*2+2,6),str(v),fill='red')
            for v in range(b[1]//20*20+20,b[3],20): d.line([(0,(v-b[1])*2),(8 if v%100 else im.width,(v-b[1])*2)],fill='red');v%40==0 and d.text((9,(v-b[1])*2-5),str(v),fill='red')
        if x+im.width>1800:x=0;y+=h+4;h=0
        P.paste(im,(x,y));ImageDraw.Draw(P).text((x+30,y+18),a,fill='blue');x+=im.width+4;h=max(h,im.height)
P.crop((0,0,1800,min(1800,y+h))).save(sys.argv[1])
