"""H02 G09 repair I (Batch 008 / Experiment 080): concentrated
planted odd-row structure in a synthetic payload.

Purpose: the 079 G09 plant FAILED its P2 assertion because it was
DISTRIBUTED -- the 128 largest letters ascending across all 8 odd
rows; row-LOO flagged all 16 rows while both negative controls
flagged none. Row-LOO localises only CONCENTRATED structure. This
probe re-runs the G09 family with a concentrated plant for which
the assertions are satisfiable: exactly rows 5 and 9 (two odd
rows) carry the plant; every other position is homogeneous fill.
The parity machinery -- G01's odd/even-row STREAM statistic under
the conditional null and G06's row-level leave-one-row-out (LOO)
localisation (D04 pattern) -- must localise the plant to rows
{5, 9} exactly, and must localise nowhere on (a) a
within-selector-class shuffled version of the same payload and
(b) an unplanted random-bag payload. This probe implements both
machineries SELF-CONTAINED (copied code); it does NOT import
079's G09 script (parallel batch; CI runs all probes
concurrently).

STATISTIC: the 072 conditional row statistic (table/prepare/score
copied verbatim from experiments/079-odd-row-stream-2026-11-30/
scripts/g09_controls.py, which copied them verbatim from
experiments/076-order-signal-2026-11-29/scripts/
d02_order_statistics.py, itself verbatim from experiments/
072-prime-bit-selector-2026-10-14/order_audit.py);
fast_score/fast_table/exact_score likewise via 079 G09. Numpy
only.

STREAM TEST (G01-style): for a payload, the odd-row stream is its
128 odd-row letters in index order (groups = original rows
1,3,...,15; indices never reset), the even-row stream likewise
(rows 0,2,...,14). Statistic = 072 score of the stream. Null =
conditional (072): letters shuffled only within their aligned
B/C/D/E selector class WITHIN the stream; 10,000 permutations,
fresh default_rng(20261210) stream per test; p = (exceedances+1)
/ (10000+1), exceedance = perm statistic >= observed - 1e-10. A
stream is flagged iff p < 0.01.

ROW LOO (G06-style, D04 pattern): on the full 256 payload,
delta_row = S_full - S_without_row (S recomputed on the payload
with that row's 16 positions removed). Null = conditional
permutation on the full payload (shuffle within selector class),
10,000 permutations, ONE shared fresh default_rng(20261210)
stream yielding all 16 rows' nulls (F09 pattern; fast score,
exact/fast equivalence checked on every observed table, C1).
Family threshold stated in advance (agents/H02.md): alpha =
0.05/16 = 0.003125 (Bonferroni over the 16 rows); a row is
signal-carrying iff p_row < alpha. Chance expectation: 0.05
false-positive rows per census under the null.

SYNTHETIC PAYLOADS (parameters FIXED IN ADVANCE and recorded in
agents/H02.md BEFORE this script was written; binding):
  * Base: the REAL full256 letter bag (payload of
    experiments/072-prime-bit-selector-2026-10-14/order_report.json;
    alphabet ABCDEFGHKLMNPQRSTUVWXYZ, 23 letters) shuffled by
    numpy.random.default_rng(20261210).permutation, with the
    REAL aligned selector kept (G09 pattern).
  * Plant (concentrated): exactly rows 5 and 9 (two odd rows)
    receive the largest bag letters in ascending order: the 32
    planted positions (indices 80-95 for row 5, then 144-159 for
    row 9), in increasing index order, receive sorted(bag)
    [224:256] distributed across rows 5 then 9 in increasing
    index order (row 5 the first 16 letters of the slice, row 9
    the next 16). ALL other positions (224, including the other
    6 odd rows) receive the remaining 224 letters in the order
    they appear in the seeded base shuffle after stable removal
    of one instance of each planted letter (homogeneous fill --
    no second structure). The global letter bag is preserved
    exactly; the selector is unchanged; no position outside
    rows 5 and 9 is a plant position.
  * N1 payload: the planted payload with its letters shuffled
    within selector class (one fresh default_rng(20261210)
    stream, classes in B/C/D/E order, positions increasing).
  * N2 payload: the real letter bag shuffled by
    numpy.random.default_rng(20261211).permutation (different
    seed, stated in advance), real selector kept. Its nulls use
    fresh default_rng(20261210) streams, like every null here.

ASSERTIONS (each recorded pass/fail; exit 1 if any fails):
  FIXTURE the copied 072 statistic on the real full256 payload
     reproduces 414.9997557997558 within 1e-6.
  P1' the stream test on the planted rows' parity stream
     behaves as recorded in agents/H02.md: the planted payload's
     odd-row stream is flagged (p < 0.01) and its even-row
     stream is NOT flagged (p >= 0.01).
  P2' row-LOO on the planted payload yields signal-carrying
     rows == {5, 9} EXACTLY (alpha = 0.05/16).
  N1 the within-class shuffled payload localises nowhere: no
     stream flagged at 0.01, 0 signal-carrying rows.
  N2 the unplanted random-bag payload localises nowhere: no
     stream flagged at 0.01, 0 signal-carrying rows.
  C0 statistic fixture: copied 072 score on a perfectly
     associated 2x2 table (values [0,0,1,1], groups [0,0,1,1])
     == 4.0 exactly.
  C1 fast/exact equivalence: max |exact - fast| over every
     observed full and LOO delta in all three LOO censuses
     < 1e-8.
  C2 construction integrity: every construction preserves the
     real letter bag exactly (N1 also preserves each selector
     class's letter bag); planted positions carry exactly the
     declared slice sorted(bag)[224:256] ascending; the 224
     non-planted positions carry exactly the remaining letters
     in seeded base-shuffle order after stable removal of the
     slice (so the non-planted odd rows are homogeneous fill).

Deterministic: seed 20261210 throughout (N2 base shuffle
20261211, pre-declared). Stdlib + numpy only. No decoder, no key
material, no EC derivation (hits always []).
Output: experiments/080-controls-repair-2026-12-02/results/
        h02_concentrated_plant_report.json ; prints exactly one
        summary line.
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
OUT = EXP_DIR / "results" / "h02_concentrated_plant_report.json"

SEED = 20261210
N2_SEED = 20261211
PERMUTATIONS = 10_000
FAST_TOL = 1e-8
FIXTURE_TOL = 1e-6
FIXTURE_EXPECTED = 414.9997557997558  # 072 recorded full256 row statistic
N_ROWS = 16
ROW_SIZE = 16
N_STREAMS = 2
STREAM_FLAG_P = 0.01
ALPHA = 0.05 / N_ROWS  # 0.003125, Bonferroni over the 16 LOO rows
EXPECTED_FALSE_POSITIVE_ROWS = N_ROWS * ALPHA  # 0.05 per census
N_SELECTOR_CLASSES = 4
SELECTOR_SYMBOLS = "BCDE"
PLANTED_ROWS = [5, 9]  # exactly two odd rows, fixed in advance
PLANTED_SIZE = 32  # 2 rows x 16 positions; slice sorted(bag)[224:256]

DECLARED_COUNTS = dict(
    payloads=3,
    stream_tests=3 * N_STREAMS,
    permutations_per_stream_test=PERMUTATIONS,
    loo_censuses=3,
    rows_per_census=N_ROWS,
    row_tests=3 * N_ROWS,
    permutations_per_loo_census=PERMUTATIONS,
    total_permutations=3 * N_STREAMS * PERMUTATIONS + 3 * PERMUTATIONS,
    planted_rows=len(PLANTED_ROWS),
    planted_positions=PLANTED_SIZE,
    planted_letters=PLANTED_SIZE,
    payload_length=256,
    selector_classes=N_SELECTOR_CLASSES,
    assertions=4,
    fixture_reproductions=1,
    machinery_controls=3,
    address_checks=0,
    stream_flag_threshold=STREAM_FLAG_P,
    bonferroni_alpha=ALPHA,
    expected_false_positive_rows_per_census=EXPECTED_FALSE_POSITIVE_ROWS,
)

# ---------------------------------------------------------------------------
# Row statistic -- copied VERBATIM from
# experiments/079-odd-row-stream-2026-11-30/scripts/g09_controls.py
# (table/prepare/score, themselves copied verbatim from
# experiments/076-order-signal-2026-11-29/scripts/
# d02_order_statistics.py, verbatim from 072 order_audit.py);
# fast_score/fast_table from 076 D04 via 078 F09 / 079 G09.
# Numpy only.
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
# Stream test (G01-style, self-contained): 072 statistic of one
# parity stream under the conditional null (shuffle within the
# stream's aligned selector classes; fresh default_rng(SEED) per
# test; the prepared expected table is invariant under these
# permutations, mirroring 072/D02). Copied from 079 G09.
# ---------------------------------------------------------------------------


def stream_test(values: np.ndarray, rows: np.ndarray,
                states: np.ndarray, n_letters: int) -> dict:
    observed = exact_score(values, rows, n_letters)
    prepared = prepare(values, rows, n_letters)
    class_positions = [
        np.flatnonzero(states == k) for k in range(N_SELECTOR_CLASSES)
    ]
    class_positions = [p for p in class_positions if len(p)]
    rng = np.random.default_rng(SEED)
    exceedances = 0
    total = 0.0
    total_sq = 0.0
    for _ in range(PERMUTATIONS):
        shuffled = values.copy()
        for positions in class_positions:
            shuffled[positions] = rng.permutation(values[positions])
        statistic = score(shuffled, rows, n_letters, prepared)
        exceedances += statistic >= observed - 1e-10
        total += statistic
        total_sq += statistic * statistic
    mean = total / PERMUTATIONS
    sd = float(np.sqrt(max(0.0, total_sq / PERMUTATIONS - mean * mean)))
    p_value = (int(exceedances) + 1) / (PERMUTATIONS + 1)
    return dict(
        size=int(len(values)),
        statistic=observed,
        null_mean=float(mean),
        null_sd=sd,
        exceedances=int(exceedances),
        permutations=PERMUTATIONS,
        p_value=p_value,
        seed=SEED,
        flag_threshold=STREAM_FLAG_P,
        flagged=bool(p_value < STREAM_FLAG_P),
        null_model=(
            "conditional (072): shuffle letters only within their "
            "aligned B/C/D/E selector class within the stream; "
            "fresh default_rng(20261210) stream for this test"
        ),
    )


def parity_streams(values: np.ndarray, rows_all: np.ndarray,
                   states_all: np.ndarray, n_letters: int) -> dict:
    streams = {}
    for parity, label in ((1, "odd"), (0, "even")):
        mask = (rows_all % 2) == parity
        streams[label] = stream_test(
            values[mask], rows_all[mask], states_all[mask], n_letters
        )
        streams[label]["rows"] = sorted(
            int(r) for r in set(rows_all[mask].tolist())
        )
        streams[label]["positions"] = [
            int(i) for i in np.flatnonzero(mask)
        ]
    return streams


# ---------------------------------------------------------------------------
# Row LOO census (G06-style, D04 pattern, self-contained): units are
# the 16 original rows (code = row). One shared conditional
# permutation stream (fresh default_rng(SEED)) yields every row's
# null (F09 pattern, vectorised over the 16 units per permutation).
# Copied from 079 G09.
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
        seed=SEED,
        null_model=(
            "conditional (072): shuffle letters only within their "
            "aligned B/C/D/E selector class over the full payload; "
            "one shared stream yields all 16 rows (F09 pattern)"
        ),
    )
    return result, float(max_diff)


def analyse_payload(values: np.ndarray, rows_all: np.ndarray,
                    states_all: np.ndarray,
                    n_letters: int) -> tuple[dict, float]:
    streams = parity_streams(values, rows_all, states_all, n_letters)
    loo, max_diff = row_loo_census(values, rows_all, states_all, n_letters)
    return dict(streams=streams, row_loo=loo), max_diff


def localises_nowhere(analysis: dict) -> bool:
    return bool(
        not analysis["streams"]["odd"]["flagged"]
        and not analysis["streams"]["even"]["flagged"]
        and analysis["row_loo"]["n_signal_carrying"] == 0
    )


# ---------------------------------------------------------------------------
# Main control run.
# ---------------------------------------------------------------------------


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    payload = report_doc["payload"]
    selector = report_doc["selector"]
    if len(payload) != 256 or len(selector) != 256:
        raise SystemExit("H02 FAIL: order_report payload/selector not 256")

    alphabet = "".join(sorted(set(payload)))
    n_letters = len(alphabet)
    vals_all = np.array([alphabet.index(c) for c in payload])
    states_all = np.array([SELECTOR_SYMBOLS.index(c) for c in selector])
    indices = np.arange(256)
    rows_all = indices // 16

    # ---- Fixture: reproduction of the real full256 statistic ----
    real_statistic = exact_score(vals_all, rows_all, n_letters)
    fixture_abs_diff = abs(real_statistic - FIXTURE_EXPECTED)
    fixture_pass = bool(fixture_abs_diff <= FIXTURE_TOL)

    # ---- C0: statistic fixture (F09 pattern) ---------------------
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

    # ---- Plant (parameters pre-registered in agents/H02.md):
    # ---- exactly rows 5 and 9 receive the 32 largest bag letters
    # ---- in ascending order (sorted(bag)[224:256], distributed
    # ---- across rows 5 then 9 in increasing index order); ALL
    # ---- other positions receive the remaining 224 letters in
    # ---- base-shuffle order after stable removal of the slice
    # ---- (homogeneous fill -- no second structure).
    plant_positions = [
        int(i) for i in indices if (i // 16) in PLANTED_ROWS
    ]
    nonplant_positions = [
        int(i) for i in indices if (i // 16) not in PLANTED_ROWS
    ]
    nonplant_odd_positions = [
        i for i in nonplant_positions if (i // 16) % 2 == 1
    ]
    if len(plant_positions) != PLANTED_SIZE or len(nonplant_positions) != 224:
        raise SystemExit("H02 FAIL: plant/non-plant position counts are not 32/224")
    if plant_positions != list(range(80, 96)) + list(range(144, 160)):
        raise SystemExit("H02 FAIL: plant positions are not rows 5 and 9")
    plant_vals = sorted(int(v) for v in vals_all)[256 - PLANTED_SIZE:]
    plant_letters = "".join(alphabet[v] for v in plant_vals)
    plant_counts = dict(sorted(Counter(plant_letters).items()))

    needed = Counter(plant_vals)
    remaining: list[int] = []
    for v in (int(x) for x in base_vals):
        if needed[v] > 0:
            needed[v] -= 1
        else:
            remaining.append(v)
    if len(remaining) != 256 - PLANTED_SIZE:
        raise SystemExit("H02 FAIL: remaining letter count is not 224")
    planted_vals = np.empty(256, dtype=int)
    planted_vals[plant_positions] = plant_vals
    planted_vals[nonplant_positions] = remaining
    planted_text = values_to_text(planted_vals, alphabet)

    # ---- N1 payload: planted payload, letters shuffled within
    # ---- selector class (fresh default_rng(SEED), B/C/D/E order).
    n1_vals = planted_vals.copy()
    n1_rng = np.random.default_rng(SEED)
    for k in range(N_SELECTOR_CLASSES):
        positions = np.flatnonzero(states_all == k)
        n1_vals[positions] = n1_rng.permutation(planted_vals[positions])
    n1_text = values_to_text(n1_vals, alphabet)
    n1_preserves_bag = bool(Counter(n1_text) == Counter(payload))
    n1_preserves_class_bags = bool(all(
        Counter(
            int(v) for v in n1_vals[states_all == k]
        ) == Counter(
            int(v) for v in planted_vals[states_all == k]
        )
        for k in range(N_SELECTOR_CLASSES)
    ))

    # ---- N2 payload: unplanted random-bag payload, different seed.
    n2_rng = np.random.default_rng(N2_SEED)
    n2_vals = vals_all[n2_rng.permutation(256)]
    n2_text = values_to_text(n2_vals, alphabet)
    n2_preserves_bag = bool(Counter(n2_text) == Counter(payload))

    # ---- C2: construction integrity ------------------------------
    nonplant_sequence_is_remaining = bool(
        [int(v) for v in planted_vals[nonplant_positions]] == remaining
    )
    c2_pass = bool(
        base_preserves_bag
        and Counter(planted_text) == Counter(payload)
        and [int(v) for v in planted_vals[plant_positions]] == plant_vals
        and plant_vals == sorted(plant_vals)
        and Counter(int(v) for v in planted_vals[nonplant_positions])
        == Counter(remaining)
        and nonplant_sequence_is_remaining
        and n1_preserves_bag
        and n1_preserves_class_bags
        and n2_preserves_bag
    )

    # ---- Analyses: planted (P1'/P2'), N1, N2 ----------------------
    planted_analysis, diff_planted = analyse_payload(
        planted_vals, rows_all, states_all, n_letters
    )
    n1_analysis, diff_n1 = analyse_payload(
        n1_vals, rows_all, states_all, n_letters
    )
    n2_analysis, diff_n2 = analyse_payload(
        n2_vals, rows_all, states_all, n_letters
    )
    max_diff = max(diff_planted, diff_n1, diff_n2)
    c1_pass = bool(max_diff < FAST_TOL)

    # ---- Assertions ------------------------------------------------
    p1_pass = bool(
        planted_analysis["streams"]["odd"]["flagged"]
        and not planted_analysis["streams"]["even"]["flagged"]
    )
    planted_signal_rows = [
        r["row"] for r in planted_analysis["row_loo"]["signal_carrying_rows"]
    ]
    p2_pass = bool(planted_signal_rows == PLANTED_ROWS)
    n1_pass = bool(localises_nowhere(n1_analysis))
    n2_pass = bool(localises_nowhere(n2_analysis))

    assertions = {
        "P1_prime_planted_odd_stream_flagged_even_clean": {
            "pass": p1_pass,
            "expectation_recorded_in_advance": (
                "planted rows 5 and 9 are both odd, so the plant "
                "lives entirely inside the odd-row parity stream: "
                "odd stream flagged (p < 0.01), even stream (pure "
                "homogeneous fill) NOT flagged (p >= 0.01)"
            ),
            "odd_stream": {
                "p_value": planted_analysis["streams"]["odd"]["p_value"],
                "exceedances": planted_analysis["streams"]["odd"][
                    "exceedances"
                ],
                "statistic": planted_analysis["streams"]["odd"][
                    "statistic"
                ],
                "flagged": planted_analysis["streams"]["odd"]["flagged"],
            },
            "even_stream": {
                "p_value": planted_analysis["streams"]["even"]["p_value"],
                "exceedances": planted_analysis["streams"]["even"][
                    "exceedances"
                ],
                "statistic": planted_analysis["streams"]["even"][
                    "statistic"
                ],
                "flagged": planted_analysis["streams"]["even"]["flagged"],
            },
            "flag_threshold": STREAM_FLAG_P,
        },
        "P2_prime_planted_loo_rows_exactly_5_9": {
            "pass": p2_pass,
            "signal_carrying_rows": planted_signal_rows,
            "expected_signal_carrying_rows": PLANTED_ROWS,
            "signal_carrying_row_records": planted_analysis["row_loo"][
                "signal_carrying_rows"
            ],
            "unexpected_signal_carrying_rows": [
                r for r in planted_signal_rows if r not in PLANTED_ROWS
            ],
            "missing_signal_carrying_rows": [
                r for r in PLANTED_ROWS if r not in planted_signal_rows
            ],
            "expected_false_positive_rows_per_census":
                EXPECTED_FALSE_POSITIVE_ROWS,
            "alpha": ALPHA,
        },
        "N1_within_class_shuffled_localises_nowhere": {
            "pass": n1_pass,
            "odd_stream_flagged": n1_analysis["streams"]["odd"]["flagged"],
            "odd_stream_p_value": n1_analysis["streams"]["odd"]["p_value"],
            "even_stream_flagged": n1_analysis["streams"]["even"]["flagged"],
            "even_stream_p_value": n1_analysis["streams"]["even"]["p_value"],
            "n_signal_carrying_rows": n1_analysis["row_loo"][
                "n_signal_carrying"
            ],
            "signal_carrying_rows": n1_analysis["row_loo"][
                "signal_carrying_rows"
            ],
        },
        "N2_unplanted_random_localises_nowhere": {
            "pass": n2_pass,
            "seed": N2_SEED,
            "odd_stream_flagged": n2_analysis["streams"]["odd"]["flagged"],
            "odd_stream_p_value": n2_analysis["streams"]["odd"]["p_value"],
            "even_stream_flagged": n2_analysis["streams"]["even"]["flagged"],
            "even_stream_p_value": n2_analysis["streams"]["even"]["p_value"],
            "n_signal_carrying_rows": n2_analysis["row_loo"][
                "n_signal_carrying"
            ],
            "signal_carrying_rows": n2_analysis["row_loo"][
                "signal_carrying_rows"
            ],
        },
    }
    controls = {
        "fixture_reproduction_real_full256": {
            "pass": fixture_pass,
            "recorded_statistic": FIXTURE_EXPECTED,
            "reproduced_statistic": real_statistic,
            "abs_diff": fixture_abs_diff,
            "tolerance": FIXTURE_TOL,
        },
        "assertions": assertions,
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
            "planted_positions_carry_declared_slice": bool(
                [int(v) for v in planted_vals[plant_positions]] == plant_vals
            ),
            "plant_slice_is_ascending": bool(plant_vals == sorted(plant_vals)),
            "nonplanted_positions_multiset_is_shuffle_minus_slice": bool(
                Counter(int(v) for v in planted_vals[nonplant_positions])
                == Counter(remaining)
            ),
            "nonplanted_positions_carry_remaining_in_shuffle_order":
                nonplant_sequence_is_remaining,
            "nonplanted_odd_rows_homogeneous_fill": bool(
                nonplant_sequence_is_remaining
                and all(
                    i in nonplant_positions for i in nonplant_odd_positions
                )
                and len(nonplant_odd_positions) == 6 * ROW_SIZE
            ),
            "n1_shuffle_preserves_bag": n1_preserves_bag,
            "n1_shuffle_preserves_class_bags": n1_preserves_class_bags,
            "n2_shuffle_preserves_bag": n2_preserves_bag,
        },
    }
    all_pass = bool(
        fixture_pass and p1_pass and p2_pass and n1_pass and n2_pass
        and c0_pass and c1_pass and c2_pass
    )
    controls["all_pass"] = all_pass

    summary = (
        f"H02 concentrated plant: fixture={fixture_pass} P1={p1_pass} "
        f"P2={p2_pass} N1={n1_pass} N2={n2_pass} C0={c0_pass} "
        f"C1={c1_pass} C2={c2_pass} all_pass={all_pass} hits=0"
    )

    report = {
        "agent": "H02",
        "experiment": "080-controls-repair-2026-12-02",
        "script": (
            "experiments/080-controls-repair-2026-12-02/scripts/"
            "h02_concentrated_plant.py"
        ),
        "summary": summary,
        "seed": SEED,
        "n2_seed": N2_SEED,
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": dict(
            payloads=3,
            stream_tests=6,
            permutations_per_stream_test=PERMUTATIONS,
            loo_censuses=3,
            rows_per_census=N_ROWS,
            row_tests=3 * N_ROWS,
            permutations_per_loo_census=PERMUTATIONS,
            total_permutations=(
                3 * N_STREAMS * PERMUTATIONS + 3 * PERMUTATIONS
            ),
            planted_rows=len(PLANTED_ROWS),
            planted_positions=len(plant_positions),
            planted_letters=len(plant_vals),
            assertions=4,
            fixture_reproductions=1,
            machinery_controls=3,
            address_checks=0,
        ),
        "planted_parameters": dict(
            planted_rows=PLANTED_ROWS,
            row_parity="odd",
            plant_positions=plant_positions,
            plant_form=(
                "exactly rows 5 and 9 (two odd rows) receive the "
                "largest bag letters in ascending order: the 32 "
                "planted positions (indices 80-95 for row 5, then "
                "144-159 for row 9), in increasing index order, "
                "receive sorted(bag)[224:256] distributed across "
                "rows 5 then 9 in increasing index order (row 5 "
                "the first 16 letters of the slice, row 9 the "
                "next 16); ALL other positions (224, including "
                "the other 6 odd rows) receive the remaining 224 "
                "letters in seeded base-shuffle order after "
                "stable removal of one instance of each planted "
                "letter (homogeneous fill -- no second "
                "structure); global letter bag preserved "
                "exactly; selector unchanged; no position "
                "outside rows 5 and 9 is a plant position"
            ),
            plant_letter_counts=plant_counts,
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
                "default_rng(20261210).permutation; real selector "
                "kept aligned (G09 pattern)"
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
        ),
        "statistic_source": (
            "table/prepare/score/fast_score/fast_table/exact_score "
            "and the stream_test / row_loo_census patterns copied "
            "from experiments/079-odd-row-stream-2026-11-30/"
            "scripts/g09_controls.py (statistic verbatim from 076 "
            "D02 / 072 order_audit.py; fast machinery from 076 D04 "
            "via 078 F09); the 079 script is NOT imported "
            "(parallel batch) -- both machineries are "
            "re-implemented self-contained in this script"
        ),
        "machinery": dict(
            stream_test=(
                "072 score of each 128-letter parity stream "
                "(groups = original rows, indices never reset) "
                "under the conditional null: shuffle within the "
                "stream's aligned selector classes, 10000 "
                "permutations, fresh default_rng(20261210) per "
                "test; flagged iff p < 0.01"
            ),
            row_loo=(
                "D04-pattern leave-one-row-out deltas of the 072 "
                "statistic on the full payload, conditional null "
                "over the full payload, 10000 permutations, one "
                "shared stream per census; signal-carrying iff "
                "p < 0.05/16"
            ),
        ),
        "controls": controls,
        "analyses": dict(
            planted=planted_analysis,
            n1_within_class_shuffled=n1_analysis,
            n2_unplanted_random=n2_analysis,
        ),
        "planted_per_row_delta_table": planted_analysis["row_loo"]["rows"],
        "hits": [],
        "all_pass": all_pass,
        "limitations": (
            "Control only: validates that the odd/even stream "
            "statistic and the row-LOO localisation recover a "
            "CONCENTRATED planted structure (rows 5 and 9) in "
            "synthetic data and stay clean on shuffled/unplanted "
            "payloads. It says nothing about the real payload's "
            "streams or rows. The full per-row delta table of "
            "the planted payload is recorded at top level "
            "(planted_per_row_delta_table) and under "
            "analyses.planted.row_loo.rows for H04's "
            "profile-shape comparison."
        ),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
