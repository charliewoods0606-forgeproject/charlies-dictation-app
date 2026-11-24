# Local dictation: a free Wispr Flow replacement (spec, 24 Nov 2026)

## Purpose (Charlie's answers, 24 Nov)
- **What ships, when:** a free dictation tool on his Mac that replaces Wispr Flow (£15 a month). Wispr renews 5 Dec: cancel only after a week of real use with no going back; otherwise pay one more month.
- **Stop when:** it's "as good" as Wispr for the one thing he uses: hold a key, talk (long and rambly), let go, tidy text lands where the cursor is. Free: no $25 app, no subscription.
- **What he doesn't use (his words):** the Wispr app itself, scratch pad, transforms, style, snippets, dictionary, settings. The meeting note-taker is rare; Wispr's MCP with Claude is connected. All out of scope.

## What exists, and what we take
| What exists | What it does | Take / leave |
|---|---|---|
| `PinW/whisper-key-local` (`~/Projects/_library/chase-course-repos/`) | Mac + Windows, Python, menu bar, global hotkey, local Whisper, pastes at the cursor | **Take as the base**, used stock first. It has no tidy-up step: we add one |
| Chase's `whisperflow-local` (same folder) | Windows/NVIDIA clone: hotkey → faster-whisper → Ollama tidy-up → paste | **Take** his tidy-up prompt, "keep the model warm" setting and plan. Leave his code (CUDA, Windows) |
| VoiceInk | Mac app, local speech + tidy-up | Leave: $25, or free only by building with Xcode (not installed; 18 GB free disk is too tight) |
| Handy | Local speech to text | Leave: he tried it, "nowhere near as good"; tidy-up is experimental |
| His `transcribe` skill | Fast local transcription on this Mac | Shows the speed is there; reuse its model choice if it fits |

## How it behaves
- **Start:** runs at login from the menu bar, no window. Both models load and warm up at start and stay loaded with no time limit (Ollama `keep_alive: -1`, not Chase's 30 minutes). If Ollama restarts or drops the model, the app reloads it in the background and the menu bar says "warming up" until ready.
- **While working:** hold **Fn** (Wispr's key) and talk; a small dot shows it's listening. Let go (aim: text appears immediately, like Wispr): speech to text on the Mac (Whisper large-v3-turbo or Parakeet on Apple silicon, whichever wins the test), then a small local model in Ollama tidies it (fillers out, punctuation, paragraphs, his own words kept, nothing added), then it pastes where the cursor is.
- **Pasting:** the clipboard is borrowed, not trashed. Save everything on it (text, images, files), paste, then put it back only if nothing else has changed it since (macOS's clipboard change count), so a copy he makes in that half-second is kept.
- **End / when things break:** the recording is saved to disk the moment he lets go, before transcription. The raw text is saved before tidy-up. If transcription fails, the audio stays and the menu bar offers "retry last recording". If tidy-up fails or takes over ~3 s, the raw text is pasted instead. The last 20 recordings and texts are kept locally, then deleted oldest-first. If saving to disk fails, the menu bar says so. Nothing leaves the Mac.

## Hard limits (from his history)
Never nag, no pop-ups, no setup screens he must visit, never blocks typing, never loops. One hotkey. If something is wrong, a single menu-bar line says what to do.

## How we'll know it works
1. **Speed (the top priority):** "it should land as quickly as it possibly can. With Wispr Flow, it's actually immediate. That's why it's so good." (Charlie, 24 Nov). Measure Wispr's own time from letting go to text on the same clips, and match it or come within a hair; ~2 s is a failure, not a pass. Applies to a 30-second ramble and to the first dictation after an hour idle. Speed beats extras when choosing models and steps (e.g. transcribe while he's still talking, smallest tidy-up model that passes the blind test).
1b. **Safety checks:** a forced transcription failure keeps the audio and retries it; copying something mid-paste keeps the new copy; an image on the clipboard survives a dictation.
2. **Blind test:** 10 of his real dictations (recorded once, played into both tools) side by side, labels hidden. He picks; it must win or tie at least 7 of 10.
3. **Real week:** he uses it daily for a week with Wispr closed and doesn't go back. Then he cancels Wispr.

## Risks to check early
- A small local model (16 GB Mac) may tidy worse than Wispr's cloud models. If the blind test fails on tidy-up only, the choice of a bigger local model (slower) or a free cloud tier (text leaves the Mac) is his.
- Holding Fn may clash with macOS's own Fn / dictation / emoji settings; macOS needs Microphone and Accessibility permission (his click).
- Losing Wispr also loses its meeting notes and MCP. He rarely uses them; noted, not replaced.
