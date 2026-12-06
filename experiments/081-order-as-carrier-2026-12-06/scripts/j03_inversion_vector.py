"""J03 (Batch 009 / Experiment 081): inversion-vector readings.

Mirror of J02's reading battery, on the INVERSION VECTOR instead of
the rank stream. All definitions, forms, constructions and counts
are pre-registered in agents/J03.md (binding, written before this
script). No fitted offsets; no threshold changes after the fact.

Canonical objects:
  payload = 256 letters (23-letter alphabet; value = index in the
  sorted alphabet), aligned selector B/C/D/E per position, built by
  D02's construction and verified against order_report.json.
  full256 = all 256 positions. after_Z = the 211 positions with
  source_pair (keep index) >= 49, original order/indices retained,
  never reset.
  Per class c in {B,C,D,E}: within-class positions in object order,
  letters L_1..L_m.
  INVERSION VECTOR: a payload-order stream; for each position
  (within-class index i in its class), inv = #{j > i within the same
  class : L_j < L_i} (strictly smaller later letters). Length 256
  (full256) / 211 (after_Z). Total inversion count per class and per
  object is recorded.

Battery (per object x direction {forward, reversed}; "reversed" =
the computed vector read in reverse order, NOT recomputed):
  (1) values mod 23 -> alphabet letters: word score;
  (2) values mod 26 -> letters (0=A..25=Z): word score;
  (3) first differences (length n-1) mod 23 -> alphabet and
      mod 26 -> letters: word scores.
  4 scored streams per object per direction; 16 total.
  (4) oracle checks: inversion values as raw bytes (value mod 256
      per position) -> oracle addresses_from_material, per object
      per direction = 4 materials, each gated by the oracle's
      is_valid_scalar (E02 pattern). Exact target matches (both
      targets, both serializations) go in hits[].

Targets:
  1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe
  17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa

Address derivation ONLY via experiments/074-oracle-recheck-2026-11-29/
scripts/oracle_verified.py, imported by file path (importlib).
This script contains NO local EC math and NO fallback derivation.

Controls (exit 1 on any failure; see agents/J03.md for the full
pre-registration):
  C1 construction verification (payload/selector equality against
     order_report.json; after_Z size 211; grounded class sizes);
  C2 hand-computed fixtures: [2,0,1] -> inv [2,0,0];
     [1,0,2] -> inv [1,0,0] (single class);
  C3 oracle self_check + known-test-material derivation (E02);
  C4 sum of inv over each class == brute-force pair inversion
     count of that class's sequence (independent loops), for both
     real objects and the synthetic payload;
  C5 planted English control sentence passes the word scorer
     (E02 pattern);
  C6 planted inversion control: synthetic payload with the real
     selector/class sizes, distinct ranks per class, built by the
     Lehmer construction from a target inversion vector whose
     values at the planted positions P (within-class remaining
     count >= 16; |P| = 192) are the alphabet values of "BTCSEED"
     repeated over P in payload order (tail positions carry 0).
     Criterion: the machinery recovers the planted word EXACTLY on
     P; a within-class shuffled synthetic (seed 20261206) must NOT
     recover it.

Deterministic. Stdlib + numpy only. Candidate material: hashes and
counts only. No network. Run only in CI.

Writes results/j03_inversion_vector_report.json and prints exactly
one summary line.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/081-...
OUT = EXP_DIR / "results" / "j03_inversion_vector_report.json"

ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
PRIMARY_PAGE = ROOT / "raw/web/live/salphaseion/response.bin"
ORACLE_PATH = (
    ROOT
    / "experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py"
)

TARGETS = (
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
)

OBJECT_NAMES = ("full256", "after_Z")
DIRECTIONS = ("forward", "reversed")
CLASS_NAMES = ("B", "C", "D", "E")
PLANTED_WORD = "BTCSEED"
SHUFFLE_SEED = 20261206

# Class sizes grounded from order_report.json (see agents/J03.md).
EXPECTED_CLASS_SIZES = {
    "full256": {"B": 51, "C": 80, "D": 64, "E": 61},
    "after_Z": {"B": 43, "C": 62, "D": 52, "E": 54},
}

DECLARED_COUNTS = {
    "objects": 2,
    "directions_per_object": 2,
    "inversion_streams": 4,
    "scored_streams": 16,
    "gate_evaluations": 16,
    "oracle_material_evaluations": 4,
    "max_address_target_comparisons": 16,
    "classes_per_object": 4,
    "planted_positions": 192,
    "fixtures": 2,
}

# Known 32-byte test material for the derivation positive control
# (public test string, not a puzzle candidate; E02 pattern).
KNOWN_TEST_MATERIAL = b"J03-KNOWN-TEST-MATERIAL-00000001"
assert len(KNOWN_TEST_MATERIAL) == 32

# Planted English control sentence for the plaintext gate (141 scored
# letters; every word is in the gate's COMMON_WORDS vocabulary;
# copied from E02).
CONTROL_SENTENCE = (
    "THE FIRST MAN WILL TAKE THE LETTER AND WRITE THE ANSWER AND THE "
    "QUESTION ABOUT THE WATER AND THE EARTH UNDER THE LIGHT AND THE "
    "MOUNTAIN AND THE RIVER AND THE SEA AND THE STORY"
)


def fail(msg: str) -> None:
    raise SystemExit(f"J03 FAIL: {msg}")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# Verified oracle -- the ONLY permitted derivation path (import by path;
# pattern copied from experiments/077-restricted-decoder-2026-11-30/
# scripts/e02_direct_readings.py).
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
    for name in ("is_valid_scalar", "addresses_from_material", "self_check"):
        if not callable(getattr(module, name, None)):
            fail(f"oracle_verified lacks callable {name}")
    return module


ORACLE = load_oracle()

# ---------------------------------------------------------------------------
# Input construction -- copied from
# experiments/076-order-signal-2026-11-29/scripts/d02_order_statistics.py
# (build_inputs; square/decode copied there verbatim from
# experiments/069-prime-balance-2026-10-13/bifid_audit.py, keep-list
# construction re-expressing experiments/070-binary-partitions-2026-10-13/
# probe.py inputs() with the standard library only).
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
# Structured-plaintext scorer -- copied verbatim from
# experiments/077-restricted-decoder-2026-11-30/scripts/
# e02_direct_readings.py (which copied it verbatim from
# experiments/076-order-signal-2026-11-29/scripts/
# d08_cosmic_combinations.py, itself copied verbatim from
# experiments/075-digitstream-blobs-2026-11-29/scripts/
# c05_digitstream_positional.py, itself from
# experiments/073-positional-decoder-2026-11-29/scripts/a09_controls.py;
# COMMON_WORDS / STRUCTURED_* / structured_score; A09.md section (d)).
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


# ---------------------------------------------------------------------------
# Inversion-vector machinery (canonical definition, agents/J03.md).
# ---------------------------------------------------------------------------


def inversion_vector(values: list, classes: list) -> list:
    """Payload-order inversion vector.

    For each position, with within-class index i in its class:
    inv = #{j > i within the same class : L_j < L_i} (strict).
    """
    result = [0] * len(values)
    for cls in CLASS_NAMES:
        idx = [k for k in range(len(values)) if classes[k] == cls]
        seq = [values[k] for k in idx]
        m = len(seq)
        for a in range(m):
            count = 0
            for b in range(a + 1, m):
                if seq[b] < seq[a]:
                    count += 1
            result[idx[a]] = count
    return result


def brute_force_inversions(seq: list) -> int:
    """Pairs i < j with seq[i] > seq[j] (strict); independent loop."""
    total = 0
    for i in range(len(seq)):
        for j in range(i + 1, len(seq)):
            if seq[i] > seq[j]:
                total += 1
    return total


def class_sequences(values: list, classes: list) -> dict:
    """Within-class value sequences in object order, per class."""
    return {
        cls: [values[k] for k in range(len(values)) if classes[k] == cls]
        for cls in CLASS_NAMES
    }


def lehmer_construct(inv_seq: list) -> list:
    """Unique permutation of distinct ranks 0..m-1 with the given
    inversion vector (Lehmer construction, agents/J03.md): process
    i = 0..m-1, L_i = the inv_i-th smallest (0-indexed) unused rank.
    Requires 0 <= inv_i <= m-1-i for every i."""
    unused = list(range(len(inv_seq)))
    out = []
    for v in inv_seq:
        out.append(unused.pop(v))
    return out


# ---------------------------------------------------------------------------
# Planted self-control (exact algorithm pre-registered in agents/J03.md).
# ---------------------------------------------------------------------------


def planted_positions(selector: str) -> list:
    """Payload-order positions whose within-class remaining count
    U = m-1-i is >= 16 (the maximum BTCSEED alphabet value)."""
    planted = []
    for cls in CLASS_NAMES:
        idx = [k for k in range(256) if selector[k] == cls]
        m = len(idx)
        for i, pos in enumerate(idx):
            if m - 1 - i >= 16:
                planted.append(pos)
    return sorted(planted)


def build_synthetic(selector: str, alphabet: str) -> tuple:
    """Return (values, planted_pos, target_word).

    Per class: target inversion vector = planted alphabet values of
    "BTCSEED" repeated over the planted positions in payload order
    (0 at tail positions); letter values = Lehmer construction of
    that vector (distinct ranks per class)."""
    planted = planted_positions(selector)
    target_word = "".join(
        PLANTED_WORD[j % len(PLANTED_WORD)] for j in range(len(planted))
    )
    target_value = {
        pos: alphabet.index(target_word[j]) for j, pos in enumerate(planted)
    }
    values = [0] * 256
    for cls in CLASS_NAMES:
        idx = [k for k in range(256) if selector[k] == cls]
        inv_seq = [target_value.get(pos, 0) for pos in idx]
        ranks = lehmer_construct(inv_seq)
        for pos, rank in zip(idx, ranks):
            values[pos] = rank
    return values, planted, target_word


def recover_planted(values: list, selector: str, planted: list,
                    alphabet: str) -> str:
    """Run the shared machinery and read the planted positions."""
    classes = [selector[k] for k in range(256)]
    inv = inversion_vector(values, classes)
    return "".join(alphabet[inv[pos] % 23] for pos in planted)


# ---------------------------------------------------------------------------
# Controls
# ---------------------------------------------------------------------------


def run_controls(built: dict, report_payload: str, report_selector: str,
                 objects: dict, alphabet: str) -> dict:
    controls: dict = {}

    # C1: construction verification.
    c1_passed = bool(
        built["payload"] == report_payload
        and built["selector"] == report_selector
        and len(objects["after_Z"]["positions"]) == 211
        and all(
            len(objects[obj]["class_sizes"][cls])
            == EXPECTED_CLASS_SIZES[obj][cls]
            for obj in OBJECT_NAMES
            for cls in CLASS_NAMES
        )
    )
    controls["construction_verification"] = {
        "payload_matches_order_report": bool(
            built["payload"] == report_payload
        ),
        "selector_matches_order_report": bool(
            built["selector"] == report_selector
        ),
        "after_z_size": len(objects["after_Z"]["positions"]),
        "after_z_size_expected": 211,
        "class_sizes": {
            obj: {
                cls: len(objects[obj]["class_sizes"][cls])
                for cls in CLASS_NAMES
            }
            for obj in OBJECT_NAMES
        },
        "passed": c1_passed,
    }

    # C2: hand-computed fixtures (single class).
    fixture_cases = [
        ([2, 0, 1], [2, 0, 0]),
        ([1, 0, 2], [1, 0, 0]),
    ]
    fixture_results = []
    for seq, expected in fixture_cases:
        got = inversion_vector(seq, ["B"] * len(seq))
        fixture_results.append(
            {
                "letters": seq,
                "expected_inv": expected,
                "computed_inv": got,
                "passed": bool(got == expected),
            }
        )
    controls["fixtures"] = {
        "cases": fixture_results,
        "passed": bool(all(r["passed"] for r in fixture_results)),
    }

    # C3: oracle self-check + known-test-material derivation (E02).
    self_check = ORACLE.self_check()
    digest = hashlib.sha256(KNOWN_TEST_MATERIAL).digest()
    derived_ok = False
    if ORACLE.is_valid_scalar(digest):
        addresses = ORACLE.addresses_from_material(digest)
        derived_ok = bool(
            set(addresses) == {"compressed", "uncompressed"}
            and all(isinstance(a, str) and a for a in addresses.values())
        )
    controls["oracle"] = {
        "self_check_all_pass": bool(self_check["all_pass"]),
        "known_test_material_digest_valid_scalar": bool(
            ORACLE.is_valid_scalar(digest)
        ),
        "known_test_material_derived_without_error": derived_ok,
        "passed": bool(self_check["all_pass"] and derived_ok),
    }

    # C4: sum of inv per class == brute-force pair count, both real
    # objects and the synthetic payload (independent loops).
    sum_checks = []
    for obj in OBJECT_NAMES:
        seqs = class_sequences(objects[obj]["values"], objects[obj]["classes"])
        inv = objects[obj]["inv"]
        for cls in CLASS_NAMES:
            idx = [
                k
                for k in range(len(objects[obj]["values"]))
                if objects[obj]["classes"][k] == cls
            ]
            inv_sum = sum(inv[k] for k in idx)
            brute = brute_force_inversions(seqs[cls])
            sum_checks.append(
                {
                    "object": obj,
                    "class": cls,
                    "inv_sum": int(inv_sum),
                    "brute_force_pairs": int(brute),
                    "passed": bool(inv_sum == brute),
                }
            )
    controls["sum_identity"] = {
        "checks": sum_checks,
        "passed": bool(all(r["passed"] for r in sum_checks)),
    }

    # C5: word-scorer machinery on the planted English sentence (E02).
    control_score = structured_score(CONTROL_SENTENCE)
    controls["planted_plaintext_gate"] = {
        "sentence_scored_length": control_score["scored_length"],
        "passed": bool(control_score["passes_scoring_half_only"]),
    }

    # C6: planted inversion control (exact algorithm in agents/J03.md).
    selector = report_selector
    synth_values, planted, target_word = build_synthetic(selector, alphabet)
    synth_classes = [selector[k] for k in range(256)]
    synth_inv = inversion_vector(synth_values, synth_classes)
    synth_seqs = class_sequences(synth_values, synth_classes)
    synth_sum_ok = all(
        sum(
            synth_inv[k]
            for k in range(256)
            if synth_classes[k] == cls
        )
        == brute_force_inversions(synth_seqs[cls])
        for cls in CLASS_NAMES
    )
    recovered = recover_planted(synth_values, selector, planted, alphabet)
    exact_recovery = bool(recovered == target_word)

    rng = np.random.default_rng(SHUFFLE_SEED)
    shuffled_values = list(synth_values)
    for cls in CLASS_NAMES:
        idx = [k for k in range(256) if selector[k] == cls]
        ranks = [synth_values[k] for k in idx]
        permuted = rng.permutation(np.array(ranks, dtype=int))
        for pos, rank in zip(idx, permuted.tolist()):
            shuffled_values[pos] = int(rank)
    recovered_shuffled = recover_planted(
        shuffled_values, selector, planted, alphabet
    )
    shuffled_clean = bool(recovered_shuffled != target_word)

    controls["planted_inversion"] = {
        "planted_positions": len(planted),
        "target_word_length": len(target_word),
        "target_word_sha256": sha256_hex(target_word.encode("ascii")),
        "recovered_sha256": sha256_hex(recovered.encode("ascii")),
        "exact_recovery": exact_recovery,
        "synthetic_sum_identity": bool(synth_sum_ok),
        "shuffle_seed": SHUFFLE_SEED,
        "shuffled_recovered_sha256": sha256_hex(
            recovered_shuffled.encode("ascii")
        ),
        "shuffled_does_not_recover": shuffled_clean,
        "passed": bool(exact_recovery and shuffled_clean and synth_sum_ok),
    }

    controls["all_pass"] = bool(
        controls["construction_verification"]["passed"]
        and controls["fixtures"]["passed"]
        and controls["oracle"]["passed"]
        and controls["sum_identity"]["passed"]
        and controls["planted_plaintext_gate"]["passed"]
        and controls["planted_inversion"]["passed"]
    )
    return controls


# ---------------------------------------------------------------------------
# Main scan
# ---------------------------------------------------------------------------


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    report_payload = report_doc["payload"]
    report_selector = report_doc["selector"]

    built = build_inputs()
    payload = built["payload"]
    selector = built["selector"]
    keep = built["keep"]

    alphabet = "".join(sorted(set(payload)))
    if len(alphabet) != 23:
        fail(f"alphabet size {len(alphabet)} != 23")

    object_positions = {
        "full256": list(range(256)),
        "after_Z": [i for i in range(256) if keep[i] >= 49],
    }

    objects: dict = {}
    for obj in OBJECT_NAMES:
        positions = object_positions[obj]
        values = [alphabet.index(payload[i]) for i in positions]
        classes = [selector[i] for i in positions]
        inv = inversion_vector(values, classes)
        seqs = class_sequences(values, classes)
        class_totals = {
            cls: {
                "size": len(seqs[cls]),
                "total_inversions": int(
                    sum(
                        inv[k]
                        for k in range(len(values))
                        if classes[k] == cls
                    )
                ),
            }
            for cls in CLASS_NAMES
        }
        objects[obj] = {
            "positions": positions,
            "values": values,
            "classes": classes,
            "inv": inv,
            "class_sizes": seqs,
            "class_totals": class_totals,
            "total_inversions": int(sum(inv)),
        }

    controls = run_controls(
        built, report_payload, report_selector, objects, alphabet
    )

    # ---- Battery ------------------------------------------------------
    hits: list[dict] = []
    streams: list[dict] = []
    oracle_readings: list[dict] = []
    gate_passes = 0
    material_evaluations = 0
    valid_materials = 0
    address_checks_executed = 0

    for obj in OBJECT_NAMES:
        inv = objects[obj]["inv"]
        for direction in DIRECTIONS:
            directed = inv if direction == "forward" else inv[::-1]
            diffs = [
                directed[k + 1] - directed[k] for k in range(len(directed) - 1)
            ]
            forms = [
                (
                    "mod23_alphabet",
                    "".join(alphabet[v % 23] for v in directed),
                ),
                (
                    "mod26_letters",
                    "".join(chr(ord("A") + v % 26) for v in directed),
                ),
                (
                    "diff_mod23_alphabet",
                    "".join(alphabet[v % 23] for v in diffs),
                ),
                (
                    "diff_mod26_letters",
                    "".join(chr(ord("A") + v % 26) for v in diffs),
                ),
            ]
            for form, text in forms:
                score = structured_score(text)
                if score["passes_scoring_half_only"]:
                    gate_passes += 1
                streams.append(
                    {
                        "object": obj,
                        "direction": direction,
                        "form": form,
                        "length": len(text),
                        "stream_sha256": sha256_hex(text.encode("ascii")),
                        "structured_score": score,
                        "gate_pass_scoring_half": bool(
                            score["passes_scoring_half_only"]
                        ),
                    }
                )

            # Oracle: raw byte material (value mod 256 per position).
            material = bytes(v % 256 for v in directed)
            material_evaluations += 1
            reading = {
                "object": obj,
                "direction": direction,
                "form": "raw_bytes_mod256",
                "material_length": len(material),
                "material_sha256": sha256_hex(material),
                "valid_scalar": bool(ORACLE.is_valid_scalar(material)),
                "checks": 0,
                "addresses_sha256": None,
            }
            if reading["valid_scalar"]:
                valid_materials += 1
                addresses = ORACLE.addresses_from_material(material)
                reading["addresses_sha256"] = {
                    serialization: sha256_hex(address.encode("ascii"))
                    for serialization, address in addresses.items()
                }
                for serialization in ("compressed", "uncompressed"):
                    reading["checks"] += len(TARGETS)
                    if addresses[serialization] in TARGETS:
                        hits.append(
                            {
                                "object": obj,
                                "direction": direction,
                                "material_form": "raw_bytes_mod256",
                                "address": addresses[serialization],
                                "serialization": serialization,
                            }
                        )
            address_checks_executed += reading["checks"]
            oracle_readings.append(reading)

    executed_counts = {
        "objects": len(OBJECT_NAMES),
        "directions_per_object": len(DIRECTIONS),
        "inversion_streams": len(OBJECT_NAMES) * len(DIRECTIONS),
        "scored_streams": len(streams),
        "gate_evaluations": len(streams),
        "oracle_material_evaluations": material_evaluations,
        "classes_per_object": len(CLASS_NAMES),
        "planted_positions": controls["planted_inversion"][
            "planted_positions"
        ],
        "fixtures": len(controls["fixtures"]["cases"]),
    }
    counts_match = all(
        executed_counts[key] == DECLARED_COUNTS[key] for key in executed_counts
    )

    summary = (
        f"J03 inversion-vector: streams={len(streams)}/"
        f"{DECLARED_COUNTS['scored_streams']} gate_passes={gate_passes} "
        f"materials={material_evaluations}/"
        f"{DECLARED_COUNTS['oracle_material_evaluations']} "
        f"valid={valid_materials} address_checks={address_checks_executed} "
        f"hits={len(hits)} controls_pass={controls['all_pass']} "
        f"counts_match={counts_match} -> {OUT.relative_to(ROOT)}"
    )

    report = {
        "agent": "J03",
        "experiment": "081-order-as-carrier-2026-12-06",
        "script": "experiments/081-order-as-carrier-2026-12-06/scripts/"
                  "j03_inversion_vector.py",
        "summary": summary,
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": executed_counts,
        "counts_match": bool(counts_match),
        "controls": controls,
        "hits": hits,
        "targets": list(TARGETS),
        "objects": {
            obj: {
                "size": len(objects[obj]["positions"]),
                "total_inversions": objects[obj]["total_inversions"],
                "class_totals": objects[obj]["class_totals"],
                "inversion_vector_sha256": sha256_hex(
                    bytes(v % 256 for v in objects[obj]["inv"])
                ),
            }
            for obj in OBJECT_NAMES
        },
        "streams": streams,
        "oracle_readings": oracle_readings,
        "gate_passes_scoring_half": gate_passes,
        "valid_scalar_materials": valid_materials,
        "address_checks_executed": address_checks_executed,
        "construction": {
            "source": "payload/selector rebuilt by D02's build_inputs "
                      "(copied from experiments/076-order-signal-"
                      "2026-11-29/scripts/d02_order_statistics.py) and "
                      "verified against experiments/072-prime-bit-"
                      "selector-2026-10-14/order_report.json",
            "objects": "full256 = all 256 positions; after_Z = the "
                       "211 positions with source_pair (keep index) "
                       ">= 49, original order/indices retained, never "
                       "reset",
            "alphabet": alphabet,
        },
        "definitions": {
            "inversion_vector": "payload-order stream; per position, "
                                "inv = #{j > i within the same class: "
                                "L_j < L_i} (strictly smaller later "
                                "letters)",
            "reversed": "the computed inversion vector read in "
                        "reverse order (not recomputed)",
            "first_differences": "diff_i = v_{i+1} - v_i of the "
                                 "directed stream, then mod 23 / "
                                 "mod 26",
        },
        "oracle": {
            "module": "experiments/074-oracle-recheck-2026-11-29/scripts/"
                      "oracle_verified.py",
            "import": "by file path (importlib); no fallback, no local EC",
            "functions_used": [
                "is_valid_scalar",
                "addresses_from_material",
                "self_check",
            ],
        },
        "plaintext_gate_source": (
            "structured_score copied verbatim from "
            "experiments/077-restricted-decoder-2026-11-30/scripts/"
            "e02_direct_readings.py (itself copied verbatim from 076 "
            "d08_cosmic_combinations.py, from 075 "
            "c05_digitstream_positional.py, from 073 a09_controls.py; "
            "A09 plaintext gate, scoring half only)"
        ),
        "limitations": (
            "The raw-byte oracle materials are 256 / 211 bytes, so "
            "none is a valid 32-byte secp256k1 scalar by construction "
            "and no derivation is expected; the evaluations are "
            "recorded with hashes only, per the pre-registered "
            "battery. The planted control plants the word exactly on "
            "the 192 positions that can carry it (within-class "
            "remaining count >= 16); a literal repetition at every "
            "position is impossible for any inversion vector because "
            "each class's final entry is forced to 0 (agents/J03.md)."
        ),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    # Exit 1 if any control fails or counts diverge (pre-registration).
    return 0 if (controls["all_pass"] and counts_match) else 1


if __name__ == "__main__":
    raise SystemExit(main())
