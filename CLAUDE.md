# Manga tarjimasi qoidalari (inglizcha → o'zbekcha)

Foydalanuvchi bilan o'zbekcha, sodda va qisqa gaplashiladi.

## Foydalanuvchi qo'ygan qoidalar

1. **To'liq betni ko'rma.** Yozuvni lokal OCR (RapidOCR) ajratadi, tarjimon matnni o'qiydi, kod rasmga qaytarib qo'yadi. Faqat bulut va yozuv joylaridan kesilgan mayda bo'laklarni ko'rish mumkin.
2. **Har doim uch alifbo:** `lotin` (oʻ, gʻ, sh, ch), `yangi_lotin` (ö, ğ, ş, ç), `kirill`. Tarjima faqat amaldagi lotinda yoziladi, qolganiga `alifbo.py` o'giradi.
3. **Fayl nomi** yuborilgandagidek, oxirida alifbo nomi: `..._lotin.jpg`.
4. **Har bobga bitta zip**, ichida uchta alohida papka: `lotin/`, `yangi_lotin/`, `kirill/`. Qo'shimcha bob (`c018x1`) asosiy bob zip'iga qo'shiladi.
5. **Shrift katta** va bulut shakliga mos bo'lsin.
6. Tom so'ralsa, oxirigacha tarjima qilinadi, tekshiriladi va boblar bo'yicha yuboriladi.
7. Yozuvli joy kod bilan kesib olinadi, tarjima qilinadi. Joylagandan keyin **har bir bo'lak ko'riladi**: matn bulutdan chiqmasin, yonidagi matnga va rasmga tegmasin.
8. Kirill va yangi lotin **rasmsiz, shaffof qatlam** (png) bo'lib beriladi. Foydalanuvchi lotin rasmni o'zgartirsa, qatlam ustiga yopishtiriladi (`yopishtir.py`).
9. Asl fayllar faqat foydalanuvchi aytganda o'chiriladi. Tarjimalar qoladi.

## Tarjima uslubi

- Ma'no tarjima qilinadi, so'zma-so'z emas. Jonli og'zaki til, qisqa gaplar: matn bulutga sig'ishi kerak.
- Doimiy iboralar butun asarda bir xil bo'ladi. Yangi tomdan oldin oldingi tomlarning `tarjima/*.txt` fayllaridan ismlar va iboralarni ol.
- Ismlar o'zbekcha talaffuzda (Chrome → Xrom). Bob sarlavhasi: `Z=17: ...`; undagi `Z` kirillda ham lotincha qoladi.
- Brend, o'yin va jurnal nomlari lotincha qoladi. Shunday matnga `yangi_lotin="..."` va `kirill="..."` alohida yoziladi.
- Inglizcha qoladi: rasmga chizilgan tovush yozuvlari, logotip, mualliflar ismi, nashriyot sahifasi, tik mayda yozuvlar. Tarjimasi aslining o'zi bo'lgan (START) yoki o'chirilganda rasm buziladigan yozuvga tegilmaydi (`i|`).
- Kirillcha imlo qoidadan chetga chiqsa (станция, рецепт, сульфат), so'z `alifbo.py` dagi `MAXSUS` ga qo'shiladi.

## Ish tartibi

