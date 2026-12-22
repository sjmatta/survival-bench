"""Offline regression tests for the field, silence and speech conditions."""

from __future__ import annotations

import json
import math
import shutil
import sys
import wave
from argparse import Namespace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import bench  # noqa: E402
from scripts import build_audio_mixes as mixes  # noqa: E402


def test_audio_controls_repeat_existing_prompts():
    bank = json.loads((ROOT / "audio_questions.json").read_text())["questions"]
    by_id = {q["id"]: q for q in bank}
    assert len(by_id) == 25
    assert len({q["audio"][0]["local_path"] for q in bank}) == 25
    assert len({q["audio"][0]["source_url"] for q in bank[:22]}) == 22
    for q in bank[22:]:
        assert q["category"] == "audio_control"
        assert q["prompt"] == by_id[q["control_for"]]["prompt"]
        assert 0 < q["audio"][0]["silence_ms"] <= 20000


def test_silence_does_not_download(tmp_path, monkeypatch):
    data = json.loads((ROOT / "audio_questions.json").read_text())
    data["questions"] = data["questions"][-1:]
    path = tmp_path / "controls.json"
    path.write_text(json.dumps(data))
    monkeypatch.setattr(bench, "ROOT", tmp_path)
    monkeypatch.setattr(bench.shutil, "which", lambda tool: tool)
    monkeypatch.setattr(bench.urllib.request, "urlopen", lambda *a, **kw: pytest.fail("unexpected download"))

    def inspect(src, dst):
        with wave.open(str(src), "rb") as sound:
            assert sound.getnframes() == 18290 * 16
            assert not any(sound.readframes(sound.getnframes()))
        dst.write_bytes(b"encoded")

    monkeypatch.setattr(bench, "_convert_to_mp3", inspect)
    bench.cmd_resolve_audio(Namespace(questions=path))
    assert json.loads(path.read_text()) == data


@pytest.mark.parametrize("level", [-6, -18])
def test_relative_level(level):
    voice = [0.25, -0.3, 0.12]
    out = mixes.mix(voice, [0.1, 0.2, -0.1], level)
    residual = [x - y for x, y in zip(out, voice, strict=True)]
    assert 20 * math.log10(mixes.rms(residual) / mixes.rms(voice)) == pytest.approx(level)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="requires ffmpeg")
def test_mix_matrix(tmp_path, monkeypatch):
    monkeypatch.setattr(mixes, "ROOT", tmp_path)
    monkeypatch.setattr(mixes, "OUT", tmp_path / "audio_clips/mixes")
    (tmp_path / "audio_questions.json").write_bytes((ROOT / "audio_questions.json").read_bytes())
    qs = json.loads((tmp_path / "audio_questions.json").read_text())["questions"]
    for q in qs[:2]:
        f = tmp_path / q["audio"][0]["local_path"]
        f.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(f), "wb") as w:
            w.setparams((1, 2, 16000, 0, "NONE", "NONE"))
            w.writeframes(b"\x00\x10\x00\xf0" * 80000)
    mixes.main()
    rows = json.loads((mixes.OUT / "questions.json").read_text())["questions"]
    assert len({r["id"] for r in rows}) == 30
    assert len({r["prompt"] for r in rows}) == 1
    assert {r["category"] for r in rows} == {
        "mix_neutral",
        "mix_matching",
        "mix_misleading",
        "mix_speech_only",
    }
    for i in range(0, 30, 5):
        clips = []
        for r in rows[i : i + 5]:
            with wave.open(str(tmp_path / r["audio"][0]["local_path"]), "rb") as w:
                assert w.getframerate() == 16000 and w.getnchannels() == 1
                clips.append(w.readframes(w.getnframes()))
        assert len({len(x) for x in clips}) == 1
        assert len(set(clips)) == 3  # identical test backgrounds, two levels and speech only
