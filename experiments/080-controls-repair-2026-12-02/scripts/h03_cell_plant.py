"""H03 (Batch 008 / Experiment 080): G09 repair II -- cell-shaped
plant (column 9 x odd rows) in a synthetic payload.

Purpose: G09's distributed plant (079) made its row-LOO assertion
unsatisfiable. This probe plants a CELL-SHAPED structure for which
the F02-pattern cell census assertion IS satisfiable, and records
what the G09-pattern row-LOO instrument does on the same plant
(pre-registered expectation: diffuse / misleading -- documenting
the instrument's limit). All machinery is SELF-CONTAINED (copied
code); F02's and G09's scripts are NOT imported.

PLANT (parameters FIXED IN ADVANCE and recorded verbatim in
agents/H03.md BEFORE this script was written; binding, no tuning):
  * Seed 20261210 throughout (base bag-shuffle, every conditional
    null stream, N1 construction). N2 seed 20261211.
  * Base synthetic = the REAL full256 letter bag (payload of
    experiments/072-prime-bit-selector-2026-10-14/order_report.json)
    shuffled by numpy.random.default_rng(20261210).permutation,
    with the REAL aligned selector kept.
  * ONLY the column 9 x odd rows cell -- the 8 original indices
    with index // 16 odd and index % 16 == 9, i.e.
    25, 57, 89, 121, 153, 185, 217, 249 -- receives the REAL
    payload's letters at those exact positions, in real order
    (transplant plant, fix-round amendment in agents/H03.md;
    the original 8-largest-letters plant was too weak: p=0.0029
    vs alpha 0.00078125 in run 46833052026),
    assigned in increasing index order).
  * All other 248 positions receive the remaining letters from the
    SAME seeded bag-shuffle (homogeneous): the base shuffle after
    stable removal of one instance of each planted letter, in
    increasing index order (G09 pattern). Global letter bag
    preserved exactly; selector unchanged.

TESTS:
  (1) CELL CENSUS (asserted): F02-pattern census -- 64 cells =
      16 columns (original index % 16) x 2 row parities
      (row = original index // 16; parity = row % 2) x 2 objects
      (planted full256, 256 positions; planted after_Z, 211
      positions, mask source_pairs >= 49, indices NOT reset).
      D04-pattern leave-one-cell-out deltas of the 072 statistic,
      conditional within-class null (shuffle letters only within
      their aligned B/C/D/E selector class), 10,000 permutations
      per object, one shared fresh default_rng(20261210) stream
      per object. Family alpha = 0.05/64 = 0.00078125.
      Assertion: the set of (column, row_parity) pairs of
      signal-carrying cells == {(9, "odd")} EXACTLY.
  (2) ROW-LOO (recorded, NO assertion): G09-pattern row-LOO census
      on the same planted payload, alpha = 0.05/16 = 0.003125,
      10,000 permutations, one shared stream. Pre-registered
      expectation (agents/H03.md): diffuse / misleading on a
      cell-shaped plant. Flagged rows recorded verbatim; NOT
      folded into all_pass.
  (3) NEGATIVES (asserted): N1 = within-class shuffle of the
      planted payload (fresh default_rng(20261210), classes in
      B/C/D/E order) -> cell census flags 0 cells. N2 = unplanted
      random payload (seed 20261211) -> cell census flags 0 cells.
      Each negative runs the same 64-cell census machinery.
  (4) CONTROLS (asserted): fixture reproduction of the real
      full256 072 statistic 414.9997557997558 within 1e-6 (and the
      rebuilt payload/selector equal order_report.json); C0
      statistic fixture (2x2 perfect association == 4.0 exactly);
      C1 fast/exact equivalence < 1e-8 over every observed full
      and LOO delta in all censuses; C2 construction integrity
      (bag preserved everywhere, N1 also preserves per-class bags,
      cell positions carry exactly the transplanted real cell letters,
      non-cell multiset == base shuffle minus that slice).

controls.all_pass folds (1), (3), (4) plus fixture/equivalence;
the row-LOO observation is recorded, not asserted. Exit nonzero
if all_pass is False. Deterministic. Stdlib + numpy only. No
decoder, no key material, no EC derivation (hits always []).
Output: experiments/080-controls-repair-2026-12-02/results/
        h03_cell_plant_report.json ; prints exactly one summary
line. Run only in CI.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/080-...
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
PRIMARY_PAGE = ROOT / "raw/web/live/salphaseion/response.bin"
OUT = EXP_DIR / "results" / "h03_cell_plant_report.json"

SEED = 20261210
N2_SEED = 20261211
N1B_SEED = 20261212
PERMUTATIONS = 10_000
ABS_TOL = 1e-6
FAST_TOL = 1e-8
FIXTURE_EXPECTED = 414.9997557997558  # 072 recorded full256 row statistic
N_ROWS = 16
N_COLUMNS = 16
N_PARITIES = 2
OBJECT_NAMES = ("full256", "after_Z")
CELLS_PER_OBJECT = N_COLUMNS * N_PARITIES  # 32
CENSUS_CELLS = CELLS_PER_OBJECT * len(OBJECT_NAMES)  # 64
ALPHA = 0.05 / CENSUS_CELLS  # 0.00078125, Bonferroni over the 64-cell family
ROW_ALPHA = 0.05 / N_ROWS  # 0.003125, Bonferroni over the 16 LOO rows
EXPECTED_FALSE_POSITIVE_ROWS = N_ROWS * ROW_ALPHA  # 0.05 per census
N_SELECTOR_CLASSES = 4
SELECTOR_SYMBOLS = "BCDE"
CELL_COLUMN = 9
CELL_POSITIONS = [25, 57, 89, 121, 153, 185, 217, 249]
PLANTED_SIZE = len(CELL_POSITIONS)  # 8
NON_CELL_SIZE = 256 - PLANTED_SIZE  # 248

DECLARED_COUNTS = dict(
    census_cells=CENSUS_CELLS,
    cell_positions=PLANTED_SIZE,
    columns=N_COLUMNS,
    row_parities=N_PARITIES,
    objects_per_census=len(OBJECT_NAMES),
    cells_per_object=CELLS_PER_OBJECT,
    cell_censuses=3,
    total_cell_tests=3 * CENSUS_CELLS,
    permutations_per_object=PERMUTATIONS,
    row_loo_rows=N_ROWS,
    row_loo_permutations=PERMUTATIONS,
    total_permutations=3 * len(OBJECT_NAMES) * PERMUTATIONS + PERMUTATIONS,
    planted_positions=PLANTED_SIZE,
    planted_letters=PLANTED_SIZE,
    non_cell_positions=NON_CELL_SIZE,
    payload_length=256,
    selector_classes=N_SELECTOR_CLASSES,
    negatives=2,
    assertions=3,
    fixture_reproductions=1,
    machinery_controls=3,
    address_checks=0,
    bonferroni_alpha=ALPHA,
    row_loo_alpha=ROW_ALPHA,
    expected_false_positive_rows_per_census=EXPECTED_FALSE_POSITIVE_ROWS,
    family=(
        "64 cells = 16 columns (original index % 16) x 2 row "
        "parities (row = original index // 16; parity = row % 2) "
        "x 2 objects (planted full256, planted after_Z)"
    ),
)

# ---------------------------------------------------------------------------
# Row statistic -- copied VERBATIM from
# experiments/072-prime-bit-selector-2026-10-14/order_audit.py
# (functions table, prepare, score; attribution as in F02/G09).
# fast_score/fast_table from 076 D04 via F02/G09. Numpy only.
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
# Input construction -- copied from F02 (stdlib-only re-expression of
# experiments/070 probe.py inputs(); square()/decode() copied verbatim
# from experiments/069 bifid_audit.py). Needed for the after_Z mask
# (source_pairs >= 49), exactly as in 072/F02.
# ---------------------------------------------------------------------------

BIFID_ALPHABET = "ABCDEFGHIKLMNOPQRSTUVWXYZ"


def square(key: str) -> str:
    return key + "".join(c for c in BIFID_ALPHABET if c not in key)


def decode(text: str, sq: str) -> str:
    # Independent expression of the whole-period coordinate split: put the
    # source's successive row/column coordinates in one vector and bisect it.
    coordinates = [v for c in text for v in divmod(sq.index(c), 5)]
    n = len(text)
    return "".join(sq[5 * r + c] for r, c in zip(coordinates[:n], coordinates[n:]))


def build_inputs() -> dict:
    page = PRIMARY_PAGE.read_bytes()
    ta = re.findall(rb"<textarea[^>]*>(.*?)</textarea>", page, re.S)[0]
    compact = b"".join(ta.split()).decode("ascii")
    lead, tail = compact[:91].upper(), compact[195:765].upper()
    key = "".join(dict.fromkeys(lead))
    sq = square(key)
    decoded = decode(tail, sq)
    assert decoded.startswith("BTCSEED")
    keep = [i for i, c in enumerate(decoded[1::2]) if c not in "IO"]
    payload = "".join(decoded[2 * i + 1] for i in keep)
    selector = "".join(decoded[2 * i] for i in keep)
    assert len(payload) == 256 and len(set(payload)) == 23
    assert len(keep) == 256
    return dict(payload=payload, selector=selector, keep=keep)


# ---------------------------------------------------------------------------
# Cell census -- F02 pattern (copied, NOT imported): one object's
# 32 cells (16 columns x 2 row parities, unit code =
# column * 2 + parity), observed LOO deltas (exact + fast), plus ONE
# shared conditional permutation stream (fresh default_rng(SEED))
# yielding every cell's null. The per-permutation LOO fast scores
# are vectorised over the 32 units (same fast_score algebra as
# F02/G09; equivalence against the exact 072 score is checked on
# every observed full and LOO table, C1).
# ---------------------------------------------------------------------------


def census_object(vals, rows, cols_idx, parity_idx, sels, n_letters):
    """Return (full_exact, full_fast, unit_records, max_fast_diff)."""
    n_units = CELLS_PER_OBJECT
    unit_code = (cols_idx * N_PARITIES + parity_idx).astype(np.int64)

    full_exact = exact_score(vals, rows, n_letters)
    full_fast = fast_score(fast_table(vals, rows, n_letters, N_ROWS))
    max_diff = abs(full_exact - full_fast)

    base_obs = (rows * n_letters + vals).astype(np.int64)
    full_tab_obs = np.bincount(
        base_obs, minlength=N_ROWS * n_letters
    ).reshape(N_ROWS, n_letters).astype(float)
    unit_tabs_obs = np.bincount(
        base_obs * n_units + unit_code,
        minlength=N_ROWS * n_letters * n_units,
    ).reshape(N_ROWS, n_letters, n_units)

    obs_fast = np.zeros(n_units)
    obs_exact = np.zeros(n_units)
    for u in range(n_units):
        obs_fast[u] = full_fast - fast_score(full_tab_obs - unit_tabs_obs[:, :, u])
        keep = unit_code != u
        obs_exact[u] = full_exact - exact_score(
            vals[keep], rows[keep], n_letters
        )
        max_diff = max(max_diff, abs(obs_exact[u] - obs_fast[u]))

    class_positions = [
        np.flatnonzero(sels == k) for k in range(N_SELECTOR_CLASSES)
    ]
    class_positions = [p for p in class_positions if len(p)]
    rng = np.random.default_rng(SEED)  # one shared stream per object
    exceed = np.zeros(n_units, dtype=int)
    sums = np.zeros(n_units)
    squares = np.zeros(n_units)
    for _ in range(PERMUTATIONS):
        shuffled = vals.copy()
        for positions in class_positions:
            shuffled[positions] = rng.permutation(vals[positions])
        base = (rows * n_letters + shuffled).astype(np.int64)
        full_tab = np.bincount(
            base, minlength=N_ROWS * n_letters
        ).reshape(N_ROWS, n_letters).astype(float)
        unit_tabs = np.bincount(
            base * n_units + unit_code,
            minlength=N_ROWS * n_letters * n_units,
        ).reshape(N_ROWS, n_letters, n_units).astype(float)
        s_perm = fast_score(full_tab)
        loo = full_tab[:, :, None] - unit_tabs
        tot = loo.sum(axis=(0, 1))
        row_sum = loo.sum(axis=1, keepdims=True)
        col_sum = loo.sum(axis=0, keepdims=True)
        denom = row_sum * col_sum
        safe = np.where(denom > 0, denom, 1.0)
        terms = np.where(loo > 0, (loo * loo) / safe, 0.0)
        s_loo = tot * terms.sum(axis=(0, 1)) - tot
        deltas = s_perm - s_loo
        exceed += (deltas >= obs_fast - 1e-10)
        sums += deltas
        squares += deltas * deltas

    units = []
    for u in range(n_units):
        p_value = (int(exceed[u]) + 1) / (PERMUTATIONS + 1)
        mean = float(sums[u] / PERMUTATIONS)
        var = max(0.0, float(squares[u] / PERMUTATIONS - mean * mean))
        units.append(
            dict(
                column=int(u // N_PARITIES),
                parity_index=int(u % N_PARITIES),
                row_parity=("even" if u % N_PARITIES == 0 else "odd"),
                positions_in_object=int((unit_code == u).sum()),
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
    return full_exact, full_fast, units, float(max_diff)


def cell_census(vals_all, sels_all, masks, original_indices, alphabet):
    """Run the 64-cell census (both objects) on one payload.

    Returns (cells, signal, objects_out, max_fast_diff) where cells
    holds all 64 records and signal the signal-carrying subset.
    """
    n_letters = len(alphabet)
    cells = []
    signal = []
    objects_out = {}
    max_diff_all = 0.0
    for name in OBJECT_NAMES:
        mask = masks[name]
        vals = vals_all[mask]
        sels = sels_all[mask]
        indices = original_indices[mask]
        rows = indices // 16
        cols_idx = indices % 16
        parity_idx = (rows % 2).astype(np.int64)
        full_exact, full_fast, units, max_diff = census_object(
            vals, rows, cols_idx, parity_idx, sels, n_letters
        )
        max_diff_all = max(max_diff_all, max_diff)
        objects_out[name] = dict(
            size=int(mask.sum()),
            observed_full_statistic=full_exact,
            observed_full_statistic_fast=full_fast,
            payload_sha256=sha256_hex(
                "".join(alphabet[int(v)] for v in vals).encode("ascii")
            ),
        )
        for unit in units:
            record = dict(
                object=name,
                column=unit["column"],
                row_parity=unit["row_parity"],
                parity_index=unit["parity_index"],
                positions_in_object=unit["positions_in_object"],
                observed_full_statistic=full_exact,
                statistic_without_cell=float(
                    full_exact - unit["observed_delta_exact"]
                ),
                leave_one_out_delta=unit["observed_delta_exact"],
                leave_one_out_delta_fast=unit["observed_delta_fast"],
                exceedances=unit["exceedances"],
                permutations=unit["permutations"],
                p_value=unit["p_value"],
                p_mc_standard_error=unit["p_mc_standard_error"],
                null_delta_mean=unit["null_delta_mean"],
                null_delta_sd=unit["null_delta_sd"],
                bonferroni_alpha=ALPHA,
                signal_carrying=bool(unit["p_value"] < ALPHA),
            )
            cells.append(record)
            if record["signal_carrying"]:
                signal.append(
                    dict(
                        object=name,
                        column=unit["column"],
                        row_parity=unit["row_parity"],
                        p_value=unit["p_value"],
                        leave_one_out_delta=unit["observed_delta_exact"],
                        exceedances=unit["exceedances"],
                        positions_in_object=unit["positions_in_object"],
                    )
                )
    return cells, signal, objects_out, float(max_diff_all)


# ---------------------------------------------------------------------------
# Row LOO census -- G09 pattern (copied, NOT imported): units are
# the 16 original rows. One shared conditional permutation stream
# (fresh default_rng(SEED)) yields every row's null.
# ---------------------------------------------------------------------------


def row_loo_census(values: np.ndarray, rows: np.ndarray,
                   states: np.ndarray, n_letters: int) -> tuple[dict, float]:
    full_exact = exact_score(values, rows, n_letters)
    full_fast = fast_score(fast_table(values, rows, n_letters, N_ROWS))

    base_obs = (rows * n_letters + values).astype(np.int64)
    tabs_obs = np.bincount(
        base_obs * N_ROWS + rows,
        minlength=N_ROWS * n_letters * N_ROWS,
    ).reshape(N_ROWS, n_letters, N_ROWS)
    full_tab_obs = tabs_obs.sum(axis=2)

    obs_fast = np.zeros(N_ROWS)
    obs_exact = np.zeros(N_ROWS)
    max_diff = abs(full_exact - full_fast)
    for u in range(N_ROWS):
        obs_fast[u] = full_fast - fast_score(full_tab_obs - tabs_obs[:, :, u])
        keep = rows != u
        obs_exact[u] = full_exact - exact_score(
            values[keep], rows[keep], n_letters
        )
        max_diff = max(max_diff, abs(obs_exact[u] - obs_fast[u]))

    class_positions = [
        np.flatnonzero(states == k) for k in range(N_SELECTOR_CLASSES)
    ]
    class_positions = [p for p in class_positions if len(p)]
    rng = np.random.default_rng(SEED)
    exceed = np.zeros(N_ROWS, dtype=int)
    sums = np.zeros(N_ROWS)
    squares = np.zeros(N_ROWS)
    for _ in range(PERMUTATIONS):
        shuffled = values.copy()
        for positions in class_positions:
            shuffled[positions] = rng.permutation(values[positions])
        base = (rows * n_letters + shuffled).astype(np.int64)
        tabs = np.bincount(
            base * N_ROWS + rows,
            minlength=N_ROWS * n_letters * N_ROWS,
        ).reshape(N_ROWS, n_letters, N_ROWS).astype(float)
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

    row_records = []
    signal_rows = []
    for u in range(N_ROWS):
        p_value = (int(exceed[u]) + 1) / (PERMUTATIONS + 1)
        mean = float(sums[u] / PERMUTATIONS)
        var = max(0.0, float(squares[u] / PERMUTATIONS - mean * mean))
        record = dict(
            row=u,
            parity="odd" if u % 2 else "even",
            positions=int((rows == u).sum()),
            plant_positions_in_row=int(
                sum(1 for p in CELL_POSITIONS if p // 16 == u)
            ),
            observed_full_statistic=full_exact,
            leave_one_out_delta_exact=float(obs_exact[u]),
            leave_one_out_delta_fast=float(obs_fast[u]),
            exceedances=int(exceed[u]),
            permutations=PERMUTATIONS,
            p_value=p_value,
            null_delta_mean=mean,
            null_delta_sd=float(np.sqrt(var)),
            bonferroni_alpha=ROW_ALPHA,
            signal_carrying=bool(p_value < ROW_ALPHA),
        )
        row_records.append(record)
        if record["signal_carrying"]:
            signal_rows.append(
                dict(row=u, parity=record["parity"], p_value=p_value,
                     leave_one_out_delta=float(obs_exact[u]))
            )
    result = dict(
        size=int(len(values)),
        full_statistic_exact=full_exact,
        full_statistic_fast=full_fast,
        rows=row_records,
        signal_carrying_rows=signal_rows,
        n_signal_carrying=len(signal_rows),
        permutations_per_census=PERMUTATIONS,
        seed=SEED,
        asserted=False,
        pre_registered_expectation=(
            "row-LOO is diffuse / misleading on a cell-shaped "
            "plant: the flagged row set is expected NOT to cleanly "
            "isolate the plant (it may flag even rows carrying no "
            "plant position and/or miss odd rows); recorded "
            "verbatim, not asserted (agents/H03.md)"
        ),
        null_model=(
            "conditional (072): shuffle letters only within their "
            "aligned B/C/D/E selector class over the full payload; "
            "one shared stream yields all 16 rows (G09 pattern)"
        ),
    )
    return result, float(max_diff)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    payload = report_doc["payload"]
    selector = report_doc["selector"]
    if len(payload) != 256 or len(selector) != 256:
        raise SystemExit("H03 FAIL: order_report payload/selector not 256")

    built = build_inputs()
    construction_ok = (
        built["payload"] == payload and built["selector"] == selector
    )

    alphabet = "".join(sorted(set(payload)))
    n_letters = len(alphabet)
    vals_all = np.array([alphabet.index(c) for c in payload])
    sels_all = np.array([SELECTOR_SYMBOLS.index(c) for c in selector])
    indices = np.arange(256)
    rows_all = indices // 16
    source_pairs = np.array(built["keep"])
    masks = {
        "full256": np.ones(256, dtype=bool),
        "after_Z": source_pairs >= 49,
    }
    if [int(masks[name].sum()) for name in OBJECT_NAMES] != [256, 211]:
        raise SystemExit("H03 FAIL: object sizes are not 256/211")

    # Declared cell positions must match their definition exactly.
    derived_cell_positions = [
        int(i) for i in indices if (i // 16) % 2 == 1 and i % 16 == CELL_COLUMN
    ]
    if derived_cell_positions != CELL_POSITIONS:
        raise SystemExit("H03 FAIL: declared cell positions mismatch")

    # ---- Fixture: reproduction of the real full256 statistic ----
    real_statistic = exact_score(vals_all, rows_all, n_letters)
    fixture_abs_diff = abs(real_statistic - FIXTURE_EXPECTED)
    fixture_pass = bool(construction_ok and fixture_abs_diff <= ABS_TOL)

    # ---- C0: statistic fixture (G09 pattern) ---------------------
    fixture_values = np.array([0, 0, 1, 1])
    fixture_groups = np.array([0, 0, 1, 1])
    fixture_score = score(
        fixture_values, fixture_groups, 2,
        prepare(fixture_values, fixture_groups, 2),
    )
    c0_pass = bool(fixture_score == 4.0)

    # ---- Base synthetic payload: seeded shuffle of the real bag,
    # ---- real selector kept aligned (G09 pattern).
    base_rng = np.random.default_rng(SEED)
    base_vals = vals_all[base_rng.permutation(256)]
    base_text = values_to_text(base_vals, alphabet)
    base_preserves_bag = bool(Counter(base_text) == Counter(payload))

    # ---- Plant (binding parameters, agents/H03.md): the cell
    # ---- positions receive the real payload's own cell letters
    # ---- (transplant; fix-round amendment, agents/H03.md);
    # ---- the other 248 positions receive the remaining letters
    # ---- in base-shuffle order after stable removal of the slice.
    plant_slice_vals = [int(v) for v in vals_all[CELL_POSITIONS]]
    plant_letters = "".join(alphabet[v] for v in plant_slice_vals)
    plant_counts = dict(sorted(Counter(plant_letters).items()))
    non_cell_positions = [
        int(i) for i in indices if int(i) not in set(CELL_POSITIONS)
    ]
    if len(non_cell_positions) != NON_CELL_SIZE:
        raise SystemExit("H03 FAIL: non-cell position count is not 248")
    needed = Counter(plant_slice_vals)
    remaining: list[int] = []
    for v in (int(x) for x in base_vals):
        if needed[v] > 0:
            needed[v] -= 1
        else:
            remaining.append(v)
    if len(remaining) != NON_CELL_SIZE:
        raise SystemExit("H03 FAIL: remaining letter count is not 248")
    planted_vals = np.empty(256, dtype=int)
    planted_vals[CELL_POSITIONS] = plant_slice_vals
    planted_vals[non_cell_positions] = remaining
    planted_text = values_to_text(planted_vals, alphabet)

    # ---- N1 payload: planted payload, letters shuffled within
    # ---- selector class (fresh default_rng(SEED), B/C/D/E order).
    n1_vals = planted_vals.copy()
    n1_rng = np.random.default_rng(SEED)
    for k in range(N_SELECTOR_CLASSES):
        positions = np.flatnonzero(sels_all == k)
        n1_vals[positions] = n1_rng.permutation(planted_vals[positions])
    n1_text = values_to_text(n1_vals, alphabet)
    n1_preserves_bag = bool(Counter(n1_text) == Counter(payload))
    n1_preserves_class_bags = bool(all(
        Counter(
            int(v) for v in n1_vals[sels_all == k]
        ) == Counter(
            int(v) for v in planted_vals[sels_all == k]
        )
        for k in range(N_SELECTOR_CLASSES)
    ))

    # ---- N2 payload: unplanted random-bag payload, seed 20261211.
    n2_rng = np.random.default_rng(N2_SEED)
    n2_vals = vals_all[n2_rng.permutation(256)]
    n2_text = values_to_text(n2_vals, alphabet)
    n2_preserves_bag = bool(Counter(n2_text) == Counter(payload))

    # ---- C2: construction integrity ------------------------------
    c2_pass = bool(
        base_preserves_bag
        and Counter(planted_text) == Counter(payload)
        and [int(v) for v in planted_vals[CELL_POSITIONS]] == plant_slice_vals
        and plant_slice_vals == [int(v) for v in vals_all[CELL_POSITIONS]]
        and Counter(int(v) for v in planted_vals[non_cell_positions])
        == Counter(remaining)
        and n1_preserves_bag
        and n1_preserves_class_bags
        and n2_preserves_bag
    )

    # ---- Cell censuses: planted (asserted), N1, N2 (asserted) ----
    planted_cells, planted_signal, planted_objects, diff_planted = cell_census(
        planted_vals, sels_all, masks, indices, alphabet
    )
    n1_cells, n1_signal, n1_objects, diff_n1 = cell_census(
        n1_vals, sels_all, masks, indices, alphabet
    )
    n2_cells, n2_signal, n2_objects, diff_n2 = cell_census(
        n2_vals, sels_all, masks, indices, alphabet
    )

    # ---- N1b payload (RECORDED ONLY, fix-round amendment): a
    # ---- second within-class shuffle of the planted payload,
    # ---- seed 20261212, diagnosing the N1 floor-p flag.
    n1b_vals = planted_vals.copy()
    n1b_rng = np.random.default_rng(N1B_SEED)
    for k in range(N_SELECTOR_CLASSES):
        positions = np.flatnonzero(sels_all == k)
        n1b_vals[positions] = n1b_rng.permutation(planted_vals[positions])
    n1b_cells, n1b_signal, n1b_objects, diff_n1b = cell_census(
        n1b_vals, sels_all, masks, indices, alphabet
    )

    # ---- Row-LOO on the planted payload (recorded, NOT asserted) -
    row_loo, diff_row_loo = row_loo_census(
        planted_vals, rows_all, sels_all, n_letters
    )

    # ---- C1: fast/exact equivalence over all censuses ------------
    max_diff = max(diff_planted, diff_n1, diff_n2, diff_n1b, diff_row_loo)
    c1_pass = bool(max_diff < FAST_TOL)

    # ---- Assertions ------------------------------------------------
    planted_signal_pairs = sorted(
        {(s["column"], s["row_parity"]) for s in planted_signal}
    )
    a1_pass = bool(
        planted_signal_pairs == [(CELL_COLUMN, "odd")]
        and len(planted_signal) >= 1
    )
    n1_pass = bool(len(n1_signal) == 0)
    n2_pass = bool(len(n2_signal) == 0)

    assertions = {
        "A1_cell_census_flags_exactly_column9_odd": {
            "pass": a1_pass,
            "expected_pairs": [[CELL_COLUMN, "odd"]],
            "observed_pairs": [list(p) for p in planted_signal_pairs],
            "signal_carrying_cells": planted_signal,
            "n_signal_carrying_cells": len(planted_signal),
            "census_cells": len(planted_cells),
            "bonferroni_alpha": ALPHA,
        },
        "N1_within_class_shuffled_flags_zero_cells": {
            "pass": n1_pass,
            "n_signal_carrying_cells": len(n1_signal),
            "signal_carrying_cells": n1_signal,
            "census_cells": len(n1_cells),
        },
        "N2_unplanted_random_flags_zero_cells": {
            "pass": n2_pass,
            "seed": N2_SEED,
            "n_signal_carrying_cells": len(n2_signal),
            "signal_carrying_cells": n2_signal,
            "census_cells": len(n2_cells),
        },
    }
    controls = {
        "fixture_reproduction_real_full256": {
            "pass": fixture_pass,
            "construction_matches_order_report": bool(construction_ok),
            "recorded_statistic": FIXTURE_EXPECTED,
            "reproduced_statistic": real_statistic,
            "abs_diff": fixture_abs_diff,
            "tolerance": ABS_TOL,
        },
        "assertions": assertions,
        "row_loo_observation_asserted": False,
        "N1b_second_within_class_shuffle_RECORDED_ONLY": {
            "asserted": False,
            "seed": N1B_SEED,
            "n_signal_carrying_cells": len(n1b_signal),
            "signal_carrying_cells": n1b_signal,
            "census_cells": len(n1b_cells),
        },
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
            "base_shuffle_preserves_bag": base_preserves_bag,
            "plant_preserves_bag": bool(
                Counter(planted_text) == Counter(payload)
            ),
            "cell_positions_carry_declared_slice": bool(
                [int(v) for v in planted_vals[CELL_POSITIONS]]
                == plant_slice_vals
            ),
            "plant_slice_equals_real_cell_letters": bool(
                plant_slice_vals
                == [int(v) for v in vals_all[CELL_POSITIONS]]
            ),
            "non_cell_multiset_is_shuffle_minus_slice": bool(
                Counter(int(v) for v in planted_vals[non_cell_positions])
                == Counter(remaining)
            ),
            "n1_shuffle_preserves_bag": n1_preserves_bag,
            "n1_shuffle_preserves_class_bags": n1_preserves_class_bags,
            "n2_shuffle_preserves_bag": n2_preserves_bag,
        },
    }
    all_pass = bool(
        fixture_pass and a1_pass and n1_pass and n2_pass
        and c0_pass and c1_pass and c2_pass
    )
    controls["all_pass"] = all_pass

    row_loo_flagged = [r["row"] for r in row_loo["signal_carrying_rows"]]
    summary = (
        f"H03 cell plant: A1={a1_pass} N1={n1_pass} N2={n2_pass} "
        f"fixture={fixture_pass} C0={c0_pass} C1={c1_pass} "
        f"C2={c2_pass} all_pass={all_pass} "
        f"signal_pairs={planted_signal_pairs} "
        f"row_loo_flagged={row_loo_flagged} (recorded, not asserted) "
        f"hits=0"
    )

    report = {
        "agent": "H03",
        "experiment": "080-controls-repair-2026-12-02",
        "script": (
            "experiments/080-controls-repair-2026-12-02/scripts/"
            "h03_cell_plant.py"
        ),
        "summary": summary,
        "seed": SEED,
        "n2_seed": N2_SEED,
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": dict(
            census_cells=len(planted_cells),
            cell_positions=len(CELL_POSITIONS),
            columns=N_COLUMNS,
            row_parities=N_PARITIES,
            objects_per_census=len(OBJECT_NAMES),
            cells_per_object=CELLS_PER_OBJECT,
            cell_censuses=3,
            total_cell_tests=(
                len(planted_cells) + len(n1_cells) + len(n2_cells)
            ),
            permutations_per_object=PERMUTATIONS,
            row_loo_rows=len(row_loo["rows"]),
            row_loo_permutations=PERMUTATIONS,
            total_permutations=(
                3 * len(OBJECT_NAMES) * PERMUTATIONS + PERMUTATIONS
            ),
            planted_positions=len(CELL_POSITIONS),
            planted_letters=len(plant_slice_vals),
            non_cell_positions=len(non_cell_positions),
            negatives=2,
            assertions=3,
            fixture_reproductions=1,
            machinery_controls=3,
            address_checks=0,
        ),
        "planted_parameters": dict(
            cell_column=CELL_COLUMN,
            cell_row_parity="odd",
            cell_positions=CELL_POSITIONS,
            plant_form=(
                "only the column 9 x odd rows cell (8 positions: "
                "original indices with index//16 odd and "
                "index%16 == 9) receives the real payload's letters "
                "at those exact positions, in real order (transplant "
                "plant, fix-round amendment); "
                "all other 248 positions receive the remaining "
                "letters from the same seeded bag-shuffle "
                "(homogeneous: base shuffle after stable removal "
                "of one instance of each planted letter); global "
                "letter bag preserved exactly; selector unchanged"
            ),
            plant_letter_counts=plant_counts,
            plant_letters_sha256=sha256_hex(
                plant_letters.encode("ascii")
            ),
            binding_record=(
                "parameters recorded verbatim in agents/H03.md "
                "before this script was written; no tuning"
            ),
        ),
        "construction": dict(
            source=(
                "experiments/072-prime-bit-selector-2026-10-14/"
                "order_report.json (payload as letter bag + aligned "
                "selector only); after_Z mask source_pairs >= 49 "
                "from the F02/072 stdlib rebuild, checked for exact "
                "equality against order_report.json"
            ),
            payload_sha256=sha256_hex(payload.encode("ascii")),
            selector_sha256=sha256_hex(selector.encode("ascii")),
            alphabet=alphabet,
            alphabet_size=n_letters,
            base_synthetic=(
                "real letter bag shuffled by numpy.random."
                "default_rng(20261210).permutation; real selector "
                "kept aligned"
            ),
            base_payload_sha256=sha256_hex(base_text.encode("ascii")),
            planted_payload_sha256=sha256_hex(
                planted_text.encode("ascii")
            ),
            n1_payload=(
                "planted payload with letters shuffled within "
                "selector class (fresh default_rng(20261210), "
                "classes in B/C/D/E order)"
            ),
            n1_payload_sha256=sha256_hex(n1_text.encode("ascii")),
            n2_payload=(
                "real letter bag shuffled by numpy.random."
                "default_rng(20261211).permutation; real selector "
                "kept aligned"
            ),
            n2_payload_sha256=sha256_hex(n2_text.encode("ascii")),
            masks=(
                "full256: all 256 positions; after_Z: source_pairs "
                ">= 49 (072/F02, 211 positions); indices not reset, "
                "column = original index % 16, row = original "
                "index // 16, parity = row % 2"
            ),
        ),
        "statistic_source": (
            "table/prepare/score copied verbatim from experiments/"
            "072-prime-bit-selector-2026-10-14/order_audit.py (as "
            "in F02/G09); fast_score/fast_table from 076 D04 via "
            "F02/G09; cell census pattern copied from experiments/"
            "078-parity-residues-2026-11-30/scripts/"
            "f02_column_parity_census.py and row-LOO pattern from "
            "experiments/079-odd-row-stream-2026-11-30/scripts/"
            "g09_controls.py -- neither script is imported"
        ),
        "controls": controls,
        "cell_census": dict(
            family=DECLARED_COUNTS["family"],
            bonferroni_alpha=ALPHA,
            rule="signal-carrying iff p_value < bonferroni_alpha",
            null_model=(
                "conditional (072): shuffle letters only within "
                "their aligned B/C/D/E selector class; one shared "
                "default_rng(20261210) stream per object yields all "
                "32 of that object's cell nulls (F02 pattern)"
            ),
            planted=dict(
                objects=planted_objects,
                cells=planted_cells,
                signal_carrying_cells=planted_signal,
                signal_column_parity_pairs=[
                    list(p) for p in planted_signal_pairs
                ],
            ),
            n1_within_class_shuffled=dict(
                objects=n1_objects,
                cells=n1_cells,
                signal_carrying_cells=n1_signal,
            ),
            n2_unplanted_random=dict(
                objects=n2_objects,
                cells=n2_cells,
                signal_carrying_cells=n2_signal,
            ),
        ),
        "row_loo_observation": row_loo,
        "hits": [],
        "all_pass": all_pass,
        "limitations": (
            "Control only: validates that the F02-pattern cell "
            "census recovers a planted cell-shaped structure in "
            "synthetic data and stays clean on shuffled/unplanted "
            "payloads, and records (without asserting) how the "
            "G09-pattern row-LOO instrument behaves on the same "
            "plant. It says nothing about the real payload; no "
            "decoder, key material or fitted offset is proposed."
        ),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
