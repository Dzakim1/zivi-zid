# Start screen: the paper outline around the figure, per animation frame, as a distance map (like font rendering).
# His note 8 Dec: the outline looked jagged ("krzav"); computing it live from the JPEG frames gave a wavy rim.
# Here, per frame: the figure cut out like the page's keyer, enlarged 4x and smoothed, then for every pixel the
# distance to the figure. Stored as 0.5 + (R - distance) / (2 * SPREAD): the outline edge is where the map = 0.5,
# and the page cuts it there at any size, so the rim is a smooth curve.
# Writes halo_atlas_1.jpg / halo_atlas_2.jpg (8x8 grid of 256 px cells, grey).
# His note 8 Dec: no rim round the red and the white figure and the 3 puppet strings (their black line is enough):
# those are left out of the figure before the distance map, so the black figure keeps a whole, clean rim.
# Strings = the thin part of his matte "mural 3 matte body.mp4" (same as tools/front_body.py).
# Run from the project folder:  python tools/halo_sdf.py ["<path to mural 3 matte body.mp4>"]
import cv2, numpy as np, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from front_mask import W
MATTE = sys.argv[1] if len(sys.argv) > 1 else 'I:/02_Practice/remed mural/mural 3 matte body.mp4'
A = [cv2.imread(f'mural_atlas_{i}.jpg') for i in (1, 2)]
R, SPREAD, UP, CELL = 9.0, 6.0, 4, 256          # outline width, distance range kept (both in 512-px frame px)
K = np.array([53, 53, 53], np.float32)


def frame(f):
    a = A[f // 64]; f %= 64; r, c = f // 8, f % 8
    return a[r * 512:(r + 1) * 512, c * 512:(c + 1) * 512]


def left_out(img, matte):
    m = cv2.warpAffine(matte.astype(np.float32) / 255, W, (512, 512), flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP)
    on = (m > .3).astype(np.uint8)
    strings = on & (1 - cv2.morphologyEx(on, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))))
    b = img.astype(np.int16)
    red = (b[:, :, 2] - np.maximum(b[:, :, 0], b[:, :, 1])) > 60
    light = b.min(2) > 140
    figs = (red | light).astype(np.uint8); figs[:230] = 0; figs[:, :290] = 0     # red + white figure (right, low)
    figs = cv2.morphologyEx(figs, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    # their black line belongs to them too: grow by 3 px, but never into the black figure's big dark areas
    x = cv2.dilate(strings | figs, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    dark = cv2.morphologyEx((b.max(2) < 35).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    return (x & (1 - dark)).astype(np.float32)


def sdf(img, out_mask):
    d = np.linalg.norm(img.astype(np.float32) - K, axis=2) / 255
    a = np.clip((d - .06) / .06, 0, 1)                                  # the page's key (smoothstep .06-.12)
    a = a * (1 - out_mask)
    a = cv2.resize(cv2.GaussianBlur(a, (0, 0), .7), None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
    m = (a > .5).astype(np.uint8)
    out = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5) / UP             # 512-px units, 0 inside the figure
    v = np.clip(.5 + (R - out) / (2 * SPREAD), 0, 1)
    return cv2.resize(v, (CELL, CELL), interpolation=cv2.INTER_AREA)


v = cv2.VideoCapture(MATTE); MT = []
while True:
    ok, fr = v.read()
    if not ok: break
    MT.append(fr[:, :, 1])
assert len(MT) == 121, len(MT)
for k in range(2):
    at = np.zeros((CELL * 8, CELL * 8), np.uint8)
    for f in range(64):
        F = k * 64 + f
        if F > 120: break
        at[f // 8 * CELL:(f // 8 + 1) * CELL, f % 8 * CELL:(f % 8 + 1) * CELL] = np.round(sdf(frame(F), left_out(frame(F), MT[F])) * 255).astype(np.uint8)
    cv2.imwrite(f'halo_atlas_{k + 1}.jpg', at, [cv2.IMWRITE_JPEG_QUALITY, 92])   # smooth map: JPEG is fine, ~1/4 of PNG
