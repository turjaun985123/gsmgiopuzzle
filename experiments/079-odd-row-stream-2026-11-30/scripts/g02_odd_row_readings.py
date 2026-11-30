"""G02 (Batch 007 / Experiment 079): readings of the ODD-row stream.

The odd-row stream of full256 is 128 letters -- gate-grade length (a
verbatim A09 gate pass is an acceptance candidate, per the 079
PROTOCOL). Nobody had yet read the odd rows as a stream; this script
applies the E02 (077) battery to it, and, as a secondary object, to
the odd-row stream of after_Z.

Extraction is re-derived independently in this script, directly from
experiments/072-prime-bit-selector-2026-10-14/order_report.json
("payload": 256 letters; "selector": 256 aligned B/C/D/E symbols),
with the parity-split construction of 077 E01:

  row = original index // 16; odd rows = rows 1, 3, ..., 15.

  full256 (primary object):
    positions i in 0..255 with (i // 16) odd, in original-index
    order -> 8 rows x 16 = 128 letters (asserted in-run).

  after_Z (secondary object):
    the 211 positions after the sole Z (original indices are used
    for the cut only); rows are then counted WITHIN the after_Z
    object: row = position-within-after_Z // 16, odd rows =
    1, 3, 5, 7, 9, 11, 13 -> 6 full rows x 16 + the partial row 13
    (3 letters) = 99 letters (asserted in-run).

Streams: each object's odd-row subsequence forward and reversed =
2 objects x 2 directions = 4 streams (2 primary + 2 secondary).

Per stream (the E02 battery verbatim; no new reading forms):
  (1) plaintext gate on the stream as text -- the structured-
      plaintext scorer copied VERBATIM from
      experiments/077-restricted-decoder-2026-11-30/scripts/
      e02_direct_readings.py (which copied it verbatim from 076
      d08, itself from 075 c05 / 073 a09_controls.py; coverage
      >= 0.65 over >= 128 scored A-Z chars, no char > 25%; scoring
      half only, as in the source).
      Gate discipline (077 section 3 rule): a gate verdict is
      ASSERTED only for streams with >= 128 scored chars (the two
      full256 streams, exactly 128). The after_Z streams (99
      letters) are below that length: their scores are RECORDED
      only, never asserted, and they cannot pass the scoring half
      by construction and are not counted in gate_passes.
  (2) A1Z26 forms: the A1Z26 digit string of the stream (A=1..Z=26,
      concatenated decimal) is recorded by length + sha256 and
      enters the oracle materials below in hashed form (as in E02).
  (3) oracle checks on exactly these materials (E02 material
      discipline -- raw 32-byte windows are NOT permitted; a raw
      form is used only when it is exactly 32 bytes by
      construction):
        stream_ascii_32            the stream's ASCII bytes, ONLY if
                                   the stream is exactly 32 bytes long
        sha256_stream_ascii        sha256(stream ASCII)
        sha256_a1z26_digit_string  sha256 of the A1Z26 digit string
                                   of the stream (ASCII)
      No stream here is 32 bytes long (lengths 128 and 99), so the
      declared number of oracle material evaluations is
      4 streams x 2 hashed materials + 0 raw32 = 8. Each material
      that is a valid secp256k1 scalar per the verified oracle
      yields both serializations x both prize targets = 4 target
      comparisons (declared maximum 8 x 4 = 32; the executed count
      is recorded separately). Derived addresses are recorded as
      sha256 hashes only; exact target hits go in hits[] with the
      address, its serialization, and the stream/material that
      produced it.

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
    letters, composed of gate-vocabulary words; the E02 pattern).

Deterministic (no timestamps, no randomness). Standard library only
(numpy is permitted but not needed). Candidate material: hashes and
counts only. No network. Run only in CI.

Writes results/g02_odd_row_readings_report.json and prints a one-line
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
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/079-...
OUT = EXP_DIR / "results" / "g02_odd_row_readings_report.json"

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
DIRECTIONS = ("forward", "reversed")

# Lengths derived from the construction in the module docstring;
# asserted against the in-script extraction (a mismatch exits 1
# because it would invalidate the extraction).
EXPECTED_LENGTHS = {
    "full256": 128,  # odd rows 1,3,...,15 of 16 rows x 16 = 8 x 16
    "after_Z": 99,   # rows within after_Z: odd rows 1,3,5,7,9,11 (16
                     # each) + partial row 13 (211 - 13*16 = 3) = 99
}
EXPECTED_AFTER_Z_SIZE = 211

# Declared in advance. executed_counts in the report carries exactly
# the same keys with the measured values (for
# max_address_target_comparisons, the executed value is the number
# of address-target comparisons actually performed, <= the declared
# maximum, because only valid-scalar materials are derived).
DECLARED_COUNTS = {
    "objects": 2,
    "subsequences": 2,
    "directions_per_subsequence": 2,
    "streams": 4,
    "primary_streams": 2,
    "secondary_streams": 2,
    "gate_evaluations": 4,
    "gate_asserted_evaluations": 2,
    "hashed_materials_per_stream": 2,
    "raw32_material_streams": 0,
    "oracle_material_evaluations": 8,
    "serializations_per_valid_material": 2,
    "targets": 2,
    "max_address_target_comparisons": 32,
}

# Known 32-byte test material for the derivation positive control
# (public test string, not a puzzle candidate).
KNOWN_TEST_MATERIAL = b"G02-KNOWN-TEST-MATERIAL-00000001"
assert len(KNOWN_TEST_MATERIAL) == 32

# Planted English control sentence for the plaintext gate (141 scored
# letters; every word is in the gate's COMMON_WORDS vocabulary).
CONTROL_SENTENCE = (
    "THE FIRST MAN WILL TAKE THE LETTER AND WRITE THE ANSWER AND THE "
    "QUESTION ABOUT THE WATER AND THE EARTH UNDER THE LIGHT AND THE "
    "MOUNTAIN AND THE RIVER AND THE SEA AND THE STORY"
)


def fail(msg: str) -> None:
    raise SystemExit(f"G02 FAIL: {msg}")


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
# experiments/077-restricted-decoder-2026-11-30/scripts/
# e02_direct_readings.py (which copied it verbatim from
# experiments/076-order-signal-2026-11-29/scripts/
# d08_cosmic_combinations.py, itself from 075 c05, itself from 073
# a09_controls.py; COMMON_WORDS / STRUCTURED_* / structured_score;
# A09.md section (d)).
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
# full256: row = original index // 16, odd rows only.
# after_Z: positions after the sole Z; rows counted within the
# after_Z object (row = position-within-after_Z // 16), odd rows only.
# ---------------------------------------------------------------------------


def extract(payload: str) -> tuple[dict, dict]:
    """Return (subsequences, census). subsequences[object] is the
    odd-row letter string in stream order."""
    if len(payload) != 256:
        fail(f"payload length {len(payload)} != 256")
    if payload.count("Z") != 1:
        fail(f"payload Z count {payload.count('Z')} != 1 (sole Z required)")
    z_index = payload.index("Z")

    full_positions = [i for i in range(256) if (i // 16) % 2 == 1]
    after_z_indices = [i for i in range(256) if i > z_index]
    if len(after_z_indices) != EXPECTED_AFTER_Z_SIZE:
        fail(
            f"after_Z size {len(after_z_indices)} != "
            f"{EXPECTED_AFTER_Z_SIZE}"
        )
    after_positions = [
        idx
        for j, idx in enumerate(after_z_indices)
        if (j // 16) % 2 == 1
    ]

    object_positions = {
        "full256": full_positions,
        "after_Z": after_positions,
    }
    subsequences: dict = {}
    census: dict = {}
    for obj in OBJECT_NAMES:
        positions = object_positions[obj]
        text = "".join(payload[i] for i in positions)
        if len(text) != EXPECTED_LENGTHS[obj]:
            fail(
                f"extraction length mismatch {obj}/odd_rows: "
                f"{len(text)} != expected {EXPECTED_LENGTHS[obj]}"
            )
        subsequences[obj] = text
        census[obj] = {
            "length": len(text),
            "positions_count": len(positions),
            "first_position": positions[0] if positions else None,
            "last_position": positions[-1] if positions else None,
            "sha256": sha256_hex(text.encode("ascii")),
        }
    census["z_index"] = z_index
    census["object_sizes"] = {
        "full256": 256,
        "after_Z": len(after_z_indices),
    }
    return subsequences, census


def a1z26_digit_string(text: str) -> str:
    """A=1..Z=26 concatenated decimal digit string (ASCII)."""
    return "".join(str(ord(c) - ord("A") + 1) for c in text)


# ---------------------------------------------------------------------------
# Oracle readings -- oracle_verified ONLY. Per stream: the raw ASCII
# bytes if exactly 32 bytes (none here, by construction), sha256 of
# the stream ASCII, and sha256 of the A1Z26 digit string. Non-hit
# derived addresses are recorded as sha256 hashes only.
# ---------------------------------------------------------------------------


def oracle_readings(stream: str, obj: str, direction: str,
                    hits: list) -> tuple:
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
                            "restriction": "odd_rows",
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

    subsequences, census = extract(payload)

    controls = run_controls()

    streams: list[dict] = []
    hits: list[dict] = []
    gate_passes = 0
    gate_asserted = 0
    material_evaluations = 0
    valid_materials = 0
    address_checks_executed = 0
    raw32_streams = 0

    for obj in OBJECT_NAMES:
        subsequence = subsequences[obj]
        for direction in DIRECTIONS:
            stream = (
                subsequence if direction == "forward" else subsequence[::-1]
            )
            score = structured_score(stream)
            # Gate discipline: a verdict is asserted only at >= 128
            # scored chars (077 section 3 rule). The after_Z streams
            # (99 letters) are recorded only and never counted.
            asserted = score["scored_length"] >= STRUCTURED_MIN_LENGTH
            if asserted:
                gate_asserted += 1
            counted_pass = bool(asserted and score["passes_scoring_half_only"])
            if counted_pass:
                gate_passes += 1
            if len(stream.encode("ascii")) == 32:
                raw32_streams += 1
            readings, evaluations, checks, digit_string = oracle_readings(
                stream, obj, direction, hits
            )
            material_evaluations += evaluations
            valid_materials += sum(
                1 for r in readings if r["valid_scalar"]
            )
            address_checks_executed += checks
            streams.append(
                {
                    "object": obj,
                    "restriction": "odd_rows",
                    "primary": obj == "full256",
                    "direction": direction,
                    "length": len(stream),
                    "stream_sha256": sha256_hex(stream.encode("ascii")),
                    "a1z26_digit_string_length": len(digit_string),
                    "a1z26_digit_string_sha256": sha256_hex(
                        digit_string.encode("ascii")
                    ),
                    "gate": {
                        "structured_score": score,
                        "gate_verdict_asserted": asserted,
                        "gate_pass_scoring_half": counted_pass,
                        "gate_pass_recorded_only": bool(
                            not asserted
                            and score["passes_scoring_half_only"]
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
    if gate_asserted != DECLARED_COUNTS["gate_asserted_evaluations"]:
        fail(
            f"gate-asserted evaluations {gate_asserted} != declared "
            f"{DECLARED_COUNTS['gate_asserted_evaluations']}"
        )
    if raw32_streams != DECLARED_COUNTS["raw32_material_streams"]:
        fail(
            f"raw32 streams {raw32_streams} != declared "
            f"{DECLARED_COUNTS['raw32_material_streams']}"
        )

    executed_counts = {
        "objects": len(OBJECT_NAMES),
        "subsequences": sum(1 for _ in subsequences),
        "directions_per_subsequence": len(DIRECTIONS),
        "streams": len(streams),
        "primary_streams": sum(1 for s in streams if s["primary"]),
        "secondary_streams": sum(1 for s in streams if not s["primary"]),
        "gate_evaluations": len(streams),
        "gate_asserted_evaluations": gate_asserted,
        "hashed_materials_per_stream": DECLARED_COUNTS[
            "hashed_materials_per_stream"
        ],
        "raw32_material_streams": raw32_streams,
        "oracle_material_evaluations": material_evaluations,
        "serializations_per_valid_material": len(
            ("compressed", "uncompressed")
        ),
        "targets": len(TARGETS),
        "max_address_target_comparisons": address_checks_executed,
    }

    summary = (
        f"G02 odd-row readings: streams={len(streams)}/"
        f"{DECLARED_COUNTS['streams']} gate_passes={gate_passes} "
        f"materials={material_evaluations}/"
        f"{DECLARED_COUNTS['oracle_material_evaluations']} "
        f"valid={valid_materials} address_checks={address_checks_executed} "
        f"hits={len(hits)} controls_pass={controls['all_pass']} "
        f"-> {OUT.relative_to(ROOT)}"
    )

    report = {
        "agent": "G02",
        "experiment": "079-odd-row-stream-2026-11-30",
        "script": "experiments/079-odd-row-stream-2026-11-30/scripts/"
                  "g02_odd_row_readings.py",
        "summary": summary,
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": executed_counts,
        "controls": controls,
        "hits": hits,
        "gate_passes": gate_passes,
        "valid_scalar_materials": valid_materials,
        "address_checks": address_checks_executed,
        "targets": list(TARGETS),
        "extraction": {
            "source": "experiments/072-prime-bit-selector-2026-10-14/"
                      "order_report.json (payload)",
            "construction": (
                "re-derived independently in-script; full256: row = "
                "original index // 16, odd rows 1,3,...,15 in "
                "original-index order (128 letters); after_Z: the 211 "
                "positions after the sole Z, rows counted within the "
                "after_Z object (row = position-within-after_Z // 16), "
                "odd rows 1,3,5,7,9,11,13 in stream order (99 letters)"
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
            "experiments/077-restricted-decoder-2026-11-30/scripts/"
            "e02_direct_readings.py (itself copied verbatim from 076 "
            "d08_cosmic_combinations.py, from 075 "
            "c05_digitstream_positional.py, from 073 a09_controls.py; "
            "A09.md section (d))"
        ),
        "materials_per_stream": (
            "stream_ascii_32 only when the stream is exactly 32 bytes "
            "(0 of 4 streams: lengths are 128 and 99); "
            "sha256_stream_ascii and sha256_a1z26_digit_string for "
            "every stream; 4 x 2 + 0 = 8 evaluations declared; raw "
            "32-byte windows are not used"
        ),
        "limitations": (
            "The copied gate is the A09 structured-plaintext scoring "
            "half only (coverage >= 0.65 over >= 128 scored A-Z chars, "
            "no char > 25%). Gate verdicts are asserted only for the "
            "full256 odd-row streams (128 scored chars, gate-grade); "
            "the after_Z odd-row streams (99 letters) are below the "
            "128-char minimum, cannot pass by construction, and their "
            "scores are recorded only (077 section 3 rule). A reading "
            "counts only with an exact prize match or a "
            "control-verified sustained structured plaintext per the "
            "079 PROTOCOL acceptance gates."
        ),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    # Exit 1 if any positive control fails (inconclusive run).
    return 0 if controls["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
