"""Build the blind test: 10 of Charlie's real dictations, Wispr's text vs ours.

Wispr keeps each dictation's audio and the text it pasted (its local history
database). We copy that database (read-only), pick 10 clips we never tuned on,
play each one through our pipeline in real time, and write blind-test/index.html
with the two versions in random order as "A" and "B".

Usage: make_blind_test.py [--n 10] [--seed N]
"""
import argparse, base64, json, random, shutil, sqlite3, sys, tempfile, time
from pathlib import Path
import numpy as np, soundfile as sf
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dictation.engine import Parakeet, Session, SR
from dictation import tidy as T

ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=10); ap.add_argument("--seed", type=int, default=3030)
ap.add_argument("--model", default="qwen2.5:1.5b"); a = ap.parse_args()
OUT = ROOT / "blind-test"; shutil.rmtree(OUT, ignore_errors=True); (OUT / "audio").mkdir(parents=True, exist_ok=True)

src = Path.home() / "Library/Application Support/Wispr Flow"
tmp = Path(tempfile.mkdtemp())
for f in src.glob("flow.sqlite*"):
    shutil.copy(f, tmp / f.name)
db = sqlite3.connect(tmp / "flow.sqlite")
rows = db.execute("select transcriptEntityId, duration, formattedText, audio, timestamp from History "
                  "where status='formatted' and audio is not null and formattedText is not null and numWords >= 8 "
                  "order by timestamp").fetchall()
# clips used while tuning (timing runs + prompt examples) are left out
used = set(json.loads((ROOT / "tests/tuning_clip_ids.json").read_text())) if (ROOT / "tests/tuning_clip_ids.json").exists() else set()
rows = [r for r in rows if r[0] not in used]
rnd = random.Random(a.seed)
bands = [(0, 15, 3), (15, 45, 4), (45, 130, 3)]
pick = []
for lo, hi, k in bands:
    pool = [r for r in rows if lo <= r[1] < hi]
    pick += rnd.sample(pool, min(k, len(pool)))
pick = pick[: a.n]

asr = Parakeet(); asr.warm(); T.warm(a.model)
items = []
for i, (tid, dur, wispr, audio, ts) in enumerate(pick, 1):
    wav = OUT / "audio" / f"{i:02d}.wav"; wav.write_bytes(audio)
    x, _ = sf.read(wav, dtype="float32")
    s = Session(asr, lambda raw, before: T.tidy(raw, a.model, before))
    for j in range(0, len(x), 1600):
        s.feed(x[j:j + 1600]); time.sleep(0.1)   # real time, like holding Fn
    t0 = time.time(); raw, ours = s.finish(); ms = (time.time() - t0) * 1000
    ours = ours or T.quick_clean(raw)
    flip = rnd.random() < 0.5
    items.append(dict(n=i, dur=round(dur), audio=f"audio/{i:02d}.wav",
                      A=ours if flip else wispr.strip(), B=wispr.strip() if flip else ours,
                      key="ours" if flip else "wispr"))   # key = who wrote A
    e2e = db.execute("select e2eLatency from History where transcriptEntityId=?", (tid,)).fetchone()[0]
    print(f"{i:2d}/{len(pick)}  {dur:5.1f}s  ours {ms:.0f} ms  wispr {e2e:.0f} ms  model pieces {sum(s.used_model)}/{len(s.used_model)}  asr_error {s.asr_error}", flush=True)

key = base64.b64encode(json.dumps([it.pop("key") for it in items]).encode()).decode()
html = (ROOT / "tests/blind_test_template.html").read_text()
html = html.replace("__ITEMS__", json.dumps(items)).replace("__KEY__", key)
(OUT / "index.html").write_text(html)
print("wrote", OUT / "index.html")
