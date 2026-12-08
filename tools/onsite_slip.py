"""How far the drawn mural sits from its true spot on the wall, frame by frame, in an on-site recording
(in-app recording or screen recording, mural already drawn in).

Each frame: SIFT homography frame -> wall photo (target_day2 / target_night) using only the wall around the drawn
mural, then the frame is warped into photo px. There the mural's true spot is fixed (placement.json), so the
parts of the animation that never move (red shoes, white kneeling figure, the eye) are looked for near that spot.
Their offset = how far the mural slid off the wall (photo px; mural = 992 photo px wide).
Usage: python tools/onsite_slip.py <video> [day|night] [crop0,crop1] [step]
Writes <video>.slip.csv: frame, t, dx, dy, inliers (NaN where the wall wasn't found)."""
import sys, cv2, numpy as np
vid = sys.argv[1]; kind = sys.argv[2] if len(sys.argv) > 2 else 'day'
c0, c1 = map(float, (sys.argv[3] if len(sys.argv) > 3 else '0,1').split(','))
STEP = int(sys.argv[4]) if len(sys.argv) > 4 else 2
photo = cv2.imread('target_night.jpg' if kind == 'night' else 'target_day2.jpg')
PH, PW = photo.shape[:2]
cX, bY, S = 283, 604, 496; k = 2                     # placement (target.jpg px), photo = 2x
X0, Y0, SZ = (cX - S / 2) * k, (bY - S) * k, S * k   # mural square in photo px
sift = cv2.SIFT_create(6000); bf = cv2.BFMatcher()
pk, pd = sift.detectAndCompute(cv2.cvtColor(photo, cv2.COLOR_BGR2GRAY), None)

# reference: atlas frame 0 at photo scale; parts that don't move across the 121 animation frames
at = cv2.imread('mural_atlas_1.jpg')[:512, :512]
ref = cv2.resize(at, (int(SZ), int(SZ)), interpolation=cv2.INTER_AREA)
s = SZ / 512
PARTS = {'shoes': (198, 420, 290, 482), 'white': (296, 300, 410, 488)}   # atlas px (the eye looked static in the std map but the head moves: no)


def mural_mask(f):
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    m = cv2.inRange(f, (0, 0, 0), (34, 34, 34)) | cv2.inRange(hsv, (0, 150, 120), (10, 255, 255)) | cv2.inRange(hsv, (170, 150, 120), (180, 255, 255))
    return cv2.dilate(m, np.ones((31, 31), np.uint8))


def feat(img):   # colour-independent structure, so day/night and the drawn colours don't matter much
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    return g


cap = cv2.VideoCapture(vid); fps = cap.get(cv2.CAP_PROP_FPS) or 30
rows, i, PT = [], -1, []
while True:
    ok, f = cap.read(); i += 1
    if not ok: break
    if i % STEP: continue
    h = f.shape[0]; f = f[int(h * c0):int(h * c1)]
    sc = 900 / max(f.shape[:2]); f = cv2.resize(f, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
    m = cv2.bitwise_not(mural_mask(f))
    fk, fd = sift.detectAndCompute(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), m)
    if fd is None or len(fd) < 20: rows.append((i, i / fps, np.nan, np.nan, 0, np.nan, np.nan)); continue
    good = [a for a, b in bf.knnMatch(fd, pd, k=2) if a.distance < 0.75 * b.distance]
    if len(good) < 25: rows.append((i, i / fps, np.nan, np.nan, len(good), np.nan, np.nan)); continue
    H, inl = cv2.findHomography(np.float32([fk[g.queryIdx].pt for g in good]), np.float32([pk[g.trainIdx].pt for g in good]), cv2.RANSAC, 3.0)
    ni = int(inl.sum()) if inl is not None else 0
    if H is None or ni < 20: rows.append((i, i / fps, np.nan, np.nan, ni, np.nan, np.nan)); continue
    w = cv2.warpPerspective(f, H, (PW, PH + 200))
    vis = cv2.warpPerspective(np.full(f.shape[:2], 255, np.uint8), H, (PW, PH + 200))
    ds = []
    for n, (x0, y0, x1, y1) in PARTS.items():
        X, Y, Xb, Yb = int(X0 + x0 * s), int(Y0 + y0 * s), int(X0 + x1 * s), int(Y0 + y1 * s)
        tpl = ref[int(y0 * s):int(y1 * s), int(x0 * s):int(x1 * s)]
        P = 60
        if X - P < 0 or Y - P < 0 or Xb + P > PW or Yb + P > PH + 200: continue
        if vis[Y - P:Yb + P, X - P:Xb + P].min() < 255: continue          # part not fully on screen
        area = w[Y - P:Yb + P, X - P:Xb + P]
        r = cv2.matchTemplate(area, tpl, cv2.TM_CCOEFF_NORMED); _, mx, _, (bx, by) = cv2.minMaxLoc(r)
        if mx < 0.6: continue
        ds.append((bx - P, by - P))
        Hi = np.linalg.inv(H); a = cv2.perspectiveTransform(np.float32([[[X + (Xb - X) / 2, Y + (Yb - Y) / 2]], [[X + (Xb - X) / 2 + bx - P, Y + (Yb - Y) / 2 + by - P]]]), Hi)[:, 0] / sc
        PT.append((i, n, *[float(x) for x in (a[0, 0] / (f.shape[1] / sc), a[0, 1] / (f.shape[0] / sc), a[1, 0] - a[0, 0], a[1, 1] - a[0, 1])]))
    if not ds: rows.append((i, i / fps, np.nan, np.nan, ni, np.nan, np.nan)); continue
    d = np.median(np.array(ds, float), 0)
    pc = cv2.perspectiveTransform(np.float32([[[X0 + SZ / 2, Y0 + SZ / 2]]]), np.linalg.inv(H))[0, 0] / sc   # mural centre in frame px
    rows.append((i, i / fps, d[0], d[1], ni, pc[0], pc[1]))
import json; json.dump(PT, open(vid + '.parts.json', 'w'))
R = np.array(rows, float)
np.savetxt(vid + '.slip.csv', R, delimiter=',', fmt='%.2f', header='frame,t,dx,dy,inliers,cx,cy (true mural centre, video px)')
ok = ~np.isnan(R[:, 2]); D = np.hypot(R[ok, 2], R[ok, 3])
print(f"{vid.split('/')[-1][:24]}: measured {ok.sum()}/{len(R)} | off (photo px, mural=992) med {np.median(D):.1f} p90 {np.percentile(D, 90):.1f} max {D.max():.1f}"
      f" | as % of mural width: med {np.median(D) / 9.92:.1f}% p90 {np.percentile(D, 90) / 9.92:.1f}%")
