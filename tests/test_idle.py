"""Warm after idle: one dictation now, one after an hour of nothing. No screen/clipboard use."""
import json, os, subprocess, sys, time, csv
from pathlib import Path
HOME = Path.home() / "Library/Application Support/LocalDictation"
APP = Path.home() / "Applications/Local Dictation.app/Contents/MacOS/LocalDictation"
wav, idle = sys.argv[1], float(sys.argv[2])
env = dict(os.environ, LOCALDICTATION_TEST="1", LOCALDICTATION_NO_HOTKEY="1", LOCALDICTATION_NO_PASTE="1")
p = subprocess.Popen([str(APP)], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def run():
    (HOME / "test-output.txt").unlink(missing_ok=True)
    (HOME / "test-trigger.json").write_text(json.dumps({"wav": wav}))
    while not (HOME / "test-output.txt").exists(): time.sleep(0.05)
    return list(csv.reader(open(HOME / "timings.csv")))[-1]
try:
    time.sleep(20); print("fresh:", run(), flush=True)
    time.sleep(idle); print(f"after {idle/60:.0f} min idle:", run(), flush=True)
finally:
    p.terminate()
