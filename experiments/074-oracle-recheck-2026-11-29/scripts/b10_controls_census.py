"""B10 controls + completeness census for Batch 002 / Experiment 074.

Two independent jobs, both CI-only (no local execution by design):

(1) CONTROLS for the B07 / B08 rule *types* named in PROTOCOL.md.
    B07/B08 are written in parallel, so this harness deliberately does NOT
    import or depend on their files. It implements its own reference
    versions of the two rule types on synthetic data and states the mapping
    (also in agents/B10.md):

      B07 rule type -- "prime placement at original offsets":
          reference = strip the characters sitting at prime-numbered
          ORIGINAL (global) offsets inside a synthetic analogue of the
          TAIL spans, then reinsert them from a side record keyed by those
          original offsets. Recovery must be exact; a side record keyed
          by span-RESET offsets must fail (negative control), which is
          the 072/073 rule that TAIL offsets are never reset.
      B08 rule type -- "hint-described zeroing":
          reference = replace the characters at a declared position set
          (here: global offsets divisible by the prime basic 5 -- a
          control-vehicle parameter, not B08's rule) with the placeholder
          "0". A probe-style detector must recover exactly the planted
          position set, and restoring the stored originals (the inverse
          step) must recover the input exactly. Zeroing alone is not
          invertible, so the round-trip is zero -> restore -> zero.

    Synthetic analogue of the TAIL spans: a deterministic 570-character
    string; spans are the exact registry spans [49:285] and [334:570]
    (236 + 236 = 472 chars) addressed throughout by GLOBAL offsets.

(2) COMPLETENESS CENSUS. Batch 001 declared counts are hard-coded below
    (transcribed from experiments/073-.../REPORT.md, declared table +
    CI-verdict table). At CI time this script reads the B03-B06 recheck
    reports in this experiment's results/ folder
    (b03_recheck_report.json ... b06_recheck_report.json), tolerates
    their absence (job ordering / parallelism may vary) by recording
    them as MISSING, and compares itemised counts per family.
    The census verdict is COMPLETE only if all four reports are present
    AND every itemised count matches.

Design checks are RECORDED, never asserted (A09 discipline): the script
writes results/b10_controls_census_report.json and exits 0 even if a
check fails, so CI surfaces failures as data. Stdlib only. No network.
Candidate/secret hygiene: synthetic data and counts/hashes only.
"""

from __future__ import annotations

import hashlib
import json
import random
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
RESULTS_DIR = EXPERIMENT / "results"
RESULTS_PATH = RESULTS_DIR / "b10_controls_census_report.json"

SEED = 20261129  # same seed discipline as Batch 001 A09 controls

# ---------------------------------------------------------------------------
# Synthetic analogue of the TAIL spans (registry spans, global offsets).
# ---------------------------------------------------------------------------

FULL_LEN = 570
SPANS = [(49, 285), (334, 570)]  # TAIL[49:285] + TAIL[334:570], 236 + 236
SPAN_OFFSETS = [o for (a, b) in SPANS for o in range(a, b)]  # 472 offsets
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"  # note: no "0", so zeroing is visible
KNOWN_PHRASE = "THESEEDISPLANTEDTAKETHEPRIVATEKEY"  # primary-derived filler


def is_prime(n: int) -> bool:
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    r = int(n ** 0.5)
    d = 3
    while d <= r:
        if n % d == 0:
            return False
        d += 2
    return True


def synthetic_full(seed: int = SEED) -> str:
    rng = random.Random(seed)
    return "".join(rng.choice(ALPHABET) for _ in range(FULL_LEN))


