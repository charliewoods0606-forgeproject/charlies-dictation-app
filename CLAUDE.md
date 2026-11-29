# Charlie's dictation app: for the coding agent

A Mac dictation app ("Local Dictation" on the Mac). What it is: `README.md`. How it works: `docs/how-it-works.md`.

- **"Set it up" / "install it":** follow `setup/PLAYBOOK.md`. First check whether it's already installed (`launchctl print gui/$(id -u)/local.charlie.dictation`). If it is, don't set it up again; ask what they need.
- **"Update it":** the Updating part of the playbook.
- **"It's broken":** the If something's off part of the playbook. Any fault in the app itself also gets reported to Charlie as a GitHub issue ("Tell Charlie" in the playbook), with a fix on a `fix/` branch if you changed code. Never push to `main` on someone else's Mac.
- **A misheard word:** add it to `dictation/names.json`. No restart needed.
- **Any change to the app:** let them try it before committing. Push only when they say so.

Never commit recordings, `blind-test/` or anyone's dictated text.
