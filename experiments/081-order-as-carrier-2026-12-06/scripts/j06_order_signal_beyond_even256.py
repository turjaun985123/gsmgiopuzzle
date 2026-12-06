"""J06 (Batch 009 / Experiment 081): order signal beyond even256.

Question: is the 072 order carrier payload-wide or even256-specific?
LEAD91 and suffix472 have NO aligned B/C/D/E selector, so D02's
selector-conditioned refined null cannot apply; the pre-registered
honest analogue (agents/J06.md, binding, recorded before this script
was written) is the 072 statistic with an UNRESTRICTED permutation
null. full256 / after_Z are already established (D02 refined
p = 0.0007 / 0.0009) and are NOT re-tested as findings; full256
appears ONLY as the reproduction fixture control.

Objects (lengths asserted in-script):
  LEAD91    = compact[:91].upper() from the primary page (D02
              build_inputs pattern); length 91. Alphabet = sorted
              set of its letters; values = indices into it.
  suffix472 = decoded[7+91 : 7+91+472] where decoded is the D02
              Bifid decode of TAIL570 with the LEAD square; the
              BTCSEED7 header and the following block91 are removed.
              Asserted: decoded starts with BTCSEED and
              len(decoded) == 570; suffix length 472. Alphabet =
              sorted set of its letters.

Statistic per object (072 statistic, copied verbatim below):
  values = letter indices; groups = index // 16 (LEAD91: 6 groups;
  suffix472: 30 groups); classes = alphabet size;
  statistic = score(values, groups, classes,
                    prepare(values, groups, classes)).

Null: UNRESTRICTED permutations of the object's letter values,
10,000 permutations, numpy default_rng(20261206) with a fresh stream
per object (and per control run); p = (exceedances + 1) / (10000 + 1)
with exceedance = statistic >= observed - 1e-10 (D02 convention);
null mean / population sd reported.

Verdict per object (recorded, never asserted): SIGNAL if
p <= 0.001 (pre-registered, matching D02's positive-control
criterion), else NO_SIGNAL_AT_THIS_NULL. Batch-level reading: both
SIGNAL -> payload-wide; both NO_SIGNAL -> even256-specific at this
instrument; split -> recorded as split.

Controls (controls.all_pass; exit 1 if the fixture fails):
  (a) REPRODUCTION FIXTURE: identical machinery on full256 (values
      from the D02 construction, groups = original_index // 16,
      classes = 23) must reproduce 414.9997557997558 within 1e-6
      relative tolerance.
  (b) Positive control per object layout: the object's letter bag
      sorted ascending assigned in index order -> p <= 0.001
      expected (same unrestricted null).
  (c) Negative control per object: one unrestricted shuffle of the
      object (fresh default_rng(20261206) stream, the same
      seed-stream discipline as D02), then the same unrestricted
      null on the shuffled values -> p > 0.05 expected.

No address derivation and no EC math anywhere: hits=[] by
construction. Stdlib + numpy only.

Output: experiments/081-order-as-carrier-2026-12-06/results/
        j06_order_signal_beyond_even256_report.json
Run only in CI. Prints exactly one summary line.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/081-...
PRIMARY_PAGE = ROOT / "raw/web/live/salphaseion/response.bin"
OUT = EXP_DIR / "results" / "j06_order_signal_beyond_even256_report.json"

SEED = 20261206
PERMUTATIONS = 10_000
REL_TOL = 1e-6
FIXTURE_STATISTIC = 414.9997557997558
SIGNAL_THRESHOLD = 0.001

# ---------------------------------------------------------------------------
# Row statistic -- copied VERBATIM from
# experiments/076-order-signal-2026-11-29/scripts/d02_order_statistics.py
# (functions table, prepare, score; D02 in turn copied them verbatim
# from experiments/072-prime-bit-selector-2026-10-14/order_audit.py;
# they depend only on numpy).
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
# Input construction -- copied from
# experiments/076-order-signal-2026-11-29/scripts/d02_order_statistics.py
# (build_inputs, with square/decode as D02 copied them verbatim from
# experiments/069-prime-balance-2026-10-13/bifid_audit.py and the
# inputs() construction following experiments/070-binary-partitions-
# 2026-10-13/probe.py). The return dict is extended only with the
# already-computed lead and decoded strings; the construction itself
# is unchanged.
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
    return dict(payload=payload, selector=selector, keep=keep,
                lead=lead, decoded=decoded)


# ---------------------------------------------------------------------------
# Unrestricted permutation null (pre-registered in agents/J06.md).
# The prepared expected table is invariant under these permutations
# (group sizes and overall letter counts are preserved), mirroring
# D02's reuse of one prepared table per run. A fresh
# default_rng(SEED) stream is used for every run.
# ---------------------------------------------------------------------------


def unrestricted_null(values, groups, classes, observed):
    """Return (exceedances, null_mean, null_sd) over PERMUTATIONS trials."""
    prepared = prepare(values, groups, classes)
    rng = np.random.default_rng(SEED)
    exceedances = 0
    total = 0.0
    total_sq = 0.0
    for _ in range(PERMUTATIONS):
        shuffled = rng.permutation(values)
        statistic = score(shuffled, groups, classes, prepared)
        exceedances += statistic >= observed - 1e-10
        total += statistic
        total_sq += statistic * statistic
    mean = total / PERMUTATIONS
    sd = float(np.sqrt(max(0.0, total_sq / PERMUTATIONS - mean * mean)))
    return int(exceedances), float(mean), sd


def run_null(values, groups, classes, observed):
    exceedances, mean, sd = unrestricted_null(values, groups, classes, observed)
    return dict(
        statistic=observed,
        null_mean=mean,
        null_sd=sd,
        exceedances=exceedances,
        permutations=PERMUTATIONS,
        p_value=(exceedances + 1) / (PERMUTATIONS + 1),
        seed=SEED,
    )


def main() -> int:
    built = build_inputs()
    lead = built["lead"]
    decoded = built["decoded"]
    assert decoded.startswith("BTCSEED")
    assert len(decoded) == 570
    assert len(lead) == 91
    suffix = decoded[7 + 91: 7 + 91 + 472]
    assert len(suffix) == 472

    object_texts = dict(LEAD91=lead, suffix472=suffix)

    # ---- Object statistics + unrestricted nulls ----------------------
    objects = []
    layouts = {}
    for name in ("LEAD91", "suffix472"):
        text = object_texts[name]
        alphabet = "".join(sorted(set(text)))
        classes = len(alphabet)
        values = np.array([alphabet.index(c) for c in text])
        groups = np.arange(len(text)) // 16
        observed = score(values, groups, classes,
                         prepare(values, groups, classes))
        result = run_null(values, groups, classes, observed)
        verdict = (
            "SIGNAL" if result["p_value"] <= SIGNAL_THRESHOLD
            else "NO_SIGNAL_AT_THIS_NULL"
        )
        objects.append(
            dict(
                object=name,
                size=int(len(text)),
                alphabet=alphabet,
                alphabet_size=classes,
                n_groups=int(groups.max()) + 1,
                statistic=result["statistic"],
                null_mean=result["null_mean"],
                null_sd=result["null_sd"],
                exceedances=result["exceedances"],
                permutations=result["permutations"],
                p_value=result["p_value"],
                seed=SEED,
                verdict=verdict,
                design=(
                    "072 statistic (letter values x index//16 groups); "
                    "unrestricted permutations of the letter values, "
                    "fresh default_rng(20261206) stream"
                ),
            )
        )
        layouts[name] = dict(values=values, groups=groups, classes=classes)

    verdicts = {entry["object"]: entry["verdict"] for entry in objects}
    if all(v == "SIGNAL" for v in verdicts.values()):
        batch_reading = "PAYLOAD_WIDE"
    elif all(v == "NO_SIGNAL_AT_THIS_NULL" for v in verdicts.values()):
        batch_reading = "EVEN256_SPECIFIC_AT_THIS_INSTRUMENT"
    else:
        batch_reading = "SPLIT"

    # ---- Control (a): reproduction fixture on full256 -----------------
    payload = built["payload"]
    fixture_alphabet = "".join(sorted(set(payload)))
    fixture_classes = len(fixture_alphabet)
    assert fixture_classes == 23
    fixture_values = np.array([fixture_alphabet.index(c) for c in payload])
    fixture_groups = np.arange(256) // 16
    fixture_statistic = score(
        fixture_values, fixture_groups, fixture_classes,
        prepare(fixture_values, fixture_groups, fixture_classes),
    )
    fixture_abs_diff = abs(fixture_statistic - FIXTURE_STATISTIC)
    fixture_rel_diff = fixture_abs_diff / abs(FIXTURE_STATISTIC)
    fixture = dict(
        construction=(
            "full256 values from the D02 construction, groups = "
            "original_index//16, classes = 23; fixture only, not a "
            "finding (full256 already established)"
        ),
        recorded_statistic=FIXTURE_STATISTIC,
        reproduced_statistic=fixture_statistic,
        abs_diff=fixture_abs_diff,
        rel_diff=fixture_rel_diff,
        rel_tol=REL_TOL,
        passed=bool(fixture_rel_diff <= REL_TOL),
    )

    # ---- Controls (b) and (c) per object layout ------------------------
    positive_controls = []
    negative_controls = []
    for name in ("LEAD91", "suffix472"):
        layout = layouts[name]
        values, groups, classes = (
            layout["values"], layout["groups"], layout["classes"]
        )

        # (b) Positive: letter bag sorted ascending, in index order.
        positive_values = np.sort(values)
        positive_statistic = score(
            positive_values, groups, classes,
            prepare(positive_values, groups, classes),
        )
        result = run_null(positive_values, groups, classes,
                          positive_statistic)
        positive_controls.append(
            dict(
                object=name,
                construction=(
                    "object letter bag sorted ascending, assigned in "
                    "index order; same unrestricted null"
                ),
                statistic=result["statistic"],
                null_mean=result["null_mean"],
                null_sd=result["null_sd"],
                exceedances=result["exceedances"],
                permutations=result["permutations"],
                p_value=result["p_value"],
                criterion="p_value <= 0.001",
                passed=bool(result["p_value"] <= 0.001),
            )
        )

        # (c) Negative: one unrestricted shuffle (fresh stream, D02
        # seed-stream discipline), then the same null on it.
        shuffle_rng = np.random.default_rng(SEED)
        negative_values = shuffle_rng.permutation(values)
        negative_statistic = score(
            negative_values, groups, classes,
            prepare(negative_values, groups, classes),
        )
        result = run_null(negative_values, groups, classes,
                          negative_statistic)
        negative_controls.append(
            dict(
                object=name,
                construction=(
                    "single unrestricted permutation of the object "
                    "drawn from default_rng(20261206); unrestricted "
                    "null then run on the shuffled values"
                ),
                statistic=result["statistic"],
                null_mean=result["null_mean"],
                null_sd=result["null_sd"],
                exceedances=result["exceedances"],
                permutations=result["permutations"],
                p_value=result["p_value"],
                criterion="p_value > 0.05 (expected)",
                passed=bool(result["p_value"] > 0.05),
            )
        )

    controls = dict(
        reproduction_fixture=fixture,
        positive_ordered=positive_controls,
        negative_shuffled=negative_controls,
        all_pass=bool(
            fixture["passed"]
            and all(entry["passed"] for entry in positive_controls)
            and all(entry["passed"] for entry in negative_controls)
        ),
    )

    summary = (
        f"J06 LEAD91 p={objects[0]['p_value']:.5f} "
        f"({objects[0]['verdict']}), suffix472 "
        f"p={objects[1]['p_value']:.5f} ({objects[1]['verdict']}); "
        f"batch_reading={batch_reading}; fixture_passed="
        f"{fixture['passed']}; controls all_pass={controls['all_pass']}; "
        f"hits=0"
    )

    report = dict(
        agent="J06",
        experiment="081-order-as-carrier-2026-12-06",
        script=(
            "experiments/081-order-as-carrier-2026-12-06/scripts/"
            "j06_order_signal_beyond_even256.py"
        ),
        summary=summary,
        declared_counts=dict(objects=2, permutations_per_null=10000),
        executed_counts=dict(
            objects=len(objects),
            permutations_per_null=PERMUTATIONS,
        ),
        controls=controls,
        hits=[],
        objects=objects,
        verdicts=verdicts,
        batch_reading=batch_reading,
        statistic_source=(
            "table/prepare/score and build_inputs (square/decode, "
            "payload/selector construction) copied verbatim, with "
            "attribution, from experiments/076-order-signal-"
            "2026-11-29/scripts/d02_order_statistics.py (D02 copied "
            "table/prepare/score verbatim from experiments/072-prime-"
            "bit-selector-2026-10-14/order_audit.py); build_inputs "
            "return extended only with its already-computed lead and "
            "decoded strings; no sibling probe script imported"
        ),
        construction=dict(
            LEAD91="compact[:91].upper() from the primary page "
                   "(D02 build_inputs pattern); length 91 asserted",
            suffix472="decoded[7+91 : 7+91+472] = decoded[98:570]; "
                      "decoded starts with BTCSEED and "
                      "len(decoded) == 570 asserted; length 472 "
                      "asserted",
            groups="index // 16 over each object's own positions",
            classes="size of each object's own sorted alphabet",
        ),
        seed=SEED,
        limitations=(
            "Unrestricted permutation null only: LEAD91 and suffix472 "
            "have no aligned B/C/D/E selector, so no selector-"
            "conditioned null is defined for them. A NO_SIGNAL verdict "
            "is at this instrument and this grouping (index//16), not "
            "a proof that no order structure exists in either object."
        ),
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0 if fixture["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
