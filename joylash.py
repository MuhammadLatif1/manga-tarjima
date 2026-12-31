"""Bulut (pufak) shaklini topish va matnni shu shaklga eng katta shriftda joylash."""
import re
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = str(Path(__file__).parent / "fonts" / "BalsamiqSans-Bold.ttf")
MIN_FONT = 10
SQUEEZE = 0.84          # harflar biroz ensizroq: tor bulutga kattaroq shrift sig'adi
VOWELS = set("aeiouöаоуэеёюяиўAEIOUÖАОУЭЕЁЮЯИЎ")


def bubble_mask(img, bg, box, line_h, other_boxes):
    """Bulut ichidagi bo'sh joy: (maska, x siljish, y siljish)."""
    H, W = img.shape[:2]
    x0, y0, x1, y1 = box
    mx = int(max(0.6 * (x1 - x0), 1.5 * line_h))
    my = int(max(0.6 * (y1 - y0), 1.5 * line_h))
    wx0, wy0, wx1, wy1 = max(0, x0 - mx), max(0, y0 - my), min(W, x1 + mx), min(H, y1 + my)
    part = img[wy0:wy1, wx0:wx1].astype(int)
    free = (np.abs(part - bg).max(axis=2) < 40).astype(np.uint8)
    # chiziqdagi mayda uzilishlardan tashqariga "oqib" ketmaslik uchun
    k = max(3, int(0.35 * line_h)) | 1
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    free = cv2.morphologyEx(free, cv2.MORPH_OPEN, kernel)
    _, lab = cv2.connectedComponents(free, connectivity=4)
    own = (slice(y0 - wy0, y1 - wy0), slice(x0 - wx0, x1 - wx0))
    ids = lab[own][lab[own] > 0]
    mask = (lab == np.bincount(ids).argmax()) if len(ids) else np.zeros(lab.shape, bool)
    # chetidan masofa
    pad = max(4, int(0.35 * line_h))
    mask = cv2.erode(mask.astype(np.uint8), np.ones((2 * pad + 1,) * 2, np.uint8),
                     borderType=cv2.BORDER_CONSTANT, borderValue=0) > 0
    mask[own] = True
    # qo'shni matnlar bilan joy bo'lishiladi: har nuqta eng yaqin matnga tegishli
    yy, xx = np.mgrid[wy0:wy1, wx0:wx1]

    def dist(b):
        return np.hypot(np.maximum(0, np.maximum(b[0] - xx, xx - b[2])),
                        np.maximum(0, np.maximum(b[1] - yy, yy - b[3])))
    mine = dist(box)
    for o in other_boxes:
        # oynadan sal tashqaridagi qo'shni ham hisobga olinadi: yozuvlar ustma-ust tushmasin
        if o[0] < wx1 + mx and o[2] > wx0 - mx and o[1] < wy1 + my and o[3] > wy0 - my:
            mask &= mine + 0.15 * line_h < dist(o)
    return mask, wx0, wy0


@lru_cache(maxsize=256)
def font_of(size):
    return ImageFont.truetype(FONT, size)


@lru_cache(maxsize=100_000)
def width(text, size):
    return font_of(size).getlength(text) * SQUEEZE


def syllables(word):
    """O'zbekcha bo'g'inlash: undosh+unli oldidan bo'linadi."""
    m = re.match(r"(.*[^\W\d])-\w{1,3}\W*$", word)      # "ishlaydi-ku", "bo'lsa-chi": faqat o'zagi bo'linadi
    if m:
        return syllables(m[1])
    if re.search(r"[^\W\d]-\w", word):          # "bitmas-tuganmas" faqat o'z chizig'idan bo'linadi
        return []
    units = re.findall(r"[oOgG]‘|[sS][hH]|[cC][hH]|.’?", word)
    vowel = [u[0] in VOWELS for u in units]
    cuts = []
    for i in range(2, len(units) - 1):
        ng = units[i] in "gG" and units[i - 1] in "nN"
        if (units[i][0].isalpha() and units[i] not in "ъьЪЬ" and not vowel[i] and vowel[i + 1] and not ng
                and all(u[0].isalpha() for u in units[i - 2:i]) and any(vowel[:i])):
            cuts.append(len("".join(units[:i])))
    return [c for c in cuts if c >= 3 and len(word.rstrip(".,!?…")) - c >= 3]


