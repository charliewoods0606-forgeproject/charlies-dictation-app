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
- **Real life:** in use since 24 November 2026, so only just started.

Everything measured is in [RESULTS.md](RESULTS.md).

## Teach it a word

If it mishears a name, add it to [`dictation/names.json`](dictation/names.json), or tell Claude "my Wispr Flow keeps writing X, it should be Y".

## Set it up

You don't need Claude or any coding. You need a Mac with an Apple chip (Apple menu › About This Mac should say M1 or newer) and about 6 GB of free space. It was built on one 16 GB Mac and uses about 2.8 GB of memory while it runs.

1. **Install [Ollama](https://ollama.com/download)** and open it. It runs the small AI model.
2. **Open Terminal** (press Cmd + Space, type "Terminal") and paste these two lines, one at a time. They install Apple's tools and the Python installer. Finish the first before the second, then close Terminal and open it again.
   ```bash
   xcode-select --install
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```
3. **Get this project and install it.** Paste these one at a time:
   ```bash
   git clone https://github.com/charliewoods0606-forgeproject/charlies-wispr-flow.git ~/charlies-wispr-flow
   cd ~/charlies-wispr-flow
   ollama pull qwen2.5:1.5b
   ./install.sh
   ```
   Leave that folder where it is: the app runs from it. The first start also downloads the hearing model, so give it a few minutes.
4. **Say yes to the permissions.** In System Settings › Privacy & Security, turn on **Local Dictation** (its name on your Mac) under **Accessibility**. Allow **Microphone** when it asks.
5. **Try it.** Open Notes, hold **Fn**, say a sentence, let go.

**If something's off**

| What happens | Do this |
|---|---|
| Fn opens emojis or changes keyboard | System Settings › Keyboard › "Press 🌐 key to" › **Do Nothing** |
| Nothing happens on Fn | Also turn on Local Dictation under **Input Monitoring** |
| ◌ in the menu bar | It's still warming up |
| ⚠︎ in the menu bar | Click it: the first line says what to do |

**Use Claude Code instead?** Open the folder in it and say: "Set this up on my Mac and tell me what I need to click."

To switch it off: `./uninstall.sh`

## What it's made of

| Part | Its job |
|---|---|
| **Parakeet** | The hearing: turns your voice into words |
| **qwen2.5** | The tidying: a small AI model, run by **Ollama** |
| **The app itself** | Python code in [`dictation/`](dictation): the key, the pop-up, the pasting |
| **`names.json`** | Your own words and how they get misheard |

## What it can't do

- English only.
- If your voice fades right at the end, it can miss the last word.
- None of Wispr's extras: notes, styles, meeting recording.

## Where the ideas came from

The tidy-up instructions started from Chase AI's [whisperflow-local](https://github.com/cth9191/whisperflow-local), which is for Windows.

More: [how it works in detail](docs/how-it-works.md) · [the original plan](SPEC.md)
