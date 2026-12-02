"""Warp any photo of the wall into exactly the frame of target.jpg (the original day marker), at SCALE x its size,
so the mural placement in placement.json fits it unchanged. Usage: python align_photo.py <photo> <out.jpg> [scale]"""
import sys, cv2, numpy as np
CROP_Y, TW, TH = 140, 576, 560                    # target.jpg = wall_full.jpg[140:700, 0:576]
src_path, out_path = sys.argv[1], sys.argv[2]; SCALE = float(sys.argv[3]) if len(sys.argv) > 3 else 2
day = cv2.imread("wall_full.jpg"); photo = cv2.imread(src_path)
clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)); prep = lambda im: clahe.apply(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY))
ns = day.shape[1] / photo.shape[1] * 1.6
ps = cv2.resize(photo, None, fx=ns, fy=ns, interpolation=cv2.INTER_AREA)
sift = cv2.SIFT_create(nfeatures=8000)
k1, d1 = sift.detectAndCompute(prep(ps), None); k2, d2 = sift.detectAndCompute(prep(day), None)
good = [a for a, b in cv2.BFMatcher().knnMatch(d1, d2, k=2) if a.distance < 0.75 * b.distance]
H, inl = cv2.findHomography(np.float32([k1[g.queryIdx].pt for g in good]) / ns, np.float32([k2[g.trainIdx].pt for g in good]), cv2.RANSAC, 3.0)
print(f"matches {len(good)}, inliers {int(inl.sum())}")
T = np.array([[SCALE, 0, 0], [0, SCALE, -CROP_Y * SCALE], [0, 0, 1]], np.float64)
W, Hh = int(TW * SCALE), int(TH * SCALE)
out = cv2.warpPerspective(photo, T @ H, (W, Hh), flags=cv2.INTER_LANCZOS4)
cv2.imwrite(out_path, out, [cv2.IMWRITE_JPEG_QUALITY, 92])
dayt = cv2.resize(cv2.imread("target.jpg"), (W, Hh))
cv2.imwrite("qr-print/_align_check_" + out_path.split('/')[-1], np.hstack([dayt, cv2.addWeighted(dayt, 0.5, out, 0.5, 0), out]))
