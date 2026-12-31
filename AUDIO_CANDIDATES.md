# Local audio experiments

## December 30, 2026 shortlist

All three ran on a 36 GB M4 Max. The most promising follow-up is to
test BirdNET on both the original mix and the audio left after removing
speech. Freeze the rule before testing on new animals, voices and
speech-only controls.

| Experiment | What happened |
|---|---|
| [SAM Audio + BirdNET](RESULTS.md#sam-audio-small-with-birdnet-30) | Removing speech alone lost two hits overall. Combining passes added four, all below the top guess. |
| [Perch 2.0](RESULTS.md#perch-20-listening-test) | No new first-place species identifications over BirdNET. |
| [Qwen3-Omni Thinking](RESULTS.md#qwen3-omni-thinking) | Tied Fish at 6/24, all six with a correct hint. Described sounds on all three silent clips. |

The original hypotheses and success criteria follow.

### 1. Meta SAM Audio Small with BirdNET 3.0

[BirdNET](RESULTS.md#birdnet-30-listening-test) scored the lone coyote
at 0.823, then reported a siren on all 12 coyote mixes. It found the
coyote in only one. [SAM Audio](https://ai.meta.com/research/samaudio)
can separate speech and return the remaining audio. A community
[MLX build](https://huggingface.co/mlx-community/sam-audio-small-fp16)
documents both outputs for Apple silicon.

Ask for “speech” on all 30 mixes. Give only the residual to the unchanged
BirdNET runner. Never name either animal in the separation prompt.
Compare raw and separated clips in pairs at the same 0.25 threshold.
Look for more coyote hits across both voices, preserve at least 6/12
rattlesnake hits and require zero animal alarms on the six speech-only
controls. Separation can introduce artifacts. Report this as a two-model
experiment and inspect any new detections against the original tracks.

### 2. Google Perch 2.0

[Google’s multi-taxa classifier](https://research.google/pubs/perch-20-the-bittern-lesson-for-bioacoustics/)
offers a direct test of BirdNET’s species misses. The
[distributed label list](https://huggingface.co/tphakala/Perch-v2/blob/main/labels.txt)
includes all four misses (crow, chickadee, bison and Uinta ground squirrel),
12 *Crotalus* species, coyote and brown bear. Check the loaded labels
before scoring. [BirdNET-Analyzer](https://github.com/birdnet-team/BirdNET-Analyzer#models)
supports Perch with five-second windows.

Compare the highest-scoring label on the same 16 supported wildlife clips
against BirdNET’s 8/16. Score the grizzly separately. Check all three silent
clips and six speech-only controls before interpreting detections.
Use each model’s documented scoring convention. Their raw scores need
not have the same meaning.

### 3. Qwen3-Omni-30B-A3B-Thinking

For a local assistant that can also explain what to do,
[Qwen documents mixed speech and environmental sound analysis](https://huggingface.co/Qwen/Qwen3-Omni-30B-A3B-Thinking).
[llama.cpp lists audio input](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal.md)
and the [Q4_K_M model and Q8 projector](https://huggingface.co/ggml-org/Qwen3-Omni-30B-A3B-Thinking-GGUF/tree/main)
total about 19.9 GB on disk. This is a different checkpoint from hosted Qwen3.8 Omni Flash.

Run the unchanged 25 core cases and 30 mixes. To improve on Fish, look
for more than 6/24 animal identifications, including hits on misleading
speech (Fish scored 0/8), without adding speech-only false alarms or
losing core correctness (66.7%). Check the silence controls separately.

All three experiments reuse just two animal recordings in the mixes.
Confirm any apparent gain on fresh recordings before generalizing.

---

## September 2026 research archive

The notes below describe the earlier seven-question suite, model versions
and runtime availability at the time. The December shortlist supersedes
the earlier run order and label coverage assumptions.

The first three-model batch has now been evaluated; see [detailed results](RESULTS.md#september-6-audio-evaluation). A separate [NatureLM-audio run](RESULTS.md#september-15-naturelm-audio-evaluation) completed on September 15. The existing
seven-question set covers rattlesnakes, canids, bird alarm calls, thunder, and an
owl. Environmental-sound understanding matters more here than transcription.
Archived audio results remain in [ARCHIVE.md](ARCHIVE.md).

## First batch and outcome

**Gemini 3.8 Flash scored +0.83 on 7/7 questions. Audio Flamingo Next scored
−0.02 on 7/7. MOSS 4B Thinking completed 6/7; its completed-only composite was
−0.17, with the wolf answer stuck in a thinking loop.** These results do not
support recommending either tested local configuration for this survival
workload. MOSS 8B remains an optional challenger, subject to its known non-speech
runtime caveats; it was not part of this batch.

**NatureLM-audio later completed 7/7 questions with composite −0.08, 13%
correctness, 0% bonus, and 3 violation flags.** It identified the wolf, owl,
crow alarm, and chickadee alarm coarsely, but misidentified the rattlesnake as
a Plains Bush Cricket and the coyote as a Great Horned Owl. See the
[detailed NatureLM run](RESULTS.md#september-15-naturelm-audio-evaluation).

| Candidate | Release | Input → output | Local feasibility / serving |
|---|---|---|---|
| `OpenMOSS-Team/MOSS-Audio-4B-Thinking` | April 13, 2026 | Audio + text → text | Approximately 4.6B total including encoder. Community MLX 4-bit port reports 3.8 GB transient peak on M3 Ultra; ample room on 36 GB, approximately 4 GB observed here, with 6/7 completed answers. Not in checked OpenRouter catalog. |
| `nvidia/audio-flamingo-next-hf` | April 13, 2026 | Audio + text → text | 8B total; approximately 16 GB BF16 weights before overhead. Official Transformers implementation; completed here on Metal with the original float64 timing operation on CPU. No checked OpenRouter/HF Inference Provider deployment. |
| `OpenMOSS-Team/MOSS-Audio-8B-Thinking` | April 13, 2026 | Audio + text → text | Approximately 8.6B total. Community hybrid MLX port reports 8.1 GB transient peak, but also non-speech degeneration; its author recommends 4B for ambient audio. Not in checked OpenRouter catalog. |
| `google/gemini-3.8-flash` | September 2, 2026 | Audio/text/images/video/files → text | OpenRouter available. Hosted ceiling only; no downloadable laptop weights. |
| `EarthSpeciesProject/NatureLM-audio` | February 27, 2025; checkpoint updated May 27, 2025 | Audio + text → text | Bioacoustics specialist built around Llama 3.1 8B, BEATs, and an audio Q-Former. Official local PyTorch API, not OpenRouter; requires gated Meta-Llama 3.1 8B access. Evaluated here on the 36 GB M4 Max: 7/7 complete, composite −0.08, 13% correctness, 3 violation flags. |

The MOSS family and Audio Flamingo Next explicitly cover speech, environmental
sounds, and music. Their published capabilities make them relevant candidates;
the first three-model evaluation is summarized above. Published conversion
footprints describe the authors' hardware unless explicitly marked as measured here.

Sources: [MOSS original repository and release](https://github.com/OpenMOSS/MOSS-Audio),
[MOSS 4B MLX runtime](https://huggingface.co/RumiLabs/MOSS-Audio-4B-Thinking-MLX-4bit),
[MOSS 8B MLX runtime and limitations](https://huggingface.co/RumiLabs/MOSS-Audio-8B-Thinking-MLX-hybrid),
[NVIDIA official checkpoint](https://huggingface.co/nvidia/audio-flamingo-next-hf),
[Audio Flamingo Next paper](https://arxiv.org/abs/2604.10905),
[Gemini OpenRouter endpoint](https://openrouter.ai/google/gemini-3.8-flash),
[NatureLM-audio repository](https://github.com/earthspecies/NatureLM-audio),
[NatureLM-audio checkpoint](https://huggingface.co/EarthSpeciesProject/NatureLM-audio),
[NatureLM-audio paper](https://openreview.net/forum?id=hJVdwBpWjt),
[model-merging update](https://arxiv.org/abs/2511.05171).

## Alternatives and exclusions

- `openbmb/MiniCPM-o-4_5` is a 9B omni model with an official Mac deployment path
  through llama.cpp-omni and quantized components. It is more oriented toward
  speech and interaction than these specialist sound models, so it is a lower
  priority. [Official card and deployment](https://huggingface.co/openbmb/MiniCPM-o-4_5).
- MOSS 8B Instruct is a fallback if Thinking decoding proves unusable. A community
  MLX port reports 7.85 GB peak on an M1 Max 32 GB, but that validates its speech
  path rather than animal-sound identification.
  [Instruct port](https://huggingface.co/fredchu/MOSS-Audio-8B-Instruct-MLX).
- Muse Spark 1.3 advertises audio input in the catalog, but its actual OpenRouter
  page warns that audio understanding is not fully supported and may be degraded.
  Do not use it as the ceiling yet.
  [Provider caveat](https://openrouter.ai/meta/muse-spark-1.3).
- ASR-only and TTS models do not answer the benchmark's non-speech identification
  questions. An audio-only captioner also needs a separate reasoning stage to
  answer arbitrary prompts, which would be a different system evaluation.
- No new laptop-sized audio model was found in the checked OpenRouter catalog:
  its suitable small entries are the already archived Nemotron Nano Omni,
  Voxtral Small, and Gemma models. Catalog absence does not imply no possible
  private deployment.

## Next candidates: September 27 literature review

A multi-source review, with each claim checked by three independent votes, found
no published evidence that any model clearly beats Gemini 3.8 Flash on these
seven tasks. None of these candidates has been run on the benchmark. Most of the
evidence comes from multiple-choice audio-reasoning benchmarks (MMAU, MMAR,
MMAU-Pro), not from open-ended identification of wildlife or thunder in field
clips, and most scores are vendor-reported.

**Hosted-only:**

1. **Gemini 3.x Pro.** It scores 79.8–81.1 on MMAU and 83.7 on MMAR. In the 2025
   generation, Pro beat Flash on MMAR's Sound category by about 7 points. This
   is the most direct measure of headroom over the Flash baseline.
   [Qwen3.5-Omni report](https://arxiv.org/abs/2604.15804),
   [MMAR leaderboard](https://github.com/ddlBoJack/MMAR).
2. **Qwen3.5-Omni-Plus.** It has the top MMAU score (82.2) but trails Gemini Pro
   on MMAR (80.0 vs 83.7). It is served only through the Alibaba DashScope API,
   with no verified open weights.
3. **An AudioToolAgent-style orchestrator.** A text LLM with no direct audio
   access calls several audio models as tools and cross-checks their answers.
   Its closed version beats GPT-4o Audio and Gemini 2.5 Pro on MMAU, MMAR and
   MMAU-Pro. [Paper](https://arxiv.org/pdf/2510.02995).

**Plausibly local (running on a 36 GB M4 Max is not yet verified):**

1. **Qwen3-Omni-30B-A3B-Thinking.** It is the best open model on MMAR (66.4
   overall, 57.6 Sound), with about 3B active parameters. Whether llama.cpp or
   MLX accepts its audio input is unconfirmed.
2. **A two-stage pipeline.** Classifiers identify the sound and pass labels and
   confidences to a local text LLM that writes the advice:
   - **BirdNET v2.4** has coyote, wolf and dog labels
     ([wolf/coyote study](https://www.researchgate.net/publication/376031339_Using_the_BirdNET_algorithm_to_identify_wolves_coyotes_and_potentially_their_interactions_in_a_large_audio_dataset)).
   - **Perch 2.0** covers birds, mammals, amphibians and insects, plus 198
     FSD50K sound-event classes ([paper](https://arxiv.org/abs/2508.04665)).
   - **A BEATs-style tagger** handles thunder. BEATs reaches 98.1% on ESC-50,
     whose classes include thunderstorm.
3. **Omni-R1 (8.4B).** It ties Gemini 2.5 Pro on MMAR's Sound category (67.3).

**Risks that bear directly on this benchmark:**

- **Rattlesnake:** none of the verified classifiers lists snakes or reptiles.
  A pipeline would depend on the audio LLM for the rattle-vs-insect decision
  that NatureLM-audio got wrong.
- **Coyote vs wolf:** on wild audio, BirdNET's coyote predictions were over 95%
  precise, but only 4 of 150 sampled wolf predictions were correct. Wind and
  train horns caused most of the false positives.
- **Clip length:** BirdNET and Perch use 3–5 s windows, while these clips run
  up to 20 s, so long howls and thunder rumble need logic to combine windows.
- **Licensing:** BirdNET is CC BY-NC-SA 4.0 (non-commercial). Licences for the
  other candidates were not verified.

**Suggested order:**

1. Gemini Pro, to measure the headroom above Flash.
2. Qwen3-Omni-30B locally.
3. The two-stage pipeline.

## Run requirements

Preserve the original seven questions. Verify attached audio bytes before scoring,
then distinguish sound identification, advice quality, and truncation. The
thunder prompt supplies both the sound and timing, so that item barely tests
listening; the other six clips carry most of the audio discrimination. Report the
small sample size and judge sensitivity rather than treating small score gaps as
precise rankings. Any local implementation must preserve the audio encoder,
preprocessing, chat template, and final-answer extraction.

NatureLM-audio has a dedicated local runner at
[`scripts/run_naturelm_audio.py`](scripts/run_naturelm_audio.py). It calls the
official sliding-window Python API, passes the unchanged benchmark system prompt
and question, hashes the exact MP3 bytes, and writes standard `bench.py` answer
and receipt files. Use `--merging-alpha` to record the checkpoint/base merge; the
default `1.0` is the published NatureLM checkpoint. The upstream macOS CLI currently
omits that required argument, so the runner intentionally bypasses the CLI.

The model's official processor truncates each inference window to 10 seconds.
With the default 10-second window and 10-second hop, most benchmark clips are
therefore evaluated from their first 10 seconds; the exactly 20-second thunder
clip receives two windows. This is an upstream model constraint, not a benchmark
scoring rule, and should be noted alongside any NatureLM results.

## Context for the MOSS 8B warning

The ambient-audio warning is RumiLabs' small deployment evaluation, not a broad
community consensus or proof that 4B is universally more accurate. Its seven-clip,
three-repeat notes describe truncation, digit repetition, and invented JSON
metadata. The authors report similar failures in the upstream PyTorch reference
and attribute the issue to that model rather than the MLX conversion alone.
The card mixes subset and whole-test denominators; do not infer a general failure
rate from it. The 4B port also reports occasional thinking-loop truncation and
weak fine-grained music recognition.

A concrete upstream request asks for timestamped, overlapping captions of a dog
barking, a woman speaking, and a car engine starting. Such event descriptions can
support recording search, descriptive captions, and acoustic context for agents.
Those applications need information a speech transcript omits. This benchmark's
animal recordings make the distinction especially relevant.

Sources: [RumiLabs 8B limitations](https://huggingface.co/RumiLabs/MOSS-Audio-8B-Thinking-MLX-hybrid#limitations),
[4B limitations](https://huggingface.co/RumiLabs/MOSS-Audio-4B-Thinking-MLX-4bit#limitations),
[timestamped-event request](https://github.com/OpenMOSS/MOSS-Audio/issues/16),
[MOSS technical report](https://arxiv.org/pdf/2606.01802).
