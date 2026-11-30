"""E08 (Batch 005 / Experiment 077): second-order statistics on the
restricted sets localised by 076 D04.

Primary question: does the RESTRICTED set still carry residual order
signal, or does the restriction fully explain it?

Objects (072 / 076 D02, CI-verified): full256 and after_Z (211), built
exactly as in D02 -- payload/selector taken from
experiments/072-prime-bit-selector-2026-10-14/order_report.json and
checked for exact equality against the stdlib-only rebuild of 070's
inputs() (Bifid square/decode copied from 069, as in D02); after_Z is
the D02 mask source_pairs >= 49.

Restricted sets (076 D04 localisation: columns {9, 4}, classes {B, D}):
  cols-only       original index % 16 in {4, 9}
  classes-only    aligned selector symbol in {B, D}
  cols_and_classes  both conditions

PRIMARY CASES: 3 restricted sets x 2 objects = 6 cases. For each case
the restricted subsequence retains, per position, its original row
group (original index // 16) and its aligned selector class. The 072
row statistic (table/prepare/score copied VERBATIM from 072's
order_audit.py, exactly as in D02 -- that module imports scipy and,
via 070's probe, base58/coincurve, none of which are CI dependencies;
these functions need numpy only) is computed on the subsequence:
groups = original row, letter values over the full payload alphabet,
selector class used by the conditional null.

CONDITIONAL PERMUTATION NULL (per primary case): shuffle letters
within selector class only (072's conditional model, D02/D04 pattern:
prepared expected table reused, fresh numpy default_rng seeded
20261129 per case, exceedance = statistic >= observed - 1e-10,
p = (exceedances + 1) / (permutations + 1), null mean and population
sd reported). Exactly 10,000 permutations per case.

PRE-REGISTERED THRESHOLD: residual signal is declared for a case iff
p < 0.05/6 = 0.008333... (Bonferroni over the 6 primary cases).

DEEPER STEP (only for cases with residual signal; no other case runs
it): leave-one-out localisation following D04's pattern -- delta_unit
= S_full - S_without_unit on the restricted subsequence, one shared
conditional permutation stream (10,000 permutations, fresh
default_rng(20261129)) yielding every unit's per-unit conditional
null, D04's fast_score (algebraically identical to 072's score;
equivalence against the exact score is asserted on every observed
full and LOO table, tolerance 1e-8, as in D04). Units are sub-columns:
the retained positions' residues mod 32 and mod 64. For cols-derived
sets (cols-only, cols_and_classes) these are exactly the pre-registered
residues -- col 4 -> mod32 {4, 20}, mod64 {4, 20, 36, 52}; col 9 ->
mod32 {9, 25}, mod64 {9, 25, 41, 57}; for classes-only they are the
distinct retained residues mod 32 / mod 64. Per-unit family
thresholds follow D04: 0.05 / (number of units in that modulus family
for that case). If NO primary case has residual signal, no deeper
step is run and the report records that the restriction fully
explains the signal at this statistic.

CONTROLS (exit 1 on failure):
  1. Reproduction: the copied statistic on the full objects must
     reproduce 414.9997557997558 (full256) and 350.7997228465978
     (after_Z) within 1e-6 relative tolerance (D02's criterion), and
     the rebuilt payload/selector must equal order_report.json.
  2. Negative: a seeded shuffled version of a restricted subsequence
     (the cols-only / full256 case; single unrestricted permutation
     drawn from a fresh default_rng(20261129), D02's negative-control
     construction) run through the same conditional null must NOT
     show residual signal (p > 0.05/6). If it does, the method is
     flagged as miscalibrated in the report rather than any signal
     being claimed, and the script exits 1.
  3. When the deeper step runs: D04 fast/exact score equivalence
     (max abs diff < 1e-8) on its observed tables.

No new statistics are invented: D02/D04 machinery only. No fitted
offsets, no new cuts beyond the pre-registered mod-32/64 sub-columns.
Deterministic: seed 20261129 throughout. Stdlib + numpy only.

Output: experiments/077-restricted-decoder-2026-11-30/results/
        e08_second_order_report.json
Run only in CI. Prints a one-line summary.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/077-...
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
PRIMARY_PAGE = ROOT / "raw/web/live/salphaseion/response.bin"
OUT = EXP_DIR / "results" / "e08_second_order_report.json"

SEED = 20261129
PERMUTATIONS = 10_000
REL_TOL = 1e-6
FAST_TOL = 1e-8
N_ROWS = 16
N_SELECTOR_CLASSES = 4
SELECTOR_SYMBOLS = "BCDE"
COLUMNS = (4, 9)
CLASSES_BD = ("B", "D")
OBJECT_NAMES = ("full256", "after_Z")
RESTRICTED_SETS = ("cols-only", "classes-only", "cols_and_classes")
N_PRIMARY_CASES = len(OBJECT_NAMES) * len(RESTRICTED_SETS)  # 6
THRESHOLD = 0.05 / N_PRIMARY_CASES  # 0.008333...
EXPECTED_STATISTICS = {
    "full256": 414.9997557997558,
    "after_Z": 350.7997228465978,
}

DECLARED_COUNTS = dict(
    primary_cases=N_PRIMARY_CASES,
    restricted_sets=len(RESTRICTED_SETS),
    objects=len(OBJECT_NAMES),
    permutations_per_primary_case=PERMUTATIONS,
    residual_threshold=THRESHOLD,
    deeper_step=(
        "conditional: only primary cases with p < 0.05/6; per such "
        "case, leave-one-out over the retained positions' distinct "
        "residues mod 32 and mod 64, 10000 permutations per unit "
        "(one shared conditional stream per case, D04 pattern)"
    ),
)

# ---------------------------------------------------------------------------
# Row statistic -- copied VERBATIM from
# experiments/072-prime-bit-selector-2026-10-14/order_audit.py
# (functions table, prepare, score; attribution as in D02: import by
# path is not possible in CI because 072's module imports scipy and,
# via 070's probe, base58/coincurve, none of which are CI
# dependencies; these three functions need numpy only).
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
# Input construction -- copied from D02 (stdlib-only re-expression of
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
# Conditional permutation null: shuffle letters within selector class
# only (072's conditional model; D02/D04 pattern -- the prepared
# expected table is invariant under these permutations because row
# sizes and overall letter counts are preserved, so it is prepared
# once and reused, exactly as in D02's refined_null).
# ---------------------------------------------------------------------------


def conditional_null(values, rows, states, classes, observed):
    """Return (exceedances, null_mean, null_sd) over PERMUTATIONS trials.

    A fresh default_rng(SEED) stream is used for every run, exactly as
    declared (D02 pattern).
    """
    prepared = prepare(values, rows, classes)
    cells = []
    for cls in range(N_SELECTOR_CLASSES):
        positions = np.flatnonzero(states == cls)
        if len(positions):
            cells.append(positions)
    rng = np.random.default_rng(SEED)
    exceedances = 0
    total = 0.0
    total_sq = 0.0
    for _ in range(PERMUTATIONS):
        shuffled = values.copy()
        for positions in cells:
            shuffled[positions] = rng.permutation(values[positions])
        statistic = score(shuffled, rows, classes, prepared)
        exceedances += statistic >= observed - 1e-10
        total += statistic
        total_sq += statistic * statistic
    mean = total / PERMUTATIONS
    sd = float(np.sqrt(max(0.0, total_sq / PERMUTATIONS - mean * mean)))
    return int(exceedances), float(mean), sd


# ---------------------------------------------------------------------------
# Deeper step helpers -- D04's fast chi-square, copied from
# experiments/076-order-signal-2026-11-29/scripts/
# d04_structure_localisation.py. Algebraically identical to 072's
# score: sum (A-E)^2/E = N * sum_{A>0} A^2/(row_sum*col_sum) - N, with
# E = row_sum*col_sum/N. Equivalence against the exact 072 score is
# checked on every observed full and LOO table (D04 control).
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


def localise_deeper(case: dict, n_letters: int) -> tuple[dict, float]:
    """D04 leave-one-out localisation over sub-column residues.

    Units: the retained positions' distinct residues mod 32 and,
    separately, mod 64. One shared conditional permutation stream
    (fresh default_rng(SEED), PERMUTATIONS trials) yields every
    unit's null, exactly as in D04's localise(). Returns the case
    record and the max |exact - fast| observed-delta difference.
    """
    vals = case["values"]
    rows = case["rows"]
    states = case["states"]
    indices = case["indices"]

    families = []
    for modulus in (32, 64):
        residues = indices % modulus
        units = sorted({int(r) for r in residues})
        code = np.array([units.index(int(r)) for r in residues], dtype=int)
        families.append(
            dict(modulus=modulus, units=units, code=code, residues=residues)
        )
    n_units_total = sum(len(f["units"]) for f in families)

    full_exact = exact_score(vals, rows, n_letters)
    full_fast = fast_score(fast_table(vals, rows, n_letters, N_ROWS))
    max_diff = abs(full_exact - full_fast)

    # Observed deltas: fast via table subtraction (D04), exact via
    # recomputation on the subset with the unit removed.
    obs_fast = np.zeros(n_units_total)
    obs_exact = np.zeros(n_units_total)
    base_obs = (rows * n_letters + vals).astype(np.int64)
    full_tab_obs = np.bincount(
        base_obs, minlength=N_ROWS * n_letters
    ).reshape(N_ROWS, n_letters).astype(float)
    offset = 0
    for fam in families:
        n_units = len(fam["units"])
        tabs = np.bincount(
            base_obs * n_units + fam["code"],
            minlength=N_ROWS * n_letters * n_units,
        ).reshape(N_ROWS, n_letters, n_units)
        for u in range(n_units):
            obs_fast[offset + u] = full_fast - fast_score(
                full_tab_obs - tabs[:, :, u]
            )
            keep = fam["code"] != u
            obs_exact[offset + u] = full_exact - exact_score(
                vals[keep], rows[keep], n_letters
            )
            max_diff = max(
                max_diff, abs(obs_exact[offset + u] - obs_fast[offset + u])
            )
        fam["offset"] = offset
        offset += n_units

    class_positions = [
        np.flatnonzero(states == k) for k in range(N_SELECTOR_CLASSES)
    ]
    class_positions = [p for p in class_positions if len(p)]
    rng = np.random.default_rng(SEED)
    exceed = np.zeros(n_units_total, dtype=int)
    sums = np.zeros(n_units_total)
    squares = np.zeros(n_units_total)
    for _ in range(PERMUTATIONS):
        shuffled = vals.copy()
        for positions in class_positions:
            shuffled[positions] = rng.permutation(vals[positions])
        base = (rows * n_letters + shuffled).astype(np.int64)
        full_tab = np.bincount(
            base, minlength=N_ROWS * n_letters
        ).reshape(N_ROWS, n_letters).astype(float)
        s_perm = fast_score(full_tab)
        deltas = np.empty(n_units_total)
        for fam in families:
            n_units = len(fam["units"])
            tabs = np.bincount(
                base * n_units + fam["code"],
                minlength=N_ROWS * n_letters * n_units,
            ).reshape(N_ROWS, n_letters, n_units)
            for u in range(n_units):
                deltas[fam["offset"] + u] = s_perm - fast_score(
                    full_tab - tabs[:, :, u]
                )
        exceed += (deltas >= obs_fast - 1e-10)
        sums += deltas
        squares += deltas * deltas

    unit_records = []
    signal_units = []
    for fam in families:
        n_units = len(fam["units"])
        family_threshold = 0.05 / n_units
        for u, residue in enumerate(fam["units"]):
            idx = fam["offset"] + u
            p_value = (int(exceed[idx]) + 1) / (PERMUTATIONS + 1)
            mean = float(sums[idx] / PERMUTATIONS)
            var = max(0.0, float(squares[idx] / PERMUTATIONS - mean * mean))
            record = dict(
                modulus=fam["modulus"],
                sub_column_residue=residue,
                positions_in_case=int((fam["code"] == u).sum()),
                observed_full_statistic=full_exact,
                statistic_without_unit=float(
                    full_exact - obs_exact[idx]
                ),
                leave_one_out_delta_exact=float(obs_exact[idx]),
                leave_one_out_delta_fast=float(obs_fast[idx]),
                exceedances=int(exceed[idx]),
                permutations=PERMUTATIONS,
                p_value=p_value,
                null_delta_mean=mean,
                null_delta_sd=float(np.sqrt(var)),
                family_bonferroni_threshold=family_threshold,
                signal_carrying=bool(p_value < family_threshold),
            )
            unit_records.append(record)
            if record["signal_carrying"]:
                signal_units.append(
                    dict(
                        object=case["object"],
                        restricted_set=case["restricted_set"],
                        modulus=fam["modulus"],
                        sub_column_residue=residue,
                        p_value=p_value,
                        leave_one_out_delta=float(obs_exact[idx]),
                    )
                )
    record = dict(
        object=case["object"],
        restricted_set=case["restricted_set"],
        size=case["size"],
        primary_p_value=case["p_value"],
        units=unit_records,
        signal_carrying_units=signal_units,
        permutations_per_unit=PERMUTATIONS,
        seed=SEED,
        null_model=(
            "conditional (072): shuffle letters only within their "
            "aligned B/C/D/E selector class; one shared stream yields "
            "all units (D04 pattern)"
        ),
    )
    return record, float(max_diff)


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
    states_all = np.array([SELECTOR_SYMBOLS.index(c) for c in selector])
    original_indices = np.arange(256)
    source_pairs = np.array(built["keep"])
    masks = {
        "full256": np.ones(256, dtype=bool),
        "after_Z": source_pairs >= 49,
    }
    assert [int(masks[name].sum()) for name in OBJECT_NAMES] == [256, 211]

    # ---- Control 1: reproduction on the full objects -----------------
    reproduction = []
    reproduction_ok = bool(construction_ok)
    for name in OBJECT_NAMES:
        mask = masks[name]
        v = vals_all[mask]
        rows = original_indices[mask] // 16
        reproduced = score(v, rows, n_letters, prepare(v, rows, n_letters))
        expected = EXPECTED_STATISTICS[name]
        abs_diff = abs(reproduced - expected)
        rel_diff = abs_diff / abs(expected)
        exact = bool(rel_diff <= REL_TOL)
        reproduction_ok = reproduction_ok and exact
        reproduction.append(
            dict(
                object=name,
                size=int(mask.sum()),
                expected_statistic=expected,
                reproduced_statistic=reproduced,
                abs_diff=abs_diff,
                rel_diff=rel_diff,
                rel_tol=REL_TOL,
                reproduced_exact=exact,
            )
        )

    # ---- Primary cases: 3 restricted sets x 2 objects ----------------
    restriction_masks = {
        "cols-only": (original_indices % 16 == 4)
        | (original_indices % 16 == 9),
        "classes-only": np.array([c in CLASSES_BD for c in selector]),
        "cols_and_classes": (
            ((original_indices % 16 == 4) | (original_indices % 16 == 9))
            & np.array([c in CLASSES_BD for c in selector])
        ),
    }

    primary_cases = []
    case_data: dict[tuple[str, str], dict] = {}
    for name in OBJECT_NAMES:
        object_mask = masks[name]
        for set_name in RESTRICTED_SETS:
            mask = object_mask & restriction_masks[set_name]
            indices = original_indices[mask]
            v = vals_all[mask]
            rows = indices // 16
            states = states_all[mask]
            subsequence = "".join(payload[i] for i in indices)
            observed = score(v, rows, n_letters, prepare(v, rows, n_letters))
            exceedances, mean, sd = conditional_null(
                v, rows, states, n_letters, observed
            )
            p_value = (exceedances + 1) / (PERMUTATIONS + 1)
            record = dict(
                object=name,
                restricted_set=set_name,
                size=int(mask.sum()),
                subsequence_sha256=hashlib.sha256(
                    subsequence.encode("ascii")
                ).hexdigest(),
                observed_statistic=observed,
                null_mean=mean,
                null_sd=sd,
                exceedances=exceedances,
                permutations=PERMUTATIONS,
                p_value=p_value,
                seed=SEED,
                residual_threshold=THRESHOLD,
                residual_signal=bool(p_value < THRESHOLD),
                null_model=(
                    "conditional permutation: shuffle letters within "
                    "selector class only (072 conditional model, "
                    "D02/D04 pattern); groups = original row "
                    "(original index // 16), retained per position "
                    "with its aligned selector class"
                ),
            )
            primary_cases.append(record)
            case_data[(name, set_name)] = dict(
                object=name,
                restricted_set=set_name,
                size=int(mask.sum()),
                values=v,
                rows=rows,
                states=states,
                indices=indices,
                p_value=p_value,
            )

    residual_cases = [
        entry for entry in primary_cases if entry["residual_signal"]
    ]

    # ---- Control 2: seeded shuffled restricted subsequence -----------
    control_case = case_data[("full256", "cols-only")]
    shuffle_rng = np.random.default_rng(SEED)
    shuffled_values = shuffle_rng.permutation(control_case["values"])
    shuffled_statistic = score(
        shuffled_values,
        control_case["rows"],
        n_letters,
        prepare(shuffled_values, control_case["rows"], n_letters),
    )
    exc, mean, sd = conditional_null(
        shuffled_values,
        control_case["rows"],
        control_case["states"],
        n_letters,
        shuffled_statistic,
    )
    shuffled_p = (exc + 1) / (PERMUTATIONS + 1)
    shuffled_control = dict(
        construction=(
            "single unrestricted permutation of the cols-only / "
            "full256 restricted subsequence drawn from a fresh "
            "default_rng(20261129) (D02 negative-control pattern); "
            "the same conditional null is then run on the shuffled "
            "subsequence"
        ),
        case="full256 / cols-only",
        size=control_case["size"],
        statistic=shuffled_statistic,
        null_mean=mean,
        null_sd=sd,
        exceedances=exc,
        permutations=PERMUTATIONS,
        p_value=shuffled_p,
        criterion=f"p_value > {THRESHOLD} (no residual signal)",
        passed=bool(shuffled_p > THRESHOLD),
        method_miscalibrated=bool(shuffled_p <= THRESHOLD),
    )

    # ---- Deeper step: only for cases with residual signal ------------
    deeper_cases = []
    deeper_signal_units = []
    fast_equivalence = None
    if residual_cases:
        max_diff_all = 0.0
        for entry in residual_cases:
            case = case_data[(entry["object"], entry["restricted_set"])]
            record, max_diff = localise_deeper(case, n_letters)
            max_diff_all = max(max_diff_all, max_diff)
            deeper_cases.append(record)
            deeper_signal_units.extend(record["signal_carrying_units"])
        fast_equivalence = dict(
            max_abs_diff_exact_vs_fast=float(max_diff_all),
            tolerance=FAST_TOL,
            passed=bool(max_diff_all < FAST_TOL),
        )
        deeper = dict(
            executed=True,
            reason=(
                "residual signal in "
                f"{len(residual_cases)} primary case(s) at "
                f"p < {THRESHOLD}"
            ),
            cases=deeper_cases,
            signal_carrying_units=deeper_signal_units,
        )
    else:
        deeper = dict(
            executed=False,
            reason=(
                "no primary case met the pre-registered residual "
                f"threshold p < {THRESHOLD}; restriction fully "
                "explains the signal at this statistic -- no deeper "
                "step run"
            ),
            cases=[],
            signal_carrying_units=[],
        )

    if residual_cases:
        if shuffled_control["method_miscalibrated"]:
            verdict = (
                "MISCALIBRATED: the seeded shuffled control itself "
                "shows residual signal, so no residual-signal claim "
                "is made for any primary case"
            )
        else:
            verdict = (
                "residual order signal remains in "
                f"{len(residual_cases)} of {N_PRIMARY_CASES} primary "
                "cases after restriction; deeper LOO localisation "
                "over sub-columns mod 32/64 executed for those cases"
            )
    else:
        verdict = (
            "restriction fully explains the signal at this "
            "statistic: no restricted case carries residual order "
            "signal at the pre-registered threshold"
        )

    controls_ok = bool(
        reproduction_ok
        and shuffled_control["passed"]
        and (fast_equivalence is None or fast_equivalence["passed"])
    )

    summary = (
        f"E08 second-order: primary cases={len(primary_cases)}/"
        f"{N_PRIMARY_CASES} perms/case={PERMUTATIONS} seed={SEED} "
        f"threshold={THRESHOLD:.6f} residual_cases="
        f"{[(e['object'], e['restricted_set']) for e in residual_cases]} "
        f"deeper_executed={deeper['executed']} "
        f"controls_pass={controls_ok} hits=0"
    )

    report = dict(
        agent="E08",
        experiment="077-restricted-decoder-2026-11-30",
        script=(
            "experiments/077-restricted-decoder-2026-11-30/scripts/"
            "e08_second_order.py"
        ),
        summary=summary,
        declared_counts=DECLARED_COUNTS,
        executed_counts=dict(
            primary_cases=len(primary_cases),
            permutations_per_primary_case=PERMUTATIONS,
            residual_cases=len(residual_cases),
            deeper_cases=len(deeper_cases),
            deeper_units=sum(
                len(c["units"]) for c in deeper_cases
            ),
            deeper_permutations_per_unit=(
                PERMUTATIONS if deeper_cases else 0
            ),
        ),
        controls=dict(
            reproduction=dict(
                construction_ok=bool(construction_ok),
                objects=reproduction,
                passed=bool(reproduction_ok),
            ),
            shuffled_negative=shuffled_control,
            fast_score_equivalence=fast_equivalence,
            all_pass=controls_ok,
        ),
        hits=[],
        primary_cases=primary_cases,
        residual_signal_cases=[
            dict(
                object=e["object"],
                restricted_set=e["restricted_set"],
                p_value=e["p_value"],
                observed_statistic=e["observed_statistic"],
            )
            for e in residual_cases
        ],
        deeper_step=deeper,
        verdict=verdict,
        statistic_source=(
            "table/prepare/score copied verbatim from experiments/"
            "072-prime-bit-selector-2026-10-14/order_audit.py "
            "(numpy only), as in D02; deeper-step fast_score copied "
            "from experiments/076-order-signal-2026-11-29/scripts/"
            "d04_structure_localisation.py"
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
                "rows = original_index // 16"
            ),
            restricted_sets=(
                "cols-only: original index % 16 in {4, 9}; "
                "classes-only: aligned selector in {B, D}; "
                "cols_and_classes: both (076 D04 localisation)"
            ),
        ),
        seed=SEED,
        limitations=(
            "Second-order diagnostic only: the conditional null on a "
            "restricted subsequence tests residual row-order signal "
            "at the 072 statistic; it is not a decoding claim. The "
            "deeper step is restricted to the pre-registered "
            "mod-32/64 sub-columns of cases that pass the primary "
            "threshold."
        ),
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0 if controls_ok else 1


if __name__ == "__main__":
    sys.exit(main())
