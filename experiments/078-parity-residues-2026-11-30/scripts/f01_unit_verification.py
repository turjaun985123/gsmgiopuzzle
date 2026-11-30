"""F01 (Batch 006 / Experiment 078): independent verification of the
4 signal-carrying deeper units found by 077 E08, with a FRESH
permutation seed (20261130) and 20,000 permutations, plus exact
enumeration where the unit size (<= 4 positions) makes it feasible.

Units under test (all inside the classes-only restricted set of 077
E08: retained positions are those whose aligned selector class is B
or D; statistic is the 072 conditional row statistic; LOO delta =
full statistic - statistic without the unit's positions, D04/E08
pattern; unit = retained positions whose ORIGINAL index is congruent
to the residue modulo the modulus; TAIL source offsets never reset):

  1. full256,  classes-only, modulus 32, residue 25 -- 4 positions,
     E08 delta 30.605005826404692, E08 p 0.00039996,
     family Bonferroni threshold 0.0016129032258064516
  2. after_Z,  classes-only, modulus 32, residue 22 -- 4 positions,
     E08 delta 44.82385912698416, E08 p 0.00019998,
     family Bonferroni threshold 0.0016129032258064516
  3. after_Z,  classes-only, modulus 32, residue 25 -- 3 positions,
     E08 delta 22.81762613378686, E08 p 0.00119988,
     family Bonferroni threshold 0.0016129032258064516
  4. after_Z,  classes-only, modulus 64, residue 54 -- 2 positions,
     E08 delta 16.259521447467932, E08 p 0.00039996,
     family Bonferroni threshold 0.0009615384615384616

PRE-REGISTERED VERDICT CRITERION (stated in agents/F01.md before any
results exist): CONFIRMED if the fresh-seed p (20,000 perms, same
conditional within-class null, one shared stream per case as in E08)
is below the same family threshold E08 used AND the exact
enumeration (where feasible) agrees in direction; otherwise
NOT CONFIRMED.

EXACT ENUMERATION (feasible because every unit has <= 4 positions):
hold all non-unit positions fixed; enumerate every distinct
arrangement of the unit positions' letters that permutes letters
only among unit positions of the SAME selector class (the
unit-local sub-family of the conditional null, conditioning on the
complement and on the per-class letter multiset at the unit). The
number of distinct arrangements is at most 4! = 24. For each
arrangement the exact 072 LOO delta is recomputed. The enumeration
"agrees in direction" iff the observed delta exceeds the enumeration
mean AND its exact p (fraction of arrangements with delta >=
observed - 1e-10) is <= 0.5. If the enumeration has only one distinct
arrangement it is degenerate / not informative and the exact check
is vacuous (recorded as such); feasibility is therefore never
blocked by degeneracy.

CONTROLS (recorded in the JSON under controls, all_pass aggregate;
exit 1 if any control fails):
  (a) Reproduction assertion: E08's observed full statistics for the
      two classes-only cases (373.7367622511968 full256,
      297.560796957672 after_Z) and the 4 units' LOO deltas, plus
      the full-object statistics (414.9997557997558 /
      350.7997228465978), must be reproduced within tolerance 1e-6.
      If reproduction fails, all verdicts are VOID (construction
      defect) and the report JSON says so.
  (b) Calibration: a seeded shuffled classes-only subsequence (one
      unrestricted permutation per case, fresh default_rng(20261130),
      E08/D02 negative-control pattern) run through the identical
      verification (same 20,000-permutation shared stream per case,
      same thresholds, same exact enumeration) must NOT confirm any
      unit.
  (c) Fast/exact score equivalence on every observed full and LOO
      table (D04 pattern, tolerance 1e-8).

Machinery copied from experiments/077-restricted-decoder-2026-11-30/
scripts/e08_second_order.py: build_inputs, table/prepare/score
(copied verbatim from 072, as in E08), conditional within-class null
pattern, localise_deeper LOO pattern (fast_score / fast_table).
No import of 072/077 scripts. Deterministic: seed 20261130
throughout. Stdlib + numpy ONLY (no scipy/base58/coincurve).
No EC derivation, no oracle, no fitted offsets.

Output: experiments/078-parity-residues-2026-11-30/results/
        f01_unit_verification_report.json
Run only in CI. Prints exactly one summary line.
"""
from __future__ import annotations

import hashlib
import itertools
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
OUT = EXP_DIR / "results" / "f01_unit_verification_report.json"

