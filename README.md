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

**You need:**
- **A Mac with an Apple chip** (M1 or newer), on macOS 14 or later. Apple menu › About This Mac shows both. The hearing part is built for Apple chips and won't run on Intel Macs or Windows.
- **About 6 GB free.** The hearing model is 2.5 GB, the tidying model 1 GB, its code 1.1 GB, and the rest is breathing room.
- **Memory:** it uses about 2.8 GB while it runs. It was made on a 16 GB Mac.

### The easy way: let Claude do it

In the Claude desktop app, open **Code**, start a session in a new empty folder, and paste:

```text
Install https://github.com/charliewoods0606-forgeproject/charlies-wispr-flow
on this Mac. Follow "By hand" in its README, put it somewhere permanent, and
explain each step simply. Tell me before anything I need to click.
```

Claude types the commands for you. You only do the clicks in **Permissions** below.

### By hand

Use the Terminal app (Cmd + Space, type "Terminal"). Paste one line at a time and wait for each to finish.

```bash
xcode-select --install
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Those are Apple's tools and a Python installer. Then install [Ollama](https://ollama.com/download) (a free app that runs AI models on your own computer) and open it. Close Terminal, open it again, and paste:

```bash
git clone https://github.com/charliewoods0606-forgeproject/charlies-wispr-flow.git ~/charlies-wispr-flow
cd ~/charlies-wispr-flow
ollama pull qwen2.5:1.5b
./install.sh
```

Leave that folder where it is: the app runs from it. The first start downloads the hearing model, so give it a few minutes.

### Permissions: your clicks

In System Settings › Privacy & Security, turn on **Local Dictation** (its name on your Mac) under **Accessibility**. Allow **Microphone** when it asks. Then open Notes, hold **Fn**, say a sentence, let go.

**If something's off**

| What happens | Do this |
|---|---|
| Fn opens emojis or changes keyboard | System Settings › Keyboard › "Press 🌐 key to" › **Do Nothing** |
| Nothing happens on Fn | Also turn on Local Dictation under **Input Monitoring** |
| ◌ in the menu bar | It's still warming up |
| ⚠︎ in the menu bar | Click it: the first line says what to do |

### Getting the latest version

Updates don't arrive by themselves. Tell Claude "update my Wispr Flow to the latest version", or in Terminal:

```bash
cd ~/charlies-wispr-flow && git pull && ./install.sh
```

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
