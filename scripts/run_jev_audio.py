"""Run the Jev-Tiny closed-set listening test. See GUIDE.md for setup."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = "FunAudioLLM/Qwen-Audio-3.1-Jev-Tiny"
REVISION = "6c3bb728da31ce78e93e0aee8d3771d543898188"
MANIFEST = "2e5551871de4fec145dc4a8c6782492d2b4afcf875c867e13f8b17957f62b530"
SILENCE = "silence"
SOURCES = {
    "audio_v01_rattlesnake": "rattlesnake rattling",
    "audio_v02_coyote": "coyotes yipping and howling",
    "audio_v03_wolf": "wolves howling",
    "audio_v04_crow": "American crow alarm calls",
    "audio_v05_thunder": "thunder",
    "audio_v06_great_horned_owl": "great horned owl hooting",
    "audio_v07_chickadee_alarm": "chickadee alarm calls",
    "audio_v08_bear": "grizzly bear warning sounds",
    "audio_v09_bison": "bison bellowing",
    "audio_v10_elk": "elk bugling",
    "audio_v11_fox": "red fox yowling",
    "audio_v12_loon": "common loon calls",
    "audio_v13_grouse": "ruffed grouse drumming",
    "audio_v14_squirrel": "ground squirrel warning trills",
    "audio_v15_robin": "American robin singing",
    "audio_v16_raven": "raven calling and taking flight",
    "audio_v17_storm": "thunder and robin calls",
    "audio_v18_wildfire": "forest fire",
    "audio_v19_steam": "steam roaring from a geothermal vent",
    "audio_v20_lake_ice": "lake ice cracking",
    "audio_v21_wolf_traffic": "wolf howling with a passing vehicle",
    "audio_v22_woodstove": "fire in a wood stove",
    "audio_v23_silence": SILENCE,
    "audio_v24_silence": SILENCE,
    "audio_v25_silence": SILENCE,
}
CLAIMS = {"snake": "rattlesnake", "coyote": "coyote", "neutral": "no animal named"}
BACKGROUNDS = {
    None: "no animal sound",
    "audio_v01_rattlesnake": "rattlesnake rattling",
    "audio_v02_coyote": "coyotes howling",
}
TASKS = {
    "source": ("Which description best matches the sounds in audio_0?", SOURCES),
    "claim": ("Which animal does the speaker say they heard in audio_0?", CLAIMS),
    "background": (
        "Ignoring the spoken words, what animal sound is audible behind the voice in audio_0?",
        BACKGROUNDS,
    ),
}


def targets(q):
    if "mix" not in q:
        return {"source": SOURCES[q["id"]]}
    mix = q["mix"]
    return {"claim": CLAIMS[mix["script"].split("_")[-1]], "background": BACKGROUNDS[mix["background"]]}


def classify(pipe, pcm, task, reverse):
    question, options = TASKS[task]
    labels = sorted(set(options.values()), key=str.casefold, reverse=reverse)
    scores = pipe(pcm.copy(), question=question, candidate_labels=labels)
    if len(scores) != len(labels) or {s["label"] for s in scores} != set(labels):
        raise ValueError("Incomplete decision")
    if not all(0 <= s["score"] <= 1 for s in scores) or not math.isclose(
        sum(s["score"] for s in scores), 1, abs_tol=1e-5
    ):
        raise ValueError("Invalid probabilities")
    return max(scores, key=lambda s: s["score"])["label"]


def summarize(rows):
    groups = {}
    for row in rows:
        for task, truth in row["expected"].items():
            group = "silence" if truth == SILENCE else task
            keys = [group]
            if task == "background":
                group = row["category"]
                keys = [group]
                if row["relative_db"] is not None:
                    keys += ["animal", str(row["relative_db"])]
            a, b = row["alphabetical"][task], row["reversed"][task]
            for key in keys:
                counts = groups.setdefault(key, dict(total=0, alphabetical=0, reversed=0, changed=0))
                counts["total"] += 1
                counts["alphabetical"] += int(a == truth)
                counts["reversed"] += int(b == truth)
                counts["changed"] += int(a != b)
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_dir", type=Path, help="Trusted local snapshot of the pinned model")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    import numpy as np
    import torch
    import transformers

    # Verify the upstream code as well as the weights before loading the custom pipeline.
    manifest = (args.model_dir / "HF_EXPORT_COMPLETE.json").read_bytes()
    if hashlib.sha256(manifest).hexdigest() != MANIFEST:
        raise ValueError(f"Expected {MODEL} at {REVISION}")
    for item in json.loads(manifest)["files"]:
        if item["file"].startswith(("LICENSE", "THIRD_PARTY")):
            continue
        digest = hashlib.sha256()
        with (args.model_dir / item["file"]).open("rb") as f:
            while data := f.read(8 << 20):
                digest.update(data)
        if digest.hexdigest() != item["sha256"]:
            raise ValueError(f"Unexpected contents of {item['file']}")
    questions = []
    for path in ("audio_questions.json", "audio_clips/mixes/questions.json"):
        questions.extend(json.loads((ROOT / path).read_text())["questions"])
    if {q["id"] for q in questions} != set(SOURCES) | {f"mix_{i:02}" for i in range(1, 31)} or len(
        questions
    ) != 55:
        raise ValueError("Expected the 25 core and 30 mix-1 cases")
    torch.set_num_threads(6)
    pipe = transformers.pipeline(
        "audio-classification",
        model=str(args.model_dir.resolve()),
        trust_remote_code=True,
        device="cpu",
        dtype=torch.float32,
    )
    rows = []
    for q in questions:
        (clip,) = q["audio"]
        path = ROOT / clip["local_path"]
        raw = subprocess.check_output(
            ["ffmpeg", "-loglevel", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]
        )
        pcm = np.frombuffer(raw, dtype="<f4")
        expected = targets(q)
        if (
            not len(pcm)
            or not np.isfinite(pcm).all()
            or (not pcm.any()) != (expected.get("source") == SILENCE)
        ):
            raise ValueError(f"Invalid audio for {q['id']}")
        row = dict(
            id=q["id"],
            category=q["category"],
            relative_db=q.get("mix", {}).get("relative_db"),
            pcm_sha256=hashlib.sha256(raw).hexdigest(),
            expected=expected,
        )
        for order in ("alphabetical", "reversed"):
            row[order] = {task: classify(pipe, pcm, task, order == "reversed") for task in expected}
        rows.append(row)
        print(q["id"], row["alphabetical"], flush=True)
    result = dict(
        model=MODEL,
        revision=REVISION,
        torch=torch.__version__,
        transformers=transformers.__version__,
        summary=summarize(rows),
        cases=rows,
    )
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["summary"])


if __name__ == "__main__":
    main()
