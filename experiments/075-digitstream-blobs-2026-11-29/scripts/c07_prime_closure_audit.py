#!/usr/bin/env python3
"""C07 — Prime-basics closure audit (Batch 003 / Experiment 075).

Re-reads ONLY the two CI-produced Experiment 074 result JSONs
(B07 prime reinsertion, B08 zeroing/yin-yang), recomputes the score
distributions actually recorded in them, and asserts the closure facts:

  * B07 declared counts match the file: 16 materials / 48 scalars, hits == 0.
  * B08 declared counts match the file: 58 materials / 116 address checks,
    hits == 0, yin-yang reached operations == 0.
  * No half-sum pair recorded in B08 is equal (yin-yang requires equality).

No EC work is performed here: this is an audit of recorded JSON data only.
Hashes/counts only; no candidate material is reproduced.

Writes: experiments/075-digitstream-blobs-2026-11-29/results/
       c07_prime_closure_audit_report.json
Prints a one-line summary. CI-only: do not run locally per batch rules.
"""

import json
import statistics
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
B07_PATH = REPO / "experiments/074-oracle-recheck-2026-11-29/results/b07_prime_reinsertion_report.json"
B08_PATH = REPO / "experiments/074-oracle-recheck-2026-11-29/results/b08_zeroing_yinyang_report.json"
OUT_PATH = REPO / "experiments/075-digitstream-blobs-2026-11-29/results/c07_prime_closure_audit_report.json"

CI_RUNS = ["46279662103", "46279764748"]


def load(path):
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def distribution(values):
    """Deterministic summary stats for a list of numbers (sorted output)."""
    if not values:
        return {"n": 0}
    vals = sorted(values)
    return {
        "n": len(vals),
        "min": vals[0],
        "max": vals[-1],
        "median": statistics.median(vals),
        "mean": round(statistics.fmean(vals), 4),
        "values_sorted": vals,
    }


