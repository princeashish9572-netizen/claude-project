#!/bin/bash
# Version 2: all 18 clips, gate-entry story, cuts on song beats (89 BPM).
C=/tmp/claude-0/s/914953903736/scratchpad/clips
mkdir -p /tmp/claude-0/s/914953903736/scratchpad/edit/v2 && cd /tmp/claude-0/s/914953903736/scratchpad/edit/v2
SONG="/root/.claude/uploads/0903df07-9c20-5f54-86b2-44552cba9910/83a98d05-Video-61827.mp4"

GRADE="eq=saturation=0.72:contrast=1.08:gamma=0.95,curves=all='0/0.05 0.5/0.47 1/0.90',colortemperature=temperature=6000"
BW="hue=s=0,eq=contrast=1.3:brightness=-0.02,curves=all='0/0.06 1/0.92'"
SLOW="minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:vsbmc=1,setpts=2.0*PTS,fps=30"
RT="fps=30"
V="scale=1080:1920:flags=lanczos"
ROT="transpose=1,$V"
WIN="avgblur=sizeX=70:sizeY=1:enable='lt(t,0.12)'"
wout() { echo "avgblur=sizeX=70:sizeY=1:enable='gte(t,$1-0.12)'"; }
fin() { echo "fade=t=in:st=0:d=0.14:color=$1"; }
fout() { echo "fade=t=out:st=$(printf "%.2f" $(echo "$1-0.12"|bc)):d=0.12:color=$2"; }
LEAK=0xFFB040

# seg name clip in srcdur outdur pre fx speed
seg() {
  ffmpeg -v error -y -ss $3 -t $4 -i $C/$2.mp4 \
    -vf "$6,setsar=1,$8,$7,trim=duration=$5,setpts=PTS-STARTPTS,format=yuv420p" \
    -an -r 30 -c:v libx264 -crf 16 -preset fast $1.mp4 || echo "FAIL $1"
}

# --- Intro & gate entry ---
seg a01 c1  1.60 1.00 1.86 "$V" "$GRADE,$WIN,$(fout 1.86 white)" "$SLOW" &
seg a02 c16 5.80 1.40 1.34 "crop=iw/1.6:ih/1.6:(iw-ow)/2:ih*0.10,$V" "$GRADE,$(fin white),$(fout 1.34 white)" "$RT" &
seg a03 c16 8.00 1.40 1.33 "$V" "$GRADE,$(fin white),hue=s='max(0\,1-max(0\,t-1.0)/0.33)'" "$RT" &
seg a04a c10 3.00 0.12 0.12 "$V" "$BW,eq=contrast=1.8:brightness=0.15" "$RT" &
wait
seg a04b c15 5.00 0.12 0.11 "$V" "$BW,negate,eq=contrast=0.6:brightness=0.25" "$RT" &
seg a04c c13 2.00 0.13 0.12 "$V" "$BW,eq=contrast=1.8:brightness=0.1" "$RT" &
seg a05 c16 10.20 0.85 1.64 "$V" "$BW,hue=s='max(0\,(t-1.3)/0.34)'" "$SLOW" &
seg a06 c16 12.40 0.70 1.35 "$V" "$GRADE,scale=1188:2112,crop=1080:1920,$(fout 1.35 $LEAK)" "$SLOW" &
wait
seg a07 c16 20.50 0.70 1.33 "$V" "$GRADE,$(fin $LEAK),$(wout 1.33)" "$SLOW" &
# --- Sir in class ---
seg a08 c8  2.00 0.70 1.33 "$V" "$GRADE,$WIN,$(wout 1.33)" "$SLOW" &
seg a09 c17 3.00 0.70 1.33 "$V" "$GRADE,$WIN,$(fout 1.33 white)" "$SLOW" &
# --- Fast montage, one clip per beat ---
seg b01 c13 0.50 0.36 0.67 "$V" "$GRADE,$(fin white)" "$SLOW" &
wait
seg b02 c18 12.00 0.36 0.70 "$ROT" "$GRADE" "$SLOW" &
seg b03 c12 4.50 0.36 0.65 "$V" "$GRADE,$(wout 0.65)" "$SLOW" &
seg b04 c3  2.80 0.36 0.65 "$V" "$GRADE,$WIN" "$SLOW" &
seg b05 c9  6.00 0.36 0.69 "$V" "$GRADE,$(fout 0.69 white)" "$SLOW" &
wait
seg b06 c2  2.00 0.36 0.65 "$V" "$GRADE,$(fin white)" "$SLOW" &
seg b07 c5  5.50 0.36 0.65 "$V" "$GRADE,$(wout 0.65)" "$SLOW" &
seg b08 c7  4.00 0.36 0.68 "$V" "$GRADE,$WIN" "$SLOW" &
seg b09 c4  4.00 0.36 0.67 "$ROT" "$GRADE,$(fout 0.67 white)" "$SLOW" &
wait
seg b10 c14 2.00 0.36 0.67 "$V" "eq=saturation=1.05:contrast=1.12:gamma=0.92,colortemperature=temperature=3300,curves=all='0/0.04 1/0.92',$(fin white)" "$SLOW" &
seg b11 c6  5.00 0.36 0.65 "$ROT" "$GRADE,$(fout 0.65 white)" "$SLOW" &
# --- Ending ---
seg z01 c11 6.20 0.95 1.86 "$ROT" "rotate=-13*PI/180:ow=iw:oh=ih,scale=1566:2784,crop=1080:1920:x=(iw-1080)/2:y=(ih-1920)*0.4,colorhold=color=0x7a1f2b:similarity=0.35:blend=0.3,eq=saturation=1.15:contrast=1.1:gamma=1.12,curves=all='0/0.05 1/0.92',$(fin white),fade=t=out:st=1.2:d=0.66" "$SLOW" &
wait

ls a*.mp4 b*.mp4 z*.mp4 | sed "s/^/file '/;s/$/'/" > list.txt
ffmpeg -v error -y -f concat -safe 0 -i list.txt -c copy video.mp4
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video.mp4)
ffmpeg -v error -y -i video.mp4 -i "$SONG" -map 0:v -map 1:a -c:v copy \
  -af "afade=t=out:st=$(echo "$D-1.0"|bc):d=1.0" -c:a aac -b:a 192k -t $D final_v2.mp4
echo done $D
