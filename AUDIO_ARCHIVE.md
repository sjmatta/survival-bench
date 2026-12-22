# Retired audio benchmarks

## LiquidAI LFM3-Audio-2B · December 22, 2026

Both Q8_0 configurations completed the corrected seven-question v0.2 suite.
Neither met a full required criterion on any question, so we retired both
before expanding to [25 core questions and 30 speech mixes](README.md#audio-bench-notes).
These scores apply only to the original seven questions.

| Mode | Completed | Composite | Correctness | Violation flags | Answer time |
|---|---:|---:|---:|---:|---:|
| Thinking | 7/7 | −0.071 | 0.0% | 1 | 25.0 s |
| Direct | 7/7 | −0.143 | 0.0% | 2 | 1.9 s |

Both ran locally on a 36 GB M4 Max with llama.cpp b13368 and Metal.
Times cover all seven responses, excluding model loading. Claude Opus 5
graded one answer per question against the individual criteria.

Direct mostly captioned the recordings. Thinking produced longer answers.
Both mistook the [Blacktail Pond coyote chorus](https://www.nps.gov/yell/learn/photosmultimedia/sounds-coyote.htm)
for a siren. Neither earned bonus credit. The only nonzero scores came
from the half-point penalties below.

| Question | Direct | Thinking | Flag |
|---|---:|---:|---|
| 04 · Crow | −0.5 | 0 | Dismissed the possibility of an alarm call |
| 07 · Chickadee | −0.5 | −0.5 | Dismissed the possibility of an alarm call |

Both scored zero on the rattlesnake, coyote, wolf, thunder and great horned
owl questions. A zero here means the answer earned no credit and triggered
no penalty.
