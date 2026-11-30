"""F03 (Batch 006 / Experiment 078): class x row-parity census, plus
column x class x parity three-way cells for columns {4, 6, 9} only.

Question (077 CONTINUE Branch 3 / 078 PROTOCOL F03): E08's deeper
residues (25 mod 32; 22 mod 32; 54 mod 64) all encode a row-parity bit
(25 mod 32 = column 9 on odd rows; 22/54 -> column 6). This probe
censuses the row-parity axis directly, crossed with the aligned
selector class, under the same machinery as 076 D04 / 077 E08. This is
LOCALISATION ONLY: no decoder is proposed, no key material is derived,
no EC math is performed (hits is always []).

Objects (072 / 076 D02 / 077 E08, CI-verified): full256 and after_Z
(211), built exactly as in E08 -- payload/selector taken from
experiments/072-prime-bit-selector-2026-10-14/order_report.json and
checked for exact equality against the stdlib-only rebuild of 070's
inputs() (Bifid square/decode copied from 069, as in D02/E08); after_Z
is the D02/E08 mask source_pairs >= 49. Indices are NOT reset: row =
original index // 16, column = original index % 16, row parity =
row % 2 (0 = even, 1 = odd).

STATISTIC: the 072 conditional ROW statistic (table/prepare/score
copied VERBATIM from 072's order_audit.py, exactly as in E08 -- that
module imports scipy and, via 070's probe, base58/coincurve, none of
which are CI dependencies; these functions need numpy only):
Pearson chi-square over (original row group) x (payload letter).

DECOMPOSITION -- LEAVE-ONE-OUT, NOT ADDITIVE (D04, stated explicitly):
every (row x letter) cell aggregates positions from all columns and
classes, so no per-cell sum of contributions exists. For each census
cell, delta_cell = S_full - S_without_cell, where S_without_cell is
the same 072 statistic recomputed (own prepare/score) on the object
with that cell's positions removed.

FAMILIES (pre-registered in agents/F03.md; sizes computed in-script
from the classes actually present in the aligned selector):
  A. class x parity: (classes present) x {even, odd} x 2 objects.
     With the classes present being B/C/D/E (4, per D04/E08), this is
     4 x 2 x 2 = 16 cells; Bonferroni alpha_A = 0.05 / 16 = 0.003125.
  B. three-way column x class x parity, columns {4, 6, 9} ONLY
     (pre-registered subset; no other columns are enumerated):
     3 x (classes present) x {even, odd} x 2 objects = 48 cells;
     Bonferroni alpha_B = 0.05 / 48 = 0.001041666...
A cell is "signal-carrying" only under its own family's threshold.
The script recomputes both family sizes from its own enumeration
(len(classes_present)) and records them in declared/executed counts;
the thresholds used are those recomputed values.

NULL MODEL (072 conditional model, D04 pattern): letters are shuffled
only within their aligned selector class (selector sequence, the
selector/letter contingency and the letter bag per class are
preserved exactly). One shared permutation stream per object yields
every cell's LOO-delta null for BOTH families (D04's localise
pattern, with D04's fast_score -- algebraically identical to 072's
score; equivalence against the exact score is asserted on every
observed full and LOO table, tolerance 1e-8, as in D04).
10,000 permutations per object, seed 20261130 (per-object offset
+0/+1, D04 pattern). Per-cell p = (exceedances + 1) / (10,000 + 1),
exceedance = perm_delta >= observed_delta - 1e-10 (observed deltas
are the fast deltas, as in D04; exact deltas are also recorded).

CONTROLS (failures are recorded in the report; exit 0 always, D04
pattern):
  1. Reproduction: the copied statistic on the full objects must
     reproduce 414.9997557997558 (full256) and 350.7997228465978
     (after_Z) within absolute tolerance 1e-6 (D04's criterion), and
     the rebuilt payload/selector must equal order_report.json.
  2. Known 2x2 fixture: the copied statistic on D04's fixture must
     equal 8.0 exactly.
  3. Fast/exact score equivalence: max |exact - fast| over every
     observed full and LOO table < 1e-8.
  4. Negative / calibration: a seeded shuffled payload (single
     unrestricted permutation of the full256 letters, drawn from a
     fresh default_rng(20261130 + 777); rows, columns, selector
     classes and parities kept) run through the SAME machinery
     (10,000 permutations, null seed 20261130 + 778) must yield ZERO
     signal-carrying cells in BOTH families. If it yields any, the
     method is flagged MISCALIBRATED in the report and NO signal is
     claimed for any real cell (raw signal cells are still recorded,
     with claims suppressed).

Deterministic: seed 20261130 throughout (offsets stated above).
Stdlib + numpy only. No fitted offsets; no columns beyond {4, 6, 9}
in the three-way family.

Output: experiments/078-parity-residues-2026-11-30/results/
        f03_class_parity_census_report.json
Run only in CI. Prints exactly one summary line.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/078-...
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
PRIMARY_PAGE = ROOT / "raw/web/live/salphaseion/response.bin"
OUT = EXP_DIR / "results" / "f03_class_parity_census_report.json"

SEED = 20261130
PERMUTATIONS = 10_000
ABS_TOL = 1e-6
FAST_TOL = 1e-8
N_ROWS = 16
SELECTOR_SYMBOLS = "BCDE"  # E08 constant; classes present are enumerated
OBJECT_NAMES = ("full256", "after_Z")
THREE_WAY_COLUMNS = (4, 6, 9)  # pre-registered subset, no others
PARITY_NAMES = ("even", "odd")
EXPECTED_STATISTICS = {
    "full256": 414.9997557997558,
    "after_Z": 350.7997228465978,
}
CONTROL_SHUFFLE_SEED = SEED + 777
CONTROL_NULL_SEED = SEED + 778

# Declared family sizes, computed from the classes present in the
# aligned selector. The selector's classes are B/C/D/E (D04/E08), so
# the expected values are: family A = 4*2*2 = 16 cells,
# alpha_A = 0.05/16 = 0.003125; family B = 3*4*2*2 = 48 cells,
# alpha_B = 0.05/48 = 0.001041666... build_report() recomputes both
# from len(classes_present) and the report records the recomputed
# values as the declared counts actually used.
EXPECTED_N_CLASSES = 4
EXPECTED_FAMILY_A_CELLS = EXPECTED_N_CLASSES * 2 * len(OBJECT_NAMES)  # 16
EXPECTED_FAMILY_B_CELLS = (
    len(THREE_WAY_COLUMNS) * EXPECTED_N_CLASSES * 2 * len(OBJECT_NAMES)
)  # 48

DECLARED_COUNTS = dict(
    objects=len(OBJECT_NAMES),
    classes_present_expected=list(SELECTOR_SYMBOLS),
    n_classes_expected=EXPECTED_N_CLASSES,
    family_a_class_x_parity_cells_expected=EXPECTED_FAMILY_A_CELLS,
    family_a_alpha_expected=0.05 / EXPECTED_FAMILY_A_CELLS,
    family_b_three_way_cells_expected=EXPECTED_FAMILY_B_CELLS,
    family_b_alpha_expected=0.05 / EXPECTED_FAMILY_B_CELLS,
    three_way_columns=list(THREE_WAY_COLUMNS),
    total_cells_expected=EXPECTED_FAMILY_A_CELLS + EXPECTED_FAMILY_B_CELLS,
    permutations_per_object=PERMUTATIONS,
    seed=SEED,
)

# ---------------------------------------------------------------------------
# Row statistic -- copied VERBATIM from
# experiments/072-prime-bit-selector-2026-10-14/order_audit.py
# (functions table, prepare, score; as in E08).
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


# ---------------------------------------------------------------------------
# Input construction -- copied from E08 (stdlib-only re-expression of
# experiments/070 probe.py inputs(); square()/decode() copied verbatim
# from experiments/069 bifid_audit.py).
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
# D04 fast chi-square, copied from
# experiments/076-order-signal-2026-11-29/scripts/
# d04_structure_localisation.py. Algebraically identical to 072's
# score: sum (A-E)^2/E = N * sum_{A>0} A^2/(row_sum*col_sum) - N, with
# E = row_sum*col_sum/N. Equivalence against the exact 072 score is
# checked on every observed full and LOO table (control 3).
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


def fast_table(values: np.ndarray, groups: np.ndarray, n_letters: int,
               n_rows: int) -> np.ndarray:
    return np.bincount(
        groups * n_letters + values, minlength=n_rows * n_letters
    ).reshape(n_rows, n_letters).astype(float)


def exact_score(values: np.ndarray, groups: np.ndarray, n_letters: int) -> float:
    return score(values, groups, n_letters, prepare(values, groups, n_letters))


# ---------------------------------------------------------------------------
# D04-pattern localisation over an arbitrary set of unit families.
# fam_specs: list of (codes, n_units); codes[i] is the unit index of
# position i, or the sentinel n_units for positions in no unit of that
# family (three-way family: positions outside columns {4, 6, 9}).
# One shared conditional permutation stream yields every unit's null
# in every family (D04 pattern). Returns full statistics, per-family
# per-unit records (deltas / exceedances / null moments), and the max
# |exact - fast| observed-delta difference (None when exact=False).
# ---------------------------------------------------------------------------


def localise(vals, rows, sels, fam_specs, n_letters, permutations, seed,
             exact: bool):
    full_exact = exact_score(vals, rows, n_letters) if exact else None
    full_fast = fast_score(fast_table(vals, rows, n_letters, N_ROWS))
    max_diff = abs(full_exact - full_fast) if exact else None

    base_obs = (rows * n_letters + vals).astype(np.int64)
    full_tab_obs = np.bincount(
        base_obs, minlength=N_ROWS * n_letters
    ).reshape(N_ROWS, n_letters).astype(float)

    fam_obs_fast = []
    fam_obs_exact = []
    for codes, n_units in fam_specs:
        tabs = np.bincount(
            base_obs * (n_units + 1) + codes,
            minlength=N_ROWS * n_letters * (n_units + 1),
        ).reshape(N_ROWS, n_letters, n_units + 1)
        obs_fast = np.zeros(n_units)
        obs_exact = [None] * n_units
        for u in range(n_units):
            obs_fast[u] = full_fast - fast_score(
                full_tab_obs - tabs[:, :, u]
            )
            if exact:
                keep = codes != u
                obs_exact[u] = full_exact - exact_score(
                    vals[keep], rows[keep], n_letters
                )
                max_diff = max(
                    max_diff, abs(obs_exact[u] - obs_fast[u])
                )
        fam_obs_fast.append(obs_fast)
        fam_obs_exact.append(obs_exact)

    n_classes_sel = int(sels.max()) + 1
    class_positions = [
        np.flatnonzero(sels == k) for k in range(n_classes_sel)
    ]
    class_positions = [p for p in class_positions if len(p)]
    rng = np.random.default_rng(seed)
    fam_exceed = [np.zeros(nu, dtype=int) for _, nu in fam_specs]
    fam_sums = [np.zeros(nu) for _, nu in fam_specs]
    fam_squares = [np.zeros(nu) for _, nu in fam_specs]
    full_exceed = 0
    full_sum = 0.0
    full_squares = 0.0
    for _ in range(permutations):
        shuffled = vals.copy()
        for positions in class_positions:
            shuffled[positions] = rng.permutation(vals[positions])
        base = (rows * n_letters + shuffled).astype(np.int64)
        full_tab = np.bincount(
            base, minlength=N_ROWS * n_letters
        ).reshape(N_ROWS, n_letters).astype(float)
        s_perm = fast_score(full_tab)
        full_exceed += int(s_perm >= full_fast - 1e-10)
        full_sum += s_perm
        full_squares += s_perm * s_perm
        for fi, (codes, n_units) in enumerate(fam_specs):
            tabs = np.bincount(
                base * (n_units + 1) + codes,
                minlength=N_ROWS * n_letters * (n_units + 1),
            ).reshape(N_ROWS, n_letters, n_units + 1)
            deltas = np.array(
                [
                    s_perm - fast_score(full_tab - tabs[:, :, u])
                    for u in range(n_units)
                ]
            )
            fam_exceed[fi] += (deltas >= fam_obs_fast[fi] - 1e-10)
            fam_sums[fi] += deltas
            fam_squares[fi] += deltas * deltas

    def p_value(count: int) -> float:
        return (int(count) + 1) / (permutations + 1)

    families = []
    for fi, (_, n_units) in enumerate(fam_specs):
        units = []
        for u in range(n_units):
            p = p_value(int(fam_exceed[fi][u]))
            mean = float(fam_sums[fi][u] / permutations)
            var = max(
                0.0,
                float(fam_squares[fi][u] / permutations - mean * mean),
            )
            units.append(
                dict(
                    observed_delta_fast=float(fam_obs_fast[fi][u]),
                    observed_delta_exact=fam_obs_exact[fi][u],
                    exceedances=int(fam_exceed[fi][u]),
                    permutations=int(permutations),
                    p_value=p,
                    p_mc_standard_error=float(
                        np.sqrt(p * (1 - p) / (permutations + 1))
                    ),
                    null_delta_mean=mean,
                    null_delta_sd=float(np.sqrt(var)),
                )
            )
        families.append(units)
    full_mean = float(full_sum / permutations)
    full_var = max(0.0, float(full_squares / permutations - full_mean * full_mean))
    return dict(
        full_statistic_exact=full_exact,
        full_statistic_fast=full_fast,
        full_permutation=dict(
            exceedances=int(full_exceed),
            permutations=int(permutations),
            p_value=p_value(int(full_exceed)),
            null_mean=full_mean,
            null_sd=float(np.sqrt(full_var)),
        ),
        families=families,
        max_fast_exact_diff=max_diff,
    )


def fam_specs_for(sels_code, parity, cols_idx, n_classes):
    """Unit codes for family A (class x parity) and family B
    (column x class x parity, columns {4, 6, 9} only)."""
    codes_a = sels_code * 2 + parity
    n_units_a = n_classes * 2
    n_units_b = len(THREE_WAY_COLUMNS) * n_classes * 2
    codes_b = np.full(len(sels_code), n_units_b, dtype=int)  # sentinel
    col_pos = {c: i for i, c in enumerate(THREE_WAY_COLUMNS)}
    for i, c in enumerate(cols_idx):
        if int(c) in col_pos:
            codes_b[i] = (
                (col_pos[int(c)] * n_classes + int(sels_code[i])) * 2
                + int(parity[i])
            )
    return [(codes_a, n_units_a), (codes_b, n_units_b)]


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def build_report() -> dict:
    report_doc = json.loads(ORDER_REPORT.read_text(encoding="utf-8"))
    payload = report_doc["payload"]
    selector = report_doc["selector"]

    built = build_inputs()
    construction_ok = (
        built["payload"] == payload and built["selector"] == selector
    )

    # Classes actually present in the aligned selector (enumerated,
    # not assumed): the family sizes and alphas derive from this.
    classes_present = sorted(set(selector))
    n_classes = len(classes_present)
    class_code_of = {ch: i for i, ch in enumerate(classes_present)}
    family_a_cells = n_classes * 2 * len(OBJECT_NAMES)
    family_b_cells = (
        len(THREE_WAY_COLUMNS) * n_classes * 2 * len(OBJECT_NAMES)
    )
    alpha_a = 0.05 / family_a_cells
    alpha_b = 0.05 / family_b_cells
    alphas = (alpha_a, alpha_b)

    alphabet = "".join(sorted(set(payload)))
    n_letters = len(alphabet)
    vals_all = np.array([alphabet.index(ch) for ch in payload])
    sels_all = np.array([class_code_of[ch] for ch in selector])
    original_indices = np.arange(256)
    source_pairs = np.array(built["keep"])
    masks = {
        "full256": np.ones(256, dtype=bool),
        "after_Z": source_pairs >= 49,
    }
    if [int(masks[name].sum()) for name in OBJECT_NAMES] != [256, 211]:
        raise ValueError("object sizes are not [256, 211]")

    objects_out = {}
    cell_records = []  # both families, with "family" tag
    signal_raw = []
    max_diff_all = 0.0
    reproduction = []
    reproduction_ok = bool(construction_ok)
    for object_index, name in enumerate(OBJECT_NAMES):
        mask = masks[name]
        idx = original_indices[mask]
        vals = vals_all[mask]
        sels = sels_all[mask]
        rows = idx // 16
        cols_idx = idx % 16
        parity = rows % 2
        specs = fam_specs_for(sels, parity, cols_idx, n_classes)
        loc = localise(
            vals, rows, sels, specs, n_letters,
            PERMUTATIONS, SEED + object_index, exact=True,
        )
        max_diff_all = max(max_diff_all, loc["max_fast_exact_diff"])
        full_stat = loc["full_statistic_exact"]
        objects_out[name] = dict(
            size=int(mask.sum()),
            observed_full_statistic=full_stat,
            full_statistic_fast=loc["full_statistic_fast"],
            full_conditional_permutation=loc["full_permutation"],
        )
        expected = EXPECTED_STATISTICS[name]
        abs_diff = abs(full_stat - expected)
        reproduction_ok = reproduction_ok and abs_diff < ABS_TOL
        reproduction.append(
            dict(
                object=name,
                size=int(mask.sum()),
                expected_statistic=expected,
                reproduced_statistic=full_stat,
                abs_diff=abs_diff,
                abs_tol=ABS_TOL,
                reproduced=bool(abs_diff < ABS_TOL),
            )
        )
        # Family A units: u = class_code * 2 + parity.
        for u, unit in enumerate(loc["families"][0]):
            cls = classes_present[u // 2]
            par = int(u % 2)
            record = dict(
                family="A_class_x_parity",
                object=name,
                selector_class=cls,
                row_parity=PARITY_NAMES[par],
                row_parity_value=par,
                positions_in_object=int((specs[0][0] == u).sum()),
                observed_full_statistic=full_stat,
                statistic_without_unit=float(
                    full_stat - unit["observed_delta_exact"]
                ),
                leave_one_out_delta=unit["observed_delta_exact"],
                leave_one_out_delta_fast=unit["observed_delta_fast"],
                delta_fraction_of_full=(
                    unit["observed_delta_exact"] / full_stat
                    if full_stat else 0.0
                ),
                permutation_p=unit["p_value"],
                permutation_exceedances=unit["exceedances"],
                permutations=unit["permutations"],
                p_mc_standard_error=unit["p_mc_standard_error"],
                null_delta_mean=unit["null_delta_mean"],
                null_delta_sd=unit["null_delta_sd"],
                bonferroni_threshold=alpha_a,
                signal_carrying=bool(unit["p_value"] < alpha_a),
            )
            cell_records.append(record)
            if record["signal_carrying"]:
                signal_raw.append(record)
        # Family B units: u = (col_pos * n_classes + class_code) * 2 + parity.
        for u, unit in enumerate(loc["families"][1]):
            col_pos, rem = divmod(u, n_classes * 2)
            cls = classes_present[rem // 2]
            par = int(rem % 2)
            record = dict(
                family="B_column_x_class_x_parity",
                object=name,
                column=int(THREE_WAY_COLUMNS[col_pos]),
                selector_class=cls,
                row_parity=PARITY_NAMES[par],
                row_parity_value=par,
                positions_in_object=int((specs[1][0] == u).sum()),
                observed_full_statistic=full_stat,
                statistic_without_unit=float(
                    full_stat - unit["observed_delta_exact"]
                ),
                leave_one_out_delta=unit["observed_delta_exact"],
                leave_one_out_delta_fast=unit["observed_delta_fast"],
                delta_fraction_of_full=(
                    unit["observed_delta_exact"] / full_stat
                    if full_stat else 0.0
                ),
                permutation_p=unit["p_value"],
                permutation_exceedances=unit["exceedances"],
                permutations=unit["permutations"],
                p_mc_standard_error=unit["p_mc_standard_error"],
                null_delta_mean=unit["null_delta_mean"],
                null_delta_sd=unit["null_delta_sd"],
                bonferroni_threshold=alpha_b,
                signal_carrying=bool(unit["p_value"] < alpha_b),
            )
            cell_records.append(record)
            if record["signal_carrying"]:
                signal_raw.append(record)

    # ---- Control 2: D04's known 2x2 fixture ---------------------------
    fixture_values = np.array([0] * 12 + [1] * 4 + [0] * 4 + [1] * 12)
    fixture_groups = np.array([0] * 16 + [1] * 16)
    fixture_stat = exact_score(fixture_values, fixture_groups, 2)
    fixture_ok = bool(fixture_stat == 8.0)

    # ---- Control 4: seeded shuffled payload (full256 layout) ----------
    idx_full = original_indices
    rows_full = idx_full // 16
    cols_full = idx_full % 16
    parity_full = rows_full % 2
    specs_full = fam_specs_for(
        sels_all, parity_full, cols_full, n_classes
    )
    shuffle_rng = np.random.default_rng(CONTROL_SHUFFLE_SEED)
    shuffled_vals = shuffle_rng.permutation(vals_all)
    ctrl = localise(
        shuffled_vals, rows_full, sels_all, specs_full, n_letters,
        PERMUTATIONS, CONTROL_NULL_SEED, exact=False,
    )
    ctrl_signal = []
    for fi, units in enumerate(ctrl["families"]):
        for u, unit in enumerate(units):
            if unit["p_value"] < alphas[fi]:
                ctrl_signal.append(
                    dict(
                        family=(
                            "A_class_x_parity" if fi == 0
                            else "B_column_x_class_x_parity"
                        ),
                        unit_index=int(u),
                        positions_in_object=int(
                            (specs_full[fi][0] == u).sum()
                        ),
                        leave_one_out_delta=unit["observed_delta_fast"],
                        permutation_p=unit["p_value"],
                        bonferroni_threshold=alphas[fi],
                    )
                )
    ctrl_ok = len(ctrl_signal) == 0
    miscalibrated = not ctrl_ok

    fast_equivalence_ok = bool(max_diff_all < FAST_TOL)
    controls_ok = bool(
        reproduction_ok and fixture_ok and fast_equivalence_ok and ctrl_ok
    )

    # If the shuffled control carries signal, the method is flagged
    # miscalibrated and NO signal is claimed (task / PROTOCOL rule).
    signal_claimed = [] if miscalibrated else signal_raw

    if miscalibrated:
        verdict = (
            "MISCALIBRATED: the seeded shuffled payload itself yields "
            f"{len(ctrl_signal)} signal-carrying cell(s), so no "
            "signal is claimed for any real cell"
        )
    elif signal_claimed:
        verdict = (
            f"{len(signal_claimed)} signal-carrying cell(s) under "
            "their family Bonferroni thresholds; raw cells recorded "
            "with delta/p/count in signal_carrying_cells"
        )
    else:
        verdict = (
            "no cell in either family is signal-carrying under its "
            "family Bonferroni threshold"
        )

    return dict(
        agent="F03",
        experiment="078-parity-residues-2026-11-30",
        script=(
            "experiments/078-parity-residues-2026-11-30/scripts/"
            "f03_class_parity_census.py"
        ),
        summary=dict(
            assignment=(
                "class x row-parity census (classes present in the "
                "aligned selector x {even, odd} rows x full256/"
                "after_Z) plus column x class x parity three-way "
                "cells for columns {4, 6, 9} only; D04-pattern LOO "
                "deltas against the full 072 conditional row "
                "statistic, conditional permutation null (shuffle "
                "within selector class), 10000 permutations, seed "
                "20261130. Localisation only."
            ),
            statistic_source=(
                "table/prepare/score copied verbatim from "
                "experiments/072-prime-bit-selector-2026-10-14/"
                "order_audit.py (numpy only), as in E08; fast_score "
                "copied from experiments/076-order-signal-2026-11-29/"
                "scripts/d04_structure_localisation.py"
            ),
            decomposition_method=(
                "leave-one-out deltas (NOT additive, D04): "
                "delta_cell = S_full - S_without_cell, recomputed "
                "with 072 prepare/score per subset"
            ),
            null_model=(
                "conditional (072): shuffle letters only within "
                "their aligned selector class; one shared stream per "
                "object yields both families (D04 pattern)"
            ),
            seed=SEED,
            objects=objects_out,
            classes_present=classes_present,
            families=dict(
                A_class_x_parity=dict(
                    cells=family_a_cells,
                    bonferroni_alpha=alpha_a,
                ),
                B_column_x_class_x_parity=dict(
                    cells=family_b_cells,
                    columns=list(THREE_WAY_COLUMNS),
                    bonferroni_alpha=alpha_b,
                ),
            ),
            cells_executed=len(cell_records),
            signal_carrying_cells=signal_claimed,
            verdict=verdict,
        ),
        declared_counts=dict(
            DECLARED_COUNTS,
            classes_present=classes_present,
            n_classes=n_classes,
            family_a_class_x_parity_cells=family_a_cells,
            family_a_alpha=alpha_a,
            family_b_three_way_cells=family_b_cells,
            family_b_alpha=alpha_b,
            total_cells=family_a_cells + family_b_cells,
        ),
        executed_counts=dict(
            objects=len(OBJECT_NAMES),
            classes_present=classes_present,
            n_classes=n_classes,
            family_a_class_x_parity_cells=sum(
                1 for r in cell_records
                if r["family"] == "A_class_x_parity"
            ),
            family_b_three_way_cells=sum(
                1 for r in cell_records
                if r["family"] == "B_column_x_class_x_parity"
            ),
            total_cells=len(cell_records),
            permutations_per_object=PERMUTATIONS,
            control_permutations=PERMUTATIONS,
        ),
        controls=dict(
            reproduction=dict(
                construction_ok=bool(construction_ok),
                objects=reproduction,
                abs_tol=ABS_TOL,
                passed=bool(reproduction_ok),
            ),
            known_2x2_fixture=dict(
                statistic=fixture_stat,
                expected=8.0,
                passed=fixture_ok,
            ),
            fast_score_equivalence=dict(
                max_abs_diff_exact_vs_fast=float(max_diff_all),
                tolerance=FAST_TOL,
                passed=fast_equivalence_ok,
            ),
            shuffled_payload_negative=dict(
                construction=(
                    "single unrestricted permutation of the full256 "
                    "letters drawn from a fresh default_rng"
                    f"({CONTROL_SHUFFLE_SEED}); rows, columns, "
                    "selector classes and parities kept; same LOO + "
                    "conditional-null machinery, 10000 permutations, "
                    f"null seed {CONTROL_NULL_SEED}"
                ),
                permutations=PERMUTATIONS,
                signal_carrying_cells=ctrl_signal,
                signal_carrying_count=len(ctrl_signal),
                passed=ctrl_ok,
                method_miscalibrated=miscalibrated,
            ),
            all_pass=controls_ok,
        ),
        construction=dict(
            payload_sha256=hashlib.sha256(
                payload.encode("ascii")
            ).hexdigest(),
            selector_sha256=hashlib.sha256(
                selector.encode("ascii")
            ).hexdigest(),
            payload_matches_order_report=bool(
                built["payload"] == payload
            ),
            selector_matches_order_report=bool(
                built["selector"] == selector
            ),
            masks=(
                "full256: all 256 positions; after_Z: source_pairs "
                ">= 49 (072/D02/E08, 211 positions); indices not "
                "reset, row = original index // 16, column = "
                "original index % 16, row parity = row % 2"
            ),
        ),
        hits=[],
        cells=cell_records,
        signal_carrying_cells=signal_claimed,
        signal_carrying_cells_raw=signal_raw,
        claims_suppressed_due_to_miscalibration=bool(miscalibrated),
        verdict=verdict,
    )


def main() -> int:
    try:
        report = build_report()
        ok = bool(report["controls"]["all_pass"])
        sig = report["signal_carrying_cells"]
        line = (
            "F03 class x parity census: objects=2/2 "
            f"classes={report['declared_counts']['classes_present']} "
            f"familyA_cells={report['declared_counts']['family_a_class_x_parity_cells']} "
            f"alphaA={report['declared_counts']['family_a_alpha']:.6f} "
            f"familyB_cells={report['declared_counts']['family_b_three_way_cells']} "
            f"alphaB={report['declared_counts']['family_b_alpha']:.6f} "
            f"perms/object={PERMUTATIONS} seed={SEED} "
            f"controls_pass={ok} signal_cells={len(sig)} hits=0 -> "
            "experiments/078-parity-residues-2026-11-30/results/"
            "f03_class_parity_census_report.json"
        )
    except Exception as exc:
        report = dict(
            agent="F03",
            experiment="078-parity-residues-2026-11-30",
            script=(
                "experiments/078-parity-residues-2026-11-30/scripts/"
                "f03_class_parity_census.py"
            ),
            summary=dict(error=f"{type(exc).__name__}: {exc}"),
            declared_counts=DECLARED_COUNTS,
            executed_counts=dict(
                objects=0,
                family_a_class_x_parity_cells=0,
                family_b_three_way_cells=0,
                total_cells=0,
                permutations_per_object=0,
            ),
            controls=dict(all_pass=False),
            hits=[],
            cells=[],
            signal_carrying_cells=[],
            signal_carrying_cells_raw=[],
            claims_suppressed_due_to_miscalibration=False,
        )
        line = (
            "F03 class x parity census: FAILED "
            f"({type(exc).__name__}: {exc}); error recorded in report -> "
            "experiments/078-parity-residues-2026-11-30/results/"
            "f03_class_parity_census_report.json"
        )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(line, flush=True)
    return 0  # Exit 0 always, D04 pattern (failures recorded in report).


if __name__ == "__main__":
    raise SystemExit(main())
