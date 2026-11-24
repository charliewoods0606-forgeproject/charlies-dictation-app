"""Word-level guard: the tidy-up model may fix punctuation, remove fillers and
stutters, and write numbers/emoji. Any other change is undone, so it can't
lose or invent what Charlie said."""
import re
from difflib import SequenceMatcher

FILL = {"um", "umm", "uh", "uhm", "erm", "er", "ah", "hmm", "like"}
LIKE_KEEP = set("i you we they he she it would id i'd you'd we'd they'd don't didn't do really to look looks looked feel feels felt something stuff things more just not is was be sounds seems that".split())
EQUIV = {"wanna": "want to", "gonna": "going to", "kinda": "kind of", "gotta": "got to",
         "'cause": "because", "cause": "because", "'em": "them", "alright": "all right"}
UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: i * 10 for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
NUM_GLUE = {"pound", "pounds", "percent", "point", "dollars", "and", "to"}
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")


def norm(t):
    return re.sub(r"[^a-z0-9']", "", t.lower().replace("’", "'")).strip("'") if t.lower() not in ("'cause", "'em") else t.lower()


def number_values(words):
    """['seven','pound','ninety','nine'] -> [7, 99]; None if not just numbers."""
    vals, cur, seen = [], 0, False
    for w in (p for t in words for p in re.findall(r"[a-z]+|\d+", t.lower())):
        if w.isdigit(): 
            if seen: vals.append(cur)
            vals.append(int(w)); cur, seen = 0, False
        elif w in UNITS:
            if seen and (cur % 10 or (cur % 100 and UNITS[w] > 9) or cur == 0):
                vals.append(cur); cur = 0
            cur += UNITS[w]; seen = True
        elif w in TENS:
            if seen and cur % 100: vals.append(cur); cur = 0
            cur += TENS[w]; seen = True
        elif w == "hundred" and seen: cur *= 100
        elif w == "thousand" and seen: vals.append(cur * 1000); cur, seen = 0, False
        elif w in NUM_GLUE:
            if seen and w != "and": vals.append(cur); cur, seen = 0, False
        else: return None
    if seen: vals.append(cur)
    # "one thousand" + "two hundred" -> 1200
    out = []
    for v in vals:
        if out and out[-1] >= 1000 and out[-1] % 1000 == 0 and v < 1000 and "thousand" in [x.lower() for x in words]: out[-1] += v
        else: out.append(v)
    return out or None


def _same(rt, ot):
    r = " ".join(EQUIV.get(norm(t), norm(t)) for t in rt).split()
    o = " ".join(EQUIV.get(norm(t), norm(t)) for t in ot).split()
    if "".join(r) == "".join(o): return True      # "top down" / "top-down"
    if any(re.search(r"\d", t) for t in ot):
        rv = number_values([t.strip(".,?!").replace("-", " ") for t in rt])
        ov = [int(d) for d in re.findall(r"\d+", " ".join(ot).replace(",", ""))]
        left = re.sub(r"[\d£$%.,\-\s?!:;]", "", "".join(ot))
        return rv is not None and rv == ov and left in ("", "to")
    if EMOJI.search("".join(ot)):
        return bool(r) and r[-1] in ("emoji", "emojis") and len(r) <= 4 and len(ot) == 1
    return False


def _may_drop(R, i1, i2):
    n = [norm(t) for t in R]
    seg = n[i1:i2]; k = len(seg)
    if seg and (n[i2:i2 + k] == seg or n[max(0, i1 - k):i1] == seg): return True  # said twice
    i = i1
    while i < i2:
        w = n[i]
        if n[i:i + 2] == ["you", "know"] and i + 1 < i2 and R[i + 1].endswith(","): i += 2; continue
        if n[i:i + 2] == ["i", "mean"] and i + 1 < i2 and R[i + 1].endswith(","): i += 2; continue
        if w == "like":
            before = n[i - 1] if i and not R[i - 1].endswith((",", ".", "?", "!")) else ""
            after = n[i + 1] if i + 1 < len(n) else ""
            if before in LIKE_KEEP or (before and after in ("this", "that", "these", "those", "him", "her", "it", "me", "you", "them", "us", "")): return False
        stutter = i + 1 < len(n) and 0 < len(w) <= 2 and w not in ("a", "i", "no", "we", "he", "it", "so", "to", "of", "in", "on", "at", "is", "my", "me", "or", "if", "up", "do", "go", "an", "as", "be", "by", "us") and n[i + 1].startswith(w) and not w.isdigit()
        rep = i + 1 < len(n) and n[i + 1] == w
        if not (w in FILL or w == "" or stutter or rep): return False
        i += 1
    return True


def merge(raw, out):
    """Keep the model's allowed edits; put Charlie's words back for the rest.
    Returns (text, number of edits undone)."""
    paras = out.replace("\n\n", "   ")
    R = raw.split(); O = [t for t in paras.split()]
    O = [t for t in O if t != " "]
    res, undone = [], 0
    for op, i1, i2, j1, j2 in SequenceMatcher(None, [norm(t) for t in R], [norm(t) for t in O], autojunk=False).get_opcodes():
        r, o = R[i1:i2], O[j1:j2]
        if op == "equal" or (op == "replace" and _same(r, o)): res += o
        elif op == "delete" and _may_drop(R, i1, i2): pass
        elif op == "insert" and all(not norm(t) and not EMOJI.search(t) for t in o): res += o
        else:
            # don't leave a full stop the model put before words it dropped
            if res and i1 and res[-1][-1] in '.?!,' and R[i1 - 1][-1] not in '.?!,':
                res[-1] = res[-1].rstrip('.?!,')
            res += r
            undone += 1
    t = " ".join(res)
    t = re.sub(r"([.?!]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), t)
    return t, undone
