"""Charlie's words: what the speech model mishears -> what he means.
Edit names.json; it's re-read when it changes."""
import json
import re
from pathlib import Path

FILE = Path(__file__).with_name("names.json")
_cache = (None, [])
# only a name before these; otherwise "I want to see dance videos" would break
ONLY_BEFORE = {"see dance": r"(?=\s+(?:mini|pro|lite|fast|\d|one|two|three|four))"}


def _rules():
    global _cache
    try:
        stamp = FILE.stat().st_mtime
        if stamp != _cache[0]:
            rules = []
            for name, heard in json.loads(FILE.read_text()).items():
                for h in {name.lower(), *[x.lower() for x in heard]}:
                    body = r"[\s,\-]+".join(re.escape(w) for w in re.split(r"[\s\-]+", h))
                    rules.append((len(h), re.compile(r"(?<![\w'])" + body + r"(?![\w])" + ONLY_BEFORE.get(h, ""), re.I), name))
            _cache = (stamp, [r[1:] for r in sorted(rules, key=lambda r: -r[0])])
    except Exception:
        pass            # a broken list must never stop a dictation
    return _cache[1]


def fix(text: str) -> str:
    for rx, name in _rules():
        def sub(m):
            starts = not m.string[:m.start()].strip() or m.string[:m.start()].rstrip()[-1:] in ".?!"
            return name[:1].upper() + name[1:] if starts else name
        text = rx.sub(sub, text)
    return text
