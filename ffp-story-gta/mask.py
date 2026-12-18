"""Subject matte for the freeze frame: isnet matte minus the sparring partner behind him."""
import cv2, numpy as np, sys
src, isnet, out = sys.argv[1:4]
img = cv2.imread(src); H, W = img.shape[:2]
a = cv2.imread(isnet, 0).astype(np.float32) / 255
lum = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
yy, xx = np.mgrid[0:H, 0:W]

kill = np.zeros((H, W), np.float32)
kill[(xx > 870) & (yy < 500)] = 1                      # partner's head
kill[(xx > 860) & (yy > 1045) & (yy < 1260)] = 1       # partner's shorts
kill[(xx > 882) & (yy >= 1260) & (yy < 1460)] = 1      # partner's leg
kill[(xx > 905) & (yy >= 1460) & (yy < 1605)] = 1      # partner's foot
kill[(xx > 965) & (yy >= 1605)] = 1
b, g, r = [img[..., i].astype(np.float32) for i in range(3)]
skin = np.clip((r - b - 15) / 20, 0, 1)                # partner's bare foot / forearm
kill[(xx > 820) & (yy > 1430) & (yy < 1625)] = np.maximum(kill[(xx > 820) & (yy > 1430) & (yy < 1625)], skin[(xx > 820) & (yy > 1430) & (yy < 1625)])
z = ((xx > 850) & (yy > 640) & (yy < 720)) | ((xx > 800) & (yy > 925) & (yy < 1010))  # partner's elbow / fingers
kill[z] = np.maximum(kill[z], skin[z])
band = (xx > 860) & (yy >= 500) & (yy <= 1045)         # sleeve over black t-shirt
dark = np.clip((115 - lum) / 45, 0, 1)                 # black shirt -> 1, white sleeve -> 0
kill[band] = np.maximum(kill[band], dark[band])
kill = cv2.GaussianBlur(kill, (0, 0), 1.2)
a = a * (1 - kill)

# keep the main body only
n, lab, st, _ = cv2.connectedComponentsWithStats((a > 0.5).astype(np.uint8))
keep = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
body = (lab == keep).astype(np.uint8)
body = cv2.morphologyEx(body, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
# fill holes
ff = body.copy(); m = np.zeros((H + 2, W + 2), np.uint8); cv2.floodFill(ff, m, (0, 0), 1)
body = body | (1 - ff)
soft = cv2.GaussianBlur(body.astype(np.float32), (0, 0), 1.0)
a = np.where(body > 0, np.maximum(a, soft * 0.98), a * soft)
cv2.imwrite(out, (np.clip(a, 0, 1) * 255).astype(np.uint8))
