# Before / After Editing Reel — Research + Template

## 1. Reference video ka analysis

| Cheez | Detail |
|---|---|
| Format | 9:16 vertical, 720×1280, 30 fps, 54 sec, H.264 + AAC |
| Type | **Editing showcase reel**: ek hi take ka *raw* (Before) aur *edited* (After) version ek saath chalte hain |
| Background | Gehra laal (crimson) radial gradient: beech mein halka, kinaron par dark vignette, aur halki dot texture |
| Before card | Chhota, left side (≈204×396 px, x=42 y=405), rounded corners, soft shadow. Isme raw camera footage hai (podcast setup: mic, kaala parda) |
| After card | Bada, right side (≈430×750 px, x=248 y=265), Before card ke upar thoda overlap karta hai, rounded corners, gehri shadow |
| Labels | "**Before**" / "**After**" bold white sans-serif (Poppins jaisa) + "*Version*" handwriting/script font mein, thoda neeche-right overlap karke, halka white glow |
| Floating icons | Upar beech mein editing software ka gol icon; neeche-left ek tilted purple "Ae" icon jismein neon glow. Dono dheere upar-neeche hilte rehte hain (bobbing) |
| Watermark | After card ke neeche creator ka username, white text + glow |
| Audio | Poore video mein lagataar voice-over + background music (koi silence nahi), ~-17 dB average |
| Sync | Dono cards ek hi timeline par chalte hain — Before mein raw talking-head, After mein wahi awaaz par B-roll |

### After card ke andar editing style (yahi asli "magic" hai)
- **Cut speed:** har 1.5–6 sec mein naya visual (cuts ≈ 1.6s, 6s, 7.5s, 13s, 14.6s, 17.7s, 19.3s, 26s, 32s, 35.6s, 38s, 41s, 42.7s, 47s, 51s)
- **Talking head + B-roll mix:** host ka zoomed-in shot beech-beech mein, baaki time story ke visuals
- **AI-generated / cinematic stills** jo topic ko dikhate hain (map, train, log, bheed, news reporters), un par slow zoom / parallax
- **Text pop-ups:** yellow highlight boxes (jaise "B1", "B6 A1"), red lower-third subtitles, naam ke title cards (person ka naam)
- **Animated icons/emoji** jaise yellow phone icon, alert icon
- **Transitions:** glitch / light-leak / motion-blur whip, color flash
- **Intro hook:** pehle 1.5 sec mein map + headline reveal (scale-in) — scroll rokne ke liye
- **Ending:** wapas host ke face par CTA/conclusion

## 2. Apna video kaise banayein (step-by-step)

1. **Raw recording (Before):** ek take record karo — achhi lighting, mic, plain dark background.
2. **Edit karo (After):** wahi recording ko apne editor (Premiere/After Effects/DaVinci/CapCut) mein edit karo:
   B-roll, AI images, text pop-ups, zoom, SFX, music. **Length same rakho** aur timeline shift mat karo, taaki dono sync rahein.
3. Dono ko alag export karo: `before.mp4` aur `after.mp4`.
4. Ye template chalao — layout, background, labels, icons, watermark sab apne aap ban jayega:

```bash
python3 make_video.py --before before.mp4 --after after.mp4 \
    --handle apna_username --out final_reel.mp4
```

### Options
| Flag | Kaam |
|---|---|
| `--handle` | neeche dikhne wala username |
| `--top-logo logo.png` | upar wala floating icon (apna PNG) |
| `--side-logo logo.png` | neeche-left wala icon (apna PNG) |
| `--side-text Ae` | default side icon par text (jaise `Pr`, `CC`) |
| `--bg "#b0000f"` | background colour badlo |
| `--audio before` | Before clip ki awaaz use karo (default: After) |
| `--script-font Font.ttf` | "Version" ke liye handwriting font (best: *Great Vibes* / *Dancing Script*) |
| `--bold-font Font.ttf` | bold font (best: *Poppins Bold*) |
| `--duration 30` | video ko N second tak kaato |

**Requirements:** Python 3 + Pillow (`pip install pillow`) + ffmpeg.

> Tip: Exact look ke liye Google Fonts se **Poppins-Bold** aur **GreatVibes-Regular** download karke flags se do.

## 3. Content tips (viral banane ke liye)
- Pehle 2 sec mein strong visual hook (bada text + dramatic image)
- Har 2–3 sec mein kuch naya (cut, zoom, text, SFX)
- Subtitle/keywords highlight karo
- Caption: "Before vs After 🔥 Comment 'EDIT' for …" type CTA
