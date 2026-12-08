# Start screen: the paper outline around the figure, per animation frame, as a distance map (like font rendering).
# His note 8 Dec: the outline looked jagged ("krzav"); computing it live from the JPEG frames gave a wavy rim.
# Here, per frame: the figure cut out like the page's keyer, enlarged 4x and smoothed, then for every pixel the
# distance to the figure. Stored as 0.5 + (R - distance) / (2 * SPREAD): the outline edge is where the map = 0.5,
# and the page cuts it there at any size, so the rim is a smooth curve.
# Writes halo_atlas_1.jpg / halo_atlas_2.jpg (8x8 grid of 256 px cells, grey).
# Run from the project folder:  python tools/halo_sdf.py
import cv2, numpy as np
A = [cv2.imread(f'mural_atlas_{i}.jpg') for i in (1, 2)]
R, SPREAD, UP, CELL = 9.0, 6.0, 4, 256          # outline width, distance range kept (both in 512-px frame px)
K = np.array([53, 53, 53], np.float32)


def frame(f):
    a = A[f // 64]; f %= 64; r, c = f // 8, f % 8
    return a[r * 512:(r + 1) * 512, c * 512:(c + 1) * 512]


def sdf(img):
    d = np.linalg.norm(img.astype(np.float32) - K, axis=2) / 255
    a = np.clip((d - .06) / .06, 0, 1)                                  # the page's key (smoothstep .06-.12)
    a = cv2.resize(cv2.GaussianBlur(a, (0, 0), .7), None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
    m = (a > .5).astype(np.uint8)
    out = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5) / UP             # 512-px units, 0 inside the figure
    v = np.clip(.5 + (R - out) / (2 * SPREAD), 0, 1)
    return cv2.resize(v, (CELL, CELL), interpolation=cv2.INTER_AREA)


for k in range(2):
    at = np.zeros((CELL * 8, CELL * 8), np.uint8)
    for f in range(64):
        F = k * 64 + f
        if F > 120: break
        at[f // 8 * CELL:(f // 8 + 1) * CELL, f % 8 * CELL:(f % 8 + 1) * CELL] = np.round(sdf(frame(F)) * 255).astype(np.uint8)
    cv2.imwrite(f'halo_atlas_{k + 1}.jpg', at, [cv2.IMWRITE_JPEG_QUALITY, 92])   # smooth map: JPEG is fine, ~1/4 of PNG
