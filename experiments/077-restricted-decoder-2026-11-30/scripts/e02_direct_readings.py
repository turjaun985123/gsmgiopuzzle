"""E02 (Batch 005 / Experiment 077): direct readings of the restricted
subsequences.

The restricted sets are those localised by 076 D04 (CI-verified):
payload positions with original index == 4 or 9 (mod 16) ("columns"),
and positions whose aligned selector symbol is B or D ("classes"),
over the two objects full256 (all 256 positions) and after_Z (the 211
positions after the sole Z; original indices are NOT reset).

Extraction is re-derived independently in this script, directly from
experiments/072-prime-bit-selector-2026-10-14/order_report.json
("payload": 256 letters; "selector": 256 aligned B/C/D/E symbols),
with the same construction E01 uses:

  per object (2) x per restriction (7) = 14 subsequences:
    cols_only         index mod 16 in {4, 9}
    classes_only      selector in {B, D}
    cols_and_classes  both conditions
    col4_only         index mod 16 == 4
    col9_only         index mod 16 == 9
    classB_only       selector == B
    classD_only       selector == D

  Expected lengths (counted from order_report.json; asserted in-run,
  a mismatch exits 1 because it would invalidate the extraction):
    full256: cols 32, classes 115, cols&classes 12, col4 16, col9 16,
             B 51, D 64
    after_Z: cols 26, classes 95,  cols&classes 11, col4 13, col9 13,
             B 43, D 52

Streams: each subsequence forward and reversed = 14 x 2 = 28 streams.

Per stream:
  (1) plaintext gate on the stream as text -- the structured-plaintext
      scorer copied VERBATIM from
      experiments/076-order-signal-2026-11-29/scripts/
      d08_cosmic_combinations.py (which copied it verbatim from
      075 c05, itself from 073 a09_controls.py; coverage >= 0.65 over
      >= 128 scored A-Z chars, no char > 25%; scoring half only, as in
      the source).
  (2) oracle checks on exactly these materials:
        stream_ascii_32            the stream's ASCII bytes, ONLY if
                                   the stream is exactly 32 bytes long
        sha256_stream_ascii        sha256(stream ASCII)
        sha256_a1z26_digit_string  sha256 of the A1Z26 digit string of
                                   the stream (A=1..Z=26, concatenated
                                   decimal, ASCII)
      Exactly 2 of the 28 streams are 32 bytes long (full256
      cols_only, forward and reversed), so the declared number of
      oracle material evaluations is 28 x 2 + 2 = 58. Each material
      that is a valid secp256k1 scalar per the verified oracle yields
      both serializations x both prize targets = 4 target comparisons
      (declared maximum 58 x 4 = 232; the executed count is recorded
      separately). Derived addresses are recorded as sha256 hashes
      only; exact target hits go in hits[] with the address, its
      serialization, and the stream/material that produced it.

Prize targets:
  1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe
  17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa

Address derivation ONLY via experiments/074-oracle-recheck-2026-11-29/
scripts/oracle_verified.py, imported by file path (importlib):
addresses_from_material, is_valid_scalar, self_check. This script
contains NO local EC math and NO fallback derivation; if the oracle
cannot be imported it fails loudly. No fitted offsets.

Positive controls (any failure exits 1):
  * oracle self_check() must pass (all_pass);
  * sha256 of a known 32-byte test material (embedded below, exactly
    32 bytes) must be a valid scalar and derive both serializations
    without error;
  * the plaintext gate must pass on a planted English sentence of
    comparable length embedded below as a control string (141 scored
    letters, composed of gate-vocabulary words).

Deterministic (no timestamps, no randomness). Standard library only
(numpy is permitted but not needed). Candidate material: hashes and
counts only. No network. Run only in CI.

Writes results/e02_direct_readings_report.json and prints a one-line
summary.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/077-...
OUT = EXP_DIR / "results" / "e02_direct_readings_report.json"

ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
ORACLE_PATH = (
    ROOT
    / "experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py"
)

TARGETS = (
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
)

OBJECT_NAMES = ("full256", "after_Z")
RESTRICTION_NAMES = (
    "cols_only",
    "classes_only",
    "cols_and_classes",
    "col4_only",
    "col9_only",
    "classB_only",
    "classD_only",
)
DIRECTIONS = ("forward", "reversed")

# Lengths counted from order_report.json; asserted against the
# in-script extraction (see module docstring).
EXPECTED_LENGTHS = {
    "full256": {
        "cols_only": 32,
        "classes_only": 115,
        "cols_and_classes": 12,
        "col4_only": 16,
        "col9_only": 16,
        "classB_only": 51,
        "classD_only": 64,
    },
    "after_Z": {
        "cols_only": 26,
        "classes_only": 95,
        "cols_and_classes": 11,
        "col4_only": 13,
        "col9_only": 13,
        "classB_only": 43,
        "classD_only": 52,
    },
}

DECLARED_COUNTS = {
    "objects": 2,
    "restrictions_per_object": 7,
    "subsequences": 14,
    "directions_per_subsequence": 2,
    "streams": 28,
    "gate_evaluations": 28,
    "hashed_materials_per_stream": 2,
    "raw32_material_streams": 2,
    "oracle_material_evaluations": 58,
    "serializations_per_valid_material": 2,
    "targets": 2,
    "max_address_target_comparisons": 232,
}

# Known 32-byte test material for the derivation positive control
# (public test string, not a puzzle candidate).
KNOWN_TEST_MATERIAL = b"E02-KNOWN-TEST-MATERIAL-00000001"
assert len(KNOWN_TEST_MATERIAL) == 32

# Planted English control sentence for the plaintext gate (141 scored
# letters; every word is in the gate's COMMON_WORDS vocabulary).
CONTROL_SENTENCE = (
    "THE FIRST MAN WILL TAKE THE LETTER AND WRITE THE ANSWER AND THE "
    "QUESTION ABOUT THE WATER AND THE EARTH UNDER THE LIGHT AND THE "
    "MOUNTAIN AND THE RIVER AND THE SEA AND THE STORY"
)


def fail(msg: str) -> None:
    raise SystemExit(f"E02 FAIL: {msg}")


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
    for name in ("is_valid_scalar", "addresses_from_material", "self_check"):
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
# Extraction -- re-derived independently from order_report.json.
# Original indices are never reset: column = original index mod 16,
# class = aligned selector symbol at the original index.
# ---------------------------------------------------------------------------


def restriction_match(name: str, index: int, selector_symbol: str) -> bool:
    col = index % 16
    in_cols = col in (4, 9)
    in_classes = selector_symbol in ("B", "D")
    if name == "cols_only":
        return in_cols
    if name == "classes_only":
        return in_classes
    if name == "cols_and_classes":
        return in_cols and in_classes
    if name == "col4_only":
        return col == 4
    if name == "col9_only":
        return col == 9
    if name == "classB_only":
        return selector_symbol == "B"
    if name == "classD_only":
        return selector_symbol == "D"
    fail(f"unknown restriction {name!r}")


def extract(payload: str, selector: str) -> tuple[dict, dict]:
    """Return (subsequences, census). subsequences[object][restriction]
    is the letter string in original-index order."""
    if len(payload) != 256 or len(selector) != 256:
        fail(f"payload/selector lengths {len(payload)}/{len(selector)} != 256")
    if payload.count("Z") != 1:
        fail(f"payload Z count {payload.count('Z')} != 1 (sole Z required)")
    z_index = payload.index("Z")
    object_positions = {
        "full256": list(range(256)),
        "after_Z": [i for i in range(256) if i > z_index],
    }
    if len(object_positions["after_Z"]) != 211:
        fail(f"after_Z size {len(object_positions['after_Z'])} != 211")

    subsequences: dict = {}
    census: dict = {}
    for obj in OBJECT_NAMES:
        subsequences[obj] = {}
        census[obj] = {}
        for name in RESTRICTION_NAMES:
            positions = [
                i
                for i in object_positions[obj]
                if restriction_match(name, i, selector[i])
            ]
            text = "".join(payload[i] for i in positions)
            if len(text) != EXPECTED_LENGTHS[obj][name]:
                fail(
                    f"extraction length mismatch {obj}/{name}: "
                    f"{len(text)} != expected {EXPECTED_LENGTHS[obj][name]}"
                )
            subsequences[obj][name] = text
            census[obj][name] = {
                "length": len(text),
                "positions_count": len(positions),
                "first_position": positions[0] if positions else None,
                "last_position": positions[-1] if positions else None,
                "sha256": sha256_hex(text.encode("ascii")),
            }
    census["z_index"] = z_index
    census["object_sizes"] = {
        obj: len(object_positions[obj]) for obj in OBJECT_NAMES
    }
    return subsequences, census


def a1z26_digit_string(text: str) -> str:
    """A=1..Z=26 concatenated decimal digit string (ASCII)."""
    return "".join(str(ord(c) - ord("A") + 1) for c in text)


# ---------------------------------------------------------------------------
# Oracle readings -- oracle_verified ONLY. Per stream: the raw ASCII
# bytes if exactly 32 bytes, sha256(stream ASCII), and sha256 of the
# A1Z26 digit string. Non-hit derived addresses are recorded as
# sha256 hashes only.
# ---------------------------------------------------------------------------


def oracle_readings(stream: str, obj: str, restriction: str,
                    direction: str, hits: list) -> tuple:
    stream_ascii = stream.encode("ascii")
    digit_string = a1z26_digit_string(stream)
    materials = []
    if len(stream_ascii) == 32:
        materials.append(("stream_ascii_32", stream_ascii))
    materials.append(
        ("sha256_stream_ascii", hashlib.sha256(stream_ascii).digest())
    )
    materials.append(
        (
            "sha256_a1z26_digit_string",
            hashlib.sha256(digit_string.encode("ascii")).digest(),
        )
    )
    readings = []
    checks = 0
    evaluations = 0
    for form, material in materials:
        evaluations += 1
        reading = {
            "form": form,
            "material_sha256": sha256_hex(material),
            "valid_scalar": bool(ORACLE.is_valid_scalar(material)),
            "checks": 0,
            "addresses_sha256": None,
        }
        if reading["valid_scalar"]:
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
                            "restriction": restriction,
                            "direction": direction,
                            "material_form": form,
                            "address": addresses[serialization],
                            "serialization": serialization,
                        }
                    )
        checks += reading["checks"]
        readings.append(reading)
    return readings, evaluations, checks, digit_string


# ---------------------------------------------------------------------------
# Controls
# ---------------------------------------------------------------------------


def run_controls() -> dict:
    controls: dict = {}

    # Oracle self-check (074 verified oracle; k=1 addresses both
    # serializations, 2G/3G pubkey x, primary-vs-stdlib agreement).
    self_check = ORACLE.self_check()
    controls["oracle_self_check"] = {
        "all_pass": bool(self_check["all_pass"]),
        "address_vectors_pass": sum(
            1 for r in self_check["address_vectors"] if r["pass"]
        ),
        "address_vectors_total": len(self_check["address_vectors"]),
        "pubkey_x_vectors_pass": sum(
            1 for r in self_check["pubkey_x_vectors"] if r["pass"]
        ),
        "pubkey_x_vectors_total": len(self_check["pubkey_x_vectors"]),
        "cross_checks_agree": sum(
            1 for r in self_check["cross_checks"] if r["agree"]
        ),
        "cross_checks_total": len(self_check["cross_checks"]),
        "pass": bool(self_check["all_pass"]),
    }

    # sha256 of a known 32-byte test material must derive without error.
    digest = hashlib.sha256(KNOWN_TEST_MATERIAL).digest()
    derived_ok = False
    derived_hashes = None
    if ORACLE.is_valid_scalar(digest):
        addresses = ORACLE.addresses_from_material(digest)
        derived_ok = bool(
            set(addresses) == {"compressed", "uncompressed"}
            and all(isinstance(a, str) and a for a in addresses.values())
        )
        derived_hashes = {
            serialization: sha256_hex(address.encode("ascii"))
            for serialization, address in addresses.items()
        }
    controls["known_test_material_derivation"] = {
        "test_material_length": len(KNOWN_TEST_MATERIAL),
        "test_material_sha256": sha256_hex(KNOWN_TEST_MATERIAL),
        "digest_valid_scalar": bool(ORACLE.is_valid_scalar(digest)),
        "derived_without_error": derived_ok,
        "addresses_sha256": derived_hashes,
        "pass": bool(ORACLE.is_valid_scalar(digest) and derived_ok),
    }

    # The plaintext gate must pass on the planted English control
    # sentence (141 scored letters, gate vocabulary only).
    control_score = structured_score(CONTROL_SENTENCE)
    controls["planted_plaintext_gate"] = {
        "sentence_scored_length": control_score["scored_length"],
        "sentence_sha256": sha256_hex(CONTROL_SENTENCE.encode("ascii")),
        "structured_score": control_score,
        "pass": bool(control_score["passes_scoring_half_only"]),
    }

    controls["all_pass"] = bool(
        controls["oracle_self_check"]["pass"]
        and controls["known_test_material_derivation"]["pass"]
        and controls["planted_plaintext_gate"]["pass"]
    )
    return controls


# ---------------------------------------------------------------------------
# Main scan
# ---------------------------------------------------------------------------


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    payload = report_doc["payload"]
    selector = report_doc["selector"]

    subsequences, census = extract(payload, selector)

    controls = run_controls()

    streams: list[dict] = []
    hits: list[dict] = []
    gate_passes = 0
    material_evaluations = 0
    valid_materials = 0
    address_checks_executed = 0

    for obj in OBJECT_NAMES:
        for restriction in RESTRICTION_NAMES:
            subsequence = subsequences[obj][restriction]
            for direction in DIRECTIONS:
                stream = (
                    subsequence if direction == "forward" else subsequence[::-1]
                )
                score = structured_score(stream)
                if score["passes_scoring_half_only"]:
                    gate_passes += 1
                readings, evaluations, checks, digit_string = oracle_readings(
                    stream, obj, restriction, direction, hits
                )
                material_evaluations += evaluations
                valid_materials += sum(
                    1 for r in readings if r["valid_scalar"]
                )
                address_checks_executed += checks
                streams.append(
                    {
                        "object": obj,
                        "restriction": restriction,
                        "direction": direction,
                        "length": len(stream),
                        "stream_sha256": sha256_hex(stream.encode("ascii")),
                        "a1z26_digit_string_length": len(digit_string),
                        "a1z26_digit_string_sha256": sha256_hex(
                            digit_string.encode("ascii")
                        ),
                        "gate": {
                            "structured_score": score,
                            "gate_pass_scoring_half": bool(
                                score["passes_scoring_half_only"]
                            ),
                        },
                        "oracle_readings": readings,
                        "material_evaluations": evaluations,
                        "address_checks": checks,
                    }
                )

    if len(streams) != DECLARED_COUNTS["streams"]:
        fail(f"streams {len(streams)} != declared {DECLARED_COUNTS['streams']}")
    if material_evaluations != DECLARED_COUNTS["oracle_material_evaluations"]:
        fail(
            f"material evaluations {material_evaluations} != declared "
            f"{DECLARED_COUNTS['oracle_material_evaluations']}"
        )

    executed_counts = {
        "subsequences": sum(len(subsequences[obj]) for obj in OBJECT_NAMES),
        "streams": len(streams),
        "gate_evaluations": len(streams),
        "gate_passes_scoring_half": gate_passes,
        "oracle_material_evaluations": material_evaluations,
        "valid_scalar_materials": valid_materials,
        "address_checks": address_checks_executed,
        "hits": len(hits),
    }

    summary = (
        f"E02 direct-readings: streams={len(streams)}/"
        f"{DECLARED_COUNTS['streams']} gate_passes={gate_passes} "
        f"materials={material_evaluations}/"
        f"{DECLARED_COUNTS['oracle_material_evaluations']} "
        f"valid={valid_materials} address_checks={address_checks_executed} "
        f"hits={len(hits)} controls_pass={controls['all_pass']} "
        f"-> {OUT.relative_to(ROOT)}"
    )

    report = {
        "agent": "E02",
        "experiment": "077-restricted-decoder-2026-11-30",
        "script": "experiments/077-restricted-decoder-2026-11-30/scripts/"
                  "e02_direct_readings.py",
        "summary": summary,
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": executed_counts,
        "controls": controls,
        "hits": hits,
        "targets": list(TARGETS),
        "extraction": {
            "source": "experiments/072-prime-bit-selector-2026-10-14/"
                      "order_report.json (payload + selector)",
            "construction": (
                "re-derived independently in-script; original indices "
                "never reset (column = original index mod 16, class = "
                "aligned selector symbol); after_Z = positions after "
                "the sole Z (original index > Z index); restrictions "
                "in original-index order: cols_only (index mod 16 in "
                "{4,9}), classes_only (selector in {B,D}), "
                "cols_and_classes (both), col4_only, col9_only, "
                "classB_only, classD_only"
            ),
            "census": census,
            "expected_lengths_asserted": EXPECTED_LENGTHS,
        },
        "streams": streams,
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
            "experiments/076-order-signal-2026-11-29/scripts/"
            "d08_cosmic_combinations.py (itself copied verbatim from "
            "075 c05_digitstream_positional.py, itself from 073 "
            "a09_controls.py; A09.md section (d))"
        ),
        "materials_per_stream": (
            "stream_ascii_32 only when the stream is exactly 32 bytes "
            "(2 of 28 streams: full256/cols_only forward and reversed); "
            "sha256_stream_ascii and sha256_a1z26_digit_string for "
            "every stream; 28 x 2 + 2 = 58 evaluations declared"
        ),
        "limitations": (
            "The copied gate is the A09 structured-plaintext scoring "
            "half only (coverage >= 0.65 over >= 128 scored A-Z chars, "
            "no char > 25%); most restricted streams are shorter than "
            "128 letters and therefore cannot pass it by construction "
            "-- their scores are recorded, not asserted. A reading "
            "counts only with an exact prize match or a "
            "control-verified sustained structured plaintext per the "
            "077 PROTOCOL acceptance gates."
        ),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    # Exit 1 if any positive control fails (inconclusive run).
    return 0 if controls["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
