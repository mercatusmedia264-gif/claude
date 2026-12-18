"""FitFightPro story « À toi de jouer » — v3, new GTA loading-screen render.

0.00-2.96 s  original v2 frames (gym footage + FitFightPro tag), untouched
2.96-3.66 s  freeze, punch-in, light streaks, white flash, diagonal ink reveal
3.66-12.0 s  illustrated character over inked indigo gym (slow parallax push-in)
             + the v2 overlays at the v2 timings (tag, title, NIV badge, loading bar, CTA)

usage: python3 render.py <v2.mp4> <workdir with char.png/bg.png/char_shadow.png/clean074.png> <out.mp4>
"""
import subprocess, sys, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

SRC, WORK, OUT = sys.argv[1:4]
W, H, FPS, N = 1080, 1920, 25, 300
FIRST_NEW = 74                       # frame index (0-based) where the new render takes over
T0 = FIRST_NEW / FPS                 # 2.96 s

YEL = (234, 226, 37); NIGHT = (19, 12, 42); INK = (10, 10, 10)

# ------------------------------------------------------------------ helpers
def clamp01(x): return max(0.0, min(1.0, x))
def ease_out_cubic(x): x = clamp01(x); return 1 - (1 - x) ** 3
def ease_in_out(x): x = clamp01(x); return x * x * (3 - 2 * x)
def ease_out_back(x, s=1.6): x = clamp01(x) - 1; return 1 + x * x * ((s + 1) * x + s)
def ramp(t, a, b): return clamp01((t - a) / (b - a))

def load_rgba(p):
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
    if im.shape[2] == 3: im = np.dstack([im, np.ones(im.shape[:2], np.float32)])
    return np.dstack([im[..., 2], im[..., 1], im[..., 0], im[..., 3]])   # -> RGBA

def over(dst, rgba, x=0, y=0, opacity=1.0):
    """alpha-composite rgba (float RGBA) onto dst (float RGB) at integer x,y"""
    h, w = rgba.shape[:2]
    x0, y0 = max(x, 0), max(y, 0); x1, y1 = min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0 or opacity <= 0: return
    s = rgba[y0 - y:y1 - y, x0 - x:x1 - x]
    a = s[..., 3:4] * opacity
    dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1 - a) + s[..., :3] * a

def zoom(img, s, cx=540, cy=900, dx=0, dy=0, interp=cv2.INTER_LINEAR):
    M = np.float32([[s, 0, (1 - s) * cx + dx], [0, s, (1 - s) * cy + dy]])
    return cv2.warpAffine(img, M, (W, H), flags=interp, borderMode=cv2.BORDER_REFLECT)

# ------------------------------------------------------------------ layers
bg = load_rgba(f"{WORK}/bg.png")[..., :3]
char = load_rgba(f"{WORK}/char.png")
photo = load_rgba(f"{WORK}/clean074.png")[..., :3]
shadow_a = cv2.imread(f"{WORK}/char_shadow.png", 0).astype(np.float32) / 255
shadow_a = cv2.GaussianBlur(shadow_a, (0, 0), 5)
A = "assets"
logo_tag = load_rgba(f"{A}/logo_tag.png")
niv = load_rgba(f"{A}/niv_badge.png")
label = load_rgba(f"{A}/label.png")
cta_line = load_rgba(f"{A}/cta_line.png"); cta_icon = load_rgba(f"{A}/cta_icon.png"); cta_phone = load_rgba(f"{A}/cta_phone.png")

def text_layer(draw_fn, size=(W, 420)):
    im = Image.new("RGBA", size, (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(im))
    return np.asarray(im).astype(np.float32) / 255

def spaced(d, x, y, text, font, fill, spacing=0, stroke=0):
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill, stroke_width=stroke, stroke_fill=fill)
        x += font.getlength(ch) + spacing

F_TITLE = ImageFont.truetype("fonts/Graduate.ttf", 137)
F_TAG = ImageFont.truetype("fonts/BSC700.ttf", 40)
F_PCT = ImageFont.truetype("fonts/BC700.ttf", 38)

def title_word(text, color):
    """Graduate, faux-bold, hard black drop shadow; returned with its own top-left offset"""
    def fn(d):
        spaced(d, 24, 30 + 8, text, F_TITLE, INK + (255,), 2, 3)          # shadow (dx 4, dy 8)
        spaced(d, 20, 30, text, F_TITLE, color + (255,), 2, 3)
    return text_layer(fn, (W, 200))

