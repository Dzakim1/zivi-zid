"""Slip of the drawn mural against the wall, frame to frame, for on-site recordings where only a corner of the
mural is in view (onsite_slip.py needs the wall photo to be found; here the wall around it is enough).
Per pair of frames: homography of the wall (SIFT outside the drawn mural) and the motion of a STATIC part of the
animation (the white kneeling figure, colour mask, ECC translation). Slip step = part motion - wall motion at the
part. Prints per frame the summed slip (video px) and writes <video>.rel.csv.
Usage: python tools/onsite_rel.py <video> <first frame> <last frame>"""
import sys, cv2, numpy as np
vid, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
cap = cv2.VideoCapture(vid); fr = []; i = 0
while True:
    ok, f = cap.read()
    if not ok or i > b: break
    if i >= a: fr.append(f)
    i += 1
sift = cv2.SIFT_create(4000); bf = cv2.BFMatcher()


def masks(f):
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    mural = cv2.inRange(f, (0, 0, 0), (34, 34, 34)) | cv2.inRange(hsv, (0, 150, 120), (10, 255, 255)) | cv2.inRange(hsv, (170, 150, 120), (180, 255, 255)) \
        | cv2.inRange(f, (175, 195, 205), (225, 235, 245))
    white = cv2.inRange(f, (175, 195, 205), (225, 235, 245))          # the cream figure (226,216,200 RGB)
    return cv2.dilate(mural, np.ones((31, 31), np.uint8)), white


rows, acc = [], np.zeros(2)
prev = None
for k, f in enumerate(fr):
    mm, wh = masks(f)
    kp, ds = sift.detectAndCompute(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), cv2.bitwise_not(mm))
    n, lab, st, cen = cv2.connectedComponentsWithStats(wh)
    big = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]) if n > 1 else None
    cur = (kp, ds, wh, cen[big] if big and st[big, cv2.CC_STAT_AREA] > 1500 else None)
    if prev is not None and prev[3] is not None and cur[3] is not None and ds is not None and prev[1] is not None:
        good = [x for x, y in bf.knnMatch(prev[1], ds, k=2) if x.distance < 0.75 * y.distance]
        if len(good) >= 20:
            H, inl = cv2.findHomography(np.float32([prev[0][g.queryIdx].pt for g in good]), np.float32([kp[g.trainIdx].pt for g in good]), cv2.RANSAC, 2.0)
            if H is not None and inl.sum() >= 15:
                c0 = prev[3]; wpred = cv2.perspectiveTransform(np.float32([[c0]]), H)[0, 0]
                # part motion: ECC translation of the white mask around it
                x, y = int(c0[0]), int(c0[1]); R = 160
                y0, y1, x0, x1 = max(0, y - R), min(f.shape[0], y + R), max(0, x - R), min(f.shape[1], x + R)
                A = cv2.GaussianBlur(prev[2][y0:y1, x0:x1].astype(np.float32) / 255, (0, 0), 2)
                B = cv2.GaussianBlur(wh[y0:y1, x0:x1].astype(np.float32) / 255, (0, 0), 2)
                M = np.eye(2, 3, dtype=np.float32); M[:, 2] = wpred - c0
                try:
                    _, M = cv2.findTransformECC(A, B, M, cv2.MOTION_TRANSLATION, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 60, 1e-4), None, 5)
                    step = M[:, 2] - (wpred - c0); acc += step
                    rows.append((a + k, *step, *acc, *(wpred - c0), int(inl.sum())))
                except cv2.error: acc[:] = acc
    prev = cur
R = np.array(rows)
np.savetxt(vid + '.rel.csv', R, delimiter=',', fmt='%.2f', header='frame,slipx,slipy,accx,accy,wallx,wally,inliers')
for r in R: print('%4d step %+5.1f %+5.1f  sum %+6.1f %+6.1f  wall moved %+6.1f %+6.1f  inl %d' % tuple(r))
