"""F09 controls (Batch 006 / Experiment 078): planted column x
row-parity ordered structure in a synthetic payload.

Purpose: F02's column x row-parity census machinery must recover
exactly the planted cell, and nothing else; the unplanted shuffled
payload must yield no signal-carrying cell. This probe implements,
SELF-CONTAINED, the same cell test F02 uses -- it does NOT import
F02's script (parallel batch); the statistic machinery
(table/prepare/score, fast_score) is copied from
experiments/077-restricted-decoder-2026-11-30/scripts/
e08_second_order.py, which copied table/prepare/score verbatim from
experiments/072-prime-bit-selector-2026-10-14/order_audit.py and
fast_score from 076 D04.

CELL TEST (F02 pattern): for each of the 32 cells (16 columns,
column = original index % 16, x 2 row parities, parity =
(original index // 16) % 2) of a single object, the D04-pattern
leave-one-out delta of the 072 conditional row statistic,

    delta_cell = S_full - S_without_cell

(groups = original row, indices never reset), with a conditional
permutation null: letters shuffled only within their aligned
B/C/D/E selector class, 10,000 permutations, seed 20261130, ONE
shared default_rng(20261130) stream per census yielding all 32
cells' nulls. p = (exceedances + 1) / (permutations + 1),
exceedance = perm delta >= observed delta - 1e-10 (fast score;
exact/fast equivalence checked on every observed table, C1).

FAMILY THRESHOLD (stated in advance, agents/F09.md): the family is
the 32-cell single-object census; alpha = 0.05 / 32 = 0.0015625
(Bonferroni over the 32 cells). A cell is signal-carrying iff
p < alpha. Pre-stated chance expectation: 32 * alpha = 0.05 false
positives per census under the null.

SYNTHETIC PAYLOADS (seed 20261130 throughout):
  * Base: the REAL even256 letter bag (payload of
    experiments/072-prime-bit-selector-2026-10-14/order_report.json)
    shuffled by numpy.random.default_rng(20261130).permutation,
    with the REAL aligned selector kept (E09 pattern). Real data
    is used only as letter bag + selector source.
  * Plant (parameters chosen and recorded in agents/F09.md BEFORE
    this script was written; D09's proven column-plant form):
    planted cell = column 5 x odd row (8 positions). Its positions,
    in increasing index order, receive the 8 largest letters of the
    real letter bag in ascending order; all other positions receive
    the remaining 248 letters in the order they appear in the
    seeded shuffle after stable removal of one instance of each
    planted letter. The global letter bag is preserved exactly;
    the selector is unchanged. The pre-chosen named selector class
    is B: the planted cell's class-B positions (counted in-script)
    lie inside the planted cell and their planted letters form an
    ascending subsequence of the plant. No even-row position of
    column 5 is a plant position.

ASSERTIONS (each recorded pass/fail; exit 1 if any fails):
  P1 the planted cell (column 5, odd row) is signal-carrying in
     the planted census.
  P2 the planted cell is the ONLY signal-carrying cell in the
     planted 32-cell census (hence the only one among column 5's
     two parity cells, and no other cell beyond the pre-stated
     chance expectation of 0.05 false positives).
  N1 the same census on the UNPLANTED shuffled payload yields
     zero signal-carrying cells.
  N2 (column 5, even row) is not signal-carrying in the planted
     census.
  C0 statistic fixture: copied 072 score on a perfectly associated
     2x2 table (values [0,0,1,1], groups [0,0,1,1]) == 4.0 exactly.
  C1 fast/exact equivalence: max |exact - fast| over every observed
     full and LOO delta in both censuses < 1e-8.
  C2 construction integrity: shuffle and plant each preserve the
     real letter bag exactly; planted positions carry exactly the
     declared ascending largest slice; the multiset outside the
     planted cell equals the shuffled payload minus that slice.

Deterministic: seed 20261130 throughout. Stdlib + numpy only. No
decoder, no key material, no EC derivation (hits always []).
Payloads/cells identified by SHA-256 hashes and counts only.
Output: experiments/078-parity-residues-2026-11-30/results/
        f09_controls_report.json ; prints exactly one summary line.
Run only in CI.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/078-...
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
OUT = EXP_DIR / "results" / "f09_controls_report.json"

SEED = 20261130
PERMUTATIONS = 10_000
FAST_TOL = 1e-8
N_ROWS = 16
N_COLUMNS = 16
N_PARITIES = 2
N_CELLS = N_COLUMNS * N_PARITIES  # 32, single-object census
ALPHA = 0.05 / N_CELLS  # 0.0015625, Bonferroni over the 32 cells
EXPECTED_FALSE_POSITIVES = N_CELLS * ALPHA  # 0.05 per census
N_SELECTOR_CLASSES = 4
SELECTOR_SYMBOLS = "BCDE"

# Planted parameters -- chosen and recorded in agents/F09.md BEFORE
# this script was written.
PLANTED_COLUMN = 5
PLANTED_PARITY = 1  # odd rows
PLANTED_CLASS = "B"
PLANTED_CELL_SIZE = 8  # 16 rows x 1 column, odd rows only

DECLARED_COUNTS = dict(
    censuses=2,
    cells_per_census=N_CELLS,
    cell_tests=2 * N_CELLS,
    permutations_per_census=PERMUTATIONS,
    total_permutations=2 * PERMUTATIONS,
    planted_cell_positions=PLANTED_CELL_SIZE,
    planted_letters=PLANTED_CELL_SIZE,
    payload_length=256,
    selector_classes=N_SELECTOR_CLASSES,
    assertions=4,
    machinery_controls=3,
    address_checks=0,
    bonferroni_alpha=ALPHA,
    expected_false_positives_per_census=EXPECTED_FALSE_POSITIVES,
)

# ---------------------------------------------------------------------------
# Row statistic -- copied from
# experiments/077-restricted-decoder-2026-11-30/scripts/
# e08_second_order.py (table/prepare/score verbatim from
# experiments/072-prime-bit-selector-2026-10-14/order_audit.py;
# fast_score/fast_table from 076 D04 via E08). Numpy only.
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


def fast_table(values: np.ndarray, groups: np.ndarray, n_letters: int,
               n_rows: int) -> np.ndarray:
    return np.bincount(
        groups * n_letters + values, minlength=n_rows * n_letters
    ).reshape(n_rows, n_letters).astype(float)


def exact_score(values: np.ndarray, groups: np.ndarray, n_letters: int) -> float:
    return score(values, groups, n_letters, prepare(values, groups, n_letters))


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def values_to_text(values: np.ndarray, alphabet: str) -> str:
    return "".join(alphabet[int(v)] for v in values)


# ---------------------------------------------------------------------------
# Column x row-parity census -- F02's cell test, self-contained.
# Cells are coded u = column * 2 + parity (column = index % 16,
# parity = (index // 16) % 2). One shared conditional permutation
# stream (fresh default_rng(SEED)) yields every cell's null
# (E08/F02 pattern, vectorised over the 32 cells per permutation).
# ---------------------------------------------------------------------------


def census(values: np.ndarray, rows: np.ndarray, states: np.ndarray,
           code: np.ndarray, n_letters: int) -> tuple[dict, float]:
    full_exact = exact_score(values, rows, n_letters)
    full_fast = fast_score(fast_table(values, rows, n_letters, N_ROWS))

    base_obs = (rows * n_letters + values).astype(np.int64)
    tabs_obs = np.bincount(
        base_obs * N_CELLS + code,
        minlength=N_ROWS * n_letters * N_CELLS,
    ).reshape(N_ROWS, n_letters, N_CELLS)
    full_tab_obs = tabs_obs.sum(axis=2)

    obs_fast = np.zeros(N_CELLS)
    obs_exact = np.zeros(N_CELLS)
    max_diff = abs(full_exact - full_fast)
    for u in range(N_CELLS):
        obs_fast[u] = full_fast - fast_score(full_tab_obs - tabs_obs[:, :, u])
        keep = code != u
        obs_exact[u] = full_exact - exact_score(
            values[keep], rows[keep], n_letters
        )
        max_diff = max(max_diff, abs(obs_exact[u] - obs_fast[u]))

    class_positions = [
        np.flatnonzero(states == k) for k in range(N_SELECTOR_CLASSES)
    ]
    class_positions = [p for p in class_positions if len(p)]
    rng = np.random.default_rng(SEED)
    exceed = np.zeros(N_CELLS, dtype=int)
    sums = np.zeros(N_CELLS)
    squares = np.zeros(N_CELLS)
    for _ in range(PERMUTATIONS):
        shuffled = values.copy()
        for positions in class_positions:
            shuffled[positions] = rng.permutation(values[positions])
        base = (rows * n_letters + shuffled).astype(np.int64)
        tabs = np.bincount(
            base * N_CELLS + code,
            minlength=N_ROWS * n_letters * N_CELLS,
        ).reshape(N_ROWS, n_letters, N_CELLS).astype(float)
        full_tab = tabs.sum(axis=2)
        s_full = fast_score(full_tab)
        loo = full_tab[:, :, None] - tabs
        tot = loo.sum(axis=(0, 1))
        row_sum = loo.sum(axis=1, keepdims=True)
        col_sum = loo.sum(axis=0, keepdims=True)
        denom = row_sum * col_sum
        safe = np.where(denom > 0, denom, 1.0)
        terms = np.where(loo > 0, (loo * loo) / safe, 0.0)
        s_loo = tot * terms.sum(axis=(0, 1)) - tot
        deltas = s_full - s_loo
        exceed += (deltas >= obs_fast - 1e-10)
        sums += deltas
        squares += deltas * deltas

    cells = []
    signal_cells = []
    for u in range(N_CELLS):
        column, parity = divmod(u, N_PARITIES)
        p_value = (int(exceed[u]) + 1) / (PERMUTATIONS + 1)
        mean = float(sums[u] / PERMUTATIONS)
        var = max(0.0, float(squares[u] / PERMUTATIONS - mean * mean))
        record = dict(
            column=column,
            parity="odd" if parity else "even",
            positions=int((code == u).sum()),
            position_indices=[int(i) for i in np.flatnonzero(code == u)],
            observed_full_statistic=full_exact,
            leave_one_out_delta_exact=float(obs_exact[u]),
            leave_one_out_delta_fast=float(obs_fast[u]),
            exceedances=int(exceed[u]),
            permutations=PERMUTATIONS,
            p_value=p_value,
            null_delta_mean=mean,
            null_delta_sd=float(np.sqrt(var)),
            bonferroni_alpha=ALPHA,
            signal_carrying=bool(p_value < ALPHA),
        )
        cells.append(record)
        if record["signal_carrying"]:
            signal_cells.append(
                dict(column=column, parity=record["parity"],
                     p_value=p_value,
                     leave_one_out_delta=float(obs_exact[u]))
            )
    result = dict(
        size=int(len(values)),
        full_statistic_exact=full_exact,
        full_statistic_fast=full_fast,
        cells=cells,
        signal_carrying_cells=signal_cells,
        n_signal_carrying=len(signal_cells),
        permutations_per_census=PERMUTATIONS,
        seed=SEED,
        null_model=(
            "conditional (072): shuffle letters only within their "
            "aligned B/C/D/E selector class; one shared stream "
            "yields all 32 cells (E08/F02 pattern)"
        ),
    )
    return result, float(max_diff)


# ---------------------------------------------------------------------------
# Main control run.
# ---------------------------------------------------------------------------


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    payload = report_doc["payload"]
    selector = report_doc["selector"]
    if len(payload) != 256 or len(selector) != 256:
        raise SystemExit("F09 FAIL: order_report payload/selector not 256")

    alphabet = "".join(sorted(set(payload)))
    n_letters = len(alphabet)
    vals_all = np.array([alphabet.index(c) for c in payload])
    states_all = np.array([SELECTOR_SYMBOLS.index(c) for c in selector])
    indices = np.arange(256)
    rows_all = indices // 16
    code_all = (indices % 16) * N_PARITIES + (rows_all % 2)

    # ---- C0: statistic fixture --------------------------------------
    fixture_values = np.array([0, 0, 1, 1])
    fixture_groups = np.array([0, 0, 1, 1])
    fixture_score = score(
        fixture_values, fixture_groups, 2,
        prepare(fixture_values, fixture_groups, 2),
    )
    c0_pass = bool(fixture_score == 4.0)

    # ---- Base synthetic payload: seeded shuffle of the real bag,
    # ---- real selector kept aligned (E09 pattern).
    shuffle_rng = np.random.default_rng(SEED)
    shuffled_vals = vals_all[shuffle_rng.permutation(256)]
    shuffled_text = values_to_text(shuffled_vals, alphabet)
    shuffle_preserves_bag = bool(
        Counter(shuffled_text) == Counter(payload)
    )

    # ---- Plant (parameters pre-registered in agents/F09.md).
    cell_positions = [
        int(i) for i in indices
        if i % 16 == PLANTED_COLUMN and (i // 16) % 2 == PLANTED_PARITY
    ]
    if len(cell_positions) != PLANTED_CELL_SIZE:
        raise SystemExit("F09 FAIL: planted cell size is not 8")
    cell_class_positions = [
        i for i in cell_positions if selector[i] == PLANTED_CLASS
    ]
    plant_vals = sorted(int(v) for v in vals_all)[-PLANTED_CELL_SIZE:]
    plant_letters = "".join(alphabet[v] for v in plant_vals)

    needed = Counter(plant_vals)
    remaining: list[int] = []
    for v in (int(x) for x in shuffled_vals):
        if needed[v] > 0:
            needed[v] -= 1
        else:
            remaining.append(v)
    if len(remaining) != 256 - PLANTED_CELL_SIZE:
        raise SystemExit("F09 FAIL: remaining letter count is not 248")
    other_positions = [int(i) for i in indices if i not in set(cell_positions)]
    planted_vals = np.empty(256, dtype=int)
    planted_vals[cell_positions] = plant_vals
    planted_vals[other_positions] = remaining
    planted_text = values_to_text(planted_vals, alphabet)

    c2_pass = bool(
        shuffle_preserves_bag
        and Counter(planted_text) == Counter(payload)
        and [int(v) for v in planted_vals[cell_positions]] == plant_vals
        and plant_vals == sorted(plant_vals)
        and Counter(int(v) for v in planted_vals[other_positions])
        == Counter(remaining)
    )

    # ---- Censuses: unplanted (N1) and planted (P1/P2/N2).
    unplanted, diff_unplanted = census(
        shuffled_vals, rows_all, states_all, code_all, n_letters
    )
    planted, diff_planted = census(
        planted_vals, rows_all, states_all, code_all, n_letters
    )
    max_diff = max(diff_unplanted, diff_planted)
    c1_pass = bool(max_diff < FAST_TOL)

    planted_u = PLANTED_COLUMN * N_PARITIES + PLANTED_PARITY
    even_u = PLANTED_COLUMN * N_PARITIES + (1 - PLANTED_PARITY)
    planted_cell_record = planted["cells"][planted_u]
    even_cell_record = planted["cells"][even_u]

    p1_pass = bool(planted_cell_record["signal_carrying"])
    planted_signal = [
        (c["column"], c["parity"]) for c in planted["signal_carrying_cells"]
    ]
    p2_pass = bool(planted_signal == [(PLANTED_COLUMN, "odd")])
    n1_pass = bool(unplanted["n_signal_carrying"] == 0)
    n2_pass = bool(not even_cell_record["signal_carrying"])

    assertions = {
        "P1_planted_cell_signal_carrying": {
            "pass": p1_pass,
            "cell": {"column": PLANTED_COLUMN, "parity": "odd"},
            "p_value": planted_cell_record["p_value"],
            "exceedances": planted_cell_record["exceedances"],
            "leave_one_out_delta": planted_cell_record[
                "leave_one_out_delta_exact"
            ],
            "alpha": ALPHA,
        },
        "P2_planted_cell_only_signal": {
            "pass": p2_pass,
            "signal_carrying_cells": [
                {"column": c, "parity": p} for c, p in planted_signal
            ],
            "other_signal_carrying_cells": len(planted_signal) - (
                1 if (PLANTED_COLUMN, "odd") in planted_signal else 0
            ),
            "expected_false_positives_per_census":
                EXPECTED_FALSE_POSITIVES,
            "alpha": ALPHA,
        },
        "N1_unplanted_census_clean": {
            "pass": n1_pass,
            "n_signal_carrying": unplanted["n_signal_carrying"],
            "signal_carrying_cells": unplanted["signal_carrying_cells"],
            "expected_false_positives_per_census":
                EXPECTED_FALSE_POSITIVES,
        },
        "N2_even_row_cell_clean": {
            "pass": n2_pass,
            "cell": {"column": PLANTED_COLUMN, "parity": "even"},
            "p_value": even_cell_record["p_value"],
            "exceedances": even_cell_record["exceedances"],
            "signal_carrying": even_cell_record["signal_carrying"],
        },
    }
    controls = {
        "C0_statistic_fixture": {
            "pass": c0_pass,
            "fixture": "values [0,0,1,1], groups [0,0,1,1], classes 2",
            "expected": 4.0,
            "observed": fixture_score,
        },
        "C1_fast_exact_equivalence": {
            "pass": c1_pass,
            "max_abs_diff_exact_vs_fast": float(max_diff),
            "tolerance": FAST_TOL,
        },
        "C2_construction_integrity": {
            "pass": c2_pass,
            "shuffle_preserves_bag": shuffle_preserves_bag,
            "plant_preserves_bag": bool(
                Counter(planted_text) == Counter(payload)
            ),
            "planted_positions_carry_declared_slice": bool(
                [int(v) for v in planted_vals[cell_positions]]
                == plant_vals
            ),
            "outside_cell_multiset_is_shuffle_minus_slice": bool(
                Counter(int(v) for v in planted_vals[other_positions])
                == Counter(remaining)
            ),
        },
    }
    all_pass = bool(
        p1_pass and p2_pass and n1_pass and n2_pass
        and c0_pass and c1_pass and c2_pass
    )

    summary = (
        f"F09 controls: planted_cell=(column {PLANTED_COLUMN}, odd) "
        f"alpha={ALPHA} P1={p1_pass} P2={p2_pass} N1={n1_pass} "
        f"N2={n2_pass} C0={c0_pass} C1={c1_pass} C2={c2_pass} "
        f"all_pass={all_pass} hits=0"
    )

    report = {
        "agent": "F09",
        "experiment": "078-parity-residues-2026-11-30",
        "script": (
            "experiments/078-parity-residues-2026-11-30/scripts/"
            "f09_controls.py"
        ),
        "summary": summary,
        "seed": SEED,
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": dict(
            censuses=2,
            cells_per_census=N_CELLS,
            cell_tests=2 * N_CELLS,
            permutations_per_census=PERMUTATIONS,
            total_permutations=2 * PERMUTATIONS,
            planted_cell_positions=len(cell_positions),
            planted_cell_class_B_positions=len(cell_class_positions),
            planted_letters=len(plant_vals),
            assertions=4,
            machinery_controls=3,
            address_checks=0,
        ),
        "planted_parameters": dict(
            column=PLANTED_COLUMN,
            row_parity="odd",
            selector_class_named=PLANTED_CLASS,
            cell_positions=cell_positions,
            cell_class_B_positions=cell_class_positions,
            plant_form=(
                "the planted cell's positions, in increasing index "
                "order, receive the 8 largest letters of the real "
                "even256 letter bag in ascending order (D09 column-"
                "plant form); all other positions receive the "
                "remaining 248 letters in seeded-shuffle order after "
                "stable removal of one instance of each planted "
                "letter; global letter bag preserved exactly; "
                "selector unchanged; no even-row position of the "
                "planted column is a plant position"
            ),
            plant_letters=plant_letters,
            plant_letters_sha256=sha256_hex(
                plant_letters.encode("ascii")
            ),
        ),
        "construction": dict(
            source=(
                "experiments/072-prime-bit-selector-2026-10-14/"
                "order_report.json (payload as letter bag + aligned "
                "selector only)"
            ),
            payload_sha256=sha256_hex(payload.encode("ascii")),
            selector_sha256=sha256_hex(selector.encode("ascii")),
            alphabet=alphabet,
            alphabet_size=n_letters,
            base_synthetic=(
                "real letter bag shuffled by numpy.random."
                "default_rng(20261130).permutation; real selector "
                "kept aligned (E09 pattern)"
            ),
            shuffled_payload_sha256=sha256_hex(
                shuffled_text.encode("ascii")
            ),
            planted_payload_sha256=sha256_hex(
                planted_text.encode("ascii")
            ),
        ),
        "statistic_source": (
            "table/prepare/score copied from experiments/077-"
            "restricted-decoder-2026-11-30/scripts/"
            "e08_second_order.py (verbatim from 072 order_audit.py); "
            "fast_score from 076 D04 via E08; F02's script NOT "
            "imported (parallel batch) -- the cell test is "
            "re-implemented from its PROTOCOL/F02.md definition"
        ),
        "family": dict(
            description=(
                "32-cell single-object census: 16 columns (index "
                "% 16) x 2 row parities ((index // 16) % 2)"
            ),
            bonferroni_alpha=ALPHA,
            expected_false_positives_per_census=
                EXPECTED_FALSE_POSITIVES,
        ),
        "assertions": assertions,
        "machinery_controls": controls,
        "censuses": dict(
            unplanted_shuffled=unplanted,
            planted=planted,
        ),
        "hits": [],
        "all_pass": all_pass,
        "limitations": (
            "Control only: validates that F02's column x row-parity "
            "cell test recovers a planted column x parity structure "
            "in synthetic data and stays clean on a shuffled "
            "payload. It says nothing about the real payload's "
            "cells; that verdict is F02's."
        ),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