# baseline alignment: Graduate cap top sits at +27*137/150 from the draw y with stroke 3
CAP_OFF = round(27 * 137 / 150)
title1 = title_word("À TOI DE", (255, 255, 255)); T1_XY = (64 - 20, 1383 - CAP_OFF - 30)
title2 = title_word("JOUER", YEL);                 T2_XY = (65 - 20, 1516 - CAP_OFF - 30)

def tag_layer():
    def fn(d):
        d.polygon([(0, 0), (481, 0), (462, 61), (0, 61)], fill=YEL + (255,))
        spaced(d, 22, 4, "NOUVEAU PERSONNAGE", F_TAG, (10, 9, 12, 255), 2)
    sup = Image.new("RGBA", (W, 62), (0, 0, 0, 0)); fn(ImageDraw.Draw(sup))
    return np.asarray(sup).astype(np.float32) / 255
tag = tag_layer(); TAG_XY = (64, 1290)

def pct_layer(p):
    s = f"{p}%"
    def fn(d):
        x = 1010 - sum(F_PCT.getlength(c) + 1 for c in s) + 1
        spaced(d, x, 0, s, F_PCT, (255, 255, 255, 255), 1)
    return text_layer(fn, (W, 50))

def bar_layer(frac, t):
    im = Image.new("RGBA", (W, 30), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([64, 0, 1015, 21], outline=(255, 255, 255, 255), width=3)
    x1 = 70 + round((1009 - 70) * frac)
    if x1 > 70:
        fill = Image.new("RGBA", (W, 30), (201, 191, 22, 255)); fd = ImageDraw.Draw(fill)
        off = (t * 60) % 22                                     # stripes scroll like v2
        for k in range(-2, 50):
            x = 70 + k * 22 - off
            fd.polygon([(x, 15), (x + 8, 6), (x + 16, 6), (x + 8, 15)], fill=YEL + (255,))
        m = Image.new("L", (W, 30), 0); ImageDraw.Draw(m).rectangle([70, 6, x1, 15], fill=255)
        im.paste(fill, (0, 0), m)
    return np.asarray(im).astype(np.float32) / 255

# bottom gradient (solid #130C2A from y=1640 down, like v2)
yy = np.arange(H, dtype=np.float32)
g = np.clip((yy - 1000) / (1640 - 1000), 0, 1); g = g * g * (3 - 2 * g)
GRAD = np.zeros((H, W, 4), np.float32); GRAD[..., :3] = np.array(NIGHT) / 255; GRAD[..., 3] = g[:, None]

# light streaks: diagonal bands rising to the right, like v2
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
DIAG = (XX * 0.5 - YY * 0.866)                                # coordinate across the bands
def streaks(u):
    out = np.zeros((H, W), np.float32)
    for k, (delay, width, gain) in enumerate([(0.00, 34, 1.0), (0.07, 16, 0.8), (0.13, 60, 0.55), (0.20, 12, 0.7)]):
        p = ramp(u, 0.05 + delay, 0.62 + delay)
        if p <= 0 or p >= 1: continue
        c = -1700 + 2400 * ease_in_out(p)
        out += gain * np.exp(-((DIAG - c) / width) ** 2) * math.sin(math.pi * p)
    return out

STREAK_COL = np.array([1.0, 0.97, 0.62], np.float32)

# ------------------------------------------------------------------ frame
def illustration(t):
    """character + bg with slow parallax push-in; continuous with the photo at the reveal"""
    k = ease_in_out(ramp(t, 3.3, 12.0))
    s_bg = 1.05 + 0.025 * k
    s_ch = 1.05 + 0.06 * k
    frame = zoom(bg, s_bg)
    sh = zoom(shadow_a, s_ch, dx=14, dy=18)
    frame = frame * (1 - 0.55 * sh[..., None]) + (np.array(NIGHT) / 255 * 0.6) * (0.55 * sh[..., None])
    ch = zoom(char, s_ch)
    frame = frame * (1 - ch[..., 3:4]) + ch[..., :3] * ch[..., 3:4]
    return frame

def render(i):
    t = i / FPS
    u = t - T0
    punch = 1 + 0.05 * ease_out_cubic(u / 0.5)
    REVEAL = (0.30, 0.62)
    rv = ramp(u, *REVEAL)
    if rv < 1:
        ph = zoom(photo, punch)
    if rv > 0:
        il = illustration(t) if u > REVEAL[1] else None
        if il is None:   # during reveal keep the illustration locked to the photo's punch-in
            ch = zoom(char, punch); bgz = zoom(bg, punch); shz = zoom(shadow_a, punch, dx=14, dy=18)
            il = bgz * (1 - 0.55 * shz[..., None]) + (np.array(NIGHT) / 255 * 0.6) * (0.55 * shz[..., None])
            il = il * (1 - ch[..., 3:4]) + ch[..., :3] * ch[..., 3:4]
    if rv <= 0: frame = ph.copy()
    elif rv >= 1: frame = il
    else:
        # diagonal wipe, bottom-left -> top-right, with a glowing seam
        c = -1500 + 2300 * ease_in_out(rv)
        m = np.clip((c - DIAG) / 40 + 0.5, 0, 1)[..., None]
        frame = ph * (1 - m) + il * m
        seam = np.exp(-((DIAG - c) / 26) ** 2)[..., None]
        frame = frame + seam * STREAK_COL * 0.9
    # streaks + flash
    st = streaks(u)
    frame = frame + st[..., None] * STREAK_COL
    flash = 0.75 * math.exp(-((u - 0.44) / 0.09) ** 2)
    frame = frame + flash * (1 - frame) * 0.9
    frame = np.clip(frame, 0, 1)

    # ---------------- overlays (screen-locked)
    over(frame, logo_tag, 0, 250)
    if t >= 4.72:
        over(frame, GRAD, 0, 0, ease_in_out(ramp(t, 4.72, 5.0)))

    def slide(layer, x, y, t0, dur, dist=720):
        p = ramp(t, t0, t0 + dur)
        if p <= 0: return
        q = ease_out_cubic(p)
        if p >= 1: over(frame, layer, x, y); return
        # horizontal motion blur over a 180-degree shutter
        v = dist * (q - ease_out_cubic(ramp(t - 0.5 / FPS, t0, t0 + dur)))
        L = max(1, int(round(v)))
        pm = layer.copy(); pm[..., :3] *= pm[..., 3:4]
        if L > 1:
            k = np.zeros((1, 2 * L + 1), np.float32); k[0, :L + 1] = 1.0 / (L + 1)  # trail to the left
            pad = np.zeros((pm.shape[0], pm.shape[1] + 2 * L, 4), np.float32); pad[:, L:L + pm.shape[1]] = pm
            pm = cv2.filter2D(pad, -1, k, borderType=cv2.BORDER_CONSTANT)
            x -= L
        out = pm.copy(); out[..., :3] /= np.maximum(out[..., 3:4], 1e-6)
        over(frame, out, x - round(dist * (1 - q)), y)

    slide(tag, *TAG_XY, 4.74, 0.20)
    slide(title1, *T1_XY, 4.96, 0.18)
    slide(title2, *T2_XY, 5.24, 0.18)
    if t >= 5.54:
        p = ramp(t, 5.54, 5.74)
        over(frame, niv, 878, 262, ease_in_out(p))
    out_k = 1 - ease_in_out(ramp(t, 9.58, 9.86))
    if t >= 5.78 and out_k > 0:
        a = ease_in_out(ramp(t, 5.78, 5.94)) * out_k
        pct = round(100 * ease_in_out(ramp(t, 6.1, 9.28)))
        over(frame, label, 60, 1645, a)
        over(frame, pct_layer(pct), 0, 1657 - 11, a)
        over(frame, bar_layer(pct / 100, t), 0, 1702, a)
    if t >= 9.58:
        p = ease_out_cubic(ramp(t, 9.58, 9.92))
        dy = round(22 * (1 - p))
        over(frame, cta_line, 186, 1636 + dy, p)
        over(frame, cta_icon, 66, 1658 + dy, p)
        over(frame, cta_phone, 186, 1692 + dy, p)
    return frame

# ------------------------------------------------------------------ main
def main():
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-pix_fmt", "yuv420p",
                            "-profile:v", "high", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    only = [int(x) for x in sys.argv[4].split(",")] if len(sys.argv) > 4 else None
    for i in range(N):
        raw = dec.stdout.read(W * H * 3)
        if only is not None:
            if i in only:
                fr = np.frombuffer(raw, np.uint8).reshape(H, W, 3) if i < FIRST_NEW else (render(i) * 255 + 0.5).astype(np.uint8)
                Image.fromarray(fr).save(f"{OUT}.{i:03d}.png")
            continue
        if i < FIRST_NEW:
            enc.stdin.write(raw)
        else:
            enc.stdin.write((render(i) * 255 + 0.5).astype(np.uint8).tobytes())
        if i % 25 == 0: print(f"frame {i}/{N}", flush=True)
    dec.stdout.close(); dec.wait()
    enc.stdin.close(); enc.wait()

main()
