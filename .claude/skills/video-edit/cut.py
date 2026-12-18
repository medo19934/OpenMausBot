#!/usr/bin/env python3
"""Tighten a talking video: cut the pauses between words, drop fillers, broken-off words ("خصـ--") and bad takes,
and retime the transcript.

Usage: python3 cut.py <video> <words.json> <out.mp4> [--gap 0.30] [--pad 0.08]
                      [--drop "um,uh,امم"] [--remove "3.2-5.9,12.0-13.4"]
Writes out.mp4, and out.words.json and out.words.js (the transcript on the new timeline), and prints the kept ranges.
"""
import json
import subprocess
import sys
from pathlib import Path


def parse(argv):
    if len(argv) < 3:
        sys.exit(__doc__)
    opt = {argv[i][2:]: argv[i + 1] for i in range(3, len(argv) - 1, 2)}
    return argv[0], argv[1], argv[2], opt


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout
    return float(out)


def keep_ranges(words, total, gap, pad, drop, remove):
    def removed(w):
        return any(a <= w["start"] and w["end"] <= b for a, b in remove)

    norm = lambda s: s.strip(".,!?؟،:;\"'").lower()
    broken = lambda w: w["text"].rstrip(".,،؟?!").endswith(("-", "—"))
    kept = [w for w in words if norm(w["text"]) not in drop and not broken(w) and not removed(w)]
    ranges = []
    for w in kept:
        a, b = max(0.0, w["start"] - pad), min(total, w["end"] + pad)
        if ranges and a - ranges[-1][1] <= gap:
            ranges[-1][1] = max(ranges[-1][1], b)
        else:
            ranges.append([a, b])
    return kept, ranges


def retime(kept, ranges):
    out, offset, r = [], 0.0, 0
    starts = []
    for a, b in ranges:
        starts.append(offset)
        offset += b - a
    for w in kept:
        while not (ranges[r][0] <= w["start"] <= ranges[r][1]):
            r += 1
        shift = starts[r] - ranges[r][0]
        out.append({**w, "start": round(w["start"] + shift, 3), "end": round(min(w["end"], ranges[r][1]) + shift, 3)})
    return out


def render(video, ranges, out):
    fade = 0.012
    parts, labels = [], []
    for i, (a, b) in enumerate(ranges):
        d = b - a
        parts.append(f"[0:v]trim={a:.3f}:{b:.3f},setpts=PTS-STARTPTS[v{i}];"
                     f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,"
                     f"afade=t=in:d={fade},afade=t=out:st={max(0, d - fade):.3f}:d={fade}[a{i}];")
        labels.append(f"[v{i}][a{i}]")
    graph = "".join(parts) + "".join(labels) + f"concat=n={len(ranges)}:v=1:a=1[v][a]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", out],
                   check=True)


def main():
    video, words_file, out, opt = parse(sys.argv[1:])
    data = json.loads(Path(words_file).read_text())
    drop = {d.strip().lower() for d in opt.get("drop", "").split(",") if d.strip()}
    remove = [tuple(map(float, r.split("-"))) for r in opt.get("remove", "").split(",") if r.strip()]
    kept, ranges = keep_ranges(data["words"], duration(video), float(opt.get("gap", 0.30)),
                               float(opt.get("pad", 0.08)), drop, remove)
    render(video, ranges, out)
    new = {**data, "words": retime(kept, ranges), "source_ranges": [[round(a, 3), round(b, 3)] for a, b in ranges]}
    Path(out).with_suffix(".words.json").write_text(json.dumps(new, ensure_ascii=False, indent=1))
    Path(out).with_suffix(".words.js").write_text(f"window.WORDS = {json.dumps(new, ensure_ascii=False)};\n")
    before, after = duration(video), duration(out)
    print(f"{len(ranges)} ranges kept, {before:.2f}s -> {after:.2f}s")


if __name__ == "__main__":
    main()
