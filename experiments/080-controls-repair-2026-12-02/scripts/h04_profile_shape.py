"""H04 (Batch 008 / Experiment 080): delta-profile shape analysis.

The real payload's row-LOO profile is evidence about the SHAPE of
the real structure. This probe compares four 16-row row-LOO delta
profiles (full256 object, 072 conditional row statistic,
delta_row = S_full - S_without_row):

  REAL         -- read from the committed G06 report
                  (experiments/079-odd-row-stream-2026-11-30/results/
                  g06_row_loo_report.json, rows with object=full256).
  DISTRIBUTED  -- read from the committed G09 report
                  (experiments/079-odd-row-stream-2026-11-30/results/
                  g09_controls_report.json,
                  analyses.planted.row_loo.rows).
  CONCENTRATED -- constructed here, exactly as PROTOCOL H02
                  specifies: rows 5 and 9 (32 positions, increasing
                  index order) receive sorted(bag)[224:256]
                  ascending; all remaining positions receive the
                  remaining 224 letters in one homogeneous shuffle,
                  seed 20261210.
  CELL         -- constructed here, exactly as PROTOCOL H03
                  specifies: column 9 x odd rows (8 positions:
                  25, 57, 89, 121, 153, 185, 217, 249) receive the
                  8 largest letters sorted(bag)[248:256] ascending;
                  all remaining positions receive the remaining 248
                  letters in one homogeneous shuffle, seed 20261210.

CONCENTRATED and CELL profiles are computed here with the G09-pattern
row-LOO census: 10,000 permutations, conditional within-selector-
class null (shuffle letters only within their aligned B/C/D/E class
over the full payload), one shared default_rng(20261201) stream per
census. The statistic / LOO machinery is COPIED (table/prepare/score
verbatim from 072 via G09; fast_score/fast_table from 076 D04 via
G09); no G06/G09 script is imported (CI runs probes in parallel).

PRE-REGISTERED METRICS + VERDICT RULE (agents/H04.md, written BEFORE
this script; binding): for each plant shape P in {distributed,
concentrated, cell} against the REAL 16-delta vector R:
  (i)   Pearson correlation r(R, P) (by hand / numpy, no scipy);
  (ii)  odd/even delta-sum ratio;
  (iii) max-row delta share = max delta / sum of deltas;
  (iv)  Bonferroni-carrying-row count at alpha = 0.05/16 = 0.003125.
P is a MATCH iff (a) r(R, P) is strictly the highest among the three
plant shapes, (b) |carrying_count(P) - carrying_count(real)| <= 1,
and (c) |max_share(P) - max_share(real)| <= 0.05. Otherwise NO_MATCH.
Overall shape_verdict = the matching shape's name, or "NONE".

SCALE CAVEAT: plant full statistics (distributed 1553.9) vs real
415.0 differ in magnitude; all comparison is on NORMALISED SHAPE
(the four metrics above), never on raw magnitudes.

CONTROLS:
  * Reproduction: copied statistic on the real full256 payload
    reproduces 414.9997557997558 within 1e-6.
  * Fast/exact equivalence: max |exact - fast| over every observed
    full and LOO delta in the in-CI censuses < 1e-8.
  * Null-shape control: a shuffled payload (single unrestricted
    permutation of the real payload letters, fresh
    default_rng(20261201), G06 pattern; rows/selector kept) run
    through the same census; its profile and metrics are recorded
    as the null-shape reference. It is NOT a candidate shape.
  * Construction integrity: both plants preserve the real letter
    bag exactly and carry exactly the declared ascending slices at
    exactly the declared positions.

Exit 0 iff the reproduction and fast/exact controls pass; the shape
verdict is an analysis result and does not gate the exit code.
Deterministic; stdlib + numpy only; no scipy/base58/coincurve.
No decoder, no key material, no EC code (hits always []).
Output: experiments/080-controls-repair-2026-12-02/results/
        h04_profile_shape_report.json ; prints one summary line.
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
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/080-...
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
G06_REPORT = (
    ROOT
    / "experiments/079-odd-row-stream-2026-11-30/results/g06_row_loo_report.json"
)
G09_REPORT = (
    ROOT
    / "experiments/079-odd-row-stream-2026-11-30/results/g09_controls_report.json"
)
OUT = EXP_DIR / "results" / "h04_profile_shape_report.json"

PLANT_SEED = 20261210  # construction seed for both plants (H02/H03)
NULL_SEED = 20261201  # G09-pattern census stream + shuffled control
PERMUTATIONS = 10_000
FAST_TOL = 1e-8
FIXTURE_TOL = 1e-6
FIXTURE_EXPECTED = 414.9997557997558  # 072 recorded full256 statistic
N_ROWS = 16
ALPHA = 0.05 / N_ROWS  # 0.003125, Bonferroni over the 16 rows
N_SELECTOR_CLASSES = 4
SELECTOR_SYMBOLS = "BCDE"
ALPHABET_DECLARED = "ABCDEFGHKLMNPQRSTUVWXYZ"

# Pre-registered verdict tolerances (agents/H04.md; binding).
CARRYING_COUNT_TOL = 1
MAX_SHARE_TOL = 0.05

# Plant position sets (H02/H03 specs, fixed in advance).
CONCENTRATED_ROWS = (5, 9)
CONCENTRATED_SLICE = (224, 256)  # sorted(bag)[224:256], 32 letters
CELL_COLUMN = 9
CELL_SLICE = (248, 256)  # sorted(bag)[248:256], 8 largest letters
CELL_POSITIONS = [r * 16 + CELL_COLUMN for r in range(1, 16, 2)]

DECLARED_COUNTS = dict(
    profiles=4,
    rows_per_profile=N_ROWS,
    candidate_shapes=3,
    metrics_per_shape=4,
    in_ci_censuses=3,  # concentrated, cell, shuffled control
    permutations_per_census=PERMUTATIONS,
    plant_seed=PLANT_SEED,
    null_seed=NULL_SEED,
    bonferroni_alpha=ALPHA,
    carrying_count_tolerance=CARRYING_COUNT_TOL,
    max_share_tolerance=MAX_SHARE_TOL,
    address_checks=0,
)

# ---------------------------------------------------------------------------
# Row statistic -- copied VERBATIM from
# experiments/079-odd-row-stream-2026-11-30/scripts/g09_controls.py
# (table/prepare/score themselves copied verbatim from 072
# order_audit.py via 076 D02; fast_score/fast_table from 076 D04 via
# 078 F09). Numpy only.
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
# Row LOO census -- copied from G09 (G06-style, D04 pattern): units
# are the 16 original rows; one shared conditional permutation
# stream (fresh default_rng(NULL_SEED)) yields every row's null.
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
    rng = np.random.default_rng(NULL_SEED)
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
        seed=NULL_SEED,
        null_model=(
            "conditional (072): shuffle letters only within their "
            "aligned B/C/D/E selector class over the full payload; "
            "one shared stream yields all 16 rows (G09 pattern)"
        ),
    )
    return result, float(max_diff)


# ---------------------------------------------------------------------------
# Profile metrics (pre-registered in agents/H04.md).
# ---------------------------------------------------------------------------


def pearson(xs: list[float], ys: list[float]) -> float:
    """Pearson correlation by hand (numpy arithmetic only)."""
    x = np.array(xs, dtype=float)
    y = np.array(ys, dtype=float)
    xc = x - x.mean()
    yc = y - y.mean()
    denom = float(np.sqrt((xc * xc).sum() * (yc * yc).sum()))
    if denom == 0.0:
        return 0.0
    return float((xc * yc).sum() / denom)


def profile_metrics(deltas: list[float], carrying_rows: list[int]) -> dict:
    total = float(sum(deltas))
    odd_sum = float(sum(d for i, d in enumerate(deltas) if i % 2 == 1))
    even_sum = float(sum(d for i, d in enumerate(deltas) if i % 2 == 0))
    max_delta = float(max(deltas))
    return dict(
        delta_sum=total,
        odd_row_delta_sum=odd_sum,
        even_row_delta_sum=even_sum,
        odd_even_delta_sum_ratio=(
            odd_sum / even_sum if even_sum != 0.0 else None
        ),
        max_delta=max_delta,
        max_row=int(deltas.index(max_delta)),
        max_row_delta_share=(max_delta / total if total != 0.0 else None),
        carrying_row_count=len(carrying_rows),
        carrying_rows=list(carrying_rows),
        bonferroni_alpha=ALPHA,
    )


def build_plant(sorted_bag: list[int], plant_positions: list[int],
                slice_lo: int, slice_hi: int) -> tuple[np.ndarray, dict]:
    """H02/H03 construction: declared positions (increasing index
    order) receive sorted(bag)[slice_lo:slice_hi] ascending; every
    remaining position (increasing index order) receives the
    remaining letters in one homogeneous shuffle, fresh
    default_rng(PLANT_SEED). Global bag preserved exactly."""
    slice_vals = list(sorted_bag[slice_lo:slice_hi])
    if len(slice_vals) != len(plant_positions):
        raise SystemExit("H04 FAIL: slice size != plant position count")
    needed = Counter(slice_vals)
    remaining: list[int] = []
    for v in sorted_bag:
        if needed[v] > 0:
            needed[v] -= 1
        else:
            remaining.append(v)
    if len(remaining) != 256 - len(plant_positions):
        raise SystemExit("H04 FAIL: remaining letter count mismatch")
    rng = np.random.default_rng(PLANT_SEED)
    shuffled_remaining = [remaining[int(i)] for i in rng.permutation(len(remaining))]
    plant = np.empty(256, dtype=int)
    plant[plant_positions] = slice_vals
    rest_positions = [i for i in range(256) if i not in set(plant_positions)]
    plant[rest_positions] = shuffled_remaining
    integrity = dict(
        plant_positions=list(plant_positions),
        slice_bounds=[slice_lo, slice_hi],
        slice_is_ascending=bool(slice_vals == sorted(slice_vals)),
        positions_carry_declared_slice=bool(
            [int(v) for v in plant[plant_positions]] == slice_vals
        ),
        remaining_multiset_is_bag_minus_slice=bool(
            Counter(int(v) for v in plant[rest_positions])
            == Counter(remaining)
        ),
    )
    return plant, integrity


# ---------------------------------------------------------------------------
# Main.
# ---------------------------------------------------------------------------


def main() -> int:
    order_doc = json.loads(ORDER_REPORT.read_text())
    payload = order_doc["payload"]
    selector = order_doc["selector"]
    if len(payload) != 256 or len(selector) != 256:
        raise SystemExit("H04 FAIL: order_report payload/selector not 256")

    alphabet = "".join(sorted(set(payload)))
    if alphabet != ALPHABET_DECLARED:
        raise SystemExit("H04 FAIL: payload alphabet != declared alphabet")
    n_letters = len(alphabet)
    vals_all = np.array([alphabet.index(c) for c in payload])
    states_all = np.array([SELECTOR_SYMBOLS.index(c) for c in selector])
    indices = np.arange(256)
    rows_all = indices // 16

    # ---- Control: reproduction of the real full256 statistic -----
    real_statistic = exact_score(vals_all, rows_all, n_letters)
    reproduction_abs_diff = abs(real_statistic - FIXTURE_EXPECTED)
    reproduction_pass = bool(reproduction_abs_diff <= FIXTURE_TOL)

    # ---- REAL profile: committed G06 report (full256 rows) -------
    g06_doc = json.loads(G06_REPORT.read_text())
    real_rows = sorted(
        (r for r in g06_doc["rows"] if r["object"] == "full256"),
        key=lambda r: r["row"],
    )
    if [r["row"] for r in real_rows] != list(range(16)):
        raise SystemExit("H04 FAIL: G06 full256 rows are not rows 0..15")
    real_deltas = [float(r["leave_one_out_delta"]) for r in real_rows]
    real_carrying = [int(r["row"]) for r in real_rows if r["signal_carrying"]]
    real_full_statistic = float(real_rows[0]["observed_full_statistic"])

    # ---- DISTRIBUTED profile: committed G09 report ---------------
    g09_doc = json.loads(G09_REPORT.read_text())
    dist_rows = sorted(
        g09_doc["analyses"]["planted"]["row_loo"]["rows"],
        key=lambda r: r["row"],
    )
    if [r["row"] for r in dist_rows] != list(range(16)):
        raise SystemExit("H04 FAIL: G09 planted rows are not rows 0..15")
    dist_deltas = [float(r["leave_one_out_delta_exact"]) for r in dist_rows]
    dist_carrying = [int(r["row"]) for r in dist_rows if r["signal_carrying"]]
    dist_full_statistic = float(
        g09_doc["analyses"]["planted"]["row_loo"]["full_statistic_exact"]
    )

    # ---- In-CI plants (H02/H03 constructions, seed 20261210) -----
    sorted_bag = sorted(int(v) for v in vals_all)
    concentrated_positions = [
        int(i) for i in indices if (i // 16) in CONCENTRATED_ROWS
    ]
    conc_vals, conc_integrity = build_plant(
        sorted_bag, concentrated_positions, *CONCENTRATED_SLICE
    )
    cell_vals, cell_integrity = build_plant(
        sorted_bag, CELL_POSITIONS, *CELL_SLICE
    )
    conc_text = values_to_text(conc_vals, alphabet)
    cell_text = values_to_text(cell_vals, alphabet)
    bag_preserved = bool(
        Counter(conc_text) == Counter(payload)
        and Counter(cell_text) == Counter(payload)
    )
    construction_integrity_pass = bool(
        bag_preserved
        and conc_integrity["positions_carry_declared_slice"]
        and conc_integrity["slice_is_ascending"]
        and conc_integrity["remaining_multiset_is_bag_minus_slice"]
        and cell_integrity["positions_carry_declared_slice"]
        and cell_integrity["slice_is_ascending"]
        and cell_integrity["remaining_multiset_is_bag_minus_slice"]
    )

    # ---- Null-shape control: shuffled payload (G06 pattern) ------
    shuffle_rng = np.random.default_rng(NULL_SEED)
    shuffled_vals = shuffle_rng.permutation(vals_all)

    # ---- In-CI censuses: concentrated, cell, shuffled ------------
    conc_census, conc_diff = row_loo_census(
        conc_vals, rows_all, states_all, n_letters
    )
    cell_census, cell_diff = row_loo_census(
        cell_vals, rows_all, states_all, n_letters
    )
    shuf_census, shuf_diff = row_loo_census(
        shuffled_vals, rows_all, states_all, n_letters
    )
    max_fast_diff = max(conc_diff, cell_diff, shuf_diff)
    fast_equivalence_pass = bool(max_fast_diff < FAST_TOL)

    def census_profile(census: dict) -> tuple[list[float], list[int]]:
        deltas = [
            float(r["leave_one_out_delta_exact"]) for r in census["rows"]
        ]
        carrying = [
            int(r["row"]) for r in census["rows"] if r["signal_carrying"]
        ]
        return deltas, carrying

    conc_deltas, conc_carrying = census_profile(conc_census)
    cell_deltas, cell_carrying = census_profile(cell_census)
    shuf_deltas, shuf_carrying = census_profile(shuf_census)

    # ---- Profiles + metrics ---------------------------------------
    profiles = {
        "real": dict(
            source=(
                "committed G06 report (079), full256 row-LOO rows"
            ),
            full_statistic=real_full_statistic,
            deltas=real_deltas,
            metrics=profile_metrics(real_deltas, real_carrying),
        ),
        "distributed": dict(
            source=(
                "committed G09 report (079), "
                "analyses.planted.row_loo.rows"
            ),
            full_statistic=dist_full_statistic,
            deltas=dist_deltas,
            metrics=profile_metrics(dist_deltas, dist_carrying),
        ),
        "concentrated": dict(
            source=(
                "constructed in-CI per PROTOCOL H02 (seed 20261210); "
                "G09-pattern census in-CI"
            ),
            full_statistic=conc_census["full_statistic_exact"],
            deltas=conc_deltas,
            metrics=profile_metrics(conc_deltas, conc_carrying),
            census=conc_census,
            payload_sha256=sha256_hex(conc_text.encode("ascii")),
            construction_integrity=conc_integrity,
        ),
        "cell": dict(
            source=(
                "constructed in-CI per PROTOCOL H03 (seed 20261210); "
                "G09-pattern census in-CI"
            ),
            full_statistic=cell_census["full_statistic_exact"],
            deltas=cell_deltas,
            metrics=profile_metrics(cell_deltas, cell_carrying),
            census=cell_census,
            payload_sha256=sha256_hex(cell_text.encode("ascii")),
            construction_integrity=cell_integrity,
        ),
        "shuffled_control": dict(
            source=(
                "null-shape control: single unrestricted permutation "
                "of the real payload letters, fresh "
                "default_rng(20261201) (G06 pattern); NOT a candidate "
                "shape"
            ),
            full_statistic=shuf_census["full_statistic_exact"],
            deltas=shuf_deltas,
            metrics=profile_metrics(shuf_deltas, shuf_carrying),
            census=shuf_census,
            payload_sha256=sha256_hex(
                values_to_text(shuffled_vals, alphabet).encode("ascii")
            ),
        ),
    }

    real_metrics = profiles["real"]["metrics"]
    real_ratio = real_metrics["odd_even_delta_sum_ratio"]
    real_share = real_metrics["max_row_delta_share"]
    real_carry = real_metrics["carrying_row_count"]

    # ---- Per-shape similarity + verdicts (pre-registered rule) ---
    candidate_names = ("distributed", "concentrated", "cell")
    correlations = {
        name: pearson(real_deltas, profiles[name]["deltas"])
        for name in candidate_names
    }
    highest_r = max(correlations.values())
    n_at_highest = sum(1 for v in correlations.values() if v == highest_r)

    shape_results = {}
    matching_shape = None
    for name in candidate_names:
        m = profiles[name]["metrics"]
        share_diff = abs(m["max_row_delta_share"] - real_share)
        carry_diff = abs(m["carrying_row_count"] - real_carry)
        ratio = m["odd_even_delta_sum_ratio"]
        clauses = dict(
            highest_correlation=bool(
                correlations[name] == highest_r and n_at_highest == 1
            ),
            carrying_count_within_tolerance=bool(
                carry_diff <= CARRYING_COUNT_TOL
            ),
            max_share_within_tolerance=bool(share_diff <= MAX_SHARE_TOL),
        )
        is_match = bool(all(clauses.values()))
        if is_match:
            matching_shape = name
        shape_results[name] = dict(
            pearson_r_vs_real=correlations[name],
            odd_even_delta_sum_ratio=ratio,
            odd_even_ratio_abs_diff_vs_real=(
                abs(ratio - real_ratio) if ratio is not None else None
            ),
            max_row_delta_share=m["max_row_delta_share"],
            max_share_abs_diff_vs_real=share_diff,
            carrying_row_count=m["carrying_row_count"],
            carrying_count_abs_diff_vs_real=carry_diff,
            clauses=clauses,
            verdict=("MATCH" if is_match else "NO_MATCH"),
        )

    shape_verdict = matching_shape if matching_shape else "NONE"

    controls_pass = bool(
        reproduction_pass
        and fast_equivalence_pass
        and construction_integrity_pass
    )

    summary = (
        f"H04 profile shape: shape_verdict={shape_verdict} "
        f"r_distributed={correlations['distributed']:.4f} "
        f"r_concentrated={correlations['concentrated']:.4f} "
        f"r_cell={correlations['cell']:.4f} "
        f"carrying real={real_carry} distributed="
        f"{profiles['distributed']['metrics']['carrying_row_count']} "
        f"concentrated="
        f"{profiles['concentrated']['metrics']['carrying_row_count']} "
        f"cell={profiles['cell']['metrics']['carrying_row_count']} "
        f"shuffled_carrying="
        f"{profiles['shuffled_control']['metrics']['carrying_row_count']} "
        f"controls_pass={controls_pass} hits=0"
    )

    report = dict(
        agent="H04",
        experiment="080-controls-repair-2026-12-02",
        script=(
            "experiments/080-controls-repair-2026-12-02/scripts/"
            "h04_profile_shape.py"
        ),
        summary=summary,
        pre_registered_rule=(
            "agents/H04.md (written before this script): a plant "
            "shape MATCHes iff (a) its Pearson correlation with the "
            "real 16-delta vector is strictly the highest among "
            "{distributed, concentrated, cell}, (b) its "
            "Bonferroni-carrying-row count (alpha = 0.003125) is "
            "within 1 of the real count (1), and (c) its max-row "
            "delta share is within 0.05 (absolute) of the real "
            "share. Otherwise NO_MATCH. Overall shape_verdict = "
            "the matching shape or NONE."
        ),
        scale_caveat=(
            "Plant full statistics (distributed 1553.9) vs real "
            "415.0 differ in magnitude; all comparison is on "
            "normalised shape (correlation, odd/even ratio, "
            "max-row share, carrying count), never raw magnitudes. "
            "A MATCH is a statement about profile shape only."
        ),
        declared_counts=DECLARED_COUNTS,
        executed_counts=dict(
            profiles=5,  # real, distributed, concentrated, cell, shuffled
            candidate_shapes=len(candidate_names),
            in_ci_censuses=3,
            permutations_per_census=PERMUTATIONS,
            rows_per_profile=N_ROWS,
            address_checks=0,
        ),
        seeds=dict(plant_seed=PLANT_SEED, null_seed=NULL_SEED),
        construction=dict(
            source=(
                "experiments/072-prime-bit-selector-2026-10-14/"
                "order_report.json (payload as letter bag + aligned "
                "selector only)"
            ),
            payload_sha256=sha256_hex(payload.encode("ascii")),
            selector_sha256=sha256_hex(selector.encode("ascii")),
            alphabet=alphabet,
            alphabet_size=n_letters,
            concentrated=(
                "rows 5 and 9 positions (increasing index order) "
                "receive sorted(bag)[224:256] ascending; remaining "
                "224 positions receive the remaining letters in one "
                "homogeneous default_rng(20261210) shuffle "
                "(PROTOCOL H02)"
            ),
            cell=(
                "column 9 x odd rows positions [25, 57, 89, 121, "
                "153, 185, 217, 249] receive sorted(bag)[248:256] "
                "(8 largest) ascending; remaining 248 positions "
                "receive the remaining letters in one homogeneous "
                "default_rng(20261210) shuffle (PROTOCOL H03)"
            ),
            bag_preserved_for_both_plants=bag_preserved,
        ),
        controls=dict(
            reproduction_real_full256=dict(
                passed=reproduction_pass,
                expected_statistic=FIXTURE_EXPECTED,
                reproduced_statistic=real_statistic,
                abs_diff=reproduction_abs_diff,
                tolerance=FIXTURE_TOL,
            ),
            fast_score_equivalence=dict(
                passed=fast_equivalence_pass,
                max_abs_diff_exact_vs_fast=float(max_fast_diff),
                tolerance=FAST_TOL,
            ),
            construction_integrity=dict(
                passed=construction_integrity_pass,
                bag_preserved_for_both_plants=bag_preserved,
                concentrated=conc_integrity,
                cell=cell_integrity,
            ),
            shuffled_null_shape_control=dict(
                construction=(
                    "single unrestricted permutation of the real "
                    "full256 payload letters, fresh "
                    "default_rng(20261201) (G06 pattern); rows and "
                    "aligned selector kept; same G09-pattern census"
                ),
                full_statistic=shuf_census["full_statistic_exact"],
                deltas=shuf_deltas,
                metrics=profiles["shuffled_control"]["metrics"],
                note=(
                    "null-shape reference only; not a candidate "
                    "shape and takes no part in the verdict"
                ),
            ),
            all_pass=controls_pass,
        ),
        profiles=profiles,
        real_reference_metrics=dict(
            odd_even_delta_sum_ratio=real_ratio,
            max_row_delta_share=real_share,
            carrying_row_count=real_carry,
        ),
        shape_results=shape_results,
        shape_verdict=shape_verdict,
        hits=[],
        limitations=(
            "Shape comparison only: a MATCH/NO_MATCH verdict "
            "describes which plant profile's normalised row-LOO "
            "delta shape the real profile most resembles under "
            "the pre-registered rule; it is not a decoding claim "
            "and proposes no decoder, key material or fitted "
            "offset. The odd/even ratio is reported as context "
            "and is not a MATCH clause."
        ),
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0 if controls_pass else 1


if __name__ == "__main__":
    sys.exit(main())
