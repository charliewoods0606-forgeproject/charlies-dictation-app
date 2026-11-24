import sys,tempfile; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, soundfile as sf, rumps
from dictation import app as A
A.HIST = Path(tempfile.mkdtemp())
for n,t in (("20261124-190000","hello there "),("20261124-190100",None),("20261124-190200","x"*90)):
    sf.write(A.HIST/f"{n}.wav", np.zeros(32000), 16000)
    if t: (A.HIST/f"{n}.txt").write_text(t)
class D: pass
d=D(); d.recent_item=rumps.MenuItem("Recent"); d.on_retry=lambda *_: None
A.Dictation._fill_recent(d); A.Dictation._fill_recent(d)   # twice: refilling must not duplicate
k=list(d.recent_item.keys()); print(k)
ok=len(k)==3 and k[0].startswith("19:02:00") and "2 s, not turned into text" in k[1] and "hello there" in k[2]
got=[]; A.copy_text=got.append; d.recent_item[k[2]].callback(None)
ok&= got==["hello there"]; print("PASS" if ok else "FAIL"); sys.exit(not ok)
