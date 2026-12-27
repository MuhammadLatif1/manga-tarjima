"""ISH=... python3 vositalar/zipla.py 17 - bobni uch alifbo papkasi bilan zip qiladi
zipla.py 17 qatlam - kirill va yangi_lotin faqat shaffof matn qatlami (png) bo'ladi"""
import os,sys;sys.path.insert(0,'.');ISH=os.environ['ISH']
import zipfile,glob,os,sys
c=int(sys.argv[1]);Q='qatlam' in sys.argv;out=f'{ISH}/{c}-bob.zip'
if os.path.exists(out): os.remove(out)
n={}
with zipfile.ZipFile(out,'w',zipfile.ZIP_STORED) as z:
    for a in('lotin','yangi_lotin','kirill'):
        p='qatlam_'+a if Q and a!='lotin' else a
        fs=sorted(f for f in os.listdir(f'{ISH}/natija/{p}') if f' c{c:03d} ' in f or f' c{c:03d}x' in f)
        for f in fs: z.write(f'{ISH}/natija/{p}/{f}',f'{a}/{f[:-4]}_{a}{f[-4:]}')
        n[a]=len(fs)
with zipfile.ZipFile(out) as z: t=z.testzip()
print(c,n,t,os.path.getsize(out)>>20,'MB')
