import subprocess, sys, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = sys.argv[1]
PREVIEW = [float(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else []
W, H, FPS = 1080, 1920, 30
SRC_W, SRC_H = 1100, 554
CUT_DUR = 57.141000
TB = 28.04
JUMPS = [20.34, 28.04 + 14.25]            # section switch (output time)
HOOK = 3.2            # hook duration
END = 2.6             # end card
TOTAL = CUT_DUR + END
NF = int(TOTAL * FPS)

F = "/usr/share/fonts/opentype/inter/"
def font(name, size): return ImageFont.truetype(F + name, size)
BLACK = lambda s: font("InterDisplay-Black.otf", s)
XB = lambda s: font("InterDisplay-ExtraBold.otf", s)
BOLD = lambda s: font("Inter-Bold.otf", s)
SEMI = lambda s: font("Inter-SemiBold.otf", s)

YEL = (255, 204, 0); RED = (230, 40, 50); WHITE = (255, 255, 255); NAVY = (12, 16, 40)

# ---------- helpers ----------
def ease_out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ease_back(x):
    x = min(max(x, 0), 1); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def clamp01(x): return min(max(x, 0.0), 1.0)

def to_sprite(img):  # PIL RGBA -> premult float arrays
    a = np.asarray(img).astype(np.float32) / 255.0
    return a

def text_sprite(txt, fnt, fill, stroke=0, stroke_fill=(0, 0, 0), shadow=True, pad=30):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, t, r, b = d.textbbox((0, 0), txt, font=fnt, stroke_width=stroke)
    w, h = r - l + pad * 2, b - t + pad * 2
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((pad - l + 4, pad - t + 6), txt, font=fnt, fill=(0, 0, 0, 170), stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
        img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(img).text((pad - l, pad - t), txt, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return to_sprite(img)

def pill_sprite(txt, fnt, bg, fg, padx=34, pady=16, radius=None, w=None, icon=None):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, t, r, b = d.textbbox((0, 0), txt, font=fnt)
    tw, th = r - l, b - t
    iw = 0 if icon is None else th + 24
    bw = w or (tw + padx * 2 + iw); bh = th + pady * 2
    rad = radius if radius is not None else bh // 2
    m = 24
    img = Image.new("RGBA", (bw + m * 2, bh + m * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((m, m + 8, m + bw, m + bh + 8), rad, fill=(0, 0, 0, 140))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(10)))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle((m, m, m + bw, m + bh), rad, fill=bg)
    x = m + padx
    if icon == "check":
        cy = m + bh // 2; r_ = th // 2 + 4
        dr.ellipse((x, cy - r_, x + 2 * r_, cy + r_), fill=YEL)
        dr.line([(x + r_ * 0.5, cy), (x + r_ * 0.9, cy + r_ * 0.45), (x + r_ * 1.55, cy - r_ * 0.45)], fill=NAVY, width=7, joint="curve")
        x += iw
    dr.text((x - l, m + pady - t), txt, font=fnt, fill=fg)
    return to_sprite(img)

def blend(dst, spr, cx, cy, scale=1.0, alpha=1.0):
    if alpha <= 0.003 or scale <= 0.01: return
    if abs(scale - 1) > 1e-3:
        h, w = spr.shape[:2]
        spr = cv2.resize(spr, (max(1, int(w * scale)), max(1, int(h * scale))), interpolation=cv2.INTER_LINEAR)
    h, w = spr.shape[:2]
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    x1, y1 = x0 + w, y0 + h
    sx0, sy0 = max(0, -x0), max(0, -y0)
    x0c, y0c, x1c, y1c = max(0, x0), max(0, y0), min(dst.shape[1], x1), min(dst.shape[0], y1)
    if x1c <= x0c or y1c <= y0c: return
    s = spr[sy0:sy0 + (y1c - y0c), sx0:sx0 + (x1c - x0c)]
    a = s[..., 3:4] * alpha
    reg = dst[y0c:y1c, x0c:x1c]
    reg[:] = reg * (1 - a) + s[..., :3] * a

# ---------- static layers ----------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
g = (yy / H)[..., None]
bg = (np.array([14, 18, 52]) * (1 - g) + np.array([6, 8, 22]) * g).astype(np.float32) / 255.0
# diagonal stripes texture
stripes = ((((xx + yy) // 60) % 2) * 0.018)[..., None]
bg = np.clip(bg + stripes, 0, 1)

def glow(r, col):
    s = np.zeros((2 * r, 2 * r, 4), np.float32)
    yv, xv = np.mgrid[0:2 * r, 0:2 * r]
    d = np.sqrt((xv - r) ** 2 + (yv - r) ** 2) / r
    s[..., 3] = np.clip(1 - d, 0, 1) ** 2 * 0.45
    s[..., :3] = np.array(col) / 255.0
    return s
GLOW_Y = glow(420, YEL); GLOW_R = glow(380, RED); GLOW_B = glow(460, (60, 90, 255))

CW, CH = 1040, 780
CX0, CY0 = 20, 425
mask = Image.new("L", (CW, CH), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, CW - 1, CH - 1), 34, fill=255)
CMASK = (np.asarray(mask.filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) / 255.0)[..., None]
# card frame: border + shadow
FM = 40
fr = Image.new("RGBA", (CW + FM * 2, CH + FM * 2), (0, 0, 0, 0))
sh = Image.new("RGBA", fr.size, (0, 0, 0, 0))
ImageDraw.Draw(sh).rounded_rectangle((FM - 6, FM + 14, FM + CW + 6, FM + CH + 26), 40, fill=(0, 0, 0, 200))
fr = Image.alpha_composite(fr, sh.filter(ImageFilter.GaussianBlur(18)))
gl = Image.new("RGBA", fr.size, (0, 0, 0, 0))
ImageDraw.Draw(gl).rounded_rectangle((FM - 10, FM - 10, FM + CW + 10, FM + CH + 10), 44, outline=YEL + (200,), width=10)
fr = Image.alpha_composite(fr, gl.filter(ImageFilter.GaussianBlur(14)))
ImageDraw.Draw(fr).rounded_rectangle((FM - 7, FM - 7, FM + CW + 6, FM + CH + 6), 40, outline=YEL + (255,), width=7)
FRAME = to_sprite(fr)

# corner accents (tech brackets)
def bracket():
    im = Image.new("RGBA", (120, 120), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.line([(8, 110), (8, 8), (110, 8)], fill=WHITE + (255,), width=8, joint="curve")
    return im
BR = bracket()
BRS = [to_sprite(BR), to_sprite(BR.transpose(Image.FLIP_LEFT_RIGHT)), to_sprite(BR.transpose(Image.FLIP_TOP_BOTTOM)), to_sprite(BR.transpose(Image.ROTATE_180))]

# ---------- text sprites ----------
BRAND = pill_sprite("BHASKAR FOUNDATION", BOLD(30), (255, 255, 255, 30), WHITE, padx=28, pady=12)
TAG = pill_sprite("NEW BATCH ALERT", BLACK(38), RED + (255,), WHITE, padx=40, pady=16)
LIVE = pill_sprite("LIVE CLASS", BOLD(26), (0, 0, 0, 170), WHITE, padx=50, pady=10)
SECT = [
    dict(title=text_sprite("MATHS SPECIAL", BLACK(118), YEL, stroke=0),
         sub=text_sprite("with Bhaskar Sir  •  Maths Wizard", SEMI(44), WHITE),
         chips=[pill_sprite(t, BOLD(40), (255, 255, 255, 235), NAVY, w=900, padx=40, pady=30, radius=26, icon="check") for t in
                ["SSC  •  Railway  •  Banking  •  Defence", "Batch Timing: 8:00 – 9:00 AM", "All Competitive Exams Covered"]]),
    dict(title=text_sprite("AARAMBH 1.0", BLACK(124), YEL),
         sub=text_sprite("English Special Batch  •  Atul Sir", SEMI(44), WHITE),
         chips=[pill_sprite(t, BOLD(40), (255, 255, 255, 235), NAVY, w=900, padx=40, pady=30, radius=26, icon="check") for t in
                ["Target: SSC CGL 2027", "Hybrid Mode: Online + Offline", "Limited Seats Only!"]]),
]
CTA = pill_sprite("ABHI ADMISSION LO  →", BLACK(54), YEL + (255,), NAVY, padx=70, pady=34, radius=24)
CTA_SUB = text_sprite("Seats Limited  •  Jaldi Join Karo", SEMI(36), (255, 255, 255, 210), shadow=False)
NEXT = pill_sprite("NEXT:  ENGLISH SPECIAL", BLACK(56), RED + (255,), WHITE, padx=60, pady=28, radius=20)

HOOK_L = [text_sprite("SSC • Railway • Banking", XB(66), WHITE),
          text_sprite("ki taiyari kar rahe ho?", XB(74), WHITE),
          text_sprite("YE VIDEO", BLACK(140), YEL, stroke=6, stroke_fill=(0, 0, 0)),
          text_sprite("SKIP MAT KARNA!", BLACK(104), YEL, stroke=6, stroke_fill=(0, 0, 0)),
          pill_sprite("2 Batches  •  2 Experts  •  1 Mauka", BOLD(44), RED + (255,), WHITE, padx=40, pady=22)]

END_L = [text_sprite("ADMISSION", BLACK(150), WHITE), text_sprite("OPEN", BLACK(190), YEL, stroke=4, stroke_fill=(0, 0, 0)),
         pill_sprite("Maths Special  +  Aarambh 1.0 English", BOLD(44), (255, 255, 255, 235), NAVY, padx=40, pady=26, radius=26),
         pill_sprite("BHASKAR FOUNDATION", BLACK(52), RED + (255,), WHITE, padx=50, pady=24),
         text_sprite("Seats limited hai — aaj hi enroll karo!", SEMI(44), WHITE)]

BPM = 124.0; BP = 60.0 / BPM
def kick(t): return math.exp(-((t % BP) / BP) * 7)
rng = np.random.default_rng(7)
PART = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(40, 140), rng.uniform(2, 5), rng.uniform(0, 6.28), rng.choice([0, 1])) for _ in range(70)]
def rot_sprite(txt, bg, fg, ang):
    im = Image.fromarray((pill_sprite(txt, BLACK(46), bg, fg, padx=36, pady=20, radius=16) * 255).astype(np.uint8), "RGBA")
    return to_sprite(im.rotate(ang, resample=Image.BICUBIC, expand=True))
STK = [(5.0, rot_sprite("MORNING BATCH 8–9 AM", YEL + (255,), NAVY, 7)),
       (12.0, rot_sprite("SSC • RAILWAY • BANKING", RED + (255,), WHITE, -6)),
       (19.0, rot_sprite("MATHS WIZARD", YEL + (255,), NAVY, 6)),
       (31.0, rot_sprite("SSC CGL 2027", YEL + (255,), NAVY, 7)),
       (38.0, rot_sprite("ONLINE + OFFLINE", RED + (255,), WHITE, -6)),
       (46.0, rot_sprite("LIMITED SEATS!", RED + (255,), WHITE, 6))]
vy_, vx_ = np.mgrid[0:CH, 0:CW].astype(np.float32)
VIG = (1 - 0.35 * (((vx_ - CW / 2) / (CW / 2)) ** 2 + ((vy_ - CH / 2) / (CH / 2)) ** 2) ** 1.5).clip(0.55, 1)[..., None]
END_L.append(pill_sprite("FOLLOW KARO  •  UPDATES PAAO", BOLD(40), (255, 255, 255, 40), WHITE, padx=36, pady=18))

# ---------- I/O ----------
reader = subprocess.Popen(["ffmpeg", "-v", "error", "-i", f"{S}/cut.mkv", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
writer = None if PREVIEW else subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", f"{S}/video_only.mp4"], stdin=subprocess.PIPE)
fsz = SRC_W * SRC_H * 3
last_src = None; end_bg = None

for i in range(NF):
    t = i / FPS
    if t < CUT_DUR:
        buf = reader.stdout.read(fsz)
        if len(buf) == fsz:
            last_src = np.frombuffer(buf, np.uint8).reshape(SRC_H, SRC_W, 3)
    src = last_src
    frame = bg.copy()
    # moving glows
    blend(frame, GLOW_Y, 900 + 80 * math.sin(t * 0.5), 250 + 60 * math.cos(t * 0.4))
    blend(frame, GLOW_B, 150 + 70 * math.cos(t * 0.35), 1250 + 90 * math.sin(t * 0.3))
    blend(frame, GLOW_R, 950 + 60 * math.sin(t * 0.45 + 1), 1650 + 70 * math.cos(t * 0.5))
    kb = kick(t)
    blend(frame, GLOW_Y, W / 2, 255, 1.0 + 0.25 * kb, 0.35 * kb)
    for (px, py, sp, rr, ph, cc) in PART:
        yy_ = int((py - sp * t) % (H + 40)) - 20; xx_ = int(px + 25 * math.sin(t * 1.3 + ph))
        a_ = 0.35 + 0.35 * math.sin(t * 3 + ph)
        col = (1.0, 0.85, 0.2) if cc else (1.0, 1.0, 1.0)
        cv2.circle(frame, (xx_, yy_), int(rr), tuple(c * a_ for c in col), -1, lineType=cv2.LINE_AA) if a_ > 0.05 else None

    if t >= CUT_DUR:  # ---------------- END CARD ----------------
        if end_bg is None:
            v = cv2.resize(src, (int(SRC_W * H / SRC_H * 0.6), int(H * 0.6)))
            v = cv2.GaussianBlur(v, (0, 0), 18)
            v = cv2.resize(v, (W * 2, H))[:, W // 2: W // 2 + W]
            end_bg = v.astype(np.float32) / 255.0 * 0.35
        te = t - CUT_DUR
        frame = frame * 0.5 + end_bg
        flash = max(0, 1 - te / 0.25)
        blend(frame, END_L[0], W / 2, 640 - 120 * (1 - ease_out(te / 0.4)), 1, ease_out(te / 0.3))
        blend(frame, END_L[1], W / 2, 820, ease_back((te - 0.15) / 0.45) * (1 + 0.03 * math.sin(te * 8)), clamp01((te - 0.15) / 0.2))
        blend(frame, END_L[2], W / 2 + 900 * (1 - ease_out((te - 0.45) / 0.4)), 1060, 1, clamp01((te - 0.45) / 0.2))
        blend(frame, END_L[3], W / 2, 1220, ease_back((te - 0.7) / 0.4), clamp01((te - 0.7) / 0.2))
        blend(frame, END_L[4], W / 2, 1380 + 40 * (1 - ease_out((te - 0.95) / 0.4)), 1, clamp01((te - 0.95) / 0.3))
        blend(frame, END_L[5], W / 2, 1500, 1, clamp01((te - 1.3) / 0.3))
        frame = frame + flash * 0.8
        alpha_out = clamp01((TOTAL - t) / 0.35)
        frame = frame * alpha_out
    else:  # ---------------- MAIN ----------------
        sec = 0 if t < TB else 1
        ts = t - (0 if sec == 0 else TB)       # time in section
        la = t - HOOK if sec == 0 else ts + 10  # layout anim time
        # video card with slow zoom + punch
        seclen = TB if sec == 0 else CUT_DUR - TB
        z = 1.0 + 0.06 * (ts / seclen) + 0.10 * max(0, 1 - ts / 0.6) ** 2
        for jc in JUMPS:
            if 0 <= t - jc < 0.45: z += 0.09 * (1 - (t - jc) / 0.45) ** 2
        ch = SRC_H / z; cw = ch * CW / CH
        cx, cy = (580 if sec == 0 else 721), SRC_H / 2
        x0 = int(min(max(0, cx - cw / 2), SRC_W - cw)); y0 = int(min(max(0, cy - ch / 2), SRC_H - ch))
        crop = src[y0:y0 + int(ch), x0:x0 + int(cw)]
        vid = cv2.resize(crop, (CW, CH), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
        lum = vid.mean(axis=2, keepdims=True)
        vid = np.clip(((lum + (vid - lum) * 1.18) - 0.5) * 1.1 + 0.5, 0, 1) * VIG
        cs = 0.88 + 0.12 * ease_back(la / 0.5) if sec == 0 else 1.0
        cyc = CY0 + CH / 2
        if abs(cs - 1) > 1e-3:
            vs = cv2.resize(vid, (int(CW * cs), int(CH * cs))); ms = cv2.resize(CMASK[..., 0], (int(CW * cs), int(CH * cs)))[..., None]
            fs = cv2.resize(FRAME, (int(FRAME.shape[1] * cs), int(FRAME.shape[0] * cs)))
        else:
            vs, ms, fs = vid, CMASK, FRAME
        blend(frame, fs, W / 2, cyc)
        blend(frame, fs, W / 2, cyc, 1.0, 0.6 * kb)
        hh, ww = vs.shape[:2]; vx0, vy0 = int(W / 2 - ww / 2), int(cyc - hh / 2)
        reg = frame[vy0:vy0 + hh, vx0:vx0 + ww]; reg[:] = reg * (1 - ms) + vs * ms
        # brackets + live badge
        ba = clamp01((la - 0.3) / 0.3)
        off = 14 * math.sin(t * 3)
        blend(frame, LIVE, 190, CY0 + 50, 1, ba)
        if int(t * 2) % 2 == 0 and ba > 0:
            cv2.circle(frame, (90, CY0 + 50), 9, (1.0, 0.15, 0.2), -1, lineType=cv2.LINE_AA)
        # header
        blend(frame, BRAND, W / 2, 70 - 80 * (1 - ease_out(la / 0.4)), 1, clamp01(la / 0.3))
        blend(frame, TAG, W / 2, 150, ease_back((la - 0.1) / 0.4) * (1 + 0.035 * math.sin(t * 6)), clamp01((la - 0.1) / 0.2))
        # titles: section transition
        for k in (0, 1):
            d = SECT[k]
            if k == 0:
                if sec == 1 and ts > 0.45: continue
                inn = ease_out((la - 0.2) / 0.5); out = ease_out(ts / 0.4) if sec == 1 else 0
                tx = W / 2 - 1200 * (1 - inn) - 1200 * out; al = clamp01((la - 0.2) / 0.3) * (1 - out)
                sx = W / 2 + 1200 * (1 - ease_out((la - 0.35) / 0.5)) - 1200 * out
            else:
                if sec == 0: continue
                inn = ease_out((ts - 0.2) / 0.5); tx = W / 2 + 1200 * (1 - inn); al = clamp01((ts - 0.2) / 0.3)
                sx = W / 2 - 1200 * (1 - ease_out((ts - 0.35) / 0.5))
            blend(frame, d["title"], tx, 255, 1 + 0.03 * kb, al)
            blend(frame, d["sub"], sx, 352, 1, al)
        swp = (t % 4.0) / 0.9
        if swp < 1 and t > HOOK + 0.8 and not (sec == 1 and ts < 1.2) and not (sec == 0 and ts > TB - 0.6):
            bx_ = int(-200 + swp * 1500)
            for k_ in range(-40, 41, 4):
                x_ = bx_ + k_
                if 0 <= x_ < W - 60: frame[200:315, x_:x_ + 4] = np.clip(frame[200:315, x_:x_ + 4] + 0.22 * (1 - abs(k_) / 40), 0, 1)
        # stickers
        for (st, spr) in STK:
            dt_ = t - st
            if 0 <= dt_ < 3.4:
                sc = ease_back(dt_ / 0.35) * (1 + 0.04 * kb) * (1 - ease_out((dt_ - 3.1) / 0.3))
                blend(frame, spr, W - 45 - spr.shape[1] / 2 + 6 * math.sin(dt_ * 5), CY0 + 95, sc, clamp01(dt_ / 0.1))
        # chips
        cs_t = la - 0.6 if sec == 0 else ts - 0.5
        chips = SECT[sec]["chips"]
        for j, c in enumerate(chips):
            p = ease_out((cs_t - j * 0.18) / 0.45)
            out = ease_out((ts - (TB - 0.4)) / 0.35) if sec == 0 else 0
            blend(frame, c, W / 2 - 1100 * (1 - p) + 1100 * out, 1290 + j * 112, 1, clamp01((cs_t - j * 0.18) / 0.25))
        # CTA
        cp = la - 1.2
        pulse = 1 + 0.045 * max(0, math.sin(t * 4.2)) ** 2
        blend(frame, CTA, W / 2, 1660, ease_back(cp / 0.45) * pulse, clamp01(cp / 0.2))
        # shine sweep on CTA
        if cp > 0.5:
            sp = ((t * 0.5) % 1.6) / 1.6
            sxp = int(180 + sp * 900)
            if 200 < sxp < 880:
                ov = frame[1605:1715, sxp - 20:sxp + 20]; ov[:] = np.clip(ov + 0.18, 0, 1)
        blend(frame, CTA_SUB, W / 2, 1785, 1, clamp01((cp - 0.3) / 0.3))
        # progress bar
        cv2.rectangle(frame, (60, 1855), (W - 60, 1865), (0.2, 0.22, 0.35), -1)
        cv2.rectangle(frame, (60, 1855), (60 + int((W - 120) * t / CUT_DUR), 1865), (1.0, 0.8, 0.0), -1)
        for jc in JUMPS:
            if 0 <= t - jc < 0.12: frame = frame + 0.25 * (1 - (t - jc) / 0.12)
        # section transition: flash + NEXT banner
        if sec == 1 and ts < 1.6:
            frame = frame + max(0, 1 - ts / 0.2) * 0.85
            if ts < 1.4:
                bx = W / 2 + 1400 * (1 - ease_out(ts / 0.3)) - 1400 * ease_out((ts - 1.05) / 0.35)
                blend(frame, NEXT, bx, cyc, 1)
        if sec == 1 and ts < 0.5:
            a_ = int(16 * (1 - ts / 0.5) * math.sin(ts * 90)); frame = np.roll(frame, a_, axis=1)
        # ---------------- HOOK ----------------
        if t < HOOK + 0.4:
            fo = 1 - ease_out((t - HOOK) / 0.4)
            frame = frame * (1 - 0.82 * fo) + np.array([0.02, 0.02, 0.07]) * 0.82 * fo
            sk = 10 * math.sin(t * 60) * max(0, 1 - (t - 1.25) / 0.35) if t > 1.25 else 0
            up = -150 * ease_out((t - HOOK) / 0.4)
            blend(frame, HOOK_L[0], W / 2, 640 + up, ease_back((t - 0.05) / 0.35), clamp01((t - 0.05) / 0.15) * fo)
            blend(frame, HOOK_L[1], W / 2, 750 + up, ease_back((t - 0.45) / 0.35), clamp01((t - 0.45) / 0.15) * fo)
            blend(frame, HOOK_L[2], W / 2 + sk, 940 + up, 2.2 - 1.2 * ease_out((t - 1.15) / 0.25), clamp01((t - 1.15) / 0.1) * fo)
            blend(frame, HOOK_L[3], W / 2 - sk, 1085 + up, 2.2 - 1.2 * ease_out((t - 1.4) / 0.25), clamp01((t - 1.4) / 0.1) * fo)
            blend(frame, HOOK_L[4], W / 2, 1260 + up + 60 * (1 - ease_out((t - 2.0) / 0.35)), 1, clamp01((t - 2.0) / 0.25) * fo)
            if t < HOOK:
                frame = np.roll(frame, int(6 * kb * math.sin(t * 50)), axis=0)
            for ft in (1.15, 1.4):
                if 0 <= t - ft < 0.12: frame = frame + (1 - (t - ft) / 0.12) * 0.35
        # vignette-ish fade in at very start
        if t < 0.15: frame = frame * (t / 0.15)
    out = (np.clip(frame, 0, 1) * 255).astype(np.uint8)
    if PREVIEW:
        if any(abs(t - pt) < 0.5 / FPS for pt in PREVIEW): cv2.imwrite(f"{S}/frames/p_{t:06.2f}.jpg", cv2.cvtColor(out, cv2.COLOR_RGB2BGR))
        if t > max(PREVIEW): break
        continue
    writer.stdin.write(out.tobytes())
    if i % 300 == 0: print(i, NF, flush=True)

reader.kill()
if writer: writer.stdin.close(); writer.wait()
print("done")
