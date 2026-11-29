"""Warp the night photo of the wall into exactly the same frame as target.jpg (the day marker),
so the mural placement saved in placement.json fits both markers.
Output: target_night.jpg at 2x the size of target.jpg (same aspect -> same normalised placement)."""
import cv2, numpy as np

CROP_Y, TW, TH, SCALE = 140, 576, 560, 2          # target.jpg = wall_full.jpg[140:700, 0:576]

day = cv2.imread("wall_full.jpg")
night = cv2.imread("wall_night_full.jpg")
clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
prep = lambda im: clahe.apply(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY))

# match at a similar scale: bring the night photo to roughly the day photo's resolution
ns = day.shape[1] / night.shape[1] * 1.6
night_s = cv2.resize(night, None, fx=ns, fy=ns, interpolation=cv2.INTER_AREA)

sift = cv2.SIFT_create(nfeatures=8000)
k1, d1 = sift.detectAndCompute(prep(night_s), None)
k2, d2 = sift.detectAndCompute(prep(day), None)
m = cv2.BFMatcher().knnMatch(d1, d2, k=2)
good = [a for a, b in m if a.distance < 0.75 * b.distance]
src = np.float32([k1[g.queryIdx].pt for g in good]) / ns            # night full-res px
dst = np.float32([k2[g.trainIdx].pt for g in good])                 # day full px
H, inl = cv2.findHomography(src, dst, cv2.RANSAC, 3.0)
print(f"matches {len(good)}, inliers {int(inl.sum())}")

# night full -> day full -> target crop -> 2x
T = np.array([[SCALE, 0, 0], [0, SCALE, -CROP_Y * SCALE], [0, 0, 1]], np.float64)
out = cv2.warpPerspective(night, T @ H, (TW * SCALE, TH * SCALE), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT)
cv2.imwrite("target_night.jpg", out, [cv2.IMWRITE_JPEG_QUALITY, 92])

# check: day target vs warped night, side by side + 50/50 blend
dayt = cv2.resize(cv2.imread("target.jpg"), (TW * SCALE, TH * SCALE))
cv2.imwrite("qr-print/_align_check.jpg", np.hstack([dayt, cv2.addWeighted(dayt, 0.5, out, 0.5, 0), out]))
