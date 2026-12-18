#!/usr/bin/env python3
"""Turn footage into layers the page can composite: 1080x1920 frames, a subject matte per frame, a face track.

Usage: python3 prep.py <video> <out-dir> [--fps 30] [--fit auto|crop|blur] [--no-matte] [--start s] [--end s]
Writes out-dir/plate/00001.jpg..., out-dir/matte/00001.png..., out-dir/meta.json and out-dir/layers.js (meta with the face track),
out-dir/audio.wav.
"""
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

W, H = 1080, 1920
CACHE = Path.home() / ".cache" / "video-edit"
# MODNet portrait matting (Apache-2.0) and YuNet face detection (MIT).
MODELS = {
    "modnet.onnx": "https://huggingface.co/Xenova/modnet/resolve/main/onnx/model.onnx",
    "yunet.onnx": "https://huggingface.co/opencv/face_detection_yunet/resolve/main/face_detection_yunet_2023mar.onnx",
}


def model(name):
    path = CACHE / name
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        print(f"downloading {name}")
        urllib.request.urlretrieve(MODELS[name], path)
    return str(path)


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:stream_side_data=rotation:format=duration", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    info = json.loads(out)
    s = info["streams"][0]
    w, h = s["width"], s["height"]
    rot = next((abs(int(d.get("rotation", 0))) for d in s.get("side_data_list", [])), 0)
    if rot in (90, 270):
        w, h = h, w
    return w, h, float(info["format"]["duration"])


def frames(path, w, h, fps, start, end):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-to", str(end), "-i", path, "-vf", f"fps={fps}",
           "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    size = w * h * 3
    while True:
        buf = proc.stdout.read(size)
        if len(buf) < size:
            break
        yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)
    proc.wait()


class Faces:
    def __init__(self):
        self.det = cv2.FaceDetectorYN.create(model("yunet.onnx"), "", (320, 320), 0.6)

    def find(self, img):
        h, w = img.shape[:2]
        self.det.setInputSize((w, h))
        _, faces = self.det.detect(img)
        if faces is None:
            return None
        x, y, fw, fh = max(faces, key=lambda f: f[2] * f[3])[:4]
        return [float(x), float(y), float(fw), float(fh)]


class Matte:
    def __init__(self):
        self.sess = ort.InferenceSession(model("modnet.onnx"), providers=["CPUExecutionProvider"])
        self.prev = None

    def __call__(self, img):
        h, w = img.shape[:2]
        mh = 512
        mw = max(32, int(round(w * mh / h / 32)) * 32)
        x = cv2.resize(img, (mw, mh), interpolation=cv2.INTER_AREA)[:, :, ::-1].astype(np.float32) / 127.5 - 1
        a = self.sess.run(None, {"input": x.transpose(2, 0, 1)[None]})[0][0, 0]
        a = cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR)
        a = cv2.ximgproc.guidedFilter(img, (a * 255).astype(np.uint8), 6, 1e-3).astype(np.float32) / 255
        if self.prev is not None:
            a = 0.65 * a + 0.35 * self.prev
        self.prev = a
        return (np.clip(a, 0, 1) * 255).astype(np.uint8)


def framing(src_w, src_h, fit, face_x):
    """Return a function mapping a source frame to a 1080x1920 frame, and the source->out transform."""
    scale_cover = max(W / src_w, H / src_h)
    if fit == "auto":
        fit = "crop" if src_w / src_h <= 0.75 or face_x is not None else "blur"
    if fit == "crop":
        s = scale_cover
        cx = (face_x if face_x is not None else src_w / 2) * s
        ox = float(np.clip(cx - W / 2, 0, src_w * s - W))
        oy = (src_h * s - H) / 2

        def apply(img):
            big = cv2.resize(img, (int(round(src_w * s)), int(round(src_h * s))), interpolation=cv2.INTER_AREA)
            return big[int(oy):int(oy) + H, int(ox):int(ox) + W]

        return apply, (s, -ox, -oy)
    s = W / src_w if src_w / src_h > W / H else H / src_h
    ox, oy = (W - src_w * s) / 2, (H - src_h * s) / 2

    def apply(img):
        bg = cv2.resize(img, (int(src_w * scale_cover), int(src_h * scale_cover)))
        by, bx = (bg.shape[0] - H) // 2, (bg.shape[1] - W) // 2
        bg = cv2.GaussianBlur(bg[by:by + H, bx:bx + W], (0, 0), 40) * 0.55
        fg = cv2.resize(img, (int(round(src_w * s)), int(round(src_h * s))), interpolation=cv2.INTER_AREA)
        out = bg.astype(np.uint8)
        out[int(oy):int(oy) + fg.shape[0], int(ox):int(ox) + fg.shape[1]] = fg
        return out

    return apply, (s, ox, oy)


def smooth(track, k=7):
    idx = [i for i, f in enumerate(track) if f is not None]
    if not idx:
        return track
    arr = np.array([track[i] for i in idx])
    full = np.stack([np.interp(range(len(track)), idx, arr[:, j]) for j in range(4)], 1)
    kernel = np.ones(k) / k
    pad = np.pad(full, ((k // 2, k // 2), (0, 0)), mode="edge")
    return np.stack([np.convolve(pad[:, j], kernel, "valid") for j in range(4)], 1).round(1).tolist()


def main():
    args = sys.argv[1:]
    if len(args) < 2:
        sys.exit(__doc__)
    src, out = args[0], Path(args[1])
    flags = {a for a in args[2:] if a in ("--no-matte",)}
    opt = {args[i][2:]: args[i + 1] for i in range(2, len(args) - 1) if args[i].startswith("--")
           and args[i] not in flags}
    fps = float(opt.get("fps", 30))
    src_w, src_h, dur = probe(src)
    start, end = float(opt.get("start", 0)), float(opt.get("end", dur))
    for d in ("plate", "matte"):
        (out / d).mkdir(parents=True, exist_ok=True)

    faces = Faces()
    sample = [f for i, f in enumerate(frames(src, src_w, src_h, 2, start, end)) if i < 20]
    xs = [b[0] + b[2] / 2 for b in (faces.find(f) for f in sample) if b]
    apply, (s, ox, oy) = framing(src_w, src_h, opt.get("fit", "auto"), float(np.median(xs)) if xs else None)

    matte = None if "--no-matte" in flags else Matte()
    track = []
    n = 0
    for img in frames(src, src_w, src_h, fps, start, end):
        n += 1
        frame = apply(img)
        cv2.imwrite(str(out / "plate" / f"{n:05d}.jpg"), frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
        if matte:
            a = matte(frame)
            cv2.imwrite(str(out / "matte" / f"{n:05d}.png"), np.dstack([np.full_like(a, 255)] * 3 + [a]))
        track.append(faces.find(frame))
        if n % 30 == 0:
            print(f"\r{n / fps:.0f}s", end="", flush=True)

    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(start), "-to", str(end), "-i", src, "-vn", "-ac", "2",
                    "-ar", "48000", str(out / "audio.wav")], check=False)
    meta = {"fps": fps, "frames": n, "duration": n / fps, "width": W, "height": H, "matte": matte is not None,
            "source": str(src), "faces": smooth(track)}
    (out / "meta.json").write_text(json.dumps(meta))
    # Pages opened from file:// cannot fetch JSON, so the same data ships as a script.
    (out / "layers.js").write_text(f"(window.LAYERS ||= {{}})[{json.dumps(out.name)}] = {json.dumps(meta)};\n")
    print(f"\n{n} frames -> {out}")


if __name__ == "__main__":
    main()
