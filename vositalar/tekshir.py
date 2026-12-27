"""ISH=... python3 vositalar/tekshir.py CHIQISH_PAPKASI lotin|yangi_lotin|kirill c017 ... - tarjima qo'yilgan joylar varag'i"""
import os,sys;sys.path.insert(0,'.');ISH=os.environ['ISH']
import json,re,sys;sys.path.insert(0,'.');import manga
from PIL import Image,ImageDraw
S,al=sys.argv[1:3];cs=sys.argv[3:];d=json.load(open(ISH+'/matnlar.json'));P=Image.new('RGB',(1600,1600),'gray');x=y=h=n=0
for k,v in d.items():
    if not any(c in k for c in cs):continue
    p=re.search(r'- (p\d+)',k)[1];im=Image.open(f'{ISH}/natija/{al}/'+k).convert('RGB')
    if not any(c in k for c in cs):continue
    for i,t in enumerate(v):
        if not t['uz']:continue
        b=manga.bounds(t['qatorlar']);q=im.crop((max(0,b[0]-60),max(0,b[1]-60),b[2]+60,b[3]+60));q.thumbnail((170,170) if b[2]-b[0]<600 else (420,170))
        if x+q.width>1600:x=0;y+=h+14;h=0
        if y+q.height+12>1600:P.save(f'{S}/{al}{n}.png');n+=1;P=Image.new('RGB',(1600,1600),'gray');x=y=h=0
        P.paste(q,(x,y+11));ImageDraw.Draw(P).text((x,y),f'{p[1:]}#{i}',fill='yellow');x+=q.width+5;h=max(h,q.height)
P.save(f'{S}/{al}{n}.png');print(al,n+1)