def main():
    b07 = load(B07_PATH)
    b08 = load(B08_PATH)

    # ---- Positive controls: declared counts must match the files --------
    b07_counts = b07["counts"]
    assert b07_counts["rules"] == 8, b07_counts
    assert b07_counts["materials"] == 16, b07_counts
    assert b07_counts["scalars_checked"] == 48, b07_counts
    assert b07_counts["addresses_derived"] == 96, b07_counts
    # Recompute B07 counts from the records themselves.
    rec_materials = sum(r["material_count"] for r in b07["records"])
    rec_scalars = sum(
        m["scalars_checked"] for r in b07["records"] for m in r["materials"]
    )
    assert rec_materials == 16 and rec_scalars == 48, (rec_materials, rec_scalars)
    assert len(b07["records"]) == 8

    b08_counts = b08["counts"]
    assert b08_counts["enumerated_operations"] == 42, b08_counts
    assert b08_counts["vacuous_operations"] == 12, b08_counts
    assert b08_counts["nonvacuous_operations"] == 30, b08_counts
    assert b08_counts["distinct_streams"] == 29, b08_counts
    assert b08_counts["distinct_materials"] == 58, b08_counts
    assert b08_counts["address_checks"] == 116, b08_counts
    # Recompute B08 counts from the records themselves.
    assert len(b08["operations"]) == 42
    assert sum(1 for op in b08["operations"] if op["vacuous"]) == 12
    assert len(b08["streams"]) == 29
    assert len(b08["materials"]) == 58
    assert all(m["valid_scalar"] for m in b08["materials"])

    # ---- Closure assertions ---------------------------------------------
    assert b07_counts["hits"] == 0 and b07["hits"] == []
    assert b08_counts["hits"] == 0 and b08["hits"] == []
    assert b08_counts["yinyang_reached_operations"] == 0
    assert b08["yinyang_reached"] == []
    assert all(not op["yinyang_reached"] for op in b08["operations"])
    assert all(not s["yinyang_reached"] for s in b08["streams"])

    # ---- B07 distributions actually recorded in the JSON ----------------
    # NOTE: the B07 JSON records NO score / plaintext / prefix metric of any
    # kind — only counts, lengths, symbol counts and hashes. That absence is
    # itself reported, not reconstructed.
    b07_output_lengths = [r["output_length"] for r in b07["records"]]
    b07_inserted = [r["inserted_symbols"] for r in b07["records"]]
    b07_reinserted = [r["reinserted_removed_symbols"] for r in b07["records"]]
    b07_report = {
        "counts": b07_counts,
        "hits_recorded": len(b07["hits"]),
        "positive_control_pass": b07["positive_control"]["pass"],
        "output_length_distribution": distribution(b07_output_lengths),
        "inserted_symbols_distribution": distribution(b07_inserted),
        "reinserted_removed_symbols_distribution": distribution(b07_reinserted),
        "per_rule": [
            {
                "rule": r["rule"],
                "output_length": r["output_length"],
                "inserted_symbols": r["inserted_symbols"],
                "reinserted_removed_symbols": r["reinserted_removed_symbols"],
                "material_count": r["material_count"],
            }
            for r in b07["records"]
        ],
        "score_fields_present": False,
        "score_fields_note": (
            "The B07 JSON contains no plaintext score, best-score, prefix-match "
            "or per-address field; no score distribution exists to extract."
        ),
    }

    # ---- B08 distributions actually recorded in the JSON ----------------
    ops = b08["operations"]
    half_pairs = [op["half_sums_a1z26"] for op in ops if op.get("half_sums_a1z26")]
    empty_half = sum(
        1 for op in ops if op.get("half_sums_a1z26") == []
    )
    missing_half = sum(1 for op in ops if "half_sums_a1z26" not in op)
    diffs = [abs(a - b) for a, b in half_pairs]
    # No pair may be equal — equality is exactly the yin-yang condition.
    assert all(d > 0 for d in diffs), "a half-sum pair reached equality"
    closest_idx = diffs.index(min(diffs))
    closest_pair = half_pairs[closest_idx]
    rel_diffs = [abs(a - b) / (a + b) for a, b in half_pairs if (a + b) > 0]
    closest_rel_idx = rel_diffs.index(min(rel_diffs))
    zeroed = [op["zeroed_count"] for op in ops]
    out_lengths = [op["output_length"] for op in ops if not op["vacuous"]]

    b08_report = {
        "counts": b08_counts,
        "hits_recorded": len(b08["hits"]),
        "positive_control_status": b08["positive_control"]["status"],
        "yinyang_definition_field": "yinyang_definition",
        "operations_total": len(ops),
        "half_sum_pairs_recorded": len(half_pairs),
        "half_sum_pairs": [list(p) for p in half_pairs],
        "operations_with_empty_half_sums": empty_half,
        "operations_with_no_half_sums_field": missing_half,
        "half_sum_abs_diff_distribution": distribution(diffs),
        "closest_pair_by_abs_diff": {
            "half_sums_a1z26": list(closest_pair),
            "abs_diff": min(diffs),
        },
        "closest_pair_by_relative_diff": {
            "half_sums_a1z26": list(half_pairs[closest_rel_idx]),
            "relative_diff": round(min(rel_diffs), 6),
        },
        "equal_half_sum_pairs": 0,
        "zeroed_count_distribution": distribution(zeroed),
        "nonvacuous_output_length_distribution": distribution(out_lengths),
        "streams": len(b08["streams"]),
        "materials": len(b08["materials"]),
        "materials_valid_scalar_true": sum(
            1 for m in b08["materials"] if m["valid_scalar"]
        ),
        "score_fields_present": False,
        "score_fields_note": (
            "Apart from the pre-registered yin-yang observable (half_sums_a1z26 / "
            "yinyang_reached), the B08 JSON records no plaintext score, best-score "
            "or prefix-match field; no other score distribution exists to extract."
        ),
    }

    report = {
        "agent": "C07",
        "experiment": "075-digitstream-blobs-2026-11-29",
        "assignment": "Prime-basics closure audit of 074 B07/B08 from CI JSONs only",
        "sources": [
            "experiments/074-oracle-recheck-2026-11-29/results/b07_prime_reinsertion_report.json",
            "experiments/074-oracle-recheck-2026-11-29/results/b08_zeroing_yinyang_report.json",
        ],
        "ci_runs": CI_RUNS,
        "b07": b07_report,
        "b08": b08_report,
        "closure": {
            "b07_hits": 0,
            "b08_hits": 0,
            "yinyang_reached_operations": 0,
            "near_structure_found": False,
            "scope": (
                "B07's 8 rules and B08's 42 operations at their enumerated sets "
                "only; prime-basics interpretations outside those enumerated "
                "sets are NOT closed by this audit."
            ),
        },
        "all_assertions_pass": True,
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, sort_keys=True)
        fh.write("\n")

    print(
        "C07 closure audit PASS: B07 16 materials/48 scalars hits=0 (no score "
        "fields in JSON); B08 58 materials/116 checks hits=0, yin-yang reached "
        f"0/42 ops, {len(half_pairs)} half-sum pairs, min |diff|={min(diffs)} "
        "(no equal pair)."
    )


if __name__ == "__main__":
    main()
