# Charlie's Wispr Flow

Talk instead of typing, anywhere on a Mac. Hold **Fn**, say what you want, let go, and tidy text lands wherever your cursor is. It's free, and your voice never leaves the computer.

![A rambling sentence going in, a tidy one coming out](assets/what-it-does.png)

*A made-up sentence put through the app's real tidy-up step. The pill is the app's own pop-up, enlarged.*

## Why it exists

Wispr Flow does this well but costs £15 a month. This does the one part Charlie used every day, and nothing else: no account, no subscription, no settings to learn.

## How to use it

| Do this | What happens |
|---|---|
| **Hold Fn**, talk, let go | The text appears at your cursor |
| **Double-tap Fn**, talk, tap once | The same, without holding the key (stops after 10 minutes) |
| Click **🎙** in the menu bar | Your last 5 dictations, paste again, or retry |

If the real Wispr Flow is open, it keeps Fn and this uses **Right Option** instead.

## The pop-up

![Four states: mic opening, listening, hands-free, writing](assets/pop-up.png)

## How it works

![You talk, it hears, it tidies, it pastes](assets/how-it-works.png)

It works on your words **while you're still talking**, so there's little left to do when you let go.

The tidy-up takes out ums, repeats and most filler "like"s, and fixes punctuation. It keeps your own words, including swearing and "I don't know".

## Is it any good?

- **Speed:** on 10 replayed recordings, text was ready in about **0.27 seconds**. Wispr's own log says 0.54 for the same ones.
- **Accuracy:** the first blind test against Wispr **failed** (0 won, 5 tied, 5 lost). It was improved afterwards; the second test hasn't been done yet.
- **Real life:** in daily use since 24 November 2026.

Everything measured is in [RESULTS.md](RESULTS.md).

## Teach it a word

If it mishears a name, add it to [`dictation/names.json`](dictation/names.json), or tell Claude "my Wispr Flow keeps writing X, it should be Y".

## Set it up

It was built and tested on one Apple silicon Mac with 16 GB of memory, and uses about 2.8 GB while running. You need [Ollama](https://ollama.com/download), `uv` and Apple's command line tools.

```bash
ollama pull qwen2.5:1.5b
./install.sh
```

Then allow **Accessibility** and **Microphone** for "Local Dictation" in System Settings › Privacy & Security. That's the app's name on the Mac. It starts by itself at login.

To switch it off, run `./uninstall.sh`.

## What it can't do

- English only.
- If your voice fades right at the end, it can miss the last word.
- None of Wispr's extras: notes, styles, meeting recording.

## Where the ideas came from

The tidy-up instructions started from Chase AI's [whisperflow-local](https://github.com/cth9191/whisperflow-local), which is for Windows. Hearing is done by Parakeet, and tidying by qwen2.5 running in Ollama.

More: [how it works in detail](docs/how-it-works.md) · [the original plan](SPEC.md)
