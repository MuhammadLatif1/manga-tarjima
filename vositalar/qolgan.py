"""ISH=... python3 vositalar/qolgan.py CHIQISH_PAPKASI - tarjima qilinmagan yozuvlar varag'i"""
import os,sys;sys.path.insert(0,'.');ISH=os.environ['ISH']
import json,re,sys,glob;sys.path.insert(0,'.');import manga
from PIL import Image,ImageDraw
S=sys.argv[1];d=json.load(open(ISH+'/matnlar.json'));x=y=h=n=0;P=Image.new('RGB',(1600,1600),'gray')
for k,v in d.items():
    p=re.search(r'- (p\d+)',k)[1];im=None
    for i,t in enumerate(v):
        if t['uz'] or re.fullmatch(r'[0-9 \W]*',t['en']): continue
        im=im or Image.open(ISH+'/rasmlar/'+k).convert('RGB');b=manga.bounds(t['qatorlar'])
        q=im.crop((max(0,b[0]-40),max(0,b[1]-40),b[2]+40,b[3]+40));q.thumbnail((130,110))
        if x+q.width>1600:x=0;y+=h+13;h=0
        if y+q.height+12>1600:P.save(f'{S}/un{n}.png');n+=1;P=Image.new('RGB',(1600,1600),'gray');x=y=h=0
        P.paste(q,(x,y+11));ImageDraw.Draw(P).text((x,y),f'{p[1:]}#{i}',fill='yellow');x+=max(q.width,45)+5;h=max(h,q.height)
P.save(f'{S}/un{n}.png');print('un',n+1)
