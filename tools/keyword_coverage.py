#!/usr/bin/env python3
"""Keyword coverage of a CV text layer against a posting's requirement list.

/apply Step 2a builds the requirement map and Step 5d checks it on the compiled
PDF. This tool does the mechanical half of 5d: which of the posting's terms
appear in the extracted CV text, so the coverage number in the final report is
counted, not estimated.

Usage:
  python3 tools/keyword_coverage.py --text cv/main_x.txt --keywords keywords.json [--json]

keywords.json: [{"term": "RAG", "priority": "required", "aliases": ["retrieval-augmented generation"]}, ...]
`priority` is "required" or "preferred". `aliases` are optional extra spellings
of the SAME term (an acronym and its expansion, a Spanish and English form); a
real synonym is a judgment call left to Claude, not to this tool.

Matching folds case and accents and ignores punctuation spacing, and needs whole
words (so "R" does not match "RAG"). Exit 0 always on valid input, 1 on bad
input, 2 on usage.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path


def fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower()
    text = re.sub(r"[^a-z0-9+#.]+", " ", text)
    return f" {' '.join(text.split())} "


def found(term: str, haystack: str) -> bool:
    needle = fold(term).strip()
    if not needle:
        return False
    return re.search(r"(?<![a-z0-9])" + re.escape(needle) + r"(?![a-z0-9])", haystack) is not None


def coverage(text: str, keywords: list[dict]) -> dict:
    hay = fold(text)
    rows, by_prio = [], {"required": [0, 0], "preferred": [0, 0]}
    for kw in keywords:
        term = str(kw.get("term", "")).strip()
        if not term:
            raise ValueError("every keyword needs a non-empty 'term'")
        prio = kw.get("priority", "required")
        if prio not in by_prio:
            raise ValueError(f"{term}: priority must be 'required' or 'preferred'")
        spellings = [term] + [str(a) for a in kw.get("aliases", []) if str(a).strip()]
        hit = next((s for s in spellings if found(s, hay)), None)
        by_prio[prio][1] += 1
        by_prio[prio][0] += hit is not None
        rows.append({"term": term, "priority": prio, "covered": hit is not None, "matched": hit})
    pct = {p: (round(100 * c / t) if t else None) for p, (c, t) in by_prio.items()}
    return {"rows": rows, "required_pct": pct["required"], "preferred_pct": pct["preferred"],
            "missing_required": [r["term"] for r in rows if r["priority"] == "required" and not r["covered"]]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--text", required=True, type=Path)
    ap.add_argument("--keywords", required=True, type=Path)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        text = args.text.read_text(encoding="utf-8")
        keywords = json.loads(args.keywords.read_text(encoding="utf-8"))
        if not isinstance(keywords, list):
            raise ValueError("keywords file must hold a JSON list")
        result = coverage(text, keywords)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    for r in result["rows"]:
        mark = "OK " if r["covered"] else "-- "
        print(f"{mark}[{r['priority']}] {r['term']}" + (f"  (as '{r['matched']}')" if r["matched"] and r["matched"] != r["term"] else ""))
    print(f"required: {result['required_pct']}%  preferred: {result['preferred_pct']}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
