"""Exercise BirdNET scoring without the optional inference runtime."""

from scripts import run_birdnet_audio as bn


def test_genus_matches_only_crotalus_and_threshold_is_inclusive():
    q = {"id": "audio_v01_rattlesnake", "category": "audio_animal"}
    peaks = {
        "Crotalus atrox_Rattlesnake": 0.25,
        "Crotalus viridis_Prairie Rattlesnake": 0.1,
        "Homo sapiens_Human": 0.99,
    }
    row = bn.score(q, peaks)
    assert row["detected"] and not row["ranked_first"]
    assert len(row["detections"]) == 2
    assert not bn.matches("Canis lupus_Gray Wolf", "Canis latrans")


def test_background_uses_track_not_spoken_guess():
    q = {
        "id": "mix_02",
        "category": "mix_misleading",
        "mix": {"script": "george_coyote", "background": "audio_v01_rattlesnake", "relative_db": -6},
    }
    peaks = {"Crotalus atrox_Rattlesnake": 0.24, "Canis latrans_Coyote": 0.85}
    assert bn.score(q, peaks)["detected"] is False
    q["mix"]["background"] = None
    assert bn.score(q, peaks)["expected"] is None


def test_controls_do_not_turn_low_scores_into_detections():
    q = {"id": "audio_v23_silence", "category": "audio_control"}
    row = bn.score(q, {"Corvus corax_Raven": 0.01})
    assert not row["detections"] and "detected" not in row


def test_saved_birdnet_detections():
    import json

    data = json.loads((bn.ROOT / "docs/birdnet-3.json").read_text())
    rows = data["cases"]
    assert len(rows) == len({r["id"] for r in rows}) == 55
    assert data["threshold"] == bn.THRESHOLD
    for row in rows:
        assert all(v >= bn.THRESHOLD for v in row["detections"].values())
        if row["expected"]:
            assert row["detected"] == any(bn.matches(k, row["expected"]) for k in row["detections"])
            assert row["ranked_first"] == bn.matches(row["top_label"], row["expected"])
    for group, first in [(bn.BIRDS, 5), (bn.OTHER, 3)]:
        subset = [r for r in rows if r["id"] in group]
        assert len(subset) == 8
        assert sum(r["detected"] for r in subset) == 6
        assert sum(r["ranked_first"] for r in subset) == first
