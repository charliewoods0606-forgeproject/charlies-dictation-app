# Results (24-25 Nov 2026)

## Real use (24 Nov 20:15 to 25 Nov 03:01, Fn, live microphone)

112 logged dictations: letting go to paste, median **0.42 s**, 9 in 10 under 0.71 s, slowest 1.19 s.

| Length | Count | Median | Slowest |
|---|---|---|---|
| under 15 s | 27 | 0.31 s | 0.85 s |
| 15 to 60 s | 43 | 0.48 s | 1.19 s |
| over 60 s | 41 | 0.49 s | 0.79 s |

One more, 18 minutes long (2,279 words), pasted in 0.52 s. The 10-minute hands-free limit of the time never fired in the log (raised to 30 minutes on 26 Nov); cause unknown (the key held down or a missed release would also explain it). No errors or warnings logged on 25 Nov. Charlie confirmed Fn pastes without opening the emoji picker. Not a side-by-side with Wispr. Still untested: the switch to Right Option with the real Wispr open, Ollama restarting mid-use, a full disk.

## Blind tests

- **Round 1: failed.** 0 won, 5 tied, 5 lost (needs 7 won or tied). Speech was cut into pieces as short as 2.5 s and misheard; false starts were left in.
- **Round 2:** 10 new clips, made but never judged; Charlie moved on to real use.

## Round 2 (current version)

Recent speech is heard again as a whole at each pause; rules drop half-words, immediate repeats and filler "like"; tidy-up cutoff is 0.4 s after letting go. "I don't know" is left in (Wispr keeps 87% of Charlie's).

| Batch (unused when run) | Ours median | Slowest | Wispr median | Faster | Heard differently from Wispr's raw text |
|---|---|---|---|---|---|
| 12 clips, 0.6 s cutoff | 353 ms | 619 ms | 343 ms | 7 of 12 | 3.9% |
| 13 clips, 0.4 s cutoff, "like" rule added | 278 ms | 553 ms | 415 ms | 11 of 13 | 4.1% |
| **10 blind-test clips, same version** | **271 ms** | **640 ms** | **542 ms** | **10 of 10** | not checked |

Round 1's version was quicker (128 ms) but misheard more. The "heard differently" figure treats Wispr's raw text as correct, which it isn't always. The "like" rule, checked on clips it wasn't tuned on: drops 77% of those Wispr dropped, and wrongly drops about 30% of the ones Wispr kept (35 of 117). An extra few words were added to the rule after that check.

**Memory:** speech about 1.6 GB (2.6 GB peak in one test), tidy-up model about 1.2 GB as reported by Ollama, held all the time. Hour-idle not re-run on this version.

# Round 1 (superseded)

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
| Real Fn, real microphone, paste into everyday apps | In daily use since 24 Nov; Charlie confirmed Fn 25 Nov |
