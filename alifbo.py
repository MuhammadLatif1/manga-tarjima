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


# qoidaga bo'ysunmaydigan so'zlar (ц, ь va h.k.); kerak bo'lsa ro'yxatni to'ldiring
MAXSUS = {"sheelit": "шеелит", "volfram": "вольфрам", "alyumin": "алюмин", "tsukasa": "цукаса", "taiju": "тайжу", "sivilizatsiya": "цивилизация", "reaksiya": "реакция",
          "retsept": "рецепт", "konditsioner": "кондиционер", "ingredient": "ингредиент", "oktabr": "октябр", "sentabr": "сентябр",
          "noyabr": "ноябр", "dekabr": "декабр", "yanvar": "январ", "aprel": "апрел", "iyul": "июл",
          "iyun": "июн", "sirk": "цирк", "operatsiya": "операция", "konsert": "концерт",
          "stansiya": "станция", "prinsip": "принцип", "inersion": "инерцион", "gravitatsion": "гравитацион",
          "penitsill": "пеницилл", "kompyuter": "компьютер", "sulfat": "сульфат", "sulfanilamid": "сульфаниламид",
          "sulfa": "сульфа", "bisulfat": "бисульфат", "xlorsulfon": "хлорсульфон",
          "sulfid": "сульфид", "sulfon": "сульфон", "kalsiy": "кальций", "kvars": "кварц",
          "ultra": "ультра", "volt": "вольт", "sirka": "сирка",
          "asetamidobenzolsulfon": "ацетамидобензолсульфон", "asetanilid": "ацетанилид",
          "etilasetat": "этилацетат", "karamel": "карамель", "sebastyan": "себастьян", "nitroglitserin": "нитроглицерин", "glitserin": "глицерин", "uei": "уэй", "mirai": "мирай", "ryusui": "рюсуй", "ekspeditsiya": "экспедиция", "navigatsiya": "навигация", "gallyutsinatsiya": "галлюцинация", "korporatsiya": "корпорация", "politsiya": "полиция", "marganets": "марганец", "tetsuya": "тецуя", "tsuka": "цука", "formaldegid": "формальдегид", "kolleksiya": "коллекция", "selsiy": "цельсий", "batalyon": "батальон", "yanszi": "янцзи", "mo‘jiza": "мўъжиза", "animatsi": "анимаци", "erlenmeyer": "эрленмейер", "ierogli": "иерогли", "aichi": "айчи", "atseton": "ацетон", "xloroatseton": "хлороацетон", "investitsiya": "инвестиция", "optsion": "опцион", "essensiya": "эссенция", "sentrifuga": "центрифуга", "s-sentrifuga": "с-центрифуга", "sianoakrilat": "цианоакрилат", "lyuminessent": "люминесцент"}


def kirill(text):
    text = lotin(text)

    def special(m):
        new = MAXSUS[m[0].lower()]
        return new.upper() if m[0].isupper() else new.capitalize() if m[0][0].isupper() else new
    text = re.sub(r"\b(?:" + "|".join(sorted(MAXSUS, key=len, reverse=True)) + ")", special, text, flags=re.I)
    text = re.sub(r"\b(октябр|сентябр|ноябр|декабр|январ|апрел|июл|июн)\b", r"\1ь", text)
    text = re.sub(r"(?<=s)’(?=h)", "\0", text, flags=re.I)
    text = re.sub(r"(y)(?=o‘)", lambda m: "Й" if m[0] == "Y" else "й", text, flags=re.I)
    # so'z boshida va unlidan keyin e -> э
    text = re.sub(r"(?<![^\W\d_])(?<!’)e|(?<=[aeiou])e|(?<=o‘)e",
                  lambda m: "Э" if m[0] == "E" else "э", text, flags=re.I)
    # "Z=8" dagi Z harf emas, belgi
    text = "".join(p if p == "Z=" else _swap(p, KIRILL) for p in re.split(r"(\bZ=)", text)).replace("\0", "")
    return re.sub(r"(?<=\w)’(?=\w)", lambda m: "Ъ" if text.isupper() else "ъ", text)


ALIFBOLAR = {"lotin": lotin, "yangi_lotin": yangi_lotin, "kirill": kirill}
