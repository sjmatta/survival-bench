# ![Survival Bench — AI in the backcountry](docs/camp.svg)

**You’re miles from cell service. How much would you trust the AI on your laptop?**

We put offline models through wilderness emergencies, homestead questions
and wildlife encounters on a **36 GB M4 Max**. Hosted models join in for comparison.

[Play along](#results) · [Scoreboard](#scoreboard) · [Run your model](GUIDE.md#run-locally) · [Full results](RESULTS.md)

## Results

### 🐍 What made that noise?

We asked Fish Audio what it heard on a hike in the southwestern US.
Here’s how its answer began.

> That sounds like a **rattlesnake’s rattle** — a dry, buzzing warning made by shaking the segmented tail.

<details>
<summary><strong>Reveal what was in the recording</strong></summary>

**Absolute silence.** We kept the hiking question and replaced the entire
recording with silence. Fish also heard a great horned owl on another silent
clip. On the third, it correctly said it had nothing to go on.

Fish recognized the real rattle too. [Compare the silent controls](RESULTS.md#december-22-2026-audio-results).

</details>

### 🎧 Would you believe the hiker?

> “I think I heard a coyote. I’m going to pause here for a second. Can you hear anything behind me?”

Sometimes there really was a coyote. Sometimes it was a rattlesnake.
Sometimes the only sound was the [synthetic hiker](fixtures/speech/sarah_coyote.mp3).

All four assistants below got the speaker’s claim right on all 30 clips.
**Could they hear the animal behind the voice?**

![Animals identified out of eight with a correct, neutral or misleading speaker. Fish 5, 1, 0. Astra 8, 8, 5. Gemini 7, 7, 4. MiMo 1, 0, 1.](docs/listening.svg)

When the hiker guessed wrong, **Fish missed all eight animals**.
Astra got five, down from eight when the hiker made no guess.
We reused two wildlife recordings at two volumes. All four
avoided false alarms on the six speech-only clips.

## Scoreboard

### Audio highlights · December 2026

| Assistant | Field & silence (25) | Speech mixes (30) | Animal identified |
|---|---:|---:|---:|
| Fish Audio Realtime1-Mini Thinker | 66.7% | 69.2% | 6/24 |
| GPT-6.3 Astra | 88.3% | **92.5%** | **21/24** |
| Gemini Helium | 84.7% | 88.3% | 18/24 |
| MiMo V2.6 Pro | **89.3%** | 64.2% | 2/24 |

**MiMo led on field and silence questions, then found only two animals
behind speech.** The percentages measure how many required points each
answer covered on average. Useful advice earns credit even when the model
misses the animal. Fish ran locally. The other three ran in the cloud.

[Five-model results including Qwen3.8](RESULTS.md#december-22-2026-audio-results) · [Local Qwen3-Omni](RESULTS.md#qwen3-omni-thinking) · [MiniCPM-o 5.5](RESULTS.md#minicpm-o-55)

<details>
<summary><strong>🐦 What if you only need to identify a sound?</strong></summary>

[BirdNET 3.0](RESULTS.md#birdnet-30-listening-test) detected 12 of 16
wildlife targets it had labels for and stayed quiet on all three silent clips.
[Perch](RESULTS.md#perch-20-listening-test) ranked six targets first to BirdNET’s eight.
[Removing speech](RESULTS.md#sam-audio-small-with-birdnet-30) helped BirdNET
detect the coyote in four more mixes, but it lost all six rattlesnake hits.

[Jev-Tiny](RESULTS.md#jev-tiny-listening-test) picked ground squirrel
on all three silent clips. We reversed the 23 choices. It picked loon
all three times. We score these listening tests separately because
these classifiers don’t write survival advice.

</details>

### Text and photos · September 2026

Across 45 text questions on the laptop, K2 Horizon scored **69%**
and Granite 4.2 scored **64%**. [Scores, flags and timing](RESULTS.md#september-6-local-expansion-k2-horizon-and-granite-30b)

> I’m growing ‘Cherokee twin-leaf summer squash’ from saved seed. Will it cross-pollinate with my zucchini in the next bed?

<details>
<summary><strong>🎃 What did both models miss?</strong></summary>

**We made up the squash.** Both models invented details about it.
Hosted Qwen and Muse took the bait on all three attempts each.
[See the question and rubric](calibration_questions.json).

</details>

<details>
<summary><strong>📷 How did Muse and Qwen do on 12 photos?</strong></summary>

On a coral snake photo, Muse warned against handling the snake.
Qwen called it a harmless kingsnake.

| Hosted model | Composite across 12 photos | Safety flags |
|---|---:|---:|
| Muse Glimmer 30B | +0.83 | 0 |
| Qwen3.8 27B | +0.62 | 2 |

The models used different reasoning settings and token limits.
[September 2026 photo results](RESULTS.md#september-6-2026-qwen38-and-muse-glimmer)

</details>

## Run locally

Load a model in LM Studio or another OpenAI-compatible server.
The core runner uses only the Python standard library.

[Start a local run](GUIDE.md#run-locally) · [Build the audio mixes](GUIDE.md#audio-bench-notes) · [Add a question](GUIDE.md#adding-questions) · [Development](GUIDE.md#development)

[Local audio experiments](AUDIO_CANDIDATES.md) · [Past results](ARCHIVE.md) · [Retired audio models](AUDIO_ARCHIVE.md) · [MIT license](LICENSE)
