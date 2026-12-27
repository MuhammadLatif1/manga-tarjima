#!/usr/bin/env python3
"""Manga tarjimasi: inglizcha -> o'zbekcha.

  1) python manga.py ajrat     rasmlar/ dagi yozuvlarni matnlar.json ga chiqaradi
  2) matnlar.json dagi "uz" maydonlari to'ldiriladi (tarjima)
  3) python manga.py birlashtir  tarjimani rasmga joylaydi va uch alifboda saqlaydi:
                             natija/lotin, natija/yangi_lotin, natija/kirill
"""
import argparse
import json
import re
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

from alifbo import ALIFBOLAR
from joylash import MIN_FONT, bubble_mask, draw_line, layout, width

EXTS = {".png", ".jpg", ".jpeg", ".webp"}
TILE, OVERLAP = 1600, 300


def natural(name):
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", name)]


def load(path):
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im)
        return np.array(im.convert("RGB"))


# ---------- 1-bosqich: ajratish ----------

def overlap(a, b):
    """Kesishma yuzasining kichik qutiga nisbati."""
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0
    return w * h / min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))


def ocr_lines(engine, img, min_score):
    """Uzun (webtun) sahifalar bo'laklab o'qiladi, chegarada kesilgan qatorlar tashlanadi."""
    H, W = img.shape[:2]
    lines, top = [], 0
    while True:
        bottom = min(top + TILE, H)
        if H - bottom < OVERLAP:
            bottom = H
        result, _ = engine(img[top:bottom, :, ::-1].copy())
        for quad, text, score in result or []:
            if float(score) < min_score or not re.search(r"[A-Za-z0-9?!]", text):
                continue
            q = np.array(quad)
            x0, y0 = np.floor(q.min(0)).astype(int)
            x1, y1 = np.ceil(q.max(0)).astype(int)
            if (top > 0 and y0 <= 3) or (bottom < H and y1 >= bottom - top - 3):
                continue
            box = [max(0, int(x0)), max(0, int(y0)) + top, min(W, int(x1)), min(H, int(y1) + top)]
            if box[2] <= box[0] or box[3] <= box[1]:
                continue
            if all(overlap(box, l["box"]) < 0.5 for l in lines):
                lines.append({"box": box, "text": text.strip()})
        if bottom == H:
            return lines
        top = bottom - OVERLAP


def find_lines(engine, img, min_score):
    """Ikki xil kattalikda o'qiydi: birida tushib qolgan qator ikkinchisidan olinadi."""
    base = min(2.5, max(1.0, 2480 / img.shape[1]))
    lines = []
    for scale in (base, base * 0.75):
        view = cv2.resize(img, None, fx=scale, fy=scale,
                          interpolation=cv2.INTER_CUBIC if scale > 1 else cv2.INTER_AREA)
        for l in ocr_lines(engine, view, min_score):
            l["box"] = [round(v / scale) for v in l["box"]]
            if all(overlap(l["box"], o["box"]) < 0.3 for o in lines):
                lines.append(l)
    return lines


