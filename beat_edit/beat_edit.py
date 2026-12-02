#!/usr/bin/env python3
"""Beat-synced reel editor (9:16, 30fps).

Style: slow-mo walks/shots, continuous Ken-Burns zoom, punch-zoom + flash on
beats, diagonal slash intro, dip-to-black, B&W->color title hit, fast beat
cuts in the drop, bottom gradient section, fade-out ending.

Usage:  python3 beat_edit.py  (edit CLIPS / SONG / TITLE / PLAN below)
"""
import os, subprocess, sys

UP = "/root/.claude/uploads/7b27aa55-9912-5363-9555-b5e714fb97e4"
SONG = f"{UP}/901124c0-Video-88845.mp4"           # audio source (reference song)
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output")
WORK = os.environ.get("WORK", "/tmp/beat_edit_work")
TITLE = ("MATHS", "MASTER")                          # two lines of title text
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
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

# Cut points sit on the song's beats (89 BPM, detected with librosa).
# (start, end, clip, source_offset, speed, effects)
PLAN = [
    (0.00, 2.30, "wide1", 1.0, 0.70, {"intro": 1}),
    (2.30, 3.60, "write", 1.0, 0.80, {"punch": .18, "fadeout": .25}),
    (3.60, 6.25, "back",  1.0, 0.60, {"fadein": .2}),
    (6.25, 8.92, "talk",  1.0, 0.80, {"punch": .15}),
    (8.92, 11.59, "board", 0.5, 0.60, {"punch": .15}),
    (11.59, 14.23, "studs", 0.5, 0.60, {"punch": .15}),
    (14.23, 15.58, "faces", 1.0, 0.70, {"punch": .18}),
    (15.58, 16.90, "girls", 0.5, 0.80, {"punch": .18}),
    (16.90, 18.25, "talk",  6.0, 0.70, {"title": .55}),
    (18.25, 18.90, "land",  4.5, 1.00, {"punch": .22, "flash": .3}),
    (18.90, 19.57, "class2", 1.0, 1.00, {"punch": .22, "flash": .3}),
    (19.57, 20.25, "boys",  3.0, 1.00, {"punch": .22, "flash": .3}),
    (20.25, 20.90, "write", 3.5, 1.00, {"punch": .22, "flash": .3}),
    (20.90, 21.57, "side",  3.0, 1.00, {"punch": .22, "flash": .3}),
    (21.57, 24.92, "rear",  1.0, 0.60, {"punch": .12, "gradient": 1}),
    (24.92, 29.05, "wide2", 8.0, 0.70, {"fadeout": 1.6}),
]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"FAILED: {' '.join(cmd)}\n{r.stderr[-3000:]}")


def esc(s):
    return s.replace("'", r"\'").replace(":", r"\:")


def segment(i, start, end, clip, off, speed, fx):
    NF = round(end * FPS) - round(start * FPS)        # frame-exact, no drift
    D = NF / FPS
    fname, rot = CLIPS[clip]
    src_len = D * speed + 0.3
    P = fx.get("punch", 0.0)
    # zoom: slow push-in over the shot + decaying punch at the cut (on beat)
    Z = f"(1+0.08*t/{D:.3f}+{P}*exp(-9*t))"
    sat = "1.25"
    bright = "0.0"
    if "flash" in fx:
        bright = f"{fx['flash']}*exp(-14*t)"
    if "title" in fx:                       # B&W -> colour hit + flash on beat
        T = fx["title"]
        sat = f"if(lt(t,{T}),0,1.3)"
        bright = f"if(lt(t,{T}),0,0.35*exp(-12*(t-{T})))"
        Z = f"(1+0.06*t/{D:.3f}+if(lt(t,{T}),0,0.15*exp(-9*(t-{T}))))"

    v = (f"[0:v]{rot}scale=1080:1920:force_original_aspect_ratio=increase,"
         f"crop=1080:1920,setsar=1,setpts=(PTS-STARTPTS)/{speed},"
         f"framerate=fps={FPS},"
         f"scale=w='trunc(1080*{Z}/2)*2':h='trunc(1920*{Z}/2)*2':eval=frame,"
         f"crop=1080:1920,scale={W}:{H},"
         f"eq=eval=frame:contrast=1.12:saturation='{sat}':brightness='{bright}',"
         f"colorbalance=rs=.04:gs=.0:bs=-.05:rh=.03:bh=-.03,"
         f"vignette=PI/5,setpts=PTS-STARTPTS,fps={FPS},settb=1/{FPS},trim=end_frame={NF},format=yuv420p")

    if "title" in fx:
        T = fx["title"]
        a = f"if(lt(t,{T}),0,min(1,(t-{T})/0.12))"
        for k, line in enumerate(TITLE):
            v += (f",drawtext=fontfile={FONT}:text='{esc(line)}':fontsize=120:"
                  f"fontcolor=0xFFD21F:borderw=7:bordercolor=black:"
                  f"shadowcolor=black@0.6:shadowx=6:shadowy=6:"
                  f"x=(w-text_w)/2:y=150+{k}*135:alpha='{a}'")
    if "fadein" in fx:
        v += f",fade=t=in:st=0:d={fx['fadein']}"
    if "fadeout" in fx:
        v += f",fade=t=out:st={D - fx['fadeout']:.3f}:d={fx['fadeout']}"

    inputs = ["-ss", str(off), "-t", f"{src_len:.3f}", "-i", f"{UP}/{fname}"]
    if "gradient" in fx:   # black gradient at the bottom
        inputs += ["-f", "lavfi", "-i",
                   f"color=black:s={W}x{H}:r={FPS}:d={D:.3f},format=rgba,"
                   f"geq=r=0:g=0:b=0:a='if(gt(Y,{H*0.62}),255*pow((Y-{H*0.62})/{H*0.38},1.3),0)'"]
        v += "[m];[m][1:v]overlay=format=auto:shortest=1,format=yuv420p"
    if "intro" in fx:      # diagonal slash-stripe reveal from black
        inputs += ["-f", "lavfi", "-i", f"color=black:s={W}x{H}:r={FPS}:d={D:.3f}"]
        v += ("[m];[1:v]settb=1/30,format=yuv420p[k];[k][m]xfade=transition=custom:duration=0.5:offset=0:"
              "expr='if(lt(mod(X+Y*0.55,180)/180,1-P),B,A)',trim=end_frame=" + f"{NF}")
    v += "[v]"
    out = f"{WORK}/seg{i:02d}.mp4"
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", v, "-map", "[v]",
         "-an", "-r", str(FPS), "-c:v", "libx264", "-preset", "fast", "-crf", "17",
         "-pix_fmt", "yuv420p", out])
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
    out = os.path.abspath(f"{OUT_DIR}/beat_edit_reel.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
         "-i", SONG, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-af", f"afade=t=out:st={total-1.6:.2f}:d=1.6", "-c:a", "aac", "-b:a", "192k",
         "-t", f"{total:.3f}", "-movflags", "+faststart", out])
    print("DONE ->", out)


if __name__ == "__main__":
    main()
