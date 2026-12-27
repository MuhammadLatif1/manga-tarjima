"""ISH=... python3 vositalar/royxat.py c017 - bobdagi inglizcha matnlar: raqam, matn, [x0,y0,x1,y1]"""
import os,sys;sys.path.insert(0,'.');ISH=os.environ['ISH']
import json,re,glob,sys
d={}
for f in glob.glob(ISH+'/ocr?.json'): d.update(json.load(open(f)))
for k,v in sorted(d.items()):
    if not any(f' {c} ' in k for c in sys.argv[1:]): continue
    print('#',re.search(r'- (p[\d-]+)',k)[1])
    for i,b in enumerate(v):
        q=b['qatorlar'];print(f"{i} {b['en']} [{min(r[0] for r in q)},{min(r[1] for r in q)},{max(r[2] for r in q)},{max(r[3] for r in q)}]")
