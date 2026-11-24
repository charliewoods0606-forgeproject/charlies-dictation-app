"""Speech-to-text that works while Charlie is still talking.

At every pause the recent stretch is heard again as a whole (with a few seconds
before it for context), because short scraps get misheard. Older sentences are
locked in; the newest stay open until he lets go. Tidy-up runs alongside in
blocks, and a block that hasn't changed is never tidied twice.
"""
import re
import threading
import time

import numpy as np

SR = 16000
FRAME = 480  # 30 ms

PARAKEET = "mlx-community/parakeet-tdt-0.6b-v2"


class Parakeet:
    """Parakeet on Apple silicon (MLX). MLX ties work to the thread that set it
    up, so loading and every transcription run on one dedicated thread."""

    def __init__(self, repo: str = PARAKEET):
        from concurrent.futures import ThreadPoolExecutor
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="parakeet")
        self.pool.submit(self._load, repo).result()

    def _load(self, repo):
        from parakeet_mlx import from_pretrained
        import mlx.core as mx
        mx.set_cache_limit(256 << 20)   # don't hoard memory on a 16 GB Mac
        from parakeet_mlx.audio import get_logmel
        self.mx, self.get_logmel = mx, get_logmel
        self.model = from_pretrained(repo)

    def _run(self, audio):
        mel = self.get_logmel(self.mx.array(audio.astype(np.float32)), self.model.preprocessor_config)
        return [(t.text, t.start, t.end) for s in self.model.generate(mel)[0].sentences for t in s.tokens]

    def tokens(self, audio):
        """[(text, start s, end s)]; text carries its own leading space."""
        return self.pool.submit(self._run, audio).result() if len(audio) >= SR // 5 else []

    def __call__(self, audio: np.ndarray) -> str:
        return "".join(t for t, _, _ in self.tokens(audio)).strip()

    def trim(self):
        """Hand spare memory back to the Mac; returns MB still in use."""
        def go():
            self.mx.clear_cache()
            return self.mx.get_active_memory() >> 20
        return self.pool.submit(go).result()

    def warm(self):
        t = np.linspace(0, 1, SR, dtype=np.float32)
        self(0.05 * np.sin(2 * np.pi * 220 * t))


def frame_rms(audio: np.ndarray) -> np.ndarray:
    n = len(audio) // FRAME
    if n == 0:
        return np.zeros(0)
    f = audio[: n * FRAME].reshape(n, FRAME)
    return np.sqrt((f ** 2).mean(axis=1) + 1e-12)


