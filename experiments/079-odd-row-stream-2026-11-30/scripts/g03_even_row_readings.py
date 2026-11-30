"""G03 (Batch 007 / Experiment 079): readings of the EVEN-row stream.

The even-row stream of full256 is 128 letters -- gate-grade length.
The even half is a CANDIDATE in its own right, not merely a control:
all census-level signal in batches 001-006 sits in odd rows, but
nobody has read the even stream. This script applies to the even-row
stream the identical battery G02 applies to the odd-row stream
(parity with G02 is the point -- the two halves must be comparable).

Extraction construction (from experiments/077-restricted-decoder-
2026-11-30/scripts/e01_extraction_census.py): payload (256 letters)
read from experiments/072-prime-bit-selector-2026-10-14/
order_report.json; row = original index // 16; even rows are rows
0, 2, ..., 14.

Objects / subsequences (2):
  full256_even_rows   PRIMARY. Original indices i in 0..255 with
                      (i // 16) even, in original-index order.
                      8 rows x 16 = 128 letters (asserted in-run).
  after_Z_even_rows   SECONDARY. The after_Z object is the 211
                      positions after the sole Z (original indices
                      NOT reset for its definition); rows are then
                      counted WITHIN the after_Z object: within-object
                      position p (0..210), row = p // 16, even rows
                      0, 2, ..., 12. 7 full rows x 16 = 112 letters
                      (asserted in-run). Because 112 < 128 scored
                      chars, this stream is NOT gate-grade: its gate
                      scores are recorded only, no gate verdict is
                      issued for it.

Streams: each subsequence forward and reversed = 2 x 2 = 4 streams.

Per stream:
  (1) plaintext gate on the stream as text -- the structured-plaintext
      scorer copied VERBATIM from
      experiments/077-restricted-decoder-2026-11-30/scripts/
      e02_direct_readings.py (which copied it verbatim from 076 d08,
      itself from 075 c05, itself from 073 a09_controls.py; coverage
      >= 0.65 over >= 128 scored A-Z chars, no char > 25%; scoring
      half only, as in the source). A gate VERDICT is issued only for
      streams with >= 128 scored chars (the 2 full256 streams); for
      the 2 after_Z streams the score is recorded with
      gate_verdict_applicable = False.
  (2) oracle checks on exactly these materials (E02 material
      discipline -- sha256 materials + exactly-32-byte constructed
      forms only):
        stream_ascii_32            the stream's ASCII bytes, ONLY if
                                   the stream is exactly 32 bytes long
        sha256_stream_ascii        sha256(stream ASCII)
        sha256_a1z26_digit_string  sha256 of the A1Z26 digit string of
                                   the stream (A=1..Z=26, concatenated
                                   decimal, ASCII)
      No stream here is 32 bytes long (lengths 128 and 112), so the
      declared number of oracle material evaluations is 4 x 2 + 0 = 8.
      Each material that is a valid secp256k1 scalar per the verified
      oracle yields both serializations x both prize targets = 4
      target comparisons (declared maximum 8 x 4 = 32; the executed
      count is recorded separately). Derived addresses are recorded
      as sha256 hashes only; exact target hits go in hits[] with the
      address, its serialization, and the stream/material that
      produced it.

Prize targets:
  1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe
  17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa

Address derivation ONLY via experiments/074-oracle-recheck-2026-11-29/
scripts/oracle_verified.py, imported by file path (importlib):
addresses_from_material, is_valid_scalar, self_check. This script
contains NO local EC math and NO fallback derivation; if the oracle
cannot be imported it fails loudly. No fitted offsets; no reading
forms beyond the E02 battery.

Positive controls (any failure exits 1):
  * oracle self_check() must pass (all_pass);
  * sha256 of a known 32-byte test material (embedded below, exactly
    32 bytes) must be a valid scalar and derive both serializations
    without error;
  * the plaintext gate must pass on a planted English sentence of
    comparable length embedded below as a control string (141 scored
    letters, composed of gate-vocabulary words; E02 pattern).

Deterministic (no timestamps, no randomness). Standard library only
(numpy is permitted but not needed). Candidate material: hashes and
counts only. No network. Run only in CI.

Writes results/g03_even_row_readings_report.json and prints a
one-line summary.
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
OUT = EXP_DIR / "results" / "g03_even_row_readings_report.json"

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

# Lengths from the construction in the module docstring; asserted
# against the in-script extraction (a mismatch exits 1).
EXPECTED_LENGTHS = {
    "full256": 128,
    "after_Z": 112,
}

# Declared in advance. executed_counts in the report uses EXACTLY
# these keys (matching keys), with the values actually executed.
DECLARED_COUNTS = {
    "objects": 2,
    "subsequences": 2,
    "directions_per_subsequence": 2,
    "streams": 4,
    "gate_score_evaluations": 4,
    "gate_verdict_evaluations": 2,
    "hashed_materials_per_stream": 2,
    "raw32_material_streams": 0,
    "oracle_material_evaluations": 8,
    "serializations_per_valid_material": 2,
    "targets": 2,
    "max_address_target_comparisons": 32,
}

# Known 32-byte test material for the derivation positive control
# (public test string, not a puzzle candidate).
KNOWN_TEST_MATERIAL = b"G03-KNOWN-TEST-MATERIAL-00000001"
assert len(KNOWN_TEST_MATERIAL) == 32

# Planted English control sentence for the plaintext gate (141 scored
# letters; every word is in the gate's COMMON_WORDS vocabulary).
CONTROL_SENTENCE = (
    "THE FIRST MAN WILL TAKE THE LETTER AND WRITE THE ANSWER AND THE "
    "QUESTION ABOUT THE WATER AND THE EARTH UNDER THE LIGHT AND THE "
    "MOUNTAIN AND THE RIVER AND THE SEA AND THE STORY"
)


def fail(msg: str) -> None:
    raise SystemExit(f"G03 FAIL: {msg}")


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
# d08_cosmic_combinations.py, itself verbatim from 075
# c05_digitstream_positional.py, itself from 073 a09_controls.py;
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
# full256: row = original index // 16, even rows 0,2,...,14.
# after_Z: the 211 positions after the sole Z; rows counted WITHIN
# the after_Z object (within-object position // 16), even rows
# 0,2,...,12.
# ---------------------------------------------------------------------------


def extract(payload: str) -> tuple[dict, dict]:
    """Return (subsequences, census). subsequences[object] is the
    even-row letter string in order."""
    if len(payload) != 256:
        fail(f"payload length {len(payload)} != 256")
    if payload.count("Z") != 1:
        fail(f"payload Z count {payload.count('Z')} != 1 (sole Z required)")
    z_index = payload.index("Z")

    full_positions = [i for i in range(256) if (i // 16) % 2 == 0]
    after_z_original = [i for i in range(256) if i > z_index]
    if len(after_z_original) != 211:
        fail(f"after_Z size {len(after_z_original)} != 211")
    after_positions = [
        after_z_original[p]
        for p in range(len(after_z_original))
        if (p // 16) % 2 == 0
    ]

    positions_by_object = {
        "full256": full_positions,
        "after_Z": after_positions,
    }
    subsequences: dict = {}
    census: dict = {}
    for obj in OBJECT_NAMES:
        positions = positions_by_object[obj]
        text = "".join(payload[i] for i in positions)
        if len(text) != EXPECTED_LENGTHS[obj]:
            fail(
                f"extraction length mismatch {obj}: "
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
    census["object_sizes"] = {"full256": 256, "after_Z": 211}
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
                            "restriction": "even_rows",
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
    gate_verdict_evaluations = 0
    material_evaluations = 0
    valid_materials = 0
    address_checks_executed = 0
    raw32_material_streams = 0

    for obj in OBJECT_NAMES:
        subsequence = subsequences[obj]
        for direction in DIRECTIONS:
            stream = (
                subsequence if direction == "forward" else subsequence[::-1]
            )
            score = structured_score(stream)
            # Gate discipline: a verdict is issued only at gate-grade
            # length (>= 128 scored chars). Shorter streams (the
            # after_Z even-row stream, 112 letters) are scored and
            # recorded only.
            verdict_applicable = bool(
                score["scored_length"] >= STRUCTURED_MIN_LENGTH
            )
            gate_pass = bool(
                verdict_applicable and score["passes_scoring_half_only"]
            )
            if verdict_applicable:
                gate_verdict_evaluations += 1
                if gate_pass:
                    gate_passes += 1
            if len(stream.encode("ascii")) == 32:
                raw32_material_streams += 1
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
                    "restriction": "even_rows",
                    "direction": direction,
                    "length": len(stream),
                    "stream_sha256": sha256_hex(stream.encode("ascii")),
                    "a1z26_digit_string_length": len(digit_string),
                    "a1z26_digit_string_sha256": sha256_hex(
                        digit_string.encode("ascii")
                    ),
                    "gate": {
                        "structured_score": score,
                        "gate_verdict_applicable": verdict_applicable,
                        "gate_pass_scoring_half": gate_pass,
                        "note": (
                            "verdict issued (gate-grade length)"
                            if verdict_applicable
                            else "recorded scores only: scored length "
                                 "< 128, no gate verdict"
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
    if gate_verdict_evaluations != DECLARED_COUNTS["gate_verdict_evaluations"]:
        fail(
            f"gate verdict evaluations {gate_verdict_evaluations} != "
            f"declared {DECLARED_COUNTS['gate_verdict_evaluations']}"
        )
    if raw32_material_streams != DECLARED_COUNTS["raw32_material_streams"]:
        fail(
            f"raw32 streams {raw32_material_streams} != declared "
            f"{DECLARED_COUNTS['raw32_material_streams']}"
        )

    # Same keys as DECLARED_COUNTS, values actually executed.
    executed_counts = {
        "objects": len(OBJECT_NAMES),
        "subsequences": len(subsequences),
        "directions_per_subsequence": len(DIRECTIONS),
        "streams": len(streams),
        "gate_score_evaluations": len(streams),
        "gate_verdict_evaluations": gate_verdict_evaluations,
        "hashed_materials_per_stream": DECLARED_COUNTS[
            "hashed_materials_per_stream"
        ],
        "raw32_material_streams": raw32_material_streams,
        "oracle_material_evaluations": material_evaluations,
        "serializations_per_valid_material": DECLARED_COUNTS[
            "serializations_per_valid_material"
        ],
        "targets": len(TARGETS),
        "max_address_target_comparisons": address_checks_executed,
    }

    summary = (
        f"G03 even-row readings: streams={len(streams)}/"
        f"{DECLARED_COUNTS['streams']} gate_passes={gate_passes} "
        f"materials={material_evaluations}/"
        f"{DECLARED_COUNTS['oracle_material_evaluations']} "
        f"valid={valid_materials} address_checks={address_checks_executed} "
        f"hits={len(hits)} controls_pass={controls['all_pass']} "
        f"-> {OUT.relative_to(ROOT)}"
    )

    report = {
        "agent": "G03",
        "experiment": "079-odd-row-stream-2026-11-30",
        "script": "experiments/079-odd-row-stream-2026-11-30/scripts/"
                  "g03_even_row_readings.py",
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
                "re-derived independently in-script; parity split per "
                "077 E01: row = original index // 16, even rows = "
                "0,2,...,14 for full256 (8 rows x 16 = 128 letters); "
                "after_Z = the 211 positions after the sole Z, with "
                "rows counted WITHIN the after_Z object "
                "(within-object position // 16), even rows 0,2,...,12 "
                "(7 rows x 16 = 112 letters)"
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
            "(0 of 4 streams: lengths are 128 and 112); "
            "sha256_stream_ascii and sha256_a1z26_digit_string for "
            "every stream; 4 x 2 + 0 = 8 evaluations declared"
        ),
        "gate_discipline": (
            "Gate verdicts are issued only for streams with >= 128 "
            "scored chars (the 2 full256 even-row streams). The "
            "after_Z even-row stream (112 letters) is below gate-grade "
            "length: its scores are recorded only, with "
            "gate_verdict_applicable = False, and it contributes no "
            "gate pass."
        ),
        "limitations": (
            "The copied gate is the A09 structured-plaintext scoring "
            "half only (coverage >= 0.65 over >= 128 scored A-Z chars, "
            "no char > 25%). Identical battery to G02's odd-row "
            "readings by design (parity of the two halves); no fitted "
            "offsets and no reading forms beyond the E02 battery. A "
            "reading counts only with an exact prize match or a "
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
