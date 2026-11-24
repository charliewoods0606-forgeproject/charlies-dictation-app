"""Key handling, with made-up key events that are never sent to the Mac."""
import queue, sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import Quartz
from dictation import app as A
def ev(code, flags, typ=Quartz.kCGEventFlagsChanged):
    e = Quartz.CGEventCreateKeyboardEvent(None, code, True); Quartz.CGEventSetType(e, typ); Quartz.CGEventSetFlags(e, flags); return typ, e
def mk(name):
    class D: pass
    d = D(); d.key_code, d.key_flag, d.key_swallow, d.key_name = A.HOTKEYS[name]
    d.key_down = d.other_key = False; d.press_t = 0; d.hold_id = 0; d.ready = True; d.overlay = None; d.snd = None; d.cfg = {'sound': False}; d.jobs = queue.Queue(); d.log = []
    d._start = lambda: d.log.append("start"); d._stop = lambda t, h, o: d.log.append("cancel" if o else "stop"); d._tap = None; d._key_up = lambda: A.Dictation._key_up(d)
    def send(*a):
        r = A.Dictation._on_event(d, None, *ev(*a), None)
        while not d.jobs.empty(): d.jobs.get()()
        return r
    return d, send
ok = True
def check(n, c):
    global ok; ok &= bool(c); print("pass" if c else "FAIL", n)
OPT, FN = Quartz.kCGEventFlagMaskAlternate, A.FN_FLAG
d, s = mk("right_option")
check("right option passes through", s(61, OPT | 0x40) is not None); s(61, 0); check("hold + release", d.log == ["start", "stop"])
d, s = mk("right_option"); r = s(63, FN); s(63, 0); check("Fn ignored and left for Wispr", d.log == [] and r is not None)
d, s = mk("right_option"); s(58, OPT | 0x20); s(58, 0); check("left option ignored", d.log == [])
d, s = mk("right_option"); s(61, OPT | 0x40); s(20, OPT | 0x40, Quartz.kCGEventKeyDown); s(61, 0); check("Option+3 (#) cancels", d.log == ["start", "cancel"])
d, s = mk("right_option"); s(61, OPT | 0x40); d.press_t -= 5; s(20, OPT | 0x40, Quartz.kCGEventKeyDown); s(63, FN | OPT | 0x40); s(61, 0); check("stray key or Fn mid-speech keeps the dictation", d.log == ["start", "stop"])
d, s = mk("right_option"); s(61, OPT | 0x40); s(20, OPT | 0x40, Quartz.kCGEventKeyDown); d.press_t -= 5; s(61, 0); check("early stray key, long speech: kept", d.log == ["start", "stop"])
d, s = mk("fn"); check("Fn mode swallows Fn", s(63, FN) is None); s(63, 0); check("Fn hold + release", d.log == ["start", "stop"])
sys.exit(not ok)
