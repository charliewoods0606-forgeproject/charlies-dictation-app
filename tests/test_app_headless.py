"""Run the real app with no hotkey, no pasting and no clipboard use, and check:
- a normal dictation produces text, and how fast
- a forced speech-to-text failure keeps the audio and pastes nothing
- "Retry last recording" then produces the text
Usage: test_app_headless.py CLIP.wav
"""
import json, os, subprocess, sys, time
from pathlib import Path
import soundfile as sf
HOME = Path.home() / "Library/Application Support/LocalDictation"
APP = Path.home() / "Applications/Local Dictation.app/Contents/MacOS/LocalDictation"
OUT, TRIG, HIST = HOME / "test-output.txt", HOME / "test-trigger.json", HOME / "history"
wav = sys.argv[1]; dur = len(sf.read(wav)[0]) / 16000

env = dict(os.environ, LOCALDICTATION_TEST="1", LOCALDICTATION_NO_HOTKEY="1", LOCALDICTATION_NO_PASTE="1")
proc = subprocess.Popen([str(APP)], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def trigger(**kw): TRIG.write_text(json.dumps(kw))
def wait_out(t):
    end = time.time() + t
    while time.time() < end:
        if OUT.exists(): return OUT.read_text()
        time.sleep(0.02)
    return None
try:
    time.sleep(15)  # warm-up
    OUT.unlink(missing_ok=True)
    trigger(wav=wav); text = wait_out(dur + 20)
    print("normal:", bool(text), (text or "")[:100])
    OUT.unlink(missing_ok=True)
    before = set(HIST.glob("*.wav"))
    time.sleep(1.1)  # new timestamp for the file name
    trigger(wav=wav, fail_next_asr=True); text2 = wait_out(dur + 8)
    kept = set(HIST.glob("*.wav")) - before
    print("forced failure: nothing pasted:", text2 is None, "| audio kept:", [p.name for p in kept])
    trigger(retry=True); text3 = wait_out(60)
    print("retry:", bool(text3), (text3 or "")[:100])
    ok = bool(text) and text2 is None and bool(kept) and bool(text3)
    print("PASS" if ok else "FAIL")
finally:
    proc.terminate()
