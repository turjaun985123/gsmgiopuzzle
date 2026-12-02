"""H08 (Batch 008 / Experiment 080): even-stream anatomy.

Localises, INSIDE the full256 even-row stream only, the order
statistic that G01 (Batch 007 / Experiment 079) found in that stream:
statistic 193.9076923076923, p = 0.00630 under its within-stream
refined conditional null (10,000 perms, seed 20261201). Method is the
D04 pattern: leave-one-out (LOO) deltas of the stream's own 072
statistic, groups = the stream's rows (original row numbers
0,2,4,6,8,10,12,14 -- indices are never reset), conditional null =
shuffle letters within their aligned selector classes within the
even stream, 10,000 permutations, seed 20261210.

LOCALISATION ONLY: no decoder is proposed, no reading is attempted,
no key material is derived, no EC math is performed (hits is []).

STATISTIC SOURCE: table/prepare/score are copied VERBATIM from
experiments/072-prime-bit-selector-2026-10-14/order_audit.py, exactly
as copied in G01 (that module cannot be imported in CI -- it imports
scipy and, via 070's probe, base58/coincurve, none of which are CI
dependencies). This script uses stdlib + numpy only. NO
scipy/base58/coincurve imports anywhere (D04 guarded-import lesson:
no unguarded imports of those packages, and no import-by-path of
order_audit.py either -- verbatim copies only).

PRE-REGISTERED FAMILIES (agents/H08.md, written before this script):
  Family A -- columns within the even stream: 16 units (original
              index % 16), 8 positions each. alpha = 0.05/16 = 0.003125.
  Family B -- selector classes present among even-stream positions:
              B/C/D/E as present (all four present per G01's census:
              B=23, C=38, D=35, E=32). alpha = 0.05/(#classes present)
              = 0.05/4 = 0.0125.
  Family C -- the 8 even rows themselves (original rows
              0,2,4,6,8,10,12,14), 16 positions each.
              alpha = 0.05/8 = 0.00625.
A unit is signal-carrying iff its permutation p < its family's alpha.
Degenerate units (<= 2 positions) are flagged sub_evidence and are
never standalone evidence.

CONTROLS:
  1. Stream construction vs G01's committed census: size 128,
     positions and letters identical, sha256 of the stream letters
     equal to G01's recorded value.
  2. Reproduction: the stream statistic recomputed exactly as G01
     did equals G01's recorded 193.9076923076923 within 1e-6, and
     the recomputed full-statistic permutation p (seed 20261210)
     is < 0.05 -- the same direction as G01's p = 0.00630.
  3. Fast/exact equivalence: max |exact - fast| < 1e-8 over the
     observed full statistic and every observed LOO delta.
  4. Shuffled-stream calibration: a within-class shuffled even
     stream (shuffle seed 20261210+999) run through the identical
     LOO machinery (10,000 perms, seed 20261210+1) must yield ZERO
     signal-carrying units in every family; otherwise all claims
     are suppressed (claimed lists emptied, recorded in the report)
     and controls.all_pass is false.

Writes results/h08_even_stream_anatomy_report.json and prints a
one-line summary. Exit 0 always (failures recorded in the report,
D04 pattern). Run only in CI.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/080-...
OUT = EXP_DIR / "results" / "h08_even_stream_anatomy_report.json"
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
G01_REPORT = (
    ROOT / "experiments/079-odd-row-stream-2026-11-30/results/"
    "g01_parity_stream_census_report.json"
)

SEED = 20261210
PERMUTATIONS = 10_000
CALIBRATION_SHUFFLE_SEED = SEED + 999
CALIBRATION_SEED = SEED + 1
N_COLUMNS = 16
SELECTOR_SYMBOLS = "BCDE"
EVEN_ROWS = (0, 2, 4, 6, 8, 10, 12, 14)
STREAM_SIZE = 128

# G01's committed census values for the full256 even stream
# (experiments/079.../results/g01_parity_stream_census_report.json).
G01_STREAM = "full256_even"
G01_SHA256 = "5526669fbabbdf3656a2ca734a4449c2da865ba9065e7d709a391548caf77de6"
G01_STATISTIC = 193.9076923076923
G01_P_VALUE = 0.006299370062993701

ALPHA_A = 0.05 / 16          # 0.003125
ALPHA_C = 0.05 / 8           # 0.00625
# Family B alpha depends on the number of classes present; it is
# computed in-script as 0.05 / n_classes_present and recorded. Per
# G01's census all four classes are present, so alpha_B = 0.0125.

DECLARED_COUNTS = {
    "stream_size": STREAM_SIZE,
    "families": 3,
    "units_family_a_columns": N_COLUMNS,
    "units_family_b_selector_classes": 4,
    "units_family_c_even_rows": len(EVEN_ROWS),
    "units_total": N_COLUMNS + 4 + len(EVEN_ROWS),
    "permutations_per_unit": PERMUTATIONS,
}

# ---------------------------------------------------------------------------
# 072 statistic -- copied VERBATIM from
# experiments/072-prime-bit-selector-2026-10-14/order_audit.py
# (functions table, prepare, score), via the identical copies in G01.
# ---------------------------------------------------------------------------


def table(values: np.ndarray, groups: np.ndarray, classes: int) -> np.ndarray:
    return np.bincount(groups*classes + values, minlength=(int(groups.max())+1)*classes).reshape(-1,classes)


def prepare(values: np.ndarray, groups: np.ndarray, classes: int) -> tuple[np.ndarray,np.ndarray,np.ndarray]:
    # Remove absent groups/symbols before testing; row sizes need not be equal.
    tab = table(values,groups,classes)
    rows, cols = tab.sum(1)>0, tab.sum(0)>0
    compact = tab[rows][:,cols]
    expected = compact.sum(1)[:,None] * compact.sum(0)[None,:] / compact.sum()
    return expected,rows,cols


def score(values: np.ndarray, groups: np.ndarray, classes: int,
          prepared: tuple[np.ndarray,np.ndarray,np.ndarray]) -> float:
    expected,rows,cols = prepared
    actual = table(values,groups,classes)[rows][:,cols]
    return float(((actual-expected)**2/expected).sum())


def exact_score(values: np.ndarray, groups: np.ndarray, n_letters: int) -> float:
    return score(values, groups, n_letters, prepare(values, groups, n_letters))


# ---------------------------------------------------------------------------
# Fast chi-square for the permutation loop (D04). Algebraically
# identical to the 072 score: sum (A-E)^2/E = N * sum_{A>0} A^2 /
# (row_sum * col_sum) - N, with E = row_sum * col_sum / N. Equivalence
# against the exact score is asserted in the controls.
# ---------------------------------------------------------------------------


def fast_score(tab: np.ndarray) -> float:
    total = float(tab.sum())
    if total == 0.0:
        return 0.0
    row_sum = tab.sum(axis=1, keepdims=True)
    col_sum = tab.sum(axis=0, keepdims=True)
    denom = row_sum * col_sum
    safe = np.where(denom > 0, denom, 1.0)
    terms = np.where(tab > 0, (tab * tab) / safe, 0.0)
    return float(total * terms.sum() - total)


def fast_table(values: np.ndarray, rows_compact: np.ndarray, n_letters: int,
               n_rows: int) -> np.ndarray:
    return np.bincount(
        rows_compact * n_letters + values, minlength=n_rows * n_letters
    ).reshape(n_rows, n_letters).astype(float)


# ---------------------------------------------------------------------------
# LOO localisation over the even stream. rows_orig are the original
# row numbers (never reset; used for every exact score); rows_compact
# maps them to 0..7 purely as an array shape for the fast tables --
# the 072 prepare() compacts absent groups identically, so the
# statistic is unchanged.
# Unit order: [columns 0..15] + [classes present] + [even rows].
# ---------------------------------------------------------------------------


def localise(vals, rows_orig, rows_compact, cols_idx, sels, n_letters,
             classes_present, permutations, seed, exact: bool):
    n_rows = len(EVEN_ROWS)
    n_units = N_COLUMNS + len(classes_present) + n_rows

    full_exact = exact_score(vals, rows_orig, n_letters) if exact else None
    full_fast = fast_score(fast_table(vals, rows_compact, n_letters, n_rows))

    obs_delta_fast = np.zeros(n_units)
    obs_delta_exact: list = [None] * n_units
    unit_masks = []
    for c in range(N_COLUMNS):
        unit_masks.append(cols_idx != c)
    for k in classes_present:
        unit_masks.append(sels != k)
    for r in range(n_rows):
        unit_masks.append(rows_compact != r)
    for u, keep in enumerate(unit_masks):
        obs_delta_fast[u] = full_fast - fast_score(
            fast_table(vals[keep], rows_compact[keep], n_letters, n_rows)
        )
        if exact:
            obs_delta_exact[u] = full_exact - exact_score(
                vals[keep], rows_orig[keep], n_letters
            )

    class_positions = [
        np.flatnonzero(sels == k) for k in range(len(SELECTOR_SYMBOLS))
        if len(np.flatnonzero(sels == k))
    ]
    rng = np.random.default_rng(seed)
    exceed = np.zeros(n_units, dtype=int)
    full_exceed = 0
    sums = np.zeros(n_units)
    squares = np.zeros(n_units)
    full_sum = 0.0
    full_squares = 0.0
    for _ in range(permutations):
        shuffled = vals.copy()
        for positions in class_positions:
            shuffled[positions] = rng.permutation(vals[positions])
        base = (rows_compact * n_letters + shuffled).astype(np.int64)
        full_tab = np.bincount(
            base, minlength=n_rows * n_letters
        ).reshape(n_rows, n_letters).astype(float)
        col_tabs = np.bincount(
            base * N_COLUMNS + cols_idx, minlength=n_rows * n_letters * N_COLUMNS
        ).reshape(n_rows, n_letters, N_COLUMNS)
        class_tabs = np.bincount(
            base * len(SELECTOR_SYMBOLS) + sels,
            minlength=n_rows * n_letters * len(SELECTOR_SYMBOLS),
        ).reshape(n_rows, n_letters, len(SELECTOR_SYMBOLS))
        s_perm = fast_score(full_tab)
        full_exceed += int(s_perm >= full_fast - 1e-10)
        full_sum += s_perm
        full_squares += s_perm * s_perm
        deltas = np.empty(n_units)
        for c in range(N_COLUMNS):
            deltas[c] = s_perm - fast_score(full_tab - col_tabs[:, :, c])
        for j, k in enumerate(classes_present):
            deltas[N_COLUMNS + j] = s_perm - fast_score(
                full_tab - class_tabs[:, :, k]
            )
        for r in range(n_rows):
            tab_wo = full_tab.copy()
            tab_wo[r, :] = 0.0
            deltas[N_COLUMNS + len(classes_present) + r] = (
                s_perm - fast_score(tab_wo)
            )
        exceed += (deltas >= obs_delta_fast - 1e-10)
        sums += deltas
        squares += deltas * deltas

    def p_value(count: int) -> float:
        return (int(count) + 1) / (permutations + 1)

    units = []
    for u in range(n_units):
        mean = float(sums[u] / permutations)
        var = max(0.0, float(squares[u] / permutations - mean * mean))
        p = p_value(int(exceed[u]))
        units.append(
            {
                "observed_delta_fast": float(obs_delta_fast[u]),
                "observed_delta_exact": obs_delta_exact[u],
                "exceedances": int(exceed[u]),
                "permutations": int(permutations),
                "p_value": p,
                "p_mc_standard_error": float(
                    np.sqrt(p * (1 - p) / (permutations + 1))
                ),
                "null_delta_mean": mean,
                "null_delta_sd": float(np.sqrt(var)),
            }
        )
    full_mean = float(full_sum / permutations)
    full_var = max(0.0, float(full_squares / permutations - full_mean * full_mean))
    return {
        "full_statistic_exact": full_exact,
        "full_statistic_fast": full_fast,
        "full_permutation": {
            "exceedances": int(full_exceed),
            "permutations": int(permutations),
            "p_value": p_value(int(full_exceed)),
            "null_mean": full_mean,
            "null_sd": float(np.sqrt(full_var)),
        },
        "units": units,
    }


# ---------------------------------------------------------------------------
# Main report builder
# ---------------------------------------------------------------------------


def build_report() -> dict:
    order_doc = json.loads(ORDER_REPORT.read_text(encoding="utf-8"))
    payload, selector = order_doc["payload"], order_doc["selector"]
    assert len(payload) == 256 and len(selector) == 256

    g01_doc = json.loads(G01_REPORT.read_text(encoding="utf-8"))
    g01_stream = next(
        s for s in g01_doc["streams"] if s["stream"] == G01_STREAM
    )

    # ---- Build the even stream exactly as G01 did -------------------
    positions = [i for i in range(256) if (i // 16) % 2 == 0]
    letters = "".join(payload[i] for i in positions)
    stream_sha256 = hashlib.sha256(letters.encode("ascii")).hexdigest()

    alphabet = "".join(sorted(set(payload)))
    n_letters = len(alphabet)
    vals = np.array([alphabet.index(payload[i]) for i in positions])
    sels = np.array([SELECTOR_SYMBOLS.index(selector[i]) for i in positions])
    rows_orig = np.array([i // 16 for i in positions], dtype=int)
    cols_idx = np.array([i % 16 for i in positions], dtype=int)
    row_compact_map = {r: j for j, r in enumerate(EVEN_ROWS)}
    rows_compact = np.array([row_compact_map[int(r)] for r in rows_orig])

    classes_present = [
        k for k in range(len(SELECTOR_SYMBOLS))
        if int((sels == k).sum()) > 0
    ]
    n_classes_present = len(classes_present)
    alpha_b = 0.05 / n_classes_present

    # ---- Main localisation ------------------------------------------
    loc = localise(
        vals, rows_orig, rows_compact, cols_idx, sels, n_letters,
        classes_present, PERMUTATIONS, SEED, exact=True,
    )
    full_stat = loc["full_statistic_exact"]

    def make_record(family, unit_label, unit_key, positions_count, unit,
                    threshold):
        without = full_stat - unit["observed_delta_exact"]
        return {
            "family": family,
            "unit": unit_label,
            "unit_key": unit_key,
            "positions_in_stream": int(positions_count),
            "sub_evidence": bool(positions_count <= 2),
            "observed_full_statistic": full_stat,
            "statistic_without_unit": without,
            "leave_one_out_delta": unit["observed_delta_exact"],
            "leave_one_out_delta_fast": unit["observed_delta_fast"],
            "delta_fraction_of_full": (
                unit["observed_delta_exact"] / full_stat if full_stat else 0.0
            ),
            "permutation_p": unit["p_value"],
            "permutation_exceedances": unit["exceedances"],
            "permutations": unit["permutations"],
            "p_mc_standard_error": unit["p_mc_standard_error"],
            "null_delta_mean": unit["null_delta_mean"],
            "null_delta_sd": unit["null_delta_sd"],
            "bonferroni_threshold": threshold,
            "signal_carrying": bool(unit["p_value"] < threshold),
        }

    columns_records = []
    classes_records = []
    rows_records = []
    raw_carrying: list = []
    for c in range(N_COLUMNS):
        rec = make_record(
            "A_columns", f"column_{c}", c, int((cols_idx == c).sum()),
            loc["units"][c], ALPHA_A,
        )
        columns_records.append(rec)
        if rec["signal_carrying"]:
            raw_carrying.append(
                {"family": "A_columns", "unit": rec["unit"],
                 "p_value": rec["permutation_p"],
                 "leave_one_out_delta": rec["leave_one_out_delta"]}
            )
    for j, k in enumerate(classes_present):
        rec = make_record(
            "B_selector_classes", f"class_{SELECTOR_SYMBOLS[k]}",
            SELECTOR_SYMBOLS[k], int((sels == k).sum()),
            loc["units"][N_COLUMNS + j], alpha_b,
        )
        classes_records.append(rec)
        if rec["signal_carrying"]:
            raw_carrying.append(
                {"family": "B_selector_classes", "unit": rec["unit"],
                 "p_value": rec["permutation_p"],
                 "leave_one_out_delta": rec["leave_one_out_delta"]}
            )
    for r, row_label in enumerate(EVEN_ROWS):
        u = N_COLUMNS + n_classes_present + r
        rec = make_record(
            "C_even_rows", f"row_{row_label}", row_label,
            int((rows_compact == r).sum()), loc["units"][u], ALPHA_C,
        )
        rows_records.append(rec)
        if rec["signal_carrying"]:
            raw_carrying.append(
                {"family": "C_even_rows", "unit": rec["unit"],
                 "p_value": rec["permutation_p"],
                 "leave_one_out_delta": rec["leave_one_out_delta"]}
            )

    # ---- Control 4: shuffled-stream calibration ----------------------
    rng_shuffle = np.random.default_rng(CALIBRATION_SHUFFLE_SEED)
    shuffled_vals = vals.copy()
    for k in range(len(SELECTOR_SYMBOLS)):
        pos = np.flatnonzero(sels == k)
        if len(pos):
            shuffled_vals[pos] = rng_shuffle.permutation(vals[pos])
    calib = localise(
        shuffled_vals, rows_orig, rows_compact, cols_idx, sels,
        n_letters, classes_present, PERMUTATIONS, CALIBRATION_SEED,
        exact=False,
    )
    calib_carrying = {"A_columns": [], "B_selector_classes": [],
                      "C_even_rows": []}
    for c in range(N_COLUMNS):
        if calib["units"][c]["p_value"] < ALPHA_A:
            calib_carrying["A_columns"].append(f"column_{c}")
    for j, k in enumerate(classes_present):
        if calib["units"][N_COLUMNS + j]["p_value"] < alpha_b:
            calib_carrying["B_selector_classes"].append(
                f"class_{SELECTOR_SYMBOLS[k]}"
            )
    for r, row_label in enumerate(EVEN_ROWS):
        u = N_COLUMNS + n_classes_present + r
        if calib["units"][u]["p_value"] < ALPHA_C:
            calib_carrying["C_even_rows"].append(f"row_{row_label}")
    calib_any = any(calib_carrying[f] for f in calib_carrying)
    claims_suppressed = bool(calib_any)
    claimed_carrying = [] if claims_suppressed else list(raw_carrying)

    # ---- Controls 1-3 -------------------------------------------------
    construction_pass = bool(
        len(positions) == STREAM_SIZE
        and positions == [int(i) for i in g01_stream["positions"]]
        and letters == g01_stream["letters"]
        and stream_sha256 == g01_stream["sha256"] == G01_SHA256
    )
    stat_abs_diff = abs(full_stat - G01_STATISTIC)
    repro_p = loc["full_permutation"]["p_value"]
    reproduction_pass = bool(stat_abs_diff < 1e-6 and repro_p < 0.05)

    max_diff = abs(full_stat - loc["full_statistic_fast"])
    for unit in loc["units"]:
        if unit["observed_delta_exact"] is not None:
            max_diff = max(
                max_diff,
                abs(unit["observed_delta_exact"]
                    - unit["observed_delta_fast"]),
            )
    fast_exact_pass = bool(max_diff < 1e-8)

    controls = {
        "stream_construction_vs_g01_census": {
            "stream_size": len(positions),
            "expected_size": STREAM_SIZE,
            "positions_match_g01": bool(
                positions == [int(i) for i in g01_stream["positions"]]
            ),
            "letters_match_g01": bool(letters == g01_stream["letters"]),
            "sha256": stream_sha256,
            "g01_recorded_sha256": g01_stream["sha256"],
            "expected_sha256": G01_SHA256,
            "pass": construction_pass,
        },
        "statistic_reproduction_vs_g01": {
            "observed_statistic": full_stat,
            "g01_recorded_statistic": G01_STATISTIC,
            "abs_diff": stat_abs_diff,
            "tolerance": 1e-6,
            "recomputed_full_permutation_p": repro_p,
            "g01_recorded_p": G01_P_VALUE,
            "p_direction": "recomputed p < 0.05, same direction as "
                           "G01's p = 0.00630 (seed differs by "
                           "pre-registration: 20261210 vs 20261201)",
            "pass": reproduction_pass,
        },
        "fast_score_equivalence": {
            "max_abs_diff_exact_vs_fast": float(max_diff),
            "tolerance": 1e-8,
            "pass": fast_exact_pass,
        },
        "shuffled_stream_calibration": {
            "design": "letters shuffled only within their aligned "
                      "selector class within the even stream "
                      f"(shuffle seed {CALIBRATION_SHUFFLE_SEED}), then "
                      "the identical LOO machinery (10,000 perms, "
                      f"seed {CALIBRATION_SEED})",
            "signal_carrying_units_by_family": calib_carrying,
            "pass": bool(not calib_any),
        },
    }
    controls["all_pass"] = bool(
        construction_pass and reproduction_pass and fast_exact_pass
        and controls["shuffled_stream_calibration"]["pass"]
    )

    executed_counts = {
        "stream_size": len(positions),
        "families": 3,
        "units_family_a_columns": len(columns_records),
        "units_family_b_selector_classes": len(classes_records),
        "units_family_c_even_rows": len(rows_records),
        "units_total": (
            len(columns_records) + len(classes_records) + len(rows_records)
        ),
        "permutations_per_unit": PERMUTATIONS,
    }

    return {
        "agent": "H08",
        "experiment": "080-controls-repair-2026-12-02",
        "script": "experiments/080-controls-repair-2026-12-02/scripts/"
                  "h08_even_stream_anatomy.py",
        "summary": {
            "assignment": "localise the full256 even-row stream's "
                          "G01 order statistic (193.9076923076923, "
                          "p = 0.00630) inside the even stream via "
                          "D04-pattern leave-one-out deltas of the "
                          "stream's own 072 statistic. Localisation "
                          "only; no decoder, no key material.",
            "stream": {
                "name": G01_STREAM,
                "size": len(positions),
                "even_rows": list(EVEN_ROWS),
                "sha256": stream_sha256,
                "observed_statistic": full_stat,
                "full_conditional_permutation": loc["full_permutation"],
            },
            "decomposition_method": "leave-one-out deltas (NOT "
                                    "additive): delta_unit = S_full "
                                    "- S_without_unit, recomputed "
                                    "with 072 prepare/score per subset",
            "null_model": "conditional (072): shuffle letters only "
                          "within their aligned B/C/D/E selector "
                          "class within the even stream",
            "seed": SEED,
            "bonferroni_thresholds": {
                "A_columns": ALPHA_A,
                "B_selector_classes": alpha_b,
                "C_even_rows": ALPHA_C,
            },
            "classes_present": [SELECTOR_SYMBOLS[k]
                                for k in classes_present],
            "signal_carrying_units_raw": raw_carrying,
            "signal_carrying_units_claimed": claimed_carrying,
            "claims_suppressed_due_to_miscalibration": claims_suppressed,
            "units_executed": executed_counts["units_total"],
        },
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": executed_counts,
        "controls": controls,
        "hits": [],
        "columns": columns_records,
        "selector_classes": classes_records,
        "even_rows": rows_records,
        "signal_carrying_units": claimed_carrying,
        "signal_carrying_units_raw": raw_carrying,
        "claims_suppressed_due_to_miscalibration": claims_suppressed,
    }


def main() -> int:
    try:
        report = build_report()
        ok = bool(report["controls"]["all_pass"])
        claimed = report["signal_carrying_units"]
        line = (
            "H08 even-stream anatomy: stream=128 units=28 "
            f"(A=16 B=4 C=8) perms/unit={PERMUTATIONS} seed={SEED} "
            f"controls_pass={ok} "
            f"suppressed={report['claims_suppressed_due_to_miscalibration']} "
            f"carrying={[(s['family'], s['unit']) for s in claimed]} "
            "hits=0 -> "
            "experiments/080-controls-repair-2026-12-02/results/"
            "h08_even_stream_anatomy_report.json"
        )
    except Exception as exc:
        report = {
            "agent": "H08",
            "experiment": "080-controls-repair-2026-12-02",
            "script": "experiments/080-controls-repair-2026-12-02/scripts/"
                      "h08_even_stream_anatomy.py",
            "summary": {"error": f"{type(exc).__name__}: {exc}"},
            "declared_counts": DECLARED_COUNTS,
            "executed_counts": {
                "stream_size": 0, "families": 0,
                "units_family_a_columns": 0,
                "units_family_b_selector_classes": 0,
                "units_family_c_even_rows": 0,
                "units_total": 0, "permutations_per_unit": 0,
            },
            "controls": {"all_pass": False},
            "hits": [],
            "columns": [],
            "selector_classes": [],
            "even_rows": [],
            "signal_carrying_units": [],
            "signal_carrying_units_raw": [],
            "claims_suppressed_due_to_miscalibration": True,
        }
        line = (
            "H08 even-stream anatomy: FAILED "
            f"({type(exc).__name__}: {exc}); error recorded in report -> "
            "experiments/080-controls-repair-2026-12-02/results/"
            "h08_even_stream_anatomy_report.json"
        )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(line, flush=True)
    return 0  # Exit 0 always, per D04 pattern.


if __name__ == "__main__":
    raise SystemExit(main())
