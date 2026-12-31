"""Separate the mix-1 speech tracks using mlx-audio 0.6.13 on Apple silicon.

Pass the local mlx-community/sam-audio-small-fp16 directory and an output
directory. The T5 tokenizer and encoder must also be available to MLX.
"""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


def main():
    import mlx.core as mx
    import numpy as np
    from mlx_audio.sts.models.sam_audio import SAMAudio, SAMAudioConfig, SAMAudioProcessor
    from scipy.io import wavfile

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    questions = json.loads((root / "audio_clips/mixes/questions.json").read_text())["questions"]
    if {q["id"] for q in questions} != {f"mix_{i:02}" for i in range(1, 31)}:
        raise ValueError("Expected mix-1 questions")
    args.output.mkdir(parents=True, exist_ok=True)
    mx.random.seed(42)
    config = SAMAudioConfig.from_dict(json.loads((args.model / "config.json").read_text()))
    model = SAMAudio(config)
    model.load_weights(list(mx.load(str(args.model / "model.safetensors")).items()), strict=True)
    model.eval()
    processor = SAMAudioProcessor.from_pretrained(str(args.model.resolve()))
    if model.sample_rate != 48000:
        raise ValueError("Unexpected model sample rate")
    records = []
    for q in questions:
        (clip,) = q["audio"]
        path = root / clip["local_path"]
        buf = subprocess.check_output(
            ["ffmpeg", "-loglevel", "error", "-i", str(path), "-ac", "1", "-ar", "48000", "-f", "f32le", "-"]
        )
        audio = np.frombuffer(buf, dtype="<f4")
        # Pad only the final codec frame, then restore the exact source length.
        padded = np.pad(audio, (0, -len(audio) % 1920))
        batch = processor(descriptions=["speech"], audios=[padded])
        mx.random.seed(42)
        result = model.separate(
            audios=batch.audios,
            descriptions=batch.descriptions,
            sizes=batch.sizes,
            anchor_ids=batch.anchor_ids,
            anchor_alignment=batch.anchor_alignment,
            ode_decode_chunk_size=50,
        )
        residual = np.array(result.residual[0].astype(mx.float32)).reshape(-1)[: len(audio)]
        if len(residual) != len(audio) or not np.isfinite(residual).all() or not residual.any():
            raise ValueError(f"Invalid residual for {path}")
        dest = args.output / (q["id"] + ".wav")
        wavfile.write(dest, 48000, residual)
        ratio = float(10 * np.log10(np.mean(residual**2) / np.mean(audio**2)))
        records.append(
            dict(
                id=q["id"],
                source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                residual_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
                relative_db=ratio,
            )
        )
        print(q["id"], round(ratio, 2), flush=True)
    (args.output / "manifest.json").write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    main()
