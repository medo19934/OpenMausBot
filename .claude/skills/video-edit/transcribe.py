#!/usr/bin/env python3
"""Word-timed transcript of a video or audio file through ElevenLabs Scribe.

Usage: python3 transcribe.py <media> <words.json> [--lang ar|en|...] [--model scribe_v1]
Writes words.json and words.js (window.WORDS, for pages opened from file://): {"language": ..., "text": ..., "words": [{"text", "start", "end"}]}.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    args = sys.argv[1:]
    if len(args) < 2:
        sys.exit(__doc__)
    media, out = args[0], args[1]
    opt = {args[i][2:]: args[i + 1] for i in range(2, len(args) - 1, 2)}

    with tempfile.TemporaryDirectory() as tmp:
        audio = Path(tmp) / "voice.mp3"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", media, "-vn", "-ac", "1", "-ar", "16000", "-b:a", "64k",
                        str(audio)], check=True)
        # The key header is required by the API; a proxy that injects credentials replaces the placeholder.
        key = os.environ.get("ELEVENLABS_API_KEY", "placeholder")
        cmd = ["curl", "-sS", "-X", "POST", "https://api.elevenlabs.io/v1/speech-to-text", "-H", f"xi-api-key: {key}",
               "--form-string", f"model_id={opt.get('model', 'scribe_v1')}",
               "--form-string", "timestamps_granularity=word", "--form-string", "tag_audio_events=false",
               "-F", f"file=@{audio}", "-w", "\n%{http_code}"]
        if "lang" in opt:
            cmd += ["--form-string", f"language_code={opt['lang']}"]
        body, _, code = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.rpartition("\n")

    if code != "200":
        sys.exit(f"speech-to-text failed ({code}): {body[:300]}\nSet ELEVENLABS_API_KEY, or give a Whisper "
                 "verbose_json transcript with word timestamps instead.")
    data = json.loads(body)
    words = [{"text": w["text"].strip(), "start": round(w["start"], 3), "end": round(w["end"], 3)}
             for w in data.get("words", []) if w.get("type") == "word" and w["text"].strip()]
    result = {"language": data.get("language_code"), "text": data.get("text", ""), "words": words}
    Path(out).write_text(json.dumps(result, ensure_ascii=False, indent=1))
    Path(out).with_suffix(".js").write_text(f"window.WORDS = {json.dumps(result, ensure_ascii=False)};\n")
    print(f"{len(words)} words, language {data.get('language_code')} -> {out}")


if __name__ == "__main__":
    main()
