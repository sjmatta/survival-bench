"""Generate MiniCPM-o 5.5 answers for bench.py judge/report on Apple Silicon.

Build tc-mb/llama.cpp-omni at 47bc1885be04786a5bc4f117a7dc3ad9961eeb0b
with cmake -S "$e" -B "$e/build" -DCMAKE_BUILD_TYPE=Release and
cmake --build "$e/build" -j 8 --target llama-omni-server ($e is the absolute checkout path).
Then, from the Survival Bench root:

    c++ -std=c++17 -O2 -I"$e/include" -I"$e/ggml/include" -I"$e/tools/omni" -I"$e/vendor" \
      scripts/minicpm_audio.cpp -L"$e/build/bin" -Wl,-rpath,"$e/build/bin" -lomni -lllama -lggml -o "$e/infer"
    python3 scripts/run_minicpm_audio.py "$e/infer" "$weights/MiniCPM-o-5_5-Q4_K_M.gguf" \
      "$weights/audio/MiniCPM-o-5_5-audio-F16.gguf" --out-dir results-minicpm

Use the official openbmb/MiniCPM-o-5_5-gguf release. Requires ffmpeg and
resolved audio files. Pass --questions audio_clips/mixes/questions.json and
a separate output directory for speech mixes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bench  # noqa: E402

MODEL = "MiniCPM-o-5_5-Q4_K_M"
WEIGHTS = "20988ab7be8e2236c7d6fd3eed3647bb2ff240d09a8c02a3c0e94f63d194389b"
ENCODER = "b7e0f0c105a0acfd4da33c858c50e69a2bb57f68f81d8fdf89f26cd386f45cef"


def verify(path: Path, expected: str) -> None:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(8 << 20):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"Unexpected weights at {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("infer", type=Path)
    parser.add_argument("model", type=Path)
    parser.add_argument("encoder", type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--questions", type=Path, default=bench.ROOT / "audio_questions.json")
    parser.add_argument("--encode-only", action="store_true", help="Validate audio without loading the LLM")
    parser.set_defaults(
        base="local://localhost",
        max_tokens=4096,
        temperature=0.3,
        label="llama.cpp-omni 47bc1885, F16 audio first, seed 42, thinking off",
    )
    args = parser.parse_args()
    questions = bench.load_questions(args.questions)["questions"]
    verify(args.encoder, ENCODER)
    if not args.encode_only:
        verify(args.model, WEIGHTS)
    output = args.out_dir / ("encodings" if args.encode_only else "answers") / f"{MODEL}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(f"Use a fresh output directory: {output}")
    config = bench.build_run_config(args, MODEL, args.questions)
    config.update(encoder_sha256=ENCODER, model_sha256=None if args.encode_only else WEIGHTS)
    bench.write_manifest(args.out_dir / "manifests", config)
    answers = {}
    with (
        tempfile.TemporaryDirectory() as tmp,
        subprocess.Popen(
            [args.infer.resolve(), args.model, args.encoder],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        ) as proc,
    ):
        pcm = Path(tmp) / "input.f32"
        for q in questions:
            (clip,) = q["audio"]
            source = bench.ROOT / clip["local_path"]
            subprocess.run(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-y",
                    "-i",
                    str(source),
                    "-ar",
                    "16000",
                    "-ac",
                    "1",
                    "-f",
                    "f32le",
                    str(pcm),
                ],
                check=True,
            )
            request = dict(
                pcm=str(pcm), system=bench.ANSWER_SYSTEM, prompt=q["prompt"], encode_only=args.encode_only
            )
            start = time.monotonic()
            print(json.dumps(request), file=proc.stdin, flush=True)
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError(f"Inference process exited on {q['id']}")
            result = json.loads(line)
            if not args.encode_only:
                # Match MiniCPM ChatCapability decoding for text-only output.
                result["text"] = result["text"].split("<|tts_eos|>", 1)[0].strip()
            result.update(
                elapsed_s=round(time.monotonic() - start, 3),
                error=None,
                audio_sha256=bench.file_sha256(source),
                pcm_sha256=bench.file_sha256(pcm),
                audio_samples=pcm.stat().st_size // 4,
            )
            if not args.encode_only and not result["text"].strip():
                raise RuntimeError(f"Empty answer on {q['id']}")
            answers[q["id"]] = [result]
            data = {"model": MODEL, "format": 2, "answers": answers}
            partial = output.with_suffix(".tmp")
            partial.write_text(json.dumps(data, indent=2) + "\n")
            partial.replace(output)
            print(
                q["id"], result["audio_tokens"], result["elapsed_s"], result.get("finish_reason"), flush=True
            )
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Inference process failed")


if __name__ == "__main__":
    main()
