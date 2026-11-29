#!/usr/bin/env python3
"""C01 — wrong-stream census (Batch 003 / Experiment 075).

Scans the whole repo (text files only) for:
  * the literal wrong slice ``[194:764]`` / ``194:764`` / ``(194, 764)``,
  * references to ``analyze_salphaseion`` (producer / consumers),
  * references to its derived output ``region_analysis.json`` and its
    affected fields ``digit_stream_sample`` / ``digit_stream_a1zhex``,
  * the correct slice ``[195:765]`` (category-c control: mention-only or
    correct-data artifacts).

Classification (per PROTOCOL C01):
  (a) literally used the [194:764] slice / off-by-one stream,
  (b) used analyze_salphaseion.py outputs derived from it,
  (c) mentions the slice / script but used correct data.

Positive controls (must all hold, else exit 1):
  PC1  experiments/073.../agents/A07.md contains ``full[194:764]``
       (the historical identification of the wrong slice).
  PC2  experiments/074.../agents/B09.md contains ``digit_stream = full[194:764]``
       (the pre-fix line, quoted in the fix record).
  PC3  derived/transcriptions/salphaseion/region_analysis.json has
       ``digit_stream_sample`` starting with ``afaedg`` (the shifted
       stream: prepended compact[194]='a', TAIL570 itself starts ``faedg``).
  PC4  scripts/analyze_salphaseion.py currently contains ``full[195:765]``
       and does NOT contain ``full[194:764]`` (the B09 fix is in place).

Writes JSON to results/c01_wrong_stream_census_report.json and prints a
one-line summary. Stdlib only. No EC / address derivation.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments" / "075-digitstream-blobs-2026-11-29"
OUT = EXP / "results" / "c01_wrong_stream_census_report.json"

SKIP_DIRS = {".git", "__pycache__", "raw"}
TEXT_SUFFIXES = {".py", ".md", ".json", ".txt", ".yml", ".yaml"}

WRONG_PATTERNS = {
    "wrong_slice_bracket": re.compile(r"\[194:764\]"),
    "wrong_slice_colon": re.compile(r"194:764"),
    "wrong_slice_tuple": re.compile(r"\(\s*194\s*,\s*764\s*\)"),
}
CORRECT_SLICE = re.compile(r"\[195:765\]|195:765")
ANALYZE_REF = re.compile(r"analyze_salphaseion")
REGION_REF = re.compile(r"region_analysis")
AFFECTED_FIELDS = re.compile(r"digit_stream_sample|digit_stream_a1zhex")

# Files that are themselves the historical record of the wrong slice
# (073/074/075 docs and the B09 regression probe): mention, not use.
HISTORICAL_RECORD_PREFIXES = (
    "experiments/073-positional-decoder-2026-11-29/",
    "experiments/074-oracle-recheck-2026-11-29/",
    "experiments/075-digitstream-blobs-2026-11-29/",
)


def iter_text_files():
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        if rel.as_posix() == OUT.relative_to(ROOT).as_posix():
            continue
        yield rel, path


def classify(rel_posix: str, hits: dict) -> str:
    """Deterministic category assignment; manual overrides documented in C01.md."""
    if rel_posix == "derived/transcriptions/salphaseion/region_analysis.json":
        return "a_literal_wrong_stream_output"
    if rel_posix.startswith(HISTORICAL_RECORD_PREFIXES):
        return "c_mention_correct_data"
    if hits["wrong_slice"]:
        return "a_literal_wrong_stream"
    if hits["region_ref"] or hits["affected_fields"]:
        return "b_used_analyze_output"
    if hits["analyze_ref"]:
        return "b_used_analyze_output"  # reproducibility / pipeline consumer
    return "c_mention_correct_data"


def main() -> int:
    findings = []
    for rel, path in iter_text_files():
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        hits = {
            "wrong_slice": sorted(
                name for name, pat in WRONG_PATTERNS.items() if pat.search(text)
            ),
            "correct_slice": bool(CORRECT_SLICE.search(text)),
            "analyze_ref": bool(ANALYZE_REF.search(text)),
            "region_ref": bool(REGION_REF.search(text)),
            "affected_fields": bool(AFFECTED_FIELDS.search(text)),
        }
        if not any(hits.values()):
            continue
        lines = [
            i + 1
            for i, line in enumerate(text.splitlines())
            if any(
                pat.search(line)
                for pat in list(WRONG_PATTERNS.values())
                + [CORRECT_SLICE, ANALYZE_REF, REGION_REF, AFFECTED_FIELDS]
            )
        ]
        findings.append(
            {
                "artifact": rel.as_posix(),
                "category": classify(rel.as_posix(), hits),
                "hits": hits,
                "matching_lines": lines[:50],
            }
        )

    # ---- Positive controls -------------------------------------------------
    def read(rel: str) -> str:
        p = ROOT / rel
        return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""

    a07 = read("experiments/073-positional-decoder-2026-11-29/agents/A07.md")
    b09 = read("experiments/074-oracle-recheck-2026-11-29/agents/B09.md")
    region = read("derived/transcriptions/salphaseion/region_analysis.json")
    analyze_now = read("scripts/analyze_salphaseion.py")
    controls = {
        "PC1_a07_names_wrong_slice": "full[194:764]" in a07,
        "PC2_b09_quotes_prefix_line": "digit_stream = full[194:764]" in b09,
        "PC3_region_sample_is_shifted_afaedg": '"digit_stream_sample": "afaedg' in region,
        "PC4_analyze_now_fixed_195_765": (
            "full[195:765]" in analyze_now and "full[194:764]" not in analyze_now
        ),
    }
    controls_pass = all(controls.values())

    counts: dict[str, int] = {}
    for f in findings:
        counts[f["category"]] = counts.get(f["category"], 0) + 1

    report = {
        "experiment": "075-digitstream-blobs-2026-11-29",
        "agent": "C01",
        "assignment": "Census of artifacts that consumed analyze_salphaseion.py "
        "output or the wrong [194:764] SalPhaseIon digit stream",
        "positive_controls": controls,
        "positive_controls_all_pass": controls_pass,
        "counts_by_category": counts,
        "findings": findings,
        "notes": [
            "raw/ is excluded: primary captures are data, not consumers.",
            "073/074/075 records are classified (c): they document the wrong "
            "slice but their probes used the correct [195:765] stream.",
            "Category assignment for root docs is refined manually in "
            "agents/C01.md (procedural vs substantive consumption).",
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        "C01 census: "
        + ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))
        + f"; artifacts={len(findings)}; positive_controls_pass={controls_pass}"
    )
    return 0 if controls_pass else 1


if __name__ == "__main__":
    sys.exit(main())
