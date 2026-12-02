"""H01 (Batch 008 / Experiment 080): diagnosis audit of the Batch 007
G09 controls failure -- pure data audit of COMMITTED reports.

Reads exactly two committed CI artifacts from Experiment 079 and
re-checks every numeric claim on which the Batch 008 diagnosis
rests. No payload reconstruction, no permutations, no statistic
recomputation, no EC derivation. Stdlib only (json, hashlib,
pathlib). Hits are always [].

Sources:
  experiments/079-odd-row-stream-2026-11-30/results/g09_controls_report.json
  experiments/079-odd-row-stream-2026-11-30/results/g06_row_loo_report.json

Output:
  experiments/080-controls-repair-2026-12-02/results/h01_diagnosis_audit_report.json

PRE-REGISTERED VERDICT LOGIC (stated in agents/H01.md BEFORE this
script was written -- binding):
  (a) planted full statistic 1553.908669108669 vs real full256
      statistic 414.9997557997558 (ratio ~3.74x);
  (b) all 16 rows signal-carrying in the planted census, even-row
      deltas in [81.36, 129.31], odd-row deltas in [70.12, 314.62];
  (c) both negative controls (N1 within-class shuffled, N2
      unplanted seed 20261202) flagged 0 rows and 0 streams;
  (d) P1 passed (planted odd stream p=9.999e-05 flagged, even
      stream p=0.0276 not flagged at 0.01);
  (e) expected false-positive rows per census = 0.05 at alpha
      0.003125, yet 16/16 flagged -- inconsistent with machinery
      noise;
  (f) from the G06 report: the REAL payload flagged only rows
      [('full256', 12), ('after_Z', 7), ('after_Z', 12)] with max
      delta ~59.4 -- a completely different profile from the plant.
  PLANT-DESIGN DEFECT if (a)-(e) all hold (distributed plant: the
  128 largest letters ascending across all 8 odd rows makes every
  row load-bearing under row-LOO, so the P2 assertion 'carrying
  rows odd-only' is unsatisfiable for that shape, while the
  negatives prove the machinery is not noisy); MACHINERY DEFECT
  only if the negatives had flagged rows/streams or fast/exact
  equivalence had failed (C1 max diff was 4.5e-13 -- it did not);
  DIAGNOSIS_NOT_REPRODUCED if any claim fails to reproduce.

Tolerance: 1e-6 relative for exact numeric claims; explicitly
rounded values in the assignment (~3.74x, 0.0276, ~59.4, and the
2-decimal delta range bounds) are checked against their exact
committed counterparts at 1e-6 and against the rounded form at a
stated loose tolerance.
"""

import hashlib
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
G09_PATH = REPO_ROOT / (
    "experiments/079-odd-row-stream-2026-11-30/results/"
    "g09_controls_report.json"
)
G06_PATH = REPO_ROOT / (
    "experiments/079-odd-row-stream-2026-11-30/results/"
    "g06_row_loo_report.json"
)
OUT_PATH = REPO_ROOT / (
    "experiments/080-controls-repair-2026-12-02/results/"
    "h01_diagnosis_audit_report.json"
)

TOL = 1e-6

CHECKS = {"n": 0}


def rel_close(observed, expected, tol=TOL):
    CHECKS["n"] += 1
    return abs(observed - expected) <= tol * max(abs(expected), 1e-12)


def loose_close(observed, expected, abs_tol):
    CHECKS["n"] += 1
    return abs(observed - expected) <= abs_tol


