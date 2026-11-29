"""B09 (Batch 002 / Experiment 074): byte-level regression probe for the
``scripts/analyze_salphaseion.py`` digit-stream slice correction.

Background
----------
Experiment 073 agent A07 re-derived the SalPhaseIon digit streams
byte-for-byte from the primary capture and CI (run 46272963883) confirmed:

  LEAD91  = compact[0:91]    sha256 71fe46259e270c113529dfaded4b59c59a9dffd826a7202ab07fc498b6a2c5ca
  TAIL570 = compact[195:765] sha256 066191b4aafc114fbca7f0d168382f40129c4ff18490375b689741081d5ef3c2

Authority: ``experiments/sal_final_search/sal_regions.json`` (registry
``token_start``/``token_end``, ``raw`` and ``sha256`` for LEAD91 / TAIL570).
The legacy slice in ``analyze_salphaseion.py`` was ``full[194:764]``: the
same length (570) but shifted by one -- it prepends MID104's final
character (compact[194]) and drops TAIL570's last character (compact[764]).

Regression design (why this probe FAILS if the slice regresses)
----------------------------------------------------------------
``analyze_salphaseion.py`` keeps its slice as a literal inside ``main()``,
so there is no importable slice constant. This probe therefore does NOT
hard-code its primary TAIL570 extraction: it parses the literal slice
assigned to ``digit_stream`` out of the current source of
``scripts/analyze_salphaseion.py`` (regex on
``digit_stream = full[<start>:<end>]``) and applies *that* slice to the
primary capture. If the source ever regresses to ``[194:764]`` (or any
other slice), the extracted slice changes, the resulting hash no longer
matches the CI-confirmed TAIL570 hash / registry entry, and this probe
exits non-zero. The registry slice ``[195:765]`` is used only as the
independent reference the extracted slice is compared against.

The primary capture is loaded exactly as ``analyze_salphaseion.py`` (and
A07) load it: read ``raw/web/live/salphaseion/response.bin``, decode
UTF-8 with ``replace``, extract the ``<textarea>...</textarea>`` body by
regex, and compact it by removing whitespace characters.

Writes
``experiments/074-oracle-recheck-2026-11-29/results/b09_salphaseion_slice_regression_report.json``
(hashes / counts / slices only -- no raw streams), prints a one-line
summary, and exits non-zero on any regression check failure.
No network. Run only in CI.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # experiments/074-.../scripts/ -> repo root
PRIMARY = ROOT / "raw/web/live/salphaseion/response.bin"
REGIONS = ROOT / "experiments/sal_final_search/sal_regions.json"
ANALYZE_SCRIPT = ROOT / "scripts" / "analyze_salphaseion.py"
OUT = (
    ROOT
    / "experiments/074-oracle-recheck-2026-11-29/results"
    / "b09_salphaseion_slice_regression_report.json"
)

# A07 CI-confirmed values (experiment 073, CI run 46272963883; also the
# sha256 fields of experiments/sal_final_search/sal_regions.json).
EXPECTED = {
    "LEAD91": {
        "slice": (0, 91),
        "length": 91,
        "sha256": "71fe46259e270c113529dfaded4b59c59a9dffd826a7202ab07fc498b6a2c5ca",
    },
    "TAIL570": {
        "slice": (195, 765),
        "length": 570,
        "sha256": "066191b4aafc114fbca7f0d168382f40129c4ff18490375b689741081d5ef3c2",
    },
}
OLD_SLICE = (194, 764)  # pre-fix slice in analyze_salphaseion.py
CORRECTED_SLICE = (195, 765)  # registry slice for TAIL570


def fail(message: str) -> None:
    raise SystemExit(f"B09 FATAL: {message}")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def extract_source_slice() -> tuple[int, int]:
    """Parse the literal ``digit_stream = full[start:end]`` slice from the
    current source of scripts/analyze_salphaseion.py."""
    if not ANALYZE_SCRIPT.is_file():
        fail(f"missing analysis script: {ANALYZE_SCRIPT}")
    source = ANALYZE_SCRIPT.read_text(encoding="utf-8")
    matches = re.findall(r"digit_stream\s*=\s*full\[(\d+):(\d+)\]", source)
    if len(matches) != 1:
        fail(
            "expected exactly one literal 'digit_stream = full[start:end]' "
            f"assignment in analyze_salphaseion.py, found {len(matches)}"
        )
    start, end = (int(matches[0][0]), int(matches[0][1]))
    return (start, end)


def load_primary_compact() -> str:
    """Load the primary capture exactly as analyze_salphaseion.py does."""
    if not PRIMARY.is_file():
        fail(f"missing primary capture: {PRIMARY}")
    text = PRIMARY.read_bytes().decode("utf-8", "replace")
    match = re.search(r"<textarea[^>]*>(.*?)</textarea>", text, re.S)
    if not match:
        fail("no <textarea> found in primary SalPhaseIon capture")
    body = match.group(1)
    # analyze_salphaseion.compact(): drop every whitespace character.
    compact = "".join(ch for ch in body if not ch.isspace())
    # A07 used "".join(body.split()); the two compactions must agree.
    if compact != "".join(body.split()):
        fail("analyze_salphaseion compaction disagrees with A07 compaction")
    return compact


def load_registry() -> dict[str, dict]:
    if not REGIONS.is_file():
        fail(f"missing authoritative region map: {REGIONS}")
    registry = json.loads(REGIONS.read_text(encoding="utf-8"))
    return {r["region_id"]: r for r in registry["meta"]["regions"]}


def main() -> int:
    source_slice = extract_source_slice()
    compact = load_primary_compact()
    regions = load_registry()

    lead = compact[EXPECTED["LEAD91"]["slice"][0]:EXPECTED["LEAD91"]["slice"][1]]
    # Primary TAIL570 under test: sliced with the literal extracted from
    # analyze_salphaseion.py source -- NOT with a hard-coded slice.
    tail_from_source = compact[source_slice[0]:source_slice[1]]
    tail_registry = compact[CORRECTED_SLICE[0]:CORRECTED_SLICE[1]]
    tail_old = compact[OLD_SLICE[0]:OLD_SLICE[1]]

    lead_sha = sha256_hex(lead.encode("ascii"))
    tail_source_sha = sha256_hex(tail_from_source.encode("ascii"))
    tail_registry_sha = sha256_hex(tail_registry.encode("ascii"))
    tail_old_sha = sha256_hex(tail_old.encode("ascii"))

    lead_reg = regions.get("LEAD91", {})
    tail_reg = regions.get("TAIL570", {})
    mid_reg = regions.get("MID104", {})

    differing_positions = sum(
        1 for a, b in zip(tail_old, tail_registry) if a != b
    )
    first_diff_index = next(
        (i for i, (a, b) in enumerate(zip(tail_old, tail_registry)) if a != b),
        None,
    )

    checks = {
        "compact_length_is_1075": len(compact) == 1075,
        "source_slice_is_corrected_registry_slice": source_slice == CORRECTED_SLICE,
        "source_slice_matches_registry_token_range": (
            source_slice
            == (tail_reg.get("token_start"), tail_reg.get("token_end"))
        ),
        "lead91_length": len(lead) == EXPECTED["LEAD91"]["length"],
        "lead91_sha256_matches_a07_ci_confirmed": (
            lead_sha == EXPECTED["LEAD91"]["sha256"]
        ),
        "lead91_matches_registry_raw_and_sha256": (
            lead == lead_reg.get("raw") and lead_sha == lead_reg.get("sha256")
        ),
        "lead91_slice_matches_registry_token_range": (
            EXPECTED["LEAD91"]["slice"]
            == (lead_reg.get("token_start"), lead_reg.get("token_end"))
        ),
        "tail570_from_source_slice_length": (
            len(tail_from_source) == EXPECTED["TAIL570"]["length"]
        ),
        "tail570_from_source_slice_sha256_matches_a07_ci_confirmed": (
            tail_source_sha == EXPECTED["TAIL570"]["sha256"]
        ),
        "tail570_from_source_slice_matches_registry_raw_and_sha256": (
            tail_from_source == tail_reg.get("raw")
            and tail_source_sha == tail_reg.get("sha256")
        ),
        "tail570_registry_slice_sha256_matches_a07_ci_confirmed": (
            tail_registry_sha == EXPECTED["TAIL570"]["sha256"]
        ),
        # Old-slice disagreement evidence: same length, different bytes.
        "old_slice_length_also_570_so_length_alone_cannot_catch_it": (
            len(tail_old) == EXPECTED["TAIL570"]["length"]
        ),
        "old_slice_sha256_differs_from_a07_ci_confirmed": (
            tail_old_sha != EXPECTED["TAIL570"]["sha256"]
        ),
        "old_slice_differs_from_corrected_slice": tail_old != tail_registry,
        "old_slice_prepends_mid104_final_character": (
            bool(mid_reg.get("raw"))
            and tail_old[0] == mid_reg["raw"][-1]
            and tail_old[0] == compact[OLD_SLICE[0]]
        ),
        # Shift identity: dropping the old slice's first (prepended)
        # character yields the corrected stream minus its final character,
        # i.e. the old slice drops TAIL570's last character (compact[764]).
        "old_slice_drops_tail570_final_character": (
            tail_old[1:] == tail_registry[:-1]
        ),
    }
    failures = [name for name, ok in checks.items() if not ok]

    report = {
        "experiment": "074-oracle-recheck-2026-11-29",
        "agent": "B09",
        "assignment": (
            "Regression probe for the analyze_salphaseion.py digit-stream "
            "slice correction [194:764] -> [195:765]"
        ),
        "sources": {
            "primary_capture": "raw/web/live/salphaseion/response.bin",
            "region_map": "experiments/sal_final_search/sal_regions.json",
            "analysis_script": "scripts/analyze_salphaseion.py",
            "authority": (
                "sal_regions.json registry -> A07 byte-for-byte re-derivation "
                "in experiment 073 -> CI run 46272963883 confirmation -> "
                "this fix in experiment 074"
            ),
        },
        "compact_length": len(compact),
        "slices": {
            "analyze_salphaseion_digit_stream_source_slice": list(source_slice),
            "corrected_registry_slice": list(CORRECTED_SLICE),
            "old_slice": list(OLD_SLICE),
            "lead91_slice": list(EXPECTED["LEAD91"]["slice"]),
        },
        "streams": {
            "LEAD91": {
                "length": len(lead),
                "raw_sha256": lead_sha,
                "expected_sha256": EXPECTED["LEAD91"]["sha256"],
            },
            "TAIL570_from_source_slice": {
                "length": len(tail_from_source),
                "raw_sha256": tail_source_sha,
                "expected_sha256": EXPECTED["TAIL570"]["sha256"],
            },
            "TAIL570_registry_slice": {
                "length": len(tail_registry),
                "raw_sha256": tail_registry_sha,
            },
            "digit_stream_old_slice": {
                "length": len(tail_old),
                "raw_sha256": tail_old_sha,
                "differs_from_corrected": tail_old != tail_registry,
                "differing_positions_vs_corrected": differing_positions,
                "first_differing_position_vs_corrected": first_diff_index,
            },
        },
        "checks": checks,
        "failures": failures,
        "status": "PASS" if not failures else "FAIL",
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"B09 salphaseion slice regression: source slice {list(source_slice)}, "
        f"LEAD91 sha256 {'OK' if checks['lead91_sha256_matches_a07_ci_confirmed'] else 'MISMATCH'}, "
        f"TAIL570 sha256 {'OK' if checks['tail570_from_source_slice_sha256_matches_a07_ci_confirmed'] else 'MISMATCH'}, "
        f"old slice {list(OLD_SLICE)} sha256 differs: {tail_old_sha != EXPECTED['TAIL570']['sha256']}, "
        f"status {report['status']}; report -> {OUT.relative_to(ROOT)}"
    )
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
