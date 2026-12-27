"""ISH=... python3 vositalar/izla.py 0..3 - birinchi OCR ko'rmagan yozuvlarni izlaydi"""
import os,sys;sys.path.insert(0,'.');ISH=os.environ['ISH']
import sys,json,re,cv2;sys.path.insert(0,'.');import manga
from rapidocr_onnxruntime import RapidOCR
e=RapidOCR();d=json.load(open(ISH+'/matnlar.json'));ks=[k for k in d ][int(sys.argv[1])::4]
for k in ks:
    im=manga.load(ISH+'/rasmlar/'+k);known=[r for b in d[k] for r in b['qatorlar']];new=[]
    for s in (0.8,):
        s=s if im.shape[1]<2000 else s*.7
        for l in manga.ocr_lines(e,cv2.resize(im,None,fx=s,fy=s),.35):
            x=[round(v/s) for v in l['box']]
            if all(manga.overlap(x,o)<.3 for o in known): known.append(x);new.append((l['text'],x))
    print(re.search(r'- (p[\d-]+)',k)[1],new,flush=True)
