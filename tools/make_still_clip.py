"""Phone held still in front of a monitor that shows the wall photo (target_day2.jpg): tiny hand tremor only,
screen glow + faint moire + sensor noise. Any wobble of the drawn mural here is the tracker's own noise.
Writes tools/footage/<name>.mp4 + .truth.npy (mural corners per frame, frame px).
Usage: python tools/make_still_clip.py [name] [tremor px]"""
import sys, numpy as np, cv2, subprocess, os
name = sys.argv[1] if len(sys.argv) > 1 else 'still1'; trem = float(sys.argv[2]) if len(sys.argv) > 2 else 0.4
img = cv2.imread('target_day2.jpg'); ih, iw = img.shape[:2]
W, H, N = 720, 1280, 360
scr = np.full((1000, 1600, 3), 18, np.uint8)
s = 1000 / ih; ph = cv2.resize(img, (int(iw * s), 1000), interpolation=cv2.INTER_AREA); x0 = (1600 - ph.shape[1]) // 2
scr[:, x0:x0 + ph.shape[1]] = ph
scr = scr.astype(np.float32) * 0.85 + 20; scr[..., 0] *= 1.08
yy = np.arange(1000)[:, None]; scr *= (0.96 + 0.04 * np.cos(yy * 0.9))[..., None]
scr = np.clip(scr, 0, 255).astype(np.uint8)
MUR = np.float32([[70, 216], [1062, 216], [1062, 1208], [70, 1208]]) * s + [x0, 0]   # mural corners on the screen
rng = np.random.default_rng(5); j = np.zeros(2); room = np.full((H, W, 3), (40, 45, 52), np.uint8)
raw = f'tools/footage/{name}_raw.mp4'; vw = cv2.VideoWriter(raw, cv2.VideoWriter_fourcc(*'mp4v'), 30, (W, H)); T = []
for k in range(N):
    j = j * 0.9 + rng.normal(0, trem, 2)                       # tremor: small random walk pulled back to rest
    cx, cy = W / 2 + 60 + j[0], H * 0.47 + j[1]; sw = 1250; tilt = 0.06
    hw, hh = sw / 2, sw * 0.625 / 2
    pts = (np.float32([[-hw * (1 - tilt), -hh], [hw * (1 + tilt), -hh], [hw * (1 + tilt * 1.2), hh], [-hw * (1 - tilt * 1.2), hh]]) + np.float32([cx, cy])).astype(np.float32)
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [1600, 0], [1600, 1000], [0, 1000]]), pts)
    f = room.copy(); cv2.fillConvexPoly(f, np.int32(pts + (pts - [cx, cy]) * 0.04), (12, 12, 14))
    wp = cv2.warpPerspective(scr, M, (W, H), flags=cv2.INTER_LINEAR); m = cv2.warpPerspective(np.full((1000, 1600), 255, np.uint8), M, (W, H))
    f[m > 0] = wp[m > 0]; f = cv2.GaussianBlur(f, (3, 3), 0.8)
    f = np.clip(f.astype(np.int16) + rng.normal(0, 4, f.shape).astype(np.int16), 0, 255).astype(np.uint8)
    vw.write(f); T.append(cv2.perspectiveTransform(MUR.reshape(-1, 1, 2), M)[:, 0])
vw.release()
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', raw, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', f'tools/footage/{name}.mp4'], check=True)
os.remove(raw); np.save(f'tools/footage/{name}.mp4.truth.npy', np.array(T)); print('ok', name)
