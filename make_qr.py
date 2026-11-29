"""Print QR codes for Mural before Kural, styled with the mural.

Three variants, all error-correction H (30% of the code may be covered and it still reads):
  1_halftone  - the mural shows through; each QR module is only a small dot in its centre
  2_kuca      - same halftone, cut in the shape of the building gable (roof on top), for a die-cut sticker
  3_cist      - clean black/white code with the mural figure in the middle
Run: python make_qr.py   -> qr-print/*.png (+ 300 dpi size noted in the file name)
"""
import qrcode
from PIL import Image, ImageDraw, ImageFilter

URL = "https://dzakim1.github.io/zivi-zid/"
M = 48                      # px per module
BORDER = 4                  # quiet zone in modules (scanners need it)
INK = (16, 16, 18)
PAPER = (246, 243, 236)
RED = (232, 67, 46)
GREY = (83, 86, 93)

q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, border=0)
q.add_data(URL); q.make(fit=True)
mat = q.get_matrix()
n = len(mat)
ver = q.version
mural = Image.open("qr-print/_mural_cut.png").convert("RGBA")


def is_function(r, c):
    """Finder patterns (+separators), timing lines and the alignment pattern must stay solid."""
    for fr, fc in ((0, 0), (0, n - 7), (n - 7, 0)):
        if fr - 1 <= r <= fr + 7 and fc - 1 <= c <= fc + 7:
            return True
    if r == 6 or c == 6:
        return True
    if ver >= 2:
        a = n - 7
        if a - 2 <= r <= a + 2 and a - 2 <= c <= a + 2:
            return True
    return False


def draw_finders(d, ox, oy, color=INK, accent=RED):
    for fr, fc in ((0, 0), (0, n - 7), (n - 7, 0)):
        x, y = ox + fc * M, oy + fr * M
        d.rounded_rectangle([x, y, x + 7 * M - 1, y + 7 * M - 1], radius=int(1.6 * M), fill=color)
        d.rounded_rectangle([x + M, y + M, x + 6 * M - 1, y + 6 * M - 1], radius=int(1.1 * M), fill=PAPER)
        d.rounded_rectangle([x + 2 * M, y + 2 * M, x + 5 * M - 1, y + 5 * M - 1], radius=int(0.8 * M), fill=accent)


