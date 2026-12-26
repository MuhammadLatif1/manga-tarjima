"""O'zbekcha matnni uch alifboga o'girish. Kirish: amaldagi lotin (o', g', sh, ch)."""
import re

APOS = "'`´ʻʼ’‘"

YANGI = {"o‘": "ö", "g‘": "ğ", "sh": "ş", "ch": "ç"}   # 2026-yil 21-oktabrdagi qonun

KIRILL = {"o‘": "ў", "g‘": "ғ", "sh": "ш", "ch": "ч", "yo": "ё", "yu": "ю", "ya": "я", "ye": "е",
          **dict(zip("abcdefghijklmnopqrstuvwxyz", "абсдефгҳижклмнопқрстуввхйз"))}


def lotin(text):
    """Tutuq belgilarini bir xillashtiradi: o‘ g‘, qolganlari ’."""
    text = re.sub(rf"(?<=[oOgG])[{APOS}]", "‘", text)
    return re.sub(rf"(?<=\w)(?<![oOgG])[{APOS}](?=\w)", "’", text).strip()


def _swap(text, table):
    keys = "|".join(sorted(map(re.escape, table), key=len, reverse=True))

    def one(m):
        new = table[m[0].lower()]
        return new.upper() if m[0][0].isupper() else new
    return re.sub(keys, one, text, flags=re.I)


def yangi_lotin(text):
    # s’h (Is’hoq) dagi belgi faqat sh bilan adashmaslik uchun edi
    return re.sub(r"(?<=s)’(?=h)", "", _swap(lotin(text), YANGI), flags=re.I)


def kirill(text):
    text = lotin(text)
    text = re.sub(r"(?<=s)’(?=h)", "\0", text, flags=re.I)
    text = re.sub(r"(y)(?=o‘)", lambda m: "Й" if m[0] == "Y" else "й", text, flags=re.I)
    # so'z boshida va unlidan keyin e -> э
    text = re.sub(r"(?<![^\W\d_])(?<!’)e|(?<=[aeiou])e|(?<=o‘)e",
                  lambda m: "Э" if m[0] == "E" else "э", text, flags=re.I)
    text = _swap(text, KIRILL).replace("\0", "")
    return re.sub(r"(?<=\w)’(?=\w)", lambda m: "Ъ" if text.isupper() else "ъ", text)


ALIFBOLAR = {"lotin": lotin, "yangi_lotin": yangi_lotin, "kirill": kirill}
