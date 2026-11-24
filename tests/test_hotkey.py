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
    d._start = lambda: d.log.append("start"); d._stop = lambda t, h, o: d.log.append("cancel" if o else "stop"); d._tap = None; d._key_up = lambda: A.Dictation._key_up(d); d.locked = d.tap_wait = d.skip_up = False; d.timers = []; d._later = lambda t, f: d.timers.append((t, f)); d._pill = lambda *a: None; d._press = lambda: A.Dictation._press(d); d._release = lambda *a: A.Dictation._release(d, *a); d._hands_free_limit = lambda h: A.Dictation._hands_free_limit(d, h); d.cfg['min_hold_s'] = 0.25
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
check("right option passes through", s(61, OPT | 0x40) is not None); d.press_t -= 2; s(61, 0); check("hold + release", d.log == ["start", "stop"])
d, s = mk("right_option"); r = s(63, FN); s(63, 0); check("Fn ignored and left for Wispr", d.log == [] and r is not None)
d, s = mk("right_option"); s(58, OPT | 0x20); s(58, 0); check("left option ignored", d.log == [])
d, s = mk("right_option"); s(61, OPT | 0x40); s(20, OPT | 0x40, Quartz.kCGEventKeyDown); s(61, 0); check("Option+3 (#) cancels", d.log == ["start", "cancel"])
d, s = mk("right_option"); s(61, OPT | 0x40); d.press_t -= 5; s(20, OPT | 0x40, Quartz.kCGEventKeyDown); s(63, FN | OPT | 0x40); s(61, 0); check("stray key or Fn mid-speech keeps the dictation", d.log == ["start", "stop"])
d, s = mk("right_option"); s(61, OPT | 0x40); s(20, OPT | 0x40, Quartz.kCGEventKeyDown); d.press_t -= 5; s(61, 0); check("early stray key, long speech: kept", d.log == ["start", "stop"])
d, s = mk("fn"); check("Fn mode swallows Fn", s(63, FN) is None); d.press_t -= 2; s(63, 0); check("Fn hold + release", d.log == ["start", "stop"])
def tap(d, s): return s(61, OPT | 0x40), s(61, 0)
fire = lambda d: [f() for _, f in d.timers] and [d.jobs.get()() for _ in range(d.jobs.qsize())]
d, s = mk("right_option"); r1 = tap(d, s); r2 = tap(d, s); short = [f for t, f in d.timers if t < 1]; [f() for f in short]
check("double tap goes hands-free, still recording", d.locked and d.log == ["start"] and d.jobs.empty())
check("first tap passes, second hidden from other apps", None not in r1 and r2 == (None, None))
s(20, 0, Quartz.kCGEventKeyDown); check("typing while hands-free is fine", d.log == ["start"] and not d.other_key)
r3 = tap(d, s); check("one tap finishes it, hidden too", d.log == ["start", "stop"] and r3 == (None, None) and not d.locked and not d.key_down)
fire(d); check("old timers don't stop it twice", d.log == ["start", "stop"])
s(61, OPT | 0x40); d.press_t -= 2; s(61, 0); check("normal hold works afterwards", d.log == ["start", "stop"] * 2)
d, s = mk("right_option"); tap(d, s); fire(d); check("single tap is dropped", d.log == ["start", "stop"] and not d.locked)
d, s = mk("right_option"); tap(d, s); tap(d, s); fire(d); check("ten-minute limit finishes it", d.log == ["start", "stop"] and not d.locked)
d, s = mk("fn"); d.cfg["hotkey"] = "fn"; d.recording = False; d._idle_status = lambda: None
A.wispr_running = lambda: True; A.Dictation._pick_key(d, None); check("Wispr open: Right Option", d.key_code == 61)
check("and Fn is left for Wispr", s(63, FN) is not None and d.log == [])
A.wispr_running = lambda: False; d.locked = True; A.Dictation._pick_key(d, None); check("no switch mid-dictation", d.key_code == 61)
d.locked = False; A.Dictation._pick_key(d, None); check("Wispr closed: Fn", d.key_code == 63)
sys.exit(not ok)