def halftone(size_px_mural_box=None):
    """Mural on paper, QR as small dots on top. Returns the full image incl. quiet zone."""
    S = (n + 2 * BORDER) * M
    img = Image.new("RGB", (S, S), PAPER)
    # mural, a bit lighter so the light dots read; fills the code area
    box = n * M
    mw, mh = mural.size
    scale = box / mh * 1.02
    mu = mural.resize((int(mw * scale), int(mh * scale)), Image.LANCZOS)
    px = BORDER * M + (box - mu.width) // 2
    py = BORDER * M + (box - mu.height) // 2
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0)); layer.paste(mu, (px, py), mu)
    soft = Image.blend(Image.new("RGBA", img.size, PAPER + (255,)), Image.alpha_composite(Image.new("RGBA", img.size, PAPER + (255,)), layer), 0.85)
    img = soft.convert("RGB")
    d = ImageDraw.Draw(img)
    ox = oy = BORDER * M
    dot = int(M * 0.46)
    for r in range(n):
        for c in range(n):
            if is_function(r, c):
                if not any(fr <= r < fr + 7 and fc <= c < fc + 7 for fr, fc in ((0, 0), (0, n - 7), (n - 7, 0))):
                    x, y = ox + c * M, oy + r * M
                    d.rectangle([x, y, x + M - 1, y + M - 1], fill=INK if mat[r][c] else PAPER)
                continue
            x, y = ox + c * M + (M - dot) // 2, oy + r * M + (M - dot) // 2
            d.rounded_rectangle([x, y, x + dot, y + dot], radius=dot // 4, fill=INK if mat[r][c] else (255, 255, 255))
    draw_finders(d, ox, oy)
    return img


def variant_kuca(base):
    """Halftone QR as the wall of a gable house; roof triangle above with the grey wall + chimney."""
    S = base.width
    roof = int(S * 0.42)
    W, H = S, S + roof
    img = Image.new("RGB", (W, H), PAPER)
    img.paste(base, (0, roof))
    d = ImageDraw.Draw(img)
    # roof: the old wall's grey with a small star like on the original building
    d.polygon([(0, roof), (W // 2, 0), (W, roof)], fill=GREY)
    d.rectangle([int(W * 0.73), int(roof * 0.22), int(W * 0.80), int(roof * 0.62)], fill=GREY)   # chimney
    cx, cy, R = W // 2, int(roof * 0.62), int(S * 0.045)
    import math
    star = [(cx + (R if i % 2 == 0 else R * 0.42) * math.sin(i * math.pi / 5), cy - (R if i % 2 == 0 else R * 0.42) * math.cos(i * math.pi / 5)) for i in range(10)]
    d.polygon(star, fill=PAPER)
    # cut mask (die-cut outline) with a small margin
    mask = Image.new("L", (W, H), 0); md = ImageDraw.Draw(mask)
    md.polygon([(0, roof), (W // 2, 0), (W, roof), (W, H), (0, H)], fill=255)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.paste(img, (0, 0), mask)
    return out


def variant_cist():
    S = (n + 2 * BORDER) * M
    img = Image.new("RGB", (S, S), "white")
    d = ImageDraw.Draw(img)
    ox = oy = BORDER * M
    # centre hole for the mural figure (~26% of the side)
    hole = int(n * 0.30) | 1
    h0 = (n - hole) // 2
    for r in range(n):
        for c in range(n):
            if h0 <= r < h0 + hole and h0 <= c < h0 + hole:
                continue
            if any(fr <= r < fr + 7 and fc <= c < fc + 7 for fr, fc in ((0, 0), (0, n - 7), (n - 7, 0))):
                continue
            if mat[r][c]:
                x, y = ox + c * M, oy + r * M
                d.rounded_rectangle([x + 3, y + 3, x + M - 4, y + M - 4], radius=M // 3, fill=INK)
    draw_finders(d, ox, oy)
    box = hole * M
    mw, mh = mural.size
    s = box * 0.92 / max(mw, mh)
    mu = mural.resize((int(mw * s), int(mh * s)), Image.LANCZOS)
    img.paste(mu, (ox + h0 * M + (box - mu.width) // 2, oy + h0 * M + (box - mu.height) // 2), mu)
    return img


def silueta(light_dot=0.68, outside_dot=0.62, red=(196, 40, 30)):
    """The QR modules themselves draw the mural: inside the mural's silhouette the black and red areas are
    solid (light modules become small paper dots), outside it the code is plain small dots."""
    S = (n + 2 * BORDER) * M
    img = Image.new("RGB", (S, S), PAPER)
    d = ImageDraw.Draw(img)
    ox = oy = BORDER * M
    # sample the mural at each module centre (same placement as the halftone)
    box = n * M
    mw, mh = mural.size
    scale = box / mh * 1.02
    mu = mural.resize((int(mw * scale), int(mh * scale)), Image.LANCZOS)
    px = (box - mu.width) // 2
    py = (box - mu.height) // 2
    def sample(r, c):
        x, y = c * M + M // 2 - px, r * M + M // 2 - py
        if not (0 <= x < mu.width and 0 <= y < mu.height):
            return None
        R, G, B, A = mu.getpixel((x, y))
        if A < 128:
            return None
        if R > 150 and G < 110:
            return "red"
        if 0.299 * R + 0.587 * G + 0.114 * B > 165:
            return "light"
        return "black"
    finder = lambda r, c: any(fr <= r < fr + 7 and fc <= c < fc + 7 for fr, fc in ((0, 0), (0, n - 7), (n - 7, 0)))
    for r in range(n):
        for c in range(n):
            if finder(r, c):
                continue
            x, y = ox + c * M, oy + r * M
            dark = mat[r][c]
            if is_function(r, c):                       # timing lines + alignment pattern: plain, full modules
                if dark:
                    d.rectangle([x, y, x + M - 1, y + M - 1], fill=INK)
                continue
            k = sample(r, c)
            if k in ("black", "red"):
                fill = INK if k == "black" else red
                d.rectangle([x, y, x + M - 1, y + M - 1], fill=fill)       # solid mural area
                if not dark:                                               # light module = paper dot
                    s = int(M * light_dot); o = (M - s) // 2
                    d.rounded_rectangle([x + o, y + o, x + o + s, y + o + s], radius=s // 3, fill=PAPER)
            elif k == "light":
                if dark:
                    d.rectangle([x, y, x + M - 1, y + M - 1], fill=(92, 94, 100))
            else:
                if dark:
                    s = int(M * outside_dot); o = (M - s) // 2
                    d.rounded_rectangle([x + o, y + o, x + o + s, y + o + s], radius=s // 2, fill=INK)
    draw_finders(d, ox, oy)
    return img


if __name__ == "__main__":
    import sys
    if "silueta" in sys.argv:
        silueta().save("qr-print/4_silueta.png", dpi=(300, 300))
        sys.exit()
    ht = halftone()
    ht.save("qr-print/1_halftone.png", dpi=(300, 300))
    variant_kuca(ht).save("qr-print/2_kuca.png", dpi=(300, 300))
    variant_cist().save("qr-print/3_cist.png", dpi=(300, 300))
    print("version", ver, "modules", n, "px", ht.size, "->", round(ht.width / 300 * 2.54, 1), "cm @300dpi")
