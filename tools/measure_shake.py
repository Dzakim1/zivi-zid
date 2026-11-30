"""Measure how much the AR mural moves relative to the real wall in an on-site screen recording.

For every frame: match wall features (mural pixels masked out) against a reference frame -> homography H.
Warp the mural mask of that frame into the reference frame. If the mural were glued, the warped mask would
not move. Report the frame-to-frame jitter of the mask's left/bottom edges and centroid (in reference px).
Usage: python tools/measure_shake.py <video> [start_s] [end_s]
"""
import sys, cv2, numpy as np

vid, t0, t1 = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 3, float(sys.argv[3]) if len(sys.argv) > 3 else 99
cap = cv2.VideoCapture(vid)
fps = cap.get(cv2.CAP_PROP_FPS) or 30
frames = []
i = 0
while True:
    ok, f = cap.read()
    if not ok: break
    t = i / fps; i += 1
    if t < t0 or t > t1: continue
    h, w = f.shape[:2]
    f = f[int(h * 0.12):int(h * 0.80)]                  # cut Safari bars + record button
    s = 720 / f.shape[1]
    frames.append((t, cv2.resize(f, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)))
print("frames", len(frames), "fps", round(fps, 1))

def mural_mask(f):
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    black = cv2.inRange(f, (0, 0, 0), (40, 40, 40))
    red = cv2.inRange(hsv, (0, 150, 120), (10, 255, 255)) | cv2.inRange(hsv, (170, 150, 120), (180, 255, 255))
    m = black | red
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n < 2: return m
    big = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
    m = np.uint8(lab == big) * 255                      # largest blob = the mural body
    return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))

sift = cv2.SIFT_create(4000)
ref_t, ref = frames[len(frames) // 2]
ref_m = mural_mask(ref)
kr, dr = sift.detectAndCompute(cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY), cv2.bitwise_not(cv2.dilate(ref_m, np.ones((25, 25), np.uint8))))
bf = cv2.BFMatcher()
rows = []
for t, f in frames:
    m = mural_mask(f)
    k, d = sift.detectAndCompute(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), cv2.bitwise_not(cv2.dilate(m, np.ones((25, 25), np.uint8))))
    if d is None: continue
    good = [a for a, b in bf.knnMatch(d, dr, k=2) if a.distance < 0.7 * b.distance]
    if len(good) < 30: continue
    H, inl = cv2.findHomography(np.float32([k[g.queryIdx].pt for g in good]), np.float32([kr[g.trainIdx].pt for g in good]), cv2.RANSAC, 3)
    if H is None or inl.sum() < 25: continue
    wm = cv2.warpPerspective(m, H, (ref.shape[1], ref.shape[0]))
    ys, xs = np.nonzero(wm)
    if len(xs) < 500: continue
    rows.append((t, np.percentile(xs, 3), np.percentile(ys, 97), xs.mean(), ys.mean(), int(inl.sum())))

R = np.array(rows)
if len(R) < 10:
    print("too few usable frames", len(R)); sys.exit()
print("usable frames", len(R), "wall inliers median", int(np.median(R[:, 5])))
for name, col in (("left edge x", 1), ("bottom edge y", 2), ("centroid x", 3), ("centroid y", 4)):
    v = R[:, col]
    d = np.diff(v)
    print(f"{name:14s}  range {v.max() - v.min():6.1f}px  sd {v.std():5.1f}px  frame-to-frame |d| median {np.median(np.abs(d)):4.1f}px  p90 {np.percentile(np.abs(d), 90):4.1f}px")
np.savetxt(sys.argv[1] + ".shake.csv", R, delimiter=",", header="t,left,bottom,cx,cy,inliers", fmt="%.3f")