class Session:
    """One hold of the talk key."""

    PAUSE_S = 0.30      # a pause this long triggers a listen
    MIN_NEW_S = 1.0     # ...if at least this much is new
    FORCE_S = 6.0       # listen this often even with no pause
    WINDOW_S = 14.0     # lock in older sentences once the open part is this long
    HOLD_S = 5.0        # never lock in the newest seconds
    CONTEXT_S = 6.0     # seconds heard again before the open part
    BLOCK_WORDS = 14    # tidy in blocks of whole sentences about this big
    PARA_WORDS = 70

    def __init__(self, asr, tidy_fn, tidy_on: bool = True):
        self.asr, self.tidy_fn, self.tidy_on = asr, tidy_fn, tidy_on
        self._arr = np.zeros(SR * 30, dtype=np.float32)   # grows by doubling, so long talks stay cheap
        self._n = 0
        self.lock = threading.Lock()
        self.cond = threading.Condition()
        self.want = 0               # listen up to this sample
        self.heard = 0              # listened up to this sample
        self.commit_s = 0.0         # text before this time is locked in
        self.locked: list[str] = [] # locked-in raw blocks
        self.rest = ""              # open raw text after commit_s
        self.final = False
        self.closed = False
        self.frozen = False
        self.asr_done = threading.Event()
        self.cache: dict[str, tuple] = {}
        self.error = None
        self.asr_error = None
        self.tidy_parts, self.used_model = [], []
        threading.Thread(target=self._hear_loop, daemon=True).start()
        threading.Thread(target=self._tidy_loop, daemon=True).start()

    @property
    def buf(self):
        return self._arr[:self._n]

    # --- audio in -------------------------------------------------------
    def feed(self, block):
        if self.frozen:             # key is up; the recording is already being used
            return
        with self.lock:
            x = block.reshape(-1)
            if self._n + len(x) > len(self._arr):
                big = np.zeros(max(2 * len(self._arr), self._n + len(x)), dtype=np.float32)
                big[:self._n] = self._arr[:self._n]
                self._arr = big
            self._arr[self._n:self._n + len(x)] = x
            self._n += len(x)
            n = len(self.buf)
            new = self.buf[max(self.want, 0):]
            tail = self.buf[-int(self.PAUSE_S * SR):]
        if len(new) < self.MIN_NEW_S * SR:
            return
        th = self._quiet(new)
        pause = frame_rms(tail).max(initial=0) < th and frame_rms(new).max(initial=0) >= th
        if pause or len(new) >= self.FORCE_S * SR:
            with self.cond:
                self.want = n
                self.cond.notify_all()

    def _quiet(self, x):
        with self.lock:
            recent = self.buf[-10 * SR:]
        rms = frame_rms(recent)
        return max(3.0 * (np.percentile(rms, 10) if len(rms) else 0), 0.0015)

    # --- listening --------------------------------------------------------
    def _hear_loop(self):
        while True:
            with self.cond:
                self.cond.wait_for(lambda: self.want > self.heard or self.final or self.closed, timeout=1)
                if not (self.want > self.heard or self.final or self.closed):
                    continue
                end, final = self.want, self.final
            if self.closed:
                return
            if end > self.heard:
                try:
                    self._hear(end)
                    self.asr_error = None    # the open part was heard again in full
                except Exception as e:
                    self.error = self.asr_error = e
                self.heard = end
            with self.cond:
                self.cond.notify_all()
                if final and self.want <= self.heard:
                    self.asr_done.set()
                    return

    def _hear(self, end):
        a = max(0, int((self.commit_s - self.CONTEXT_S) * SR))
        with self.lock:
            x = self.buf[a:end].copy()
        off = a / SR
        toks = [(t, s + off, e + off) for t, s, e in self.asr.tokens(x)]
        toks = self._words([t for t in toks])
        toks = [w for w in toks if (w[1] + w[2]) / 2 >= self.commit_s]
        end_s = end / SR
        if end_s - self.commit_s > self.WINDOW_S and len(toks) > 1:
            cands = [i for i in range(len(toks) - 1) if toks[i][2] <= end_s - self.HOLD_S]
            ends = [i for i in cands if toks[i][0][-1] in ".?!" and toks[i + 1][1] - toks[i][2] >= 0.08]
            if not ends and end_s - self.commit_s > 24 and cands:
                ends = [max(cands, key=lambda i: toks[i + 1][1] - toks[i][2])]
            if ends:
                i = ends[-1]
                text = " ".join(w[0] for w in toks[:i + 1])
                with self.cond:
                    self.locked += self._blocks(text)
                    self.commit_s = (toks[i][2] + toks[i + 1][1]) / 2
                toks = toks[i + 1:]
        with self.cond:
            self.rest = " ".join(w[0] for w in toks).strip()

    @staticmethod
    def _words(toks):
        """Join word pieces into words with times."""
        out, gap = [], True          # a space can come as a token of its own
        for t, s, e in toks:
            if t.strip():
                if gap or t.startswith(" "):
                    out.append([t.strip(), s, e])
                else:
                    out[-1][0] += t
                    out[-1][2] = e
            gap = t.endswith(" ")
        return out

    # --- tidy-up ------------------------------------------------------------
    def _blocks(self, text):
        out, cur = [], ""
        for sent in re.split(r"(?<=[.?!])\s+", text.strip()):
            cur = (cur + " " + sent).strip()
            if len(cur.split()) >= self.BLOCK_WORDS:
                out.append(cur); cur = ""
        if cur:
            if out and len(cur.split()) < 4:
                out[-1] += " " + cur
            else:
                out.append(cur)
        return out

    def _all_blocks(self):
        return [b for b in self.locked + self._blocks(self.rest) if b]

    def _tidy_loop(self):
        while True:
            with self.cond:
                def todo():
                    # once he lets go, wait for the last listen before tidying
                    if self.final and not self.asr_done.is_set():
                        return None
                    return next((b for b in self._all_blocks() if b not in self.cache), None)
                self.cond.wait_for(lambda: self.closed or todo() or (self.asr_done.is_set()), timeout=1)
                b = todo()
                if self.closed or (b is None and self.asr_done.is_set()):
                    return
            if b is None:
                continue
            res = (b, False)
            if self.tidy_on:
                try:
                    res = self.tidy_fn(b, "")
                except Exception as e:
                    self.error = e
            with self.cond:
                self.cache[b] = res
                self.cond.notify_all()

    # --- let go ---------------------------------------------------------
    def finish(self, timeout: float = 0.4, asr_timeout: float = 60.0, on_raw=None):
        """Returns (raw, tidied). Blocks not tidied `timeout` s after release
        (small minimum once the speech is in) are cleaned by simple rules."""
        from .tidy import polish, quick_clean
        t0 = time.time()
        with self.lock:
            n, unheard = len(self.buf), self.buf[self.want:].copy()
        with self.cond:
            # only listen again if something was said since the last listen
            if len(unheard) and (self.want == 0 or frame_rms(unheard).max(initial=0) >= max(self._quiet(unheard) * 0.8, 0.0012)
                                 or len(unheard) < FRAME):
                self.want = n
            self.final = True
            self.cond.notify_all()
        if not self.asr_done.wait(asr_timeout):
            self.closed = True
            raise TimeoutError("speech-to-text took too long")
        with self.cond:
            blocks = self._all_blocks()
        raw = " ".join(blocks)
        if on_raw and raw:
            on_raw(raw)
        with self.cond:
            self.cond.wait_for(lambda: all(b in self.cache for b in blocks),
                               timeout=max(0.1, timeout - (time.time() - t0)))
            self.closed = True
            self.cond.notify_all()
            res = [self.cache.get(b) or (quick_clean(b), False) for b in blocks]
        self.tidy_parts = [r[0] for r in res]
        self.used_model = [r[1] for r in res]
        tidy, para = "", 0
        for p in (p.strip() for p in self.tidy_parts):
            if not p:
                continue
            brk = para >= self.PARA_WORDS and tidy[-1:] in (".", "?", "!")   # never mid-sentence
            tidy = tidy + "\n\n" + p if brk else (tidy + " " + p).strip()
            para = (0 if brk else para) + len(p.split())
        return raw, polish(tidy)

    @property
    def audio(self):
        with self.lock:
            return self.buf.copy()
