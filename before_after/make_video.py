#!/usr/bin/env python3
"""
Before / After editing showcase reel (9:16, 720x1280).

Layout (same style as the reference reel):
  - Deep red gradient background with vignette
  - Small "Before Version" card on the left  (raw footage)
  - Big   "After Version"  card on the right (edited footage), overlapping it
  - Floating app badge on top + floating badge bottom-left (gentle bobbing)
  - Glowing watermark / username under the After card

Both clips play at the same time, so they should be the same take
(same length / same audio). Audio is taken from the AFTER clip by default.

Usage:
  python3 make_video.py --before raw.mp4 --after edited.mp4 \
      --handle your_username --out reel.mp4

Optional:
  --top-logo  logo.png     your own PNG for the top floating badge
  --side-logo logo.png     your own PNG for the bottom-left badge
  --side-text Ae           text drawn on the default bottom-left badge
  --bg "#b0000f"           main background colour
  --audio before|after     which clip's audio to use
  --script-font path.ttf   handwriting font for the word "Version"
  --bold-font path.ttf     bold font for "Before"/"After"/handle
"""
import argparse
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 720, 1280

# Card geometry (measured from the reference reel)
BEFORE = dict(x=42, y=405, w=204, h=396, r=20)
AFTER = dict(x=248, y=265, w=430, h=750, r=24)

FONT_DIRS = ["/usr/share/fonts/truetype", "/usr/share/fonts", "C:/Windows/Fonts",
             "/Library/Fonts", "/System/Library/Fonts"]


def find_font(names):
    for name in names:
        if os.path.isfile(name):
            return name
        for d in FONT_DIRS:
            for root, _, files in os.walk(d):
                if name in files:
                    return os.path.join(root, name)
    return None


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rounded_mask(w, h, r):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], r, fill=255)
    return m