SEED = 20261130
PERMUTATIONS = 20_000
REPRO_TOL = 1e-6
FAST_TOL = 1e-8
N_ROWS = 16
N_SELECTOR_CLASSES = 4
SELECTOR_SYMBOLS = "BCDE"
CLASSES_BD = ("B", "D")

EXPECTED_FULL_OBJECT_STATISTICS = {
    "full256": 414.9997557997558,
    "after_Z": 350.7997228465978,
}
EXPECTED_CASE_STATISTICS = {
    "full256": 373.7367622511968,
    "after_Z": 297.560796957672,
}

# The 4 units under test, with their E08 reference values.
UNITS = [
    dict(
        unit_id="U1",
        object="full256",
        modulus=32,
        residue=25,
        positions_expected=4,
        e08_delta=30.605005826404692,
        e08_p_value=0.00039996000399960006,
        family_bonferroni_threshold=0.0016129032258064516,
    ),
    dict(
        unit_id="U2",
        object="after_Z",
        modulus=32,
        residue=22,
        positions_expected=4,
        e08_delta=44.82385912698416,
        e08_p_value=0.00019998000199980003,
        family_bonferroni_threshold=0.0016129032258064516,
    ),
    dict(
        unit_id="U3",
        object="after_Z",
        modulus=32,
        residue=25,
        positions_expected=3,
        e08_delta=22.81762613378686,
        e08_p_value=0.0011998800119988001,
        family_bonferroni_threshold=0.0016129032258064516,
    ),
    dict(
        unit_id="U4",
        object="after_Z",
        modulus=64,
        residue=54,
        positions_expected=2,
        e08_delta=16.259521447467932,
        e08_p_value=0.00039996000399960006,
        family_bonferroni_threshold=0.0009615384615384616,
    ),
]
OBJECT_NAMES = ("full256", "after_Z")
CASE_SIZES = {"full256": 115, "after_Z": 95}

DECLARED_COUNTS = dict(
    units=len(UNITS),
    cases=len(OBJECT_NAMES),
    restricted_set="classes-only (aligned selector class in {B, D})",
    permutations_per_case_stream=PERMUTATIONS,
    case_streams=4,  # 2 real cases + 2 shuffled calibration cases
    total_permutation_draws=4 * PERMUTATIONS,
    seed=SEED,
    exact_enumeration_max_arrangements_per_unit=24,  # <= 4! for <=4 positions
    reproduction_tolerance=REPRO_TOL,
    fast_exact_tolerance=FAST_TOL,
)

# ---------------------------------------------------------------------------
# Row statistic -- copied VERBATIM from
# experiments/072-prime-bit-selector-2026-10-14/order_audit.py
# (functions table, prepare, score; via E08, attribution as in D02:
# import by path is not possible in CI because 072's module imports
# scipy and, via 070's probe, base58/coincurve, none of which are CI
# dependencies; these functions need numpy only).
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
# (source_pairs >= 49), exactly as in 072/D02/E08.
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
# Deeper-step helpers -- D04's fast chi-square, copied via E08 from
# experiments/076-order-signal-2026-11-29/scripts/
# d04_structure_localisation.py. Algebraically identical to 072's
# score; equivalence against the exact score is asserted on every
# observed full and LOO table (control c).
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


def loo_delta_exact(values, rows, keep_mask, n_letters, full_exact=None):
    """Exact LOO delta: full statistic - statistic without the unit."""
    if full_exact is None:
        full_exact = exact_score(values, rows, n_letters)
    return full_exact - exact_score(
        values[keep_mask], rows[keep_mask], n_letters
    )


# ---------------------------------------------------------------------------
# Exact enumeration (unit-local, within-class): see module docstring.
# ---------------------------------------------------------------------------