def known_phrase_full() -> str:
    reps = (FULL_LEN // len(KNOWN_PHRASE)) + 1
    return (KNOWN_PHRASE * reps)[:FULL_LEN]


def span_map(full: str) -> dict:
    """{global_offset: char} for the span offsets only."""
    return {o: full[o] for o in SPAN_OFFSETS}


# ---------------------------------------------------------------------------
# (1a) B07 rule type -- prime placement at original offsets (reference impl).
# ---------------------------------------------------------------------------

def strip_prime_offsets(mapping: dict):
    """Remove chars at prime-numbered global offsets.

    Returns (kept_map, side_record) where side_record is keyed by the
    ORIGINAL global offsets -- the placement information a B07-style
    reinsertion rule must carry.
    """
    removed = [o for o in mapping if is_prime(o)]
    kept = {o: c for o, c in mapping.items() if o not in removed}
    side = {o: mapping[o] for o in removed}
    return kept, side, removed


def reinsert(kept: dict, side: dict) -> dict:
    out = dict(kept)
    out.update(side)
    return out


def reinsert_with_reset_offsets(kept: dict, side: dict, spans=SPANS) -> dict:
    """Negative control: re-key the side record by span-LOCAL offsets
    (span start subtracted) and apply those as if they were global.
    This is exactly the offset-reset error the programme forbids."""
    reset_side = {}
    for o, c in side.items():
        start = spans[0][0] if o < spans[0][1] else spans[1][0]
        reset_side[o - start] = c
    return reinsert(kept, reset_side)


def b07_controls_for(full: str) -> dict:
    original = span_map(full)
    kept, side, removed = strip_prime_offsets(original)
    recovered = reinsert(kept, side)
    wrong = reinsert_with_reset_offsets(kept, side)
    # Inverse round-trip: strip(reinsert(x)) reproduces kept + side exactly.
    kept2, side2, removed2 = strip_prime_offsets(recovered)
    checks = {
        "span_total_chars": len(original),
        "planted_removed_count": len(removed),
        "removed_offsets_all_prime": all(is_prime(o) for o in removed),
        "removed_offsets_are_global_not_reset": bool(removed)
        and min(removed) >= SPANS[0][0],
        "side_record_keyed_by_original_offsets": sorted(side) == sorted(removed),
        "reinsertion_recovers_original_exactly": recovered == original,
        "recovered_sha256": hashlib.sha256(
            "".join(recovered[o] for o in SPAN_OFFSETS).encode()
        ).hexdigest(),
        "original_sha256": hashlib.sha256(
            "".join(original[o] for o in SPAN_OFFSETS).encode()
        ).hexdigest(),
        "inverse_round_trip_strip_after_reinsert": kept2 == kept
        and side2 == side
        and removed2 == removed,
        "negative_control_reset_offsets_fail": wrong != original,
    }
    checks["pass"] = all(
        checks[k]
        for k in (
            "removed_offsets_all_prime",
            "removed_offsets_are_global_not_reset",
            "side_record_keyed_by_original_offsets",
            "reinsertion_recovers_original_exactly",
            "inverse_round_trip_strip_after_reinsert",
            "negative_control_reset_offsets_fail",
        )
    )
    return checks


# ---------------------------------------------------------------------------
# (1b) B08 rule type -- hint-described zeroing (reference impl).
# Control-vehicle parameter: zero the span positions whose GLOBAL offset
# is divisible by the prime basic 5. This stands in for whatever exact
# position set B08's primary-hint reading declares; the harness tests the
# operation type (plant -> detect -> restore), not B08's parameters.
# ---------------------------------------------------------------------------

ZERO_PLACEHOLDER = "0"
ZERO_DIVISOR = 5  # prime basic, control vehicle only


def zero_out(mapping: dict, positions) -> dict:
    pos = set(positions)
    return {o: (ZERO_PLACEHOLDER if o in pos else c) for o, c in mapping.items()}


def detect_zeroed(mapping: dict):
    return sorted(o for o, c in mapping.items() if c == ZERO_PLACEHOLDER)


def restore(zeroed: dict, stored_originals: dict) -> dict:
    out = dict(zeroed)
    out.update(stored_originals)
    return out


def b08_controls_for(full: str) -> dict:
    original = span_map(full)
    positions = [o for o in SPAN_OFFSETS if o % ZERO_DIVISOR == 0]
    stored = {o: original[o] for o in positions}
    zeroed = zero_out(original, positions)
    detected = detect_zeroed(zeroed)
    recovered = restore(zeroed, stored)
    rezeroed = zero_out(recovered, positions)
    wrong_positions = [o + 1 for o in positions]  # off-by-one negative control
    wrong_recovered = restore(zeroed, {o: original[o] for o in wrong_positions})
    checks = {
        "planted_zeroed_count": len(positions),
        "zeroed_positions_use_global_offsets": bool(positions)
        and min(positions) >= SPANS[0][0],
        "placeholder_absent_from_synthetic_alphabet": ZERO_PLACEHOLDER
        not in ALPHABET,
        "detector_recovers_planted_set_exactly": detected == sorted(positions),
        "zeroing_actually_changes_input": zeroed != original,
        "inverse_restore_recovers_original_exactly": recovered == original,
        "round_trip_zero_restore_zero": rezeroed == zeroed,
        "negative_control_off_by_one_restore_fails": wrong_recovered != original,
        "recovered_sha256": hashlib.sha256(
            "".join(recovered[o] for o in SPAN_OFFSETS).encode()
        ).hexdigest(),
        "original_sha256": hashlib.sha256(
            "".join(original[o] for o in SPAN_OFFSETS).encode()
        ).hexdigest(),
    }
    checks["pass"] = all(
        checks[k]
        for k in (
            "zeroed_positions_use_global_offsets",
            "placeholder_absent_from_synthetic_alphabet",
            "detector_recovers_planted_set_exactly",
            "zeroing_actually_changes_input",
            "inverse_restore_recovers_original_exactly",
            "round_trip_zero_restore_zero",
            "negative_control_off_by_one_restore_fails",
        )
    )
    return checks


def controls_section() -> dict:
    out: dict = {
        "mapping": {
            "B07_rule_type": (
                "prime placement at original offsets -> reference: strip / "
                "reinsert at prime-numbered GLOBAL offsets of the synthetic "
                "TAIL-span analogue; side record keyed by original offsets"
            ),
            "B08_rule_type": (
                "hint-described zeroing -> reference: zero a declared global-"
                "offset position set to placeholder '0', detect the set, "
                "restore stored originals as the inverse step"
            ),
            "independence_note": (
                "Implemented from the rule types named in PROTOCOL.md only; "
                "does not import or read B07/B08 files (written in parallel)."
            ),
        },
        "synthetic_analogue": {
            "full_length": FULL_LEN,
            "spans": [list(s) for s in SPANS],
            "span_offsets_total": len(SPAN_OFFSETS),
            "seed": SEED,
        },
    }
    vectors = {
        "synthetic_random": synthetic_full(),
        "known_phrase": known_phrase_full(),
    }
    results = {}
    all_pass = True
    for name, full in vectors.items():
        b07 = b07_controls_for(full)
        b08 = b08_controls_for(full)
        results[name] = {"b07_prime_reinsertion": b07, "b08_zeroing": b08}
        all_pass = all_pass and b07["pass"] and b08["pass"]
    out["vectors"] = results
    out["pass"] = bool(all_pass)
    return out


# ---------------------------------------------------------------------------
# (2) Completeness census -- Batch 001 declared counts (hard-coded from
# experiments/073-positional-decoder-2026-11-29/REPORT.md: declared table
# in section 1 and CI-verdict table at batch close).
# ---------------------------------------------------------------------------

DECLARED_073 = {
    "A02": {"agent_family": "columnar", "materials": 120, "comparisons": 480},
    "A03": {
        "agent_family": "routes",
        "materials": 44,
        "comparisons": 176,
        "unique_materials_ci": 28,
    },
    "A04": {"agent_family": "selector-shift", "materials": 132, "derivations": 528},
    "A05": {"agent_family": "bifid2", "materials": 96, "addresses": 192},
    "A06": {
        "agent_family": "numeric",
        "materials": 70,
        "keys": 210,
        "addresses_ci": 420,
        "comparisons_declared_pre_ci": 840,
        "discrepancy": (
            "073 REPORT section 1 declares A06 as 70 materials -> 210 keys "
            "-> 840 comparisons, but the CI-verdict table records 420 "
            "addresses (210 keys). 420 = 210 keys x 2 serializations; "
            "840 = 210 x 2 serializations x 2 targets. The census therefore "
            "checks the CI figure (420 addresses) as the recheck target and "
            "flags the declared 840 as a counting-basis discrepancy in the "
            "073 paperwork, NOT as a missing recheck."
        ),
    },
    "A07": {"agent_family": "digitstreams", "materials": 12, "checks": 48},
    "A08": {"agent_family": "half-split", "materials_ci": 54},
}

# Which recheck report covers which Batch 001 family (per PROTOCOL.md).
RECHECK_FILES = {
    "B03": {"file": "b03_recheck_report.json", "families": ["A02", "A03"]},
    "B04": {"file": "b04_recheck_report.json", "families": ["A04"]},
    "B05": {"file": "b05_recheck_report.json", "families": ["A05", "A06"]},
    "B06": {"file": "b06_recheck_report.json", "families": ["A07", "A08"]},
}

# Itemised metrics to verify per family: (declared-table key, keywords that
# may name the corresponding count field in a recheck report).
FAMILY_METRICS = {
    "A02": [("materials", ("material",)), ("comparisons", ("comparison",))],
    "A03": [
        ("materials", ("material",)),
        ("comparisons", ("comparison",)),
        ("unique_materials_ci", ("unique",)),
    ],
    "A04": [("materials", ("material",)), ("derivations", ("derivation", "comparison"))],
    "A05": [("materials", ("material",)), ("addresses", ("address", "comparison"))],
    "A06": [
        ("materials", ("material",)),
        ("keys", ("key",)),
        ("addresses_ci", ("address", "comparison")),
    ],
    "A07": [("materials", ("material",)), ("checks", ("check", "comparison"))],
    "A08": [("materials_ci", ("material",))],
}


def _iter_int_fields(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}.{k}" if path else str(k)
            if isinstance(v, bool):
                continue
            if isinstance(v, int):
                yield p, str(k), v
            else:
                yield from _iter_int_fields(v, p)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _iter_int_fields(v, f"{path}[{i}]")


def _family_scope(report, family: str):
    """Prefer a sub-object keyed by the family id; else the whole report."""
    fam = family.lower()
    found = []

    def walk(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if fam in str(k).lower() and isinstance(v, (dict, list)):
                    found.append(v)
                walk(v)
        elif isinstance(obj, list):
            for v in obj:
                walk(v)

    walk(report)
    if not found:
        return report
    # Prefer a family result object carrying a "counts" sub-object over
    # incidental mentions (e.g. B05's controls.a05_bifid_roundtrip, which
    # document order would otherwise select first and hide the real counts).
    for candidate in found:
        if isinstance(candidate, dict) and isinstance(candidate.get("counts"), dict):
            return candidate
    return found[0]


def _find_count(scope, keywords, expected):
    candidates = []
    matched_path = None
    for path, key, value in _iter_int_fields(scope):
        kl = key.lower()
        if any(kw in kl for kw in keywords) or any(
            kw in path.lower() for kw in keywords
        ):
            candidates.append({"path": path, "value": value})
            if value == expected and matched_path is None:
                matched_path = path
    return {
        "expected": expected,
        "found_values": sorted({c["value"] for c in candidates}),
        "matched": matched_path is not None,
        "matched_path": matched_path,
    }


def census_section() -> dict:
    out: dict = {
        "declared_073": DECLARED_073,
        "a06_discrepancy_note": DECLARED_073["A06"]["discrepancy"],
        "recheck_reports": {},
        "families": {},
    }
    all_present = True
    all_matched = True
    for agent, spec in RECHECK_FILES.items():
        path = RESULTS_DIR / spec["file"]
        entry = {"file": spec["file"], "families": spec["families"]}
        if not path.exists():
            entry["status"] = "MISSING"
            all_present = False
            for fam in spec["families"]:
                out["families"][fam] = {
                    "recheck_agent": agent,
                    "status": "MISSING_REPORT",
                    "matched": False,
                }
                all_matched = False
            out["recheck_reports"][agent] = entry
            continue
        try:
            report = json.loads(path.read_text())
        except Exception as exc:  # recorded, not raised
            entry["status"] = "UNREADABLE"
            entry["error"] = repr(exc)
            all_present = False
            all_matched = False
            out["recheck_reports"][agent] = entry
            continue
        entry["status"] = "PRESENT"
        entry["report_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        out["recheck_reports"][agent] = entry
        for fam in spec["families"]:
            scope = _family_scope(report, fam)
            metrics = {}
            fam_ok = True
            for declared_key, keywords in FAMILY_METRICS[fam]:
                expected = DECLARED_073[fam][declared_key]
                res = _find_count(scope, keywords, expected)
                metrics[declared_key] = res
                fam_ok = fam_ok and res["matched"]
            out["families"][fam] = {
                "recheck_agent": agent,
                "status": "CHECKED",
                "metrics": metrics,
                "matched": fam_ok,
            }
            all_matched = all_matched and fam_ok
    out["reports_present"] = sum(
        1
        for e in out["recheck_reports"].values()
        if e.get("status") == "PRESENT"
    )
    out["reports_expected"] = len(RECHECK_FILES)
    out["verdict"] = (
        "COMPLETE" if (all_present and all_matched and out["reports_present"] == 4)
        else "INCOMPLETE"
    )
    out["verdict_rule"] = (
        "COMPLETE only if all four B03-B06 recheck reports are present and "
        "every itemised count matches the Batch 001 declared/CI counts."
    )
    return out


# ---------------------------------------------------------------------------
# Main: record everything, never crash CI.
# ---------------------------------------------------------------------------

def main() -> int:
    report: dict = {
        "agent": "B10",
        "experiment": "074-oracle-recheck-2026-11-29",
        "task": "controls for B07/B08 rule types + completeness census",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "errors": [],
    }
    for name, fn in (("controls", controls_section), ("census", census_section)):
        try:
            report[name] = fn()
        except Exception as exc:  # recorded, not raised
            report[name] = {"pass": False, "error": repr(exc)}
            report["errors"].append(f"{name} failed: {exc!r}")
    controls = report.get("controls", {})
    census = report.get("census", {})
    report["overall"] = {
        "controls_pass": bool(controls.get("pass")),
        "census_verdict": census.get("verdict"),
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(report, indent=2) + "\n")
    print(
        "B10 controls+census: controls_pass={cp} census={verdict} "
        "recheck_reports_present={present}/4 -> {path}".format(
            cp=report["overall"]["controls_pass"],
            verdict=census.get("verdict"),
            present=census.get("reports_present"),
            path=RESULTS_PATH,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
