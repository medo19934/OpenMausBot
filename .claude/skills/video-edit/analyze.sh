#!/usr/bin/env bash
# Usage: analyze.sh <video> [out-dir]  -> probe, cut times, loudness, silences, contact sheet, waveform.
set -euo pipefail
in="$1"; out="${2:-analysis}"; mkdir -p "$out"
ffprobe -v error -show_entries format=duration:stream=codec_type,width,height,r_frame_rate,sample_rate -of compact "$in" | tee "$out/probe.txt"
echo "cuts (s):"
ffmpeg -nostats -i "$in" -vf "select='gt(scene,0.25)',showinfo" -an -f null - 2>&1 | grep -o 'pts_time:[0-9.]*' | cut -d: -f2 | tee "$out/cuts.txt"
ffmpeg -nostats -i "$in" -af ebur128 -f null - 2>&1 | grep -A1 'Integrated loudness' | tail -1 | tee "$out/loudness.txt"
ffmpeg -nostats -i "$in" -af silencedetect=n=-35dB:d=0.3 -f null - 2>&1 | grep -o 'silence_[a-z]*: [0-9.]*' > "$out/silences.txt" || true
ffmpeg -v error -y -i "$in" -vf "fps=2,scale=240:-1,tile=6x6" -frames:v 1 "$out/sheet.png"
ffmpeg -v error -y -i "$in" -filter_complex "showwavespic=s=1600x240" -frames:v 1 "$out/wave.png"
echo "wrote $out/sheet.png and $out/wave.png"