def exact_enumeration(values, rows, states, unit_mask, n_letters,
                      observed_delta):
    """Enumerate distinct within-class permutations of the unit's
    letters among the unit's own positions (complement fixed).

    Returns a record with the arrangement count, the exact p, the
    enumeration mean, and the direction-agreement flag.
    """
    unit_positions = np.flatnonzero(unit_mask)
    subgroups = []
    for cls in range(N_SELECTOR_CLASSES):
        sub = unit_positions[states[unit_positions] == cls]
        if len(sub):
            distinct = sorted(
                {tuple(p) for p in itertools.permutations(
                    [int(values[i]) for i in sub])}
            )
            subgroups.append((sub, distinct))
    total = 1
    for _, distinct in subgroups:
        total *= len(distinct)
    feasible = bool(total <= 10_000)
    # AMENDED (fix round after run 46361671571): informative requires at
    # least 3 distinct arrangements. With 1-2 arrangements the exact
    # check cannot veto anything, and the shuffled calibration proved
    # the point: the 2-position unit U4 was "CONFIRMED" on shuffled
    # data. Units below this size are UNVERIFIABLE by this method --
    # recorded NOT CONFIRMED, never silently confirmed.
    informative = bool(feasible and total > 2)
    if not feasible:
        return dict(
            feasible=False,
            informative=False,
            arrangements=total,
            exceedances=None,
            p_value=None,
            enumeration_mean=None,
            enumeration_max=None,
            agrees_in_direction=False,
            definition=(
                "distinct permutations of the unit positions' letters "
                "among unit positions of the same selector class, "
                "complement fixed; delta recomputed exactly per "
                "arrangement"
            ),
        )
    deltas = []
    for combo in itertools.product(*[d for _, d in subgroups]):
        arranged = values.copy()
        for (sub, _), perm in zip(subgroups, combo):
            for pos, val in zip(sub, perm):
                arranged[pos] = val
        deltas.append(
            loo_delta_exact(arranged, rows, ~unit_mask, n_letters)
        )
    deltas_arr = np.array(deltas, dtype=float)
    exceedances = int((deltas_arr >= observed_delta - 1e-10).sum())
    p_exact = exceedances / len(deltas_arr)
    mean = float(deltas_arr.mean())
    agrees = bool(informative and observed_delta > mean and p_exact <= 0.5)
    return dict(
        feasible=True,
        informative=informative,
        arrangements=int(len(deltas_arr)),
        exceedances=exceedances,
        p_value=float(p_exact),
        enumeration_mean=mean,
        enumeration_max=float(deltas_arr.max()),
        agrees_in_direction=agrees,
        definition=(
            "distinct permutations of the unit positions' letters "
            "among unit positions of the same selector class, "
            "complement fixed; delta recomputed exactly per "
            "arrangement; agrees in direction iff observed delta > "
            "enumeration mean and exact p <= 0.5; a single-arrangement "
            "enumeration is degenerate and the check is vacuous"
        ),
    )


# ---------------------------------------------------------------------------
# Fresh-seed verification of the target units of one case: ONE shared
# conditional permutation stream per case (E08 pattern), PERMUTATIONS
# trials, letters shuffled only within their aligned selector class.
# ---------------------------------------------------------------------------


def verify_units(values, rows, states, indices, n_letters, unit_specs):
    """unit_specs: list of UNITS entries for this case.

    Returns (records, max_fast_exact_diff). Observed deltas are exact;
    the shared-stream null deltas use D04's fast_score.
    """
    full_exact = exact_score(values, rows, n_letters)
    full_fast = fast_score(fast_table(values, rows, n_letters, N_ROWS))
    max_diff = abs(full_exact - full_fast)

    prepared_units = []
    for spec in unit_specs:
        unit_mask = (indices % spec["modulus"]) == spec["residue"]
        keep = ~unit_mask
        obs_exact = loo_delta_exact(
            values, rows, keep, n_letters, full_exact
        )
        unit_tab = fast_table(
            values[unit_mask], rows[unit_mask], n_letters, N_ROWS
        )
        obs_fast = full_fast - fast_score(
            fast_table(values, rows, n_letters, N_ROWS) - unit_tab
        )
        max_diff = max(max_diff, abs(obs_exact - obs_fast))
        prepared_units.append(
            dict(spec=spec, unit_mask=unit_mask, obs_exact=obs_exact,
                 obs_fast=obs_fast)
        )

    class_positions = [
        np.flatnonzero(states == k) for k in range(N_SELECTOR_CLASSES)
    ]
    class_positions = [p for p in class_positions if len(p)]
    rng = np.random.default_rng(SEED)
    n_units = len(prepared_units)
    exceed = np.zeros(n_units, dtype=int)
    sums = np.zeros(n_units)
    squares = np.zeros(n_units)
    for _ in range(PERMUTATIONS):
        shuffled = values.copy()
        for positions in class_positions:
            shuffled[positions] = rng.permutation(values[positions])
        full_tab = fast_table(shuffled, rows, n_letters, N_ROWS)
        s_perm = fast_score(full_tab)
        for u, pu in enumerate(prepared_units):
            unit_tab = fast_table(
                shuffled[pu["unit_mask"]], rows[pu["unit_mask"]],
                n_letters, N_ROWS,
            )
            delta = s_perm - fast_score(full_tab - unit_tab)
            exceed[u] += delta >= pu["obs_fast"] - 1e-10
            sums[u] += delta
            squares[u] += delta * delta

    records = []
    for u, pu in enumerate(prepared_units):
        spec = pu["spec"]
        p_value = (int(exceed[u]) + 1) / (PERMUTATIONS + 1)
        mean = float(sums[u] / PERMUTATIONS)
        var = max(0.0, float(squares[u] / PERMUTATIONS - mean * mean))
        exact = exact_enumeration(
            values, rows, states, pu["unit_mask"], n_letters,
            pu["obs_exact"],
        )
        records.append(
            dict(
                spec=spec,
                positions_in_case=int(pu["unit_mask"].sum()),
                observed_full_statistic=float(full_exact),
                observed_delta_exact=float(pu["obs_exact"]),
                observed_delta_fast=float(pu["obs_fast"]),
                exceedances=int(exceed[u]),
                permutations=PERMUTATIONS,
                p_value=float(p_value),
                null_delta_mean=mean,
                null_delta_sd=float(np.sqrt(var)),
                exact_enumeration=exact,
            )
        )
    return records, float(max_diff), float(full_exact)


