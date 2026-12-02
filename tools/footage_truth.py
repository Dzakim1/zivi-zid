"""Ground truth for a plain camera video of the wall: where the mural belongs in every frame.
SIFT homography wall_full.jpg -> reference photo (once), reference photo -> each frame. Writes <video>.truth.npy
(n,4,2) mural corners in frame px, NaN where the wall wasn't found reliably.
Usage: python tools/footage_truth.py tools/footage/day1.mp4 tools/footage/day1_photo.jpg"""
import sys, cv2, numpy as np
vid, ref = sys.argv[1], sys.argv[2]
MUR = np.float32([[35, 248], [531, 248], [531, 744], [35, 744]]).reshape(-1, 1, 2)   # mural corners in wall_full px
sift = cv2.SIFT_create(6000); bf = cv2.BFMatcher()
def kd(img, n=None): return sift.detectAndCompute(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), None)
def H(a, b, thr=2.0):
    good = [x for x, y in bf.knnMatch(a[1], b[1], k=2) if x.distance < 0.75 * y.distance]
    if len(good) < 30: return None, 0
    h, m = cv2.findHomography(np.float32([a[0][g.queryIdx].pt for g in good]), np.float32([b[0][g.trainIdx].pt for g in good]), cv2.RANSAC, thr)
    return h, int(m.sum()) if m is not None else 0
wall = cv2.imread('wall_full.jpg'); photo = cv2.imread(ref)
s = 1200 / photo.shape[0]; photo = cv2.resize(photo, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
kp_photo = kd(photo)
Hwp, n = H(kd(wall), kp_photo, 3.0); print('wall_full -> photo inliers', n)
mur_photo = cv2.perspectiveTransform(MUR, Hwp)
cap = cv2.VideoCapture(vid); out = []; inl = []
while True:
    ok, f = cap.read()
    if not ok: break
    h, n = H(kp_photo, kd(f))
    inl.append(n)
    out.append(cv2.perspectiveTransform(mur_photo, h)[:, 0] if h is not None and n >= 60 else np.full((4, 2), np.nan))
T = np.array(out); np.save(vid + '.truth.npy', T)
ok = ~np.isnan(T[:, 0, 0]); print('frames', len(T), 'wall found', ok.sum(), 'inliers median', int(np.median(inl)))
c = T.mean(1); d2 = c[2:] - 2 * c[1:-1] + c[:-2]; d2 = d2[~np.isnan(d2[:, 0])]
print('truth smoothness (2nd diff of centre, px): median', round(float(np.median(np.hypot(*d2.T))), 2))
