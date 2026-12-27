"""tarjima/*.txt -> matnlar.json. Format: '# p027' sarlavha, 'i|matn|belgi=..', '+x0,y0,x1,y1|matn' yangi blok, 'i<x0,y0,x1,y1' qator qo'shish, 'a+b' birlashtirish"""
import os,sys;sys.path.insert(0,'.');ISH=os.environ['ISH']
import json,glob,re
d={}
for f in glob.glob(ISH+'/ocr?.json'): d.update(json.load(open(f)))
d=dict(sorted(d.items()));G={re.search(r'- (p\d+)',k)[1]:k for k in d};pg=None;drop=[]
for f in sorted(glob.glob(ISH+'/tarjima/*.txt')):
    for ln in open(f):
        ln=ln.rstrip('\n')
        if not ln.strip(): continue
        try:
            if ln.startswith('#'): pg=d[G[ln[1:].strip()]];continue
            if m:=re.match(r'(\d+)<([\d,;]+)$',ln): pg[int(m[1])]['qatorlar']+=[list(map(int,r.split(','))) for r in m[2].split(';')];continue
            if m:=re.match(r'(\d+)=([\d,;]+)$',ln): pg[int(m[1])]['qatorlar']=[list(map(int,r.split(','))) for r in m[2].split(';')];continue
            if m:=re.match(r'(\d+)([=<])([\d,;]+)\|',ln):
                r=[list(map(int,x.split(','))) for x in m[3].split(';')];pg[int(m[1])]['qatorlar']=r if m[2]=='=' else pg[int(m[1])]['qatorlar']+r;ln=m[1]+ln[m.end()-1:]
            a=ln.split('|');b=None
            if a[0][0]=='+': b={'en':'(yangi)','uz':'','qatorlar':[list(map(int,r.split(','))) for r in a[0][1:].split(';')]};pg.append(b)
            else:
                ids=list(map(int,a[0].split('+')));b=pg[ids[0]]
                for i in ids[1:]: b['qatorlar']=b['qatorlar']+pg[i]['qatorlar'];pg[i]['uz']='';drop.append(pg[i])
            b['uz']=a[1]
            for x in a[2:]:
                k,_,v=x.partition('=');b[k]=json.loads(v) if v else True
        except Exception as e: raise SystemExit(f'{f}: {ln!r}: {e!r}')
json.dump({k:[b for b in v if not any(b is x for x in drop)] for k,v in d.items()},open(ISH+'/matnlar.json','w'),ensure_ascii=False,indent=1)
