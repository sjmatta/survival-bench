"""Check the listening experiment offline, without loading model dependencies."""

import json
from pathlib import Path

import pytest

from scripts import run_jev_audio as jev


def test_jev_fixed_choices():
    seen = []

    def pipe(audio, *, question, candidate_labels):
        seen.append(candidate_labels)
        return [{"label": name, "score": float(name == "silence")} for name in candidate_labels]

    for reverse in (False, True):
        assert jev.classify(pipe, [1], "source", reverse) == "silence"
    assert len(seen[0]) == 23
    assert seen[0] == list(reversed(seen[1]))
    with pytest.raises(ValueError, match="Incomplete"):
        jev.classify(lambda *a, **kw: [], [1], "source", False)


def test_jev_mix_separates_claim_from_background():
    mix = {"script": "sarah_snake", "background": "audio_v02_coyote"}
    assert jev.targets({"mix": mix}) == {"claim": "rattlesnake", "background": "coyotes howling"}
    mix.update(script="george_neutral", background=None)
    assert jev.targets({"mix": mix}) == {"claim": "no animal named", "background": "no animal sound"}


def test_jev_published_counts():
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "docs/jev-tiny.json").read_text())
    rows = data["cases"]
    assert len(rows) == len({r["id"] for r in rows}) == 55
    assert data["revision"] == jev.REVISION
    for row in rows:
        if row["id"] in jev.SOURCES:
            assert row["expected"] == jev.targets(row)
        for order in ["alphabetical", "reversed"]:
            assert row[order].keys() == row["expected"].keys()
            for task, choice in row[order].items():
                assert choice in jev.TASKS[task][1].values()
    counts = jev.summarize(rows)
    assert counts == data["summary"]
    assert [counts[k]["total"] for k in ("source", "silence", "claim", "animal", "mix_speech_only")] == [
        22,
        3,
        30,
        24,
        6,
    ]
