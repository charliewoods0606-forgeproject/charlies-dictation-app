# Charlie's Wispr Flow

Talk instead of typing, anywhere on a Mac. Hold **Fn**, say what you want, let go, and tidy text lands wherever your cursor is. It's free, and your voice never leaves the computer.

![A rambling sentence going in, a tidy one coming out](assets/what-it-does.png)

*A made-up sentence put through the app's real tidy-up step. The pill is the app's own pop-up, enlarged.*

## Why it exists

Wispr Flow does this well but costs £15 a month. This does the one part Charlie used every day, and nothing else: no account, no subscription, no settings to learn.

## Install it

Use whichever you have: the **Code** tab in the Claude desktop app, or **Codex**, ChatGPT's coding app. Paste this:

```text
Clone https://github.com/charliewoods0606-forgeproject/charlies-wispr-flow into ~/charlies-wispr-flow and set it up for me. If GitHub needs me to sign in, walk me through it.
```

It does the rest, and stops when it needs you:

1. **Checks your Mac** and helps install anything missing.
2. **Installs the app** and waits while it warms up.
3. **Tells you the two permissions to click.**
4. **Tries it with you**, then asks for names it should know how to spell.

**You need** a Mac with an Apple chip (M1 or newer) on macOS 14 or later, about 6 GB free, and either Claude or Codex. Not both. The ordinary ChatGPT chat can't install things, so use the by-hand steps there. This page is private, so you also need a free GitHub account that Charlie has invited.

<details>
<summary><b>Install it by hand instead</b></summary>

Install [Ollama](https://ollama.com/download) (a free app that runs AI models on your own computer) and open it. Then, in the Terminal app, paste one line at a time and wait for each to finish:

```bash
xcode-select --install
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Close Terminal, open it again, and paste:

```bash
git clone https://github.com/charliewoods0606-forgeproject/charlies-wispr-flow.git ~/charlies-wispr-flow
cd ~/charlies-wispr-flow
ollama pull qwen2.5:1.5b
./install.sh
```

In System Settings › Privacy & Security, turn on **Local Dictation** (its name on your Mac) under **Accessibility**, and allow **Microphone** when it asks.

</details>

### Updating

Updates don't arrive by themselves. Open that folder in Claude or Codex and say **"update it"**.

## How to use it

| Do this | What happens |
|---|---|
| **Hold Fn**, talk, let go | The text appears at your cursor |
| **Double-tap Fn**, talk, tap once | The same, without holding the key (stops after 30 minutes) |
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
- **Real life:** in use since 24 November 2026, so only just started.

Everything measured is in [RESULTS.md](RESULTS.md).

## Teach it a word

If it mishears a name, add it to [`dictation/names.json`](dictation/names.json), or tell Claude or Codex "my Wispr Flow keeps writing X, it should be Y".

## If something's off

| What happens | Do this |
|---|---|
| Fn opens emojis, or text lands in the emoji box | System Settings › Keyboard › "Press 🌐 key to" › **Do Nothing** |
| Nothing happens on Fn | Also turn on Local Dictation under **Input Monitoring** |
| ◌ in the menu bar | It's still warming up |
| ⚠︎ in the menu bar | Click it: the first line says what to do |
| Anything else, or it stopped working | Open this folder in Claude or Codex and say **"it's broken"**. It works out what's wrong, gets it going again, and sends Charlie a short report (never your recordings or anything you said). You check the report before it goes |

To switch it off: `./uninstall.sh`

## What it's made of

| Part | Its job |
|---|---|
| **Parakeet** | The hearing: turns your voice into words |
| **qwen2.5** | The tidying: a small AI model |
| **Ollama** | The engine that runs the tidying model on your Mac, instead of on a company's computers |
| **The app itself** | Python code in [`dictation/`](dictation): the key, the pop-up, the pasting |
| **`names.json`** | Your own words and how they get misheard |

## What it can't do

- English only.
- If your voice fades right at the end, it can miss the last word.
- None of Wispr's extras: notes, styles, meeting recording.

## Where the ideas came from

The tidy-up instructions started from Chase AI's [whisperflow-local](https://github.com/cth9191/whisperflow-local), which is for Windows.

More: [how it works in detail](docs/how-it-works.md) · [the original plan](SPEC.md)
