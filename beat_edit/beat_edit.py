#!/usr/bin/env python3
"""Beat-synced reel editor (9:16, 30fps) - Bhaskar Foundation edition.

Style: slow-mo shots, continuous Ken-Burns zoom, punch-zoom + flash + shake on
beats, diagonal slash intro, dip-to-black, B&W->colour brand hit with logo pop,
fast beat cuts in the drop, bottom gradient section, logo watermark, and a
glowing logo end card.

Usage:  python3 beat_edit.py  (edit CLIPS / SONG / BRAND / PLAN below)
"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
UP = "/root/.claude/uploads/7b27aa55-9912-5363-9555-b5e714fb97e4"
SONG = f"{UP}/901124c0-Video-88845.mp4"           # audio source (reference song)
LOGO = f"{HERE}/assets/logo.png"                     # circular logo with alpha
LOGO_GLOW = f"{HERE}/assets/logo_glow.png"           # logo + gold glow (end card)
OUT_DIR = os.path.join(HERE, "..", "output")
WORK = os.environ.get("WORK", "/tmp/beat_edit_work")
BRAND = ("BHASKAR", "FOUNDATION")
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
GOLD = "0xFFCC33"
W, H, FPS = 720, 1280, 30

# clip id -> (file, extra rotation filter for clips shot sideways)
CLIPS = {
    "wide1":   ("8e4f8d1b-video_20261202_110354.mp4", ""),
    "write":   ("c8ecb72f-video_20261202_105310.mp4", "transpose=1,"),
    "back":    ("bcc12efb-video_20261202_105243.mp4", ""),
    "talk":    ("b016459f-video_20261202_110424.mp4", ""),
    "board":   ("309a3c6c-video_20261202_105602.mp4", ""),
    "studs":   ("6a943d1c-video_20261202_105324.mp4", ""),
    "faces":   ("548ffe1e-video_20261202_105432.mp4", ""),
    "girls":   ("5a66d3e9-video_20261202_105344.mp4", "transpose=1,"),
    "land":    ("6bf2a661-video_20261202_105621.mp4", ""),
    "class2":  ("77a4e049-video_20261202_105336.mp4", "transpose=2,"),
    "boys":    ("e689d7e6-video_20261202_105351.mp4", ""),
    "side":    ("8707e06c-video_20261202_105408.mp4", ""),
    "rear":    ("ee08448d-video_20261202_105531.mp4", ""),
    "wide2":   ("267498b5-video_20261202_110323.mp4", ""),
}

DROP = {"punch": .22, "flash": .3, "shake": 1}
GLITCH = {"punch": .35, "flash": .6, "shake": 1, "glitch": 1}
# Cut points sit on the song's beats (89 BPM, detected with librosa).
# (start, end, clip, source_offset, speed, effects)
PLAN = [
    # --- KHATARNAK opening: black -> "WELCOME TO" hit -> 4 half-beat glitch
    #     cuts -> "BHASKAR FOUNDATION" slam with shake + cinematic bars
    (0.00, 0.88, "wide1", 1.0, 0.70, {"hook": 0.23}),
    (0.88, 1.23, "boys",  3.0, 1.00, GLITCH),
    (1.23, 1.58, "write", 1.0, 1.00, GLITCH),
    (1.58, 1.94, "studs", 1.5, 1.00, GLITCH),
    (1.94, 2.30, "talk",  2.0, 1.00, GLITCH),
    (2.30, 3.60, "wide1", 1.5, 0.60, {"slam": 1}),
    (3.60, 6.25, "back",  1.0, 0.60, {"fadein": .2}),
    (6.25, 8.92, "talk",  1.0, 0.80, {"punch": .15}),
    (8.92, 11.59, "board", 0.5, 0.60, {"punch": .15}),
    (11.59, 14.23, "studs", 0.5, 0.60, {"punch": .15}),
    (14.23, 15.58, "faces", 1.0, 0.70, {"punch": .18}),
    (15.58, 16.90, "girls", 0.5, 0.80, {"punch": .18}),
    (16.90, 18.25, "talk",  6.0, 0.70, {"title": .55}),
    (18.25, 18.90, "land",  4.5, 1.00, DROP),
    (18.90, 19.57, "class2", 1.0, 1.00, DROP),
    (19.57, 20.25, "boys",  3.0, 1.00, DROP),
    (20.25, 20.90, "write", 3.5, 1.00, DROP),
    (20.90, 21.57, "side",  3.0, 1.00, DROP),
    (21.57, 24.92, "rear",  1.0, 0.60, {"punch": .12, "gradient": 1}),
    (24.92, 26.91, "wide2", 8.0, 0.70, {"punch": .1, "fadeout": .35}),
    (26.91, 29.05, "wide2", 9.4, 0.70, {"endcard": 1}),
]
# watermark hidden where the big logo is already on screen
WATERMARK_OFF = [(0.0, 3.60), (14.23, 18.25), (26.91, 99)]   # + student close-ups


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"FAILED: {' '.join(cmd)}\n{r.stderr[-3000:]}")


def esc(s):
    return s.replace("'", r"\'").replace(":", r"\:")


def text_png(lines, path, font=None):
    """Metallic gold text with dark outline + warm glow, transparent PNG."""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    font = font or SERIF
    pad, gap = 60, 18
    fonts = [ImageFont.truetype(font, sz) for _, sz in lines]
    boxes = [f.getbbox(t) for (t, _), f in zip(lines, fonts)]
    w = max(b[2] - b[0] for b in boxes) + 2 * pad
    h = sum(b[3] - b[1] for b in boxes) + gap * (len(lines) - 1) + 2 * pad
    mask = Image.new("L", (w, h), 0)
    edge = Image.new("L", (w, h), 0)
    y = pad
    for (t, sz), f, b in zip(lines, fonts, boxes):
        x = (w - (b[2] - b[0])) // 2 - b[0]
        ImageDraw.Draw(mask).text((x, y - b[1]), t, font=f, fill=255)
        ImageDraw.Draw(edge).text((x, y - b[1]), t, font=f, fill=255,
                                  stroke_width=max(4, sz // 18), stroke_fill=255)
        y += b[3] - b[1] + gap
    grad = Image.new("RGBA", (w, h))
    gd = ImageDraw.Draw(grad)
    stops = [(0, (255, 246, 190)), (.45, (255, 200, 40)), (.55, (214, 140, 10)), (1, (255, 214, 90))]
    for yy in range(h):
        f = yy / (h - 1)
        for (a, ca), (b2, cb) in zip(stops, stops[1:]):
            if a <= f <= b2:
                k = (f - a) / (b2 - a)
                gd.line([(0, yy), (w, yy)], fill=tuple(int(ca[i] + (cb[i] - ca[i]) * k) for i in range(3)) + (255,))
                break
    glow = Image.new("RGBA", (w, h), (255, 170, 30, 0))
    glow.putalpha(edge.filter(ImageFilter.GaussianBlur(22)).point(lambda v: min(255, v * 2)))
    outline = Image.new("RGBA", (w, h), (40, 20, 0, 255)); outline.putalpha(edge)
    face = grad.copy(); face.putalpha(mask)
    out = Image.alpha_composite(Image.alpha_composite(glow, outline), face)
    out.save(path)
    return path


def base_chain(rot, speed, Z, crop_xy="", sat="1.25", bright="0.0", NF=0):
    return (f"{rot}scale=1080:1920:force_original_aspect_ratio=increase,"
            f"crop=1080:1920,setsar=1,setpts=(PTS-STARTPTS)/{speed},"
            f"framerate=fps={FPS},"
            f"scale=w='trunc(1080*{Z}/2)*2':h='trunc(1920*{Z}/2)*2':eval=frame,"
            f"crop=1080:1920{crop_xy},scale={W}:{H},"
            f"eq=eval=frame:contrast=1.12:saturation='{sat}':brightness='{bright}',"
            f"colorbalance=rs=.04:gs=.0:bs=-.05:rh=.03:bh=-.03,"
            f"vignette=PI/5,setpts=PTS-STARTPTS,fps={FPS},settb=1/{FPS},"
            f"trim=end_frame={NF},format=yuv420p")


def segment(i, start, end, clip, off, speed, fx):
    NF = round(end * FPS) - round(start * FPS)        # frame-exact, no drift
    D = NF / FPS
    fname, rot = CLIPS[clip]
    src_len = D * speed + 0.3
    inputs = ["-ss", str(off), "-t", f"{src_len:.3f}", "-i", f"{UP}/{fname}"]
    logo_in = ["-loop", "1", "-framerate", str(FPS), "-t", f"{D:.3f}", "-i", LOGO]

    if "hook" in fx:
        # black until the first beat, then flash + "WELCOME TO" over a dark blurred class
        T = fx["hook"]
        txt = text_png([("WELCOME TO", 96)], f"{WORK}/welcome.png")
        S = f"(660*(1+0.35*exp(-10*max(0,t-{T}))))"
        v = (f"[0:v]{rot}scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
             f"setsar=1,setpts=(PTS-STARTPTS)/{speed},fps={FPS},scale={W}:{H},"
             f"gblur=sigma=18,eq=brightness=-0.3:saturation=0.3,vignette=PI/3,"
             f"settb=1/{FPS},trim=end_frame={NF},format=yuv420p[bg];"
             f"[1:v]format=rgba,settb=1/{FPS},scale=w='trunc({S}/2)*2':h=-2:eval=frame[tx];"
             f"[bg][tx]overlay=x='(W-w)/2+6*sin(t*90)*exp(-9*max(0,t-{T}))':y='(H-h)/2':"
             f"format=auto:enable='gte(t,{T})',"
             f"eq=eval=frame:brightness='if(lt(t,{T}),-1,0.6*exp(-14*(t-{T})))',"
             f"trim=end_frame={NF},format=yuv420p[v]")
        inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{D:.3f}", "-i", txt]
    elif "slam" in fx:
        # brand text slams in from 3x, screen shake + flash, cinematic bars slide in
        txt = text_png([(BRAND[0], 130), (BRAND[1], 66)], f"{WORK}/brand.png")
        S = f"(700*(1+2.2*exp(-22*t))*(1+0.05*t))"
        bars = 150
        v = (f"[0:v]" + base_chain(rot, speed, f"(1.05+0.06*t/{D:.3f})", "", "0.9", "-0.12", NF) +
             f",drawbox=x=0:y=0:w=iw:h='{bars}*min(1,t/0.2)':color=black:t=fill"
             f",drawbox=x=0:y='ih-{bars}*min(1,t/0.2)':w=iw:h='{bars}':color=black:t=fill[bg];"
             f"[1:v]format=rgba,settb=1/{FPS},scale=w='trunc({S}/2)*2':h=-2:eval=frame[tx];"
             f"[bg][tx]overlay=x='(W-w)/2':y='(H-h)/2':format=auto,"
             f"scale=764:1358,crop={W}:{H}:x='22+20*sin(t*85)*exp(-7*max(0,t-0.1))'"
             f":y='39+16*cos(t*70)*exp(-7*max(0,t-0.1))',"
             f"eq=eval=frame:brightness='0.7*exp(-16*max(0,t-0.1))',"
             f"fade=t=out:st={D-0.2:.3f}:d=0.2,trim=end_frame={NF},format=yuv420p[v]")
        inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{D:.3f}", "-i", txt]
    elif "endcard" in fx:
        # blurred dark class background + glowing logo that settles in on the beat
        S = f"(800*(0.78+0.22*(1-exp(-7*t)))+80*exp(-10*t))"
        v = (f"[0:v]{rot}scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
             f"setsar=1,setpts=(PTS-STARTPTS)/{speed},fps={FPS},scale={W}:{H},"
             f"gblur=sigma=28,eq=brightness=-0.28:saturation=0.5,vignette=PI/3.5,"
             f"settb=1/{FPS},trim=end_frame={NF},format=yuv420p[bg];"
             f"[1:v]format=rgba,settb=1/{FPS},scale=w='trunc({S}/2)*2':h=-2:eval=frame[lg];"
             f"[bg][lg]overlay=x='(W-w)/2':y='(H-h)/2-40':format=auto,"
             f"eq=eval=frame:brightness='0.55*exp(-12*t)',"
             f"fade=t=out:st={D-0.7:.3f}:d=0.7,trim=end_frame={NF},format=yuv420p[v]")
        inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{D:.3f}", "-i", LOGO_GLOW]
    else:
        P = fx.get("punch", 0.0)
        # zoom: slow push-in over the shot + decaying punch at the cut (on beat)
        Z = f"(1+0.08*t/{D:.3f}+{P}*exp(-9*t))"
        sat, bright, crop_xy = "1.25", "0.0", ""
        if "flash" in fx:
            bright = f"{fx['flash']}*exp(-14*t)"
        if "shake" in fx:
            crop_xy = (":x='(in_w-out_w)/2+22*sin(t*75)*exp(-7*t)'"
                       ":y='(in_h-out_h)/2+16*cos(t*60)*exp(-7*t)'")
        T = fx.get("title")
        if T is not None:                   # B&W -> colour hit + flash on beat
            sat = f"if(lt(t,{T}),0,1.3)"
            bright = f"if(lt(t,{T}),0,0.35*exp(-12*(t-{T})))"
            Z = f"(1+0.06*t/{D:.3f}+if(lt(t,{T}),0,0.15*exp(-9*(t-{T}))))"
        v = f"[0:v]" + base_chain(rot, speed, Z, crop_xy, sat, bright, NF)
        if "glitch" in fx:    # red-B&W, RGB split, film grain, strobe
            v += (",hue=s=0,eq=contrast=1.6:brightness=-0.10:gamma=0.85,"
                  "colorchannelmixer=rr=1.15:gg=0.78:bb=0.78,"
                  "rgbashift=rh=-18:bh=18:rv=-4:bv=4,noise=alls=24:allf=t,"
                  "vignette=PI/3.2,format=yuv420p")

        if T is not None:
            # top dark gradient, logo pop with overshoot, gold serif brand text
            S = f"(330*(1+0.3*exp(-9*(t-{T}))))"
            a = f"if(lt(t,{T}+0.12),0,min(1,(t-{T}-0.12)/0.15))"
            slide = f"40*exp(-12*max(0,t-{T}-0.12))"
            inputs += ["-f", "lavfi", "-i",
                       f"color=black:s={W}x{H}:r={FPS}:d={D:.3f},format=rgba,"
                       f"geq=r=0:g=0:b=0:a='if(gt(Y,{H*0.5}),230*pow((Y-{H*0.5})/{H*0.5},0.9),0)'"]
            inputs += logo_in
            v += (f"[m];[1:v]settb=1/{FPS}[gr];[m][gr]overlay=format=auto:shortest=1:"
                  f"enable='gte(t,{T})'[m2];"
                  f"[2:v]format=rgba,settb=1/{FPS},scale=w='trunc({S}/2)*2':h=-2:eval=frame[lg];"
                  f"[m2][lg]overlay=x='(W-w)/2':y='820-h/2':format=auto:enable='gte(t,{T})'")
            # brand block sits in the lower part of the frame - never over faces
            for k, (line, size, y) in enumerate([(BRAND[0], 112, 1000), (BRAND[1], 58, 1128)]):
                v += (f",drawtext=fontfile={SERIF}:text='{esc(line)}':fontsize={size}:"
                      f"fontcolor={GOLD}:borderw=5:bordercolor=0x2a1600:"
                      f"shadowcolor=black@0.7:shadowx=5:shadowy=6:"
                      f"x=(w-text_w)/2:y='{y}+{slide}':alpha='{a}'")
            v += ",format=yuv420p"
        if "fadein" in fx:
            v += f",fade=t=in:st=0:d={fx['fadein']}"
        if "fadeout" in fx:
            v += f",fade=t=out:st={D - fx['fadeout']:.3f}:d={fx['fadeout']}"
        if "gradient" in fx:   # black gradient at the bottom
            inputs += ["-f", "lavfi", "-i",
                       f"color=black:s={W}x{H}:r={FPS}:d={D:.3f},format=rgba,"
                       f"geq=r=0:g=0:b=0:a='if(gt(Y,{H*0.62}),255*pow((Y-{H*0.62})/{H*0.38},1.3),0)'"]
            v += "[m];[m][1:v]overlay=format=auto:shortest=1,format=yuv420p"
        if "intro" in fx:      # diagonal slash-stripe reveal from black
            inputs += ["-f", "lavfi", "-i", f"color=black:s={W}x{H}:r={FPS}:d={D:.3f}"]
            v += ("[m];[1:v]settb=1/30,format=yuv420p[k];[k][m]xfade=transition=custom:"
                  "duration=0.5:offset=0:expr='if(lt(mod(X+Y*0.55,180)/180,1-P),B,A)',"
                  f"trim=end_frame={NF}")
        v += "[v]"

    out = f"{WORK}/seg{i:02d}.mp4"
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", v, "-map", "[v]",
         "-an", "-r", str(FPS), "-c:v", "libx264", "-preset", "fast", "-crf", "17",
         "-pix_fmt", "yuv420p", out])
    return out


WM_BOX = (0, 20, 470, 160)     # x0, y0, x1, y1 of the watermark area (+margin)


def face_hide_intervals(video, pad=8, min_gap=15):
    """Detect faces frame-by-frame; return (start, end) times where any face
    touches the watermark area, so the watermark never sits on a face."""
    import cv2, numpy as np
    det = [cv2.CascadeClassifier(f"{HERE}/assets/{n}") for n in
           ("haarcascade_frontalface_alt2.xml", "haarcascade_profileface.xml")]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", video, "-f", "rawvideo",
                          "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    x0, y0, x1, y1 = WM_BOX
    flags = []
    while True:
        buf = p.stdout.read(W * H)
        if len(buf) < W * H:
            break
        g = np.frombuffer(buf, np.uint8).reshape(H, W)
        g = cv2.equalizeHist(g[:H // 2])          # faces near the top half only
        hit = False
        for img, flip in ((g, False), (cv2.flip(g, 1), True)):
            for k, d in enumerate(det):
                if flip and k == 0:
                    continue
                for (fx, fy, fw, fh) in d.detectMultiScale(img, 1.1, 4, minSize=(36, 36)):
                    if flip:
                        fx = W - fx - fw
                    if fx < x1 and fx + fw > x0 and fy < y1 and fy + fh > y0:
                        hit = True
        flags.append(hit)
    p.wait()
    n = len(flags)
    hidden = [any(flags[max(0, i - pad):i + pad + 1]) for i in range(n)]
    for i in range(n):                            # fill short visible gaps
        if not hidden[i] and i > 0 and hidden[i - 1]:
            j = i
            while j < n and not hidden[j]:
                j += 1
            if j < n and j - i < min_gap:
                for k in range(i, j):
                    hidden[k] = True
    out, s = [], None
    for i, h in enumerate(hidden + [False]):
        if h and s is None:
            s = i
        elif not h and s is not None:
            out.append((s / FPS, i / FPS))
            s = None
    return out


def main():
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    segs = []
    for i, s in enumerate(PLAN):
        print(f"segment {i+1}/{len(PLAN)}  {s[2]}  {s[0]:.2f}-{s[1]:.2f}s", flush=True)
        segs.append(segment(i, *s))
    lst = f"{WORK}/list.txt"
    with open(lst, "w") as f:
        f.writelines(f"file '{p}'\n" for p in segs)
    total = PLAN[-1][1]
    raw = f"{WORK}/raw.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
         "-c", "copy", raw])
    hide = WATERMARK_OFF + face_hide_intervals(raw)
    print("watermark hidden at:", [(round(a, 2), round(b, 2)) for a, b in hide])
    off = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in hide)
    # watermark: small logo + brand name, top-left (like an IG tag)
    wm = (f"[2:v]format=rgba,scale=96:-2,colorchannelmixer=aa=0.95[wl];"
          f"[0:v][wl]overlay=x=26:y=44:enable='not({off})',"
          f"drawtext=fontfile={SERIF}:text='{BRAND[0]} {BRAND[1]}':fontsize=26:"
          f"fontcolor={GOLD}:borderw=2:bordercolor=black@0.8:x=132:y=78:"
          f"enable='not({off})',format=yuv420p[v]")
    out = os.path.abspath(f"{OUT_DIR}/beat_edit_reel.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-i", raw,
         "-i", SONG, "-i", LOGO, "-filter_complex", wm, "-map", "[v]", "-map", "1:a",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", str(FPS),
         "-af", f"afade=t=out:st={total-1.2:.2f}:d=1.2", "-c:a", "aac", "-b:a", "192k",
         "-t", f"{total:.3f}", "-movflags", "+faststart", out])
    print("DONE ->", out)


if __name__ == "__main__":
    main()
