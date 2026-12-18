"""GTA loading-screen illustration of the freeze frame.
Character: flattened paint shapes, cel shading per material (warm skin, cool cloth),
ink lines on the dark side of edges, heavy black contour + white rim.
Background: inked indigo duotone of the gym with a warm glow behind the character."""
import cv2, numpy as np, sys

src, alpha_p, outdir = sys.argv[1:4]
SS = 2
img0 = cv2.imread(src)
H0, W0 = img0.shape[:2]
H, W = H0 * SS, W0 * SS
up = lambda x, interp=cv2.INTER_CUBIC: cv2.resize(x, (W, H), interpolation=interp)
f32 = lambda x: x.astype(np.float32) / 255
A = up(cv2.imread(alpha_p, 0), cv2.INTER_LINEAR).astype(np.float32) / 255

def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def poster(Lx, steps, w):
    cents = [(steps[i] + steps[i + 1]) / 2 for i in range(len(steps) - 1)]
    res = np.full_like(Lx, cents[0])
    for i in range(1, len(cents)):
        res += (cents[i] - cents[i - 1]) * smoothstep(steps[i] - w, steps[i] + w, Lx)
    return res
def flatten(im, sp, sr, passes):
    for _ in range(passes): im = cv2.pyrMeanShiftFiltering(im, sp, sr)
    return im
def blur(x, s): return cv2.GaussianBlur(x, (0, 0), s)

# ------------------------------------------------------------------ materials (at 1x)
lab0 = cv2.cvtColor(f32(img0), cv2.COLOR_BGR2Lab)
L0, a0, b0 = lab0[..., 0], lab0[..., 1], lab0[..., 2]
yy, xx = np.mgrid[0:H0, 0:W0]
headbox = ((xx > 370) & (xx < 660) & (yy > 150) & (yy < 580)).astype(np.float32)
handbox = (((xx > 540) & (xx < 720) & (yy > 860) & (yy < 980)) | ((xx > 470) & (xx < 560) & (yy > 660) & (yy < 720))).astype(np.float32)
skin = (smoothstep(6, 14, a0) * smoothstep(8, 16, b0) * smoothstep(28, 40, L0)) * np.maximum(headbox, handbox)
skin = blur(skin, 3)
hair = (1 - smoothstep(24, 40, L0)) * headbox * (1 - skin)          # hair + beard (dark, in head)
chroma = np.hypot(a0, b0)
scalp = (1 - smoothstep(42, 56, L0)) * (1 - smoothstep(13, 19, chroma)) * headbox * (yy < 300)
hair = np.maximum(hair, scalp)
hair = blur(np.clip(hair * 1.4, 0, 1), 3)
face = blur(headbox, 25)
mats = {k: up(v, cv2.INTER_LINEAR) for k, v in dict(skin=skin, hair=hair, face=face).items()}
skin, hair, face = mats['skin'], mats['hair'], mats['face']

# ------------------------------------------------------------------ paint flattening
flat_body = up(flatten(img0, 9, 24, 2))
flat_face = up(flatten(img0, 3, 10, 1))
flat = f32(flat_body) * (1 - face[..., None]) + f32(flat_face) * face[..., None]
flat = cv2.bilateralFilter(flat, 9, 0.08, 6)

lab = cv2.cvtColor(flat, cv2.COLOR_BGR2Lab)
L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
# local contrast so folds in the navy pants / white sweater survive the posterisation
clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(6, 10))
Le = clahe.apply(np.clip(L * 2.55, 0, 255).astype(np.uint8)).astype(np.float32) / 2.55
Le = blur(0.55 * Le + 0.45 * L, 2.6 * SS)

