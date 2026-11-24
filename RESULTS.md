# Results (24 Nov 2026)

## Speed: letting go to text ready

Wispr's figures are its own logged `e2eLatency` (256 dictations: median 442 ms, 90th percentile 762 ms). It wasn't timed with an outside stopwatch, so exactly what it counts is unknown. Ours replays Wispr's saved recordings at real speed and times end-of-audio to text ready. It leaves out the microphone, Fn and the paste.

| Batch (none used for tuning beforehand) | Ours median | Ours slowest | Wispr median | Faster |
|---|---|---|---|---|
| 11 clips, before the word check (stopped early) | - | 1790 ms | - | 10 of 11 |
| 20 clips, with word check, cutoff after speech-to-text | 295 ms | 1299 ms | 468 ms | 16 of 20 |
| **10 clips, final version (the blind-test clips)** | **128 ms** | **402 ms** | **423 ms** | **10 of 10** |

The cutoff change came from the 20-clip batch. Earlier figures (0.17-0.21 s) came from 12 clips that were re-timed while tuning; don't rely on them. 10 final clips is a small sample. Results near 0 ms are clips with a pause before the end.

**After an hour idle:** 499 ms, against 425 ms fresh (same 9.6 s clip, one run each). Measured before the word check and cutoff were added; the keep-warm code hasn't changed since.

**In the running app** (test mode): see `timings.csv`.

## Words

Across the 20-clip batch, comparing tidied text with the raw speech text: one difference outside fillers and repeats ("th they're", a stutter), nothing added. This says nothing about words the speech model itself mishears. It does mishear some, e.g. "Care of Joggers" for "pair of joggers". Before the word check, tidy-up dropped and invented phrases.

## Model choices

- **Speech: Parakeet v2 (MLX).** Usually faster than Whisper large-v3-turbo on 8 clips, not always (on 34-36 s clips they were about level, and one 148 s clip fed whole took 27 s, which is why audio is cut into pieces).
- **Tidy-up: qwen2.5:1.5b.** Judged by eye on about 14 blocks. 0.5b barely tidied; llama3.2 3B was about twice as slow. llama3.2:1b and gemma3:1b were rejected with the first prompt only.

## Safety checks

| Check | Result |
|---|---|
| Forced failure keeps audio, pastes nothing, retry works | Pass (real app, test mode, text written to a file) |
| Copy made mid-paste is kept | Pass (private clipboard) |
| Image on clipboard survives | Pass (private clipboard) |
| Word check | 16 of 16 cases |
| Ollama restart / model dropped mid-use; full disk | **Not tested** (code exists; a dropped model is noticed within 4 minutes) |
| Real Fn, real microphone, paste into everyday apps | **Not tested**: needs permissions |
