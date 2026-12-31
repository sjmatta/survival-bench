"""Run BirdNET-Analyzer 3.0.0 on the resolved core and mix-1 suites.

Install birdnet-analyzer==3.0.0 birdnet==1.8.0 on Python 3.12, then run
python scripts/run_birdnet_audio.py results-birdnet30.json
Use --perch for Perch v2, or --residuals DIR for 30 mix_NN.wav files.
The first run downloads the official global acoustic model.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import tempfile
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THRESHOLD = 0.25
BIRDS = {
    "audio_v04_crow": "Corvus brachyrhynchos",
    "audio_v06_great_horned_owl": "Bubo virginianus",
    "audio_v07_chickadee_alarm": "Poecile atricapillus",
    "audio_v12_loon": "Gavia immer",
    "audio_v13_grouse": "Bonasa umbellus",
    "audio_v15_robin": "Turdus migratorius",
    "audio_v16_raven": "Corvus corax",
    "audio_v17_storm": "Turdus migratorius",
}
OTHER = {
    "audio_v01_rattlesnake": "Crotalus",
    "audio_v02_coyote": "Canis latrans",
    "audio_v03_wolf": "Canis lupus",
    "audio_v09_bison": "Bos bison",
    "audio_v10_elk": "Cervus canadensis",
    "audio_v11_fox": "Vulpes vulpes",
    "audio_v14_squirrel": "Urocitellus armatus",
    "audio_v21_wolf_traffic": "Canis lupus",
}


def target(q, *, perch=False):
    if perch and q["id"] == "audio_v08_bear":
        return "Ursus arctos"
    if "mix" in q:
        bg = q["mix"]["background"]
        return OTHER[bg] if bg else None
    return BIRDS.get(q["id"]) or OTHER.get(q["id"])


def matches(label, expected):
    name = label.partition("_")[0]
    return name == expected or (expected == "Crotalus" and name.startswith("Crotalus "))


def score(q, peaks, *, perch=False):
    expected = target(q, perch=perch)
    top = max(peaks, key=peaks.get)
    detections = {k: v for k, v in sorted(peaks.items(), key=lambda x: -x[1]) if v >= THRESHOLD}
    row = dict(
        id=q["id"],
        category=q["category"],
        expected=expected,
        detections=detections,
        top_label=top,
        top_score=peaks[top],
    )
    if expected:
        options = [k for k in peaks if matches(k, expected)]
        if not options:
            raise ValueError(f"No model output for {expected}")
        row["target_score"] = max(peaks[k] for k in options)
        row["detected"] = row["target_score"] >= THRESHOLD
        row["ranked_first"] = matches(top, expected)
    if "mix" in q:
        row["relative_db"] = q["mix"]["relative_db"]
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--perch", action="store_true")
    mode.add_argument("--residuals", type=Path)
    args = parser.parse_args()
    import numpy as np
    from birdnet_analyzer import analyze

    versions = {pkg: version(pkg) for pkg in ("birdnet-analyzer", "birdnet", "onnxruntime")}
    if versions["birdnet-analyzer"] != "3.0.0" or versions["birdnet"] != "1.8.0":
        raise ValueError("Use the pinned Analyzer and birdnet versions")
    model = "perch" if args.perch else "birdnet"
    if args.perch:
        versions["tensorflow"] = version("tensorflow")
    if args.residuals:
        manifest = {x["id"]: x for x in json.loads((args.residuals / "manifest.json").read_text())}
    n_classes = 14795 if args.perch else 11725
    n_clips = 30 if args.residuals else 55
    cases = {}
    with tempfile.TemporaryDirectory() as temp:
        for bank in ("audio_questions.json", "audio_clips/mixes/questions.json"):
            if args.residuals and bank == "audio_questions.json":
                continue
            for q in json.loads((ROOT / bank).read_text())["questions"]:
                (clip,) = q["audio"]
                path = ROOT / clip["local_path"]
                if args.residuals:
                    path = args.residuals / (q["id"] + ".wav")
                name = f"{len(cases):03}"
                dest = Path(temp) / (name + path.suffix)
                shutil.copyfile(path, dest)
                cases[name] = (q, hashlib.sha256(dest.read_bytes()).hexdigest())
        if len(cases) != n_clips or len({q["id"] for q, _ in cases.values()}) != n_clips:
            raise ValueError(f"Expected {n_clips} distinct cases")
        # Retain all scores for ranking. Apply the Analyzer default cutoff after pooling.
        result = analyze(
            temp, model=model, birdnet="3.0", min_conf=0.0, n_workers=1, batch_size=4, _return_only=True
        )
        if result.get_unprocessed_files() or result.n_species != n_classes or len(result.inputs) != n_clips:
            raise RuntimeError(f"Incomplete {model} run")
        rows = []
        for i, filename in enumerate(result.inputs):
            q, digest = cases.pop(Path(filename).stem)
            valid = ~result.species_masked[i]
            ids = result.species_ids[i][valid]
            scores = result.species_probs[i][valid]
            if not np.isfinite(scores).all() or len(np.unique(ids)) != result.n_species:
                raise ValueError(f"Invalid scores on {filename}")
            maxima = np.zeros(result.n_species, dtype=np.float32)
            np.maximum.at(maxima, ids, scores)
            peaks = dict(zip(result.species_list.tolist(), maxima.tolist(), strict=True))
            row = score(q, peaks, perch=args.perch)
            row.update(audio_sha256=digest, windows=int(valid.any(axis=1).sum()))
            if args.residuals:
                entry = manifest[q["id"]]
                source = ROOT / q["audio"][0]["local_path"]
                if (
                    digest != entry["residual_sha256"]
                    or hashlib.sha256(source.read_bytes()).hexdigest() != entry["source_sha256"]
                ):
                    raise ValueError(f"Mismatched separation inputs for {q['id']}")
                row.update(source_sha256=entry["source_sha256"], residual_level_db=entry["relative_db"])
            rows.append(row)
            print(q["id"], row.get("detected"), list(row["detections"])[:4])
        output = dict(
            model=model,
            residuals=bool(args.residuals),
            versions=versions,
            threshold=THRESHOLD,
            classes=result.n_species,
            cases=rows,
        )
        args.output.write_text(json.dumps(output, indent=2) + "\n")


if __name__ == "__main__":
    main()
