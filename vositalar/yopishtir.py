"""python3 vositalar/yopishtir.py <lotin rasmlar papkasi> <qatlam papkasi> <natija papkasi>
O'zgartirilgan lotin rasmlar ustiga kirill yoki yangi lotin qatlamini yopishtiradi. Juftlik bob va bet raqamidan topiladi."""
import os, re, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image


def kalit(f):
    m = re.search(r" (c\d+(?:x\d+)?) .*?- (p\d+)", f)
    return m and m.groups()


def yopishtir(rasm, qatlam):
    rasm, qatlam = rasm.convert("RGB"), qatlam.convert("RGBA")
    if abs(rasm.width * qatlam.height - rasm.height * qatlam.width) > 0.01 * rasm.width * qatlam.height:
        raise ValueError(f"rasm nisbati boshqa ({rasm.size}, qatlam {qatlam.size}): kesilgan bo'lsa kerak")
    if rasm.size != qatlam.size:
        qatlam = qatlam.convert("RGBa").resize(rasm.size, Image.LANCZOS).convert("RGBA")
    rasm.paste(qatlam, (0, 0), qatlam)
    return rasm


def asosiy(rasmlar, qatlamlar, natija):
    os.makedirs(natija, exist_ok=True)
    alifbo = "kirill" if any("_kirill" in f for f in os.listdir(qatlamlar)) else "yangi_lotin"
    q = {kalit(f): f for f in os.listdir(qatlamlar) if f.endswith(".png") and kalit(f)}
    r = {kalit(f): f for f in sorted(os.listdir(rasmlar)) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))}

    def bir(k):
        try:
            im = yopishtir(Image.open(f"{rasmlar}/{r[k]}"), Image.open(f"{qatlamlar}/{q[k]}"))
        except Exception as e:
            print(f"XATO {r[k]}: {e}")
            return 0
        nom = re.sub(r"_(lotin|kirill)$", "", os.path.splitext(r[k])[0])
        im.save(f"{natija}/{nom}_{alifbo}.jpg", quality=95, subsampling=0)
        return 1
    with ThreadPoolExecutor(4) as p:
        n = sum(p.map(bir, [k for k in r if k in q]))
    print(f"{n} ta tayyor")
    for k in r:
        if k not in q: print(f"QATLAM YO'Q {r[k]}")
    for k in q:
        if k not in r: print(f"RASM YO'Q {q[k]}")


if __name__ == "__main__":
    if len(sys.argv) != 4: sys.exit(__doc__)
    asosiy(*sys.argv[1:])