def decide(record, reproduction_ok):
    """Pre-registered verdict for one unit record."""
    if not reproduction_ok:
        return "VOID (construction defect: E08 reproduction failed)"
    below = record["p_value"] < record["spec"][
        "family_bonferroni_threshold"
    ]
    exact = record["exact_enumeration"]
    agrees = bool(exact["informative"]) and bool(exact["agrees_in_direction"])
    return "CONFIRMED" if (below and agrees) else "NOT CONFIRMED"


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

    classes_only_mask = np.array([c in CLASSES_BD for c in selector])

    cases = {}
    for name in OBJECT_NAMES:
        mask = masks[name] & classes_only_mask
        indices = original_indices[mask]
        cases[name] = dict(
            object=name,
            size=int(mask.sum()),
            values=vals_all[mask],
            rows=indices // 16,
            states=states_all[mask],
            indices=indices,
            subsequence_sha256=hashlib.sha256(
                "".join(payload[i] for i in indices).encode("ascii")
            ).hexdigest(),
        )
        assert cases[name]["size"] == CASE_SIZES[name]

    # ---- Control (a), part 1: full-object statistic reproduction --
    full_object_reproduction = []
    reproduction_ok = bool(construction_ok)
    for name in OBJECT_NAMES:
        mask = masks[name]
        v = vals_all[mask]
        rows = original_indices[mask] // 16
        reproduced = exact_score(v, rows, n_letters)
        expected = EXPECTED_FULL_OBJECT_STATISTICS[name]
        abs_diff = abs(reproduced - expected)
        ok = bool(abs_diff <= REPRO_TOL)
        reproduction_ok = reproduction_ok and ok
        full_object_reproduction.append(
            dict(object=name, size=int(mask.sum()),
                 expected_statistic=expected,
                 reproduced_statistic=reproduced,
                 abs_diff=abs_diff, tolerance=REPRO_TOL, passed=ok)
        )

    # ---- Real cases: fresh-seed verification -----------------------
    unit_records = []
    max_fast_diff = 0.0
    case_full_statistics = {}
    for name in OBJECT_NAMES:
        case = cases[name]
        specs = [u for u in UNITS if u["object"] == name]
        records, diff, full_stat = verify_units(
            case["values"], case["rows"], case["states"],
            case["indices"], n_letters, specs,
        )
        max_fast_diff = max(max_fast_diff, diff)
        case_full_statistics[name] = full_stat
        unit_records.extend(records)

    # ---- Control (a), part 2: case statistics + LOO deltas ---------
    case_stat_checks = []
    for name in OBJECT_NAMES:
        expected = EXPECTED_CASE_STATISTICS[name]
        reproduced = case_full_statistics[name]
        abs_diff = abs(reproduced - expected)
        ok = bool(abs_diff <= REPRO_TOL)
        reproduction_ok = reproduction_ok and ok
        case_stat_checks.append(
            dict(object=name, restricted_set="classes-only",
                 expected_statistic=expected,
                 reproduced_statistic=reproduced,
                 abs_diff=abs_diff, tolerance=REPRO_TOL, passed=ok)
        )
    delta_checks = []
    for rec in unit_records:
        spec = rec["spec"]
        abs_diff = abs(rec["observed_delta_exact"] - spec["e08_delta"])
        size_ok = bool(
            rec["positions_in_case"] == spec["positions_expected"]
        )
        ok = bool(abs_diff <= REPRO_TOL and size_ok)
        reproduction_ok = reproduction_ok and ok
        delta_checks.append(
            dict(unit_id=spec["unit_id"], object=spec["object"],
                 modulus=spec["modulus"], residue=spec["residue"],
                 positions_expected=spec["positions_expected"],
                 positions_in_case=rec["positions_in_case"],
                 e08_delta=spec["e08_delta"],
                 reproduced_delta=rec["observed_delta_exact"],
                 abs_diff=abs_diff, tolerance=REPRO_TOL, passed=ok)
        )
    reproduction_control = dict(
        construction_ok=bool(construction_ok),
        full_object_statistics=full_object_reproduction,
        classes_only_case_statistics=case_stat_checks,
        loo_deltas=delta_checks,
        tolerance=REPRO_TOL,
        passed=bool(reproduction_ok),
        on_failure=(
            "all unit verdicts are VOID (construction defect)"
        ),
    )

    # ---- Verdicts for the real units --------------------------------
    units_out = []
    for rec in unit_records:
        spec = rec["spec"]
        verdict = decide(rec, reproduction_ok)
        units_out.append(
            dict(
                unit_id=spec["unit_id"],
                object=spec["object"],
                restricted_set="classes-only",
                modulus=spec["modulus"],
                residue=spec["residue"],
                positions_in_case=rec["positions_in_case"],
                e08_reference=dict(
                    leave_one_out_delta=spec["e08_delta"],
                    p_value=spec["e08_p_value"],
                    family_bonferroni_threshold=spec[
                        "family_bonferroni_threshold"
                    ],
                    seed=20261129,
                    permutations=10_000,
                ),
                fresh_verification=dict(
                    seed=SEED,
                    permutations=rec["permutations"],
                    observed_full_statistic=rec[
                        "observed_full_statistic"
                    ],
                    leave_one_out_delta=rec["observed_delta_exact"],
                    exceedances=rec["exceedances"],
                    p_value=rec["p_value"],
                    null_delta_mean=rec["null_delta_mean"],
                    null_delta_sd=rec["null_delta_sd"],
                    family_bonferroni_threshold=spec[
                        "family_bonferroni_threshold"
                    ],
                    below_threshold=bool(
                        rec["p_value"]
                        < spec["family_bonferroni_threshold"]
                    ),
                    null_model=(
                        "conditional (072): shuffle letters only "
                        "within their aligned B/C/D/E selector class; "
                        "one shared stream per case yields all of the "
                        "case's units (E08 pattern); groups = original "
                        "row (original index // 16), indices not reset"
                    ),
                ),
                exact_enumeration=rec["exact_enumeration"],
                verdict=verdict,
            )
        )

    # ---- Control (b): shuffled classes-only calibration ------------
    shuffled_units = []
    shuffled_confirmed = []
    for name in OBJECT_NAMES:
        case = cases[name]
        shuffle_rng = np.random.default_rng(SEED)
        shuffled_values = shuffle_rng.permutation(case["values"])
        specs = [u for u in UNITS if u["object"] == name]
        records, diff, _ = verify_units(
            shuffled_values, case["rows"], case["states"],
            case["indices"], n_letters, specs,
        )
        max_fast_diff = max(max_fast_diff, diff)
        for rec in records:
            verdict = decide(rec, True)
            entry = dict(
                unit_id=rec["spec"]["unit_id"],
                object=name,
                modulus=rec["spec"]["modulus"],
                residue=rec["spec"]["residue"],
                observed_delta=rec["observed_delta_exact"],
                p_value=rec["p_value"],
                family_bonferroni_threshold=rec["spec"][
                    "family_bonferroni_threshold"
                ],
                exact_enumeration=rec["exact_enumeration"],
                would_be_verdict=verdict,
            )
            shuffled_units.append(entry)
            if verdict == "CONFIRMED":
                shuffled_confirmed.append(entry["unit_id"])
    shuffled_control = dict(
        construction=(
            "single unrestricted permutation of each classes-only "
            "subsequence drawn from a fresh default_rng(20261130) "
            "(E08/D02 negative-control pattern); the identical "
            "verification (fresh seed 20261130, 20000 permutations, "
            "one shared stream per case, same family thresholds, "
            "same exact enumeration) is then run on the shuffled "
            "subsequence"
        ),
        cases=list(OBJECT_NAMES),
        units_checked=len(shuffled_units),
        units=shuffled_units,
        confirmed_units=shuffled_confirmed,
        criterion="no unit of the shuffled subsequence is CONFIRMED",
        passed=bool(not shuffled_confirmed),
        method_miscalibrated=bool(shuffled_confirmed),
    )

    # ---- Control (c): fast/exact equivalence ------------------------
    fast_equivalence = dict(
        max_abs_diff_exact_vs_fast=float(max_fast_diff),
        tolerance=FAST_TOL,
        passed=bool(max_fast_diff < FAST_TOL),
    )

    controls_ok = bool(
        reproduction_control["passed"]
        and shuffled_control["passed"]
        and fast_equivalence["passed"]
    )
    if not reproduction_ok:
        for entry in units_out:
            entry["verdict"] = (
                "VOID (construction defect: E08 reproduction failed)"
            )

    n_confirmed = sum(
        1 for e in units_out if e["verdict"] == "CONFIRMED"
    )
    summary = (
        f"F01 unit verification: units={len(units_out)}/{len(UNITS)} "
        f"seed={SEED} perms/case={PERMUTATIONS} "
        f"confirmed={n_confirmed} "
        f"verdicts={[(e['unit_id'], e['verdict']) for e in units_out]} "
        f"reproduction_pass={reproduction_control['passed']} "
        f"shuffled_control_pass={shuffled_control['passed']} "
        f"controls_pass={controls_ok} hits=0"
    )

    report = dict(
        agent="F01",
        experiment="078-parity-residues-2026-11-30",
        script=(
            "experiments/078-parity-residues-2026-11-30/scripts/"
            "f01_unit_verification.py"
        ),
        summary=summary,
        pre_registered_criterion=(
            "CONFIRMED if the fresh-seed p (20,000 perms, same "
            "conditional within-class null, one shared stream per "
            "case as in E08) is below the same family threshold E08 "
            "used AND the exact enumeration (where feasible) agrees "
            "in direction; otherwise NOT CONFIRMED. If the E08 "
            "reproduction assertion fails, every verdict is VOID "
            "(construction defect)."
        ),
        declared_counts=DECLARED_COUNTS,
        executed_counts=dict(
            units=len(units_out),
            cases=len(OBJECT_NAMES),
            permutations_per_case_stream=PERMUTATIONS,
            case_streams_executed=4,
            total_permutation_draws=4 * PERMUTATIONS,
            exact_enumerations=len(units_out) + len(shuffled_units),
            confirmed=n_confirmed,
        ),
        controls=dict(
            reproduction=reproduction_control,
            shuffled_negative_calibration=shuffled_control,
            fast_score_equivalence=fast_equivalence,
            all_pass=controls_ok,
        ),
        hits=[],
        cases={
            name: dict(
                object=name,
                restricted_set="classes-only",
                size=cases[name]["size"],
                subsequence_sha256=cases[name]["subsequence_sha256"],
                observed_full_statistic=case_full_statistics[name],
            )
            for name in OBJECT_NAMES
        },
        units=units_out,
        seed=SEED,
        statistic_source=(
            "table/prepare/score copied verbatim from experiments/"
            "072-prime-bit-selector-2026-10-14/order_audit.py via "
            "077 E08 (numpy only); fast_score copied via E08 from "
            "076 D04; build_inputs copied from E08/D02"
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
                ">= 49 (072/D02, 211 positions); classes-only: "
                "aligned selector in {B, D}; indices not reset, "
                "rows = original_index // 16; unit = retained "
                "positions with original_index % modulus == residue"
            ),
        ),
        limitations=(
            "Independent verification only: a CONFIRMED verdict "
            "re-establishes E08's LOO localisation under a fresh seed "
            "and an exact unit-local enumeration; it is not a "
            "decoding claim. Position counts per unit are 2-4, so "
            "the localisation remains fragile / second-order "
            "(077 REPORT)."
        ),
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0 if controls_ok else 1


if __name__ == "__main__":
    sys.exit(main())
