# Local Dictation

A free stand-in for Wispr Flow that runs entirely on your Mac. Hold **Fn**, talk, let go: tidied text lands wherever your cursor is. Nothing leaves the Mac.

## What it's like

- **Speed:** on 10 recordings it had never seen, text was ready a median of **0.13 s** after letting go (slowest 0.40 s); Wispr's own log says 0.42 s for the same ones. An earlier batch of 20 had two slow ones (1.3 s and 0.84 s), which led to the 0.6 s cutoff now in place. These are replays of saved recordings: your real Fn key, microphone and everyday apps aren't timed yet. See [RESULTS.md](RESULTS.md).
- **How it's that fast:** while you're still talking, it turns each finished stretch into text and tidies it. When you let go, only the last few words are left to do. Nothing appears on screen until you let go, so you never watch it rewrite things mid-sentence.
- **Tidy-up:** it takes out ums and repeats, fixes punctuation, writes numbers as digits when it's sure, and turns "fire emoji" into 🔥. A word check undoes anything else it changes, so it can't quietly drop or invent words. The price: it tidies less boldly than Wispr, so rambly false starts mostly stay in.
- **Clipboard:** it borrows your clipboard and puts back whatever was on it, images too. If you copy something in the half-second after a paste, your new copy wins.

## The menu bar

| Icon | Means |
|---|---|
| ◦ | Ready: hold Fn and talk |
| ● | Listening |
| ◐ | Writing |
| ◌ | Warming up (just after login) |
| ⚠︎ | Something needs you. Click it: the first line says what to do |

The menu has:
- **Paste last text again**
- **Retry last recording**: if speech-to-text ever fails, your recording is kept so nothing is lost
- **Tidy-up**: on/off. Off pastes exactly what was heard.
- **Open recordings folder**: the last 20 recordings and their texts
- **Quit**

## Switching it on (your clicks)

1. **Quit Wispr Flow first.** Both apps use Fn, and only one should listen at a time.
2. In Terminal, run:
   ```bash
   ~/Projects/_apps/local-dictation/install.sh
   ```
3. macOS will ask for two permissions. Both are in **System Settings › Privacy & Security**:
   - **Accessibility**: turn on **Local Dictation**. This lets it notice Fn and paste.
   - **Microphone**: click **Allow** the first time you hold Fn.
   - If holding Fn does nothing even with both on, also turn on Local Dictation under **Input Monitoring**.
4. If holding Fn opens the emoji picker or switches keyboard language: go to System Settings › Keyboard and set **"Press 🌐 key to"** to **Do Nothing**. Wispr may have done this already.

It starts by itself every time you log in.

## Testing alongside Wispr

The talk key is set to **Right Option** for now, so Wispr can stay open on Fn. Start it by opening **Local Dictation** in your home folder's Applications folder; this doesn't make it start at login. To use Fn instead, change `right_option` to `fn` in `config.json` and reopen it (quit Wispr first).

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
- Wispr's other features (scratch pad, styles, dictionary, meeting notes, the Claude connection) aren't included, as agreed in [SPEC.md](SPEC.md).
