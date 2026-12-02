"""Precise ground truth: like footage_truth.py, but aligned straight to the marker photo (target_day2.jpg) and then
refined pixel by pixel (ECC, sub-pixel) - the SIFT-only truth wobbles ~3-4 px itself, too much to judge 1-2 px
improvements. Writes <video>.truth.npy (mural corners in frame px, NaN where alignment failed).
Usage: python tools/footage_truth_ecc.py tools/footage/day1.mp4 [target_day2.jpg]"""
import sys, cv2, numpy as np
vid = sys.argv[1]; ref = sys.argv[2] if len(sys.argv) > 2 else 'target_day2.jpg'
cX, bY, S = 283, 604, 496                                   # placement.json (target.jpg px); photo = 2x target.jpg
U = np.float32([[-.5, .5], [.5, .5], [.5, -.5], [-.5, -.5]]).reshape(-1, 1, 2)
Ai = np.linalg.inv(np.array([[1 / (2 * S), 0, -cX / S], [0, -1 / (2 * S), (bY - S / 2) / S], [0, 0, 1]]))
photo = cv2.imread(ref); pg = cv2.cvtColor(photo, cv2.COLOR_BGR2GRAY)
sift = cv2.SIFT_create(8000); bf = cv2.BFMatcher()
kp = sift.detectAndCompute(pg, None)
LIMIT = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
cap = cv2.VideoCapture(vid); out = []; ccs = []; prevH = None
while True:
    ok, f = cap.read()
    if not ok or len(out) >= LIMIT: break
    fg = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    kf = sift.detectAndCompute(fg, None)
    good = [x for x, y in bf.knnMatch(kp[1], kf[1], k=2) if x.distance < 0.75 * y.distance]
    H = None
    if len(good) >= 30:
        H, m = cv2.findHomography(np.float32([kp[0][g.queryIdx].pt for g in good]), np.float32([kf[0][g.trainIdx].pt for g in good]), cv2.RANSAC, 2.0)
        if H is None or m.sum() < 40: H = None
    if H is None: out.append(np.full((4, 2), np.nan)); ccs.append(0); continue
    # ECC: refine so that the photo, warped into the frame, matches the frame pixel by pixel (half size)
    s = 0.5; Sm = np.diag([s, s, 1.0])
    small = cv2.resize(fg, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    Hs = Sm @ H                                              # photo -> small frame
    # ECC wants both pictures the same size: warp the photo into the frame first, then refine from identity
    pblur = cv2.GaussianBlur(pg, (0, 0), 1.0)
    warped = cv2.warpPerspective(pblur, Hs, small.shape[::-1], flags=cv2.INTER_LINEAR)
    mask = cv2.erode(cv2.warpPerspective(np.full(pg.shape, 255, np.uint8), Hs, small.shape[::-1]), np.ones((9, 9), np.uint8))
    W = np.eye(3, dtype=np.float32)
    try:
        cc, W = cv2.findTransformECC(small, warped, W, cv2.MOTION_HOMOGRAPHY,
                                     (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 60, 1e-6), mask, 5)
        H = np.linalg.inv(Sm) @ np.linalg.inv(W) @ Hs
    except cv2.error as ex:
        cc = 0
        if not ccs: print('ECC failed:', str(ex)[:300])
    ccs.append(cc)
    out.append(cv2.perspectiveTransform(U, H @ Ai)[:, 0])
T = np.array(out); np.save(vid + '.truth.npy', T)
print('frames', len(T), 'ok', int((~np.isnan(T[:, 0, 0])).sum()), 'ECC corr median', round(float(np.median(ccs)), 3))
