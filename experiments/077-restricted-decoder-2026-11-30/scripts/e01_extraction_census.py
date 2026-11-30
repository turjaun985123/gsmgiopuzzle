"""E01 (Batch 005 / Experiment 077): extraction census.

Builds the restricted subsequences byte-exactly from experiment 072's
order_report.json and censuses them. No decoder is proposed, no reading
is attempted, and no address derivation / EC math is performed anywhere
in this script.

Objects (indices are payload indices into the 256-letter payload; they
are NOT reset after the cut):

  full256 = all 256 positions
  after_Z = the 211 positions after the sole Z in the payload
            (Z is at payload index 44, so after_Z = indices 45..255;
            the in-script assertions check the sole-Z property, the
            211 length, and that the copied statistic reproduces the
            recorded after_Z value, which is the CI check that this
            cut is the 072/D02 after_Z object)

Sets (per object; columns = payload index mod 16, classes = the aligned
selector symbol at that index, per 076 D04's localisation to columns
{4, 9} and classes {B, D}):

  cols_only        column in {4, 9}
  classes_only     selector class in {B, D}
  cols_and_classes column in {4, 9} AND selector class in {B, D}
  col4_only        column == 4
  col9_only        column == 9
  class_B_only     selector class == B
  class_D_only     selector class == D

2 objects x 7 sets = 14 subsequences. For each: length, letter bag
(sorted counts), sha256 of the subsequence string, the subsequence
string itself, its original indices, and its own statistic value(s)
descriptively (see below; no null is computed for them).

STATISTIC: table/prepare/score are copied VERBATIM from experiment
072's order_audit.py, exactly as copied in experiment 076's
d02_order_statistics.py (attribution per that script: order_audit.py
cannot be imported in CI -- it imports scipy and, via 070's probe,
base58/coincurve, none of which are CI dependencies; these three
functions need numpy only). This script uses stdlib + numpy only.

REPRODUCTION (asserted, exit 1 on failure): the copied statistic on
the full objects must reproduce, within 1e-6 relative tolerance,
  full256 = 414.9997557997558
  after_Z = 350.7997228465978
with values = payload-letter indices into the sorted payload alphabet,
row groups = original index // 16, classes argument = alphabet size,
exactly as in D02.

DESCRIPTIVE restricted statistics (recorded only, never asserted, no
null): for each restricted subsequence two values are recorded so the
construction is unambiguous --
  statistic_rows_x_letters:
      the reproduced statistic's own construction restricted to the
      subsequence: values = payload-letter indices (global sorted
      alphabet), row groups = original index // 16,
      classes argument = alphabet size.
  statistic_rows_x_selector_classes:
      values = aligned selector-class indices ("BCDE".index),
      row groups = original index // 16, classes argument = 4.

Other in-script assertions (exit 1 on failure):
  * payload and selector read from order_report.json have length
    256 / 256; the payload contains exactly one Z; after_Z has 211
    positions.
  * Per object: cols_only length == col4_only + col9_only lengths;
    classes_only length == class_B_only + class_D_only lengths;
    cols_and_classes length <= each parent set's length (cols_only
    and classes_only; also recorded against the singleton parents).

Seed convention 20261129 is recorded for batch uniformity; this census
uses no randomness and no permutations.

Output: experiments/077-restricted-decoder-2026-11-30/results/
        e01_extraction_census_report.json
Run only in CI. Prints a one-line summary.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/077-...
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
OUT = EXP_DIR / "results" / "e01_extraction_census_report.json"

SEED = 20261129
REL_TOL = 1e-6

EXPECTED_STATISTICS = {
    "full256": 414.9997557997558,
    "after_Z": 350.7997228465978,
}

COLUMNS = (4, 9)
CLASSES = ("B", "D")

# Set name -> predicate(column, selector_class). Order is fixed so the
# report is deterministic.
SET_DEFINITIONS = [
    ("cols_only", "column in {4, 9}"),
    ("classes_only", "selector class in {B, D}"),
    ("cols_and_classes", "column in {4, 9} and selector class in {B, D}"),
    ("col4_only", "column == 4"),
    ("col9_only", "column == 9"),
    ("class_B_only", "selector class == B"),
    ("class_D_only", "selector class == D"),
]


def in_set(name: str, column: int, selector_class: str) -> bool:
    if name == "cols_only":
        return column in COLUMNS
    if name == "classes_only":
        return selector_class in CLASSES
    if name == "cols_and_classes":
        return column in COLUMNS and selector_class in CLASSES
    if name == "col4_only":
        return column == 4
    if name == "col9_only":
        return column == 9
    if name == "class_B_only":
        return selector_class == "B"
    if name == "class_D_only":
        return selector_class == "D"
    raise ValueError(name)


# ---------------------------------------------------------------------------
# Row statistic -- copied VERBATIM from
# experiments/072-prime-bit-selector-2026-10-14/order_audit.py
# (functions table, prepare, score), via the identical copy in
# experiments/076-order-signal-2026-11-29/scripts/d02_order_statistics.py;
# numpy only (see module docstring for why import-by-path is not used).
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


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    payload = report_doc["payload"]
    selector = report_doc["selector"]

    # ---- Assertion (3): source lengths and the after_Z cut --------------
    assert len(payload) == 256, f"payload length {len(payload)} != 256"
    assert len(selector) == 256, f"selector length {len(selector)} != 256"
    assert payload.count("Z") == 1, "payload must contain exactly one Z"
    z_index = payload.index("Z")

    objects = {
        "full256": list(range(256)),
        "after_Z": list(range(z_index + 1, 256)),
    }
    assert len(objects["after_Z"]) == 211, (
        f"after_Z length {len(objects['after_Z'])} != 211"
    )

    alphabet = "".join(sorted(set(payload)))
    letter_value = {c: i for i, c in enumerate(alphabet)}
    selector_value = {c: i for i, c in enumerate("BCDE")}

    # ---- Assertion (1): reproduction of the copied 072 statistic --------
    reproduction = []
    for name in ("full256", "after_Z"):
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
            )
        )
        assert rel_diff <= REL_TOL, (
            f"{name}: reproduced statistic {reproduced} differs from "
            f"expected {expected} by rel {rel_diff} > {REL_TOL}"
        )

    # ---- Extraction census: 2 objects x 7 sets = 14 subsequences --------
    subsequences = []
    lengths = {}  # (object, set name) -> length, for assertion (2)
    for object_name in ("full256", "after_Z"):
        object_indices = objects[object_name]
        for set_name, definition in SET_DEFINITIONS:
            chosen = [
                i
                for i in object_indices
                if in_set(set_name, i % 16, selector[i])
            ]
            subsequence = "".join(payload[i] for i in chosen)
            bag = Counter(subsequence)
            idx = np.array(chosen, dtype=int)
            letter_values = np.array([letter_value[c] for c in subsequence])
            selector_values = np.array(
                [selector_value[selector[i]] for i in chosen]
            )
            rows = idx // 16
            entry = dict(
                object=object_name,
                set=set_name,
                definition=definition,
                length=len(subsequence),
                indices=[int(i) for i in chosen],
                subsequence=subsequence,
                selector_subsequence="".join(selector[i] for i in chosen),
                letter_bag={c: int(bag[c]) for c in sorted(bag)},
                sha256=hashlib.sha256(
                    subsequence.encode("ascii")
                ).hexdigest(),
                statistic_rows_x_letters=statistic(
                    letter_values, rows, len(alphabet)
                ),
                statistic_rows_x_selector_classes=statistic(
                    selector_values, rows, 4
                ),
            )
            assert entry["length"] == sum(entry["letter_bag"].values())
            subsequences.append(entry)
            lengths[(object_name, set_name)] = entry["length"]

    assert len(subsequences) == 14, (
        f"built {len(subsequences)} subsequences != 14"
    )

    # ---- Assertion (2): length consistency per object -------------------
    consistency = []
    for object_name in ("full256", "after_Z"):
        cols = lengths[(object_name, "cols_only")]
        col4 = lengths[(object_name, "col4_only")]
        col9 = lengths[(object_name, "col9_only")]
        classes_len = lengths[(object_name, "classes_only")]
        class_b = lengths[(object_name, "class_B_only")]
        class_d = lengths[(object_name, "class_D_only")]
        inter = lengths[(object_name, "cols_and_classes")]
        checks = dict(
            object=object_name,
            cols_only=cols,
            col4_plus_col9=col4 + col9,
            cols_only_equals_col4_plus_col9=bool(cols == col4 + col9),
            classes_only=classes_len,
            class_B_plus_class_D=class_b + class_d,
            classes_only_equals_B_plus_D=bool(
                classes_len == class_b + class_d
            ),
            cols_and_classes=inter,
            intersection_le_each_parent=bool(
                inter <= cols and inter <= classes_len
            ),
        )
        assert checks["cols_only_equals_col4_plus_col9"], object_name
        assert checks["classes_only_equals_B_plus_D"], object_name
        assert checks["intersection_le_each_parent"], object_name
        consistency.append(checks)

    summary = (
        "E01 extraction census: 14 subsequences (2 objects x 7 sets); "
        f"reproduction full256={reproduction[0]['reproduced_statistic']:.4f}, "
        f"after_Z={reproduction[1]['reproduced_statistic']:.4f} "
        f"(rel tol {REL_TOL}); length consistency OK; hits=0"
    )

    report = dict(
        agent="E01",
        experiment="077-restricted-decoder-2026-11-30",
        script=(
            "experiments/077-restricted-decoder-2026-11-30/scripts/"
            "e01_extraction_census.py"
        ),
        summary=summary,
        declared_counts=dict(
            objects=2,
            sets_per_object=7,
            subsequences=14,
        ),
        executed_counts=dict(
            objects=len(objects),
            sets_per_object=len(SET_DEFINITIONS),
            subsequences=len(subsequences),
            statistics_reproduced=len(reproduction),
        ),
        hits=[],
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
        seed_note=(
            "batch seed convention only; this census uses no randomness "
            "and no permutations"
        ),
        reproduction=reproduction,
        length_consistency=consistency,
        subsequences=subsequences,
        statistic_source=(
            "table/prepare/score copied verbatim from experiments/"
            "072-prime-bit-selector-2026-10-14/order_audit.py, via the "
            "identical copy in experiments/076-order-signal-2026-11-29/"
            "scripts/d02_order_statistics.py (numpy only) -- import by "
            "path not possible in CI: order_audit.py imports scipy "
            "and, via 070 probe, base58/coincurve, none of which are "
            "CI dependencies"
        ),
        descriptive_statistics_note=(
            "statistic_rows_x_letters and "
            "statistic_rows_x_selector_classes per subsequence are "
            "descriptive only: computed with the copied prepare/score, "
            "row groups = original index // 16; no null is computed "
            "and no assertion is made on them"
        ),
        limitations=(
            "Extraction census only: no decoding, reading, or key "
            "derivation is attempted, and no significance is claimed "
            "for the descriptive restricted statistics."
        ),
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
