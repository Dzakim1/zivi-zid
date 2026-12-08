# Start screen (his matte 8 Dec, "mural 3 matte body.mp4"): what passes in front of the BEFORE tape = strings,
# scissors and the red figure's arm, head and upper body, exactly as his After Effects matte says (no red cut-out
# like front_mask.py). front_atlas_*.png: R = that matte (grey). The rims left out of the red / white
# figure and the strings are done in tools/halo_sdf.py; G below is computed but no longer written.
# Run from the project folder:  python tools/front_body.py "<path to mural 3 matte body.mp4>"
import cv2, numpy as np, sys
sys.argv, src = sys.argv[:1], (sys.argv[1] if len(sys.argv) > 1 else r'I:\02_Practice\remed mural\mural 3 matte body.mp4')
import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from front_mask import W, A   # atlas px <-> mural 3 px (same comp, 1080 px)
v = cv2.VideoCapture(src); M = []
while True:
    ok, f = v.read()
    if not ok: break
    M.append(f[:, :, 1])
assert len(M) == 121, len(M)
for k in range(2):
    R = np.zeros((4096, 4096), np.uint8); G = np.zeros_like(R)
    for f in range(64):
        F = k * 64 + f
        if F > 120: break
        m = cv2.warpAffine(M[F].astype(np.float32) / 255, W, (512, 512), flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP)
        # G: where the paper rim is left out (his note 8 Dec: the red and the white figure need no rim, their black
        # line is enough): both figures grown by the rim width. Red = clearly red right of the black figure; white =
        # the light figure kneeling there (the black figure's white lines are left of x 290).
        img = A[k][f // 8 * 512:(f // 8 + 1) * 512, f % 8 * 512:(f % 8 + 1) * 512].astype(np.int16)
        red = (img[:, :, 2] - np.maximum(img[:, :, 0], img[:, :, 1])) > 60
        light = img.min(2) > 140
        both = (red | light).astype(np.uint8); both[:230] = 0; both[:, :290] = 0
        both = cv2.morphologyEx(both, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        grow = cv2.dilate(both, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))).astype(np.float32)
        # the 3 puppet strings too (his note 8 Dec): the thin part of his matte, grown by the rim width, but not
        # within 10 px of the rest of the figure, so the black figure's own rim gets no notches where they leave it
        on = (m > .5).astype(np.uint8)
        strings = on & (1 - cv2.morphologyEx(on, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))))
        rest = (np.abs(img - img[3, 3]).max(2) > 40).astype(np.uint8)
        rest = cv2.morphologyEx(rest, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
        near = cv2.dilate(rest, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21)))   # = the black rim (9 px) + 1
        sg = cv2.dilate(strings, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))) & (1 - near)
        grow = np.maximum(grow, sg.astype(np.float32))
        r, c = f // 8 * 512, f % 8 * 512
        R[r:r + 512, c:c + 512] = np.clip(m * 255, 0, 255).astype(np.uint8)
        G[r:r + 512, c:c + 512] = (cv2.GaussianBlur(grow, (3, 3), 0) * 255).astype(np.uint8)   # hard edge: a soft one smudged the MURAL letters
    cv2.imwrite(f'front_atlas_{k + 1}.png', R, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    print('ok', k)