def fill(words, widths, size, hyphen):
    """So'zlarni berilgan kengliklarga aynan shuncha qator qilib joylaydi, bo'lmasa None."""
    words, lines = list(words), []
    for w in widths:
        line = ""
        while words:
            joined = f"{line} {words[0]}" if line else words[0]
            if width(joined, size) <= w:
                line = joined
                words.pop(0)
                continue
            m = re.match(r"(\W*\w[\w‘’]{2,}-)(\w[\w‘’]{3,}.*)$", words[0])
            if m and width((f"{line} " if line else "") + m[1], size) <= w:
                line, words[0] = (f"{line} " if line else "") + m[1], m[2]
                break
            if hyphen:
                for c in reversed(syllables(words[0])):
                    head = (f"{line} " if line else "") + words[0][:c] + "-"
                    if width(head, size) <= w:
                        line, words[0] = head, words[0][c:]
                        hyphen = False       # har matnda ko'pi bilan bitta bo'linish
                        break
            break
        if not line:
            return None
        lines.append(line)
    return None if words else lines


def layout(text, mask, center, biggest):
    """Eng katta shrift. Qaytaradi: (o'lcham, qatorlar, x, birinchi qator y, sig'dimi)."""
    H, W = mask.shape
    words = text.split()
    ys, xs = np.nonzero(mask)
    cxs = {int(center[0]), int(np.median(xs)), int(center[0] + np.median(xs)) // 2}
    mid, spread = (ys.min() + ys.max()) / 2, ys.max() - ys.min()
    cys = [center[1], mid, (center[1] + mid) / 2, np.median(ys)]
    cys += [mid - 0.1 * spread, mid + 0.1 * spread]
    half = {}
    for cx in cxs:
        left = np.where(mask[:, cx::-1].all(1), cx + 1, (~mask[:, cx::-1]).argmax(1))
        right = np.where(mask[:, cx:].all(1), W - cx, (~mask[:, cx:]).argmax(1))
        half[cx] = np.minimum(left, right)

    def best(size, hyphen, centered=1):
        found = []
        for cx in cxs:
            for cy in cys:
                for n in range(1, 13):
                    top = cy - n * size / 2
                    if top < 0 or top + n * size > H:
                        break
                    ws = [2 * half[cx][int(top + i * size):int(np.ceil(top + (i + 1) * size))].min()
                          for i in range(n)]
                    if min(ws) <= 0:
                        continue
                    lines = fill(words, ws, size, hyphen)
                    if lines:
                        used = [width(l, size) for l in lines]
                        ragged = np.std(used) / max(used)
                        off = abs(cy - center[1]) / H + abs(cx - center[0]) / W
                        cost = ragged + centered * off + 0.3 * sum(l.endswith("-") for l in lines)
                        found.append((cost, lines, cx, top))
        return min(found, key=lambda f: f[0]) if found else None

    result = {}
    for hyphen in (False, True):
        for size in range(biggest, MIN_FONT - 1, -1):
            hit = best(size, hyphen)
            if hit:
                # sal kichikroq shrift markazga yaxshiroq tushsa, o'shanisi olinadi
                small = max(MIN_FONT, round(size * 0.93))
                alt = best(small, hyphen, 4)
                hit = best(size, hyphen, 4)
                if alt and alt[0] + 0.15 < hit[0]:
                    size, hit = small, alt
                result[hyphen] = (size, *hit[1:], True)
                break
    # so'z faqat shrift sezilarli kattalashsa bo'linadi
    if result:
        plain, split = result.get(False), result.get(True)
        return split if not plain or split and split[0] >= 1.2 * plain[0] else plain
    size = MIN_FONT
    lines = [""]
    for w in words:
        j = f"{lines[-1]} {w}".strip()
        if width(j, size) <= max(20, xs.max() - xs.min()):
            lines[-1] = j
        else:
            lines.append(w)
    return size, lines, int(center[0]), center[1] - len(lines) * size / 2, False


def draw_line(im, text, cx, cy, size, ink, edge=None):
    font = font_of(size)
    stroke = max(1, size // 9) if edge else 0
    w, h = int(font.getlength(text)) + 2 * size, 2 * size
    tw = max(1, round(w * SQUEEZE))
    pos = (round(cx - tw / 2), round(cy - h / 2))
    for color, sw in ((edge, stroke), (ink, 0)):
        if color:
            m = Image.new("L", (w, h), 0)
            # bosh harflar bo'yi markazga tushishi uchun tayanch chiziq hisoblanadi
            base = h / 2 - font.getbbox("H", anchor="ls")[1] / 2
            ImageDraw.Draw(m).text((w / 2, base), text, font=font, fill=255, anchor="ms", stroke_width=sw)
            im.paste(color, pos, m.resize((tw, h), Image.LANCZOS))