Har tom uchun papka: `ishlar/tomN/` (git'ga tushmaydi). Hammasi repo ildizidan ishga tushiriladi.
Rasm nomida ` c017 ` va `- p034` bo'lishi shart, vositalar bob va betni shundan topadi.

```bash
export ISH=ishlar/tomN
```

1. `.cbz` (oddiy zip) dagi rasmlarni `$ISH/rasmlar/` ga chiqar, `mkdir -p $ISH/tarjima`. Betlar sonini sanab qo'y.
2. OCR, 4 jarayonda. To'xtab qolsa, qayta ishga tushirilganda davom etadi:
   `for i in 0 1 2 3; do python3 vositalar/ocr.py $i & done; wait`
3. `python3 vositalar/royxat.py c017`: matnlarni raqami bilan chiqaradi. OCR xatosi shubhali bo'lsa, `kes.py ... asl` bilan bo'lakni ko'r.
4. Tarjimani `$ISH/tarjima/c17.txt` ga yoz (format pastda).
5. `bash vositalar/yigish.sh c017` (yoki alohida betlar: `p034 p035`). `DIQQAT`: matn sig'magan. `CHIQDI`: harf bulut chizig'iga tekkan yoki tashqariga chiqqan. `USTMA-UST`: ikki matn ustma-ust. Uchalasida ham qisqartir yoki `joy` ber.
6. Tekshir (pastdagi ro'yxat), tuzatishlarni `tarjima/z_fix.txt` ga yoz. U oxirida o'qilib, oldingisini bosib ketadi. O'zgargan betlarni qayta yig'.
7. `python3 vositalar/zipla.py 17 qatlam` (`qatlam`siz uchala papkada to'liq rasm bo'ladi), papkalardagi rasm sonini asl son bilan solishtir va yubor.

Uzoq buyruqlarni bo'laklab, 4 ta parallel jarayonda ishlat.

O'zgartirilgan lotin rasmga qatlam qo'yish (juftlik bob va bet raqamidan topiladi, o'lcham boshqa bo'lsa moslanadi, lekin rasm kesilmagan bo'lishi kerak):
`python3 vositalar/yopishtir.py <lotin papka> <qatlam papka> <natija papka>`

### `tarjima/*.txt` formati

| Yozuv | Ma'nosi |
|---|---|
| `# p034` | bet boshlandi |
| `3\|Matn` | 3-blok tarjimasi |
| `3+4\|Matn` | ikki blok bitta bulut, birlashtiriladi |
| `3=x0,y0,x1,y1;...\|Matn` | blokning yozuv joylari almashtiriladi |
| `3<x0,y0,x1,y1` | blokka yana bitta qator joyi qo'shiladi |
| `+x0,y0,x1,y1\|Matn` | OCR ko'rmagan yangi blok |
| `3\|` | asliga tegilmaydi |

Matndan keyin `|belgi` yoki `|belgi=qiymat` (JSON):

| Belgi | Qachon |
|---|---|
| `butun` | harf qoldiqlari qolsa: joy to'liq tozalanadi |
| `nusxa=[x0,y0,x1,y1]` | fon shu toza joydan ko'chiriladi (qora yorliq, bir tekis nuqtali fon) |
| `joy=[x0,y0,x1,y1]` | tarjima aynan shu joyga yoziladi (tik yozuv, noto'g'ri topilgan bulut) |
| `quti` | bulut qidirilmaydi, to'rtburchakka yoziladi (matnli ramkalar) |
| `naqsh` | rasm yoki naqsh ustidagi yozuv |
| `chap=44` | ro'yxat qatori: chapdan, shu o'lchamda (mundarija) |
| `tozala=false` | atrofdagi qoldiqlar qidirilmaydi |
| `chetla=[[...]]` | fon tiklashda bu joylardan nusxa olinmaydi |
| `kirill="..."`, `yangi_lotin="..."` | avtomatik o'girish o'rniga |

## Tekshirish ro'yxati (yuborishdan oldin)

`S` – vaqtinchalik papka.

- [ ] `tekshir.py $S lotin c017`: hamma tarjima joyi. Qoldiq harf, chiqib ketgan matn, mayda shrift, ma'no xatosi.
- [ ] `tekshir.py $S kirill c017`: ц, ь, э, ё imlosi.
- [ ] `tekshir.py $S yangi_lotin c017`: ö ğ ş ç to'g'riligi.
- [ ] `qolgan.py $S`: tarjima qilinmagan yozuvlar. Butun bet tushib qolgan bo'lishi mumkin.
- [ ] `izla.py 0..3` (4 jarayon): birinchi OCR ko'rmagan matnlar.
- [ ] `chiziq.py`: yozuv bilan birga rasm chizig'i (ko'z, bulut cheti) ham o'chib ketmadimi. Ro'yxatda harflar ham bo'ladi, shubhalisi `juft.py $S/a.png p034:x0,y0,x1,y1` bilan asl va natija yonma-yon ko'riladi.
- [ ] `kes.py $S/a.png lotin p034:x0,y0,x1,y1`: tuzatilgan joylar.
- [ ] Zip'dagi uch papkada rasm soni teng va to'liq.

Yakunda nima tekshirilgani, nima inglizcha qolgani va qanday kamchilik borligi ochiq aytiladi.

## Uchragan muammolar

- Tik yozuv (`BAAAAD`): bir tekis fonda har harfga alohida to'rtburchak + `nusxa` + `joy`.
- To'rtburchak bulut chizig'iga tegsa, chiziq o'chib ketadi: uni toraytir.
- Qiya qo'lyozma: qatorlarga mos tor bo'laklar + `nusxa` (bulut ichidagi oq joy).
- Rangli yoki naqshli fondagi katta chizma harflarni o'chirish rasmni buzadi: asli qoldiriladi.

- Qiya matn, bulut ichida: qatorlarga tor bo'laklar + `nusxa` (oq joy) + `joy` + `quti`.
- Kichik `nusxa` ichida bulut chizig'i bo'lmasin: u butun joyga takrorlanib ketadi.
- Matn yonidagi rasm (logotip nuqtasi, yurakcha, ter tomchisi, uzuq chiziqli bulut) o'chsa: `tozala=false`, qolib ketgan `...` uchun `<` bilan alohida joy.
- Osmon yoki nuqtali fon oqarib qolsa: `naqsh`.

## Repo

Repo ochiq: kod, shrift, shu qoidalar va (foydalanuvchi so'rovi bilan) `tarjima-matnlari.zip` qo'yiladi. Rasmlar va rasmli zip'lar `ishlar/` da qoladi, git'ga qo'shilmaydi. Muhit vaqtinchalik, shuning uchun natijalar foydalanuvchiga yuboriladi.
Ishlar ro'yxati, ismlar va doimiy iboralar lug'ati: `ishlar/bajarilgan-ishlar.md`. U yo'q bo'lsa: `unzip tarjima-matnlari.zip -d ishlar` (matnlar va lug'at shuning ichida). Yangi tom tugagach, zip'ni yangilab, git'ga qo'sh.
