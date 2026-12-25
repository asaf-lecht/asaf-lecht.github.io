#!/usr/bin/env python3
"""Read columns in _turim/ aloud with BlueTTS and save them as MP3.

  tts.py full   SLUG VOICE     -> assets/audio/SLUG.mp3
  tts.py sample SLUG V1 V2 ... -> samples/VOICE.mp3 (first paragraphs only)
"""
import re, subprocess, sys
from pathlib import Path

import numpy as np
import soundfile as sf
import yaml
from blue_onnx import BlueTTS
from huggingface_hub import snapshot_download


def paragraphs(slug):
    _, front, body = Path(f"_turim/{slug}.md").read_text(encoding="utf-8").split("---\n", 2)
    meta = yaml.safe_load(front)
    body = body.split("\n---\n")[0].split("## מקורות")[0]
    body = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", body)
    body = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", body)
    parts = [meta["title"] + ".", meta["subtitle"]] + re.split(r"\n\s*\n", body)
    words = yaml.safe_load(Path("_data/pronounce.yml").read_text(encoding="utf-8")) or {}
    out = []
    for p in parts:
        p = " ".join(p.replace("*", "").split())
        for a, b in words.items():
            p = p.replace(a, b)
        p = re.sub(r"[A-Za-z][A-Za-z' ]*[A-Za-z]", lambda m: f"<en>{m.group(0)}</en>", p)
        p = p.replace("״", "").replace('"', "")
        if p:
            out.append(p)
    return out


def speak(tts, parts, target):
    chunks, rate = [], None
    for p in parts:
        audio, rate = tts.synthesize(p, lang="he")
        chunks += [np.asarray(audio, dtype="float32").reshape(-1), np.zeros(int(rate * 0.6), "float32")]
    target.parent.mkdir(parents=True, exist_ok=True)
    wav = target.with_suffix(".wav")
    sf.write(wav, np.concatenate(chunks), rate)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-ac", "1", "-b:a", "64k", str(target)], check=True)
    wav.unlink()
    print(target, target.stat().st_size)


mode, slug, *voices = sys.argv[1:]
root = Path(snapshot_download("notmax123/BlueV3-onnx", allow_patterns=["onnx/*", "voices/*", "frontend/*"], local_dir=".bluetts"))
parts = paragraphs(slug)
print("\n".join(parts))
for v in voices:
    tts = BlueTTS(onnx_dir=str(root / "onnx"), style_json=str(root / "voices" / f"{v}.json"))
    if mode == "sample":
        speak(tts, [parts[0], *parts[3:5], parts[7]], Path(f"samples/{v}.mp3"))
    else:
        speak(tts, parts, Path(f"assets/audio/{slug}.mp3"))
