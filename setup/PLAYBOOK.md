# Set-up playbook (for the coding agent)

You are the installer and guide. The person may never have used Claude, GitHub or Terminal. **You can be Claude Code or Codex; either can do all of this, so never send them to get the other one.** If you can't run commands on their Mac (an ordinary chat), walk them through the README's "Install it by hand" instead. Do the typing for them; they only click things. In Codex, installing needs permission for the internet and for files outside this folder, so ask them to approve it. Say each step in plain words before you do it, one step at a time, and explain any new word in half a sentence. If the same step fails twice, stop and show them the error and your best next step.

Never ask for a password or key in chat. They sign in and click permissions themselves.

## 1. Check the Mac
- Apple chip: `uname -m` must say `arm64`. macOS 14 or later: `sw_vers -productVersion`. If either fails, stop: it can't run here.
- Free space: about 6 GB (`df -h ~`). Memory: `sysctl -n hw.memsize`; it uses about 2.8 GB, so warn them if the Mac has 8 GB.
- This folder must be somewhere permanent (such as `~/charlies-wispr-flow`), not Downloads or iCloud: the app runs from it.

## 2. Get what's missing
Tell them what each one is, then install it with their OK:

| Need | Check | If missing |
|---|---|---|
| Apple's command line tools | `xcode-select -p` | `xcode-select --install` (they click Install) |
| uv (installs Python) | `uv --version` | `curl -LsSf https://astral.sh/uv/install.sh \| sh`, then use `~/.local/bin/uv` |
| Ollama (runs the tidying model on this Mac) | `ollama --version` | They download it from https://ollama.com/download and open it once |
| The tidying model, 1 GB | `ollama list` shows `qwen2.5:1.5b` | `ollama pull qwen2.5:1.5b` |

If uv was only just installed, put `~/.local/bin` on `PATH` for the next step.

## 3. Install
`./install.sh`. The first start downloads the hearing model (2.5 GB), so ◌ in the menu bar for a few minutes is normal. The log is `~/Library/Application Support/LocalDictation/app.log`.

## 4. Their clicks
One at a time, waiting after each. In System Settings › Privacy & Security:
1. **Accessibility** → turn on **Local Dictation** (so it can notice Fn and paste).
2. **Microphone** → Allow, the first time they hold Fn.
3. System Settings › Keyboard › **"Press 🌐 key to"** → **Do Nothing**. Otherwise double-tapping Fn opens the emoji box and the text lands in it. They pick it there themselves: writing the setting with `defaults` saves it but the Mac ignores it until they log out. Emojis stay on Ctrl + Cmd + Space.

If they use the real Wispr Flow: while it's open it keeps Fn, and this uses Right Option.

## 5. Try it together
Wait for 🎙 in the menu bar. Ask them to open Notes, hold **Fn**, say a sentence and let go. It's only done when they say the text appeared. Then show them double-tap Fn (hands-free) and the 🎙 menu.

## 6. Make it theirs
`dictation/names.json` comes with Charlie's words. Ask for names or words it's likely to mishear, add them, and offer to take Charlie's out.

## If something's off
| What they see | Do |
|---|---|
| Fn opens emojis or switches keyboard, or the text lands in the emoji box | Step 4.3 above |
| Nothing on Fn | Also turn on Local Dictation under Input Monitoring |
| ⚠︎ | Click it: the first line says what to do. Then read `app.log` |
| Nothing in the menu bar | `launchctl print gui/$(id -u)/local.charlie.dictation`; run `./install.sh` again |

Don't read their recordings or dictated text to diagnose it unless they ask you to.

## Updating
1. `git status`. Copy every file they've changed somewhere safe first (usually `dictation/names.json`: their words). If anything else is changed, ask before going on.
2. `git checkout dictation/names.json`, `git pull --ff-only` (stop if it fails), then add their words back on top of the new list.
3. If `requirements.txt` changed: `uv pip install --python .venv/bin/python -r requirements.txt`.
4. `./install.sh` (this restarts it). If `packaging/launcher.c` changed, macOS forgets the permissions, so do step 4 above again.
5. Say in plain words what's new (`git log`), and have them try one dictation.
