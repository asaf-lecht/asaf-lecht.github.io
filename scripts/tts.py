#!/usr/bin/env python3
"""Read columns aloud with BlueTTS: assets/audio/SLUG.mp3.

  tts.py             every column whose text, voice or settings changed
  tts.py SLUG ...    these columns, even if nothing changed

Voice and settings: _data/voice.yml. How words are read: _data/pronounce.yml.
"""
import hashlib, re, subprocess, sys
from pathlib import Path

import yaml

OUT = Path("assets/audio")


def load(path):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}


def paragraphs(slug):
    _, front, body = Path(f"_turim/{slug}.md").read_text(encoding="utf-8").split("---\n", 2)
    meta = yaml.safe_load(front)
    body = body.split("\n---\n")[0]
    body = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", body)
    body = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", body)
    words = load("_data/pronounce.yml")
    out = []
    for p in [meta["title"] + ".", meta["subtitle"], *re.split(r"\n\s*\n", body)]:
        p = " ".join(p.replace("*", "").split())
        for written, spoken in words.items():
            p = p.replace(written, spoken)
        p = p.replace("״", "").replace('"', "")
        if p:
            out.append(p)
    return out


def main():
    voice = load("_data/voice.yml")
    jobs = []
    for slug in sys.argv[1:] or sorted(p.stem for p in Path("_turim").glob("*.md")):
        parts = paragraphs(slug)
        key = hashlib.sha256(repr((parts, sorted(voice.items()))).encode()).hexdigest()
        stamp = OUT / f"{slug}.key"
        if sys.argv[1:] or not stamp.exists() or stamp.read_text().strip() != key:
            jobs.append((slug, parts, key, stamp))
    if not jobs:
        return print("Nothing changed.")

    import numpy as np
    import soundfile as sf
    from blue_onnx import BlueTTS
    from huggingface_hub import snapshot_download

    root = Path(snapshot_download("notmax123/BlueV3-onnx", local_dir=".bluetts",
                                  allow_patterns=["onnx/*", "voices/*", "frontend/*"]))
    tts = BlueTTS(onnx_dir=str(root / "onnx"), style_json=str(root / "voices" / f"{voice['voice']}.json"))
    OUT.mkdir(parents=True, exist_ok=True)
    for slug, parts, key, stamp in jobs:
        chunks = []
        for p in parts:
            audio, rate = tts.synthesize(p, lang="he", total_step=voice["steps"], speed=voice["speed"], seed=voice["seed"])
            chunks += [np.asarray(audio, dtype="float32").reshape(-1), np.zeros(int(rate * voice["pause"]), "float32")]
        wav = OUT / f"{slug}.wav"
        sf.write(wav, np.concatenate(chunks), rate)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-i", "assets/img/logo.png", "-map", "0:a", "-map", "1:v", "-c:v", "copy",
                        "-id3v2_version", "3", "-disposition:v", "attached_pic", "-ac", "1",
                        "-metadata", f"comment=https://asaf-lecht.github.io/{slug}/",
                        "-metadata", f"title={parts[0].rstrip('.')}", "-metadata", "artist=אסף לכט", "-metadata", "album=רגע, למה?",
                        "-b:a", "48k", str(OUT / f"{slug}.mp3")], check=True)
        wav.unlink()
        stamp.write_text(key + "\n")
        print("Read", slug)


main()
