# How it works: the details

Moved here from the front page on 24 Nov 2026, so the [README](../README.md) stays short.

A free stand-in for Wispr Flow that runs entirely on your Mac. Hold **Fn**, talk, let go: tidied text lands wherever your cursor is. Nothing leaves the Mac.

## What it's like

- **Speed:** on 10 recordings it had never seen, text was ready a median of **0.27 s** after letting go (slowest 0.64 s); Wispr's own log says 0.54 s for the same ones. These are replays: your real key, microphone and apps aren't timed yet. See [RESULTS.md](../RESULTS.md).
- **How it's that fast:** while you talk, it keeps re-hearing the last stretch and tidying it. Nothing appears on screen until you let go.
- **Tidy-up:** it takes out ums, half-words, repeats and most filler "like"s, fixes punctuation, and writes numbers as digits when it's sure. "I don't know"s and changes of mind stay in. A word check undoes anything else the tidy-up model changes.
- **Memory:** it holds about 2.8 GB all the time.
- **Clipboard:** it borrows your clipboard and puts back whatever was on it, images too. If you copy something in the half-second after a paste, your new copy wins.

## Hands-free

Double-tap the talk key and let go: the bars turn amber and it keeps listening. Tap once to finish and paste. It stops by itself after 30 minutes.

## The pop-up

A small dark pill at the bottom of the screen: flat dots while the mic opens, moving bars once it hears you, a soft pulse while it writes. It's our own drawing, not Wispr's. Set `"popup": false` in `config.json` to hide it. **Start sound** in the menu turns the soft pop on or off (on for you now).

## Your words

`dictation/names.json` lists words it should write (DikDikDuds, CapCut...) and what it mishears them as. Tell Claude a new one, or edit the file; no restart needed.

## The menu bar

| Icon | Means |
|---|---|
| 🎙 | Ready: hold Fn and talk |
| ● | Listening |
| ◐ | Writing |
| ◌ | Warming up (just after login) |
| ⚠︎ | Something needs you. Click it: the first line says what to do |

The menu has:
- **Recent dictations**: the last 5. Click one to copy it, for when a paste goes missing
- **Paste last text again**
- **Retry last recording**: if speech-to-text ever fails, your recording is kept so nothing is lost
- **Tidy-up**: on/off. Off pastes exactly what was heard.
- **Open recordings folder**: the last 20 recordings and their texts
- **Quit**

## Switching it on (your clicks)

1. **Quit Wispr Flow** to use Fn (see Which key).
2. In Terminal, run:
   ```bash
   ~/Projects/_apps/local-dictation/install.sh
   ```
3. macOS will ask for two permissions. Both are in **System Settings › Privacy & Security**:
   - **Accessibility**: turn on **Local Dictation**. This lets it notice Fn and paste.
   - **Microphone**: click **Allow** the first time you hold Fn.
   - If holding Fn does nothing even with both on, also turn on Local Dictation under **Input Monitoring**.
4. Go to System Settings › Keyboard and set **"Press 🌐 key to"** to **Do Nothing**, or double-tapping Fn opens the emoji box and your text lands in it. Emojis are still on Ctrl + Cmd + Space.

It starts by itself every time you log in.

## Which key

**Fn** when Wispr Flow is closed. If Wispr is open, Fn stays Wispr's and this uses **Right Option** instead. It switches by itself within a couple of seconds. The menu's first line says which key is live.

## Going back to Wispr

Choose **Quit Local Dictation** from the menu and open Wispr Flow. To stop it starting at login as well:

```bash
~/Projects/_apps/local-dictation/uninstall.sh
```

## The blind test

Open `blind-test/index.html` (double-click it in Finder). It shows 10 things you really dictated with Wispr, each tidied by both tools, labelled only "A" and "B" in random order. Pick the better one or "Same" for each, then press **Show which was which**. The new tool needs to win or tie at least 7 of the 10.

These clips weren't used to tune the tool. Both tools worked from the same audio: Wispr's own saved copy.

## What it uses

- **Speech to text:** Parakeet TDT 0.6B v2, running on the Mac's graphics chip (MLX)
- **Tidy-up:** qwen2.5:1.5b in Ollama, kept loaded permanently, with a tiny keep-warm run every 4 minutes
- **Starting point:** the tidy-up instructions come from Chase's `whisperflow-local`. The spec said to use `PinW/whisper-key-local` stock first; that wasn't done. It was never run: this is a new Mac app borrowing its hotkey-and-paste idea, because PinW's engine (faster-whisper) has no Apple graphics support.
- **Your settings:** `~/Library/Application Support/LocalDictation/config.json`
- **Speed log:** `timings.csv` in the same folder, one line per dictation, so you can see the real-world speed during your week

## Known limits

- English only (Parakeet v2).
- If your voice fades to almost nothing at the very end, the last word can be missed. Wispr catches some of these.
- Wispr's other features (scratch pad, styles, dictionary, meeting notes, the Claude connection) aren't included, as agreed in [SPEC.md](../SPEC.md).

How it got made and what to reuse: [how it was made](how-it-was-made.md).
