# Start screen: per animation frame, a mask of the puppet strings and the scissors, drawn over the BEFORE tape
# (his notes 4 Dec: strings and scissors in front of the tape; hands, book and everything else behind).
# Source: his After Effects matte "mural 3 matte.mp4" (strings + scissors + the red forearm holding them, same comp
# as "mural 3.mp4", 1080 px, 121 frames, 50 fps). The atlas frames are a crop of mural 3: atlas px x -> mural 3 px
# 1.6855 * x + (70.35, 109.34) (found with ECC, identical on every frame, residual ~1 grey level).
# The red forearm stays behind the tape: big red areas of the frame are cut out of the matte.
# Run from the project folder:  python tools/front_mask.py "<path to mural 3 matte.mp4>"
import cv2, numpy as np, sys
A = [cv2.imread(f'mural_atlas_{i}.jpg') for i in (1, 2)]
W = np.array([[1.6855, 0, 70.35], [0, 1.6855, 109.34]], np.float32)


def frame(f):
    a = A[f // 64]; f %= 64; r, c = f // 8, f % 8
    return a[r * 512:(r + 1) * 512, c * 512:(c + 1) * 512]


def mask(img, matte):
    m = cv2.warpAffine(matte.astype(np.float32) / 255, W, (512, 512), flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP)
    b = img.astype(np.int16)
    red = ((b[:, :, 2] - np.maximum(b[:, :, 0], b[:, :, 1])) > 60).astype(np.uint8)
    arm = cv2.dilate(cv2.morphologyEx(red, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))),
                     np.ones((3, 3), np.uint8))   # the forearm (scissor handles are thin and survive)
    m[arm > 0] = 0
    return np.clip(m * 255, 0, 255).astype(np.uint8)


if __name__ == '__main__':
    v = cv2.VideoCapture(sys.argv[1] if len(sys.argv) > 1 else r'C:/Users/neboj/OneDrive/Desktop/mural 3 matte.mp4')
    M = []
    while True:
        ok, f = v.read()
        if not ok: break
        M.append(f[:, :, 1])
    assert len(M) == 121, len(M)
    for k in range(2):
        at = np.zeros((4096, 4096), np.uint8)
        for f in range(64):
            F = k * 64 + f
            if F > 120: break
            at[f // 8 * 512:(f // 8 + 1) * 512, f % 8 * 512:(f % 8 + 1) * 512] = mask(frame(F), M[F])
        cv2.imwrite(f'front_atlas_{k + 1}.png', at, [cv2.IMWRITE_PNG_COMPRESSION, 9])
