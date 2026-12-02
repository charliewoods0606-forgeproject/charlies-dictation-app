"""Local Dictation: hold Fn, talk, let go; tidy text lands where the cursor is.

Menu-bar app. Everything runs on this Mac (Parakeet for speech, a small
Ollama model for tidy-up). See README.md.
"""
import csv
import datetime as dt
import json
import logging
import os
import queue
import shutil
import subprocess
import threading
import time
from pathlib import Path

import numpy as np
import requests
import rumps
import sounddevice as sd
import soundfile as sf
import Quartz
from ApplicationServices import AXIsProcessTrusted
from AppKit import NSApplication, NSApplicationActivationPolicyAccessory, NSSound, NSWorkspace

from PyObjCTools import AppHelper

from . import clipboard, tidy
from .overlay import Overlay
from .engine import Parakeet, Session, SR, frame_rms

HOME = Path.home() / "Library/Application Support/LocalDictation"
HIST = HOME / "history"
CONFIG = HOME / "config.json"
LOG = HOME / "app.log"
TIMES = HOME / "timings.csv"
KEEP = 20
# Loudest 30 ms of a recording below this = nothing was said (1 Dec: empty presses peaked at
# 0.0015, the quietest real speech at 0.0044). Stops the speech model guessing "Yeah" or "Mm".
SPEECH_LEVEL = 0.0025

DEFAULTS = {
    "hotkey": "fn",              # "fn" or "right_option"
    "tidy_model": "qwen2.5:1.5b",
    "tidy_on": True,
    "popup": True,
    "sound": False,
    "tidy_timeout_s": 3.0,
    "release_deadline_s": 0.4,
    "min_hold_s": 0.25,
    "restore_clipboard_after_s": 0.6,
    "keep_warm_every_s": 240,
    "mic": "system",             # "system" (the Mac's choice) or "builtin" (the Mac's own mic, even with AirPods in)
}

FN_FLAG = Quartz.kCGEventFlagMaskSecondaryFn
# name: (keycode, flag bit that is set while it's down, swallow it?, shown as)
HOTKEYS = {"fn": (63, FN_FLAG, True, "Fn"),
           "right_option": (61, 0x40, False, "Right Option")}

DOUBLE_TAP_S = 0.40
MAX_HANDS_FREE_S = 1800
RECENT = 5

ICON_READY = "🎙"
ICON_REC = "●"
ICON_WORK = "◐"
ICON_WARM = "◌"
ICON_PROBLEM = "⚠︎"

log = logging.getLogger("dictation")

# Stopwatch for one press of the talk key: stage -> time.monotonic(). Logged when the key is let go.
SW = {}
_last_press = [0.0]


def _sw(stage):
    SW.setdefault(stage, time.monotonic())


