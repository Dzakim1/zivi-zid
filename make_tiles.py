"""Close-up markers: pieces of the wall, so the phone still recognises it when only part of the wall is in view
(his 2 Dec footage: standing close, the whole-wall marker was lost 70-90% of the time).
Crops a 3x warped photo (align_photo.py ... 3) into tiles. Rects are in target.jpg px (576x560); tiles.json keeps them
so the page knows where each tile sits on the wall. Usage: python make_tiles.py <warped_x3.jpg>"""
import sys, json, cv2
S = 3
TILES = {                      # name: [x, y, w, h] in target.jpg px
    "tile_carriage": [0, 270, 330, 290],    # horse + carriage, bottom left
    "tile_men":      [250, 270, 326, 290],  # three men, bottom right
    "tile_street":   [140, 190, 300, 260],  # middle of the street, column, two men in the back
}
img = cv2.imread(sys.argv[1])
for name, (x, y, w, h) in TILES.items():
    cv2.imwrite(name + ".jpg", img[y * S:(y + h) * S, x * S:(x + w) * S], [cv2.IMWRITE_JPEG_QUALITY, 92])
json.dump(TILES, open("tiles.json", "w"), indent=1)
print({k: (v[2] * S, v[3] * S) for k, v in TILES.items()})
