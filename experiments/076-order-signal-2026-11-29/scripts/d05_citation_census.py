#!/usr/bin/env python3
"""D05 — LEAD91<->TAIL570 primary-citation census (Batch 004 / Experiment 076).

Question: does ANY primary text in the repo STATE a relation between the
two SalPhaseIon digit streams LEAD91 (compact[0:91]) and TAIL570
(compact[195:765], slices per 073 A07)?

PRIMARY-SET SELECTION RULE (the puzzle's own words only, following the
PRIMARY-QUOTED / PRIMARY-REPRODUCED discipline of 073 A01 and the primary
capture identified by 073 A07). A file is primary iff it matches one of:

  P1  derived/hints/ocr_*.txt
      — OCRs of the official author hint images (A01's hint sources).
  P2  derived/transcriptions/salphaseion/textarea_*.txt
      — transcriptions of the SalPhaseIon page textareas themselves.
  P3  raw/web/** with suffix .bin or .html
      — direct web captures of the puzzle's own pages/files (live +
        archive). Provenance .json sidecars are capture metadata, not
        puzzle words, and are excluded.
  P4  raw/github/*/working/**/*.txt
      — captured stage/page plaintexts held in the raw captures
        (phase2/phase3/phase3.2 stage texts and AES texts, the
        SalPhaseIon.txt and cosmic_duality.txt page captures).

Everything else is NOT primary and is excluded, in particular:
solver commentary and community notes wherever they live (root .md docs,
discoveries.md, experiments/** reports and agent files, raw/github solver
READMEs / notebooks / code / issue bodies+comments / analysis dirs /
unverified notes), and derived analysis outputs
(derived/transcriptions/**/region_analysis.json, *.hex, *.json).

SEARCH: every primary file is scanned line by line for SEARCH_TERMS
(case-insensitive). A line matching >= 1 term is recorded as a candidate
passage {file, line, excerpt}. A line is a RELATION candidate (a "hit")
iff it contains >= 1 LEAD-side anchor AND >= 1 TAIL-side anchor, or the
two anchor groups co-occur within a 3-line window (recorded at the
window's first line). Generic terms (yellow, blue, primes, digit stream,
lead, tail, 91, 570, salphaseion) are searched and their passages
recorded, but they do NOT by themselves state a relation between the two
streams and never trigger CITED on their own.

VERDICT: CITED iff >= 1 relation hit exists; otherwise NOT CITED.

CONTROLS:
  (a) positive — the phrase "zeroed out" must be found in the primary
      set (verified by reading derived/hints/ocr_2021-12-25.txt, line 3:
      "some characters need to be 'zeroed out'").
  (b) negative — the nonsense term "qzxwvkj" must return zero passages.

Writes results/d05_citation_census_report.json, prints a one-line
summary, and exits 0 always (per assignment). Stdlib only.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments" / "076-order-signal-2026-11-29"
OUT = EXP / "results" / "d05_citation_census_report.json"

# --- Search terms (exact list; 26 terms) -----------------------------------
LEAD_ANCHORS = [
    "LEAD91", "first 91", "leading 91", "first91",
    "91-digit", "91 digit", "[0:91]", "0:91",
]  # 8
TAIL_ANCHORS = [
    "TAIL570", "last 570", "final 570",
    "570-digit", "570 digit", "[195:765]", "195:765",
]  # 7
GENERIC_TERMS = [
    "lead", "tail", "digit stream", "digit streams", "yellow", "blue",
    "primes", "prime", "salphaseion", "570", "91",
]  # 11
SEARCH_TERMS = LEAD_ANCHORS + TAIL_ANCHORS + GENERIC_TERMS  # 26

DECLARED_COUNTS = {"primary_files": 58, "search_terms": 26}

CONTROL_TERM = "zeroed out"
CONTROL_FILE = "derived/hints/ocr_2021-12-25.txt"
NONSENSE_TERM = "qzxwvkj"
EXCERPT_MAX = 240


def term_pattern(term: str) -> re.Pattern:
    # Word-boundary match for alphanumeric terms so e.g. "91" does not
    # fire inside longer digit runs or base64 gibberish; literal match
    # for bracket/colon slice terms.
    if term[0].isalnum():
        return re.compile(r"\b" + re.escape(term) + r"\b", re.IGNORECASE)
    return re.compile(re.escape(term), re.IGNORECASE)


TERM_PATTERNS = {t: term_pattern(t) for t in SEARCH_TERMS}
LEAD_PATS = [TERM_PATTERNS[t] for t in LEAD_ANCHORS]
TAIL_PATS = [TERM_PATTERNS[t] for t in TAIL_ANCHORS]
CONTROL_PAT = term_pattern(CONTROL_TERM)
NONSENSE_PAT = term_pattern(NONSENSE_TERM)


def enumerate_primary_files() -> list[Path]:
    """Apply selection rules P1-P4; return repo-relative paths, sorted."""
    files: set[Path] = set()
    # P1 — official hint OCRs
    files.update(p.relative_to(ROOT) for p in (ROOT / "derived" / "hints").glob("ocr_*.txt"))
    # P2 — SalPhaseIon textarea transcriptions
    sal = ROOT / "derived" / "transcriptions" / "salphaseion"
    files.update(p.relative_to(ROOT) for p in sal.glob("textarea_*.txt"))
    # P3 — direct web captures of puzzle pages/files
    web = ROOT / "raw" / "web"
    for p in web.rglob("*"):
        if p.is_file() and p.suffix.lower() in {".bin", ".html"}:
            files.add(p.relative_to(ROOT))
    # P4 — captured stage/page plaintexts in the raw github captures
    gh = ROOT / "raw" / "github"
    for p in gh.rglob("*.txt"):
        if "working" in p.relative_to(ROOT).parts:
            files.add(p.relative_to(ROOT))
    return sorted(files)


def read_lines(path: Path) -> list[str]:
    try:
        return path.read_bytes().decode("utf-8", errors="replace").splitlines()
    except OSError:
        return []


def excerpt(line: str) -> str:
    line = line.strip()
    return line if len(line) <= EXCERPT_MAX else line[:EXCERPT_MAX] + "…"


def main() -> int:
    primary_files = enumerate_primary_files()
    passages: list[dict] = []
    hits: list[dict] = []
    control_locations: list[dict] = []
    nonsense_passages = 0

    for rel in primary_files:
        lines = read_lines(ROOT / rel)
        rel_posix = rel.as_posix()
        # Per-line anchor presence, for the 3-line co-occurrence window.
        lead_at = [any(p.search(ln) for p in LEAD_PATS) for ln in lines]
        tail_at = [any(p.search(ln) for p in TAIL_PATS) for ln in lines]
        for i, line in enumerate(lines):
            matched = [t for t in SEARCH_TERMS if TERM_PATTERNS[t].search(line)]
            if CONTROL_PAT.search(line):
                control_locations.append(
                    {"file": rel_posix, "line": i + 1, "excerpt": excerpt(line)}
                )
            if NONSENSE_PAT.search(line):
                nonsense_passages += 1
            if matched:
                passages.append(
                    {
                        "file": rel_posix,
                        "line": i + 1,
                        "excerpt": excerpt(line),
                        "matched_terms": matched,
                    }
                )
            # Relation: same line, or anchors within a 3-line window.
            window = range(max(0, i - 2), min(len(lines), i + 3))
            if (lead_at[i] and tail_at[i]) or (
                any(lead_at[j] for j in window) and any(tail_at[j] for j in window)
                and (lead_at[i] or tail_at[i])
            ):
                hits.append(
                    {
                        "file": rel_posix,
                        "line": i + 1,
                        "excerpt": excerpt(line),
                        "matched_terms": matched,
                        "basis": "lead_anchor+tail_anchor co-occur (line or 3-line window)",
                    }
                )

    # De-duplicate window hits on (file, line).
    seen: set[tuple[str, int]] = set()
    uniq_hits = []
    for h in hits:
        key = (h["file"], h["line"])
        if key not in seen:
            seen.add(key)
            uniq_hits.append(h)
    hits = uniq_hits

    controls = {
        "positive_control_term": CONTROL_TERM,
        "positive_control_expected_file": CONTROL_FILE,
        "positive_control_found": len(control_locations) > 0,
        "positive_control_locations": control_locations,
        "nonsense_term": NONSENSE_TERM,
        "nonsense_passages": nonsense_passages,
        "nonsense_zero": nonsense_passages == 0,
    }
    controls["all_pass"] = bool(
        controls["positive_control_found"] and controls["nonsense_zero"]
    )

    verdict = "CITED" if hits else "NOT CITED"
    executed_counts = {
        "primary_files": len(primary_files),
        "search_terms": len(SEARCH_TERMS),
    }
    summary = (
        f"D05 citation census: {len(primary_files)} primary files, "
        f"{len(SEARCH_TERMS)} search terms, {len(passages)} candidate "
        f"passages, {len(hits)} relation hits, verdict {verdict}, "
        f"controls all_pass={controls['all_pass']}"
    )

    report = {
        "agent": "D05",
        "experiment": "076-order-signal-2026-11-29",
        "script": "experiments/076-order-signal-2026-11-29/scripts/d05_citation_census.py",
        "summary": summary,
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": executed_counts,
        "controls": controls,
        "hits": hits,
        "verdict": verdict,
        "passages": [
            {"file": p["file"], "line": p["line"], "excerpt": p["excerpt"]}
            for p in passages
        ],
        "primary_files": [p.as_posix() for p in primary_files],
        "primary_set_rule": (
            "P1 derived/hints/ocr_*.txt; P2 derived/transcriptions/"
            "salphaseion/textarea_*.txt; P3 raw/web/** suffix .bin/.html; "
            "P4 raw/github/*/working/**/*.txt. Solver commentary, root "
            "docs, experiment reports, issue bodies/comments, notebooks, "
            "code and derived analysis outputs are NOT primary."
        ),
        "search_terms": SEARCH_TERMS,
        "lead_anchors": LEAD_ANCHORS,
        "tail_anchors": TAIL_ANCHORS,
        "generic_terms": GENERIC_TERMS,
        "passage_matched_terms": passages,
        "notes": [
            "CITED requires a lead-anchor + tail-anchor co-occurrence "
            "(same line or 3-line window) in a primary file; generic-term "
            "passages are recorded but never trigger CITED alone.",
            "LEAD91/TAIL570 and the slice notations are solver-side names "
            "(073 A07 / sal_regions.json registry), not author vocabulary; "
            "the anchor lists include them plus phrasing aliases so any "
            "primary use of equivalent phrasing would still be caught.",
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(summary)
    return 0  # Exit 0 always, per assignment.


if __name__ == "__main__":
    sys.exit(main())
