"""What the Fridge Grumbles at 2 AM.

Draft: the fridge complaining about being opened too often, which
is just its job description. Revision (second pass) gives it a diagnosis: the
midnight visitor is not hungry, he is avoiding his inbox in the
fridge light. The cheese is the specific detail; the inbox is the
truth everyone recognises at 2 AM.

Gate: 1 to 139 characters, one line. The audit layer (--selftest /
--audit) re-derives length, anchors, word shape and a SHA-256
digest twice and demands identical results. No network, no clock,
no randomness, standard library only.
"""

import hashlib
import json
import os
import sys

LINE = (
    "2 AM again? Fine, take the cheese. But we both know you're not "
    "hungry, you're just avoiding your inbox in my light."
)
LIMIT = 139
ANCHORS = ("2 AM", "cheese", "not hungry", "inbox")


def entry_line() -> str:
    """Return the text, refusing anything the gate would refuse."""
    line = LINE.strip()
    assert line, "entry must not be empty"
    assert 1 <= len(line) <= LIMIT, f"entry is {len(line)} chars, limit {LIMIT}"
    assert "\n" not in line, "entry must be one line"
    assert "\r" not in line, "entry must not contain a carriage return"
    assert line == LINE, "entry must not rely on runtime trimming"
    return line


def digest(line: str) -> str:
    """Short stable fingerprint of the exact entry bytes."""
    return hashlib.sha256(line.encode("utf-8")).hexdigest()[:16]


def word_stats(line: str) -> dict:
    """Word-level shape a human can sanity-check against the line."""
    words = line.split()
    lengths = [len(w.strip(".,;:!?\"'—")) for w in words]
    return {
        "words": len(words),
        "longest_word": max(lengths),
        "average_word_len": round(sum(lengths) / len(lengths), 2),
        "unique_words": len({w.lower().strip(".,;:!?\"'—") for w in words}),
    }


def anchor_check(line: str) -> dict:
    """Every load-bearing phrase must survive, in order."""
    positions = [line.index(a) for a in ANCHORS]
    return {"present": {a: (a in line) for a in ANCHORS},
            "in_order": positions == sorted(positions)}


def clause_profile(line: str) -> dict:
    """Grumble, cheese surrender, inbox diagnosis."""
    beats = ("2 AM again?", "take the cheese", "inbox")
    positions = [line.index(b) for b in beats]
    return {
        "beats": list(beats),
        "beat_positions": positions,
        "in_order": positions == sorted(positions),
        "opens_at_2am": line.startswith("2 AM"),
        "not_hungry": "not hungry" in line,
        "fridge_light": "in my light" in line,
    }


def audit(line: str) -> dict:
    """Full deterministic audit of the entry's shape and anchors."""
    report = {
        "chars": len(line),
        "limit": LIMIT,
        "headroom": LIMIT - len(line),
        "digest": digest(line),
        "long_digest": hashlib.sha256(line.encode("utf-8")).hexdigest(),
        "utf8_bytes": len(line.encode("utf-8")),
        "question_marks": line.count("?"),
        "periods": line.count("."),
    }
    report.update(word_stats(line))
    report["anchors"] = anchor_check(line)
    report["clauses"] = clause_profile(line)
    return report


def render_audit(report: dict) -> str:
    """Stable JSON rendering: sorted keys, fixed indentation."""
    return json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)


def selftest() -> int:
    """Run every invariant twice; both runs must agree exactly."""
    first = entry_line()
    second = entry_line()
    assert first == second, "entry_line is not deterministic"
    assert digest(first) == digest(second)
    report_a = audit(first)
    report_b = audit(second)
    assert report_a == report_b, "audit is not deterministic"
    assert render_audit(report_a) == render_audit(report_b)
    assert report_a["headroom"] >= 0
    assert all(report_a["anchors"]["present"].values())
    assert report_a["anchors"]["in_order"]
    assert first.startswith("2 AM again?")
    print(f"selftest ok: {len(first)}/{LIMIT} chars, digest {digest(first)}")
    print(render_audit(report_a))
    return 0


def write_entry(line: str) -> str:
    """Write entry.txt under MAKEFUN_OUTPUT_DIR (default /output)."""
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        out_dir = "output"
        os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.txt")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(line + "\n")
    return path


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if "--audit" in argv:
        print(render_audit(audit(entry_line())))
        return 0
    line = entry_line()
    path = write_entry(line)
    print(f"wrote {path}: {len(line)}/{LIMIT} chars, digest {digest(line)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
