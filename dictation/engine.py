"""Speech-to-text that works while Charlie is still talking.

Audio arrives in small blocks. Whenever he pauses (a short silence after a few
seconds of speech), that piece is cut off and sent to Parakeet straight away,
and the piece's text goes on to the tidy-up model. When he lets go of Fn only
the last unfinished piece is left to do, which is why the text lands fast.
"""
import queue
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
        from parakeet_mlx.audio import get_logmel
        self.mx, self.get_logmel = mx, get_logmel
        self.model = from_pretrained(repo)

    def _run(self, audio):
        mel = self.get_logmel(self.mx.array(audio.astype(np.float32)), self.model.preprocessor_config)
        return self.model.generate(mel)[0].text.strip()

    def __call__(self, audio: np.ndarray) -> str:
        if len(audio) < SR // 5:
            return ""
        return self.pool.submit(self._run, audio).result()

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
    """One hold of the Fn key."""

    MIN_SEG_S = 2.5      # don't cut pieces shorter than this
    MAX_SEG_S = 18.0     # always cut by this length, at the quietest spot
    PAUSE_S = 0.30       # a pause this long is a cut point

    def __init__(self, asr: Parakeet, tidy_fn, tidy_on: bool = True):
        self.asr, self.tidy_fn, self.tidy_on = asr, tidy_fn, tidy_on
        self.buf = np.zeros(0, dtype=np.float32)
        self.cut = 0                     # samples already sent to ASR
        self.lock = threading.Lock()
        self.raw_parts: list[str] = []
        self.tidy_parts: list[str] = []
        self.used_model = []
        self.asr_q: queue.Queue = queue.Queue()
        self.tidy_q: queue.Queue = queue.Queue()
        self.done = threading.Event()
        self.asr_done = threading.Event()
        self.error: Exception | None = None
        self.asr_error: Exception | None = None   # part of the audio has no text
        self.committed_raw = 0                    # raw words already tidied and locked in
        self.noise = 0.004
        self.closed = False
        threading.Thread(target=self._asr_worker, daemon=True).start()
        threading.Thread(target=self._tidy_worker, daemon=True).start()

    # --- audio in -------------------------------------------------------
    def feed(self, block: np.ndarray):
        with self.lock:
            self.buf = np.concatenate([self.buf, block.reshape(-1).astype(np.float32)])
            pending = self.buf[self.cut:]
        if len(pending) >= self.MIN_SEG_S * SR:
            c = self._find_cut(pending)
            if c:
                self._send(self.cut, self.cut + c)

    def _thresh(self, rms):
        floor = np.percentile(rms, 10) if len(rms) > 20 else self.noise
        self.noise = 0.9 * self.noise + 0.1 * floor
        return max(self.noise * 3.0, 0.0015)

    def _find_cut(self, pending: np.ndarray):
        rms = frame_rms(pending)
        th = self._thresh(rms)
        quiet = rms < th
        need = int(self.PAUSE_S * SR / FRAME)
        start = int(self.MIN_SEG_S * SR / FRAME)
        run = 0
        for i in range(start, len(quiet)):
            run = run + 1 if quiet[i] else 0
            if run >= need:
                return (i - run // 2) * FRAME  # middle of the pause
        if len(pending) >= self.MAX_SEG_S * SR:
            lo = start + int(np.argmin(rms[start:]))
            return lo * FRAME
        return None

    def _send(self, a: int, b: int):
        with self.lock:
            seg = self.buf[a:b].copy()
            self.cut = b
        self.asr_q.put(seg)

    # --- workers ----------------------------------------------------------
    def _asr_worker(self):
        while True:
            seg = self.asr_q.get()
            if seg is None:
                self.asr_done.set()
                self.tidy_q.put(None)
                return
            try:
                rms = frame_rms(seg)
                if len(rms) and rms.max() < max(self.noise * 4, 0.002):
                    continue  # silence only
                text = self.asr(seg)
            except Exception as e:  # keep going; the recording is on disk
                self.error = self.asr_error = e
                text = ""
            if text:
                self.raw_parts.append(text)
                self.tidy_q.put(text)

    PARA_WORDS = 70      # start a new paragraph after about this many words
    COMMIT_WORDS = 30    # tidy and lock in finished sentences in blocks this big

    def _tidy_worker(self):
        """Tidy big finished blocks for good; guess-tidy the unfinished rest.

        At every pause the unfinished words are tidied speculatively. If he
        lets go without saying more, that guess is already the answer.
        """
        pending = ""          # raw words not yet locked in
        guess = (None, None)  # (raw it was made from, tidied text)
        finished = False
        while not finished:
            items = [self.tidy_q.get()]
            while not self.tidy_q.empty():
                items.append(self.tidy_q.get())
            if None in items:
                finished = True
                items = [i for i in items if i is not None]
            for t in items:
                pending = (pending + " " + t).strip()
            if not pending:
                continue
            words = pending.split()
            cut = max(pending.rfind(". "), pending.rfind("? "), pending.rfind("! "))
            if pending[-1] in ".?!":
                cut = len(pending) - 1
            if not finished and len(words) >= self.COMMIT_WORDS and cut > 0 \
                    and len(pending[:cut + 1].split()) >= self.COMMIT_WORDS * 2 // 3:
                # lock in the finished sentences; keep the unfinished rest pending
                done_part, pending = pending[:cut + 1], pending[cut + 1:].strip()
                self._commit(guess[1] if guess[0] == done_part else self._tidy(done_part), done_part)
                guess = (None, None)
                if pending and self.tidy_q.empty():
                    guess = (pending, self._tidy(pending))
            elif finished:
                if guess[0] == pending:
                    self._commit(guess[1], pending)
                elif guess[0] and pending.startswith(guess[0]):
                    # only the words said since the last pause still need tidying
                    rest = pending[len(guess[0]):].strip()
                    self._commit(guess[1], guess[0])
                    self._commit(self._tidy(rest), rest)
                else:
                    self._commit(self._tidy(pending), pending)
                pending = ""
            elif self.tidy_q.empty():
                guess = (pending, self._tidy(pending))
        self.done.set()

    def _tidy(self, raw):
        if not self.tidy_on:
            return (raw, False)
        try:
            return self.tidy_fn(raw, "")
        except Exception as e:
            self.error = e
            return (raw, False)

    def _commit(self, res, raw):
        out, used = res
        with self.lock:
            if self.closed:
                return
            self.tidy_parts.append(out)
            self.used_model.append(used)
            self.committed_raw += len(raw.split())

    # --- let go ---------------------------------------------------------
    def finish(self, timeout: float = 0.6, asr_timeout: float = 60.0, on_raw=None):
        """Returns (raw, tidied). If tidy-up isn't done `timeout` after
        release (with a small minimum once the speech is in), only the untidied tail is cleaned by simple rules."""
        t0 = time.time()
        with self.lock:
            end = len(self.buf)
        if end > self.cut:
            self._send(self.cut, end)
        self.asr_q.put(None)
        if not self.asr_done.wait(asr_timeout):
            raise TimeoutError("speech-to-text took too long")
        raw = " ".join(self.raw_parts).strip()
        if on_raw and raw:
            on_raw(raw)               # raw text is on disk before we wait for tidy-up
        if not self.done.wait(max(0.1, timeout - (time.time() - t0))):
            from .tidy import quick_clean
            with self.lock:
                self.closed = True
                tail = " ".join(raw.split()[self.committed_raw:])
                if tail:
                    self.tidy_parts.append(quick_clean(tail))
                    self.used_model.append(False)
        return self.result()

    def result(self):
        raw = " ".join(self.raw_parts).strip()
        # long dictations get paragraph breaks between blocks, like Wispr
        tidy, para = "", 0
        for p in (p.strip() for p in self.tidy_parts):
            if not p:
                continue
            if tidy and para >= self.PARA_WORDS:
                tidy, para = tidy + "\n\n" + p, 0
            else:
                tidy = (tidy + " " + p).strip()
            para += len(p.split())
        return raw, tidy

    @property
    def audio(self):
        with self.lock:
            return self.buf.copy()
