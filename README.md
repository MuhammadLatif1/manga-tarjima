# Manga tarjima (inglizcha → o'zbekcha)

```bash
pip install -r requirements.txt
```

1. Rasmlarni `rasmlar/` papkasiga joylang.
2. `python manga.py ajrat`: kichik lokal OCR modeli (RapidOCR) yozuvlarni `matnlar.json` ga chiqaradi.
3. `matnlar.json` dagi har bir `"uz"` maydoniga tarjimani yozing. Bo'sh qolgani rasmda o'zgarmaydi.
4. `python manga.py birlashtir`: eski yozuv o'chiriladi, tarjima joylanadi, natija uch papkada chiqadi:
   - `natija/lotin`: amaldagi lotin (oʻ, gʻ, sh, ch)
   - `natija/yangi_lotin`: yangi lotin (ö, ğ, ş, ç)
   - `natija/kirill`: kirill

`"uz"` faqat amaldagi lotinda yoziladi, qolgan ikkitasiga kod o'giradi. Kod xato o'girsa
(masalan, "sirk" kirillda "цирк"), o'sha matnga `"kirill": "цирк"` maydonini qo'shing.

Tarjima qiluvchi faqat `matnlar.json` ni o'qiydi, rasmlarni ochish shart emas.

`--qatlam` qo'shilsa, kirill va yangi lotin uchun faqat matnli joylardan shaffof qatlam ham chiqadi
(`natija/qatlam_kirill`, `natija/qatlam_yangi_lotin`). Uni o'zgartirilgan lotin rasm ustiga qo'yish:
`python3 vositalar/yopishtir.py <lotin papka> <qatlam papka> <natija papka>`

Shrift bulut shakliga moslab eng katta o'lchamda tanlanadi. Chegarasi: `--shrift 1.35`.

Shrift: Balsamiq Sans (OFL, `fonts/OFL.txt`).

## Qo'shimcha belgilar (matnlar.json)

Murakkab joylar uchun matn blokiga qo'shiladi:

- `"butun": true` – ko'rsatilgan joy harf ajratmasdan to'liq tozalanadi
- `"nusxa": [x0, y0, x1, y1]` – fon naqshi shu toza joydan olinadi
- `"joy": [x0, y0, x1, y1]` – tarjima shu to'rtburchakka yoziladi

To'liq tomni tarjima qilish tartibi va qoidalari: [CLAUDE.md](CLAUDE.md). Yordamchi dasturlar: `vositalar/`.