def sha256_of(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    g09 = json.loads(G09_PATH.read_text(encoding="utf-8"))
    g06 = json.loads(G06_PATH.read_text(encoding="utf-8"))

    assertions = g09["controls"]["assertions"]
    p1 = assertions["P1_planted_odd_stream_flagged_even_clean"]
    p2 = assertions["P2_planted_loo_rows_only_odd"]
    n1a = assertions["N1_within_class_shuffled_localises_nowhere"]
    n2a = assertions["N2_unplanted_random_localises_nowhere"]
    planted_loo = g09["analyses"]["planted"]["row_loo"]

    claims = []

    # --- (a) planted vs real full statistic -----------------------
    planted_full = planted_loo["full_statistic_exact"]
    real_full = g09["controls"]["fixture_reproduction_real_full256"][
        "recorded_statistic"
    ]
    ratio = planted_full / real_full
    a_pass = (
        rel_close(planted_full, 1553.908669108669)
        and rel_close(planted_loo["full_statistic_fast"], 1553.908669108669)
        and rel_close(real_full, 414.9997557997558)
        and rel_close(
            g09["controls"]["fixture_reproduction_real_full256"][
                "reproduced_statistic"
            ],
            414.9997557997558,
        )
        and loose_close(ratio, 3.74, 0.01)
    )
    claims.append(
        {
            "claim": "a",
            "description": "planted full statistic vs real full256 statistic",
            "expected": {
                "planted_full_statistic": 1553.908669108669,
                "real_full256_statistic": 414.9997557997558,
                "ratio_approx": 3.74,
            },
            "observed": {
                "planted_full_statistic": planted_full,
                "real_full256_statistic": real_full,
                "ratio": ratio,
            },
            "pass": bool(a_pass),
        }
    )

    # --- (b) all 16 rows signal-carrying, delta ranges ------------
    records = p2["signal_carrying_row_records"]
    even_deltas = [r["leave_one_out_delta"] for r in records if r["parity"] == "even"]
    odd_deltas = [r["leave_one_out_delta"] for r in records if r["parity"] == "odd"]
    b_pass = (
        p2["signal_carrying_rows"] == list(range(16))
        and planted_loo["n_signal_carrying"] == 16
        and len(records) == 16
        and len(even_deltas) == 8
        and len(odd_deltas) == 8
        and rel_close(min(even_deltas), 81.36101333307192)
        and rel_close(max(even_deltas), 129.3080173094877)
        and rel_close(min(odd_deltas), 70.11929181929167)
        and rel_close(max(odd_deltas), 314.6192918192919)
        and loose_close(min(even_deltas), 81.36, 0.01)
        and loose_close(max(even_deltas), 129.31, 0.01)
        and loose_close(min(odd_deltas), 70.12, 0.01)
        and loose_close(max(odd_deltas), 314.62, 0.01)
        and p2["pass"] is False
    )
    claims.append(
        {
            "claim": "b",
            "description": "planted census flags all 16 rows; delta ranges by parity",
            "expected": {
                "signal_carrying_rows": list(range(16)),
                "even_delta_range": [81.36, 129.31],
                "odd_delta_range": [70.12, 314.62],
                "p2_pass": False,
            },
            "observed": {
                "signal_carrying_rows": p2["signal_carrying_rows"],
                "even_delta_range": [min(even_deltas), max(even_deltas)],
                "odd_delta_range": [min(odd_deltas), max(odd_deltas)],
                "p2_pass": p2["pass"],
            },
            "pass": bool(b_pass),
        }
    )

    # --- (c) negative controls flag nothing -----------------------
    def neg_clean(assertion_block, analysis_block):
        streams = analysis_block["streams"]
        return (
            assertion_block["pass"] is True
            and assertion_block["n_signal_carrying_rows"] == 0
            and assertion_block["signal_carrying_rows"] == []
            and assertion_block["odd_stream_flagged"] is False
            and assertion_block["even_stream_flagged"] is False
            and analysis_block["row_loo"]["n_signal_carrying"] == 0
            and streams["odd"]["flagged"] is False
            and streams["even"]["flagged"] is False
        )

    n1_clean = neg_clean(n1a, g09["analyses"]["n1_within_class_shuffled"])
    n2_clean = neg_clean(n2a, g09["analyses"]["n2_unplanted_random"])
    n2_seed_ok = n2a["seed"] == 20261202 and g09["n2_seed"] == 20261202
    c_pass = n1_clean and n2_clean and n2_seed_ok
    claims.append(
        {
            "claim": "c",
            "description": "N1 and N2 negative controls flag 0 rows and 0 streams",
            "expected": {
                "n1_flagged_rows": 0,
                "n1_flagged_streams": 0,
                "n2_flagged_rows": 0,
                "n2_flagged_streams": 0,
                "n2_seed": 20261202,
            },
            "observed": {
                "n1_flagged_rows": n1a["n_signal_carrying_rows"],
                "n1_streams_flagged": [
                    n1a["odd_stream_flagged"],
                    n1a["even_stream_flagged"],
                ],
                "n2_flagged_rows": n2a["n_signal_carrying_rows"],
                "n2_streams_flagged": [
                    n2a["odd_stream_flagged"],
                    n2a["even_stream_flagged"],
                ],
                "n2_seed": n2a["seed"],
            },
            "pass": bool(c_pass),
        }
    )

    # --- (d) P1 passed --------------------------------------------
    d_pass = (
        p1["pass"] is True
        and rel_close(p1["odd_stream"]["p_value"], 9.999000099990002e-05)
        and loose_close(p1["odd_stream"]["p_value"], 9.999e-05, 1e-7)
        and p1["odd_stream"]["flagged"] is True
        and rel_close(p1["even_stream"]["p_value"], 0.027597240275972403)
        and loose_close(p1["even_stream"]["p_value"], 0.0276, 1e-4)
        and p1["even_stream"]["flagged"] is False
        and rel_close(p1["flag_threshold"], 0.01)
    )
    claims.append(
        {
            "claim": "d",
            "description": "P1 passed: odd stream flagged, even stream clean at 0.01",
            "expected": {
                "p1_pass": True,
                "odd_stream_p": 9.999e-05,
                "odd_stream_flagged": True,
                "even_stream_p": 0.0276,
                "even_stream_flagged": False,
                "flag_threshold": 0.01,
            },
            "observed": {
                "p1_pass": p1["pass"],
                "odd_stream_p": p1["odd_stream"]["p_value"],
                "odd_stream_flagged": p1["odd_stream"]["flagged"],
                "even_stream_p": p1["even_stream"]["p_value"],
                "even_stream_flagged": p1["even_stream"]["flagged"],
                "flag_threshold": p1["flag_threshold"],
            },
            "pass": bool(d_pass),
        }
    )

    # --- (e) null expectation vs 16/16 flagged --------------------
    e_pass = (
        rel_close(
            g09["declared_counts"]["expected_false_positive_rows_per_census"],
            0.05,
        )
        and rel_close(p2["expected_false_positive_rows_per_census"], 0.05)
        and rel_close(p2["alpha"], 0.003125)
        and rel_close(g09["declared_counts"]["bonferroni_alpha"], 0.003125)
        and len(p2["signal_carrying_rows"]) == 16
    )
    claims.append(
        {
            "claim": "e",
            "description": "expected false positives 0.05 at alpha 0.003125, yet 16/16 flagged",
            "expected": {
                "expected_false_positive_rows_per_census": 0.05,
                "bonferroni_alpha": 0.003125,
                "flagged_rows": 16,
                "rows_per_census": 16,
            },
            "observed": {
                "expected_false_positive_rows_per_census": g09["declared_counts"][
                    "expected_false_positive_rows_per_census"
                ],
                "bonferroni_alpha": p2["alpha"],
                "flagged_rows": len(p2["signal_carrying_rows"]),
                "rows_per_census": g09["declared_counts"]["rows_per_census"],
            },
            "pass": bool(e_pass),
        }
    )

    # --- (f) real payload profile from G06 ------------------------
    real_signal = [
        (row["object"], row["row"]) for row in g06["signal_carrying_rows"]
    ]
    expected_signal = [("full256", 12), ("after_Z", 7), ("after_Z", 12)]
    real_max_delta = max(
        row["leave_one_out_delta"] for row in g06["signal_carrying_rows"]
    )
    f_pass = (
        real_signal == expected_signal
        and g06["executed_counts"]["signal_carrying_rows"] == 3
        and rel_close(real_max_delta, 59.39577660901182)
        and loose_close(real_max_delta, 59.4, 0.1)
    )
    claims.append(
        {
            "claim": "f",
            "description": "real payload (G06) flags only 3 sparse rows, max delta ~59.4",
            "expected": {
                "signal_carrying_rows": [list(pair) for pair in expected_signal],
                "max_signal_delta_approx": 59.4,
            },
            "observed": {
                "signal_carrying_rows": [list(pair) for pair in real_signal],
                "max_signal_delta": real_max_delta,
            },
            "pass": bool(f_pass),
        }
    )

    # --- machinery-defect evidence (pre-registered rule) ----------
    c1 = g09["controls"]["C1_fast_exact_equivalence"]
    c1_pass = c1["pass"] is True and rel_close(
        c1["max_abs_diff_exact_vs_fast"], 4.547473508864641e-13
    )
    negatives_flagged = not (n1_clean and n2_clean)
    machinery_defect_evidence = bool(negatives_flagged or not c1_pass)

    all_claims_pass = all(claim["pass"] for claim in claims)
    if all_claims_pass and not machinery_defect_evidence:
        verdict = "PLANT_DESIGN_DEFECT"
    elif machinery_defect_evidence:
        verdict = "MACHINERY_DEFECT"
    else:
        verdict = "DIAGNOSIS_NOT_REPRODUCED"
    all_pass = bool(all_claims_pass and not machinery_defect_evidence)

    declared_counts = {
        "source_reports": 2,
        "claims": 6,
        "claim_ids": ["a", "b", "c", "d", "e", "f"],
        "tolerance_relative": TOL,
        "address_checks": 0,
        "hits": 0,
    }
    executed_counts = {
        "source_reports": 2,
        "claims": len(claims),
        "claims_passed": sum(1 for claim in claims if claim["pass"]),
        "numeric_comparisons": CHECKS["n"],
        "address_checks": 0,
        "hits": 0,
    }

    report = {
        "agent": "H01",
        "experiment": "080-controls-repair-2026-12-02",
        "script": (
            "experiments/080-controls-repair-2026-12-02/scripts/"
            "h01_diagnosis_audit.py"
        ),
        "summary": (
            "H01 diagnosis audit: claims a-f reproduced from committed "
            "079 reports; verdict=" + verdict
        ),
        "source_reports": {
            "g09_controls_report": {
                "path": (
                    "experiments/079-odd-row-stream-2026-11-30/results/"
                    "g09_controls_report.json"
                ),
                "sha256": sha256_of(G09_PATH),
            },
            "g06_row_loo_report": {
                "path": (
                    "experiments/079-odd-row-stream-2026-11-30/results/"
                    "g06_row_loo_report.json"
                ),
                "sha256": sha256_of(G06_PATH),
            },
        },
        "diagnosis_basis": (
            "diagnosis derived from committed CI artifacts of "
            "Experiment 079; this probe re-checks the numbers in CI"
        ),
        "declared_counts": declared_counts,
        "executed_counts": executed_counts,
        "claims": claims,
        "machinery_controls": {
            "c1_fast_exact_equivalence_pass": bool(c1["pass"]),
            "c1_max_abs_diff_exact_vs_fast": c1["max_abs_diff_exact_vs_fast"],
            "negatives_flagged_anything": negatives_flagged,
            "machinery_defect_evidence": machinery_defect_evidence,
        },
        "controls": {"all_pass": all_pass},
        "hits": [],
        "verdict": verdict,
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(
        json.dumps(report, indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )
    print(
        "H01 diagnosis audit: claims {}/{} passed, verdict={}, "
        "all_pass={}, hits=0".format(
            executed_counts["claims_passed"],
            executed_counts["claims"],
            verdict,
            all_pass,
        )
    )
    raise SystemExit(0 if all_pass else 1)


if __name__ == "__main__":
    main()
