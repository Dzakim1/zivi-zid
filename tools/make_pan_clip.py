"""Make a test clip from day1: wall 4 s -> tilt down to the ground (2 s) -> ground only 4 s (handheld shake)
-> tilt back up (2 s) -> wall 3 s. Writes tools/footage/<name>.mp4 and its .truth.npy (wall corners per frame,
shifted with the tilt) so footage_compare.py and the pavement check can use it.
ground: 'slab' = real pavement strip from the bottom of the frame, tiled; 'cobble' = the painted cobblestones of the
mural itself, tiled (worst case: ground that looks like the picture).
Usage: python tools/make_pan_clip.py slab|cobble"""
import sys, numpy as np, cv2
kind = sys.argv[1] if len(sys.argv) > 1 else 'slab'
src = cv2.VideoCapture('tools/footage/day1.mp4'); F = []
while True:
    ok, f = src.read()
    if not ok: break
    F.append(f)
T = np.load('tools/footage/day1.mp4.truth.npy'); H, W = F[0].shape[:2]
if kind == 'slab':
    patch = F[0][H - 70:H, :]                      # pavement under the wall
else:
    patch = F[0][int(H * .72):int(H * .86), 0:int(W * .2)]   # painted cobbles, left of the men
    patch = cv2.resize(patch, None, fx=1.6, fy=1.6)
tile = np.vstack([patch, patch[::-1]])
ground = np.tile(tile, (H * 2 // tile.shape[0] + 2, W // tile.shape[1] + 2, 1))[:H * 2, :W]
rng = np.random.default_rng(1)
out, truth = [], []
def shifted(i, s):
    big = np.vstack([F[i], ground]); s = int(s)
    out.append(big[s:s + H]); truth.append(T[i] - [0, s])
for i in range(120): shifted(i, 0)
for k in range(60): shifted(120 + k, (1 - np.cos(np.pi * (k + 1) / 60)) / 2 * (H + 200))
j = np.zeros(2)
for k in range(120):
    j = j * .9 + rng.normal(0, 3, 2); M = np.float32([[1, 0, j[0]], [0, 1, j[1]]])
    out.append(cv2.warpAffine(ground[200:200 + H], M, (W, H), borderMode=cv2.BORDER_REFLECT)); truth.append(np.full((4, 2), np.nan))
for k in range(60): shifted(300 + k, (1 + np.cos(np.pi * (k + 1) / 60)) / 2 * (H + 200))
for i in range(360, min(450, len(F))): shifted(i, 0)
name = 'pan_' + kind
vw = cv2.VideoWriter(f'tools/footage/{name}.mp4', cv2.VideoWriter_fourcc(*'mp4v'), 30, (W, H))
for f in out: vw.write(f)
vw.release()
np.save(f'tools/footage/{name}.mp4.truth.npy', np.float32(truth))
cv2.imwrite(f'tools/footage/{name}_ground.jpg', cv2.resize(ground[200:200 + H], (W // 2, H // 2)))
print(name, len(out), 'frames')
