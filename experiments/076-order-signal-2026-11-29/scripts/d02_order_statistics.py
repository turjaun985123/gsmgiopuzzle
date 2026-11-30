"""D02 (Batch 004 / Experiment 076): order-signal statistics I.

Statistics-first; NO new decoder is proposed and NO address derivation /
EC math is performed anywhere in this script.

Part 1 -- REPRODUCTION of experiment 072's conditional row statistic.
  The three fixed objects of 072 are rebuilt exactly as in
  experiments/072-prime-bit-selector-2026-10-14/order_audit.py:

    payload   = even256 letters (order_report.json "payload")
    selector  = aligned B/C/D/E string (order_report.json "selector")
    source_pairs ("keep") = pair indices retained after I/O removal,
                rebuilt from the primary page exactly as
                experiments/070-binary-partitions-2026-10-13/probe.py
                inputs() builds them (see build_inputs below)
    masks     = full256:          all 256 positions
                after_SHA_header: source_pairs >= 10   (247 letters)
                after_Z:          source_pairs >= 49   (211 letters)

  Indices are NOT reset after a cut: the row group of a retained letter
  is (original even256 index) // 16, i.e. the original 16-column row
  labels (and, in 072, the first128/last128 half labels) stay fixed.
  Only the row statistic is reproduced here, per the D02 assignment.

  The reproduced row statistics are compared against the values stored
  in order_report.json records (statistics.original_rows.observed;
  identical under both of 072's nulls) with 1e-6 relative tolerance.
  Recorded reference values: full256 = 414.9998 (414.9997557997558),
  after_SHA_header = 418.3309 (418.33093424869946),
  after_Z = 350.7997 (350.7997228465978).

  STATISTIC SOURCE DECISION: copied verbatim, NOT imported.
  order_audit.py cannot be imported in this repo's CI environment: it
  does "from scipy.stats import chi2_contingency" and
  "from probe import inputs, O" (070), whose chain imports base58 and
  coincurve via 069's offline_oracle. Neither scipy, base58 nor
  coincurve is in pyproject.toml dependencies or in the CI install list
  (.github/workflows/ci.yml installs numpy only, among numeric deps).
  The three statistic functions table/prepare/score are therefore
  copied VERBATIM from 072's order_audit.py below, with attribution;
  they depend only on numpy, which CI does install. The input
  construction (square/decode/keep) is likewise re-expressed with the
  standard library only, copied from 069 bifid_audit.py / 070 probe.py
  with attribution, and the rebuilt payload/selector are checked for
  exact string equality against order_report.json before any statistic
  is computed.

Part 2 -- REFINED NULL (after_Z and full256 only).
  072's conditional model shuffles letters only within their aligned
  B/C/D/E selector class. The refined model additionally shuffles only
  WITHIN SOURCE SPANS: a letter may move only inside its
  (source-span segment x selector class) cell.

  Source-span mapping (per 071, REPORT.md + source_probe.py): the two
  TAIL source spans are TAIL570[49:285] and TAIL570[334:570]. In the
  whole-period Bifid decode, pair i of the even/odd rails is formed
  from TAIL offsets i and 285+i (071: the unique H/H pair is "at pair
  48, original source offsets 48 and 333" = 48 and 48+285). Hence
  TAIL offset in [49:285]  <=> pair index i in [49:285], and
  TAIL offset in [334:570] = [285+49 : 285+285] <=> pair index i >= 49.
  Both spans therefore select exactly the retained positions with
  source_pair >= 49 -- the decoded suffix segment (segment 1); the
  remaining retained positions (source_pair < 49, TAIL offsets
  [0:49] and [285:334], outside both spans) form segment 0.
  For after_Z every retained position is in segment 1, so its refined
  null coincides with 072's conditional (within-selector) null apart
  from trial count and seed; for full256 the refined null is strictly
  stronger (it also freezes the segment x selector letter allocation).

  Exactly 10,000 permutations per object; RNG numpy default_rng seeded
  20261129, a fresh identically-seeded stream per refined-null run
  (objects and controls), so every run is independently reproducible.
  Exceedance convention follows 072: statistic >= observed - 1e-10.
  Refined p-value = (exceedances + 1) / (10000 + 1); null mean and
  population sd are reported in 072's form.

Part 3 -- CONTROLS (full256 layout, same refined-null design, 10,000
  permutations each).
  Positive: synthetic strongly ordered payload -- the real full256
  letter bag sorted ascending and assigned in original-index
  (row-major) order over the same 16-column layout, keeping the real
  selector/segment structure. Criterion: refined p <= 0.001.
  Negative: one fully shuffled version of the real full256 payload
  (single unrestricted permutation drawn from a fresh
  default_rng(20261129) stream -- the same seed stream), then the
  refined null is run on it. Criterion (expected): refined p > 0.05.

Exit discipline: exit 0 always (record, never assert) EXCEPT exit 1 if
reproduction fails on any object (recorded value not matched within
1e-6 relative, or the rebuilt payload/selector differ from
order_report.json) -- that would invalidate the batch's basis.

Output: experiments/076-order-signal-2026-11-29/results/
        d02_order_statistics_report.json
Run only in CI. Prints a one-line summary.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/076-...
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
PRIMARY_PAGE = ROOT / "raw/web/live/salphaseion/response.bin"
OUT = EXP_DIR / "results" / "d02_order_statistics_report.json"

SEED = 20261129
PERMUTATIONS = 10_000
REL_TOL = 1e-6

OBJECT_NAMES = ("full256", "after_SHA_header", "after_Z")
REFINED_OBJECTS = ("full256", "after_Z")

# ---------------------------------------------------------------------------
# Row statistic -- copied VERBATIM from
# experiments/072-prime-bit-selector-2026-10-14/order_audit.py
# (functions table, prepare, score; attribution per the D02 assignment:
# import-by-path is not possible in CI because 072's module imports
# scipy and, via 070's probe, base58/coincurve, none of which are CI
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
# Input construction -- standard-library re-expression of
# experiments/070-binary-partitions-2026-10-13/probe.py inputs(), with
# square()/decode() copied verbatim from
# experiments/069-prime-balance-2026-10-13/bifid_audit.py.
# (070's probe imports 069's offline_oracle, which needs base58 and
# coincurve; neither is a CI dependency, and no oracle function is
# needed for this statistics task.)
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
# Refined null: permutations within (source-span segment x selector
# class) cells only.
# ---------------------------------------------------------------------------


def refined_null(values, rows, segments, states, classes, observed):
    """Return (exceedances, null_mean, null_sd) over PERMUTATIONS trials.

    A fresh default_rng(SEED) stream is used for every run, exactly as
    declared. The prepared expected table is invariant under these
    permutations (row sizes and overall letter counts are preserved),
    mirroring 072's reuse of one prepared table per object.
    """
    prepared = prepare(values, rows, classes)
    cells = []
    for seg in (0, 1):
        for cls in range(4):
            positions = np.flatnonzero((segments == seg) & (states == cls))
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


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    payload = report_doc["payload"]
    selector = report_doc["selector"]

    built = build_inputs()
    construction_ok = (
        built["payload"] == payload and built["selector"] == selector
    )

    # Recorded row statistics from 072's records (observed is identical
    # under both nulls; take the first record per object and verify the
    # second agrees exactly when present).
    recorded = {}
    for record in report_doc["records"]:
        value = record["statistics"]["original_rows"]["observed"]
        if record["object"] in recorded:
            assert recorded[record["object"]] == value
        recorded[record["object"]] = value

    alphabet = "".join(sorted(set(payload)))
    classes = len(alphabet)
    vals = np.array([alphabet.index(c) for c in payload])
    original_indices = np.arange(256)
    selectors = np.array(["BCDE".index(c) for c in selector])
    source_pairs = np.array(built["keep"])
    # Source-span segment per original position: 1 iff source_pair >= 49
    # (both TAIL spans [49:285] and [334:570] select exactly these
    # pairs; see module docstring), else 0.
    segments_all = (source_pairs >= 49).astype(int)

    masks = {
        "full256": np.ones(256, dtype=bool),
        "after_SHA_header": source_pairs >= 10,
        "after_Z": source_pairs >= 49,
    }
    assert [int(mask.sum()) for mask in masks.values()] == [256, 247, 211]

    # ---- Part 1: reproduction -------------------------------------------
    reproduction = []
    objects = {}
    n_exact = 0
    for name in OBJECT_NAMES:
        mask = masks[name]
        v = vals[mask]
        rows = original_indices[mask] // 16
        reproduced = score(v, rows, classes, prepare(v, rows, classes))
        rec = recorded[name]
        abs_diff = abs(reproduced - rec)
        rel_diff = abs_diff / abs(rec) if rec else abs_diff
        exact = bool(construction_ok and rel_diff <= REL_TOL)
        n_exact += int(exact)
        reproduction.append(
            dict(
                object=name,
                size=int(mask.sum()),
                recorded_statistic=rec,
                reproduced_statistic=reproduced,
                abs_diff=abs_diff,
                rel_diff=rel_diff,
                rel_tol=REL_TOL,
                reproduced_exact=exact,
            )
        )
        objects[name] = dict(
            values=v,
            rows=rows,
            states=selectors[mask],
            segments=segments_all[mask],
            statistic=reproduced,
        )

    reproduction_ok = construction_ok and n_exact == len(OBJECT_NAMES)

    # ---- Part 2: refined null -------------------------------------------
    refined = []
    for name in REFINED_OBJECTS:
        obj = objects[name]
        exceedances, mean, sd = refined_null(
            obj["values"],
            obj["rows"],
            obj["segments"],
            obj["states"],
            classes,
            obj["statistic"],
        )
        refined.append(
            dict(
                object=name,
                size=int(len(obj["values"])),
                statistic=obj["statistic"],
                null_mean=mean,
                null_sd=sd,
                exceedances=exceedances,
                permutations=PERMUTATIONS,
                p_value=(exceedances + 1) / (PERMUTATIONS + 1),
                seed=SEED,
                design=(
                    "permutations within (source-span segment x aligned "
                    "B/C/D/E selector class) cells only; segment 1 = "
                    "source_pair >= 49 (TAIL spans [49:285] and "
                    "[334:570]), segment 0 = source_pair < 49"
                ),
            )
        )

    # ---- Part 3: controls on the full256 layout --------------------------
    full = objects["full256"]

    # Positive: real letter bag sorted ascending, assigned in
    # original-index (row-major) order over the same 16-column layout.
    positive_values = np.sort(full["values"])
    positive_statistic = score(
        positive_values,
        full["rows"],
        classes,
        prepare(positive_values, full["rows"], classes),
    )
    exc, mean, sd = refined_null(
        positive_values,
        full["rows"],
        full["segments"],
        full["states"],
        classes,
        positive_statistic,
    )
    positive_p = (exc + 1) / (PERMUTATIONS + 1)
    positive = dict(
        construction=(
            "full256 letter bag sorted ascending, assigned in "
            "original-index (row-major) order; real selector and "
            "segment structure retained"
        ),
        statistic=positive_statistic,
        null_mean=mean,
        null_sd=sd,
        exceedances=exc,
        permutations=PERMUTATIONS,
        p_value=positive_p,
        criterion="p_value <= 0.001",
        passed=bool(positive_p <= 0.001),
    )

    # Negative: one fully shuffled version of the real payload (single
    # unrestricted permutation from a fresh default_rng(SEED) stream),
    # then the same refined null on the shuffled payload.
    shuffle_rng = np.random.default_rng(SEED)
    negative_values = shuffle_rng.permutation(full["values"])
    negative_statistic = score(
        negative_values,
        full["rows"],
        classes,
        prepare(negative_values, full["rows"], classes),
    )
    exc, mean, sd = refined_null(
        negative_values,
        full["rows"],
        full["segments"],
        full["states"],
        classes,
        negative_statistic,
    )
    negative_p = (exc + 1) / (PERMUTATIONS + 1)
    negative = dict(
        construction=(
            "single unrestricted permutation of the real full256 "
            "payload drawn from default_rng(20261129); refined null "
            "then run on the shuffled payload"
        ),
        statistic=negative_statistic,
        null_mean=mean,
        null_sd=sd,
        exceedances=exc,
        permutations=PERMUTATIONS,
        p_value=negative_p,
        criterion="p_value > 0.05 (expected)",
        passed=bool(negative_p > 0.05),
    )

    controls = dict(
        positive_ordered=positive,
        negative_shuffled=negative,
        all_pass=bool(positive["passed"] and negative["passed"]),
    )

    refined_by_object = {entry["object"]: entry for entry in refined}
    summary = (
        f"D02 reproduction {n_exact}/3 exact (construction_ok="
        f"{construction_ok}); refined p after_Z="
        f"{refined_by_object['after_Z']['p_value']:.5f}, full256="
        f"{refined_by_object['full256']['p_value']:.5f} "
        f"({PERMUTATIONS} perms, seed {SEED}); controls all_pass="
        f"{controls['all_pass']}; hits=0"
    )

    report = dict(
        agent="D02",
        experiment="076-order-signal-2026-11-29",
        script=(
            "experiments/076-order-signal-2026-11-29/scripts/"
            "d02_order_statistics.py"
        ),
        summary=summary,
        declared_counts=dict(
            objects=3, permutations_per_null=10000, refined_null_objects=2
        ),
        executed_counts=dict(
            objects=len(reproduction),
            permutations_per_null=PERMUTATIONS,
            refined_null_objects=len(refined),
            statistics_reproduced_exact=n_exact,
        ),
        controls=controls,
        hits=[],
        reproduction=reproduction,
        refined_null=refined,
        statistic_source=(
            "copied verbatim from experiments/072-prime-bit-selector-"
            "2026-10-14/order_audit.py (table/prepare/score, numpy only) "
            "-- import by path not possible in CI: order_audit.py "
            "imports scipy and, via 070 probe, base58/coincurve, none "
            "of which are CI dependencies"
        ),
        construction=dict(
            payload_matches_order_report=bool(built["payload"] == payload),
            selector_matches_order_report=bool(
                built["selector"] == selector
            ),
            source_pairs_rebuilt=(
                "keep list rebuilt stdlib-only from raw/web/live/"
                "salphaseion/response.bin exactly as 070 probe.py "
                "inputs() (Bifid square/decode copied from 069 "
                "bifid_audit.py)"
            ),
            masks="full256: all; after_SHA_header: source_pairs>=10; "
            "after_Z: source_pairs>=49 (072 order_audit.py, indices "
            "not reset, rows = original_index//16)",
            source_span_mapping=(
                "pair i <-> TAIL offsets i and 285+i (071); spans "
                "[49:285] and [334:570]=[285+49:285+285] jointly select "
                "exactly source_pair>=49 as segment 1"
            ),
        ),
        seed=SEED,
        limitations=(
            "Fixed historical groups and marker cuts from 072; refined "
            "null is a conditional permutation model, not a decoding "
            "claim. For after_Z the refined (segment x selector) null "
            "coincides with 072's within-selector null because every "
            "retained after-Z position lies in segment 1."
        ),
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0 if reproduction_ok else 1


if __name__ == "__main__":
    sys.exit(main())
