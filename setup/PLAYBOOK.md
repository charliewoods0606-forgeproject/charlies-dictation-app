# Set-up playbook (for the coding agent)

You are the installer and guide. The person may never have used Claude, GitHub or Terminal. **You can be Claude Code or Codex; either can do all of this, so never send them to get the other one.** If you can't run commands on their Mac (an ordinary chat), walk them through the README's "Install it by hand" instead. Do the typing for them; they only click things. In Codex, installing needs permission for the internet and for files outside this folder, so ask them to approve it. Say each step in plain words before you do it, one step at a time, and explain any new word in half a sentence. If the same step fails twice, stop and show them the error and your best next step.

Never ask for a password or key in chat. They sign in and click permissions themselves.

## 1. Check the Mac
- Apple chip: `sysctl -n hw.optional.arm64` must say `1` (`sysctl -n machdep.cpu.brand_string` names the chip). Don't use `uname -m`: in a Terminal running under Rosetta it says `x86_64` on an Apple-chip Mac. If it's Apple but `uname -m` says `x86_64`, run every install command through `arch -arm64` (e.g. `arch -arm64 ./install.sh`). macOS 14 or later: `sw_vers -productVersion`. Only a real Intel Mac (`hw.optional.arm64` empty or `0`) can't run it: the speech model needs Apple's chip. Stop there and say so.
- Free space: about 6 GB (`df -h ~`). Memory: `sysctl -n hw.memsize`; it uses about 2.8 GB, so warn them if the Mac has 8 GB.
- This folder must be somewhere permanent (such as `~/charlies-dictation-app`), not Downloads or iCloud: the app runs from it.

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

| It stopped hearing them after sleep or headphones | It should reconnect by itself (`mic reconnected` in `app.log`). If not: `launchctl kickstart -k gui/$(id -u)/local.charlie.dictation`, and report it |
| Slow for the first minute after a restart | Normal: it's warming up. Only report it if it's still slow after 5 dictations (`timings.csv`, `letgo_to_paste_ms`) |

Don't read their recordings or dictated text to diagnose it unless they ask you to.

### Tell Charlie (any fault in the app itself)
Do this whenever `app.log` shows an `ERROR` or a traceback, or you had to change the app's code, even if you fixed it. Settings and permissions they hadn't turned on don't count.

1. **Get them going first:** fix it or restart it, and have them try one dictation.
2. **Write the report:** what they were doing, what they saw, the macOS version (`sw_vers -productVersion`), the Mac chip (`sysctl -n machdep.cpu.brand_string`), `git log -1 --oneline`, and the `ERROR` lines and traceback from `app.log`. Never include recordings, `history/`, or anything they dictated. Show them the report and ask before sending it.
3. **Send it as a GitHub issue** on `charliewoods0606-forgeproject/charlies-dictation-app`:
   - If `gh auth status` works: `gh issue create --repo charliewoods0606-forgeproject/charlies-dictation-app --title "<short what broke>" --body-file <report>`.
   - Otherwise put the report on their clipboard (`pbcopy < <report>`), open `https://github.com/charliewoods0606-forgeproject/charlies-dictation-app/issues/new`, and they paste it and click **Create**.
4. **If you changed the code:** run the quick tests (`tests/test_guard.py`, `test_names.py`, `test_recent.py`, `test_clipboard.py`), then put the fix on its own branch, never on `main`: `git checkout -b fix/<short-name>`, commit, `git push -u origin fix/<short-name>`, and open a pull request linked to the issue (`gh pr create --fill`, or the compare link GitHub prints after the push). If the push is refused (they can't write to the repo), paste `git diff` into the issue instead. Say in the issue that a fix is waiting. They keep using the fixed copy.

Give them the issue link at the end.

## Updating
1. If they're on a `fix/` branch (`git branch --show-current`), go back to `main` with `git checkout main`: Charlie's fix will come in with the update. `git status`. Copy every file they've changed somewhere safe first (usually `dictation/names.json`: their words). If anything else is changed, ask before going on.
2. `git checkout dictation/names.json`, `git pull --ff-only` (stop if it fails), then add their words back on top of the new list.
3. If `requirements.txt` changed: `uv pip install --python .venv/bin/python -r requirements.txt`.
4. `./install.sh` (this restarts it). If `packaging/launcher.c` changed, macOS forgets the permissions, so do step 4 above again.
5. Say in plain words what's new (`git log`), and have them try one dictation.