cloth_steps = np.array([0, 16, 30, 46, 64, 82, 100.0])
skin_steps = np.array([0, 30, 44, 56, 68, 80, 100.0])
hair_steps = np.array([0, 14, 24, 36, 100.0])
Lp_cloth = poster(Le, cloth_steps, 1.1)
Lp_skin = poster(blur(L, 1.0 * SS), skin_steps, 1.3)
Lp_hair = poster(blur(L, 1.0 * SS), hair_steps, 1.3)
ws = skin * (1 - hair); wh = hair; wc = np.clip(1 - ws - wh, 0, 1)
Lp = Lp_cloth * wc + Lp_skin * ws + Lp_hair * wh
Lsrc = Le * wc + L * (1 - wc)
Lc = 0.8 * Lp + 0.2 * Lsrc
Lc = 100 * smoothstep(-6, 103, Lc)

# grading per material
sh = 1 - smoothstep(20, 58, Lc); hi = smoothstep(62, 92, Lc)
# cloth: punchy, cool violet shadows, faint warm light
satc = 1.05 + 0.35 * smoothstep(25, 60, Lc)
ac = a * satc + sh * 5 - hi * 1.0
bc = b * satc - sh * 11 + hi * 7
# skin: warm terracotta shadows, peachy lights (GTA-style tan)
as_ = a * 0.95 + 5 + sh * 8 - hi * 2
bs_ = b * 1.2 + 17 + sh * 6 + hi * 3
Ls_ = Lc * 0.96 + 2
# hair / beard: chocolate-auburn, never pure black
ah = a * 1.2 + 8; bh = b * 1.3 + 12
Lh = np.maximum(Lc, 12) * 1.1
# keep the navy pants navy: tame chroma + lightness on dark blue cloth
navy = smoothstep(-6, -16, b) * (1 - smoothstep(35, 55, Lc)) * wc
ac = ac * (1 - 0.25 * navy); bc = bc * (1 - 0.2 * navy); Lc = Lc * (1 - 0.12 * navy)
A_ = ac * wc + as_ * ws + ah * wh
B_ = bc * wc + bs_ * ws + bh * wh
L_ = Lc * wc + Ls_ * ws + Lh * wh
paint = np.clip(cv2.cvtColor(np.dstack([L_, A_, B_]).astype(np.float32), cv2.COLOR_Lab2BGR), 0, 1)

# ------------------------------------------------------------------ ink (dark side of edges only)
gray = cv2.cvtColor(flat, cv2.COLOR_BGR2GRAY)
def dog_lines(g, s, pct, soft=1.6, m=None):
    d = blur(g, s * 1.6) - blur(g, s)            # >0 on the dark side of an edge
    thr = np.percentile(d[m] if m is not None else d, pct)
    return smoothstep(thr, thr * soft, d)
Am = A > 0.5
ink_body = dog_lines(gray, 1.5 * SS, 90.5, 1.8, Am)
ink_face = dog_lines(gray, 0.9 * SS, 92.5, 1.7, Am & (face > 0.5))
ink = ink_body * (1 - face) + ink_face * face
# remove specks
ib = (ink > 0.5).astype(np.uint8)
n, labm, st, _ = cv2.connectedComponentsWithStats(ib, connectivity=8)
specks = np.isin(labm, np.where(st[:, cv2.CC_STAT_AREA] < 60 * SS * SS)[0]) & (ib > 0)
ink[specks & (face < 0.4)] = 0
ink = blur(ink, 0.6 * SS)
INK = np.array([0.11, 0.06, 0.07])                    # warm black (BGR)
INK_HAIR = np.array([0.06, 0.08, 0.16])               # dark brown lines inside the beard
inkc = INK * (1 - wh[..., None]) + INK_HAIR * wh[..., None]
char = paint * (1 - 0.9 * ink[..., None]) + inkc * 0.9 * ink[..., None]

# ------------------------------------------------------------------ silhouette
Ab = (A > 0.5).astype(np.uint8)
def dil(m, r): return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
cont_in = (Ab - cv2.erode(Ab, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7 * SS, 7 * SS)))).astype(np.float32)
char = char * (1 - blur(cont_in, 0.7 * SS)[..., None]) + INK * blur(cont_in, 0.7 * SS)[..., None]
inner = blur(A, 0.8)
black = blur(dil(Ab, 3 * SS).astype(np.float32), 0.7 * SS)
white = blur(dil(Ab, 9 * SS).astype(np.float32), 0.7 * SS)
def over(tr, ta, br, ba):
    oa = ta + ba * (1 - ta)
    return (tr * ta[..., None] + br * (ba * (1 - ta))[..., None]) / np.maximum(oa, 1e-6)[..., None], oa
