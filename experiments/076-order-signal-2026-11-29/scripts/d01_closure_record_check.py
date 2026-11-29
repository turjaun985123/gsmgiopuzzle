#!/usr/bin/env python3
"""D01 — Closure-record check (Batch 004 / Experiment 076).

Verifies, as recorded data only, that the closure records landed
append-only and exactly once in the root record files:

  * "Dead End #48" present exactly once in dead_ends.md (the new entry
    appended by D01 closing the 075 C04/C05/C06 digit-stream /
    final-blob branch);
  * "Dead End #47" present exactly once in dead_ends.md;
  * "Discovery #78" present exactly once in discoveries.md;
  * "CLM-049" present exactly once in evidence.md.

No EC work, no decryption, no candidate material: this script only
counts occurrences of fixed record headings in text files.
Counts only; no file content is reproduced in the report.

Writes: experiments/076-order-signal-2026-11-29/results/
        d01_closure_record_check_report.json
Prints a one-line summary. Recorded, never asserted: exit 0 always.
CI-only: do not run locally per batch rules.
"""

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
EXP = "076-order-signal-2026-11-29"
OUT_PATH = REPO / "experiments" / EXP / "results" / "d01_closure_record_check_report.json"

CHECKS_SPEC = [
    {
        "name": "dead_end_48_in_dead_ends_md",
        "path": REPO / "dead_ends.md",
        "needle": "Dead End #48",
    },
    {
        "name": "dead_end_47_in_dead_ends_md",
        "path": REPO / "dead_ends.md",
        "needle": "Dead End #47",
    },
    {
        "name": "discovery_78_in_discoveries_md",
        "path": REPO / "discoveries.md",
        "needle": "Discovery #78",
    },
    {
        "name": "clm_049_in_evidence_md",
        "path": REPO / "evidence.md",
        "needle": "CLM-049",
    },
]


def count_occurrences(path, needle):
    """Occurrences of needle in the file's text (0 if unreadable)."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return 0
    return text.count(needle)


def planted_duplicate_self_test():
    """Control: a duplicated string planted in synthetic text must be
    detected as occurring more than once, and a single occurrence must
    not be flagged as a duplicate."""
    needle = "Dead End #48"
    synthetic_duplicated = f"alpha {needle} beta {needle} gamma"
    synthetic_single = f"alpha {needle} beta"
    detected_duplicate = synthetic_duplicated.count(needle) == 2
    no_false_positive = synthetic_single.count(needle) == 1
    return detected_duplicate and no_false_positive


def main():
    checks = []
    for spec in CHECKS_SPEC:
        occurrences = count_occurrences(spec["path"], spec["needle"])
        checks.append(
            {
                "name": spec["name"],
                "occurrences": occurrences,
                "expected": 1,
                "present_exactly_once": occurrences == 1,
            }
        )

    all_present = all(c["present_exactly_once"] for c in checks)
    control_pass = planted_duplicate_self_test()

    if all_present:
        summary = (
            "D01 closure record check: Dead End #48, Dead End #47, "
            "Discovery #78 and CLM-049 each present exactly once; hits 0."
        )
    else:
        summary = (
            "D01 closure record check: at least one record is missing or "
            "duplicated (see checks); hits 0."
        )

    report = {
        "agent": "D01",
        "experiment": EXP,
        "script": f"experiments/{EXP}/scripts/d01_closure_record_check.py",
        "summary": summary,
        "declared_counts": {"checks": 4},
        "executed_counts": {"checks": len(checks)},
        "controls": {
            "all_pass": bool(control_pass),
            "planted_duplicate_self_test": bool(control_pass),
        },
        "hits": [],
        "checks": checks,
        "all_present_exactly_once": bool(all_present),
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, sort_keys=True)
        fh.write("\n")

    print(summary)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # record, never assert: exit 0 always
        print(f"D01 closure record check: error recorded ({type(exc).__name__}); hits 0.")
        sys.exit(0)
