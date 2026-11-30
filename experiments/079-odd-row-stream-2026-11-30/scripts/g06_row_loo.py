"""G06 (Batch 007 / Experiment 079): row-level leave-one-out (LOO).

For each row of the full payload, D04-pattern leave-one-out --

    delta_row = S_full - S_without_row

where S is the 072 conditional ROW statistic (Pearson chi-square
over (original row group) x (payload letter); table/prepare/score
copied VERBATIM from experiments/072-prime-bit-selector-2026-10-14/
order_audit.py, exactly as in F02/E08/D02 -- that module imports
scipy and, via 070's probe, base58/coincurve, none of which are CI
dependencies; these three functions need numpy only), and
S_without_row is the same statistic recomputed (own prepare/score
per subset) on the object with that row's positions removed. The
statistic is NOT additively decomposable per row, so LOO deltas are
used, exactly as D04 stated for columns/classes.

OBJECTS AND ROWS:
  full256 -- all 256 positions; rows = original index // 16,
             rows 0..15 (16 rows, 16 positions each).
  after_Z -- 211 positions (source_pairs >= 49, 072/D02 mask;
             indices NOT reset). The rows present within the
             object are the original rows 2..15 (rows 0-1 lie
             entirely before the cut; row 2 contributes 3
             positions, rows 3..15 contribute 16 each) -- 14 rows
             counted within the object. Row parity = original
             row % 2, exactly as in 078.

NULL MODEL (072 conditional model, D04/F02 pattern): letters are
shuffled only within their aligned B/C/D/E selector class (selector
sequence, per-class letter bags and row sizes preserved exactly).
10,000 permutations per object, seed 20261201, ONE shared stream
per object: a fresh numpy default_rng(20261201) at the start of
each object's permutation loop yields the null deltas for all of
that object's rows. Per-row p = (exceedances + 1) /
(permutations + 1), exceedance = perm_delta >= observed_delta -
1e-10 (fast score; equivalence against the exact 072 score is
checked on every observed full and LOO table, tolerance 1e-8,
F02 pattern).

FAMILIES / BONFERRONI (declared in advance in agents/G06.md):
families are per object. full256: alpha = 0.05/16 = 0.003125.
after_Z: alpha = 0.05/14 = 0.0035714285714285716. A row is
signal-carrying iff p < its own object's family alpha. No other
threshold is applied to any row.

PRE-REGISTERED EXPECTATION (written before any results; carried
verbatim in the JSON report):
"PRE-REGISTERED EXPECTATION: odd rows dominate \u2014 the sum of odd-row deltas exceeds the sum of even-row deltas, and the signal-carrying rows (p < family alpha) are odd rows."
Operationalisation (fixed in advance): confirmed for an object iff
(a) sum of odd-row exact deltas > sum of even-row exact deltas,
(b) the object has at least one signal-carrying row, and (c) every
signal-carrying row of the object is an odd row.
expectation_confirmed is true iff confirmed for BOTH objects,
using the claimed (post-calibration) signal lists.

CONTROLS:
  1. Reproduction: the copied statistic on the full objects must
     reproduce 414.9997557997558 (full256) and 350.7997228465978
     (after_Z) within 1e-6 (absolute), and the rebuilt
     payload/selector must equal order_report.json.
  2. Fast/exact score equivalence: max |exact - fast| over every
     observed full and LOO table < 1e-8.
  3. Calibration (negative): a seeded shuffled payload -- a single
     unrestricted permutation of the full256 payload letters drawn
     from a fresh default_rng(20261201) (F02/E08 construction),
     rows/selector kept -- run through the SAME row-LOO machinery
     (16 rows, 10,000 conditional permutations, fresh
     default_rng(20261201)) must yield ZERO signal-carrying rows
     at the full256 family alpha = 0.05/16. If it yields any, the
     report sets claims_suppressed_due_to_miscalibration = true,
     the claimed signal list is emptied, expectation_confirmed is
     forced false, and NO signal is claimed (raw per-row records
     remain recorded for audit).

No decoder is proposed, no key material is derived, no EC math is
performed (hits is always []). No fitted offsets. Deterministic:
seed 20261201 throughout. Stdlib + numpy only.

Output: experiments/079-odd-row-stream-2026-11-30/results/
        g06_row_loo_report.json
Prints exactly one summary line. Run only in CI.
Exit 0 iff all controls pass (F02 pattern); failures are recorded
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
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/079-...
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
PRIMARY_PAGE = ROOT / "raw/web/live/salphaseion/response.bin"
OUT = EXP_DIR / "results" / "g06_row_loo_report.json"

SEED = 20261201
PERMUTATIONS = 10_000
ABS_TOL = 1e-6
FAST_TOL = 1e-8
N_ROW_GROUPS = 16  # original rows 0..15 as statistic groups
ROWS_FULL256 = 16
ROWS_AFTER_Z = 14
N_SELECTOR_CLASSES = 4
SELECTOR_SYMBOLS = "BCDE"
OBJECT_NAMES = ("full256", "after_Z")
ALPHA_FULL256 = 0.05 / ROWS_FULL256  # 0.003125
ALPHA_AFTER_Z = 0.05 / ROWS_AFTER_Z  # 0.0035714285714285716
ALPHAS = {"full256": ALPHA_FULL256, "after_Z": ALPHA_AFTER_Z}
EXPECTED_STATISTICS = {
    "full256": 414.9997557997558,
    "after_Z": 350.7997228465978,
}
PRE_REGISTERED_EXPECTATION = (
    "PRE-REGISTERED EXPECTATION: odd rows dominate \u2014 the sum of "
    "odd-row deltas exceeds the sum of even-row deltas, and the "
    "signal-carrying rows (p < family alpha) are odd rows."
)

DECLARED_COUNTS = dict(
    rows_full256=ROWS_FULL256,
    rows_after_z=ROWS_AFTER_Z,
    rows_total=ROWS_FULL256 + ROWS_AFTER_Z,
    objects=len(OBJECT_NAMES),
    permutations_per_object=PERMUTATIONS,
    calibration_rows=ROWS_FULL256,
    calibration_permutations=PERMUTATIONS,
    bonferroni_alpha_full256=ALPHA_FULL256,
    bonferroni_alpha_after_z=ALPHA_AFTER_Z,
    families=(
        "per object: full256 family = its 16 rows (alpha = 0.05/16 "
        "= 0.003125); after_Z family = the 14 rows present within "
        "the object, original rows 2..15 (alpha = 0.05/14)"
    ),
)

# ---------------------------------------------------------------------------
# Row statistic -- copied VERBATIM from
# experiments/072-prime-bit-selector-2026-10-14/order_audit.py
# (functions table, prepare, score; attribution as in F02/E08/D02).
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
# Input construction -- copied from F02 (stdlib-only re-expression of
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
# d04_structure_localisation.py (via F02/E08). Algebraically identical
# to 072's score: sum (A-E)^2/E = N * sum_{A>0} A^2/(row_sum*col_sum)
# - N, with E = row_sum*col_sum/N. Equivalence against the exact 072
# score is checked on every observed full and LOO table (D04 control).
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
# One object's row LOO: observed LOO deltas (exact + fast) for each of
# its rows (unit = original row value) plus ONE shared conditional
# permutation stream yielding every row's null (D04/F02 pattern).
# ---------------------------------------------------------------------------


def loo_object(vals, rows, sels, n_letters, row_units):
    """Return (full_exact, full_fast, unit_records, max_fast_diff).

    row_units is the sorted list of original row values present in
    the object; unit_records[u] carries observed deltas (exact and
    fast), exceedances, p-value and null moments for row
    row_units[u].
    """
    n_units = len(row_units)
    unit_of_row = {int(r): u for u, r in enumerate(row_units)}
    unit_code = np.array(
        [unit_of_row[int(r)] for r in rows], dtype=np.int64
    )

    full_exact = exact_score(vals, rows, n_letters)
    full_fast = fast_score(
        fast_table(vals, rows, n_letters, N_ROW_GROUPS)
    )
    max_diff = abs(full_exact - full_fast)

    base_obs = (rows * n_letters + vals).astype(np.int64)
    full_tab_obs = np.bincount(
        base_obs, minlength=N_ROW_GROUPS * n_letters
    ).reshape(N_ROW_GROUPS, n_letters).astype(float)
    unit_tabs_obs = np.bincount(
        base_obs * n_units + unit_code,
        minlength=N_ROW_GROUPS * n_letters * n_units,
    ).reshape(N_ROW_GROUPS, n_letters, n_units)

    obs_fast = np.zeros(n_units)
    obs_exact = np.zeros(n_units)
    for u in range(n_units):
        obs_fast[u] = full_fast - fast_score(
            full_tab_obs - unit_tabs_obs[:, :, u]
        )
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
            base, minlength=N_ROW_GROUPS * n_letters
        ).reshape(N_ROW_GROUPS, n_letters).astype(float)
        unit_tabs = np.bincount(
            base * n_units + unit_code,
            minlength=N_ROW_GROUPS * n_letters * n_units,
        ).reshape(N_ROW_GROUPS, n_letters, n_units)
        s_perm = fast_score(full_tab)
        deltas = np.empty(n_units)
        for u in range(n_units):
            deltas[u] = s_perm - fast_score(full_tab - unit_tabs[:, :, u])
        exceed += (deltas >= obs_fast - 1e-10)
        sums += deltas
        squares += deltas * deltas

    units = []
    for u in range(n_units):
        row_value = int(row_units[u])
        p_value = (int(exceed[u]) + 1) / (PERMUTATIONS + 1)
        mean = float(sums[u] / PERMUTATIONS)
        var = max(0.0, float(squares[u] / PERMUTATIONS - mean * mean))
        units.append(
            dict(
                row=row_value,
                parity_index=int(row_value % 2),
                row_parity=("odd" if row_value % 2 == 1 else "even"),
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

    # ---- Row LOO: 16 rows (full256) + 14 rows (after_Z) = 30 -----
    rows_records = []
    raw_signal = []
    objects_out = {}
    odd_even_sums = {}
    expectation_per_object_raw = {}
    max_fast_diff_all = 0.0
    reproduction = []
    reproduction_ok = bool(construction_ok)
    executed_rows = {}
    for name in OBJECT_NAMES:
        mask = masks[name]
        vals = vals_all[mask]
        sels = sels_all[mask]
        indices = original_indices[mask]
        rows = indices // 16
        row_units = sorted(int(r) for r in set(rows.tolist()))
        executed_rows[name] = len(row_units)
        alpha = ALPHAS[name]
        full_exact, full_fast, units, max_diff = loo_object(
            vals, rows, sels, n_letters, row_units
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
            rows_present=row_units,
            rows_count=len(row_units),
            bonferroni_alpha=alpha,
            observed_full_statistic=full_exact,
            payload_sha256=hashlib.sha256(
                "".join(payload[i] for i in indices).encode("ascii")
            ).hexdigest(),
        )
        odd_sum = float(
            sum(
                u["observed_delta_exact"]
                for u in units
                if u["row_parity"] == "odd"
            )
        )
        even_sum = float(
            sum(
                u["observed_delta_exact"]
                for u in units
                if u["row_parity"] == "even"
            )
        )
        odd_even_sums[name] = dict(
            odd_row_delta_sum=odd_sum,
            even_row_delta_sum=even_sum,
            odd_minus_even=odd_sum - even_sum,
            odd_rows=[u["row"] for u in units if u["row_parity"] == "odd"],
            even_rows=[u["row"] for u in units if u["row_parity"] == "even"],
        )
        obj_signal_rows = []
        for unit in units:
            record = dict(
                object=name,
                row=unit["row"],
                parity_index=unit["parity_index"],
                row_parity=unit["row_parity"],
                positions_in_object=unit["positions_in_object"],
                positions_count=unit["positions_in_object"],
                observed_full_statistic=full_exact,
                statistic_without_row=float(
                    full_exact - unit["observed_delta_exact"]
                ),
                leave_one_out_delta=unit["observed_delta_exact"],
                delta=unit["observed_delta_exact"],
                leave_one_out_delta_fast=unit["observed_delta_fast"],
                delta_fraction_of_full=(
                    unit["observed_delta_exact"] / full_exact
                    if full_exact
                    else 0.0
                ),
                exceedances=unit["exceedances"],
                permutations=unit["permutations"],
                p_value=unit["p_value"],
                p=unit["p_value"],
                p_mc_standard_error=unit["p_mc_standard_error"],
                null_delta_mean=unit["null_delta_mean"],
                null_delta_sd=unit["null_delta_sd"],
                bonferroni_alpha=alpha,
                signal_carrying=bool(unit["p_value"] < alpha),
            )
            rows_records.append(record)
            if record["signal_carrying"]:
                obj_signal_rows.append(unit["row"])
                raw_signal.append(
                    dict(
                        object=name,
                        row=unit["row"],
                        row_parity=unit["row_parity"],
                        p_value=unit["p_value"],
                        leave_one_out_delta=unit["observed_delta_exact"],
                        exceedances=unit["exceedances"],
                        positions_in_object=unit["positions_in_object"],
                    )
                )
        expectation_per_object_raw[name] = dict(
            odd_delta_sum_gt_even_delta_sum=bool(odd_sum > even_sum),
            signal_carrying_rows=obj_signal_rows,
            signal_rows_nonempty=bool(len(obj_signal_rows) > 0),
            signal_rows_all_odd=bool(
                all(r % 2 == 1 for r in obj_signal_rows)
            ),
            expectation_confirmed_for_object=bool(
                odd_sum > even_sum
                and len(obj_signal_rows) > 0
                and all(r % 2 == 1 for r in obj_signal_rows)
            ),
        )

    # ---- Control 3: calibration on a seeded shuffled payload -----
    shuffle_rng = np.random.default_rng(SEED)
    shuffled_vals_all = shuffle_rng.permutation(vals_all)
    cal_mask = masks["full256"]
    cal_vals = shuffled_vals_all[cal_mask]
    cal_indices = original_indices[cal_mask]
    cal_rows = cal_indices // 16
    cal_row_units = sorted(int(r) for r in set(cal_rows.tolist()))
    _, _, cal_units, cal_max_diff = loo_object(
        cal_vals, cal_rows, sels_all[cal_mask], n_letters,
        cal_row_units,
    )
    max_fast_diff_all = max(max_fast_diff_all, cal_max_diff)
    cal_signal = [
        dict(
            row=u["row"],
            row_parity=u["row_parity"],
            p_value=u["p_value"],
            exceedances=u["exceedances"],
        )
        for u in cal_units
        if u["p_value"] < ALPHA_FULL256
    ]
    miscalibrated = bool(len(cal_signal) > 0)
    calibration = dict(
        construction=(
            "single unrestricted permutation of the full256 payload "
            "letters drawn from a fresh default_rng(20261201) "
            "(F02/E08 negative-control construction); rows and "
            "aligned selector kept; the shuffled payload is then "
            "run through the same row-LOO machinery (16 rows, "
            "10000 conditional permutations, one shared fresh "
            "default_rng(20261201) stream)"
        ),
        object="full256 (shuffled)",
        rows=len(cal_units),
        permutations=PERMUTATIONS,
        bonferroni_alpha=ALPHA_FULL256,
        signal_carrying_rows=cal_signal,
        signal_carrying_count=len(cal_signal),
        criterion=(
            "zero signal-carrying rows at alpha = 0.05/16 = 0.003125"
        ),
        passed=bool(not miscalibrated),
        method_miscalibrated=miscalibrated,
    )

    # If the calibration fails, no signal is claimed: the claimed
    # list is emptied, claims_suppressed_due_to_miscalibration is
    # set, and expectation_confirmed is forced false. The raw
    # per-row records above remain in the report for audit.
    claimed_signal = [] if miscalibrated else list(raw_signal)
    claims_suppressed = bool(miscalibrated)

    if miscalibrated:
        expectation_confirmed = False
    else:
        expectation_confirmed = bool(
            all(
                expectation_per_object_raw[name][
                    "expectation_confirmed_for_object"
                ]
                for name in OBJECT_NAMES
            )
        )
    expectation_confirmed_raw = bool(
        all(
            expectation_per_object_raw[name][
                "expectation_confirmed_for_object"
            ]
            for name in OBJECT_NAMES
        )
    )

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
            "MISCALIBRATED: the seeded shuffled payload itself "
            f"yields {len(cal_signal)} signal-carrying row(s) at "
            "alpha = 0.05/16, so NO signal is claimed for any row "
            "of the real LOO tables and the pre-registered "
            "expectation is recorded as NOT confirmed "
            "(claims_suppressed_due_to_miscalibration = true)"
        )
    elif expectation_confirmed:
        verdict = (
            "pre-registered expectation CONFIRMED: in both objects "
            "the sum of odd-row deltas exceeds the sum of even-row "
            "deltas and every signal-carrying row is an odd row"
        )
    else:
        verdict = (
            "pre-registered expectation NOT confirmed: at least one "
            "object fails odd-sum dominance, has no signal-carrying "
            "row, or has an even signal-carrying row (see "
            "expectation_per_object for the components)"
        )

    summary = (
        f"G06 row LOO: rows_full256={executed_rows['full256']}/"
        f"{ROWS_FULL256} rows_after_z={executed_rows['after_Z']}/"
        f"{ROWS_AFTER_Z} objects={len(OBJECT_NAMES)} perms/object="
        f"{PERMUTATIONS} seed={SEED} alpha_full256="
        f"{ALPHA_FULL256:.8f} alpha_after_z={ALPHA_AFTER_Z:.8f} "
        f"signal_rows={[(s['object'], s['row']) for s in claimed_signal]} "
        f"expectation_confirmed={expectation_confirmed} "
        f"calibration_signal={len(cal_signal)} "
        f"claims_suppressed_due_to_miscalibration={claims_suppressed} "
        f"controls_pass={controls_ok} hits=0"
    )

    report = dict(
        agent="G06",
        experiment="079-odd-row-stream-2026-11-30",
        script=(
            "experiments/079-odd-row-stream-2026-11-30/scripts/"
            "g06_row_loo.py"
        ),
        summary=summary,
        pre_registered_expectation=PRE_REGISTERED_EXPECTATION,
        declared_counts=DECLARED_COUNTS,
        executed_counts=dict(
            rows_full256=executed_rows["full256"],
            rows_after_z=executed_rows["after_Z"],
            rows_total=len(rows_records),
            objects=len(OBJECT_NAMES),
            permutations_per_object=PERMUTATIONS,
            calibration_rows=len(cal_units),
            calibration_permutations=PERMUTATIONS,
            signal_carrying_rows=len(claimed_signal),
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
            definition=DECLARED_COUNTS["families"],
            bonferroni_alpha_full256=ALPHA_FULL256,
            bonferroni_alpha_after_z=ALPHA_AFTER_Z,
            rule=(
                "signal-carrying iff p_value < the row's own "
                "object's bonferroni_alpha"
            ),
        ),
        seed=SEED,
        null_model=(
            "conditional (072): shuffle letters only within their "
            "aligned B/C/D/E selector class; one shared "
            "default_rng(20261201) stream per object yields all of "
            "that object's row nulls (D04/F02 pattern)"
        ),
        statistic_source=(
            "table/prepare/score copied verbatim from experiments/"
            "072-prime-bit-selector-2026-10-14/order_audit.py "
            "(numpy only), as in F02/E08/D02; fast_score copied "
            "from experiments/076-order-signal-2026-11-29/scripts/"
            "d04_structure_localisation.py (via F02/E08)"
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
                "row = original index // 16, parity = row % 2; "
                "after_Z rows present within the object are the "
                "original rows 2..15 (14 rows)"
            ),
        ),
        objects=objects_out,
        rows=rows_records,
        odd_even_delta_sums=odd_even_sums,
        raw_signal_carrying_rows=raw_signal,
        signal_carrying_rows=claimed_signal,
        claims_suppressed_due_to_miscalibration=claims_suppressed,
        expectation_per_object=expectation_per_object_raw,
        expectation_confirmed_raw=expectation_confirmed_raw,
        expectation_confirmed=expectation_confirmed,
        verdict=verdict,
        limitations=(
            "Localisation only: a leave-one-out delta tests how "
            "much of the 072 row statistic a row's positions carry; "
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
