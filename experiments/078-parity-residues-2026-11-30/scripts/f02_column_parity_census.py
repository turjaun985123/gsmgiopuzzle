"""F02 (Batch 006 / Experiment 078): full column x row-parity census.

Grid (pre-registered in agents/F02.md and PROTOCOL.md): 16 layout
columns (original index % 16) x row parity {even row, odd row}, where
row = original index // 16, on BOTH objects (full256, after_Z) =
16 x 2 x 2 = 64 cells. This is a full pre-registered census, not a
selection: every one of the 64 cells is recorded in the JSON report
regardless of outcome.

For each cell: D04-pattern leave-one-out (LOO) --

    delta_cell = S_full - S_without_cell

where S is the 072 conditional ROW statistic (Pearson chi-square over
(original row group) x (payload letter); table/prepare/score copied
VERBATIM from experiments/072-prime-bit-selector-2026-10-14/
order_audit.py, exactly as in E08/D02 -- that module imports scipy
and, via 070's probe, base58/coincurve, none of which are CI
dependencies; these three functions need numpy only), and
S_without_cell is the same statistic recomputed (own prepare/score)
on the object with that cell's positions removed. The statistic is
NOT additively decomposable per cell (every row x letter cell of the
statistic aggregates many columns/parities), so LOO deltas are used,
exactly as D04 stated for columns/classes.

NULL MODEL (072 conditional model, E08/D04 pattern): letters are
shuffled only within their aligned B/C/D/E selector class (selector
sequence, per-class letter bags and row sizes preserved exactly).
10,000 permutations per object, seed 20261130, ONE shared stream per
object: a fresh numpy default_rng(20261130) at the start of each
object's permutation loop yields the null deltas for all 32 of that
object's cells. Per-cell p = (exceedances + 1) / (permutations + 1),
exceedance = perm_delta >= observed_delta - 1e-10 (fast score;
equivalence against the exact 072 score is checked on every observed
full and LOO table, tolerance 1e-8, D04 pattern).

FAMILY / BONFERRONI (declared in advance): the family is the full
64-cell grid (16 columns x 2 row parities x 2 objects). A cell is
signal-carrying iff p < alpha, alpha = 0.05 / 64 = 0.00078125.
No other threshold is applied to any cell.

OBJECTS: full256 and after_Z (211), built exactly as in E08/D02 --
payload/selector taken from
experiments/072-prime-bit-selector-2026-10-14/order_report.json and
checked for exact equality against the stdlib-only rebuild of 070's
inputs() (Bifid square/decode copied from 069, as in E08); after_Z is
the D02 mask source_pairs >= 49. Indices are NOT reset after the
cut: column = original index % 16, row = original index // 16,
parity = row % 2 (0 = even row, 1 = odd row).

CONTROLS:
  1. Reproduction: the copied statistic on the full objects must
     reproduce 414.9997557997558 (full256) and 350.7997228465978
     (after_Z) within 1e-6 (absolute, D04 criterion), and the
     rebuilt payload/selector must equal order_report.json.
  2. Calibration (negative): a seeded shuffled payload -- a single
     unrestricted permutation of the full256 payload letters drawn
     from a fresh default_rng(20261130) (E08/D02 negative-control
     construction), rows/columns/parities/selector kept -- run
     through the SAME census machinery (32 cells, 10,000 conditional
     permutations, fresh default_rng(20261130)) must yield ZERO
     signal-carrying cells at alpha = 0.05/64. If it yields any,
     the method is flagged miscalibrated in the JSON report and NO
     signal is claimed (claimed list emptied; raw cells remain
     recorded for audit).
  3. Fast/exact score equivalence: max |exact - fast| over every
     observed full and LOO table (both objects) < 1e-8.

No decoder is proposed, no key material is derived, no EC math is
performed (hits is always []). No fitted offsets. Deterministic:
seed 20261130 throughout. Stdlib + numpy only.

Output: experiments/078-parity-residues-2026-11-30/results/
        f02_column_parity_census_report.json
Prints exactly one summary line. Run only in CI.
Exit 0 iff all controls pass (E08 pattern); failures are recorded
in the report either way.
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
OUT = EXP_DIR / "results" / "f02_column_parity_census_report.json"

SEED = 20261130
PERMUTATIONS = 10_000
ABS_TOL = 1e-6
FAST_TOL = 1e-8
N_ROWS = 16
N_COLUMNS = 16
N_PARITIES = 2
N_SELECTOR_CLASSES = 4
SELECTOR_SYMBOLS = "BCDE"
OBJECT_NAMES = ("full256", "after_Z")
N_CELLS = N_COLUMNS * N_PARITIES * len(OBJECT_NAMES)  # 64
ALPHA = 0.05 / N_CELLS  # 0.00078125, Bonferroni over the 64-cell family
EXPECTED_STATISTICS = {
    "full256": 414.9997557997558,
    "after_Z": 350.7997228465978,
}

DECLARED_COUNTS = dict(
    cells=N_CELLS,
    columns=N_COLUMNS,
    row_parities=N_PARITIES,
    objects=len(OBJECT_NAMES),
    cells_per_object=N_COLUMNS * N_PARITIES,
    permutations_per_object=PERMUTATIONS,
    calibration_cells=N_COLUMNS * N_PARITIES,
    calibration_permutations=PERMUTATIONS,
    bonferroni_alpha=ALPHA,
    family=(
        "64 cells = 16 columns (original index % 16) x 2 row "
        "parities (row = original index // 16; parity = row % 2) "
        "x 2 objects (full256, after_Z)"
    ),
)

# ---------------------------------------------------------------------------
# Row statistic -- copied VERBATIM from
# experiments/072-prime-bit-selector-2026-10-14/order_audit.py
# (functions table, prepare, score; attribution as in E08/D02).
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
# from experiments/069 bifid_audit.py). Needed for the after_Z mask
# (source_pairs >= 49), exactly as in 072/D02.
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
# Deeper-step helpers -- D04's fast chi-square, copied from
# experiments/076-order-signal-2026-11-29/scripts/
# d04_structure_localisation.py (via E08). Algebraically identical to
# 072's score: sum (A-E)^2/E = N * sum_{A>0} A^2/(row_sum*col_sum) - N,
# with E = row_sum*col_sum/N. Equivalence against the exact 072 score
# is checked on every observed full and LOO table (D04 control).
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
# One object's census: observed LOO deltas (exact + fast) for its 32
# cells (16 columns x 2 row parities, unit code = column * 2 + parity)
# plus ONE shared conditional permutation stream yielding every cell's
# null (D04 localise() pattern, E08 conditional null).
# ---------------------------------------------------------------------------


def census_object(vals, rows, cols_idx, parity_idx, sels, n_letters):
    """Return (full_exact, full_fast, unit_records, max_fast_diff).

    unit_records[u] carries observed deltas (exact and fast),
    exceedances, p-value and null moments for unit u =
    column * N_PARITIES + parity.
    """
    n_units = N_COLUMNS * N_PARITIES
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
        ).reshape(N_ROWS, n_letters, n_units)
        s_perm = fast_score(full_tab)
        deltas = np.empty(n_units)
        for u in range(n_units):
            deltas[u] = s_perm - fast_score(full_tab - unit_tabs[:, :, u])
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


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    payload = report_doc["payload"]
    selector = report_doc["selector"]

    built = build_inputs()
    construction_ok = (
        built["payload"] == payload and built["selector"] == selector
    )

    alphabet = "".join(sorted(set(payload)))
    n_letters = len(alphabet)
    vals_all = np.array([alphabet.index(c) for c in payload])
    sels_all = np.array([SELECTOR_SYMBOLS.index(c) for c in selector])
    original_indices = np.arange(256)
    source_pairs = np.array(built["keep"])
    masks = {
        "full256": np.ones(256, dtype=bool),
        "after_Z": source_pairs >= 49,
    }
    assert [int(masks[name].sum()) for name in OBJECT_NAMES] == [256, 211]

    # ---- Census: 32 cells per object, 64 cells total ------------------
    cells = []
    raw_signal = []
    objects_out = {}
    max_fast_diff_all = 0.0
    reproduction = []
    reproduction_ok = bool(construction_ok)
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
        max_fast_diff_all = max(max_fast_diff_all, max_diff)

        expected = EXPECTED_STATISTICS[name]
        abs_diff = abs(full_exact - expected)
        exact = bool(abs_diff < ABS_TOL)
        reproduction_ok = reproduction_ok and exact
        reproduction.append(
            dict(
                object=name,
                size=int(mask.sum()),
                expected_statistic=expected,
                reproduced_statistic=full_exact,
                abs_diff=abs_diff,
                tolerance=ABS_TOL,
                reproduced_exact=exact,
            )
        )
        objects_out[name] = dict(
            size=int(mask.sum()),
            observed_full_statistic=full_exact,
            payload_sha256=hashlib.sha256(
                "".join(payload[i] for i in indices).encode("ascii")
            ).hexdigest(),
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
                raw_signal.append(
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

    # ---- Control 2: calibration on a seeded shuffled payload ---------
    shuffle_rng = np.random.default_rng(SEED)
    shuffled_vals_all = shuffle_rng.permutation(vals_all)
    cal_mask = masks["full256"]
    cal_vals = shuffled_vals_all[cal_mask]
    cal_indices = original_indices[cal_mask]
    cal_rows = cal_indices // 16
    cal_cols = cal_indices % 16
    cal_parity = (cal_rows % 2).astype(np.int64)
    _, _, cal_units, _ = census_object(
        cal_vals, cal_rows, cal_cols, cal_parity,
        sels_all[cal_mask], n_letters,
    )
    cal_signal = [
        dict(
            column=u["column"],
            row_parity=u["row_parity"],
            p_value=u["p_value"],
            exceedances=u["exceedances"],
        )
        for u in cal_units
        if u["p_value"] < ALPHA
    ]
    miscalibrated = bool(len(cal_signal) > 0)
    calibration = dict(
        construction=(
            "single unrestricted permutation of the full256 payload "
            "letters drawn from a fresh default_rng(20261130) "
            "(E08/D02 negative-control construction); rows, columns, "
            "row parities and aligned selector kept; the shuffled "
            "payload is then run through the same census machinery "
            "(32 cells, 10000 conditional permutations, one shared "
            "fresh default_rng(20261130) stream)"
        ),
        object="full256 (shuffled)",
        cells=len(cal_units),
        permutations=PERMUTATIONS,
        bonferroni_alpha=ALPHA,
        signal_carrying_cells=cal_signal,
        signal_carrying_count=len(cal_signal),
        criterion="zero signal-carrying cells at alpha = 0.05/64",
        passed=bool(not miscalibrated),
        method_miscalibrated=miscalibrated,
    )

    # If the calibration fails, no signal is claimed: the claimed list
    # is emptied and the verdict records the miscalibration. The raw
    # per-cell records above remain in the report for audit.
    claimed_signal = [] if miscalibrated else list(raw_signal)

    fast_equivalence = dict(
        max_abs_diff_exact_vs_fast=float(max_fast_diff_all),
        tolerance=FAST_TOL,
        passed=bool(max_fast_diff_all < FAST_TOL),
    )

    controls_ok = bool(
        reproduction_ok
        and calibration["passed"]
        and fast_equivalence["passed"]
    )

    if miscalibrated:
        verdict = (
            "MISCALIBRATED: the seeded shuffled payload itself yields "
            f"{len(cal_signal)} signal-carrying cell(s) at alpha = "
            "0.05/64, so NO signal is claimed for any cell of the "
            "real census"
        )
    elif claimed_signal:
        verdict = (
            f"{len(claimed_signal)} of {N_CELLS} cells carry the "
            "order signal at alpha = 0.05/64 (Bonferroni over the "
            "full 64-cell family); all 64 cells are recorded"
        )
    else:
        verdict = (
            f"no cell of the {N_CELLS}-cell column x row-parity grid "
            "carries the order signal at alpha = 0.05/64; the signal "
            "is not localised to any single column x parity cell at "
            "this statistic"
        )

    summary = (
        f"F02 column x row-parity census: cells={len(cells)}/"
        f"{N_CELLS} objects={len(OBJECT_NAMES)} perms/object="
        f"{PERMUTATIONS} seed={SEED} alpha={ALPHA:.8f} "
        f"signal_cells={[(s['object'], s['column'], s['row_parity']) for s in claimed_signal]} "
        f"calibration_signal={len(cal_signal)} "
        f"controls_pass={controls_ok} hits=0"
    )

    report = dict(
        agent="F02",
        experiment="078-parity-residues-2026-11-30",
        script=(
            "experiments/078-parity-residues-2026-11-30/scripts/"
            "f02_column_parity_census.py"
        ),
        summary=summary,
        declared_counts=DECLARED_COUNTS,
        executed_counts=dict(
            cells=len(cells),
            columns=N_COLUMNS,
            row_parities=N_PARITIES,
            objects=len(OBJECT_NAMES),
            cells_per_object=N_COLUMNS * N_PARITIES,
            permutations_per_object=PERMUTATIONS,
            calibration_cells=len(cal_units),
            calibration_permutations=PERMUTATIONS,
            signal_carrying_cells=len(claimed_signal),
        ),
        controls=dict(
            reproduction=dict(
                construction_ok=bool(construction_ok),
                objects=reproduction,
                passed=bool(reproduction_ok),
            ),
            shuffled_calibration=calibration,
            fast_score_equivalence=fast_equivalence,
            all_pass=controls_ok,
        ),
        hits=[],
        family=dict(
            definition=DECLARED_COUNTS["family"],
            size=N_CELLS,
            bonferroni_alpha=ALPHA,
            rule="signal-carrying iff p_value < bonferroni_alpha",
        ),
        seed=SEED,
        null_model=(
            "conditional (072): shuffle letters only within their "
            "aligned B/C/D/E selector class; one shared "
            "default_rng(20261130) stream per object yields all 32 "
            "of that object's cell nulls (D04 pattern)"
        ),
        statistic_source=(
            "table/prepare/score copied verbatim from experiments/"
            "072-prime-bit-selector-2026-10-14/order_audit.py "
            "(numpy only), as in E08/D02; fast_score copied from "
            "experiments/076-order-signal-2026-11-29/scripts/"
            "d04_structure_localisation.py (via E08)"
        ),
        construction=dict(
            payload_matches_order_report=bool(
                built["payload"] == payload
            ),
            selector_matches_order_report=bool(
                built["selector"] == selector
            ),
            masks=(
                "full256: all 256 positions; after_Z: source_pairs "
                ">= 49 (072/D02, 211 positions); indices not reset, "
                "column = original index % 16, row = original "
                "index // 16, parity = row % 2"
            ),
        ),
        objects=objects_out,
        cells=cells,
        raw_signal_carrying_cells=raw_signal,
        signal_carrying_cells=claimed_signal,
        verdict=verdict,
        limitations=(
            "Localisation only: a leave-one-out delta tests how "
            "much of the 072 row statistic a cell's positions carry; "
            "it is not a decoding claim and proposes no decoder, "
            "key material or fitted offset."
        ),
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0 if controls_ok else 1


if __name__ == "__main__":
    sys.exit(main())
