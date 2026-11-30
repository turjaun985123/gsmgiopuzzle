"""F05 (Batch 006 / Experiment 078): readings on the UNION set.

The union set is exactly as F04 defines it (078 PROTOCOL, F04/F05
rows), per object (full256 and after_Z):

  UNION = columns {4, 9}
          union selector classes {B, D}
          union {class-B/D positions with original index == 25 mod 32}
          union {class-B/D positions with original index == 22 mod 32}
          union {class-B/D positions with original index == 54 mod 64}

taken in original-position order (original indices are never reset;
after_Z = positions after the sole Z, as in 072/076/077). Component
predicates, per original index i with aligned selector symbol s:

  cols        i mod 16 in {4, 9}
  classes     s in {B, D}
  res25_bd    s in {B, D} and i mod 32 == 25
  res22       s in {B, D} and i mod 32 == 22
  res54       s in {B, D} and i mod 64 == 54

(All three residue terms are subsets of classes and res54 is a subset
of res22 by construction; they are recorded as separate census
components so CI
can cross-check this extraction against F04's size + sha256 per
object, component by component.)

Extraction is built in this script from
experiments/072-prime-bit-selector-2026-10-14/order_report.json
("payload": 256 letters; "selector": 256 aligned B/C/D/E symbols),
following the E01 pattern of 077. No set beyond the union is read.

Readings (E02/E03 patterns of 077):

  (a) Direct -- 2 union subsequences x {forward, reversed} = 4
      streams. Per stream: the structured-plaintext gate copied
      VERBATIM from 077 e02_direct_readings.py (itself verbatim from
      076 d08, from 075 c05, from 073 a09_controls.py), and oracle
      checks via oracle_verified on exactly:
        sha256(stream ASCII)
        sha256(A1Z26 digit stream of the stream)
        the raw ASCII bytes, ONLY iff the stream is exactly 32 bytes
      (union lengths exceed 32 bytes by construction -- each union is
      a superset of the 077 classes-only set, 115 / 95 letters, plus
      the disjoint cols-minus-classes part -- so no raw-32 material
      is expected; the conditional form is kept exactly as in E02).

  (b) Bifid -- LEAD square only (first-occurrence key of LEAD91 =
      "DBIFHCEGA", 25-letter alphabet, J omitted; machinery copied
      from 077 e03_bifid_readings.py, itself from 073 a05_bifid2.py),
      periods {7, 9, 91, full} where "full" is the subsequence
      length, directions {decode, encode}: 2 x 4 x 2 = 16 outputs.
      The plaintext gate is applied to every output, and every output
      gets an oracle check: sha256(output ASCII), plus the output's
      raw ASCII iff exactly 32 bytes (not expected, as above).

Gate-length caveat (077 REPORT section 3 precedent): the verbatim
A09 gate's scoring half presupposes >= 128 scored chars. The gate is
ASSERTED (a gate verdict recorded) only for streams/outputs of
>= 128 chars; for shorter streams/outputs the verbatim score is
recorded WITHOUT asserting a gate verdict. The full256 union is a
superset of the 135-letter cols-union-classes set, so its direct
streams and Bifid outputs are >= 128 chars; the after_Z union is at
most 110 + 7 = 117 chars, so its scores are recorded only.

F01 retirement rule (078 PROTOCOL acceptance gates): F01's verdicts
are produced by CI in the same run, so these readings run on the
full pre-registered union regardless. If F01 retires a unit, readings
attributable to that unit are discounted at synthesis; this script
implements no mechanism to consume F01's report.

Declared counts (identical in agents/F05.md):
  objects                        = 2
  union_subsequences             = 2  (1 per object)
  direct_streams                 = 4  (2 x forward/reversed)
  bifid_outputs                  = 16 (2 x 4 periods x 2 directions)
  readings_total                 = 20
  gate_scores_recorded           = 20 (one per stream and per output)
  oracle_materials_direct        = 8  (4 streams x 2 hashed forms;
                                       +1 per exactly-32-byte stream,
                                       none expected)
  oracle_materials_bifid         = 16 (1 sha256 per output; +1 per
                                       exactly-32-byte output, none
                                       expected)
  oracle_materials_total         = 24
  max_address_target_comparisons = 24 materials x 2 serializations
                                   x 2 targets = 96
Each material the verified oracle judges a valid scalar contributes
2 serializations x 2 targets = 4 comparisons; executed counts are
recorded separately in the report.

Prize targets (both serializations, compressed + uncompressed):
  1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe
  17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa

Address derivation ONLY via experiments/074-oracle-recheck-2026-11-29/
scripts/oracle_verified.py, imported by file path (importlib); the
module alias ORACLE is used for every call. No local EC math, no
fallback derivation; if the oracle cannot be imported the run fails
loudly. No fitted offsets; no sets beyond the union.

Positive controls (any failure exits 1; recorded under
controls.all_pass):
  * oracle self_check() must pass;
  * known-material derivation check (E02 pattern): sha256 of an
    embedded known 32-byte test material must be a valid scalar and
    derive both serializations without error;
  * the plaintext gate must pass on a planted English sentence
    embedded below (141 scored letters, gate vocabulary only);
  * Bifid planted round-trip at period 7 (E03 pattern): with the
    LEAD square, decode(encode(PLANTED)) == PLANTED and
    encode(decode(PLANTED)) == PLANTED for PLANTED = "SOMETHING"
    repeated 16 times (144 letters).

Alphabet handling (A05/E03, followed exactly): letters outside the
25-letter Bifid alphabet are counted per subsequence; any non-zero
count aborts the run (exit 1) before any Bifid reading. (The 072
payload alphabet has no J, so every count is expected to be 0.)

Deterministic (no timestamps, no randomness). Standard library only.
Candidate material: hashes and counts only. No network. Run only
in CI.

Writes results/f05_union_readings_report.json and prints exactly
one summary line.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/078-...
OUT = EXP_DIR / "results" / "f05_union_readings_report.json"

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
BIFID_DIRECTIONS = ("decode", "encode")
BASE_PERIODS = (7, 9, 91)  # E03/A05: len(BTCSEED), len(SHAKMODEST), block91

ALPHABET25 = "ABCDEFGHIKLMNOPQRSTUVWXYZ"  # 25 letters, J omitted (A05)

COMPONENT_NAMES = ("cols", "classes", "res25_bd", "res22", "res54")

DECLARED_COUNTS = {
    "objects": 2,
    "union_subsequences": 2,
    "direct_streams": 4,
    "bifid_periods_per_subsequence": 4,
    "bifid_directions": 2,
    "bifid_outputs": 16,
    "readings_total": 20,
    "gate_scores_recorded": 20,
    "oracle_materials_direct": 8,
    "oracle_materials_bifid": 16,
    "oracle_materials_total": 24,
    "serializations_per_valid_material": 2,
    "targets": 2,
    "max_address_target_comparisons": 96,
}

# Known 32-byte test material for the derivation positive control
# (public test string, not a puzzle candidate; E02 pattern).
KNOWN_TEST_MATERIAL = b"F05-KNOWN-TEST-MATERIAL-00000001"
assert len(KNOWN_TEST_MATERIAL) == 32

# Planted English control sentence for the plaintext gate (141 scored
# letters; every word is in the gate's COMMON_WORDS vocabulary;
# copied from 077 e02_direct_readings.py).
CONTROL_SENTENCE = (
    "THE FIRST MAN WILL TAKE THE LETTER AND WRITE THE ANSWER AND THE "
    "QUESTION ABOUT THE WATER AND THE EARTH UNDER THE LIGHT AND THE "
    "MOUNTAIN AND THE RIVER AND THE SEA AND THE STORY"
)

# Planted gate-passing string for the Bifid round-trip control
# (E03 pattern): a COMMON_WORDS word repeated to >= 128 chars, all
# letters in ALPHABET25, most frequent letter fraction 1/9 <= 0.25.
PLANTED = "SOMETHING" * 16  # 144 letters


def fail(msg: str) -> None:
    raise SystemExit(f"F05 FAIL: {msg}")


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
# e02_direct_readings.py (itself copied verbatim from
# experiments/076-order-signal-2026-11-29/scripts/
# d08_cosmic_combinations.py, via 075 c05, from 073 a09_controls.py;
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


def gate_record(text: str) -> dict:
    """Verbatim score plus the 077 section-3 gate-length discipline:
    a gate verdict is asserted only for texts of >= 128 chars; for
    shorter texts the score is recorded with no verdict asserted."""
    score = structured_score(text)
    asserted = len(text) >= STRUCTURED_MIN_LENGTH
    return {
        "structured_score": score,
        "length": len(text),
        "gate_verdict_asserted": asserted,
        "gate_pass_scoring_half": (
            bool(score["passes_scoring_half_only"]) if asserted else None
        ),
        "note": (
            "gate verdict asserted (stream >= 128 chars)"
            if asserted
            else "score recorded only; no gate verdict asserted "
                 "(stream < 128 chars, 077 REPORT section 3 precedent)"
        ),
    }


# ---------------------------------------------------------------------------
# Bifid -- copied from experiments/077-restricted-decoder-2026-11-30/
# scripts/e03_bifid_readings.py (itself copied from
# experiments/073-positional-decoder-2026-11-29/scripts/a05_bifid2.py;
# period-blocked processing, the final partial block is its own block).
# ---------------------------------------------------------------------------


def first_occurrence_key(s: str) -> str:
    seen: list[str] = []
    for c in s.upper():
        if c not in seen:
            seen.append(c)
    return "".join(seen)


def build_square(key: str) -> str:
    """key + remaining ALPHABET25 letters not in key (069 square())."""
    key = first_occurrence_key(key)
    return key + "".join(c for c in ALPHABET25 if c not in key)


def bifid_decode(text: str, sq: str, period: int) -> str:
    """Period-blocked decode: per block, split the coordinate vector."""
    pos = {ch: divmod(i, 5) for i, ch in enumerate(sq)}
    out: list[str] = []
    for b in range(0, len(text), period):
        blk = text[b : b + period]
        coords = [v for c in blk for v in pos[c]]
        n = len(blk)
        rows, cols = coords[:n], coords[n:]
        out.append("".join(sq[5 * r + c] for r, c in zip(rows, cols)))
    return "".join(out)


def bifid_encode(text: str, sq: str, period: int) -> str:
    """Exact inverse of bifid_decode, same blocking (069 encode())."""
    pos = {ch: divmod(i, 5) for i, ch in enumerate(sq)}
    out: list[str] = []
    for b in range(0, len(text), period):
        blk = text[b : b + period]
        rows = [pos[c][0] for c in blk]
        cols = [pos[c][1] for c in blk]
        coords = rows + cols
        out.append(
            "".join(
                sq[5 * coords[i] + coords[i + 1]]
                for i in range(0, len(coords), 2)
            )
        )
    return "".join(out)


# ---------------------------------------------------------------------------
# Union extraction -- built in-script from order_report.json (E01
# pattern). Original indices are never reset: components are functions
# of the original index and the aligned selector symbol at that index.
# ---------------------------------------------------------------------------


def component_match(name: str, index: int, selector_symbol: str) -> bool:
    if name == "cols":
        return index % 16 in (4, 9)
    if name == "classes":
        return selector_symbol in ("B", "D")
    if name == "res25_bd":
        return selector_symbol in ("B", "D") and index % 32 == 25
    if name == "res22":
        return selector_symbol in ("B", "D") and index % 32 == 22
    if name == "res54":
        return selector_symbol in ("B", "D") and index % 64 == 54
    fail(f"unknown union component {name!r}")


def in_union(index: int, selector_symbol: str) -> bool:
    return any(
        component_match(name, index, selector_symbol)
        for name in COMPONENT_NAMES
    )


def extract(payload: str, selector: str) -> tuple[dict, dict]:
    """Return (subsequences, census). subsequences[object] is the
    union letter string in original-index order; census[object]
    records the union size + sha256 and every component's size, so
    CI can cross-check against F04."""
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
        positions = [
            i for i in object_positions[obj] if in_union(i, selector[i])
        ]
        text = "".join(payload[i] for i in positions)
        if not text:
            fail(f"empty union subsequence for {obj}")
        subsequences[obj] = text
        census[obj] = {
            "union_size": len(text),
            "union_sha256": sha256_hex(text.encode("ascii")),
            "union_positions": positions,
            "union_first_position": positions[0],
            "union_last_position": positions[-1],
            "outside_bifid_alphabet_count": sum(
                1 for c in text if c not in ALPHABET25
            ),
            "components": {
                name: sum(
                    1
                    for i in object_positions[obj]
                    if component_match(name, i, selector[i])
                )
                for name in COMPONENT_NAMES
            },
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
# Oracle readings -- oracle_verified ONLY (via the ORACLE alias).
# Non-hit derived addresses are recorded as sha256 hashes only; exact
# target hits go in hits[] with the address and its serialization.
# ---------------------------------------------------------------------------


def check_material(material: bytes, form: str, context: dict,
                   hits: list) -> tuple[dict, int]:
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
                        **context,
                        "material_form": form,
                        "material_sha256": sha256_hex(material),
                        "address": addresses[serialization],
                        "serialization": serialization,
                    }
                )
    return reading, reading["checks"]


def direct_oracle_readings(stream: str, context: dict,
                           hits: list) -> tuple[list, int, int]:
    """E02 pattern: sha256(stream), sha256(A1Z26 digit stream), and
    the raw ASCII iff the stream is exactly 32 bytes."""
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
    for form, material in materials:
        reading, n_checks = check_material(material, form, context, hits)
        readings.append(reading)
        checks += n_checks
    return readings, len(materials), checks


def bifid_oracle_readings(output: str, context: dict,
                          hits: list) -> tuple[list, int, int]:
    """E03 pattern: sha256(output ASCII) always, plus the output's
    raw ASCII iff exactly 32 bytes."""
    out_bytes = output.encode("ascii")
    materials = [("sha256_output", hashlib.sha256(out_bytes).digest())]
    if len(out_bytes) == 32:
        materials.append(("output_ascii_32", out_bytes))
    readings = []
    checks = 0
    for form, material in materials:
        reading, n_checks = check_material(material, form, context, hits)
        readings.append(reading)
        checks += n_checks
    return readings, len(materials), checks


# ---------------------------------------------------------------------------
# Controls
# ---------------------------------------------------------------------------


def run_controls(square: str) -> dict:
    controls: dict = {}

    # Oracle self-check (074 verified oracle).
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

    # Known-material derivation check (E02 pattern): sha256 of a
    # known 32-byte test material must be a valid scalar and derive
    # both serializations without error.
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

    # Planted gate-passing sentence must pass the gate (E02 pattern;
    # 141 scored letters, so the >= 128-char verdict is asserted).
    control_score = structured_score(CONTROL_SENTENCE)
    controls["planted_plaintext_gate"] = {
        "sentence_scored_length": control_score["scored_length"],
        "sentence_sha256": sha256_hex(CONTROL_SENTENCE.encode("ascii")),
        "structured_score": control_score,
        "pass": bool(control_score["passes_scoring_half_only"]),
    }

    # Bifid planted round-trip at period 7 (E03 pattern).
    planted_score = structured_score(PLANTED)
    encoded = bifid_encode(PLANTED, square, 7)
    recovered = bifid_decode(encoded, square, 7)
    decoded = bifid_decode(PLANTED, square, 7)
    re_encoded = bifid_encode(decoded, square, 7)
    controls["bifid_roundtrip_planted"] = {
        "construction": (
            "planted string = 'SOMETHING' repeated 16 times (144 "
            "letters, all in ALPHABET25); LEAD square, period 7"
        ),
        "planted_length": len(PLANTED),
        "planted_sha256": sha256_hex(PLANTED.encode("ascii")),
        "planted_gate": planted_score,
        "encoded_sha256": sha256_hex(encoded.encode("ascii")),
        "recovered_sha256": sha256_hex(recovered.encode("ascii")),
        "encode_then_decode_exact": recovered == PLANTED,
        "decode_then_encode_exact": re_encoded == PLANTED,
        "pass": bool(
            recovered == PLANTED
            and re_encoded == PLANTED
            and planted_score["passes_scoring_half_only"]
        ),
    }

    controls["all_pass"] = bool(
        controls["oracle_self_check"]["pass"]
        and controls["known_test_material_derivation"]["pass"]
        and controls["planted_plaintext_gate"]["pass"]
        and controls["bifid_roundtrip_planted"]["pass"]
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

    # A05/E03 alphabet handling, exactly: any letter outside
    # ALPHABET25 aborts the run instead of being silently mapped.
    bad = {
        obj: census[obj]["outside_bifid_alphabet_count"]
        for obj in OBJECT_NAMES
        if census[obj]["outside_bifid_alphabet_count"]
    }
    if bad:
        fail(f"letters outside Bifid alphabet per union subsequence: {bad}")

    square = build_square("DBIFHCEGA")  # LEAD square only (A05/E03)
    if not (len(square) == 25 and sorted(square) == sorted(ALPHABET25)):
        fail("LEAD square is not a permutation of ALPHABET25")

    controls = run_controls(square)

    hits: list[dict] = []
    gate_passes_asserted = 0
    gate_verdicts_asserted = 0
    material_evaluations = 0
    valid_materials = 0
    address_checks_executed = 0

    # (a) Direct readings (E02 pattern).
    direct_streams: list[dict] = []
    for obj in OBJECT_NAMES:
        subsequence = subsequences[obj]
        for direction in DIRECTIONS:
            stream = (
                subsequence if direction == "forward" else subsequence[::-1]
            )
            gate = gate_record(stream)
            if gate["gate_verdict_asserted"]:
                gate_verdicts_asserted += 1
                if gate["gate_pass_scoring_half"]:
                    gate_passes_asserted += 1
            context = {
                "reading": "direct",
                "object": obj,
                "direction": direction,
            }
            readings, evaluations, checks = direct_oracle_readings(
                stream, context, hits
            )
            material_evaluations += evaluations
            valid_materials += sum(1 for r in readings if r["valid_scalar"])
            address_checks_executed += checks
            digit_string = a1z26_digit_string(stream)
            direct_streams.append(
                {
                    **context,
                    "length": len(stream),
                    "stream_sha256": sha256_hex(stream.encode("ascii")),
                    "a1z26_digit_string_length": len(digit_string),
                    "a1z26_digit_string_sha256": sha256_hex(
                        digit_string.encode("ascii")
                    ),
                    "gate": gate,
                    "oracle_readings": readings,
                    "material_evaluations": evaluations,
                    "address_checks": checks,
                }
            )

    # (b) Bifid readings (E03 pattern).
    bifid_outputs: list[dict] = []
    for obj in OBJECT_NAMES:
        text = subsequences[obj]
        periods = list(BASE_PERIODS) + [len(text)]  # + full period
        for period in periods:
            for direction, fn in (
                ("decode", bifid_decode),
                ("encode", bifid_encode),
            ):
                output = fn(text, square, period)
                if len(output) != len(text):
                    fail("Bifid output length changed")
                gate = gate_record(output)
                if gate["gate_verdict_asserted"]:
                    gate_verdicts_asserted += 1
                    if gate["gate_pass_scoring_half"]:
                        gate_passes_asserted += 1
                context = {
                    "reading": "bifid",
                    "object": obj,
                    "square": "LEAD",
                    "period": period,
                    "direction": direction,
                }
                readings, evaluations, checks = bifid_oracle_readings(
                    output, context, hits
                )
                material_evaluations += evaluations
                valid_materials += sum(
                    1 for r in readings if r["valid_scalar"]
                )
                address_checks_executed += checks
                bifid_outputs.append(
                    {
                        **context,
                        "input_length": len(text),
                        "input_sha256": sha256_hex(text.encode("ascii")),
                        "output_length": len(output),
                        "output_sha256": sha256_hex(
                            output.encode("ascii")
                        ),
                        "gate": gate,
                        "oracle_readings": readings,
                        "material_evaluations": evaluations,
                        "address_checks": checks,
                    }
                )

    if len(direct_streams) != DECLARED_COUNTS["direct_streams"]:
        fail(
            f"direct streams {len(direct_streams)} != declared "
            f"{DECLARED_COUNTS['direct_streams']}"
        )
    if len(bifid_outputs) != DECLARED_COUNTS["bifid_outputs"]:
        fail(
            f"bifid outputs {len(bifid_outputs)} != declared "
            f"{DECLARED_COUNTS['bifid_outputs']}"
        )
    if material_evaluations != DECLARED_COUNTS["oracle_materials_total"]:
        fail(
            f"material evaluations {material_evaluations} != declared "
            f"{DECLARED_COUNTS['oracle_materials_total']} (an "
            "exactly-32-byte stream/output would add a raw material; "
            "none is expected at union lengths)"
        )

    executed_counts = {
        "union_subsequences": len(subsequences),
        "direct_streams": len(direct_streams),
        "bifid_outputs": len(bifid_outputs),
        "readings_total": len(direct_streams) + len(bifid_outputs),
        "gate_scores_recorded": len(direct_streams) + len(bifid_outputs),
        "gate_verdicts_asserted": gate_verdicts_asserted,
        "gate_passes_scoring_half_asserted": gate_passes_asserted,
        "oracle_material_evaluations": material_evaluations,
        "valid_scalar_materials": valid_materials,
        "address_checks": address_checks_executed,
        "hits": len(hits),
    }

    summary = (
        f"F05 union-readings: unions="
        f"{census['full256']['union_size']}/"
        f"{census['after_Z']['union_size']} "
        f"streams={len(direct_streams)}/"
        f"{DECLARED_COUNTS['direct_streams']} "
        f"bifid={len(bifid_outputs)}/{DECLARED_COUNTS['bifid_outputs']} "
        f"gate_passes_asserted={gate_passes_asserted} "
        f"materials={material_evaluations}/"
        f"{DECLARED_COUNTS['oracle_materials_total']} "
        f"valid={valid_materials} address_checks={address_checks_executed} "
        f"hits={len(hits)} controls_pass={controls['all_pass']} "
        f"-> {OUT.relative_to(ROOT)}"
    )

    report = {
        "agent": "F05",
        "experiment": "078-parity-residues-2026-11-30",
        "script": "experiments/078-parity-residues-2026-11-30/scripts/"
                  "f05_union_readings.py",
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
                "built in-script (E01 pattern); original indices "
                "never reset; per object, positions in original-"
                "index order whose original index / aligned selector "
                "satisfies at least one union component: cols "
                "(index mod 16 in {4,9}), classes (selector in "
                "{B,D}), res25_bd (selector in {B,D} and index "
                "mod 32 == 25), res22 (selector in {B,D} and index "
                "mod 32 == 22), res54 (selector in {B,D} and index "
                "mod 64 == 54); after_Z = positions after "
                "the sole Z"
            ),
            "census": census,
            "cross_check_note": (
                "census[object].union_size and union_sha256 are the "
                "values CI cross-checks against F04's union census "
                "for the same object; component sizes are recorded "
                "so any disagreement is localisable to one component"
            ),
        },
        "direct_streams": direct_streams,
        "bifid_outputs": bifid_outputs,
        "bifid": {
            "alphabet": ALPHABET25,
            "square_name": "LEAD",
            "square_key": first_occurrence_key("DBIFHCEGA"),
            "square_rows": [square[i : i + 5] for i in range(0, 25, 5)],
            "periods_base": list(BASE_PERIODS),
            "period_full": "subsequence length",
            "directions": list(BIFID_DIRECTIONS),
            "machinery_source": (
                "copied from experiments/077-restricted-decoder-"
                "2026-11-30/scripts/e03_bifid_readings.py (itself "
                "from 073 a05_bifid2.py, period-blocked)"
            ),
            "outside_alphabet_handling": (
                "A05/E03 handling exactly: counts per subsequence "
                "recorded in extraction.census; any non-zero count "
                "aborts the run (exit 1)"
            ),
        },
        "oracle": {
            "module": "experiments/074-oracle-recheck-2026-11-29/scripts/"
                      "oracle_verified.py",
            "import": "by file path (importlib); alias ORACLE; "
                      "no fallback, no local EC",
            "functions_used": [
                "is_valid_scalar",
                "addresses_from_material",
                "self_check",
            ],
        },
        "plaintext_gate_source": (
            "structured_score copied verbatim from "
            "experiments/077-restricted-decoder-2026-11-30/scripts/"
            "e02_direct_readings.py (itself copied verbatim via "
            "076 d08 and 075 c05 from 073 a09_controls.py; "
            "A09.md section (d))"
        ),
        "gate_length_caveat": (
            "The verbatim A09 gate's scoring half presupposes "
            ">= 128 scored chars. A gate verdict is asserted only "
            "for streams/outputs of >= 128 chars (the full256 union "
            "readings); for shorter streams/outputs (the after_Z "
            "union readings) the verbatim score is recorded with "
            "gate_verdict_asserted = false and no pass/fail verdict "
            "-- a recorded score there is not a gate verdict "
            "(077 REPORT section 3 precedent)."
        ),
        "f01_retirement_note": (
            "F01's verdicts are produced by CI in the same run, so "
            "these readings run on the full pre-registered union "
            "regardless. If F01 retires a unit, readings "
            "attributable to that unit are discounted at synthesis. "
            "This script implements no mechanism to consume F01's "
            "report."
        ),
        "materials_note": (
            "Direct: sha256(stream ASCII) and sha256(A1Z26 digit "
            "stream) per stream, plus raw ASCII iff exactly 32 "
            "bytes (none expected at union lengths). Bifid: "
            "sha256(output ASCII) per output, plus raw ASCII iff "
            "exactly 32 bytes (none expected). Declared total "
            "24 materials, maximum 96 address-target comparisons; "
            "executed counts are recorded separately (a material "
            "counts comparisons only if the oracle judges it a "
            "valid scalar)."
        ),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    # Exit 1 if any positive control fails (inconclusive run).
    return 0 if controls["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
