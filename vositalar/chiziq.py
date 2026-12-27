"""ISH=... python3 vositalar/chiziq.py - yozuv bilan birga rasm chizig'i ham o'chib ketgan joylarni topadi.
Har qatorda: o'chgan qora nuqtalar soni, bet, joyi. Kattalarini kes.py bilan ko'rib, joyni toraytirish kerak."""
import json, os, re, sys
from concurrent.futures import ProcessPoolExecutor
import cv2, numpy as np
sys.path.insert(0, "."); import manga
ISH = os.environ["ISH"]


def bet(a):
    k, v = a
    asl, yangi = (cv2.cvtColor(np.asarray(manga.load(f"{ISH}/{p}/{k}")), cv2.COLOR_BGR2GRAY) for p in ("rasmlar", "natija/lotin"))
    och = ((asl < 90) & (yangi > 200)).astype(np.uint8)
    for b in v:
        for x0, y0, x1, y1 in b["qatorlar"]:
            c = max(4, int(0.18 * (y1 - y0)))
            och[max(0, int(y0) - c):int(y1) + c, max(0, int(x0) - c):int(x1) + c] = 0
    n, _, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(och, np.ones((9, 9), np.uint8)))
    r = []
    for x, y, w, h, _ in st[1:]:
        s = int(och[y:y + h, x:x + w].sum())
        if s > 60 and max(w, h) > 30: r.append((s, re.search(r"p\d+", k)[0], f"{x},{y},{x + w},{y + h}"))
    return r


if __name__ == "__main__":
    d = json.load(open(f"{ISH}/matnlar.json"))
    with ProcessPoolExecutor(4) as p:
        for x in sorted(sum(p.map(bet, [(k, v) for k, v in d.items() if any(b["uz"] for b in v)]), []), reverse=True): print(*x)
