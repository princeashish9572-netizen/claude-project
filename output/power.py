"""Power pass: beat zoom punches, shake, RGB split, grade, vignette, grain, kinetic text."""
import subprocess, sys, json
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

D = '/tmp/claude-0/s/914953903736/scratchpad/edit/v2'
inp, out = f'{D}/video.mp4', f'{D}/video_power.mp4'
W, H, FPS = 1080, 1920, 30

# cut times from segment list
segs = [l.split("'")[1] for l in open(f'{D}/list.txt')]
cuts, t = [], 0.0
for s in segs:
    cuts.append(round(t, 3))
    t += float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f'{D}/{s}']))
cuts = cuts[1:]
beats = [0.56, 1.18, 1.86, 2.53, 3.2, 3.88, 4.53, 5.2, 5.87, 6.52, 7.2, 7.87, 8.54, 9.2, 9.87, 10.54,
         11.19, 11.87, 12.54, 13.24, 13.89, 14.54, 15.23, 15.88, 16.53, 17.21, 17.88, 18.53, 19.2, 19.85, 20.5]
HEAVY = [1.86, 3.2, 4.88, 6.52, 11.87, 19.2]   # big moments: entry, students stand, walk, montage, ending
SKIP_FX_AFTER = 20.4                            # let the fade-out breathe

def since(evts, tt):
    p = [tt - e for e in evts if 0 <= tt - e < 1.0]
    return min(p) if p else None

# precomputed vignette + grain
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
VIG = np.clip(1.0 - 0.42 * np.clip(r - 0.45, 0, None) ** 1.6, 0.45, 1.0)[..., None]
rng = np.random.default_rng(7)
GRAIN = [rng.normal(0, 7, (H, W, 1)).astype(np.float32) for _ in range(8)]
# S-curve LUT for punchier contrast
x = np.arange(256) / 255.0
LUT = np.clip(255 * (x + 0.18 * np.sin(2 * np.pi * (x - 0.5)) * -0.5 * -1 * 0 + (x - 0.5) * 0.0), 0, 255)
LUT = np.clip(255 * (0.5 + (x - 0.5) * 1.12 + 0.07 * np.sin(2 * np.pi * x) * -1), 0, 255).astype(np.uint8)

FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
TEXTS = [  # (start, end, lines[(text,size)], y_center)
    (1.90, 3.15, [('THE ENTRY', 150)], 0.78),
    (3.24, 4.48, [('RESPECT', 190)], 0.78),
    (19.25, 21.2, [('BHASKAR', 170), ('FOUNDATION', 92)], 0.80),
]

def text_layer(lines, scale, alpha):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    hs, items = 0, []
    for txt, sz in lines:
        f = ImageFont.truetype(FONT, max(10, int(sz * scale)))
        bb = d.textbbox((0, 0), txt, font=f)
        items.append((txt, f, bb)); hs += (bb[3] - bb[1]) + 18
    return img, items, hs

def draw_text(frame, spec, tt):
    s, e, lines, yc = spec
    k = tt - s
    scale = 1.35 - 0.35 * min(1, k / 0.14)          # slam in
    alpha = min(1, k / 0.08) * min(1, (e - tt) / 0.15)
    img, items, hs = text_layer(lines, scale, alpha)
    d = ImageDraw.Draw(img)
    y = int(H * yc - hs / 2)
    for txt, f, bb in items:
        w = bb[2] - bb[0]; x0 = (W - w) // 2 - bb[0]
        d.text((x0 + 6, y + 8 - bb[1]), txt, font=f, fill=(0, 0, 0, int(170 * alpha)))
        d.text((x0, y - bb[1]), txt, font=f, fill=(255, 255, 255, int(255 * alpha)))
        y += (bb[3] - bb[1]) + 18
    shadow = img.filter(ImageFilter.GaussianBlur(10))
    base = Image.fromarray(frame[..., ::-1]).convert('RGBA')
    base.alpha_composite(shadow); base.alpha_composite(img)
    return np.array(base.convert('RGB'))[..., ::-1]

cap = cv2.VideoCapture(inp)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS),
                        '-i', '-', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
n = 0
while True:
    ok, f = cap.read()
    if not ok: break
    tt = n / FPS
    fx = tt < SKIP_FX_AFTER
    # zoom punch: strong on cuts/heavy hits, light on every beat
    z = 1.0
    dc, db, dh = since(cuts, tt), since(beats, tt), since(HEAVY, tt)
    if fx:
        if dh is not None: z += 0.11 * np.exp(-dh * 9)
        elif dc is not None: z += 0.06 * np.exp(-dc * 10)
        if db is not None: z += 0.03 * np.exp(-db * 12)
    # shake on heavy hits
    sx = sy = 0.0
    if fx and dh is not None and dh < 0.3:
        amp = 26 * (1 - dh / 0.3)
        sx, sy = amp * np.sin(tt * 90), amp * np.cos(tt * 70)
    if z != 1.0 or sx or sy:
        M = np.float32([[z, 0, (1 - z) * W / 2 + sx], [0, z, (1 - z) * H / 2 + sy]])
        f = cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    # RGB split right after cuts
    if fx and dc is not None and dc < 0.12:
        sh = int(16 * (1 - dc / 0.12)) + 2
        b, g, rr = cv2.split(f)
        f = cv2.merge([np.roll(b, -sh, axis=1), g, np.roll(rr, sh, axis=1)])
    # grade
    f = cv2.LUT(f, LUT).astype(np.float32)
    f = f * VIG + (GRAIN[n % 8] if tt < 20.6 else 0)
    f = np.clip(f, 0, 255).astype(np.uint8)
    for spec in TEXTS:
        if spec[0] <= tt < spec[1]:
            f = draw_text(f, spec, tt)
    enc.stdin.write(f.tobytes()); n += 1
enc.stdin.close(); enc.wait()
print('frames', n, 'cuts', cuts)
