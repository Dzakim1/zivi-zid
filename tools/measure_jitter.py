"""Mural-vs-wall relative motion, step by step, in an on-site screen recording.

For each pair of consecutive (changed) frames: homography of the wall (features outside the mural) and of the mural
(features on the mural). Move the mural's own points with both; the difference = how far the mural slipped against
the wall in that step. Then split that slip into a part explained by camera speed (lag -> slide) and the rest (noise -> shake).
Usage: python tools/measure_jitter.py <video> [start_s] [end_s]
"""
import sys, cv2, numpy as np

vid, t0, t1 = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 3, float(sys.argv[3]) if len(sys.argv) > 3 else 99
cap = cv2.VideoCapture(vid); fps = cap.get(cv2.CAP_PROP_FPS) or 30
frames, i, prev = [], 0, None
while True:
    ok, f = cap.read()
    if not ok: break
    t = i / fps; i += 1
    if t < t0 or t > t1: continue
    h, w = f.shape[:2]
    c0, c1 = map(float, __import__("os").environ.get("CROP", "0.30,0.88").split(","))
    f = f[int(h * c0):int(h * c1)]
    s = 540 / f.shape[1]; f = cv2.resize(f, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    if prev is not None and cv2.absdiff(f, prev).mean() < 0.6: continue   # same rendered frame
    frames.append((t, f)); prev = f
print("distinct frames", len(frames), "over", round(frames[-1][0] - frames[0][0], 2), "s ->", round(len(frames) / (frames[-1][0] - frames[0][0]), 1), "fps")

def mural_mask(f):
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    m = cv2.inRange(f, (0, 0, 0), (34, 34, 34)) | cv2.inRange(hsv, (0, 150, 120), (10, 255, 255)) | cv2.inRange(hsv, (170, 150, 120), (180, 255, 255))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n < 2: return m
    big = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
    return cv2.morphologyEx(np.uint8(lab == big) * 255, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))

sift = cv2.SIFT_create(3000); bf = cv2.BFMatcher()
def feats(f, mask): return sift.detectAndCompute(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), mask)
def homog(a, b):
    (ka, da), (kb, db) = a, b
    if da is None or db is None or len(da) < 8 or len(db) < 8: return None
    good = [x for x, y in bf.knnMatch(da, db, k=2) if x.distance < 0.7 * y.distance]
    if len(good) < 15: return None
    H, inl = cv2.findHomography(np.float32([ka[g.queryIdx].pt for g in good]), np.float32([kb[g.trainIdx].pt for g in good]), cv2.RANSAC, 2.5)
    return H if H is not None and inl.sum() >= 12 else None

rows, last = [], None
for t, f in frames:
    m = mural_mask(f); dil = cv2.dilate(m, np.ones((21, 21), np.uint8))
    wall = feats(f, cv2.bitwise_not(dil)); mur = feats(f, cv2.erode(m, np.ones((5, 5), np.uint8)) | cv2.bitwise_and(dil, 0))
    ys, xs = np.nonzero(m)
    cur = (t, wall, mur, xs, ys)
    if last is not None and len(last[3]) > 2000:
        Hw, Hm = homog(last[1], wall), homog(last[2], mur)
        if Hw is not None and Hm is not None:
            idx = np.random.default_rng(0).choice(len(last[3]), 300)
            P = np.float32(np.stack([last[3][idx], last[4][idx]], 1)).reshape(-1, 1, 2)
            pw, pm = cv2.perspectiveTransform(P, Hw)[:, 0], cv2.perspectiveTransform(P, Hm)[:, 0]
            slip = (pm - pw).mean(0); cam = (pw - P[:, 0]).mean(0)
            rows.append((t, t - last[0], *slip, *cam))
    last = cur
R = np.array(rows)
print("measured steps", len(R))
dt = R[:, 1]; slip = R[:, 2:4]; cam = R[:, 4:6]
mag = np.hypot(*slip.T)
print(f"slip per step (px @540 wide): median {np.median(mag):.1f}  p90 {np.percentile(mag, 90):.1f}  max {mag.max():.1f}")
camv = np.hypot(*cam.T)
print(f"camera move per step: median {np.median(camv):.1f}px")
# lag model: slip = -k * cam  (mural lags behind the wall)
k = -(slip * cam).sum() / (cam * cam).sum()
res = slip + k * cam
print(f"lag fit k={k:.2f} (0 = no lag, 1 = one full step behind); slip explained by lag {(1 - (res**2).sum() / (slip**2).sum()) * 100:.0f}%")
print(f"remaining noise per step: median {np.median(np.hypot(*res.T)):.1f}px")
# do steps alternate (shake) or accumulate (drift)? autocorrelation of slip x
for ax, n in ((0, 'x'), (1, 'y')):
    s = slip[:, ax] - slip[:, ax].mean()
    print(f"lag-1 autocorr slip {n}: {np.corrcoef(s[:-1], s[1:])[0, 1]:+.2f}  (negative = back-and-forth shake)")
np.savetxt(vid + ".jitter.csv", R, delimiter=",", header="t,dt,slipx,slipy,camx,camy", fmt="%.3f")