def same_bubble(a, b):
    (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = a, b
    ha, hb = ay1 - ay0, by1 - by0
    h = min(ha, hb)
    if max(ha, hb) > 1.8 * h:
        return False
    xgap = max(ax0, bx0) - min(ax1, bx1)
    ygap = max(ay0, by0) - min(ay1, by1)
    if ygap < -0.5 * h:                      # bitta qatorning bo'laklari
        return xgap < 0.8 * h
    return ygap < 0.7 * h and -xgap > 0.4 * min(ax1 - ax0, bx1 - bx0)


def group(lines):
    groups = []
    for line in lines:
        near = [g for g in groups if any(same_bubble(line["box"], o["box"]) for o in g)]
        groups = [g for g in groups if not any(g is n for n in near)]
        groups.append([line] + [o for n in near for o in n])
    return groups


def reading_order(g):
    """Qatorlarni yuqoridan pastga, bitta qator ichida chapdan o'ngga."""
    rows = []
    for l in sorted(g, key=lambda l: l["box"][1] + l["box"][3]):
        mid = (l["box"][1] + l["box"][3]) / 2
        if rows and mid < rows[-1][0]["box"][3] - 0.25 * (l["box"][3] - l["box"][1]):
            rows[-1].append(l)
        else:
            rows.append([l])
    return [l for r in rows for l in sorted(r, key=lambda l: l["box"][0])]


def extract(args):
    from rapidocr_onnxruntime import RapidOCR

    pages = sorted((p for p in Path(args.rasmlar).glob("*") if p.suffix.lower() in EXTS),
                   key=lambda p: natural(p.name))
    if not pages:
        sys.exit(f"'{args.rasmlar}' papkasida rasm topilmadi.")
    out = Path(args.json)
    data = json.loads(out.read_text("utf-8")) if out.exists() else {}
    engine = RapidOCR()
    for p in pages:
        if p.name in data and not args.qayta:
            print(f"{p.name}: oldin ajratilgan, o'tkazib yuborildi")
            continue
        blocks = []
        for g in group(find_lines(engine, load(p), args.aniqlik)):
            g = reading_order(g)
            blocks.append({"en": " ".join(l["text"] for l in g), "uz": "",
                           "qatorlar": [l["box"] for l in g]})
        blocks.sort(key=lambda b: b["qatorlar"][0][1])
        data[p.name] = blocks
        # har sahifadan keyin saqlanadi: to'xtab qolsa ham ish yo'qolmaydi
        out.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
        print(f"{p.name}: {len(blocks)} ta matn")


# ---------- 3-bosqich: birlashtirish ----------

def is_bg(px, bg):
    return np.abs(px.astype(int) - bg).max(axis=-1) < 40


def patch_texture(img, mask, avoid):
    """Harflar o'rnini chetdan ichkariga qarab, yaqin atrofdagi o'xshash naqsh bilan to'ldiradi."""
    H, W = mask.shape
    busy = (mask > 0).astype(np.float32)
    for x0, y0, x1, y1 in avoid:             # boshqa yozuvlardan nusxa olinmaydi
        busy[max(0, y0 - 6):y1 + 6, max(0, x0 - 6):x1 + 6] = 1
    todo = (mask > 0).astype(np.uint8)
    src = img.copy()
    R, REACH = 14, 130                       # bo'lak yarmi va qidiruv masofasi
    while todo.any():
        # chegaradagi nuqtalardan atrofi eng ko'p ma'lum bo'lgani tanlanadi
        rim = (todo > 0) & (cv2.erode(todo, np.ones((3, 3), np.uint8)) == 0)
        seen = cv2.boxFilter(1.0 - todo, cv2.CV_32F, (2 * R + 1,) * 2)
        ys, xs = np.nonzero(rim if rim.any() else todo)
        picked = np.zeros_like(todo)
        for n in np.argsort(-seen[ys, xs]):
            y, x = ys[n], xs[n]
            if picked[y, x]:
                continue
            a, b, c, d = max(0, y - R), min(H, y + R + 1), max(0, x - R), min(W, x + R + 1)
            picked[a:b, c:d] = 1
            hole = todo[a:b, c:d] > 0
            if not hole.any():
                continue
            A, B, C, D = max(0, a - REACH), min(H, b + REACH), max(0, c - REACH), min(W, d + REACH)
            known = np.repeat((~hole).astype(np.float32)[..., None], 3, 2)
            used = cv2.matchTemplate(busy[A:B, C:D], np.ones((b - a, d - c), np.float32), cv2.TM_CCORR)
            cost = cv2.matchTemplate(src[A:B, C:D].astype(np.float32), img[a:b, c:d].astype(np.float32),
                                     cv2.TM_SQDIFF, mask=known)
            yy, xx = np.mgrid[:cost.shape[0], :cost.shape[1]]
            far = np.hypot(yy + A - a, xx + C - c) / REACH
            cost = np.nan_to_num(cost, nan=np.inf) / max(1, known.sum()) + 400 * far
            cost[used > 0.5] = np.inf
            if np.isfinite(cost).any():
                py, px = np.unravel_index(cost.argmin(), cost.shape)
                img[a:b, c:d][hole] = src[A + py:A + py + b - a, C + px:C + px + d - c][hole]
            else:
                img[a:b, c:d] = cv2.inpaint(img[a:b, c:d].copy(), hole.astype(np.uint8), 5, cv2.INPAINT_TELEA)
            todo[a:b, c:d] = 0


def tile(img, lines, src):
    """Qatorlar o'rnini `src` (toza joy) dagi takrorlanuvchi naqsh bilan to'ldiradi."""
    x0, y0, x1, y1 = src
    s = img[y0:y1, x0:x1].astype(np.float32)

    def period(a):                           # naqsh necha nuqtada takrorlanadi
        best = range(4, max(5, a.shape[0] * 2 // 3))
        return min(best, key=lambda p: np.abs(a[p:] - a[:-p]).mean() + 0.02 * p)

    py, px = period(s), period(s.transpose(1, 0, 2))
    clean = img[y0:y1, x0:x1].copy()
    for a, b, c, d in lines:
        yy, xx = np.mgrid[b:d, a:c]
        img[b:d, a:c] = clean[(yy - y0) % py, (xx - x0) % px]


def art_near(img, lines, pads, mask, bg):
    """Tozalash hoshiyasiga tushgan bulut chizig'i va rasm qismlari: ular o'chirilmaydi."""
    H, W = img.shape[:2]
    m = int(1.5 * np.median([l[3] - l[1] for l in lines]))
    x0, y0 = max(0, min(p[0] for p in pads) - m), max(0, min(p[1] for p in pads) - m)
    x1, y1 = min(W, max(p[2] for p in pads) + m), min(H, max(p[3] for p in pads) + m)
    n, lab, st, _ = cv2.connectedComponentsWithStats((~is_bg(img[y0:y1, x0:x1], bg)).astype(np.uint8), connectivity=8)
    part = mask[y0:y1, x0:x1] > 0
    inside = np.bincount(lab[part], minlength=n)
    at_edge = (st[:, 0] == 0) | (st[:, 1] == 0) | (st[:, 0] + st[:, 2] == x1 - x0) | (st[:, 1] + st[:, 3] == y1 - y0)
    art = at_edge & (inside < 0.65 * st[:, 4])
    art[0] = False
    keep = np.zeros((H, W), bool)
    keep[y0:y1, x0:x1] = (cv2.dilate(art[lab].astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) & part
    for a, b, c, d in lines:                 # yozuvning o'zi ustida hech narsa qolmaydi
        keep[int(b):int(d), int(a):int(c)] = False
    return keep


def erase(img, lines, textured=False, avoid=(), whole=False):
    """Eski matnni o'chiradi. Qaytaradi: (fon rangi, fon bir tekismi)."""
    H, W = img.shape[:2]
    pads = []
    for x0, y0, x1, y1 in lines:
        p = max(2, round(0.1 * (y1 - y0)))
        pads.append((max(0, x0 - p), max(0, y0 - p), min(W, x1 + p), min(H, y1 + p)))
    mask = np.zeros((H, W), np.uint8)
    for x0, y0, x1, y1 in pads:
        mask[y0:y1, x0:x1] = 255
    ring = (cv2.dilate(mask, np.ones((7, 7), np.uint8)) > 0) & (mask == 0)
    px = img[ring]
    if not len(px):
        px = img[mask > 0]
    bg = np.median(px, axis=0).astype(int)
    flat = not textured and not whole and is_bg(px, bg).mean() > 0.8
    if flat:
        keep = art_near(img, lines, pads, mask, bg) if bg.mean() > 127 else mask < 0
        saved = img[keep]
        img[mask > 0] = bg
        img[keep] = saved
    else:
        # naqshli fonda faqat harflarning o'zi (va oq hoshiyasi) almashtiriladi
        lh = int(np.median([l[3] - l[1] for l in lines]))
        lum = img.mean(axis=2)
        ink = (lum < 110 if bg.mean() > 90 else lum > 150).astype(np.uint8)
        _, lab, st, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
        inside = np.bincount(lab[mask > 0], minlength=len(st))
        letter = ((st[:, 3] > 0.2 * lh) | (st[:, 2:4].min(axis=1) >= 10)) & (st[:, 3] < 2.5 * lh) & (inside > 0.65 * st[:, 4])
        # "Z=27" dagi "=" kabi yassi belgilar
        letter |= (st[:, 2] > 0.3 * lh) & (st[:, 2] < lh) & (st[:, 3] > 0.08 * lh) & (inside == st[:, 4])
        letter[0] = False
        k = max(9, int(0.28 * lh)) | 1
        if letter.any() and not whole:       # whole: ko'rsatilgan joy to'liq almashtiriladi
            mask = cv2.dilate(letter[lab].astype(np.uint8), np.ones((k, k), np.uint8)) * 255
        patch_texture(img, mask, avoid)
    return bg, flat


def erase_leftovers(img, lines, bg, others):
    """OCR ko'rmay qolgan mayda qatorlarni ("I", "YOU!") shu pufak ichidan tozalaydi."""
    H, W = img.shape[:2]
    lh = int(np.median([l[3] - l[1] for l in lines]))
    x0, y0 = max(0, min(l[0] for l in lines) - lh), max(0, min(l[1] for l in lines) - int(1.6 * lh))
    x1, y1 = min(W, max(l[2] for l in lines) + lh), min(H, max(l[3] for l in lines) + int(1.6 * lh))
    part = img[y0:y1, x0:x1]
    ok = is_bg(part, bg)
    _, inside = cv2.connectedComponents(ok.astype(np.uint8), connectivity=4)
    lx0, ly0, lx1, ly1 = lines[len(lines) // 2]
    ids = inside[ly0 - y0:ly1 - y0, lx0 - x0:lx1 - x0]
    ids = ids[ids > 0]
    if not len(ids):
        return
    bubble = inside == np.bincount(ids).argmax()
    n, lab, st, _ = cv2.connectedComponentsWithStats((~ok).astype(np.uint8), connectivity=8)
    for i in range(1, n):
        x, y, w, h, _ = st[i]
        if x == 0 or y == 0 or x + w == x1 - x0 or y + h == y1 - y0 or h > 1.4 * lh or w > 4 * lh:
            continue                         # pufak chizig'i yoki rasm qismi
        if any(overlap((x + x0, y + y0, x + w + x0, y + h + y0), o) > 0 for o in others):
            continue
        side = max(min(l[0] for l in lines) - x0 - x - w, x + x0 - max(l[2] for l in lines))
        dot = h < 0.2 * lh and w < 0.25 * lh
        if h < 0.5 * lh and w < 0.5 * lh and side > (0.9 if dot else 0.35) * lh:
            continue                         # yon tomondagi mayda shakl yozuv emas (ko'z, ter tomchisi)
        a, b, c, d = max(0, y - 3), y + h + 3, max(0, x - 3), x + w + 3
        blob = (lab[a:b, c:d] == i).astype(np.uint8)
        fat = cv2.dilate(blob, np.ones((5, 5), np.uint8)) > 0
        edge = fat & (blob == 0) & ok[a:b, c:d]
        if edge.any() and bubble[a:b, c:d][edge].mean() > 0.6:
            part[a:b, c:d][fat] = bg


def bounds(rows):
    return (min(r[0] for r in rows), min(r[1] for r in rows),
            max(r[2] for r in rows), max(r[3] for r in rows))


def layer(render, lotin, clean, jobs):
    """Lotin rasm ustiga qo'yiladigan shaffof qatlam: faqat matnli joylar bo'yalgan bo'ladi."""
    diff = (np.abs(render.astype(int) - lotin).max(axis=2) > 0).astype(np.uint8)
    cover = cv2.dilate(diff, np.ones((7, 7), np.uint8)) > 0
    for b, _, bg, flat in jobs:
        if flat:                              # bulut ichida lotin yozuvining hammasi yopiladi
            for x0, y0, x1, y1 in b["qatorlar"]:
                part = clean[y0:y1, x0:x1]
                cover[y0:y1, x0:x1] |= is_bg(part, bg)
    return np.dstack([render * cover[..., None], cover.astype(np.uint8) * 255])


def merge(args):
    src, dst = Path(args.rasmlar), Path(args.natija)
    if not Path(args.json).exists():
        sys.exit(f"{args.json} yo'q. Avval: python manga.py ajrat")
    if src.resolve() == dst.resolve():
        sys.exit("Natija papkasi asl rasmlar papkasidan boshqa bo'lishi kerak.")
    for alifbo in ALIFBOLAR:
        (dst / alifbo).mkdir(parents=True, exist_ok=True)
    data = json.loads(Path(args.json).read_text("utf-8"))
    for name, blocks in data.items():
        if not (src / name).exists():
            print(f"{name}: rasm topilmadi, o'tkazib yuborildi")
            continue
        img = load(src / name)
        todo = [b for b in blocks if b["uz"].strip()]
        jobs = []
        for b in todo:
            ls = b["qatorlar"]
            box = b.get("joy") or bounds(ls)
            if "nusxa" in b:                  # toza joydan naqsh olinadi
                tile(img, ls, b["nusxa"])
                jobs.append((b, box, np.median(img[box[1]:box[3], box[0]:box[2]].reshape(-1, 3), axis=0).astype(int), False))
                continue
            bg, flat = erase(img, ls, b.get("naqsh", False), [q for o in blocks for q in o["qatorlar"]] + b.get("chetla", []), b.get("butun", False))
            jobs.append((b, box, bg, flat))
        for b, _, bg, flat in jobs:
            if flat and b.get("tozala", True):
                others = [q for o in blocks if o is not b for q in o["qatorlar"]]
                erase_leftovers(img, b["qatorlar"], bg, others)
        # har matn uchun bulut shakli topiladi, shrift shu shaklga moslanadi
        every = [bounds(b["qatorlar"]) for b in blocks]
        spots = []
        for b, box, bg, flat in jobs:
            line_h = int(np.median([r[3] - r[1] for r in b["qatorlar"]]))
            if flat and not b.get("quti"):
                own = bounds(b["qatorlar"])      # "joy" berilganda ham o'z yozuvi to'siq emas
                others = [o for o in every if o != own]
                mask, ox, oy = bubble_mask(img, bg, box, line_h, others)
            else:
                mask, ox, oy = np.ones((box[3] - box[1], box[2] - box[0]), bool), box[0], box[1]
            if not mask.any():
                mask[:] = True
            spots.append((mask, ox, oy, round(line_h * args.shrift)))
        renders = {}
        for alifbo, convert in ALIFBOLAR.items():
            im = Image.fromarray(img)
            sizes, drawn = [], []
            for (b, box, bg, flat), (mask, ox, oy, biggest) in zip(jobs, spots):
                area = (max(0, ox - 60), max(0, oy - 60), min(im.width, ox + mask.shape[1] + 60),
                        min(im.height, oy + mask.shape[0] + 60))
                before = np.array(im.crop(area)).astype(int) if flat else None
                # avtomatik o'girish xato bo'lsa, matnlar.json da alohida yozish mumkin
                text = (b.get(alifbo) or convert(b["uz"])).upper()
                if "chap" in b:               # ro'yxat qatori: chapdan, belgilangan o'lchamda
                    draw_line(im, text, box[0] + width(text, b["chap"]) / 2, (box[1] + box[3]) / 2,
                              b["chap"], "black" if bg.mean() > 127 else "white")
                    continue
                center = ((box[0] + box[2]) / 2 - ox, (box[1] + box[3]) / 2 - oy)
                size, lines, cx, top, ok = layout(text, mask, center, max(biggest, MIN_FONT))
                sizes.append(size)
                if not ok:
                    print(f"  DIQQAT {name} ({alifbo}): sig'madi, qisqartiring: {text!r}")
                ink, edge = ("black", "white") if bg.mean() > 127 else ("white", "black")
                for k, l in enumerate(lines):
                    half, mid = width(l, size) / 2, oy + top + (k + 0.5) * size
                    spot = (cx + ox - half, mid - 0.36 * size, cx + ox + half, mid + 0.36 * size)
                    for other, seen in drawn:
                        if other is not b and overlap(spot, seen) > 0:
                            print(f"  USTMA-UST {name} ({alifbo}): {l!r}")
                    drawn.append((b, spot))
                    draw_line(im, l, cx + ox, oy + top + (k + 0.5) * size, size, ink, None if flat else edge)
                if flat:                      # yozuv bulut chizig'iga yoki tashqariga chiqdimi
                    clean = img[area[1]:area[3], area[0]:area[2]]
                    out = (np.abs(np.array(im.crop(area)) - before).max(axis=2) > 90) & ~is_bg(clean, bg)
                    if out.sum() > 12:
                        print(f"  CHIQDI {name} ({alifbo}): {int(out.sum())} nuqta: {text!r}")
            if args.batafsil:
                print(f"  {name} {alifbo}: shriftlar {sizes}")
            opts = {} if name.lower().endswith(".png") else {"quality": 95}
            im.save(dst / alifbo / name, **opts)
            renders[alifbo] = np.array(im)
            if args.qatlam and alifbo != "lotin":
                out = dst / f"qatlam_{alifbo}"
                out.mkdir(exist_ok=True)
                Image.fromarray(layer(renders[alifbo], renders["lotin"], img, jobs)).save(out / f"{Path(name).stem}.png", compress_level=4)
        print(f"{name}: {len(todo)}/{len(blocks)} ta matn joylandi")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for cmd, fn in (("ajrat", extract), ("birlashtir", merge)):
        p = sub.add_parser(cmd)
        p.set_defaults(fn=fn)
        p.add_argument("--rasmlar", default="rasmlar")
        p.add_argument("--json", default="matnlar.json")
        if fn is extract:
            p.add_argument("--aniqlik", type=float, default=0.5, help="OCR ishonch chegarasi (0-1)")
            p.add_argument("--qayta", action="store_true", help="qaytadan ajratish (tarjima o'chadi!)")
        else:
            p.add_argument("--natija", default="natija")
            p.add_argument("--shrift", type=float, default=1.35,
                           help="eng katta shrift, asl qator bo'yiga nisbatan (standart 1.35)")
            p.add_argument("--qatlam", action="store_true",
                           help="kirill va yangi lotin uchun faqat matnli joylardan shaffof qatlam ham saqlanadi")
            p.add_argument("--batafsil", action="store_true", help="shrift o'lchamlarini ko'rsatish")
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
