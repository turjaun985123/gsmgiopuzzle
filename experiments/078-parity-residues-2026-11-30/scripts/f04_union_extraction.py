"""F04 (Batch 006 / Experiment 078): union-set extraction and census.

Defines the union of the Batch 004 localised set (columns {4, 9} union
selector classes {B, D}, 076 D04 / 077 E01) and the Batch 005 deeper
residue units (077 E08: residues 25 and 22 mod 32, residue 54 mod 64,
each already restricted to classes {B, D}), extracts the union
subsequence per object, censuses it, and reproduces the 072
conditional row statistic on the union positions. No decoder is
proposed, no reading is attempted, and no address derivation / EC
math is performed anywhere in this script.

Objects (indices are payload indices into the 256-letter payload,
read from experiments/072-prime-bit-selector-2026-10-14/
order_report.json; indices are NOT reset after the cut):

  full256 = all 256 positions
  after_Z = the 211 positions after the sole Z in the payload
            (Z is at payload index 44, so after_Z = indices 45..255;
            the in-script checks verify the sole-Z property and the
            211 length, as in 077 E01)

UNION DEFINITION (exact; also recorded verbatim in the JSON report).
For each object, with i a payload index in the object, col(i) =
i mod 16 and cls(i) the aligned selector symbol at i:

  UNION = {positions in columns 4 or 9 (index mod 16)}
        union {positions whose aligned selector class is B or D}
        union {positions with index == 25 (mod 32) AND class in {B, D}}
        union {positions with index == 22 (mod 32) AND class in {B, D}}
        union {positions with index == 54 (mod 64) AND class in {B, D}}

The three residue terms are E08's deeper units, which live inside the
classes-only set: each residue term requires class in {B, D}, so each
is a subset of the classes-only parent set by construction, and the
union therefore equals cols union classes as a set. Whether each
residue term actually adds any position beyond cols union classes is
nevertheless computed and recorded per object in the report (a census
fact this batch needs), and the subset relations are checked in CI.

CENSUS (per object, recorded in the JSON report): union size, the
sorted union position list, the extracted letters in position order,
sha256 of the subsequence, letter bag, and per-parent-set sizes with
pairwise overlaps (parent sets: cols_only, classes_only, and the
three residue terms above).

STATISTIC REPRODUCTION ON THE UNION (descriptive): the 072
conditional row statistic restricted to the union positions, with the
conditional within-class null of 077 E08 -- table/prepare/score copied
VERBATIM from experiment 072's order_audit.py, exactly as copied in
077 E01/E08 (that module imports scipy and, via 070's probe,
base58/coincurve, none of which are CI dependencies; these three
functions need numpy only). On the union subsequence: values =
payload-letter indices into the sorted payload alphabet, row groups =
original index // 16, each retained position's aligned selector class
carried for the null; the null shuffles letters within selector class
only, 10,000 permutations, fresh numpy default_rng seeded 20261130
per object, exceedance = statistic >= observed - 1e-10,
p = (exceedances + 1) / (permutations + 1). The observed statistic
and p are reported descriptively; no signal claim is made beyond the
numbers, and no threshold verdict is applied.

CONTROLS / CHECKS (all recorded in the report under controls with an
all_pass flag; the script exits 1 if any check fails):
  1. Full-object statistic reproduction BEFORE restriction: the
     copied statistic on the full objects must reproduce
       full256 = 414.9997557997558
       after_Z = 350.7997228465978
     within 1e-6 relative tolerance (077 E01 criterion; the task
     statement's rounded values are 414.9998 / 350.7997).
  2. Union superset of each parent set, per object.
  3. Each residue-term position set is a subset of the classes-only
     set, per object.
  4. Set arithmetic consistent, per object: union == cols union
     classes as a set; |union| == |cols| + |classes| - |cols and
     classes|; declared union sizes hold (full256 135 =
     32 + 115 - 12, after_Z 110 = 26 + 95 - 11, from 077 E01's
     CI-verified parent lengths); residue-term additions beyond
     cols union classes number exactly 0.
  5. Source sanity: payload/selector lengths 256/256, exactly one Z,
     after_Z length 211; extracted subsequence length == union size
     and its letters match the payload at the recorded positions.

Deterministic: seed 20261130 for the permutation nulls. Stdlib +
numpy only.

Output: experiments/078-parity-residues-2026-11-30/results/
        f04_union_extraction_report.json
Run only in CI. Prints exactly one summary line.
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
OUT = EXP_DIR / "results" / "f04_union_extraction_report.json"

SEED = 20261130
PERMUTATIONS = 10_000
REL_TOL = 1e-6

EXPECTED_STATISTICS = {
    "full256": 414.9997557997558,
    "after_Z": 350.7997228465978,
}

# Declared union sizes, derived from 077 E01's CI-verified parent
# lengths: |union| = |cols| + |classes| - |cols and classes| because
# every residue term is a subset of the classes-only set.
DECLARED_UNION_SIZES = {
    "full256": 135,  # 32 + 115 - 12
    "after_Z": 110,  # 26 + 95 - 11
}

COLUMNS = (4, 9)
CLASSES = ("B", "D")
SELECTOR_SYMBOLS = "BCDE"
OBJECT_NAMES = ("full256", "after_Z")

UNION_DEFINITION = (
    "UNION = {positions in columns 4 or 9 (index mod 16)} union "
    "{positions whose aligned selector class is B or D} union "
    "{positions with index == 25 (mod 32) AND class in {B, D}} union "
    "{positions with index == 22 (mod 32) AND class in {B, D}} union "
    "{positions with index == 54 (mod 64) AND class in {B, D}}; "
    "indices are payload indices into the 256-letter payload and are "
    "not reset after the after_Z cut"
)

PARENT_DEFINITIONS = [
    ("cols_only", "column in {4, 9} (index mod 16)"),
    ("classes_only", "aligned selector class in {B, D}"),
    ("res25_mod32_classesBD", "index == 25 (mod 32) and class in {B, D}"),
    ("res22_mod32_classesBD", "index == 22 (mod 32) and class in {B, D}"),
    ("res54_mod64_classesBD", "index == 54 (mod 64) and class in {B, D}"),
]
RESIDUE_TERMS = (
    "res25_mod32_classesBD",
    "res22_mod32_classesBD",
    "res54_mod64_classesBD",
)


def parent_positions(name: str, object_indices: list[int],
                     selector: str) -> list[int]:
    if name == "cols_only":
        return [i for i in object_indices if i % 16 in COLUMNS]
    if name == "classes_only":
        return [i for i in object_indices if selector[i] in CLASSES]
    if name == "res25_mod32_classesBD":
        return [
            i for i in object_indices
            if i % 32 == 25 and selector[i] in CLASSES
        ]
    if name == "res22_mod32_classesBD":
        return [
            i for i in object_indices
            if i % 32 == 22 and selector[i] in CLASSES
        ]
    if name == "res54_mod64_classesBD":
        return [
            i for i in object_indices
            if i % 64 == 54 and selector[i] in CLASSES
        ]
    raise ValueError(name)


# ---------------------------------------------------------------------------
# Row statistic -- copied VERBATIM from
# experiments/072-prime-bit-selector-2026-10-14/order_audit.py
# (functions table, prepare, score), via the identical copies in
# experiments/077-restricted-decoder-2026-11-30/scripts/
# e01_extraction_census.py and e08_second_order.py; numpy only (see
# module docstring for why import-by-path is not used).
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


def statistic(values: np.ndarray, groups: np.ndarray, classes: int) -> float:
    """Copied prepare/score applied to one (sub)sequence."""
    return score(values, groups, classes, prepare(values, groups, classes))


# ---------------------------------------------------------------------------
# Conditional permutation null (077 E08 pattern): shuffle letters
# within selector class only; the prepared expected table is invariant
# under these permutations, so it is prepared once and reused.
# ---------------------------------------------------------------------------


def conditional_null(values, rows, states, classes, observed):
    """Return (exceedances, null_mean, null_sd) over PERMUTATIONS trials.

    A fresh default_rng(SEED) stream is used for every run, exactly as
    declared (E08 pattern, with this batch's seed 20261130).
    """
    prepared = prepare(values, rows, classes)
    cells = []
    for cls in range(len(SELECTOR_SYMBOLS)):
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
        perm_statistic = score(shuffled, rows, classes, prepared)
        exceedances += perm_statistic >= observed - 1e-10
        total += perm_statistic
        total_sq += perm_statistic * perm_statistic
    mean = total / PERMUTATIONS
    sd = float(np.sqrt(max(0.0, total_sq / PERMUTATIONS - mean * mean)))
    return int(exceedances), float(mean), sd


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    payload = report_doc["payload"]
    selector = report_doc["selector"]

    checks: dict[str, bool] = {}

    # ---- Source sanity -------------------------------------------------
    checks["payload_length_256"] = bool(len(payload) == 256)
    checks["selector_length_256"] = bool(len(selector) == 256)
    checks["payload_exactly_one_Z"] = bool(payload.count("Z") == 1)
    z_index = payload.index("Z")

    objects = {
        "full256": list(range(256)),
        "after_Z": list(range(z_index + 1, 256)),
    }
    checks["after_Z_length_211"] = bool(len(objects["after_Z"]) == 211)

    alphabet = "".join(sorted(set(payload)))
    letter_value = {c: i for i, c in enumerate(alphabet)}
    selector_value = {c: i for i, c in enumerate(SELECTOR_SYMBOLS)}

    # ---- Control: full-object statistic reproduction BEFORE restriction
    reproduction = []
    for name in OBJECT_NAMES:
        idx = np.array(objects[name], dtype=int)
        values = np.array([letter_value[payload[i]] for i in idx])
        rows = idx // 16
        reproduced = statistic(values, rows, len(alphabet))
        expected = EXPECTED_STATISTICS[name]
        abs_diff = abs(reproduced - expected)
        rel_diff = abs_diff / abs(expected)
        reproduction.append(
            dict(
                object=name,
                size=int(len(idx)),
                expected_statistic=expected,
                reproduced_statistic=reproduced,
                abs_diff=abs_diff,
                rel_diff=rel_diff,
                rel_tol=REL_TOL,
                reproduced_within_tol=bool(rel_diff <= REL_TOL),
            )
        )
        checks[f"reproduction_{name}"] = bool(rel_diff <= REL_TOL)

    # ---- Union extraction, census, and union statistic per object -----
    union_records = []
    for object_name in OBJECT_NAMES:
        object_indices = objects[object_name]

        parents = {
            name: parent_positions(name, object_indices, selector)
            for name, _ in PARENT_DEFINITIONS
        }
        parent_sets = {name: set(pos) for name, pos in parents.items()}

        union_set: set[int] = set()
        for pos in parent_sets.values():
            union_set |= pos
        union_positions = sorted(union_set)
        cols_classes_union = parent_sets["cols_only"] | parent_sets[
            "classes_only"
        ]
        intersection = parent_sets["cols_only"] & parent_sets[
            "classes_only"
        ]

        # Per-object checks: superset, residue subsets, set arithmetic.
        obj_checks = {}
        for name, _ in PARENT_DEFINITIONS:
            obj_checks[f"union_superset_of_{name}"] = bool(
                parent_sets[name] <= union_set
            )
        for name in RESIDUE_TERMS:
            obj_checks[f"{name}_subset_of_classes_only"] = bool(
                parent_sets[name] <= parent_sets["classes_only"]
            )
        obj_checks["union_equals_cols_union_classes"] = bool(
            union_set == cols_classes_union
        )
        obj_checks["union_size_formula"] = bool(
            len(union_set)
            == len(parent_sets["cols_only"])
            + len(parent_sets["classes_only"])
            - len(intersection)
        )
        obj_checks["union_size_declared"] = bool(
            len(union_set) == DECLARED_UNION_SIZES[object_name]
        )
        for key, value in obj_checks.items():
            checks[f"{object_name}:{key}"] = bool(value)

        # Residue-term additions beyond cols union classes (census fact).
        residue_additions = {}
        for name in RESIDUE_TERMS:
            added = sorted(parent_sets[name] - cols_classes_union)
            residue_additions[name] = dict(
                term_size=len(parent_sets[name]),
                positions_beyond_cols_union_classes=added,
                n_beyond_cols_union_classes=len(added),
                adds_any_position_beyond_cols_union_classes=bool(added),
            )
            checks[f"{object_name}:{name}_adds_zero_beyond"] = bool(
                len(added) == 0
            )

        # Pairwise overlaps between parent sets.
        overlaps = {}
        names = [name for name, _ in PARENT_DEFINITIONS]
        for a_idx in range(len(names)):
            for b_idx in range(a_idx + 1, len(names)):
                a, b = names[a_idx], names[b_idx]
                overlaps[f"{a}__x__{b}"] = int(
                    len(parent_sets[a] & parent_sets[b])
                )

        subsequence = "".join(payload[i] for i in union_positions)
        checks[f"{object_name}:subsequence_length_eq_union_size"] = bool(
            len(subsequence) == len(union_positions)
        )
        checks[f"{object_name}:subsequence_matches_positions"] = bool(
            all(
                subsequence[k] == payload[i]
                for k, i in enumerate(union_positions)
            )
        )
        bag = Counter(subsequence)

        # Statistic reproduction on the union (descriptive, E08 pattern).
        idx = np.array(union_positions, dtype=int)
        values = np.array([letter_value[payload[i]] for i in union_positions])
        rows = idx // 16
        states = np.array([selector_value[selector[i]] for i in union_positions])
        observed = statistic(values, rows, len(alphabet))
        exceedances, null_mean, null_sd = conditional_null(
            values, rows, states, len(alphabet), observed
        )
        p_value = (exceedances + 1) / (PERMUTATIONS + 1)

        union_records.append(
            dict(
                object=object_name,
                object_size=len(object_indices),
                union_definition=UNION_DEFINITION,
                union_size=len(union_positions),
                declared_union_size=DECLARED_UNION_SIZES[object_name],
                positions=union_positions,
                subsequence=subsequence,
                selector_subsequence="".join(
                    selector[i] for i in union_positions
                ),
                sha256=hashlib.sha256(
                    subsequence.encode("ascii")
                ).hexdigest(),
                letter_bag={c: int(bag[c]) for c in sorted(bag)},
                parent_sets={
                    name: dict(
                        definition=definition,
                        size=len(parents[name]),
                        positions=parents[name],
                    )
                    for name, definition in PARENT_DEFINITIONS
                },
                parent_overlaps=overlaps,
                cols_and_classes_intersection_size=len(intersection),
                residue_term_additions_beyond_cols_union_classes=(
                    residue_additions
                ),
                union_equals_cols_union_classes=bool(
                    union_set == cols_classes_union
                ),
                per_object_checks=obj_checks,
                union_statistic=dict(
                    observed_statistic=observed,
                    null_model=(
                        "conditional permutation (072/E08 pattern): "
                        "shuffle letters within aligned selector class "
                        "only; values = payload-letter indices into "
                        "the sorted payload alphabet, row groups = "
                        "original index // 16"
                    ),
                    permutations=PERMUTATIONS,
                    seed=SEED,
                    exceedances=exceedances,
                    p_value=p_value,
                    null_mean=null_mean,
                    null_sd=null_sd,
                    descriptive_only=True,
                    note=(
                        "observed statistic and p are reported "
                        "descriptively; no signal claim is made "
                        "beyond these numbers and no threshold "
                        "verdict is applied"
                    ),
                ),
            )
        )

    all_pass = bool(all(checks.values()))

    summary = (
        "F04 union extraction: objects=2 "
        f"union_sizes full256={union_records[0]['union_size']} "
        f"after_Z={union_records[1]['union_size']} "
        f"perms/object={PERMUTATIONS} seed={SEED} "
        f"checks_all_pass={all_pass} hits=0"
    )

    report = dict(
        agent="F04",
        experiment="078-parity-residues-2026-11-30",
        script=(
            "experiments/078-parity-residues-2026-11-30/scripts/"
            "f04_union_extraction.py"
        ),
        summary=summary,
        declared_counts=dict(
            objects=2,
            parent_terms_per_object=len(PARENT_DEFINITIONS),
            residue_terms_per_object=len(RESIDUE_TERMS),
            union_subsequences=2,
            union_sizes=DECLARED_UNION_SIZES,
            permutations_per_object=PERMUTATIONS,
            permutations_total=2 * PERMUTATIONS,
        ),
        executed_counts=dict(
            objects=len(union_records),
            union_subsequences=len(union_records),
            union_sizes={
                rec["object"]: rec["union_size"] for rec in union_records
            },
            permutations_per_object=PERMUTATIONS,
            statistics_reproduced=len(reproduction),
            checks_total=len(checks),
            checks_passed=int(sum(1 for v in checks.values() if v)),
        ),
        hits=[],
        union_definition=UNION_DEFINITION,
        source=dict(
            order_report=(
                "experiments/072-prime-bit-selector-2026-10-14/"
                "order_report.json"
            ),
            payload_length=len(payload),
            selector_length=len(selector),
            sole_Z_index=z_index,
            after_Z_definition=(
                "payload indices after the sole Z (indices "
                f"{z_index + 1}..255); indices are not reset"
            ),
            columns="payload index mod 16",
            classes="aligned selector symbol at that index",
        ),
        seed=SEED,
        controls=dict(
            reproduction=reproduction,
            assertions=checks,
            all_pass=all_pass,
        ),
        unions=union_records,
        statistic_source=(
            "table/prepare/score copied verbatim from experiments/"
            "072-prime-bit-selector-2026-10-14/order_audit.py, via "
            "the identical copies in experiments/"
            "077-restricted-decoder-2026-11-30/scripts/"
            "e01_extraction_census.py and e08_second_order.py "
            "(numpy only) -- import by path not possible in CI: "
            "order_audit.py imports scipy and, via 070 probe, "
            "base58/coincurve, none of which are CI dependencies"
        ),
        limitations=(
            "Extraction census plus a descriptive statistic "
            "reproduction only: no decoding, reading, or key "
            "derivation is attempted, and no significance is claimed "
            "for the union statistic beyond the reported observed "
            "value and p."
        ),
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