rgb, al = over(np.broadcast_to(INK, char.shape), black, np.full_like(char, 0.97), white)
rgb, al = over(char, inner, rgb, al)
rng = np.random.default_rng(7)
rgb = np.clip(rgb + blur(rng.normal(0, 1, (H, W)).astype(np.float32), 0.8)[..., None] * 0.016, 0, 1)

def down(x): return cv2.resize(x, (W0, H0), interpolation=cv2.INTER_AREA)
cv2.imwrite(f"{outdir}/char.png", (np.clip(down(np.dstack([rgb, al])), 0, 1) * 255 + 0.5).astype(np.uint8))
cv2.imwrite(f"{outdir}/char_shadow.png", (np.clip(down(white), 0, 1) * 255).astype(np.uint8))

# ------------------------------------------------------------------ background
hole = cv2.dilate((cv2.imread(alpha_p, 0) > 30).astype(np.uint8), np.ones((31, 31), np.uint8))
sm = cv2.resize(img0, (W0 // 3, H0 // 3), interpolation=cv2.INTER_AREA)
hs = cv2.resize(hole, (W0 // 3, H0 // 3), interpolation=cv2.INTER_NEAREST)
fill = cv2.resize(cv2.inpaint(sm, hs, 15, cv2.INPAINT_TELEA), (W0, H0), interpolation=cv2.INTER_CUBIC)
fill = cv2.GaussianBlur(fill, (0, 0), 6)
bgsrc = np.where(hole[..., None] > 0, fill, img0)
bgf = f32(cv2.resize(flatten(cv2.resize(bgsrc, (W0 // 2, H0 // 2), interpolation=cv2.INTER_AREA), 8, 28, 2), (W0, H0), interpolation=cv2.INTER_CUBIC))
bgf = cv2.bilateralFilter(bgf, 9, 0.1, 8)
g = blur(cv2.cvtColor(bgf, cv2.COLOR_BGR2GRAY), 1.5)
gp = poster(g * 100, np.array([0, 22, 40, 58, 76, 100.0]), 1.2) / 100
# indigo night duotone (brand bottom colour #130C2A -> lavender)
c0 = np.array([46, 12, 20]) / 255.0
c1 = np.array([214, 150, 140]) / 255.0
t = np.clip(gp * 0.9, 0, 1)[..., None] ** 1.35
bgc = c0 * (1 - t) + c1 * t
bgc = 0.88 * bgc + 0.12 * bgf * np.array([1.2, 0.85, 0.8])
bink = dog_lines(g, 1.6, 91, 1.8)
bgc = bgc * (1 - 0.7 * bink[..., None]) + c0 * 0.7 * bink[..., None]
# depth: darken edges/bottom, warm brand glow behind head & shoulders
Y, X = np.mgrid[0:H0, 0:W0].astype(np.float32)
glow = np.exp(-(((X - 520) / 420) ** 2 + ((Y - 520) / 520) ** 2))
GLOW = np.array([70, 150, 255]) / 255.0               # BGR warm yellow-orange
bgc = 1 - (1 - bgc) * (1 - 0.38 * glow[..., None] * GLOW)   # screen
vig = np.clip(1 - 0.55 * (((X - 540) / 760) ** 2 + ((Y - 760) / 1150) ** 2), 0.25, 1)
bgc *= vig[..., None]
bgc = np.clip(bgc + blur(rng.normal(0, 1, (H0, W0)).astype(np.float32), 0.7)[..., None] * 0.012, 0, 1)
cv2.imwrite(f"{outdir}/bg.png", (bgc * 255 + 0.5).astype(np.uint8))
