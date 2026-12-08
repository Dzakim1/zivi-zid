"""A4 print sheet: 3 chosen QR stickers x 3 copies (one design per row), 300 dpi, crop marks, 2 mm bleed.
Usage: python tools/make_qr_sheet.py  (run from ZIVI-ZID) -> qr-print/stampa_A4_3x3.pdf + .png"""
from PIL import Image, ImageDraw, ImageFont
DPI = 300; mm = lambda v: round(v * DPI / 25.4)
W, H = mm(210), mm(297); S, GAP, BLEED = mm(58), mm(9), mm(2)
names = ['4_silueta', '7_okrugla', '9_crni_uglovi']
sheet = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(sheet)
x0 = (W - 3 * S - 2 * GAP) // 2; y0 = (H - 3 * S - 2 * GAP) // 2
try: font = ImageFont.truetype('arial.ttf', mm(2.2))
except OSError: font = ImageFont.load_default()
for r, n in enumerate(names):
    q = Image.open(f'qr-print/{n}.png').convert('RGB')
    bg = q.getpixel((3, 3))                          # paper colour of the sticker, for the bleed
    # source: 37 modules x 48 px with a 4-module quiet zone (192 px); 2 modules is enough for phones and
    # makes the code itself bigger on the same 58 mm sticker (his note 8 Dec: less empty space around it)
    q = q.crop((96, 96, q.width - 96, q.height - 96))
    tile = q.resize((S, S), Image.LANCZOS)
    for c in range(3):
        x, y = x0 + c * (S + GAP), y0 + r * (S + GAP)
        d.rectangle([x - BLEED, y - BLEED, x + S + BLEED - 1, y + S + BLEED - 1], fill=bg)
        sheet.paste(tile, (x, y))
        L, o = mm(3), mm(1)                          # crop marks just outside the bleed
        for cx, cy, sx, sy in ((x, y, -1, -1), (x + S, y, 1, -1), (x, y + S, -1, 1), (x + S, y + S, 1, 1)):
            d.line([cx + sx * (BLEED + o), cy, cx + sx * (BLEED + o + L), cy], fill='black', width=2)
            d.line([cx, cy + sy * (BLEED + o), cx, cy + sy * (BLEED + o + L)], fill='black', width=2)
    d.text((x0 + mm(6), y0 + r * (S + GAP) - mm(5.5)), f'{n}  ·  58 x 58 mm', fill=(120, 120, 120), font=font)
d.text((x0, H - mm(10)), 'Zivi zid QR · A4 · 100% (bez skaliranja) · linije = rez, 2 mm bleed', fill=(120, 120, 120), font=font)
sheet.save('qr-print/stampa_A4_3x3.png', dpi=(DPI, DPI))
sheet.save('qr-print/stampa_A4_3x3.pdf', resolution=DPI)
print('ok', W, H)