def make_background(color, path):
    base = hex_rgb(color)
    img = Image.new("RGB", (W, H))
    px = img.load()
    cx, cy = W * 0.55, H * 0.42
    maxd = (W ** 2 + H ** 2) ** 0.5 * 0.62
    for y in range(H):
        for x in range(W):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 / maxd
            k = max(0.0, 1.0 - d) ** 0.9  # bright centre -> dark edges
            f = 0.35 + 0.75 * k
            px[x, y] = tuple(min(255, int(c * f)) for c in base)
    # subtle dot texture like the reference
    tex = Image.new("L", (W, H), 0)
    td = ImageDraw.Draw(tex)
    for y in range(0, H, 6):
        for x in range((y // 6) % 2 * 3, W, 6):
            td.point((x, y), 22)
    dark = Image.new("RGB", (W, H), (0, 0, 0))
    img = Image.composite(dark, img, tex)
    img.save(path)


def card_shadow(card, path):
    """Soft drop shadow for a card, full-frame RGBA."""
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle(
        [card["x"] - 4, card["y"] + 10, card["x"] + card["w"] + 4,
         card["y"] + card["h"] + 22], card["r"], fill=200)
    m = m.filter(ImageFilter.GaussianBlur(22))
    sh.putalpha(m)
    return sh


def glow_text(layer, xy, text, font, fill=(255, 255, 255), glow=(255, 255, 255),
              radius=6, glow_alpha=140, anchor="la"):
    g = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).text(xy, text, font=font, fill=glow + (glow_alpha,), anchor=anchor)
    g = g.filter(ImageFilter.GaussianBlur(radius))
    layer.alpha_composite(g)
    ImageDraw.Draw(layer).text(xy, text, font=font, fill=fill, anchor=anchor)


def label(layer, x, y, word, bold, script):
    """'After' (bold) with 'Version' (script, overlapping, lower-right)."""
    glow_text(layer, (x, y), word, bold, radius=5, glow_alpha=110)
    bw = bold.getbbox(word)[2]
    glow_text(layer, (x + bw * 0.42, y + bold.size * 0.55), "Version", script,
              radius=4, glow_alpha=90)


def make_overlay(args, path):
    bold_p = args.bold_font or find_font(
        ["Poppins-Bold.ttf", "Montserrat-Bold.ttf", "LiberationSans-Bold.ttf",
         "DejaVuSans-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf"])
    script_p = args.script_font or find_font(
        ["GreatVibes-Regular.ttf", "DancingScript-Regular.ttf",
         "LiberationSerif-Italic.ttf", "DejaVuSerif-Italic.ttf", "timesi.ttf"])
    big = ImageFont.truetype(bold_p, 34)
    small = ImageFont.truetype(bold_p, 25)
    script_big = ImageFont.truetype(script_p, 28)
    script_small = ImageFont.truetype(script_p, 22)
    handle_f = ImageFont.truetype(bold_p, 22)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    label(ov, 412, AFTER["y"] - 52, "After", big, script_big)
    label(ov, 102, BEFORE["y"] - 40, "Before", small, script_small)
    glow_text(ov, (AFTER["x"] + AFTER["w"] / 2 + 6, AFTER["y"] + AFTER["h"] + 40),
              args.handle, handle_f, radius=7, glow_alpha=170, anchor="mm")
    ov.save(path)


def default_top_logo(path):
    s = 90
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    sh = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([10, 14, s - 10, s - 6], fill=(0, 0, 0, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    d = ImageDraw.Draw(im)
    d.ellipse([12, 10, s - 12, s - 14], fill=(30, 30, 38, 255), outline=(210, 210, 220, 255), width=3)
    c = s // 2
    for (dx, dy, col) in [(0, -11, (240, 80, 70)), (-10, 7, (70, 140, 240)), (10, 7, (120, 210, 90))]:
        d.ellipse([c + dx - 9, c - 2 + dy - 9, c + dx + 9, c - 2 + dy + 9], fill=col + (255,))
    im.save(path)


def default_side_logo(path, text, bold_p):
    s = 130
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    glow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle([18, 18, s - 18, s - 18], 22, fill=(150, 130, 255, 200))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([22, 22, s - 22, s - 22], 20, fill=(70, 50, 200, 255), outline=(190, 180, 255, 255), width=3)
    f = ImageFont.truetype(bold_p, 40)
    d.text((s / 2, s / 2), text, font=f, fill=(235, 230, 255), anchor="mm")
    im = im.rotate(-12, resample=Image.BICUBIC)
    im.save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--before", required=True)
    ap.add_argument("--after", required=True)
    ap.add_argument("--out", default="before_after_reel.mp4")
    ap.add_argument("--handle", default="your_username")
    ap.add_argument("--top-logo")
    ap.add_argument("--side-logo")
    ap.add_argument("--side-text", default="Ae")
    ap.add_argument("--bg", default="#b0000f")
    ap.add_argument("--audio", choices=["before", "after"], default="after")
    ap.add_argument("--script-font")
    ap.add_argument("--bold-font")
    ap.add_argument("--duration", type=float, help="trim output to N seconds")
    args = ap.parse_args()

    tmp = tempfile.mkdtemp(prefix="ba_")
    bg = os.path.join(tmp, "bg.png")
    ov = os.path.join(tmp, "overlay.png")
    shadows = os.path.join(tmp, "shadows.png")
    m_before = os.path.join(tmp, "mask_before.png")
    m_after = os.path.join(tmp, "mask_after.png")

    make_background(args.bg, bg)
    make_overlay(args, ov)
    sh = card_shadow(BEFORE, None)
    sh.alpha_composite(card_shadow(AFTER, None))
    sh.save(shadows)
    rounded_mask(BEFORE["w"], BEFORE["h"], BEFORE["r"]).save(m_before)
    rounded_mask(AFTER["w"], AFTER["h"], AFTER["r"]).save(m_after)

    top_logo = args.top_logo
    if not top_logo:
        top_logo = os.path.join(tmp, "top.png")
        default_top_logo(top_logo)
    side_logo = args.side_logo
    if not side_logo:
        side_logo = os.path.join(tmp, "side.png")
        bold_p = args.bold_font or find_font(["LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf"])
        default_side_logo(side_logo, args.side_text, bold_p)

    def card_chain(idx, mask_idx, c, name):
        # fill the card (cover), then cut rounded corners with alpha mask
        return (f"[{idx}:v]scale={c['w']}:{c['h']}:force_original_aspect_ratio=increase,"
                f"crop={c['w']}:{c['h']},setsar=1,format=rgba[{name}raw];"
                f"[{mask_idx}:v]format=gray,loop=-1:1:0[{name}m];"
                f"[{name}raw][{name}m]alphamerge[{name}]")

    fc = ";".join([
        "[2:v]loop=-1:1:0,format=rgba[bg]",
        "[3:v]loop=-1:1:0,format=rgba[sh]",
        card_chain(0, 4, BEFORE, "b"),
        card_chain(1, 5, AFTER, "a"),
        "[6:v]loop=-1:1:0,format=rgba[ov]",
        "[7:v]loop=-1:1:0,scale=72:-1,format=rgba[tl]",
        "[8:v]loop=-1:1:0,scale=120:-1,format=rgba[sl]",
        "[bg][sh]overlay=0:0:shortest=0[s1]",
        f"[s1][b]overlay={BEFORE['x']}:{BEFORE['y']}:shortest=1[s2]",
        f"[s2][a]overlay={AFTER['x']}:{AFTER['y']}:shortest=1[s3]",
        "[s3][ov]overlay=0:0[s4]",
        # floating / bobbing badges
        "[s4][tl]overlay=x=434:y='86+6*sin(2*PI*t/2.4)'[s5]",
        "[s5][sl]overlay=x=38:y='958+7*sin(2*PI*t/2.8+1.3)',format=yuv420p[v]",
    ])

    audio_idx = 1 if args.audio == "after" else 0
    cmd = ["ffmpeg", "-y",
           "-i", args.before, "-i", args.after,
           "-i", bg, "-i", shadows, "-i", m_before, "-i", m_after,
           "-i", ov, "-i", top_logo, "-i", side_logo,
           "-filter_complex", fc,
           "-map", "[v]", "-map", f"{audio_idx}:a?",
           "-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest"]
    if args.duration:
        cmd += ["-t", str(args.duration)]
    cmd.append(args.out)
    print("Rendering ->", args.out)
    r = subprocess.run(cmd)
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
