"""Remove half-words, stutters and restarts by rule. Only drops something when
the same words follow straight after. Hedges like "I don't know" stay: Wispr
keeps 87% of Charlie's, and they carry meaning."""
import re

DOUBLE_OK = set("no very really so had that bye ha yeah more now never ever again please go many much long far one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand".split())
VALID_SHORT = set("a b c d e i am an as at be by do go he hi if in is it me my no of oh ok on or so to up us we tv pc ai ui id uk ad vs pm kg cm mm gb tb hd ig yt db pr ex x all and any are ask bad bag big box but buy can car cut day did end far few for fun get got had has her hey him his hot how its let lot low man may men mix mod new not now off old one our out own pay put red run sad saw say see set she sit six son sun tap ten the tie too top try two use via was way web who why win yes yet you".split())
GAP_OK = set("a an the to of like um uh er just and so is was it that".split())
FILL = re.compile(r"^(?:um+|uh+|uhm|erm|er|ah|hmm+)[,.]?$", re.I)
n = lambda t: re.sub(r"[^a-z0-9']", "", t.lower().replace("’", "'"))
ends = lambda t: t[-1:] in ".?!"


LIKE_AFTER = set("i you we they he she it would id i'd you'd we'd they'd don't didn't doesn't do does really to look looks looked looking feel feels felt feeling something somebody someone anything stuff things thing more just not is was be isn't sounds sound seems that's it's i'm seem stuff exactly people acts act act's kind same much nothing that quite still both did also never always who".split())
LIKE_OBJ = set("this that these those him her it me you them us".split())


def filler_like(W, i):
    """Is W[i] ("like") just filler? Tuned against what Wispr kept for Charlie."""
    b, brk = (n(W[i - 1]), W[i - 1][-1] in ",.?!;:") if i else ("", True)
    a = n(W[i + 1]) if i + 1 < len(W) else ""
    if not a:
        return False
    if a in LIKE_OBJ or (a == "the" and (brk or b == "and")):
        return False
    if b == "of" and i > 1 and n(W[i - 2]) in ("kind", "sort") and a in ("and", "the", "how", "or"):
        return False
    return brk or b not in LIKE_AFTER


def clean(text: str) -> str:
    W = [t for t in text.split() if not FILL.match(t)]
    i = 0
    while i < len(W):                                # half-words: "th they're", "a f faceless"
        w = n(W[i])
        if (0 < len(w) <= 4 and w.isalpha() and W[i] == W[i].lower() and w not in VALID_SHORT
                and W[i][-1] not in ".?!" and (len(w) <= 2 or n(W[i + 1] if i + 1 < len(W) else "").startswith(w))
                and any(len(n(x)) > len(w) and n(x).startswith(w) for x in W[i + 1:i + 4])
                and (len(w) <= 2 or len(n(W[i + 1])) > len(w) + 1) and w not in ("some", "any", "with", "here", "there", "over", "them", "your", "then", "when", "ever", "down", "back", "fire", "head", "work", "after")):
            # words of 3-4 letters are only half-words if they aren't words: be strict
            if len(w) <= 2 or not _is_word(w):
                del W[i]; continue
        i += 1
    i = 0
    while i < len(W):
        if n(W[i]) == "like" and W[i][-1] not in ".?!" and filler_like(W, i):
            cap = W[i][0] == "L"
            del W[i]
            if cap and i < len(W):
                W[i] = W[i][:1].upper() + W[i][1:]
            continue
        i += 1
    changed = True
    while changed:                                   # restarts: "his is a his is faceless"
        changed = False
        for k in (5, 4, 3, 2, 1):
            for i in range(len(W) - 2 * k + 1):
                a = [n(x) for x in W[i:i + k]]
                if not all(a):
                    continue
                for gap in ((0, 1) if k >= 2 else (0,)):
                    j = i + k + gap
                    if [n(x) for x in W[j:j + k]] != a or any(ends(x) for x in W[i:j]):
                        continue
                    if gap and not all(n(x) in GAP_OK for x in W[i + k:j]):
                        continue
                    if k == 1 and (a[0] in DOUBLE_OK or a[0].isdigit()):
                        continue
                    if k > 1 and all(x in DOUBLE_OK or x.isdigit() for x in a):
                        continue
                    cap = W[i][0].isupper()
                    del W[i:j]
                    if cap:
                        W[i] = W[i][:1].upper() + W[i][1:]
                    changed = True
                    break
                if changed: break
            if changed: break
    return " ".join(W)


try:
    _DICT = {l.strip().lower() for l in open("/usr/share/dict/words") if len(l) <= 5}
except OSError:
    _DICT = None


def _is_word(w):
    return True if _DICT is None else w in _DICT