def _key_time(event):
    """When macOS saw the key go down, on the time.monotonic() clock (None if unclear)."""
    try:
        ts, now = Quartz.CGEventGetTimestamp(event), time.monotonic_ns()
        for ns in (ts, ts * 125 // 3):       # nanoseconds, or Apple-silicon 24 MHz ticks
            if 0 <= now - ns < 10_000_000_000:
                return ns / 1e9
    except Exception:
        pass
    return None


def _sw_report(pill):
    """One log line: how long each stage took after the key went down."""
    try:
        if "app" not in SW:
            return
        if pill is not None and getattr(pill, "drawn_at", None):
            SW.setdefault("pill_drawn", pill.drawn_at)
        t0 = SW.get("key") or SW["app"]
        names = [("app", "key reached app"), ("pill", "pop-up shown"), ("pill_drawn", "pop-up drawn"),
                 ("sound", "sound started"), ("mic_open", "mic open"), ("first_audio", "first audio"),
                 ("real_sound", "real sound")]
        parts = [f"{label} {1000 * (SW[k] - t0):.0f}" for k, label in names if k in SW]
        log.info("press ms: %s (idle %.0f s before)", ", ".join(parts), SW.get("idle", 0))
    except Exception:
        log.exception("stopwatch")


def load_config():
    HOME.mkdir(parents=True, exist_ok=True)
    cfg = dict(DEFAULTS)
    if CONFIG.exists():
        try:
            cfg.update(json.loads(CONFIG.read_text()))
        except Exception:
            log.exception("bad config, using defaults")
    else:
        CONFIG.write_text(json.dumps(DEFAULTS, indent=2))
    return cfg


def recent_entry(wav):
    """(menu label, text to copy or None if it was never turned into text)"""
    when = f"{wav.stem[9:11]}:{wav.stem[11:13]}:{wav.stem[13:15]}"
    for ext in (".txt", ".raw.txt"):
        f = wav.with_suffix(ext)
        if f.exists() and f.read_text().strip():
            t = " ".join(f.read_text().split())
            return f"{when}  {t[:60]}{'…' if len(t) > 60 else ''}", f.read_text().strip()
    secs = max(0, wav.stat().st_size - 44) / 2 / SR
    return f"{when}  ⚠︎ {secs:.0f} s, not turned into text: click to retry and copy", None


def builtin_mic():
    """Index of the Mac's own microphone, or None. AirPods take ~1 s to start hearing
    (they switch to headset mode), which cuts off the first words; the Mac's mic takes ~0.15 s."""
    try:
        for i, d in enumerate(sd.query_devices()):
            n = d["name"]
            if d["max_input_channels"] > 0 and "Microphone" in n and ("MacBook" in n or "Built-in" in n or "iMac" in n):
                return i
    except Exception:
        log.exception("finding the Mac's mic")
    return None


def copy_text(text):
    pb = clipboard.NSPasteboard.generalPasteboard()
    pb.clearContents()
    pb.setString_forType_(text, clipboard.NSPasteboardTypeString)


def wispr_running():
    return any(a.bundleIdentifier() == "com.electron.wispr-flow" or (a.localizedName() or "") == "Wispr Flow"
               or "Wispr%20Flow.app" in str(a.bundleURL() or "")
               for a in NSWorkspace.sharedWorkspace().runningApplications())


class Dictation(rumps.App):
    def __init__(self):
        super().__init__("Local Dictation", title=ICON_WARM, quit_button=None)
        self.cfg = load_config()
        self.key_code, self.key_flag, self.key_swallow, self.key_name = HOTKEYS.get(self.cfg["hotkey"], HOTKEYS["fn"])
        self.key_down = self.locked = self.tap_wait = self.skip_up = False
        self.rms = 0.0
        self.snd = NSSound.soundNamed_("Pop")
        if self.snd:
            self.snd.setVolume_(0.25)
        self.hold_id = 0          # so an old dictation never hides a new pill
        self.overlay = Overlay(lambda: self.rms) if self.cfg["popup"] else None
        self.hotkey_ok = os.environ.get("LOCALDICTATION_NO_HOTKEY") == "1"
        self.jobs = queue.Queue()      # mic start/stop happen here, never in the key callback
        # the start sound plays here: on AirPods it can take over a second to start, and it
        # must never hold up the pop-up or the key listener
        self.sounds = queue.Queue()
        threading.Thread(target=self._sound_loop, daemon=True).start()
        threading.Thread(target=self._job_loop, daemon=True).start()
        self.status_item = rumps.MenuItem("Starting…")
        self.retry_item = rumps.MenuItem("Retry last recording", callback=self.on_retry)
        self.paste_last_item = rumps.MenuItem("Paste last text again", callback=self.on_paste_last)
        self.recent_item = rumps.MenuItem("Recent dictations (click to copy)")
        self.recent_dirty = True
        self.tidy_item = rumps.MenuItem("Tidy-up", callback=self.on_toggle_tidy)
        self.sound_item = rumps.MenuItem("Start sound", callback=self.on_toggle_sound)
        self.sound_item.state = int(self.cfg["sound"])
        self.mic_item = rumps.MenuItem("Use the Mac's own mic (not AirPods)", callback=self.on_toggle_mic)
        self.mic_item.state = int(self.cfg["mic"] == "builtin")
        self.tidy_item.state = int(self.cfg["tidy_on"])
        self.menu = [
            self.status_item, None,
            self.recent_item, self.paste_last_item, self.retry_item, self.tidy_item, self.sound_item, self.mic_item, None,
            rumps.MenuItem("Open recordings folder", callback=lambda _: subprocess.run(["open", str(HIST)])),
            rumps.MenuItem("Quit Local Dictation", callback=self.on_quit),
        ]
        self.icon_state = ICON_WARM
        self.status = "Warming up…"
        self.asr: Parakeet | None = None
        self.ready = False
        self.tidy_ready = False
        self.recording = False
        self.session: Session | None = None
        self.stream = None
        self.press_t = 0.0
        self.other_key = False
        self.busy = threading.Lock()
        self.last_wav: Path | None = None
        self.last_failed = False
        self.last_text = ""
        HIST.mkdir(parents=True, exist_ok=True)
        rumps.Timer(self._refresh, 0.1).start()
        self._pick_key(None)
        rumps.Timer(self._pick_key, 2).start()
        threading.Thread(target=self._startup, daemon=True).start()
        if os.environ.get("LOCALDICTATION_NO_HOTKEY") != "1":
            self._install_hotkey()
        if os.environ.get("LOCALDICTATION_TEST") == "1":
            rumps.Timer(self._test_poll, 0.05).start()

    # ----- test hooks (only with LOCALDICTATION_TEST=1) --------------------
    def _test_poll(self, _):
        trig = HOME / "test-trigger.json"
        if not trig.exists() or self.recording:
            return
        try:
            cmd = json.loads(trig.read_text())
        finally:
            trig.unlink(missing_ok=True)
        self._fail_asr = bool(cmd.get("fail_next_asr"))
        if cmd.get("wav"):
            self._start(fake_wav=cmd["wav"])
        if cmd.get("retry"):
            self.on_retry(None)

    # ----- status / menu ---------------------------------------------------
    def set_status(self, icon, text):
        self.icon_state, self.status = icon, text

    def _refresh(self, _):
        if self.title != self.icon_state:
            self.title = self.icon_state
        if self.status_item.title != self.status:
            self.status_item.title = self.status
        if self.recent_dirty:
            self.recent_dirty = False
            try:
                self._fill_recent()
            except Exception:
                log.exception("recent list")
        self.retry_item.set_callback(self.on_retry if self.last_wav else None)
        self.paste_last_item.set_callback(self.on_paste_last if self.last_text else None)

    def _fill_recent(self):
        if getattr(self.recent_item, "_menu", None) is not None:
            self.recent_item.clear()
        wavs = sorted(HIST.glob("*.wav"), reverse=True)[:RECENT]
        for wav in wavs:
            label, cb = recent_entry(wav)
            text_cb = (lambda t: lambda _: copy_text(t))(cb) if cb else (lambda w: lambda _: self.on_retry(None, w))(wav)
            self.recent_item.add(rumps.MenuItem(label, callback=text_cb, key=""))
        if not wavs:
            self.recent_item.add(rumps.MenuItem("Nothing yet"))

    def _pick_key(self, _):
        """Fn is Wispr's while Wispr is open; then we use Right Option instead."""
        try:
            want = self.cfg["hotkey"]
            if want == "fn" and wispr_running():
                want = "right_option"
            new = HOTKEYS.get(want, HOTKEYS["fn"])
            if new[0] == self.key_code or self.key_down or self.locked or self.tap_wait or self.recording:
                return
            self.key_code, self.key_flag, self.key_swallow, self.key_name = new
            log.info("talk key is now %s", self.key_name)
            self._idle_status()
        except Exception:
            log.exception("pick key")

    def _idle_status(self):
        self.recent_dirty = True
        if not self.ready:
            return
        if not self.hotkey_ok:
            self.set_status(ICON_PROBLEM, "Needs Accessibility: System Settings › Privacy & Security")
            return
        if self.cfg["tidy_on"] and not self.tidy_ready:
            self.set_status(ICON_WARM, "Warming up tidy-up… (dictation works, untidied)")
        elif self.last_failed:
            self.set_status(ICON_PROBLEM, "Last one failed or is incomplete: use “Retry last recording”")
        else:
            self.set_status(ICON_READY, f"Ready: hold {self.key_name} and talk")

    # ----- models ----------------------------------------------------------
    def _startup(self):
        try:
            self.set_status(ICON_WARM, "Warming up speech model…")
            self.asr = Parakeet()
            self.asr.warm()
            self.ready = True
        except Exception as e:
            log.exception("speech model failed")
            self.set_status(ICON_PROBLEM, f"Speech model failed to load: {e}"[:80])
            return
        self._idle_status()
        self._ensure_tidy()
        while True:
            time.sleep(self.cfg["keep_warm_every_s"])
            if not self.recording:
                self._keep_warm()

    def _ollama_up(self):
        try:
            return requests.get(tidy.OLLAMA + "/api/version", timeout=1).ok
        except Exception:
            return False

    def _ensure_tidy(self):
        if not self.cfg["tidy_on"]:
            return
        if not self._ollama_up():
            exe = shutil.which("ollama") or "/opt/homebrew/bin/ollama"
            try:
                subprocess.Popen([exe, "serve"], stdout=open(HOME / "ollama.log", "a"),
                                 stderr=subprocess.STDOUT, start_new_session=True)
            except Exception:
                log.exception("could not start ollama")
            for _ in range(40):
                if self._ollama_up():
                    break
                time.sleep(0.5)
        if not tidy.is_loaded(self.cfg["tidy_model"]):
            self.tidy_ready = False
            self._idle_status()
            self.tidy_ready = tidy.warm(self.cfg["tidy_model"])
        else:
            self.tidy_ready = True
        if not self.tidy_ready:
            self.set_status(ICON_PROBLEM, "Tidy-up model not running (pasting untidied text)")
        else:
            self._idle_status()

    def _keep_warm(self):
        """Tiny runs so nothing is paged out after an hour idle."""
        try:
            self._ensure_tidy()
            if self.cfg["tidy_on"] and self.tidy_ready:
                tidy.warm(self.cfg["tidy_model"], timeout=10)
            if self.busy.acquire(blocking=False):
                try:
                    self.asr.warm()
                finally:
                    self.busy.release()
        except Exception:
            log.exception("keep warm")

    # ----- hotkey ----------------------------------------------------------
    def _install_hotkey(self):
        mask = Quartz.CGEventMaskBit(Quartz.kCGEventFlagsChanged) | Quartz.CGEventMaskBit(Quartz.kCGEventKeyDown)
        self._tap = Quartz.CGEventTapCreate(
            Quartz.kCGSessionEventTap, Quartz.kCGHeadInsertEventTap,
            Quartz.kCGEventTapOptionDefault, mask, self._on_event, None)
        if self._tap is None:
            log.error("event tap failed: Accessibility not granted")
            self.set_status(ICON_PROBLEM, "Needs Accessibility: System Settings › Privacy & Security")
            self._ask_accessibility()
            # try again every few seconds until he flips the switch
            rumps.Timer(self._retry_tap, 3).start()
            return
        src = Quartz.CFMachPortCreateRunLoopSource(None, self._tap, 0)
        Quartz.CFRunLoopAddSource(Quartz.CFRunLoopGetMain(), src, Quartz.kCFRunLoopCommonModes)
        Quartz.CGEventTapEnable(self._tap, True)
        self.hotkey_ok = True

    def _retry_tap(self, timer):
        if AXIsProcessTrusted():
            timer.stop()
            self._install_hotkey()
            self._idle_status()

    def _ask_accessibility(self):
        try:
            from ApplicationServices import AXIsProcessTrustedWithOptions, kAXTrustedCheckOptionPrompt
            AXIsProcessTrustedWithOptions({kAXTrustedCheckOptionPrompt: True})
        except Exception:
            pass

    def _on_event(self, proxy, etype, event, refcon):
        if etype in (Quartz.kCGEventTapDisabledByTimeout, Quartz.kCGEventTapDisabledByUserInput):
            Quartz.CGEventTapEnable(self._tap, True)
            log.warning("macOS paused the key listener; turned back on")
            flags = Quartz.CGEventSourceFlagsState(Quartz.kCGEventSourceStateHIDSystemState)
            if self.key_down and not flags & self.key_flag:   # the release was missed
                self._key_up()
            return event
        if etype == Quartz.kCGEventKeyDown:
            # only a key pressed straight away means a shortcut; a stray key
            # later on must never throw away what he said
            if self.key_down and not self.locked and time.time() - self.press_t < 0.6:
                self.other_key = True
            return event
        if Quartz.CGEventGetIntegerValueField(event, Quartz.kCGKeyboardEventKeycode) != self.key_code:
            return event
        down = bool(Quartz.CGEventGetFlags(event) & self.key_flag)
        hide = self.key_swallow
        if down and not self.key_down:
            self.key_down = True
            if self.locked:                      # hands-free: this tap finishes it
                self.locked, self.skip_up, hide = False, True, True
                self._release(time.time(), 99.0, False)
            elif self.tap_wait:                  # second tap: go hands-free
                self.tap_wait, self.locked, self.skip_up, hide = False, True, True, True
                self._pill("lock", self.hold_id)
                hold = self.hold_id
                self._later(MAX_HANDS_FREE_S, lambda: self._hands_free_limit(hold))
            else:
                SW.clear()
                SW["app"] = time.monotonic()
                k = _key_time(event)
                if k is not None and k <= SW["app"]:
                    SW["key"] = k
                SW["idle"] = SW["app"] - _last_press[0] if _last_press[0] else 0
                _last_press[0] = SW["app"]
                self._press()
        elif not down and self.key_down:
            if self.skip_up:                     # the other half of a hidden tap
                self.key_down, self.skip_up, hide = False, False, True
            else:
                self._key_up()
        return None if hide else event

    def _press(self):
        self.other_key = False
        self.press_t = time.time()
        self.hold_id += 1
        if self.ready:
            try:                   # looks only: never let it stop a dictation
                if self.overlay:
                    self.overlay.show()
                    _sw("pill")
                if self.cfg["sound"] and self.snd:
                    self.sounds.put(1)
            except Exception:
                log.exception("popup")
        self.jobs.put(self._start)

    def _sound_loop(self):
        while True:
            self.sounds.get()
            try:
                self.snd.stop(); self.snd.play()
                _sw("sound")
            except Exception:
                log.exception("start sound")

    def _release(self, t, held, other):
        self.jobs.put(lambda: self._stop(t, held, other))

    def _key_up(self):
        self.key_down = False
        t, held, other = time.time(), time.time() - self.press_t, self.other_key
        if held < self.cfg["min_hold_s"] and not other:
            # a quick tap: keep listening briefly in case a second one follows
            self.tap_wait = True
            hold = self.hold_id

            def give_up():
                if self.tap_wait and hold == self.hold_id:
                    self.tap_wait = False
                    self._release(t, held, False)
            self._later(DOUBLE_TAP_S, give_up)
            return
        self._release(t, held, other and held < 1.0)

    def _hands_free_limit(self, hold):
        if self.locked and hold == self.hold_id:
            log.warning("hands-free ran %d minutes: finishing it", MAX_HANDS_FREE_S // 60)
            self.locked = False
            self._release(time.time(), 99.0, False)

    def _later(self, secs, fn):
        AppHelper.callLater(secs, fn)

    def _job_loop(self):
        while True:
            job = self.jobs.get()
            try:
                job()
            except Exception:
                log.exception("key job")

    def _pill(self, what, hold=None):
        """Change the pill from any thread."""
        if self.overlay and (hold is None or hold == self.hold_id):
            AppHelper.callAfter(lambda: getattr(self.overlay, what)()
                                if hold is None or hold == self.hold_id else None)

    def _audio_in(self, sess, d):
        x = d[:, 0].copy()
        first = not len(sess.buf)
        _sw("first_audio")
        if "real_sound" not in SW and np.abs(x).max() > 0:
            _sw("real_sound")
        sess.feed(x)
        self.rms = float(np.sqrt(np.mean(x * x)))
        if first:
            self._pill("listening", sess.hold)

    # ----- record ----------------------------------------------------------
    def _start(self, fake_wav=None):
        if not self.ready:
            return
        self.recording = True
        asr = self.asr
        if getattr(self, "_fail_asr", False):
            self._fail_asr = False
            class asr:
                @staticmethod
                def tokens(_audio):
                    raise RuntimeError("forced failure (test)")
        self.session = Session(asr, lambda raw, before: tidy.tidy(
            raw, self.cfg["tidy_model"], before, timeout=self.cfg["tidy_timeout_s"]),
            tidy_on=self.cfg["tidy_on"] and self.tidy_ready)
        sess = self.session
        sess.hold = self.hold_id
        if fake_wav is not None:   # test mode: play a file in real time instead of the mic
            self.stream = _FakeStream(fake_wav, sess.feed, self._stop)
            self.stream.start()
            self.set_status(ICON_REC, "Listening (test)…")
            return
        def open_mic():
            dev = builtin_mic() if self.cfg["mic"] == "builtin" else None
            s = sd.InputStream(device=dev, samplerate=SR, channels=1, dtype="float32", blocksize=480, latency="low",
                               callback=lambda d, f, t, s_: self._audio_in(sess, d))
            s.start()
            return s
        try:
            try:
                self.stream = open_mic()
            except sd.PortAudioError:
                # the Mac's microphone changed since we started (sleep, headphones):
                # PortAudio still holds the old list, so reload it and try once more
                log.warning("mic wouldn't open; reloading the sound devices and trying again")
                sd._terminate()
                sd._initialize()
                self.stream = open_mic()
                log.info("mic reconnected: %s", sd.query_devices(kind="input")["name"])
        except Exception as e:
            log.exception("mic")
            self.recording = False
            self._pill("hide", sess.hold)
            self.set_status(ICON_PROBLEM, f"Microphone problem: {e}"[:80])
            return
        _sw("mic_open")
        self.set_status(ICON_REC, f"Listening… let go of {self.key_name} to paste")
        if self.cfg["tidy_on"]:
            threading.Thread(target=tidy.warm, args=(self.cfg["tidy_model"], 5), daemon=True).start()

    def _stop(self, release_t=None, held=99.0, other_key=False):
        _sw_report(self.overlay)
        if not self.recording:      # models weren't ready, or the mic failed
            log.warning("key released but nothing was recording (held %.1f s, ready=%s)", held, self.ready)
            self._pill("hide")
            return
        release_t = release_t or time.time()
        self.recording = False
        sess, stream = self.session, self.stream
        time.sleep(0.04)              # let the last sound he made arrive
        sess.frozen = True

        def close():                  # closing the mic takes ~150 ms: don't wait for it
            try:
                stream.abort() if hasattr(stream, "abort") else stream.stop()
                stream.close()
            except Exception:
                log.exception("closing mic")
        threading.Thread(target=close, daemon=True).start()
        stop_ms = (time.time() - release_t) * 1000
        if len(sess.audio) < SR // 5:      # nothing recorded (e.g. mic permission box)
            log.warning("no sound recorded (held %.1f s)", held)
            sess.closed = True
            self._pill("hide", sess.hold)
            self._idle_status()
            return
        loudest = float(frame_rms(sess.audio).max(initial=0))
        if loudest < SPEECH_LEVEL:
            log.info("nothing said (loudest %.4f, held %.1f s): nothing pasted", loudest, held)
            sess.closed = True
            self._pill("hide", sess.hold)
            self._idle_status()
            return
        if held < self.cfg["min_hold_s"] or other_key:
            log.info("ignored: held %.2f s, shortcut=%s", held, other_key)
            sess.closed = True
            self._pill("hide", sess.hold)
            self._idle_status()
            return
        self.set_status(ICON_WORK, "Writing…")
        self._pill("working", sess.hold)
        threading.Thread(target=self._finish, args=(sess, release_t, stop_ms), daemon=True).start()

    def _finish(self, sess: Session, release_t: float, stop_ms=0.0):
        with self.busy, _Finally(lambda: self._pill("hide", sess.hold)):
            stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
            wav = HIST / f"{stamp}.wav"
            audio = sess.audio
            saved = self._save(lambda: sf.write(wav, audio, SR))   # audio first, before anything can fail
            if saved:
                self.last_wav = wav
            saved_ms = (time.time() - release_t) * 1000
            raw, text, ok = "", "", False
            try:
                raw, text = sess.finish(
                    timeout=self.cfg["release_deadline_s"] - (time.time() - release_t),
                    on_raw=lambda r: saved and self._save(lambda: wav.with_suffix(".raw.txt").write_text(r)))
                if sess.asr_error and not raw:
                    raise sess.asr_error
                ok = True
            except Exception:
                log.exception("transcription failed")
            log.info("stages ms: mic closed %.0f, audio saved %.0f, text ready %.0f", stop_ms, saved_ms, (time.time() - release_t) * 1000)
            if not ok:
                self.last_failed = True
                self._idle_status()
                return
            if not text:
                text = tidy.quick_clean(raw)
            self._deliver(text, wav if saved else None, release_t, raw, sess)
            if sess.asr_error:      # some of it is missing: say so, offer retry
                log.error("part of the recording failed: %r", sess.asr_error)
                self.last_failed = True
                self._idle_status()
            self._prune()
            log.info("speech model memory after tidying up: %d MB", self.asr.trim())

    def _deliver(self, text, wav, release_t, raw="", sess=None):
        self.last_failed = False
        if text:
            text = text.strip() + " "
            if os.environ.get("LOCALDICTATION_NO_PASTE") == "1":   # tests: never touch screen/clipboard
                (HOME / "test-output.txt").write_text(text)
            else:
                # a finger still on the talk key would turn Cmd+V into something else
                end = time.time() + 0.6
                while time.time() < end and Quartz.CGEventSourceFlagsState(
                        Quartz.kCGEventSourceStateHIDSystemState) & self.key_flag:
                    time.sleep(0.01)
                clipboard.paste_text(text, restore_after=self.cfg["restore_clipboard_after_s"])
            self.last_text = text
        if sess is not None:
            self._pill("hide", sess.hold)
        ms = (time.time() - release_t) * 1000
        if wav is not None:
            self._save(lambda: wav.with_suffix(".txt").write_text(text))
        try:
            new = not TIMES.exists()
            with open(TIMES, "a", newline="") as f:
                w = csv.writer(f)
                if new:
                    w.writerow(["when", "audio_s", "letgo_to_paste_ms", "words", "tidy_model_used"])
                w.writerow([dt.datetime.now().isoformat(timespec="seconds"),
                            round(len(sess.audio) / SR, 1) if sess else "",
                            round(ms), len(text.split()),
                            f"{sum(sess.used_model)}/{len(sess.used_model)}" if sess else "retry"])
        except Exception:
            pass
        log.info("pasted %d words in %.0f ms", len(text.split()), ms)
        self._idle_status()

    def _save(self, fn):
        try:
            fn()
            return True
        except Exception as e:
            log.exception("disk")
            self.set_status(ICON_PROBLEM, f"Can't save recordings to disk: {e}"[:80])
            return False

    def _prune(self):
        wavs = sorted(HIST.glob("*.wav"))
        for old in wavs[:-KEEP]:
            for f in HIST.glob(old.stem + ".*"):
                f.unlink(missing_ok=True)

    # ----- menu actions ----------------------------------------------------
    def on_quit(self, _):
        tidy.unload(self.cfg["tidy_model"])
        rumps.quit_application()

    def on_retry(self, _, wav=None):
        older = wav is not None      # picked from the list: copy it, don't paste it
        wav = wav or self.last_wav
        if not wav or not wav.exists():
            return
        self.set_status(ICON_WORK, "Retrying last recording…")

        def run():
            with self.busy:
                t0 = time.time()
                try:
                    audio, _ = sf.read(wav, dtype="float32")
                    sess = Session(self.asr, lambda raw, before: tidy.tidy(raw, self.cfg["tidy_model"], before),
                                   tidy_on=self.cfg["tidy_on"])
                    for i in range(0, len(audio), SR * 2):
                        sess.feed(audio[i:i + SR * 2])
                    raw, text = sess.finish(timeout=60)
                    if not raw or sess.asr_error:
                        raise RuntimeError(sess.asr_error or "no speech found")
                    wav.with_suffix(".raw.txt").write_text(raw)
                except Exception:
                    log.exception("retry failed")
                    self.last_failed = True
                    self._idle_status()
                    return
                text = text or tidy.quick_clean(raw)
                if older:
                    self._save(lambda: wav.with_suffix(".txt").write_text(text))
                    AppHelper.callAfter(copy_text, text)
                    self.last_failed = False
                    self._idle_status()
                else:
                    self._deliver(text, wav, t0, raw, None)
        threading.Thread(target=run, daemon=True).start()

    def on_paste_last(self, _):
        if self.last_text:
            clipboard.paste_text(self.last_text, restore_after=self.cfg["restore_clipboard_after_s"])

    def on_toggle_sound(self, item):
        self.cfg["sound"] = not self.cfg["sound"]
        item.state = int(self.cfg["sound"])
        CONFIG.write_text(json.dumps(self.cfg, indent=2))

    def on_toggle_mic(self, item):
        self.cfg["mic"] = "system" if self.cfg["mic"] == "builtin" else "builtin"
        item.state = int(self.cfg["mic"] == "builtin")
        CONFIG.write_text(json.dumps(self.cfg, indent=2))

    def on_toggle_tidy(self, item):
        self.cfg["tidy_on"] = not self.cfg["tidy_on"]
        item.state = int(self.cfg["tidy_on"])
        CONFIG.write_text(json.dumps(self.cfg, indent=2))
        if self.cfg["tidy_on"]:
            threading.Thread(target=self._ensure_tidy, daemon=True).start()
        self._idle_status()


class _Finally:
    def __init__(self, fn): self.fn = fn
    def __enter__(self): return self
    def __exit__(self, *a): self.fn()


class _FakeStream:
    def __init__(self, wav, feed, on_end):
        self.audio, _ = sf.read(wav, dtype="float32")
        self.feed, self.on_end, self.stopped = feed, on_end, False

    def start(self):
        def run():
            for i in range(0, len(self.audio), 1600):
                if self.stopped:
                    return
                self.feed(self.audio[i:i + 1600])
                time.sleep(0.1)
            Quartz.CFRunLoopPerformBlock(Quartz.CFRunLoopGetMain(), Quartz.kCFRunLoopCommonModes, lambda: self.on_end())
            Quartz.CFRunLoopWakeUp(Quartz.CFRunLoopGetMain())
        threading.Thread(target=run, daemon=True).start()

    def stop(self):
        self.stopped = True

    def close(self):
        pass


def main():
    HOME.mkdir(parents=True, exist_ok=True)
    if os.environ.get("LOCALDICTATION_TEST") != "1":       # never two copies at once
        import fcntl
        global _lock
        _lock = open(HOME / "running.lock", "w")
        try:
            fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return
    from logging.handlers import RotatingFileHandler
    logging.basicConfig(handlers=[RotatingFileHandler(LOG, maxBytes=500_000, backupCount=1)], level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    try:                                  # keep only the last 2000 speed rows
        rows = TIMES.read_text().splitlines(True)
        if len(rows) > 2001:
            TIMES.write_text("".join(rows[:1] + rows[-2000:]))
        ol = HOME / "ollama.log"
        if ol.exists() and ol.stat().st_size > 5_000_000:
            ol.write_text("")
    except Exception:
        pass
    for noisy in ("httpx", "urllib3", "huggingface_hub", "filelock"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    NSApplication.sharedApplication().setActivationPolicy_(NSApplicationActivationPolicyAccessory)
    Dictation().run()


if __name__ == "__main__":
    main()
