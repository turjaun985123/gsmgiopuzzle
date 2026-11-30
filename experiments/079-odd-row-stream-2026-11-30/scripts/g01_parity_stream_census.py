"""G01 (Batch 007 / Experiment 079): parity-stream extraction census.

Builds the four row-parity streams of the payload and censuses them.
No decoder is proposed, no reading is attempted, and no address
derivation / EC math is performed anywhere in this script.

OBJECTS (construction copied from experiment 077's
e01_extraction_census.py: payload + selector read from experiment
072's order_report.json; indices below are payload indices into the
256-letter payload):

  full256 = all 256 positions (original indices 0..255)
  after_Z = the 211 positions after the sole Z in the payload
            (Z is at payload index 44, so after_Z = original indices
            45..255; the in-script assertions check the sole-Z
            property and the 211 length, exactly as in E01)

ROW / PARITY INDEXING (exact, per object):

  full256: for original index i, row = i // 16, parity = row % 2.
           Rows 0..15, each of 16 positions.
  after_Z: rows are counted WITHIN the after_Z object. For the
           position at within-object offset k (0-based, k = original
           index - 45, k = 0..210), row_within = k // 16,
           parity = row_within % 2. 211 = 13 full rows of 16 plus a
           final partial row (row_within 13) of 3 positions, so the
           after_Z odd stream also takes those 3 positions
           (row_within 13 is odd). Indices are NOT carried over from
           full256 for the parity decision in after_Z; the original
           indices are still recorded per position for cross-checks.

STREAMS (4; positions taken in increasing index order -- original
index order for full256, within-object offset order for after_Z,
which is the same order):

  full256_odd    full256 positions with row parity 1   (128 letters)
  full256_even   full256 positions with row parity 0   (128 letters)
  after_Z_odd    after_Z positions with row_within parity 1
                 (6 full rows x 16 + 3 = 99 letters)
  after_Z_even   after_Z positions with row_within parity 0
                 (7 full rows x 16 = 112 letters)

For each stream the report records: positions (original indices),
within-object offsets, object-row index per position, letters (the
stream string), aligned selector letters, length, letter bag, and
sha256 of the stream string. This JSON is the cross-check reference
for G02-G08.

STATISTIC: table/prepare/score are copied VERBATIM from experiment
072's order_audit.py, exactly as copied in experiments 076's
d02_order_statistics.py and 077's e01_extraction_census.py (that
module cannot be imported in CI -- it imports scipy and, via 070's
probe, base58/coincurve, none of which are CI dependencies; these
three functions need numpy only). This script uses stdlib + numpy
only.

STREAM STATISTIC (descriptive, per stream): the copied 072 statistic
applied to the stream as its own object --
  values  = payload-letter indices into the sorted payload alphabet
            (global alphabet, as in E01/D02),
  groups  = the object-row index of each stream position
            (original index // 16 for full256; within-object
            offset // 16 for after_Z),
  classes = alphabet size.
No assertion is made on any stream statistic value.

REFINED CONDITIONAL NULL (per stream, D02 pattern): letters are
shuffled only within their aligned B/C/D/E selector class (the
selector sequence, per-class letter bags, stream positions and row
sizes are preserved exactly, so the prepared expected table is
invariant and is reused, as in D02). Exactly 10,000 permutations per
stream, each stream's run using a fresh numpy default_rng seeded
20261201, so every stream's null is independently reproducible.
Exceedance convention follows 072/D02: permuted statistic >=
observed - 1e-10. p = (exceedances + 1) / (10000 + 1); null mean and
population sd are reported. Stream-level statistics are descriptive:
no family threshold is applied in this census.

CONTROLS (asserted, exit 1 on failure):
  * payload and selector read from order_report.json have length
    256 / 256; the payload contains exactly one Z; after_Z has 211
    positions.
  * Reproduction BEFORE any restriction: the copied statistic on the
    full objects (values = payload-letter indices into the sorted
    payload alphabet, row groups = original index // 16, classes =
    alphabet size, as in E01/D02) must reproduce, within 1e-6
    relative tolerance,
      full256 = 414.9997557997558
      after_Z = 350.7997228465978
    (after_Z reproduction uses the E01/D02 full-object grouping:
    row groups = original index // 16 on the 211 retained positions;
    the within-object re-indexing applies only to the after_Z parity
    split and to the after_Z streams' own statistics.)
  * Partition: per object, the odd and even streams' position sets
    are disjoint, their union is exactly the object's position set,
    and their lengths sum to the object's length (256 / 211).

Declared counts: streams = 4 (2 objects x 2 row parities),
objects = 2, row_parities = 2, permutations_per_stream = 10000,
statistics_reproduced = 2. Expected stream lengths (arithmetic,
pre-CI): full256_odd 128, full256_even 128, after_Z_odd 99,
after_Z_even 112; the executed lengths are asserted against these.

Output: experiments/079-odd-row-stream-2026-11-30/results/
        g01_parity_stream_census_report.json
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
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/079-...
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
OUT = EXP_DIR / "results" / "g01_parity_stream_census_report.json"

SEED = 20261201
PERMUTATIONS = 10_000
REL_TOL = 1e-6

EXPECTED_STATISTICS = {
    "full256": 414.9997557997558,
    "after_Z": 350.7997228465978,
}

OBJECT_NAMES = ("full256", "after_Z")
PARITY_NAMES = ("odd", "even")  # parity index 1 = odd, 0 = even

# Stream name -> (object, parity index). Order is fixed so the
# report is deterministic.
STREAM_DEFINITIONS = [
    ("full256_odd", "full256", 1),
    ("full256_even", "full256", 0),
    ("after_Z_odd", "after_Z", 1),
    ("after_Z_even", "after_Z", 0),
]

EXPECTED_STREAM_LENGTHS = {
    "full256_odd": 128,
    "full256_even": 128,
    "after_Z_odd": 99,
    "after_Z_even": 112,
}

DECLARED_COUNTS = dict(
    streams=4,
    objects=2,
    row_parities=2,
    permutations_per_stream=PERMUTATIONS,
    statistics_reproduced=2,
)


# ---------------------------------------------------------------------------
# Row statistic -- copied VERBATIM from
# experiments/072-prime-bit-selector-2026-10-14/order_audit.py
# (functions table, prepare, score), via the identical copies in
# experiments/076-order-signal-2026-11-29/scripts/d02_order_statistics.py
# and experiments/077-restricted-decoder-2026-11-30/scripts/
# e01_extraction_census.py; numpy only (see module docstring for why
# import-by-path is not used).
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
# Refined conditional null (D02 pattern): shuffle letters only within
# their aligned selector class, within the stream.
# ---------------------------------------------------------------------------


def refined_conditional_null(values, groups, states, classes, observed):
    """Return (exceedances, null_mean, null_sd) over PERMUTATIONS trials.

    A fresh default_rng(SEED) stream is used for every run, exactly as
    declared in D02. The prepared expected table is invariant under
    these permutations (row sizes and overall letter counts are
    preserved), mirroring 072/D02's reuse of one prepared table.
    """
    prepared = prepare(values, groups, classes)
    cells = []
    for cls in range(4):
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
        perm_statistic = score(shuffled, groups, classes, prepared)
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

    # ---- Source assertions (E01 pattern) --------------------------------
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

    # Object-row index per position, per object (see module docstring):
    # full256 rows = original index // 16; after_Z rows are counted
    # within the object, row_within = within-object offset // 16.
    object_rows = {
        "full256": {i: i // 16 for i in objects["full256"]},
        "after_Z": {
            i: k // 16 for k, i in enumerate(objects["after_Z"])
        },
    }

    # ---- Control: full-object reproduction BEFORE any restriction -----
    reproduction = []
    for name in OBJECT_NAMES:
        idx = np.array(objects[name], dtype=int)
        values = np.array([letter_value[payload[i]] for i in idx])
        rows = idx // 16  # full-object grouping, as in E01/D02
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

    # ---- Build the 4 parity streams --------------------------------------
    streams = []
    stream_positions = {}  # stream name -> list of original indices
    for stream_name, object_name, parity in STREAM_DEFINITIONS:
        object_indices = objects[object_name]
        rows_by_index = object_rows[object_name]
        chosen = [
            i for i in object_indices if rows_by_index[i] % 2 == parity
        ]
        letters = "".join(payload[i] for i in chosen)
        assert len(letters) == EXPECTED_STREAM_LENGTHS[stream_name], (
            f"{stream_name}: length {len(letters)} != "
            f"{EXPECTED_STREAM_LENGTHS[stream_name]}"
        )
        bag = Counter(letters)
        assert sum(bag.values()) == len(letters)
        stream_positions[stream_name] = chosen

        idx = np.array(chosen, dtype=int)
        values = np.array([letter_value[c] for c in letters])
        groups = np.array([rows_by_index[i] for i in chosen], dtype=int)
        states = np.array([selector_value[selector[i]] for i in chosen])
        observed = statistic(values, groups, len(alphabet))
        exceedances, null_mean, null_sd = refined_conditional_null(
            values, groups, states, len(alphabet), observed
        )
        p_value = (exceedances + 1) / (PERMUTATIONS + 1)

        streams.append(
            dict(
                stream=stream_name,
                object=object_name,
                row_parity=PARITY_NAMES[0] if parity == 1 else PARITY_NAMES[1],
                parity_index=parity,
                row_definition=(
                    "row = original index // 16"
                    if object_name == "full256"
                    else "row = within-object offset // 16 "
                    "(offset = original index - "
                    f"{z_index + 1}); rows counted within after_Z"
                ),
                length=len(letters),
                positions=[int(i) for i in chosen],
                within_object_offsets=[
                    int(i - objects[object_name][0]) for i in chosen
                ],
                object_rows=[int(rows_by_index[i]) for i in chosen],
                letters=letters,
                selector_letters="".join(selector[i] for i in chosen),
                letter_bag={c: int(bag[c]) for c in sorted(bag)},
                sha256=hashlib.sha256(
                    letters.encode("ascii")
                ).hexdigest(),
                statistic=observed,
                statistic_definition=(
                    "072 statistic (copied table/prepare/score) on the "
                    "stream as its own object: values = payload-letter "
                    "indices into the sorted payload alphabet, groups "
                    "= object-row index per position (see "
                    "row_definition), classes = alphabet size"
                ),
                refined_conditional_null=dict(
                    design=(
                        "letters shuffled only within their aligned "
                        "B/C/D/E selector class, within the stream; "
                        "selector sequence, per-class letter bags, "
                        "stream positions and row sizes preserved "
                        "(D02 pattern)"
                    ),
                    permutations=PERMUTATIONS,
                    seed=SEED,
                    exceedances=exceedances,
                    exceedance_rule="permuted statistic >= observed - 1e-10",
                    null_mean=null_mean,
                    null_sd=null_sd,
                    p_value=p_value,
                    p_mc_standard_error=float(
                        np.sqrt(
                            p_value * (1 - p_value) / (PERMUTATIONS + 1)
                        )
                    ),
                ),
            )
        )

    assert len(streams) == DECLARED_COUNTS["streams"], (
        f"built {len(streams)} streams != {DECLARED_COUNTS['streams']}"
    )

    # ---- Control: odd + even streams partition each object exactly -----
    partition = []
    for object_name in OBJECT_NAMES:
        odd_name = f"{object_name}_odd"
        even_name = f"{object_name}_even"
        odd_set = set(stream_positions[odd_name])
        even_set = set(stream_positions[even_name])
        object_set = set(objects[object_name])
        checks = dict(
            object=object_name,
            odd_length=len(odd_set),
            even_length=len(even_set),
            object_length=len(object_set),
            positions_disjoint=bool(odd_set.isdisjoint(even_set)),
            union_equals_object=bool(odd_set | even_set == object_set),
            lengths_sum_to_object=bool(
                len(odd_set) + len(even_set) == len(object_set)
            ),
        )
        assert checks["positions_disjoint"], object_name
        assert checks["union_equals_object"], object_name
        assert checks["lengths_sum_to_object"], object_name
        partition.append(checks)

    by_stream = {entry["stream"]: entry for entry in streams}
    summary = (
        "G01 parity-stream census: streams=4 "
        f"(full256_odd={by_stream['full256_odd']['length']}, "
        f"full256_even={by_stream['full256_even']['length']}, "
        f"after_Z_odd={by_stream['after_Z_odd']['length']}, "
        f"after_Z_even={by_stream['after_Z_even']['length']}); "
        f"reproduction full256={reproduction[0]['reproduced_statistic']:.4f}, "
        f"after_Z={reproduction[1]['reproduced_statistic']:.4f} "
        f"(rel tol {REL_TOL}); partition OK; "
        f"stream p: full256_odd={by_stream['full256_odd']['refined_conditional_null']['p_value']:.5f}, "
        f"full256_even={by_stream['full256_even']['refined_conditional_null']['p_value']:.5f}, "
        f"after_Z_odd={by_stream['after_Z_odd']['refined_conditional_null']['p_value']:.5f}, "
        f"after_Z_even={by_stream['after_Z_even']['refined_conditional_null']['p_value']:.5f} "
        f"({PERMUTATIONS} perms/stream, seed {SEED}); hits=0"
    )

    report = dict(
        agent="G01",
        experiment="079-odd-row-stream-2026-11-30",
        script=(
            "experiments/079-odd-row-stream-2026-11-30/scripts/"
            "g01_parity_stream_census.py"
        ),
        summary=summary,
        declared_counts=DECLARED_COUNTS,
        executed_counts=dict(
            streams=len(streams),
            objects=len(OBJECT_NAMES),
            row_parities=len(PARITY_NAMES),
            permutations_per_stream=PERMUTATIONS,
            statistics_reproduced=len(reproduction),
        ),
        counts=dict(
            streams=len(streams),
            objects=len(OBJECT_NAMES),
            row_parities=len(PARITY_NAMES),
            permutations_per_stream=PERMUTATIONS,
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
                f"{z_index + 1}..255)"
            ),
        ),
        construction=dict(
            full256=(
                "all 256 positions; row = original index // 16, "
                "parity = row % 2; odd stream = rows 1,3,...,15, "
                "even stream = rows 0,2,...,14 (128 letters each)"
            ),
            after_Z=(
                "211 positions after the sole Z; rows counted WITHIN "
                "the object: offset k = original index - "
                f"{z_index + 1} (0..210), row_within = k // 16, "
                "parity = row_within % 2; 211 = 13 full rows + 3, so "
                "odd stream = rows_within 1,3,5,7,9,11 (96) + "
                "row_within 13 (3) = 99, even stream = rows_within "
                "0,2,4,6,8,10,12 = 112"
            ),
            stream_order=(
                "positions in increasing original-index order "
                "(equivalently increasing within-object offset order "
                "for after_Z)"
            ),
        ),
        seed=SEED,
        reproduction=reproduction,
        partition_checks=partition,
        streams=streams,
        statistic_source=(
            "table/prepare/score copied verbatim from experiments/"
            "072-prime-bit-selector-2026-10-14/order_audit.py, via the "
            "identical copies in experiments/076-order-signal-"
            "2026-11-29/scripts/d02_order_statistics.py and "
            "experiments/077-restricted-decoder-2026-11-30/scripts/"
            "e01_extraction_census.py (numpy only) -- import by path "
            "not possible in CI: order_audit.py imports scipy and, "
            "via 070 probe, base58/coincurve, none of which are CI "
            "dependencies"
        ),
        null_model=(
            "refined conditional permutation null (D02 pattern): "
            "letters shuffled only within their aligned B/C/D/E "
            "selector class, within each stream; 10000 permutations "
            "per stream, fresh default_rng(20261201) per stream; "
            "p = (exceedances + 1) / (10000 + 1), exceedance = "
            "permuted statistic >= observed - 1e-10"
        ),
        limitations=(
            "Extraction census only: stream statistics are "
            "descriptive (no family threshold is applied here), no "
            "decoding, reading, or key derivation is attempted, and "
            "no fitted offsets are used."
        ),
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
