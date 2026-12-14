"""Audit audio cut points against word-level timestamps (Python 3.10+)."""
import argparse
import json
import math
import sys
from pathlib import Path


def seconds(value):
    if isinstance(value, bool):
        raise ValueError("expected seconds, not a boolean")
    value = float(value)
    if not math.isfinite(value) or value < 0:
        raise ValueError("seconds must be finite and non-negative")
    return value


def load_words(data):
    if not isinstance(data, dict):
        raise ValueError("transcript must be a JSON object")
    if "words" in data:
        raw = data["words"]
    else:
        raw = [w for s in data["segments"] for w in s.get("words", [])]
    if not isinstance(raw, list) or not raw:
        raise ValueError("no word timestamps; export with word timestamps enabled")
    words = []
    for row in raw:
        start, end = seconds(row["start"]), seconds(row["end"])
        label = row.get("word", row.get("text", ""))
        if not isinstance(label, str) or not label.strip() or end <= start:
            raise ValueError("each word needs text and end > start")
        words.append((start, end, label.strip()))
    return sorted(words)


def audit(words, cuts, margin=0.12, max_gap=1.5):
    """Classify source-relative audio cuts; no inference from waveform."""
    if not words:
        raise ValueError("no word timestamps")
    margin, max_gap = seconds(margin), seconds(max_gap)
    if max_gap < margin:
        raise ValueError("max gap must be at least as large as margin")
    for cut in cuts:
        cut = seconds(cut)
        crossing = [w for w in words if w[0] < cut < w[1]]
        nearby = [w for w in words if min(abs(cut - w[0]), abs(cut - w[1])) <= margin + 1e-9]
        previous = max((w[1] for w in words if w[1] <= cut), default=None)
        following = min((w[0] for w in words if w[0] >= cut), default=None)
        if crossing:
            status = "inside_word"
            matched = crossing
        elif nearby:
            status = "near_word"
            matched = nearby
        elif previous is None or following is None or following - previous > max_gap:
            status = "unverified"
            matched = []
        else:
            status = "between_words"
            matched = []
        yield {"cut": cut, "status": status, "words": [
            {"start": a, "end": b, "word": c} for a, b, c in matched
        ], "previous_word_end": previous, "next_word_start": following}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transcript", type=Path, help="Whisper JSON or a top-level words array in a JSON object")
    parser.add_argument("cuts", nargs="+", type=float, help="source audio cut points in seconds")
    parser.add_argument("--margin", type=float, default=0.12, help="near-word threshold, seconds")
    parser.add_argument("--max-gap", type=float, default=1.5, help="long transcript gaps require review, seconds")
    parser.add_argument("--json", action="store_true", help="emit JSON for scripts")
    args = parser.parse_args()
    try:
        words = load_words(json.loads(args.transcript.read_text(encoding="utf-8-sig")))
        result = list(audit(words, args.cuts, args.margin, args.max_gap))
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, AttributeError) as error:
        print(f"cutguard: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=True))
    else:
        for row in result:
            labels = ", ".join(w["word"] for w in row["words"])
            suffix = f" ({labels})" if labels else ""
            print(f"{row['cut']:8.3f}s  {row['status']}{suffix}")
    return int(any(row["status"] != "between_words" for row in result))


if __name__ == "__main__":
    sys.exit(main())
