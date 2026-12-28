#!/bin/bash
# 사용법: enc.sh <시작프레임...>  600프레임씩 1080p(h)·720p(m) 인코딩. 프레임 수 제한은 출력마다 따로 넣어야 함
cd "$(dirname "$0")/.."; mkdir -p seg; TOT=$(ls comp | grep -c '^out_'); C="-c:v libx264 -preset medium -profile:v high -g 60 -threads 2 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv"
X="in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos,format=yuv420p"
for a in "$@"; do n=$((TOT-a<600?TOT-a:600)); s=$(printf %05d $a)
 ffmpeg -nostdin -v error -y -framerate 30 -start_number $a -i comp/out_%05d.jpg -filter_complex "[0]split[p][q];[p]scale=$X[x];[q]scale=1280:720:$X[y]" \
  -map "[x]" -frames:v $n $C -crf 28 -maxrate 9M -bufsize 18M seg/h_$s.mp4 -map "[y]" -frames:v $n $C -crf 28 -maxrate 3M -bufsize 6M seg/m_$s.mp4 && echo "seg $a ok"; done; echo ENC DONE
