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
from PIL import Image, ImageDraw, ImageFont, ImageOps

from alifbo import ALIFBOLAR

FONT = Path(__file__).parent / "fonts" / "BalsamiqSans-Bold.ttf"
EXTS = {".png", ".jpg", ".jpeg", ".webp"}
TILE, OVERLAP = 1600, 300
MIN_FONT = 10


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


def erase(img, lines):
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
    flat = is_bg(px, bg).mean() > 0.8
    if flat:
        img[mask > 0] = bg
    else:
        x0, y0 = (max(0, min(b[i] for b in pads) - 20) for i in (0, 1))
        x1, y1 = (max(b[i] for b in pads) + 20 for i in (2, 3))
        img[y0:y1, x0:x1] = cv2.inpaint(img[y0:y1, x0:x1].copy(), mask[y0:y1, x0:x1], 5,
                                        cv2.INPAINT_TELEA)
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
        a, b, c, d = max(0, y - 3), y + h + 3, max(0, x - 3), x + w + 3
        blob = (lab[a:b, c:d] == i).astype(np.uint8)
        fat = cv2.dilate(blob, np.ones((5, 5), np.uint8)) > 0
        edge = fat & (blob == 0) & ok[a:b, c:d]
        if edge.any() and bubble[a:b, c:d][edge].mean() > 0.6:
            part[a:b, c:d][fat] = bg


def grow(img, box, bg):
    """Matn maydonini pufak chetigacha kengaytiradi (har tomonga ko'pi bilan 40%)."""
    H, W = img.shape[:2]
    x0, y0, x1, y1 = box
    mx, my = int(0.4 * (x1 - x0)), int(0.4 * (y1 - y0))
    lim = (max(0, x0 - mx), max(0, y0 - my), min(W, x1 + mx), min(H, y1 + my))
    ok = is_bg(img, bg)
    moved = True
    while moved:
        moved = False
        if x0 > lim[0] and ok[y0:y1, x0 - 1].all():
            x0 -= 1; moved = True
        if x1 < lim[2] and ok[y0:y1, x1].all():
            x1 += 1; moved = True
        if y0 > lim[1] and ok[y0 - 1, x0:x1].all():
            y0 -= 1; moved = True
        if y1 < lim[3] and ok[y1, x0:x1].all():
            y1 += 1; moved = True
    # chiziqqa tegib turmasligi uchun; asl qutidan kichraymaydi
    return (min(x0 + 3, box[0]), min(y0 + 3, box[1]), max(x1 - 3, box[2]), max(y1 - 3, box[3]))


def wrap(text, font, width):
    lines = []
    for word in text.split():
        if lines and font.getlength(f"{lines[-1]} {word}") <= width:
            lines[-1] += f" {word}"
        else:
            lines.append(word)
    return lines


def fit(text, w, h, biggest):
    for size in range(max(biggest, MIN_FONT), MIN_FONT - 1, -1):
        font = ImageFont.truetype(str(FONT), size)
        lines = wrap(text, font, w)
        step = round(size * 1.15)
        if len(lines) * step <= h and all(font.getlength(l) <= w for l in lines):
            return font, lines, step, True
    return font, lines, step, False


def put_text(draw, text, area, rows, bg, flat):
    x0, y0, x1, y1 = area
    line_h = int(np.median([r[3] - r[1] for r in rows]))
    font, lines, step, ok = fit(text, x1 - x0, y1 - y0, round(line_h * 1.1))
    ink, edge = ("black", "white") if bg.mean() > 127 else ("white", "black")
    y = (y0 + y1) / 2 - step * (len(lines) - 1) / 2
    for l in lines:
        draw.text(((x0 + x1) / 2, y), l, font=font, fill=ink, anchor="mm",
                  stroke_width=0 if flat else max(1, font.size // 10), stroke_fill=edge)
        y += step
    return ok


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
            box = (min(l[0] for l in ls), min(l[1] for l in ls),
                   max(l[2] for l in ls), max(l[3] for l in ls))
            bg, flat = erase(img, ls)
            jobs.append((b, box, bg, flat))
        for b, _, bg, flat in jobs:
            if flat:
                others = [q for o in blocks if o is not b for q in o["qatorlar"]]
                erase_leftovers(img, b["qatorlar"], bg, others)
        # boshqa pufak matni maydoniga kirib ketmaslik uchun band joylar belgilanadi
        areas = []
        for i, (b, box, bg, flat) in enumerate(jobs):
            if flat:
                probe = img.copy()
                for j, other in enumerate(jobs):
                    if j != i:
                        x0, y0, x1, y1 = areas[j] if j < i else other[1]
                        probe[y0:y1, x0:x1] = 255 - np.clip(bg, 0, 255) if abs(bg.mean() - 127) > 40 else 0
                box = grow(probe, box, bg)
            areas.append(box)
        for alifbo, convert in ALIFBOLAR.items():
            im = Image.fromarray(img)
            draw = ImageDraw.Draw(im)
            for (b, _, bg, flat), area in zip(jobs, areas):
                # avtomatik o'girish xato bo'lsa, matnlar.json da alohida yozish mumkin
                text = b.get(alifbo) or convert(b["uz"])
                if not put_text(draw, text, area, b["qatorlar"], bg, flat):
                    print(f"  DIQQAT {name} ({alifbo}): sig'madi, qisqartiring: {text!r}")
            opts = {} if name.lower().endswith(".png") else {"quality": 95}
            im.save(dst / alifbo / name, **opts)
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
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
