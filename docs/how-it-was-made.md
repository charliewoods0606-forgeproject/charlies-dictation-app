# How it was made, and what made it work

For the next time something paid gets replaced by a home-made version. Built 24 Nov 2026, in about a day. The plan it started from: [SPEC.md](../SPEC.md). The numbers: [RESULTS.md](../RESULTS.md).

## What made it work

1. **Only the one thing he uses.** The spec left out notes, styles, the dictionary and meetings. Small extras (pop-up, sound, names, recent list, hands-free) came later, each because he missed it in real use.
2. **One number that mattered, agreed first:** speed from letting go to text. It decided the models and cut steps.
3. **The paid app was the reference.** Its saved recordings and raw text showed what "good" was for his own voice: when it keeps "I don't know", which "like"s it drops, how fast it really is.
4. **A blind test that could fail, and did** (0 won, 5 tied, 5 lost). His reason ("the one that caught what I actually said") changed the design: hear longer stretches again, rather than tidy harder.
5. **Rules around the AI.** The small tidy-up model kept dropping and inventing words. A word check that undoes anything it wasn't allowed to change fixed that without a bigger, slower model.
6. **Never lose his words.** Sound saved first, then raw text, retry, clipboard kept. Codex's review of the spec caught all three gaps (keeping the model loaded, saving, the clipboard) before any code.
7. **Real use early.** He was using it by the evening. Every fix after that came from something that happened: a lost paste, a misheard name, a double-tap clash.
8. **It ran beside the paid app.** Different key while the other was open, so there was nothing to lose by trying it.

## What went wrong

- **Tests got in his way:** windows opened, text pasted and his clipboard overwritten while he worked; heavy runs slowed the Mac. Test off-screen, with a private clipboard, one at a time.
- **Claims outran the proof.** A speed figure from clips used for tuning, an accuracy figure that wasn't one, "too slow" about a tool never run. Use clips kept aside, and say what wasn't tested.
- **Cutting speech into short pieces** was fast (0.13 s) and misheard more. Slower and right won.
- **The spec said try `PinW/whisper-key-local` stock first.** It wasn't done. It worked out, but nobody knows what that would have saved.

## Worth reusing

| Piece | File | For |
|---|---|---|
| Work while the person is still talking, so little is left at the end | `dictation/engine.py` | anything that must feel instant |
| Check an AI's edit and undo what it wasn't allowed to change | `dictation/guard.py` | any "tidy this but don't change it" job |
| Borrow the clipboard and put it back | `dictation/clipboard.py` | anything that pastes |
| A pop-up that never takes focus | `dictation/overlay.py` | menu bar tools |
| A Mac app around Python that keeps its permissions | `packaging/launcher.c`, `install.sh` | any Python tool needing Accessibility |
| Blind A/B test page | `tests/make_blind_test.py`, `tests/blind_test_template.html` | comparing any two versions fairly |
| Guided install in one pasted line | `setup/PLAYBOOK.md` | giving a tool to someone else |
