#!/bin/bash
# Build reel matching reference edit structure.
set -e
C=/tmp/claude-0/s/914953903736/scratchpad/clips
cd /tmp/claude-0/s/914953903736/scratchpad/edit
SONG="/root/.claude/uploads/0903df07-9c20-5f54-86b2-44552cba9910/83a98d05-Video-61827.mp4"

GRADE="eq=saturation=0.72:contrast=1.08:gamma=0.95,curves=all='0/0.05 0.5/0.47 1/0.90',colortemperature=temperature=6000"
BW="hue=s=0,eq=contrast=1.3:brightness=-0.02,curves=all='0/0.06 1/0.92'"
SLOW="minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:vsbmc=1,setpts=2.0*PTS,fps=30"

# seg name clip in srcdur outdur rotate extra_filters
seg() {
  local name=$1 clip=$2 in=$3 sd=$4 od=$5 rot=$6 fx=$7 slow=${8:-$SLOW}
  local r=""; [ "$rot" = 1 ] && r="transpose=1,"
  ffmpeg -v error -y -ss $in -t $sd -i $C/$clip.mp4 \
    -vf "${r}scale=1080:1920:flags=lanczos,setsar=1,${slow},${fx},trim=duration=$od,setpts=PTS-STARTPTS,format=yuv420p" \
    -an -r 30 -c:v libx264 -crf 16 -preset fast $name.mp4
}

WHIPOUT() { echo "avgblur=sizeX=70:sizeY=1:enable='gte(t,$1-0.12)'"; }
WHIPIN="avgblur=sizeX=70:sizeY=1:enable='lt(t,0.12)'"

# Durations follow the song's beats (89 BPM): cuts at 1.86 2.86 3.20 4.53 5.87 7.20 8.54 9.87 11.19 12.54 13.89 17.21
seg s01 c1  1.60 1.00 1.86 0 "$GRADE,avgblur=sizeX=50:sizeY=1:enable='lt(t,0.15)'" &
seg s02 c8  2.00 0.55 1.00 0 "eq=saturation=0.72:contrast=1.08,curves=all='0/0.05 1/0.90',hue=s='max(0\,1-max(0\,t-0.6)/0.4)',gblur=sigma='1':enable='gte(t,0.75)'" &
seg s03a c13 2.00 0.12 0.11 0 "$BW,eq=contrast=1.8:brightness=0.15" "fps=30" &
seg s03b c3  3.00 0.12 0.11 0 "$BW,negate,eq=contrast=0.6:brightness=0.25" "fps=30" &
wait
seg s03c c9  6.50 0.13 0.12 0 "$BW,eq=contrast=1.8:brightness=0.1" "fps=30" &
seg s04 c10 3.00 0.70 1.33 0 "$BW,fade=t=out:st=1.21:d=0.12:color=white" &
seg s05 c13 0.50 0.70 1.34 0 "$GRADE,hue=s='min(1\,t/0.25)',fade=t=in:st=0:d=0.1:color=white,fade=t=out:st=1.18:d=0.16:color=0xFFB040" &
seg s06 c6  5.00 0.70 1.33 1 "$GRADE,fade=t=in:st=0:d=0.14:color=0xFFB040,$(WHIPOUT 1.33)" &
wait
seg s07 c3  2.80 0.70 1.34 0 "$GRADE,scale=w='2*trunc(540*(1+0.08*t/1.34))':h='2*trunc(960*(1+0.08*t/1.34))':eval=frame,crop=1080:1920,$WHIPIN,$(WHIPOUT 1.34)" &
seg s08 c9  6.00 0.70 1.33 0 "$GRADE,$WHIPIN,fade=t=out:st=1.23:d=0.1:color=white" &
seg s09 c2  2.00 0.70 1.32 0 "$GRADE,fade=t=in:st=0:d=0.15:color=white" &
seg s10 c14 2.00 0.70 1.35 0 "eq=saturation=1.05:contrast=1.12:gamma=0.92,colortemperature=temperature=3300,curves=all='0/0.04 1/0.92',fade=t=out:st=1.25:d=0.1:color=white" &
wait
seg s11 c4  4.00 0.70 1.35 1 "$GRADE,fade=t=in:st=0:d=0.15:color=white" &
seg s12 c11 6.20 1.90 3.80 1 "rotate=-13*PI/180:ow=iw:oh=ih,scale=1566:2784,crop=1080:1920:x=(iw-1080)/2:y=(ih-1920)*0.4,colorhold=color=0x7a1f2b:similarity=0.35:blend=0.3,eq=saturation=1.15:contrast=1.1:gamma=1.12,curves=all='0/0.05 1/0.92',fade=t=out:st=3.32:d=0.48" &
wait

ls s*.mp4 | sort | sed "s/^/file '/;s/$/'/" > list.txt
ffmpeg -v error -y -f concat -safe 0 -i list.txt -c copy video.mp4
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video.mp4)
ffmpeg -v error -y -i video.mp4 -i "$SONG" -map 0:v -map 1:a -c:v copy \
  -af "afade=t=out:st=$(echo "$D-0.8"|bc):d=0.8" -c:a aac -b:a 192k -t $D final.mp4
echo done $D
