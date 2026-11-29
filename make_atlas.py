"""Build the two 8x8 frame atlases (512px cells) from the extracted frames of 'mural 3.mp4'.
Run from a folder with the frames extracted:  ffmpeg -i mural.mp4 f/%03d.png   then  python make_atlas.py <out dir>
The new video frames the art smaller; crop it so the art sits exactly where it sat in the old atlases
(measured: scale 1.686 new px per old px, old origin at new (70.2, 109.1))."""
from PIL import Image
import glob, sys
out = sys.argv[1]
S, X0, Y0 = 1.686, 70.2, 109.1
box = (round(X0), round(Y0), round(X0 + 512 * S), round(Y0 + 512 * S))
fs = sorted(glob.glob('f/*.png')); assert len(fs) == 121
for k in range(2):
    at = Image.new('RGB', (4096, 4096), (53, 53, 53))
    for j in range(64):
        i = k * 64 + j
        if i >= len(fs): break
        fr = Image.open(fs[i]).convert('RGB').crop(box).resize((512, 512), Image.LANCZOS)
        at.paste(fr, ((j % 8) * 512, (j // 8) * 512))
    at.save(f'{out}/mural_atlas_{k+1}.jpg', quality=85, subsampling=0)
print('box', box)
