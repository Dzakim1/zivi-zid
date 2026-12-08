"""Test clip for "only a corner of the mural in view" (his night recording 8 Dec, 3-6 s: the bottom-right figures
slid ~25 px while the camera looked mostly at the yellow building next to the wall). None of the plain wall videos
had such a view. Here: a zoomed-in window of a plain wall video (real camera motion, real parallax of the
building) that keeps the mural's bottom-right corner in its upper-left part, so the mural covers ~15-30% of the
picture. Writes tools/footage/<out>.mp4 + .truth.npy (mural corners in the new clip's px).
Usage: python tools/make_corner_clip.py night2 corner_n2 [zoom=2] [corner=2]"""
import sys, cv2, numpy as np
src, out = sys.argv[1], sys.argv[2]
Z = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
CI = int(sys.argv[4]) if len(sys.argv) > 4 else 2           # corner index: 0 TL 1 TR 2 BR 3 BL (truth order)
T = np.load(f'tools/footage/{src}.mp4.truth.npy'); cap = cv2.VideoCapture(f'tools/footage/{src}.mp4')
W, H = int(cap.get(3)), int(cap.get(4)); w, h = W / Z, H / Z
vw = cv2.VideoWriter(f'tools/footage/{out}.mp4', cv2.VideoWriter_fourcc(*'mp4v'), 30, (W, H))
tr, c = [], None
for i in range(len(T)):
    ok, f = cap.read()
    if not ok: break
    q = T[i]
    if not np.isnan(q[0, 0]):
        cx, cy = q[CI]
        want = np.array([cx - (0.15 if CI in (1, 2) else 0.85) * w, cy - (0.3 if CI in (2, 3) else 0.7) * h])   # corner sits in the window
        c = want if c is None else c + (want - c) * 0.08                                           # slow, like a hand
    if c is None: continue
    x0 = float(np.clip(c[0], 0, W - w)); y0 = float(np.clip(c[1], 0, H - h))
    M = np.float32([[Z, 0, -x0 * Z], [0, Z, -y0 * Z]])
    vw.write(cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR))
    tr.append((q - [x0, y0]) * Z)
vw.release()
np.save(f'tools/footage/{out}.mp4.truth.npy', np.array(tr, np.float32))
print(out, len(tr), 'frames')
