"""ISH=ishlar/tomN python3 vositalar/ocr.py 0..3 - rasmlarning choragini OCR qiladi (to'rttasi birga ishga tushiriladi)"""
import os,sys;sys.path.insert(0,'.');ISH=os.environ['ISH']
import sys,json,re,os,glob;sys.path.insert(0,'.');import manga
from rapidocr_onnxruntime import RapidOCR
w=int(sys.argv[1]);e=RapidOCR();out=f'{ISH}/ocr{w}.json';d=json.load(open(out)) if os.path.exists(out) else {}
for f in sorted(glob.glob(ISH+'/rasmlar/*.jpg'))[w::4]:
    k=os.path.basename(f)
    if k in d: continue
    B=[]
    for g in manga.group(manga.find_lines(e,manga.load(f),.45)):
        g=manga.reading_order(g);B.append({'en':' '.join(l['text'] for l in g),'uz':'','qatorlar':[l['box'] for l in g]})
    B.sort(key=lambda b:b['qatorlar'][0][1]);d[k]=B;json.dump(d,open(out,'w'),ensure_ascii=False)
