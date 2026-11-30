"""G05 (Batch 007 / Experiment 079): letter-bag composition analysis.

Question: do the odd-row and even-row letter bags differ
compositionally? Pure composition statistics only -- no decoding, no
readings, and no address derivation / EC math anywhere in this script.

Construction (per the 079 tasking, following the extraction
construction of experiments/077-restricted-decoder-2026-11-30/scripts/
e01_extraction_census.py):

  full256  row = original index // 16; 16 rows of 16 letters.
           odd rows {1,3,5,7,9,11,13,15} -> 128 letters;
           even rows {0,2,4,6,8,10,12,14} -> 128 letters.
  after_Z  the 211 positions after the sole Z (original indices
           45..255), rows counted WITHIN the object: within-object
           position j has row j // 16 (14 rows: 0..12 of 16 letters,
           row 13 of 3). odd within-object rows {1,3,5,7,9,11,13}
           -> 99 letters; even rows {0,2,4,6,8,10,12} -> 112 letters.

Alphabet per object: the object's pooled distinct letters, sorted;
categories are that pooled alphabet (every pooled count > 0).

TESTS (per object, on the 2 x K bags-by-alphabet contingency table):
  1. Chi-square test of homogeneity: statistic sum (O-E)^2/E,
     E = bag_size * pooled_count / object_size, df = K - 1,
     asymptotic p via the chi-square survival function implemented
     with the regularised upper incomplete gamma (stdlib math only;
     NO scipy anywhere in this script).
  2. Permutation test on the same chi-square statistic: 10,000
     permutations of the pooled letter multiset, re-split at the
     observed bag sizes; p = (exceedances + 1) / (10,000 + 1),
     exceedance = permuted statistic >= observed statistic.

PRE-REGISTERED VERDICT RULE (binding, stated in agents/G05.md before
any results): family = 2 objects x 2 tests = 4 tests; per-test
alpha = 0.05 / 4 = 0.0125 (Bonferroni). bags_differ(object) is True
iff EITHER test for that object has p < 0.0125.
differing_letters (headline when bags_differ): letters with
|adjusted standardised residual of the odd bag| >= 2.0, sorted by
chi-square contribution (summed over both bags) descending. The full
per-letter table and the top-5 contributors are recorded regardless.

RANDOMNESS: one numpy.random.default_rng stream, seed 20261201,
consumed in this fixed order: full256 permutations (10,000),
after_Z permutations (10,000), calibration splits (200).

CALIBRATION (control): 200 random 128/128 splits of the pooled
full256 letter multiset (shuffle without replacement). Each split is
scored with the chi-square statistic and its asymptotic p (the same
statistic the permutation test evaluates exactly) and flagged iff
p < 0.0125. Expected flagged = 200 * 0.0125 = 2.5. Pre-registered
miscalibration rule: miscalibrated iff flagged count > 10.

Assertions (exit 1 on failure): payload length 256, selector length
256, exactly one Z, after_Z length 211; full256 16 rows of 16; bag
sizes 128/128 (full256) and 99/112 (after_Z); per-row counts sum to
256; odd + even counts equal pooled counts per object; every pooled
category count > 0; executed permutation / split counts equal the
declared counts.

Output: experiments/079-odd-row-stream-2026-11-30/results/
        g05_letter_bags_report.json
Run only in CI. Prints a one-line summary.
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/079-...
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
OUT = EXP_DIR / "results" / "g05_letter_bags_report.json"

SEED = 20261201
ALPHA = 0.0125  # 0.05 / 4 tests (2 objects x 2 tests), Bonferroni
FAMILY_TESTS = 4
PERMUTATIONS_PER_OBJECT = 10_000
CALIBRATION_SPLITS = 200
CALIBRATION_EXPECTED_FLAGGED = CALIBRATION_SPLITS * ALPHA  # 2.5
CALIBRATION_MISCALIBRATED_IF_FLAGGED_GT = 10
RESIDUAL_THRESHOLD = 2.0

DECLARED_BAG_SIZES = {
    "full256": {"odd": 128, "even": 128},
    "after_Z": {"odd": 99, "even": 112},
}


# ---------------------------------------------------------------------------
# Chi-square survival function via the regularised upper incomplete
# gamma Q(a, x) = Gamma(a, x) / Gamma(a); series / continued-fraction
# evaluation (Numerical Recipes gser / gcf pattern), stdlib math only.
# ---------------------------------------------------------------------------


def gammq(a: float, x: float) -> float:
    if x < 0.0 or a <= 0.0:
        raise ValueError(f"gammq: bad args a={a}, x={x}")
    if x == 0.0:
        return 1.0
    gln = math.lgamma(a)
    if x < a + 1.0:
        # Series for the lower regularised gamma P(a, x); return 1 - P.
        ap = a
        term = 1.0 / a
        total = term
        for _ in range(1000):
            ap += 1.0
            term *= x / ap
            total += term
            if abs(term) < abs(total) * 1e-15:
                break
        p = total * math.exp(-x + a * math.log(x) - gln)
        return 1.0 - p
    # Continued fraction for Q(a, x) directly.
    tiny = 1e-300
    b = x + 1.0 - a
    c = 1.0 / tiny
    d = 1.0 / b
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < tiny:
            d = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-15:
            break
    return math.exp(-x + a * math.log(x) - gln) * h


def chi2_sf(statistic: float, df: int) -> float:
    """Survival function P(Chi2_df >= statistic)."""
    return float(gammq(df / 2.0, statistic / 2.0))


def chi2_statistic(odd_counts: np.ndarray, even_counts: np.ndarray,
                   pooled: np.ndarray, n_odd: int, n_even: int) -> float:
    n = n_odd + n_even
    expected_odd = pooled * (n_odd / n)
    expected_even = pooled * (n_even / n)
    stat = float(
        (((odd_counts - expected_odd) ** 2) / expected_odd).sum()
        + (((even_counts - expected_even) ** 2) / expected_even).sum()
    )
    return stat


def analyse_object(name: str, odd_letters: list[str], even_letters: list[str],
                   rng: np.random.Generator) -> dict:
    odd_counter = Counter(odd_letters)
    even_counter = Counter(even_letters)
    alphabet = sorted(set(odd_counter) | set(even_counter))
    k = len(alphabet)
    letter_index = {c: i for i, c in enumerate(alphabet)}
    odd_counts = np.array([odd_counter.get(c, 0) for c in alphabet],
                          dtype=float)
    even_counts = np.array([even_counter.get(c, 0) for c in alphabet],
                           dtype=float)
    pooled = odd_counts + even_counts
    assert (pooled > 0).all(), f"{name}: pooled category with zero count"
    n_odd, n_even = int(odd_counts.sum()), int(even_counts.sum())
    assert n_odd == DECLARED_BAG_SIZES[name]["odd"], (name, n_odd)
    assert n_even == DECLARED_BAG_SIZES[name]["even"], (name, n_even)
    assert (odd_counts + even_counts == np.array(
        [Counter(odd_letters + even_letters)[c] for c in alphabet],
        dtype=float)).all(), f"{name}: odd + even != pooled"

    n = n_odd + n_even
    expected_odd = pooled * (n_odd / n)
    expected_even = pooled * (n_even / n)
    observed = chi2_statistic(odd_counts, even_counts, pooled,
                              n_odd, n_even)
    df = k - 1
    p_asymptotic = chi2_sf(observed, df)

    # Per-letter table: contributions and adjusted standardised
    # residuals, residual_odd = (O-E) / sqrt(E (1-n_odd/N) (1-p/N)).
    per_letter = []
    for i, c in enumerate(alphabet):
        contribution = float(
            (odd_counts[i] - expected_odd[i]) ** 2 / expected_odd[i]
            + (even_counts[i] - expected_even[i]) ** 2 / expected_even[i]
        )
        denom_odd = math.sqrt(
            expected_odd[i] * (1.0 - n_odd / n) * (1.0 - pooled[i] / n)
        )
        denom_even = math.sqrt(
            expected_even[i] * (1.0 - n_even / n) * (1.0 - pooled[i] / n)
        )
        per_letter.append(dict(
            letter=c,
            odd_count=int(odd_counts[i]),
            even_count=int(even_counts[i]),
            pooled_count=int(pooled[i]),
            expected_odd=float(expected_odd[i]),
            expected_even=float(expected_even[i]),
            chi_square_contribution=contribution,
            adjusted_std_residual_odd=float(
                (odd_counts[i] - expected_odd[i]) / denom_odd
            ),
            adjusted_std_residual_even=float(
                (even_counts[i] - expected_even[i]) / denom_even
            ),
        ))
    by_contribution = sorted(
        per_letter, key=lambda r: (-r["chi_square_contribution"], r["letter"])
    )

    # Permutation test on the same statistic (pooled multiset re-split
    # at the observed bag sizes), seeded stream, fixed object order.
    pooled_codes = np.array(
        [letter_index[c] for c in odd_letters + even_letters], dtype=int
    )
    exceedances = 0
    for _ in range(PERMUTATIONS_PER_OBJECT):
        perm = rng.permutation(pooled_codes)
        perm_odd = np.bincount(perm[:n_odd], minlength=k).astype(float)
        perm_even = pooled - perm_odd
        stat = chi2_statistic(perm_odd, perm_even, pooled, n_odd, n_even)
        if stat >= observed:
            exceedances += 1
    p_permutation = (exceedances + 1) / (PERMUTATIONS_PER_OBJECT + 1)

    bags_differ = bool(p_asymptotic < ALPHA or p_permutation < ALPHA)
    differing_letters = [
        r["letter"] for r in by_contribution
        if abs(r["adjusted_std_residual_odd"]) >= RESIDUAL_THRESHOLD
    ] if bags_differ else []

    return dict(
        object=name,
        alphabet=alphabet,
        alphabet_size=k,
        bag_sizes=dict(odd=n_odd, even=n_even),
        odd_bag_counts={c: int(odd_counter.get(c, 0)) for c in alphabet},
        even_bag_counts={c: int(even_counter.get(c, 0)) for c in alphabet},
        per_letter=per_letter,
        top_contributors=[r["letter"] for r in by_contribution[:5]],
        chi_square=dict(
            statistic=observed,
            degrees_of_freedom=df,
            p_asymptotic=p_asymptotic,
        ),
        permutation_test=dict(
            statistic="chi-square statistic of the 2 x K table",
            permutations=PERMUTATIONS_PER_OBJECT,
            exceedances=int(exceedances),
            p_value=p_permutation,
        ),
        alpha=ALPHA,
        bags_differ=bags_differ,
        differing_letters=differing_letters,
    )


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    payload = report_doc["payload"]
    selector = report_doc["selector"]

    # ---- Source assertions -------------------------------------------
    assert len(payload) == 256, f"payload length {len(payload)} != 256"
    assert len(selector) == 256, f"selector length {len(selector)} != 256"
    assert payload.count("Z") == 1, "payload must contain exactly one Z"
    z_index = payload.index("Z")
    after_z_letters = [payload[i] for i in range(z_index + 1, 256)]
    assert len(after_z_letters) == 211, (
        f"after_Z length {len(after_z_letters)} != 211"
    )

    # ---- full256: rows = original index // 16 -------------------------
    rows_full = [payload[r * 16:(r + 1) * 16] for r in range(16)]
    assert all(len(row) == 16 for row in rows_full)
    odd_full = [c for r in range(16) if r % 2 == 1 for c in rows_full[r]]
    even_full = [c for r in range(16) if r % 2 == 0 for c in rows_full[r]]

    # Per-row bag table for all 16 rows of full256 (counts over the
    # full pooled alphabet, zeros included), recorded in full.
    full_alphabet = sorted(set(payload))
    per_row_bags = []
    for r, row in enumerate(rows_full):
        counts = Counter(row)
        entry = dict(
            row=r,
            parity="odd" if r % 2 == 1 else "even",
            size=len(row),
            letters=row,
            letter_counts={c: int(counts.get(c, 0)) for c in full_alphabet},
        )
        assert sum(entry["letter_counts"].values()) == 16
        per_row_bags.append(entry)
    assert sum(
        sum(e["letter_counts"].values()) for e in per_row_bags
    ) == 256, "per-row counts must sum to 256"

    # ---- after_Z: rows counted within the object ----------------------
    rows_after = [
        after_z_letters[j * 16:(j + 1) * 16]
        for j in range((len(after_z_letters) + 15) // 16)
    ]
    assert len(rows_after) == 14 and len(rows_after[-1]) == 3
    odd_after = [c for j, row in enumerate(rows_after)
                 if j % 2 == 1 for c in row]
    even_after = [c for j, row in enumerate(rows_after)
                  if j % 2 == 0 for c in row]

    # ---- Main analyses (fixed order: full256, then after_Z) -----------
    rng = np.random.default_rng(SEED)
    objects = [
        analyse_object("full256", odd_full, even_full, rng),
        analyse_object("after_Z", odd_after, even_after, rng),
    ]
    executed_permutations = sum(
        o["permutation_test"]["permutations"] for o in objects
    )
    assert executed_permutations == 2 * PERMUTATIONS_PER_OBJECT

    # ---- Calibration: 200 random 128/128 splits of the pooled --------
    # full256 bag (same seeded stream, after the main permutations).
    full_pooled_counter = Counter(payload)
    full_k = len(full_alphabet)
    full_pooled = np.array(
        [full_pooled_counter[c] for c in full_alphabet], dtype=float
    )
    full_codes = np.array(
        [full_alphabet.index(c) for c in payload], dtype=int
    )
    flagged = 0
    split_records = []
    for s in range(CALIBRATION_SPLITS):
        perm = rng.permutation(full_codes)
        split_a = np.bincount(perm[:128], minlength=full_k).astype(float)
        split_b = full_pooled - split_a
        stat = chi2_statistic(split_a, split_b, full_pooled, 128, 128)
        p = chi2_sf(stat, full_k - 1)
        is_flagged = bool(p < ALPHA)
        flagged += int(is_flagged)
        split_records.append(dict(
            split=s, statistic=stat, p_asymptotic=p, flagged=is_flagged,
        ))
    miscalibrated = bool(flagged > CALIBRATION_MISCALIBRATED_IF_FLAGGED_GT)

    verdicts = "; ".join(
        f"{o['object']}: bags_differ={o['bags_differ']} "
        f"(chi2={o['chi_square']['statistic']:.4f}, "
        f"p_asym={o['chi_square']['p_asymptotic']:.4g}, "
        f"p_perm={o['permutation_test']['p_value']:.4g})"
        for o in objects
    )
    summary = (
        f"G05 letter bags: alpha={ALPHA} (Bonferroni over {FAMILY_TESTS} "
        f"tests); {verdicts}; calibration flagged {flagged}/"
        f"{CALIBRATION_SPLITS} splits (expected "
        f"{CALIBRATION_EXPECTED_FLAGGED}), miscalibrated={miscalibrated}; "
        f"hits=0"
    )

    report = dict(
        agent="G05",
        experiment="079-odd-row-stream-2026-11-30",
        script=(
            "experiments/079-odd-row-stream-2026-11-30/scripts/"
            "g05_letter_bags.py"
        ),
        summary=summary,
        seed=SEED,
        seed_note=(
            "single numpy.random.default_rng(20261201) stream consumed "
            "in fixed order: full256 permutations, after_Z permutations, "
            "calibration splits"
        ),
        pre_registered=dict(
            family_tests=FAMILY_TESTS,
            family_description="2 objects x 2 tests (chi-square "
                               "asymptotic, permutation)",
            alpha=ALPHA,
            alpha_derivation="0.05 / 4 (Bonferroni)",
            verdict_rule=(
                "bags_differ(object) is True iff either test for that "
                "object has p < 0.0125"
            ),
            differing_letters_rule=(
                "when bags_differ: letters with |adjusted standardised "
                "residual of the odd bag| >= 2.0, sorted by chi-square "
                "contribution descending"
            ),
            miscalibration_rule=(
                "calibration flagged miscalibrated iff flagged splits "
                "> 10 of 200 (flagged fraction > 0.05)"
            ),
        ),
        declared_counts=dict(
            objects=2,
            bags=4,
            full256_bag_sizes=dict(odd=128, even=128),
            after_Z_bag_sizes=dict(odd=99, even=112),
            per_row_table_rows=16,
            tests_per_object=2,
            tests_total=FAMILY_TESTS,
            permutations_per_object=PERMUTATIONS_PER_OBJECT,
            permutations_total=2 * PERMUTATIONS_PER_OBJECT,
            calibration_splits=CALIBRATION_SPLITS,
        ),
        executed_counts=dict(
            objects=len(objects),
            bags=sum(2 for _ in objects),
            per_row_table_rows=len(per_row_bags),
            permutations_total=executed_permutations,
            calibration_splits=len(split_records),
        ),
        hits=[],
        source=dict(
            order_report=(
                "experiments/072-prime-bit-selector-2026-10-14/"
                "order_report.json"
            ),
            payload_length=len(payload),
            sole_Z_index=z_index,
            full256_rows="original index // 16 (16 rows of 16)",
            after_Z_rows=(
                "counted within the object: within-object position "
                "j // 16 over indices 45..255 (14 rows, last row 3)"
            ),
        ),
        objects=objects,
        per_row_bag_table_full256=per_row_bags,
        controls=dict(
            calibration=dict(
                design=(
                    "200 random 128/128 splits of the pooled full256 "
                    "letter multiset (shuffle without replacement); "
                    "each split scored with the chi-square statistic "
                    "and its asymptotic p (the same statistic the "
                    "permutation test evaluates exactly); flagged iff "
                    "p < 0.0125"
                ),
                splits=CALIBRATION_SPLITS,
                flagged_count=flagged,
                flagged_fraction=flagged / CALIBRATION_SPLITS,
                expected_flagged=CALIBRATION_EXPECTED_FLAGGED,
                expected_fraction=ALPHA,
                miscalibrated=miscalibrated,
                splits_detail=split_records,
            ),
        ),
        limitations=(
            "Composition statistics only: no decoding, reading, key "
            "derivation, oracle check, or EC work is attempted. Rare "
            "letters can have expected counts below 5, which is why "
            "the permutation test on the same statistic is run "
            "alongside the asymptotic chi-square test. The "
            "calibration exercises the asymptotic flagging rule; the "
            "permutation p-value is exact for the same statistic by "
            "construction."
        ),
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
