"""J05 (Batch 009 / Experiment 081): cross-object consistency.

Question (pre-registered in agents/J05.md BEFORE this script was written):
is after_Z's within-class order exactly the restriction of full256's
within-class order to the surviving positions?

Canonical objects (binding):
  payload = 256 letters (23-letter alphabet; value = index in sorted
  alphabet), aligned selector B/C/D/E, source_pair (keep index) per
  position, from D02's construction. full256 = all 256 positions.
  after_Z = the 211 positions with source_pair >= 49, original
  order/indices retained, never reset.
  Per class c: order_c(O) = the within-class indices of object O sorted
  by (letter value, index) -- the stable ascending sort, expressed as
  the sequence of ORIGINAL payload indices in sorted order.

Exact test: for each class c, restrict order_c(full256) to the indices
surviving in after_Z (relative order preserved) and compare it EXACTLY
with order_c(after_Z) computed independently from the after_Z
subsequence. Statistic: D_c = number of discordant pairs (Kendall-tau
distance) between the two sequences; D = sum D_c. Verdict: YES iff
D == 0 for every class (exact restriction), NO otherwise, with
per-class D_c recorded.

Calibration: null distribution of D under within-class shuffles of the
after_Z letters (positions, classes and retained original indices
fixed; letter multiset within each class preserved), recomputed each
trial against the same fixed restricted full256 orders. RNG numpy
default_rng(20261206), 10,000 trials. p = fraction of trials with
D_null <= D_observed (plain fraction, no +1 correction), plus null
mean and population sd.

Controls (folded into controls.all_pass; exit 1 if any fails):
  (a) construction verification -- payload/selector rebuilt by
      build_inputs equal order_report.json exactly; after_Z size 211;
      per-class surviving counts sum to 211;
  (b) synthetic YES fixture -- toy pair recorded in agents/J05.md whose
      sub-object is constructed AS a restriction of the full object;
      the test must return D = 0 / YES;
  (c) synthetic NO fixture -- same toy with the letters at indices 1
      and 6 swapped in the sub-object only; the test must return the
      hand-computed D = 2 / NO (D_X = 2, D_Y = 0).

Statistics-first: NO address derivation and NO EC math anywhere in
this script; hits = [] by construction.

Input construction copied WITH ATTRIBUTION from
experiments/076-order-signal-2026-11-29/scripts/d02_order_statistics.py
(build_inputs; square()/decode() there copied verbatim from
experiments/069-prime-balance-2026-10-13/bifid_audit.py, and the
keep/payload/selector construction re-expresses
experiments/070-binary-partitions-2026-10-13/probe.py inputs() with the
standard library only, because 070's chain imports base58/coincurve,
which are not CI dependencies). No sibling probe script is imported.
Stdlib + numpy only.

Output: experiments/081-order-as-carrier-2026-12-06/results/
        j05_cross_object_consistency_report.json
Run only in CI. Prints exactly one summary line.
Exit 0 iff controls pass; exit 1 if controls fail (verdict recorded
either way, never asserted).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/081-...
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
PRIMARY_PAGE = ROOT / "raw/web/live/salphaseion/response.bin"
OUT = EXP_DIR / "results" / "j05_cross_object_consistency_report.json"

SEED = 20261206
TRIALS = 10_000
CLASS_LABELS = ("B", "C", "D", "E")

DECLARED_COUNTS = dict(
    classes=4,
    objects=2,
    full_positions=256,
    after_z_positions=211,
    per_class_comparisons=4,
    calibration_trials=10000,
    synthetic_fixtures=2,
    controls=3,
)

# ---------------------------------------------------------------------------
# Input construction -- copied with attribution from
# experiments/076-order-signal-2026-11-29/scripts/d02_order_statistics.py
# (build_inputs; square/decode copied there verbatim from
# experiments/069-prime-balance-2026-10-13/bifid_audit.py; the
# keep/payload/selector construction re-expresses
# experiments/070-binary-partitions-2026-10-13/probe.py inputs(),
# standard library only). Not imported: no sibling probe is imported.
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
# The exact test (generic over index/value/class sequences, so the real
# objects and the toy fixtures go through the identical code path).
# ---------------------------------------------------------------------------


def order_for_class(indices, values, classes, label):
    """order_c(O): original indices of class `label`, sorted by
    (letter value, original index) -- the stable ascending sort."""
    keyed = sorted(
        (int(values[k]), int(indices[k]))
        for k in range(len(indices))
        if classes[k] == label
    )
    return [idx for _, idx in keyed]


def discordant_pairs(seq_a, seq_b) -> int:
    """Kendall-tau distance: number of pairs whose relative order
    differs between seq_a and seq_b (same element set)."""
    pos_in_b = {idx: rank for rank, idx in enumerate(seq_b)}
    ranks = np.array([pos_in_b[idx] for idx in seq_a], dtype=int)
    n = len(ranks)
    if n < 2:
        return 0
    greater = ranks[:, None] > ranks[None, :]
    return int(np.triu(greater, k=1).sum())


def restriction_test(full_indices, full_values, full_classes,
                     sub_indices, sub_values, sub_classes, labels):
    """Per class: restrict order_c(full) to the sub-object's surviving
    index set and compare exactly with order_c(sub) computed from the
    sub-object itself. Returns (per_class list, total D, verdict)."""
    surviving = set(int(i) for i in sub_indices)
    per_class = []
    total = 0
    for label in labels:
        full_order = order_for_class(
            full_indices, full_values, full_classes, label
        )
        restricted = [idx for idx in full_order if idx in surviving]
        own_order = order_for_class(
            sub_indices, sub_values, sub_classes, label
        )
        d_c = discordant_pairs(restricted, own_order)
        total += d_c
        per_class.append(
            dict(
                **{"class": label},
                full_class_size=len(full_order),
                surviving_size=len(restricted),
                restricted_order=[int(i) for i in restricted],
                sub_order=[int(i) for i in own_order],
                identical=bool(restricted == own_order),
                discordant_pairs=int(d_c),
                pairs_total=int(len(restricted) * (len(restricted) - 1) // 2),
            )
        )
    verdict = "YES" if total == 0 else "NO"
    return per_class, int(total), verdict


# ---------------------------------------------------------------------------
# Toy fixtures -- explicit letters recorded in agents/J05.md, with the
# hand-computed expectations D = 0 / YES and D = 2 / NO, BEFORE coding.
# Alphabet values: a = 0, b = 1, c = 2. Classes X and Y.
# Full toy: index:letter,class =
#   0:b,X  1:a,X  2:c,Y  3:a,Y  4:a,X  5:b,Y  6:c,X  7:a,Y
# Surviving set: {1, 2, 4, 5, 6, 7}.
# ---------------------------------------------------------------------------

TOY_INDICES = [0, 1, 2, 3, 4, 5, 6, 7]
TOY_VALUES = [1, 0, 2, 0, 0, 1, 2, 0]  # b a c a a b c a
TOY_CLASSES = ["X", "X", "Y", "Y", "X", "Y", "X", "Y"]
TOY_SURVIVING = [1, 2, 4, 5, 6, 7]
TOY_LABELS = ("X", "Y")


def toy_sub(swap: bool):
    """Sub-object arrays for the surviving indices, in original order.
    swap=True exchanges the letters at indices 1 and 6 (NO fixture)."""
    values_by_index = dict(zip(TOY_INDICES, TOY_VALUES))
    if swap:
        values_by_index[1], values_by_index[6] = (
            values_by_index[6],
            values_by_index[1],
        )
    sub_indices = list(TOY_SURVIVING)
    sub_values = [values_by_index[i] for i in sub_indices]
    class_by_index = dict(zip(TOY_INDICES, TOY_CLASSES))
    sub_classes = [class_by_index[i] for i in sub_indices]
    return sub_indices, sub_values, sub_classes


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    payload = report_doc["payload"]
    selector = report_doc["selector"]

    built = build_inputs()
    construction_ok = (
        built["payload"] == payload and built["selector"] == selector
    )

    alphabet = "".join(sorted(set(payload)))
    values_all = [alphabet.index(c) for c in payload]
    indices_all = list(range(256))
    classes_all = list(selector)
    source_pairs = list(built["keep"])

    after_mask = [sp >= 49 for sp in source_pairs]
    az_indices = [i for i, m in zip(indices_all, after_mask) if m]
    az_values = [v for v, m in zip(values_all, after_mask) if m]
    az_classes = [c for c, m in zip(classes_all, after_mask) if m]

    full_class_counts = {
        label: classes_all.count(label) for label in CLASS_LABELS
    }
    az_class_counts = {
        label: az_classes.count(label) for label in CLASS_LABELS
    }

    # ---- Control (a): construction verification -------------------------
    construction_passed = bool(
        construction_ok
        and len(az_indices) == 211
        and sum(az_class_counts.values()) == 211
        and sum(full_class_counts.values()) == 256
    )
    construction_control = dict(
        payload_matches_order_report=bool(built["payload"] == payload),
        selector_matches_order_report=bool(built["selector"] == selector),
        after_z_size=len(az_indices),
        after_z_size_expected=211,
        per_class_surviving_counts=az_class_counts,
        per_class_surviving_sum=int(sum(az_class_counts.values())),
        per_class_full_counts=full_class_counts,
        per_class_full_sum=int(sum(full_class_counts.values())),
        passed=construction_passed,
    )

    # ---- The exact test on the real objects -----------------------------
    per_class, observed_d, verdict = restriction_test(
        indices_all, values_all, classes_all,
        az_indices, az_values, az_classes,
        CLASS_LABELS,
    )
    exact_restriction = bool(verdict == "YES")

    # ---- Calibration: within-class shuffles of the after_Z letters ------
    # Precompute, per class: the after_Z positions' original indices and
    # letter values (in after_Z positional order), and the fixed
    # restricted full256 order as a numpy array of original indices.
    class_data = []
    for entry in per_class:
        label = entry["class"]
        pos = [k for k, c in enumerate(az_classes) if c == label]
        class_data.append(
            dict(
                label=label,
                indices=np.array([az_indices[k] for k in pos], dtype=int),
                values=np.array([az_values[k] for k in pos], dtype=int),
                restricted=np.array(entry["restricted_order"], dtype=int),
            )
        )
    rng = np.random.default_rng(SEED)
    exceedances_le = 0
    total_null = 0.0
    total_null_sq = 0.0
    null_min = None
    null_max = None
    trials_run = 0
    for _ in range(TRIALS):
        d_null = 0
        for data in class_data:
            permuted = rng.permutation(data["values"])
            # Own order under the shuffled letters: sort the class's
            # original indices by (permuted value, original index).
            order = np.lexsort((data["indices"], permuted))
            own = data["indices"][order]
            rank_in_own = np.empty(256, dtype=int)
            rank_in_own[own] = np.arange(len(own))
            ranks = rank_in_own[data["restricted"]]
            n = len(ranks)
            if n >= 2:
                greater = ranks[:, None] > ranks[None, :]
                d_null += int(np.triu(greater, k=1).sum())
        trials_run += 1
        exceedances_le += int(d_null <= observed_d)
        total_null += d_null
        total_null_sq += float(d_null) * float(d_null)
        null_min = d_null if null_min is None else min(null_min, d_null)
        null_max = d_null if null_max is None else max(null_max, d_null)
    null_mean = total_null / trials_run
    null_sd = float(
        np.sqrt(max(0.0, total_null_sq / trials_run - null_mean * null_mean))
    )
    p_le = exceedances_le / trials_run
    calibration = dict(
        design=(
            "within-class shuffles of the after_Z letters (positions, "
            "classes and retained original indices fixed; per-class "
            "letter multiset preserved); D recomputed against the "
            "fixed restricted full256 orders each trial"
        ),
        seed=SEED,
        trials=trials_run,
        observed_D=int(observed_d),
        exceedances_le=int(exceedances_le),
        exceedance_convention="D_null <= D_observed",
        p_value=float(p_le),
        null_mean=float(null_mean),
        null_sd=null_sd,
        null_min=int(null_min),
        null_max=int(null_max),
    )

    # ---- Controls (b) and (c): synthetic fixtures ------------------------
    yes_sub = toy_sub(swap=False)
    yes_per_class, yes_d, yes_verdict = restriction_test(
        TOY_INDICES, TOY_VALUES, TOY_CLASSES, *yes_sub, TOY_LABELS
    )
    yes_passed = bool(yes_d == 0 and yes_verdict == "YES")
    synthetic_yes = dict(
        construction=(
            "toy sub-object built AS the restriction of the toy full "
            "object to surviving indices {1,2,4,5,6,7} (letters "
            "recorded in agents/J05.md)"
        ),
        per_class=[
            dict(
                **{"class": e["class"]},
                discordant_pairs=e["discordant_pairs"],
                identical=e["identical"],
            )
            for e in yes_per_class
        ],
        D=int(yes_d),
        verdict=yes_verdict,
        expected_D=0,
        expected_verdict="YES",
        passed=yes_passed,
    )

    no_sub = toy_sub(swap=True)
    no_per_class, no_d, no_verdict = restriction_test(
        TOY_INDICES, TOY_VALUES, TOY_CLASSES, *no_sub, TOY_LABELS
    )
    no_by_class = {e["class"]: e["discordant_pairs"] for e in no_per_class}
    no_passed = bool(
        no_d == 2
        and no_verdict == "NO"
        and no_by_class.get("X") == 2
        and no_by_class.get("Y") == 0
    )
    synthetic_no = dict(
        construction=(
            "same toy, with the sub-object letters at indices 1 and 6 "
            "swapped (index 1 becomes c, index 6 becomes a); "
            "hand-computed in agents/J05.md before coding: pairs "
            "(1,4) and (1,6) discordant in class X, (4,6) concordant, "
            "class Y unchanged"
        ),
        per_class=[
            dict(
                **{"class": e["class"]},
                discordant_pairs=e["discordant_pairs"],
                identical=e["identical"],
            )
            for e in no_per_class
        ],
        D=int(no_d),
        verdict=no_verdict,
        expected_D=2,
        expected_verdict="NO",
        expected_per_class_D=dict(X=2, Y=0),
        passed=no_passed,
    )

    controls = dict(
        construction=construction_control,
        synthetic_yes=synthetic_yes,
        synthetic_no=synthetic_no,
        all_pass=bool(
            construction_passed and yes_passed and no_passed
        ),
    )

    executed_counts = dict(
        classes=len(CLASS_LABELS),
        objects=2,
        full_positions=len(indices_all),
        after_z_positions=len(az_indices),
        per_class_comparisons=len(per_class),
        calibration_trials=trials_run,
        synthetic_fixtures=2,
        controls=3,
    )

    per_class_d = {e["class"]: e["discordant_pairs"] for e in per_class}
    summary = (
        f"J05 cross-object consistency: verdict={verdict} "
        f"D={observed_d} per-class={per_class_d}; calibration "
        f"p={p_le:.5f} (D_null<=D_obs, {trials_run} trials, seed "
        f"{SEED}, null mean={null_mean:.2f} sd={null_sd:.2f}); "
        f"controls all_pass={controls['all_pass']}; hits=0"
    )

    report = dict(
        agent="J05",
        experiment="081-order-as-carrier-2026-12-06",
        script=(
            "experiments/081-order-as-carrier-2026-12-06/scripts/"
            "j05_cross_object_consistency.py"
        ),
        summary=summary,
        declared_counts=DECLARED_COUNTS,
        executed_counts=executed_counts,
        controls=controls,
        hits=[],
        verdict=verdict,
        exact_restriction=exact_restriction,
        statistic=dict(
            name=(
                "per-class Kendall-tau distance (discordant pairs) "
                "between the restricted full256 within-class order and "
                "after_Z's own within-class order; D = sum over classes"
            ),
            per_class=per_class,
            per_class_D=per_class_d,
            total_D=int(observed_d),
            verdict_rule="YES iff D == 0 for every class; NO otherwise",
        ),
        calibration=calibration,
        construction=dict(
            payload_selector_source=(
                "build_inputs copied with attribution from "
                "experiments/076-order-signal-2026-11-29/scripts/"
                "d02_order_statistics.py (square/decode from 069 "
                "bifid_audit.py; keep/payload/selector re-expressing "
                "070 probe.py inputs(), stdlib only); verified "
                "against experiments/072-prime-bit-selector-"
                "2026-10-14/order_report.json"
            ),
            alphabet=alphabet,
            classes=list(CLASS_LABELS),
            after_z_definition=(
                "positions with source_pair >= 49; original order and "
                "original indices retained, never reset"
            ),
            order_definition=(
                "order_c(O) = within-class original indices of O "
                "sorted by (letter value, original index); letter "
                "value = index in the sorted 23-letter alphabet"
            ),
        ),
        seed=SEED,
        limitations=(
            "Exact-order comparison only: a YES states that after_Z's "
            "within-class order is the restriction of full256's, a "
            "structural fact about the two fixed objects; it is not a "
            "decoding claim and derives no key material or addresses."
        ),
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0 if controls["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
