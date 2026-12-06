"""H09 meta-controls (Batch 008 / Experiment 080): every instrument
used in this batch must PASS on every plant shape it claims to
measure, and stay clean on shuffled data.

The binding pass matrix (assert vs record per plant x instrument
pair, with reasoning and the known instrument limits) is
pre-registered in agents/H09.md, written BEFORE this script. This
script implements that matrix exactly; no threshold is loosened or
changed here.

PLANTS (seed 20261210; base = real full256 bag shuffled once by
default_rng(20261210).permutation, real selector preserved; each
plant's non-plant positions are filled from the SAME base shuffle
after stable removal of one instance of each planted letter --
G09 pattern, homogeneous):
  PLANT-C (concentrated, H02 repair): rows 5 and 9 (indices 80-95,
     144-159) receive sorted(bag)[224:256] ascending.
  PLANT-X (cell, H03 repair): positions {25,57,89,121,153,185,217,
     249} (column 9 x odd rows) receive the 8 largest bag letters
     ascending.
  PLANT-D (distributed, 079/G09 original): the 128 odd-row
     positions receive the 128 largest bag letters ascending.
NEGATIVES:
  N1: PLANT-C with letters shuffled within selector class (fresh
     default_rng(20261210), classes B/C/D/E in order).
  N2: unplanted random payload, real bag shuffled by
     default_rng(20261211).permutation, selector kept.

INSTRUMENTS (implemented in-script from copied patterns; G09/G06/
F02 scripts are NOT imported):
  I1 row-LOO census (G09 pattern): 16 rows, conditional within-
     class null, 10,000 permutations, one shared stream per census;
     signal-carrying iff p < alpha = 0.05/16 = 0.003125.
  I2 CONTRAST test (H05-style): D = odd-row delta sum - even-row
     delta sum over the SAME permutation stream as I1; one-sided
     p = (#{D_perm >= D_obs - 1e-10} + 1) / 10001; significant iff
     p < 0.025.
  I3 cell census (F02 pattern): 32 cells (column = index % 16 x
     row parity) on the full256 object, LOO deltas, conditional
     null, 10,000 permutations; signal-carrying iff p < 0.05/64.

ASSERTED pairs (enter controls.all_pass): PLANT-C x I1 (carrying
rows == {5,9} exactly), PLANT-C x I2 (p < 0.025), PLANT-X x I2
(p < 0.025), PLANT-X x I3 (carrying cells == {(9, odd)} exactly),
N1 and N2 x {I1: zero carrying rows, I2: p >= 0.025, I3: zero
carrying cells}. RECORDED-only pairs (reported, never asserted):
PLANT-C x I3, PLANT-X x I1 (expected diffuse -- row-LOO does not
claim cell localisation), PLANT-D x {I1, I2, I3}.
Plus fixture reproduction, C0 statistic fixture, C1 fast/exact
equivalence (< 1e-8 over every observed full and LOO delta), C2
construction integrity for all plants.

Statistic: 072 conditional row statistic (table/prepare/score
copied verbatim from G09, itself verbatim from 072 order_audit.py;
fast_score/fast_table D04 pattern via G09/F02). Stdlib + numpy
only. No scipy/base58/coincurve. No decoder, no key material, no
EC derivation (hits always []). Deterministic. Run only in CI.
Output: experiments/080-controls-repair-2026-12-02/results/
        h09_meta_controls_report.json ; one summary line.
Exit nonzero iff controls.all_pass is False.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/080-...
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
OUT = EXP_DIR / "results" / "h09_meta_controls_report.json"

SEED = 20261210
N2_SEED = 20261211
PERMUTATIONS = 10_000
FAST_TOL = 1e-8
FIXTURE_TOL = 1e-6
FIXTURE_EXPECTED = 414.9997557997558  # 072 recorded full256 statistic
N_ROWS = 16
ROW_SIZE = 16
N_COLUMNS = 16
N_PARITIES = 2
N_CELLS = N_COLUMNS * N_PARITIES  # 32 cells on the full256 object
N_SELECTOR_CLASSES = 4
SELECTOR_SYMBOLS = "BCDE"
EXPECTED_ALPHABET = "ABCDEFGHKLMNPQRSTUVWXYZ"
ALPHA_ROW = 0.05 / N_ROWS  # 0.003125 (I1, Bonferroni over 16 rows)
ALPHA_CELL = 0.05 / 64  # 0.00078125 (I3, F02 64-cell family alpha)
CONTRAST_P = 0.025  # I2 one-sided significance threshold

PLANT_C_ROWS = (5, 9)
PLANT_C_SLICE = slice(224, 256)  # 32 largest bag letters
PLANT_X_POSITIONS = [25, 57, 89, 121, 153, 185, 217, 249]
PLANT_X_COUNT = 8  # 8 largest bag letters
PLANT_D_COUNT = 128  # 128 largest over all odd rows

PAYLOAD_NAMES = ("plant_c", "plant_x", "plant_d", "n1", "n2")

DECLARED_COUNTS = dict(
    payloads=len(PAYLOAD_NAMES),
    row_censuses=len(PAYLOAD_NAMES),
    rows_per_census=N_ROWS,
    row_tests=len(PAYLOAD_NAMES) * N_ROWS,
    contrast_tests=len(PAYLOAD_NAMES),
    cell_censuses=len(PAYLOAD_NAMES),
    cells_per_census=N_CELLS,
    cell_tests=len(PAYLOAD_NAMES) * N_CELLS,
    permutations_per_census=PERMUTATIONS,
    total_permutations=len(PAYLOAD_NAMES) * 2 * PERMUTATIONS,
    asserted_pairs=10,
    recorded_pairs=5,
    machinery_controls=4,
    fixture_reproductions=1,
    address_checks=0,
    payload_length=256,
    selector_classes=N_SELECTOR_CLASSES,
    bonferroni_alpha_row=ALPHA_ROW,
    bonferroni_alpha_cell=ALPHA_CELL,
    contrast_threshold=CONTRAST_P,
)

# ---------------------------------------------------------------------------
# Row statistic -- copied VERBATIM from
# experiments/079-odd-row-stream-2026-11-30/scripts/g09_controls.py
# (table/prepare/score verbatim from 072 order_audit.py via 076 D02;
# fast_score/fast_table from 076 D04 via 078 F09). Numpy only.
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
# Generic LOO census (G09 row-LOO / F02 cell-census pattern,
# generalised over the unit code): units are arbitrary per-position
# codes; delta_unit = S_full - S_without_unit under the 072 row
# statistic (groups = original rows). ONE shared conditional
# permutation stream (fresh default_rng(SEED)) yields every unit's
# null, vectorised over units per permutation (G09 pattern). If
# contrast_rows is given (the original row of each unit is itself,
# i.e. the row census), the same stream also yields the I2 contrast
# null for D = odd-row delta sum - even-row delta sum.
# ---------------------------------------------------------------------------


def loo_census(values: np.ndarray, rows: np.ndarray, states: np.ndarray,
               n_letters: int, unit_code: np.ndarray, n_units: int,
               with_contrast: bool) -> tuple[dict, float, dict | None]:
    full_exact = exact_score(values, rows, n_letters)
    full_fast = fast_score(fast_table(values, rows, n_letters, N_ROWS))

    base_obs = (rows * n_letters + values).astype(np.int64)
    full_tab_obs = np.bincount(
        base_obs, minlength=N_ROWS * n_letters
    ).reshape(N_ROWS, n_letters).astype(float)
    unit_tabs_obs = np.bincount(
        base_obs * n_units + unit_code,
        minlength=N_ROWS * n_letters * n_units,
    ).reshape(N_ROWS, n_letters, n_units)

    obs_fast = np.zeros(n_units)
    obs_exact = np.zeros(n_units)
    max_diff = abs(full_exact - full_fast)
    for u in range(n_units):
        obs_fast[u] = full_fast - fast_score(
            full_tab_obs - unit_tabs_obs[:, :, u]
        )
        keep = unit_code != u
        obs_exact[u] = full_exact - exact_score(
            values[keep], rows[keep], n_letters
        )
        max_diff = max(max_diff, abs(obs_exact[u] - obs_fast[u]))

    # I2 contrast observed values (row census only): unit u IS row u.
    contrast = None
    if with_contrast:
        odd_mask = np.array([u % 2 == 1 for u in range(n_units)])
        d_exact = float(obs_exact[odd_mask].sum() - obs_exact[~odd_mask].sum())
        d_fast = float(obs_fast[odd_mask].sum() - obs_fast[~odd_mask].sum())
        contrast = dict(
            observed_D_exact=d_exact,
            observed_D_fast=d_fast,
            odd_row_delta_sum_exact=float(obs_exact[odd_mask].sum()),
            even_row_delta_sum_exact=float(obs_exact[~odd_mask].sum()),
            odd_row_delta_sum_fast=float(obs_fast[odd_mask].sum()),
            even_row_delta_sum_fast=float(obs_fast[~odd_mask].sum()),
        )

    class_positions = [
        np.flatnonzero(states == k) for k in range(N_SELECTOR_CLASSES)
    ]
    class_positions = [p for p in class_positions if len(p)]
    rng = np.random.default_rng(SEED)  # one shared stream per census
    exceed = np.zeros(n_units, dtype=int)
    sums = np.zeros(n_units)
    squares = np.zeros(n_units)
    d_exceed = 0
    d_sum = 0.0
    d_sq = 0.0
    for _ in range(PERMUTATIONS):
        shuffled = values.copy()
        for positions in class_positions:
            shuffled[positions] = rng.permutation(values[positions])
        base = (rows * n_letters + shuffled).astype(np.int64)
        full_tab = np.bincount(
            base, minlength=N_ROWS * n_letters
        ).reshape(N_ROWS, n_letters).astype(float)
        unit_tabs = np.bincount(
            base * n_units + unit_code,
            minlength=N_ROWS * n_letters * n_units,
        ).reshape(N_ROWS, n_letters, n_units)
        s_full = fast_score(full_tab)
        loo = full_tab[:, :, None] - unit_tabs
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
        if with_contrast:
            d_perm = float(deltas[odd_mask].sum() - deltas[~odd_mask].sum())
            d_exceed += d_perm >= contrast["observed_D_fast"] - 1e-10
            d_sum += d_perm
            d_sq += d_perm * d_perm

    units = []
    for u in range(n_units):
        p_value = (int(exceed[u]) + 1) / (PERMUTATIONS + 1)
        mean = float(sums[u] / PERMUTATIONS)
        var = max(0.0, float(squares[u] / PERMUTATIONS - mean * mean))
        units.append(
            dict(
                unit=u,
                positions=int((unit_code == u).sum()),
                observed_delta_exact=float(obs_exact[u]),
                observed_delta_fast=float(obs_fast[u]),
                exceedances=int(exceed[u]),
                permutations=PERMUTATIONS,
                p_value=p_value,
                p_mc_standard_error=float(
                    np.sqrt(p_value * (1 - p_value) / (PERMUTATIONS + 1))
                ),
                null_delta_mean=mean,
                null_delta_sd=float(np.sqrt(var)),
            )
        )
    if with_contrast:
        d_mean = d_sum / PERMUTATIONS
        d_var = max(0.0, d_sq / PERMUTATIONS - d_mean * d_mean)
        p_contrast = (int(d_exceed) + 1) / (PERMUTATIONS + 1)
        contrast.update(
            dict(
                statistic=(
                    "D = sum of odd-row LOO deltas - sum of even-row "
                    "LOO deltas, over the same permutation stream as "
                    "the I1 row census"
                ),
                exceedances=int(d_exceed),
                permutations=PERMUTATIONS,
                p_value=p_contrast,
                null_D_mean=float(d_mean),
                null_D_sd=float(np.sqrt(d_var)),
                threshold=CONTRAST_P,
                significant=bool(p_contrast < CONTRAST_P),
                seed=SEED,
            )
        )
    result = dict(
        size=int(len(values)),
        full_statistic_exact=full_exact,
        full_statistic_fast=full_fast,
        units=units,
        permutations_per_census=PERMUTATIONS,
        seed=SEED,
        null_model=(
            "conditional (072): shuffle letters only within their "
            "aligned B/C/D/E selector class over the full payload; "
            "one shared stream yields all units (G09/F02 pattern)"
        ),
    )
    return result, float(max_diff), contrast


def row_census(values, rows, states, n_letters):
    """I1 + I2 on one payload (shared stream)."""
    census, max_diff, contrast = loo_census(
        values, rows, states, n_letters,
        unit_code=rows.astype(np.int64), n_units=N_ROWS,
        with_contrast=True,
    )
    row_records = []
    carrying = []
    for rec in census["units"]:
        u = rec["unit"]
        record = dict(
            row=u,
            parity="odd" if u % 2 else "even",
            positions=rec["positions"],
            leave_one_out_delta=rec["observed_delta_exact"],
            leave_one_out_delta_fast=rec["observed_delta_fast"],
            exceedances=rec["exceedances"],
            permutations=rec["permutations"],
            p_value=rec["p_value"],
            p_mc_standard_error=rec["p_mc_standard_error"],
            null_delta_mean=rec["null_delta_mean"],
            null_delta_sd=rec["null_delta_sd"],
            bonferroni_alpha=ALPHA_ROW,
            signal_carrying=bool(rec["p_value"] < ALPHA_ROW),
        )
        row_records.append(record)
        if record["signal_carrying"]:
            carrying.append(u)
    out = dict(
        full_statistic_exact=census["full_statistic_exact"],
        full_statistic_fast=census["full_statistic_fast"],
        rows=row_records,
        signal_carrying_rows=carrying,
        n_signal_carrying=len(carrying),
        permutations_per_census=PERMUTATIONS,
        seed=SEED,
        null_model=census["null_model"],
    )
    return out, max_diff, contrast


def cell_census(values, rows, cols_idx, states, n_letters):
    """I3 on one payload (full256 object, F02 pattern)."""
    unit_code = (cols_idx * N_PARITIES + (rows % 2)).astype(np.int64)
    census, max_diff, _ = loo_census(
        values, rows, states, n_letters,
        unit_code=unit_code, n_units=N_CELLS, with_contrast=False,
    )
    cell_records = []
    carrying = []
    for rec in census["units"]:
        u = rec["unit"]
        column = int(u // N_PARITIES)
        parity = "odd" if u % N_PARITIES else "even"
        record = dict(
            column=column,
            row_parity=parity,
            parity_index=int(u % N_PARITIES),
            positions=rec["positions"],
            leave_one_out_delta=rec["observed_delta_exact"],
            leave_one_out_delta_fast=rec["observed_delta_fast"],
            exceedances=rec["exceedances"],
            permutations=rec["permutations"],
            p_value=rec["p_value"],
            p_mc_standard_error=rec["p_mc_standard_error"],
            null_delta_mean=rec["null_delta_mean"],
            null_delta_sd=rec["null_delta_sd"],
            bonferroni_alpha=ALPHA_CELL,
            signal_carrying=bool(rec["p_value"] < ALPHA_CELL),
        )
        cell_records.append(record)
        if record["signal_carrying"]:
            carrying.append([column, parity])
    out = dict(
        object="full256",
        full_statistic_exact=census["full_statistic_exact"],
        full_statistic_fast=census["full_statistic_fast"],
        cells=cell_records,
        signal_carrying_cells=carrying,
        n_signal_carrying=len(carrying),
        permutations_per_census=PERMUTATIONS,
        seed=SEED,
        null_model=census["null_model"],
    )
    return out, max_diff


# ---------------------------------------------------------------------------
# Plant construction (parameters pre-registered in agents/H09.md).
# ---------------------------------------------------------------------------


def build_plant(base_vals: np.ndarray, sorted_vals: list[int],
                positions: list[int], slice_vals: list[int],
                n_total: int) -> tuple[np.ndarray, list[int]]:
    """Positions (increasing order) receive slice_vals ascending;
    every other position receives the remaining letters in
    base-shuffle order after stable removal of the slice (G09)."""
    needed = Counter(slice_vals)
    remaining: list[int] = []
    for v in (int(x) for x in base_vals):
        if needed[v] > 0:
            needed[v] -= 1
        else:
            remaining.append(v)
    if len(remaining) != n_total - len(positions):
        raise SystemExit("H09 FAIL: remaining letter count mismatch")
    planted = np.empty(n_total, dtype=int)
    planted[np.array(positions, dtype=int)] = np.array(
        slice_vals, dtype=int
    )
    rest = [i for i in range(n_total) if i not in set(positions)]
    planted[np.array(rest, dtype=int)] = np.array(remaining, dtype=int)
    return planted, remaining


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    payload = report_doc["payload"]
    selector = report_doc["selector"]
    if len(payload) != 256 or len(selector) != 256:
        raise SystemExit("H09 FAIL: order_report payload/selector not 256")

    alphabet = "".join(sorted(set(payload)))
    if alphabet != EXPECTED_ALPHABET:
        raise SystemExit("H09 FAIL: alphabet != ABCDEFGHKLMNPQRSTUVWXYZ")
    n_letters = len(alphabet)
    vals_all = np.array([alphabet.index(c) for c in payload])
    states_all = np.array([SELECTOR_SYMBOLS.index(c) for c in selector])
    indices = np.arange(256)
    rows_all = indices // 16
    cols_all = indices % 16

    # ---- Fixture: reproduction of the real full256 statistic ----
    real_statistic = exact_score(vals_all, rows_all, n_letters)
    fixture_abs_diff = abs(real_statistic - FIXTURE_EXPECTED)
    fixture_pass = bool(fixture_abs_diff <= FIXTURE_TOL)

    # ---- C0: statistic fixture ------------------------------------
    fixture_values = np.array([0, 0, 1, 1])
    fixture_groups = np.array([0, 0, 1, 1])
    fixture_score = score(
        fixture_values, fixture_groups, 2,
        prepare(fixture_values, fixture_groups, 2),
    )
    c0_pass = bool(fixture_score == 4.0)

    # ---- Base: real bag shuffled once (seed 20261210) -------------
    base_rng = np.random.default_rng(SEED)
    base_vals = vals_all[base_rng.permutation(256)]
    base_text = values_to_text(base_vals, alphabet)
    base_preserves_bag = bool(Counter(base_text) == Counter(payload))
    sorted_vals = sorted(int(v) for v in vals_all)

    # ---- PLANT-C: rows 5 and 9 <- sorted(bag)[224:256] ascending --
    plant_c_positions = [
        int(i) for i in indices if (i // 16) in PLANT_C_ROWS
    ]
    plant_c_slice = sorted_vals[PLANT_C_SLICE]
    plant_c_vals, plant_c_remaining = build_plant(
        base_vals, sorted_vals, plant_c_positions, plant_c_slice, 256
    )
    plant_c_text = values_to_text(plant_c_vals, alphabet)

    # ---- PLANT-X: col 9 x odd rows <- 8 largest ascending ---------
    plant_x_slice = sorted_vals[-PLANT_X_COUNT:]
    plant_x_vals, plant_x_remaining = build_plant(
        base_vals, sorted_vals, PLANT_X_POSITIONS, plant_x_slice, 256
    )
    plant_x_text = values_to_text(plant_x_vals, alphabet)

    # ---- PLANT-D: odd rows <- 128 largest ascending (079 form) ----
    plant_d_positions = [
        int(i) for i in indices if (i // 16) % 2 == 1
    ]
    plant_d_slice = sorted_vals[-PLANT_D_COUNT:]
    plant_d_vals, plant_d_remaining = build_plant(
        base_vals, sorted_vals, plant_d_positions, plant_d_slice, 256
    )
    plant_d_text = values_to_text(plant_d_vals, alphabet)

    # ---- N1: PLANT-C shuffled within selector class ---------------
    n1_vals = plant_c_vals.copy()
    n1_rng = np.random.default_rng(SEED)
    for k in range(N_SELECTOR_CLASSES):
        positions = np.flatnonzero(states_all == k)
        n1_vals[positions] = n1_rng.permutation(plant_c_vals[positions])
    n1_text = values_to_text(n1_vals, alphabet)
    n1_preserves_bag = bool(Counter(n1_text) == Counter(payload))
    n1_preserves_class_bags = bool(all(
        Counter(int(v) for v in n1_vals[states_all == k])
        == Counter(int(v) for v in plant_c_vals[states_all == k])
        for k in range(N_SELECTOR_CLASSES)
    ))

    # ---- N2: unplanted random payload (seed 20261211) -------------
    n2_rng = np.random.default_rng(N2_SEED)
    n2_vals = vals_all[n2_rng.permutation(256)]
    n2_text = values_to_text(n2_vals, alphabet)
    n2_preserves_bag = bool(Counter(n2_text) == Counter(payload))

    # ---- C2: construction integrity for all plants -----------------
    def plant_integrity(vals, positions, slice_vals, remaining):
        rest = [i for i in range(256) if i not in set(positions)]
        return dict(
            preserves_bag=bool(
                Counter(values_to_text(vals, alphabet)) == Counter(payload)
            ),
            plant_positions_carry_declared_slice=bool(
                [int(v) for v in vals[np.array(positions, dtype=int)]]
                == list(slice_vals)
            ),
            slice_is_ascending=bool(
                list(slice_vals) == sorted(slice_vals)
            ),
            nonplant_multiset_is_shuffle_minus_slice=bool(
                Counter(int(v) for v in vals[np.array(rest, dtype=int)])
                == Counter(remaining)
            ),
        )

    c2_plants = dict(
        plant_c=plant_integrity(
            plant_c_vals, plant_c_positions, plant_c_slice,
            plant_c_remaining,
        ),
        plant_x=plant_integrity(
            plant_x_vals, PLANT_X_POSITIONS, plant_x_slice,
            plant_x_remaining,
        ),
        plant_d=plant_integrity(
            plant_d_vals, plant_d_positions, plant_d_slice,
            plant_d_remaining,
        ),
    )
    c2_pass = bool(
        base_preserves_bag
        and all(
            all(part.values()) for part in c2_plants.values()
        )
        and n1_preserves_bag
        and n1_preserves_class_bags
        and n2_preserves_bag
    )

    # ---- Instruments on all five payloads ---------------------------
    payloads = dict(
        plant_c=plant_c_vals,
        plant_x=plant_x_vals,
        plant_d=plant_d_vals,
        n1=n1_vals,
        n2=n2_vals,
    )
    analyses = {}
    max_diff_all = 0.0
    executed = dict(row_censuses=0, contrast_tests=0, cell_censuses=0)
    for name in PAYLOAD_NAMES:
        vals = payloads[name]
        rows_out, diff_rows, contrast = row_census(
            vals, rows_all, states_all, n_letters
        )
        cells_out, diff_cells = cell_census(
            vals, rows_all, cols_all, states_all, n_letters
        )
        max_diff_all = max(max_diff_all, diff_rows, diff_cells)
        executed["row_censuses"] += 1
        executed["contrast_tests"] += 1
        executed["cell_censuses"] += 1
        analyses[name] = dict(
            row_loo=rows_out,
            contrast=contrast,
            cell_census=cells_out,
        )
    c1_pass = bool(max_diff_all < FAST_TOL)

    # ---- Binding pass matrix (agents/H09.md) ------------------------
    def i1_rows(name):
        return analyses[name]["row_loo"]["signal_carrying_rows"]

    def i2(name):
        return analyses[name]["contrast"]

    def i3_cells(name):
        return analyses[name]["cell_census"]["signal_carrying_cells"]

    pair_plant_c_i1 = bool(i1_rows("plant_c") == [5, 9])
    pair_plant_c_i2 = bool(i2("plant_c")["p_value"] < CONTRAST_P)
    pair_plant_x_i2 = bool(i2("plant_x")["p_value"] < CONTRAST_P)
    pair_plant_x_i3 = bool(i3_cells("plant_x") == [[9, "odd"]])
    neg = {}
    for name in ("n1", "n2"):
        neg[name] = dict(
            I1_zero_carrying_rows=bool(i1_rows(name) == []),
            I2_p_not_significant=bool(
                i2(name)["p_value"] >= CONTRAST_P
            ),
            I3_zero_carrying_cells=bool(i3_cells(name) == []),
        )
    asserted = dict(
        plant_c_I1_rows_exact_5_9=pair_plant_c_i1,
        plant_c_I2_contrast_significant=pair_plant_c_i2,
        plant_x_I2_contrast_significant=pair_plant_x_i2,
        plant_x_I3_cell_exact_9_odd=pair_plant_x_i3,
        n1_I1_zero_rows=neg["n1"]["I1_zero_carrying_rows"],
        n1_I2_not_significant=neg["n1"]["I2_p_not_significant"],
        n1_I3_zero_cells=neg["n1"]["I3_zero_carrying_cells"],
        n2_I1_zero_rows=neg["n2"]["I1_zero_carrying_rows"],
        n2_I2_not_significant=neg["n2"]["I2_p_not_significant"],
        n2_I3_zero_cells=neg["n2"]["I3_zero_carrying_cells"],
    )
    asserted_pass = bool(all(asserted.values()))

    def pair_detail(name):
        return dict(
            I1=dict(
                signal_carrying_rows=i1_rows(name),
                row_deltas=[
                    r["leave_one_out_delta"]
                    for r in analyses[name]["row_loo"]["rows"]
                ],
                row_p_values=[
                    r["p_value"]
                    for r in analyses[name]["row_loo"]["rows"]
                ],
                alpha=ALPHA_ROW,
            ),
            I2=dict(
                D_exact=i2(name)["observed_D_exact"],
                D_fast=i2(name)["observed_D_fast"],
                odd_row_delta_sum=i2(name)["odd_row_delta_sum_exact"],
                even_row_delta_sum=i2(name)["even_row_delta_sum_exact"],
                p_value=i2(name)["p_value"],
                exceedances=i2(name)["exceedances"],
                threshold=CONTRAST_P,
                significant=i2(name)["significant"],
            ),
            I3=dict(
                signal_carrying_cells=i3_cells(name),
                cell_deltas=[
                    c["leave_one_out_delta"]
                    for c in analyses[name]["cell_census"]["cells"]
                ],
                cell_p_values=[
                    c["p_value"]
                    for c in analyses[name]["cell_census"]["cells"]
                ],
                alpha=ALPHA_CELL,
            ),
        )

    pass_matrix = dict(
        asserted_pairs=dict(
            plant_c_x_I1=dict(
                passed=pair_plant_c_i1,
                expected="signal-carrying rows == {5, 9} exactly",
                **pair_detail("plant_c")["I1"],
            ),
            plant_c_x_I2=dict(
                passed=pair_plant_c_i2,
                expected="D significantly positive, p < 0.025",
                **pair_detail("plant_c")["I2"],
            ),
            plant_x_x_I2=dict(
                passed=pair_plant_x_i2,
                expected="D significantly positive, p < 0.025",
                **pair_detail("plant_x")["I2"],
            ),
            plant_x_x_I3=dict(
                passed=pair_plant_x_i3,
                expected="signal-carrying cells == {(9, odd)} exactly",
                **pair_detail("plant_x")["I3"],
            ),
            n1_x_I1=dict(
                passed=neg["n1"]["I1_zero_carrying_rows"],
                expected="zero signal-carrying rows",
                **pair_detail("n1")["I1"],
            ),
            n1_x_I2=dict(
                passed=neg["n1"]["I2_p_not_significant"],
                expected="p >= 0.025",
                **pair_detail("n1")["I2"],
            ),
            n1_x_I3=dict(
                passed=neg["n1"]["I3_zero_carrying_cells"],
                expected="zero signal-carrying cells",
                **pair_detail("n1")["I3"],
            ),
            n2_x_I1=dict(
                passed=neg["n2"]["I1_zero_carrying_rows"],
                expected="zero signal-carrying rows",
                **pair_detail("n2")["I1"],
            ),
            n2_x_I2=dict(
                passed=neg["n2"]["I2_p_not_significant"],
                expected="p >= 0.025",
                **pair_detail("n2")["I2"],
            ),
            n2_x_I3=dict(
                passed=neg["n2"]["I3_zero_carrying_cells"],
                expected="zero signal-carrying cells",
                **pair_detail("n2")["I3"],
            ),
        ),
        recorded_only_pairs=dict(
            plant_c_x_I3=dict(
                note=(
                    "cells are not I3's claim for a row-shaped "
                    "plant; recorded, not asserted"
                ),
                **pair_detail("plant_c")["I3"],
            ),
            plant_x_x_I1=dict(
                note=(
                    "EXPECTED diffuse: row-LOO does not claim cell "
                    "localisation; recorded, not asserted"
                ),
                **pair_detail("plant_x")["I1"],
            ),
            plant_d_x_I1=dict(
                note=(
                    "known 079 limit: distributed plant makes every "
                    "row load-bearing; recorded, not asserted"
                ),
                **pair_detail("plant_d")["I1"],
            ),
            plant_d_x_I2=dict(
                note="recorded for completeness (079 original plant)",
                **pair_detail("plant_d")["I2"],
            ),
            plant_d_x_I3=dict(
                note=(
                    "a row-parity-wide plant is not a cell-shaped "
                    "claim; recorded, not asserted"
                ),
                **pair_detail("plant_d")["I3"],
            ),
        ),
    )

    controls = {
        "fixture_reproduction_real_full256": {
            "pass": fixture_pass,
            "recorded_statistic": FIXTURE_EXPECTED,
            "reproduced_statistic": real_statistic,
            "abs_diff": fixture_abs_diff,
            "tolerance": FIXTURE_TOL,
        },
        "asserted_pairs": asserted,
        "asserted_pairs_pass": asserted_pass,
        "pass_matrix": pass_matrix,
        "C0_statistic_fixture": {
            "pass": c0_pass,
            "fixture": "values [0,0,1,1], groups [0,0,1,1], classes 2",
            "expected": 4.0,
            "observed": fixture_score,
        },
        "C1_fast_exact_equivalence": {
            "pass": c1_pass,
            "max_abs_diff_exact_vs_fast": float(max_diff_all),
            "tolerance": FAST_TOL,
            "scope": (
                "every observed full and LOO delta in all I1 and "
                "I3 censuses over all five payloads"
            ),
        },
        "C2_construction_integrity": {
            "pass": c2_pass,
            "base_shuffle_preserves_bag": base_preserves_bag,
            "plants": c2_plants,
            "n1_shuffle_preserves_bag": n1_preserves_bag,
            "n1_shuffle_preserves_class_bags": n1_preserves_class_bags,
            "n2_shuffle_preserves_bag": n2_preserves_bag,
        },
    }
    all_pass = bool(
        fixture_pass and asserted_pass and c0_pass and c1_pass and c2_pass
    )
    controls["all_pass"] = all_pass

    summary = (
        f"H09 meta-controls: fixture={fixture_pass} "
        f"asserted_pairs={sum(asserted.values())}/{len(asserted)} "
        f"C0={c0_pass} C1={c1_pass} C2={c2_pass} "
        f"plantC_rows={i1_rows('plant_c')} "
        f"plantX_cells={i3_cells('plant_x')} "
        f"all_pass={all_pass} hits=0"
    )

    report = {
        "agent": "H09",
        "experiment": "080-controls-repair-2026-12-02",
        "script": (
            "experiments/080-controls-repair-2026-12-02/scripts/"
            "h09_meta_controls.py"
        ),
        "summary": summary,
        "seed": SEED,
        "n2_seed": N2_SEED,
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": dict(
            payloads=len(PAYLOAD_NAMES),
            row_censuses=executed["row_censuses"],
            rows_per_census=N_ROWS,
            row_tests=executed["row_censuses"] * N_ROWS,
            contrast_tests=executed["contrast_tests"],
            cell_censuses=executed["cell_censuses"],
            cells_per_census=N_CELLS,
            cell_tests=executed["cell_censuses"] * N_CELLS,
            permutations_per_census=PERMUTATIONS,
            total_permutations=(
                (executed["row_censuses"] + executed["cell_censuses"])
                * PERMUTATIONS
            ),
            asserted_pairs=len(asserted),
            recorded_pairs=5,
            machinery_controls=4,
            fixture_reproductions=1,
            address_checks=0,
        ),
        "planted_parameters": dict(
            base=(
                "real full256 letter bag shuffled once by "
                "numpy.random.default_rng(20261210).permutation; "
                "real selector preserved; all plants built from "
                "this same base shuffle (stable-removal fill, "
                "G09 pattern)"
            ),
            plant_c=dict(
                rows=list(PLANT_C_ROWS),
                positions=plant_c_positions,
                slice="sorted(bag)[224:256] ascending (32 largest)",
                letters_sha256=sha256_hex(
                    "".join(
                        alphabet[v] for v in plant_c_slice
                    ).encode("ascii")
                ),
                letter_counts=dict(sorted(Counter(
                    "".join(alphabet[v] for v in plant_c_slice)
                ).items())),
            ),
            plant_x=dict(
                positions=PLANT_X_POSITIONS,
                slice="8 largest bag letters ascending",
                letters_sha256=sha256_hex(
                    "".join(
                        alphabet[v] for v in plant_x_slice
                    ).encode("ascii")
                ),
                letter_counts=dict(sorted(Counter(
                    "".join(alphabet[v] for v in plant_x_slice)
                ).items())),
            ),
            plant_d=dict(
                positions=plant_d_positions,
                slice="sorted(bag)[128:256] ascending (128 largest)",
                letters_sha256=sha256_hex(
                    "".join(
                        alphabet[v] for v in plant_d_slice
                    ).encode("ascii")
                ),
                letter_counts=dict(sorted(Counter(
                    "".join(alphabet[v] for v in plant_d_slice)
                ).items())),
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
            base_payload_sha256=sha256_hex(base_text.encode("ascii")),
            plant_c_payload_sha256=sha256_hex(
                plant_c_text.encode("ascii")
            ),
            plant_x_payload_sha256=sha256_hex(
                plant_x_text.encode("ascii")
            ),
            plant_d_payload_sha256=sha256_hex(
                plant_d_text.encode("ascii")
            ),
            n1_payload=(
                "PLANT-C with letters shuffled within selector "
                "class (fresh default_rng(20261210), B/C/D/E order)"
            ),
            n1_payload_sha256=sha256_hex(n1_text.encode("ascii")),
            n2_payload=(
                "real letter bag shuffled by numpy.random."
                "default_rng(20261211).permutation; real selector "
                "kept aligned"
            ),
            n2_payload_sha256=sha256_hex(n2_text.encode("ascii")),
        ),
        "statistic_source": (
            "table/prepare/score copied verbatim from experiments/"
            "079-odd-row-stream-2026-11-30/scripts/g09_controls.py "
            "(verbatim from 072 order_audit.py via 076 D02); "
            "fast_score/fast_table from 076 D04 via 078 F09 / 079 "
            "G09; G09/G06/F02/H05 scripts NOT imported -- all three "
            "instruments are re-implemented in-script from their "
            "patterns"
        ),
        "instruments": dict(
            I1_row_loo=(
                "G09/G06 pattern: LOO deltas of the 072 row "
                "statistic on the full payload, conditional null, "
                "10000 permutations, one shared stream per census; "
                f"signal-carrying iff p < {ALPHA_ROW}"
            ),
            I2_contrast=(
                "H05-style: D = odd-row delta sum - even-row delta "
                "sum over the SAME permutation stream as I1; "
                "one-sided p; significant iff p < 0.025"
            ),
            I3_cell_census=(
                "F02 pattern: 32 cells (column x row parity) on "
                "the full256 object, LOO deltas, conditional null, "
                "10000 permutations; signal-carrying iff "
                f"p < {ALPHA_CELL} (F02 64-cell family alpha)"
            ),
        ),
        "controls": controls,
        "analyses": analyses,
        "hits": [],
        "all_pass": all_pass,
        "limitations": (
            "Meta-control only: validates that the batch's three "
            "instruments pass on the plant shapes they claim to "
            "measure (concentrated rows for I1, odd-row dominance "
            "for I2, a single column x parity cell for I3) and stay "
            "clean on within-class shuffled and unplanted random "
            "payloads. Recorded-only pairs document the known "
            "limits (row-LOO on a cell plant is expected diffuse; "
            "row-LOO on a distributed plant localises nowhere "
            "exactly). It says nothing about the real payload; "
            "those verdicts belong to H02-H08."
        ),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
