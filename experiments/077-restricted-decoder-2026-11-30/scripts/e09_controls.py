"""E09 controls (Batch 005 / Experiment 077): planted restricted
subsequence in a synthetic payload.

Self-contained miniature re-implementation of the E01 extraction +
E02 direct-reading pipeline, validated on synthetic data only. E01/E02
are written in parallel, so this probe does NOT import or read their
files; it implements the pipeline from the shared context / PROTOCOL
description:

  E01 extraction -- restricted intersection positions are the payload
      indices i (0-based, order preserved) with
          i mod 16 in {4, 9}   AND   selector[i] in {B, D},
      where payload (256 letters, 23-letter alphabet) and the aligned
      selector (256 B/C/D/E symbols) come from
      experiments/072-prime-bit-selector-2026-10-14/order_report.json.
      The restricted subsequence is payload[i] over those positions.
  E02 direct reading -- the subsequence read as text through the
      plaintext gate, plus oracle checks on sha256(subsequence) via
      experiments/074-oracle-recheck-2026-11-29/scripts/
      oracle_verified.py (imported by file path; the ONLY derivation
      path; no local EC, no fallback).

Synthetic construction (all deterministic, seed 20261129):

  * Synthetic payload: the REAL full256 letter bag (the exact letter
    multiset of order_report.json's payload) shuffled by
    numpy.random.default_rng(20261129).permutation, with the REAL
    selector kept aligned (not shuffled).
  * Intersection positions are counted from the real data in-script
    (construction, not a hard-coded count); call that count n.
  * Planted plaintext construction (exact): the natural English
    sentence "TAKE THE KEY", spaces removed, is the base sentence
    BASE = "TAKETHEKEY" (10 letters, every letter in the real
    payload's 23-letter alphabet -- no I/J/O is used). The planted
    string is BASE repeated enough times to reach length n and then
    truncated to exactly n letters:
        planted = (BASE * ceil(n / len(BASE)))[:n]
    The planted letters replace the shuffled letters at the
    intersection positions, in increasing position order. The letter
    bag is thereby PERTURBED (the displaced shuffled letters are
    removed and the planted letters inserted); the perturbation is
    recorded in the report, exactly as D09 (076) recorded its plant
    perturbing its synthetic material. Outside the intersection
    positions the synthetic payload is byte-identical to the
    unplanted shuffled payload.

Plaintext gate -- LENGTH ADAPTATION, stated plainly:
  The A09 gate (COMMON_WORDS / structured_score, copied verbatim
  below from experiments/076-order-signal-2026-11-29/scripts/
  d08_cosmic_combinations.py, which copied it verbatim from
  075 c05, itself from 073 a09_controls.py) presupposes >= 128 scored
  chars: its passes_scoring_half_only can NEVER be true at the
  intersection length n counted here. The miniature gate used for
  the assertions therefore keeps A09's two length-free criteria
  exactly -- greedy word coverage >= 0.65 and no single character
  > 25% of the text -- and replaces only the >= 128 presupposition
  with "scored length == the full text length" (every character is
  A-Z). Both the verbatim structured_score result and the miniature
  gate verdict are recorded for every reading, so the adaptation is
  visible in the report, not hidden. If E02's gate at this length is
  the verbatim A09 form, every length-n reading fails it by
  presupposition alone and the batch must say so.

Assertions (exit 1 on ANY failure; report is written first):
  Positive:
    P1 extraction from the planted synthetic payload recovers the
       planted string exactly.
    P2 the miniature plaintext gate passes on the recovered string.
    P3 oracle_verified.self_check() passes (all_pass), the material
       sha256(recovered) is a valid secp256k1 scalar, and
       oracle_verified.addresses_from_material derives both
       serializations from it without error. (Derived addresses are
       recorded as sha256 hashes only; a target match would be
       recorded in hits[].)
  Negative:
    N1 a seeded shuffle (fresh default_rng(20261129) permutation) of
       the recovered intersection subsequence FAILS the miniature
       gate; its gate result is recorded. If it passes, exit 1 and
       the report flags the gate as non-discriminating at this
       length.
  Null:
    U1 extraction from the UNPLANTED shuffled payload (before
       planting) must NOT pass the miniature gate; its gate result
       is recorded. If it passes, exit 1.

Dependencies: standard library + numpy only (oracle_verified itself
uses the `cryptography` library, as in every 074+ probe; this script
imports no scipy/base58/coincurve). No fitted offsets. No network.
Candidate material: hashes/counts only. Run only in CI.
Output: experiments/077-restricted-decoder-2026-11-30/results/
        e09_controls_report.json ; prints a one-line summary.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/077-...
OUT = EXP_DIR / "results" / "e09_controls_report.json"

ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
ORACLE_PATH = (
    ROOT
    / "experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py"
)

SEED = 20261129

TARGETS = (
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
)

# Restricted intersection definition (shared context / PROTOCOL).
RESTRICTED_COLUMNS = (4, 9)        # index mod 16
RESTRICTED_CLASSES = ("B", "D")    # aligned selector symbols

# Planted plaintext construction (exact; see module docstring):
# base sentence "TAKE THE KEY" with spaces removed, repeated and
# truncated to the intersection length n counted in-script.
PLANTED_BASE_SENTENCE = "TAKE THE KEY"
PLANTED_BASE = "TAKETHEKEY"


def fail(msg: str) -> None:
    raise SystemExit(f"E09 FAIL: {msg}")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# Verified oracle -- the ONLY permitted derivation path (import by path).
# ---------------------------------------------------------------------------


def load_oracle():
    if not ORACLE_PATH.is_file():
        fail(f"missing verified oracle: {ORACLE_PATH}")
    spec = importlib.util.spec_from_file_location("oracle_verified", ORACLE_PATH)
    if spec is None or spec.loader is None:
        fail(f"cannot build import spec for oracle: {ORACLE_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["oracle_verified"] = module
    spec.loader.exec_module(module)
    for name in ("self_check", "is_valid_scalar", "addresses_from_material"):
        if not callable(getattr(module, name, None)):
            fail(f"oracle_verified lacks callable {name}")
    return module


ORACLE = load_oracle()

# ---------------------------------------------------------------------------
# Structured-plaintext scorer -- copied verbatim from
# experiments/076-order-signal-2026-11-29/scripts/
# d08_cosmic_combinations.py (which copied it verbatim from
# experiments/075-digitstream-blobs-2026-11-29/scripts/
# c05_digitstream_positional.py, itself copied verbatim from
# experiments/073-positional-decoder-2026-11-29/scripts/a09_controls.py;
# COMMON_WORDS / STRUCTURED_* / structured_score).
# ---------------------------------------------------------------------------

COMMON_WORDS = sorted({
    "THE", "AND", "FOR", "ARE", "BUT", "NOT", "YOU", "ALL", "ANY", "CAN",
    "HAD", "HER", "WAS", "ONE", "OUR", "OUT", "HAS", "HIS", "HOW", "MAN",
    "NEW", "NOW", "OLD", "SEE", "TWO", "WAY", "WHO", "DID", "ITS", "LET",
    "PUT", "SAY", "SHE", "TOO", "USE", "THAT", "WITH", "HAVE", "THIS",
    "WILL", "YOUR", "FROM", "THEY", "KNOW", "WANT", "BEEN", "GOOD", "MUCH",
    "SOME", "TIME", "VERY", "WHEN", "COME", "HERE", "JUST", "LIKE", "LONG",
    "MAKE", "MANY", "MORE", "ONLY", "OVER", "SUCH", "TAKE", "THAN", "THEM",
    "WELL", "WERE", "WHAT", "YEAR", "WORK", "BACK", "CALL", "FIRST", "WORLD",
    "EVEN", "FIND", "GIVE", "HOUSE", "LARGE", "LEARN", "NEVER", "OTHER",
    "PLACE", "POINT", "RIGHT", "SMALL", "SOUND", "SPELL", "STILL", "STUDY",
    "THOSE", "THERE", "THESE", "THINK", "THREE", "WATER", "WHERE", "WHICH",
    "WRITE", "WOULD", "ABOUT", "AFTER", "AGAIN", "BELOW", "COULD", "EVERY",
    "FIRST", "FOUND", "GREAT", "MIGHT", "MUSIC", "NIGHT", "LIGHT", "UNDER",
    "STORY", "WHILE", "BEGIN", "EARTH", "EYES", "FATHER", "FEET", "FOOD",
    "GROUP", "HANDS", "KIND", "LETTER", "MOTHER", "ONCE", "PAPER", "RIVER",
    "SCHOOL", "SEA", "SECOND", "SENTENCE", "SOMETHING", "THOUGHT", "TOGETHER",
    "WHITE", "CHILDREN", "EXAMPLE", "IMPORTANT", "MOUNTAIN", "QUESTION",
    "ANSWER", "DIFFERENT", "FOLLOW", "PICTURE", "PRIVATE", "KEY", "SEED",
    "BITCOIN", "SECRET", "ADDRESS", "TAKE", "PLANTED", "BRAIN", "WALLET",
}, key=len, reverse=True)

STRUCTURED_COVERAGE_THRESHOLD = 0.65
STRUCTURED_MIN_LENGTH = 128


def structured_score(text: str) -> dict:
    """Greedy longest-match word coverage of the upper-cased text."""
    t = "".join(ch for ch in text.upper() if "A" <= ch <= "Z")
    covered = 0
    i = 0
    while i < len(t):
        hit = 0
        for w in COMMON_WORDS:
            if t.startswith(w, i):
                hit = len(w)
                break
        if hit:
            covered += hit
            i += hit
        else:
            i += 1
    coverage = covered / len(t) if t else 0.0
    top = Counter(t).most_common(1)[0][1] / len(t) if t else 1.0
    return {
        "scored_length": len(t),
        "covered_chars": covered,
        "coverage": coverage,
        "max_char_fraction": top,
        "threshold_coverage": STRUCTURED_COVERAGE_THRESHOLD,
        "threshold_min_length": STRUCTURED_MIN_LENGTH,
        "passes_scoring_half_only": bool(
            len(t) >= STRUCTURED_MIN_LENGTH
            and coverage >= STRUCTURED_COVERAGE_THRESHOLD
            and top <= 0.25),
        "note": ("Scoring half only. Full plaintext gate also requires the "
                 "shuffle-max condition and planted/inverse pass (A09.md d)."),
    }


def miniature_gate(text: str) -> dict:
    """Length-adapted A09 gate for a short restricted subsequence.

    Keeps A09's length-free criteria exactly (coverage >= 0.65, no
    char > 25%); replaces only the >= 128 presupposition with
    "the whole text is scored" (non-empty, all A-Z). See the module
    docstring for why the adaptation is unavoidable at this length.
    """
    score = structured_score(text)
    all_a_z = bool(text) and all("A" <= ch <= "Z" for ch in text)
    passes = bool(
        all_a_z
        and score["scored_length"] == len(text)
        and score["coverage"] >= STRUCTURED_COVERAGE_THRESHOLD
        and score["max_char_fraction"] <= 0.25
    )
    return {
        "text_length": len(text),
        "text_sha256": sha256_hex(text.encode("ascii")) if all_a_z else None,
        "all_a_z": all_a_z,
        "structured_score_verbatim": score,
        "adaptation": (
            "A09 thresholds kept (coverage >= 0.65, max char fraction "
            "<= 0.25); only the >= 128 scored-length presupposition is "
            "replaced by scored_length == text length, because the "
            "restricted intersection is shorter than 128 by construction"
        ),
        "passes_gate": passes,
    }


# ---------------------------------------------------------------------------
# E01 extraction, in miniature (copied definition, not imported).
# ---------------------------------------------------------------------------


def intersection_positions(selector: str) -> list[int]:
    return [
        i
        for i, symbol in enumerate(selector)
        if i % 16 in RESTRICTED_COLUMNS and symbol in RESTRICTED_CLASSES
    ]


def extract(payload: str, positions: list[int]) -> str:
    return "".join(payload[i] for i in positions)


# ---------------------------------------------------------------------------
# Main control run.
# ---------------------------------------------------------------------------


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    payload = report_doc["payload"]
    selector = report_doc["selector"]
    if len(payload) != 256 or len(selector) != 256:
        fail("order_report payload/selector are not both length 256")

    positions = intersection_positions(selector)
    n = len(positions)
    if n == 0:
        fail("restricted intersection is empty")

    # ---- Synthetic payload: seeded shuffle of the real letter bag,
    # ---- real selector kept aligned.
    bag = list(payload)
    shuffle_rng = np.random.default_rng(SEED)
    shuffled_payload = "".join(
        bag[i] for i in shuffle_rng.permutation(len(bag))
    )
    # The shuffle must preserve the bag exactly (sanity, not a gate).
    bag_preserved = Counter(shuffled_payload) == Counter(payload)

    # ---- Null control: extraction BEFORE planting.
    null_text = extract(shuffled_payload, positions)
    null_gate = miniature_gate(null_text)
    null_pass = bool(not null_gate["passes_gate"])

    # ---- Plant: repeated base sentence truncated to exactly n.
    repeats = (n + len(PLANTED_BASE) - 1) // len(PLANTED_BASE)
    planted = (PLANTED_BASE * repeats)[:n]
    planted_letters_in_alphabet = all(ch in set(payload) for ch in planted)

    planted_letters = list(shuffled_payload)
    displaced = "".join(planted_letters[i] for i in positions)
    for k, i in enumerate(positions):
        planted_letters[i] = planted[k]
    planted_payload = "".join(planted_letters)
    outside_identical = all(
        planted_payload[i] == shuffled_payload[i]
        for i in range(256)
        if i not in set(positions)
    )
    bag_perturbation = {
        "note": (
            "Planting replaces the shuffled letters at the "
            "intersection positions with the planted letters; the "
            "synthetic payload's letter bag is thereby perturbed "
            "(displaced letters removed, planted letters inserted), "
            "as in D09 (076). Positions outside the intersection are "
            "byte-identical to the unplanted shuffled payload."
        ),
        "displaced_sha256": sha256_hex(displaced.encode("ascii")),
        "displaced_counts": dict(sorted(Counter(displaced).items())),
        "planted_counts": dict(sorted(Counter(planted).items())),
        "bag_preserved_by_planting": bool(
            Counter(planted_payload) == Counter(payload)
        ),
        "outside_intersection_identical": bool(outside_identical),
    }

    # ---- Positive: E01 extraction + E02 direct reading on the plant.
    recovered = extract(planted_payload, positions)
    recovered_exact = bool(recovered == planted)
    recovered_gate = miniature_gate(recovered)
    gate_pass = bool(recovered_gate["passes_gate"])

    # ---- Positive: oracle check on sha256(recovered), oracle only.
    oracle_self = ORACLE.self_check()
    material = hashlib.sha256(recovered.encode("ascii")).digest()
    material_valid = bool(ORACLE.is_valid_scalar(material))
    hits: list[dict] = []
    derived_hashes = None
    derivation_error = None
    if material_valid:
        try:
            addresses = ORACLE.addresses_from_material(material)
            derived_hashes = {
                serialization: sha256_hex(address.encode("ascii"))
                for serialization, address in addresses.items()
            }
            for serialization, address in addresses.items():
                if address in TARGETS:
                    hits.append(
                        {
                            "reading": "sha256(recovered planted text)",
                            "serialization": serialization,
                            "address": address,
                        }
                    )
        except Exception as exc:  # recorded; assertion below fails
            derivation_error = repr(exc)
    oracle_pass = bool(
        oracle_self["all_pass"] and material_valid and derivation_error is None
    )

    # ---- Negative control: seeded shuffle of the recovered text.
    neg_rng = np.random.default_rng(SEED)
    shuffled_recovered = "".join(
        recovered[i] for i in neg_rng.permutation(len(recovered))
    )
    negative_gate = miniature_gate(shuffled_recovered)
    negative_pass = bool(not negative_gate["passes_gate"])
    gate_non_discriminating = bool(negative_gate["passes_gate"])

    controls = {
        "positive_extraction_exact": {
            "pass": recovered_exact,
            "planted_length": len(planted),
            "planted_sha256": sha256_hex(planted.encode("ascii")),
            "recovered_length": len(recovered),
            "recovered_sha256": sha256_hex(recovered.encode("ascii")),
        },
        "positive_plaintext_gate": {
            "pass": gate_pass,
            "gate": recovered_gate,
        },
        "positive_oracle_sha256_reading": {
            "pass": oracle_pass,
            "oracle_self_check_all_pass": bool(oracle_self["all_pass"]),
            "material_form": "sha256(recovered text)",
            "material_sha256": sha256_hex(material),
            "material_valid_scalar": material_valid,
            "derived_addresses_sha256": derived_hashes,
            "derivation_error": derivation_error,
            "target_hits": len(hits),
        },
        "negative_shuffled_recovered": {
            "pass": negative_pass,
            "construction": (
                "single permutation of the recovered subsequence drawn "
                "from a fresh numpy.random.default_rng(20261129) stream"
            ),
            "shuffled_sha256": sha256_hex(
                shuffled_recovered.encode("ascii")
            ),
            "gate": negative_gate,
            "gate_non_discriminating_at_this_length": gate_non_discriminating,
        },
        "null_unplanted_extraction": {
            "pass": null_pass,
            "extracted_sha256": sha256_hex(null_text.encode("ascii")),
            "gate": null_gate,
        },
    }
    all_pass = bool(
        bag_preserved
        and planted_letters_in_alphabet
        and outside_identical
        and recovered_exact
        and gate_pass
        and oracle_pass
        and negative_pass
        and null_pass
    )

    summary = (
        f"E09 controls: n={n} extraction_exact={recovered_exact} "
        f"gate={gate_pass} oracle={oracle_pass} "
        f"negative_fails_gate={negative_pass} null_fails_gate={null_pass} "
        f"all_pass={all_pass} hits={len(hits)}"
    )

    report = {
        "agent": "E09",
        "experiment": "077-restricted-decoder-2026-11-30",
        "script": (
            "experiments/077-restricted-decoder-2026-11-30/scripts/"
            "e09_controls.py"
        ),
        "summary": summary,
        "seed": SEED,
        "declared_counts": {
            "controls": 5,
            "intersection_positions": "counted in-script from real data",
            "address_checks": 2,  # sha256(recovered) x 2 serializations
        },
        "executed_counts": {
            "controls": 5,
            "intersection_positions": n,
            "address_checks": 2 if derived_hashes else 0,
        },
        "construction": {
            "source": (
                "experiments/072-prime-bit-selector-2026-10-14/"
                "order_report.json (payload + selector, CI-verified)"
            ),
            "payload_sha256": sha256_hex(payload.encode("ascii")),
            "selector_sha256": sha256_hex(selector.encode("ascii")),
            "payload_alphabet": "".join(sorted(set(payload))),
            "restriction": (
                "positions i with i mod 16 in {4, 9} AND selector[i] "
                "in {B, D}, increasing index order"
            ),
            "intersection_positions": positions,
            "synthetic_payload": (
                "real full256 letter bag shuffled by "
                "numpy.random.default_rng(20261129).permutation; real "
                "selector kept aligned"
            ),
            "synthetic_payload_sha256": sha256_hex(
                shuffled_payload.encode("ascii")
            ),
            "shuffle_preserves_bag": bool(bag_preserved),
            "planted_construction": (
                "base sentence 'TAKE THE KEY' (spaces removed: "
                "'TAKETHEKEY', 10 letters, all in the payload's "
                "23-letter alphabet) repeated ceil(n/10) times and "
                "truncated to exactly n letters; planted letters "
                "written into the intersection positions in order"
            ),
            "planted_length": len(planted),
            "planted_sha256": sha256_hex(planted.encode("ascii")),
            "planted_letters_all_in_payload_alphabet": bool(
                planted_letters_in_alphabet
            ),
            "planted_payload_sha256": sha256_hex(
                planted_payload.encode("ascii")
            ),
            "bag_perturbation": bag_perturbation,
        },
        "plaintext_gate": {
            "source": (
                "structured_score copied verbatim from 076 "
                "d08_cosmic_combinations.py (from 075 c05, from 073 "
                "a09_controls.py)"
            ),
            "miniature_adaptation": recovered_gate["adaptation"],
        },
        "oracle": {
            "module": (
                "experiments/074-oracle-recheck-2026-11-29/scripts/"
                "oracle_verified.py"
            ),
            "import": "by file path (importlib); no fallback, no local EC",
            "functions_used": [
                "self_check",
                "is_valid_scalar",
                "addresses_from_material",
            ],
            "targets": list(TARGETS),
        },
        "controls": controls,
        "hits": hits,
        "all_pass": all_pass,
        "limitations": (
            "Miniature validation only: this probe re-implements the "
            "E01 extraction + E02 direct-reading steps from their "
            "declared definitions and validates them on synthetic "
            "data; it does not import E01/E02 code (written in "
            "parallel) and says nothing about the real restricted "
            "subsequence. The verbatim A09 gate cannot pass at this "
            "length (its >= 128 presupposition); the miniature gate's "
            "adaptation is recorded in full in the report."
        ),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
