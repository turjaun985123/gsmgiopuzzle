"""F06 (Batch 006 / Experiment 078): residue-ordered readings.

Basis: 077 E08's deeper LOO localisation (CI-verified, Batch 005 runs
46357801565 + 46358969878) found the classes-only residual signal
carried by original-index residues 25 (mod 32, both objects), 22
(mod 32, after_Z) and 54 (mod 64, after_Z). This probe reads the
letters at those residues -- and only those residues -- in residue
order. No other residues, no fitted offsets.

Objects (072 / 077 E02 construction, from
experiments/072-prime-bit-selector-2026-10-14/order_report.json;
"payload" = 256 letters, "selector" = 256 aligned B/C/D/E symbols;
original indices are never reset):

  full256 : all 256 positions.
  after_Z : the 211 positions with original index > index of the
            sole Z in the payload.

Base set per object: the classes-only positions -- aligned selector
symbol in {B, D} (full256: 115 positions; after_Z: 95 positions, per
the 077 E01/E02 census). Residue groups are subsets of that base set,
selected by ORIGINAL index:

  G22 = classes-only positions with original index == 22 (mod 32)
  G25 = classes-only positions with original index == 25 (mod 32)
  G54 = classes-only positions with original index == 54 (mod 64)

Note (recorded, not hidden): every index == 54 (mod 64) is also
== 22 (mod 32), so G54 is a subset of G22 by construction; G25 is
disjoint from both. Position counts per group are tiny (2-4 per the
078 README).

Streams per object -- exactly five, nothing else:

  (1) G22 alone   letters in increasing original-index order
  (2) G25 alone   letters in increasing original-index order
  (3) G54 alone   letters in increasing original-index order
  (4) combined_a  groups concatenated in numeric residue order
                  22, 25, 54 (position order within each group).
                  OVERLAP HANDLING: this is a reading, not a set --
                  a position in both G22 and G54 appears TWICE
                  (once in each group); duplicates are kept.
  (5) combined_b  the union of the three groups' positions, sorted
                  by original index, duplicates removed (a set
                  reading; equals G22 union G25 since G54 <= G22).

Readings per stream (exactly these):
  * Plaintext gate on the stream as text: the structured-plaintext
    scorer copied VERBATIM from
    experiments/077-restricted-decoder-2026-11-30/scripts/
    e02_direct_readings.py (itself verbatim via 076 D08 / 075 C05
    from 073 a09_controls.py; coverage >= 0.65 over >= 128 scored
    A-Z chars, no char > 25%). These streams are short (at most a
    dozen letters), far below the gate's 128-char minimum, so per
    the 077 section-3 precedent the score is RECORDED only; a gate
    verdict is asserted nowhere in this probe.
  * Oracle checks, ONLY via oracle_verified.py (074), imported by
    file path:
        sha256_stream_ascii        sha256(stream ASCII)
        sha256_a1z26_digit_string  sha256 of the stream's A1Z26
                                   digit string (A=1..Z=26,
                                   concatenated decimal, ASCII)

Digraph forms per object -- exactly two, both built from ordering
(a) (stream 4) and its groups; pre-registered here, no other forms:
  (D1) boundary digraphs: for each consecutive group pair
       (G22, G25) and (G25, G54) in which BOTH groups are
       non-empty, the digraph = last letter of the earlier group +
       first letter of the later group. The digraphs' A1Z26 pair
       values are flattened in order (first letter's value, then
       second letter's value, per digraph) into a byte stream
       (each value 1..26 is one byte).
  (D2) pairwise digraphs: stream (4) split into consecutive
       non-overlapping digraphs (letters 0-1, 2-3, ...; a trailing
       odd letter is dropped), flattened to a byte stream exactly
       as in (D1).
  Each byte stream is oracle-checked ONLY if it is exactly 32
  bytes ("where a full 32-byte form arises"); otherwise its length
  and sha256 are recorded and no material arises. With group sizes
  of 2-4, (D1) yields 4 bytes and (D2) at most 12 bytes, so no
  digraph material is expected; the conditional is nevertheless
  executed exactly as written.

For each oracle material: valid_scalar flag via the oracle; if
valid, both serializations are derived and compared against both
targets 1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe /
17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa. Exact hits go in hits[];
non-hit derived addresses are recorded as sha256 hashes only.

Declared counts (identical in agents/F06.md):
  objects                        = 2
  residue_groups_per_object      = 3   (G22, G25, G54)
  group_streams                  = 6   (2 objects x 3 groups)
  combined_streams_per_object    = 2   (combined_a, combined_b)
  streams_total                  = 10  (2 objects x 5 streams)
  gate_evaluations               = 10  (one per stream; recorded
                                        scores only, none asserted)
  oracle_hashed_materials        = 20  (10 streams x 2 sha256 forms)
  digraph_forms                  = 4   (2 objects x (D1, D2))
  digraph_oracle_materials_max   = 4   (one per digraph form, only
                                        if its byte stream is
                                        exactly 32 bytes)
  oracle_materials_max           = 24  (20 + 4)
  oracle_address_checks_max      = 96  (24 materials x 2
                                        serializations x 2 targets;
                                        a material contributes checks
                                        only if it is a valid
                                        secp256k1 scalar per the
                                        oracle; executed counts are
                                        recorded separately)

Controls (exit 1 on any failure):
  * oracle self_check() must pass (all_pass).
  * Synthetic grid (hand-computed, E05 pattern): a synthetic
    96-position payload with letter at index i = chr(A + i mod 26)
    and selector 'C' everywhere except B/D planted at indices
    {22:B, 54:D, 86:B, 25:D, 57:B, 89:D} plus a decoy B at index
    23 (residue 23, in no group). By hand:
        classes-only positions = 22, 23, 25, 54, 57, 86, 89
        G22 (i = 22, 54, 86)  = W, C, I   -> "WCI"
        G25 (i = 25, 57, 89)  = Z, F, L   -> "ZFL"
        G54 (i = 54)          = C         -> "C"
        combined_a = "WCI" + "ZFL" + "C"  -> "WCIZFLC"
                     (position 54's C appears twice -- kept)
        combined_b = positions 22,25,54,57,86,89 -> "WZCFIL"
        A1Z26 digit string of G22         -> "2339"  (23, 3, 9)
        boundary digraphs: IZ (9, 26), LC (12, 3)
                     -> flattened bytes [9, 26, 12, 3]
        pairwise digraphs of "WCIZFLC": WC, IZ, FL (trailing C
                     dropped) -> values (23,3), (9,26), (6,12)
                     -> flattened bytes [23, 3, 9, 26, 6, 12]
    The script asserts every one of these exactly, including that
    the decoy index 23 appears in no group.
  * Planted gate sentence: the verbatim A09 gate code path must
    pass on the planted English control sentence copied from
    experiments/077-.../e02_direct_readings.py (141 scored letters,
    gate vocabulary only) -- this exercises the gate code path at a
    length where a verdict is meaningful, unlike the short real
    streams.

Deterministic, stdlib only (numpy permitted but not needed). No
local EC implementation, no fallback derivation. Candidate material
is recorded as hashes/counts only. Run only in CI. Prints exactly
one summary line; writes
experiments/078-parity-residues-2026-11-30/results/
f06_residue_readings_report.json.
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
OUT = EXP_DIR / "results" / "f06_residue_readings_report.json"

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
GROUP_NAMES = ("G22", "G25", "G54")
STREAM_NAMES = ("G22", "G25", "G54", "combined_a", "combined_b")

# Classes-only base-set lengths per object (077 E01/E02 census,
# CI-verified); asserted against the in-script extraction.
EXPECTED_BASE_LENGTHS = {"full256": 115, "after_Z": 95}

DECLARED_COUNTS = {
    "objects": 2,
    "residue_groups_per_object": 3,
    "group_streams": 6,
    "combined_streams_per_object": 2,
    "streams_total": 10,
    "gate_evaluations": 10,
    "oracle_hashed_materials": 20,
    "digraph_forms": 4,
    "digraph_oracle_materials_max": 4,
    "oracle_materials_max": 24,
    "oracle_address_checks_max": 96,
}

# Planted English control sentence for the plaintext gate (141 scored
# letters; every word is in the gate's COMMON_WORDS vocabulary).
# Copied from experiments/077-restricted-decoder-2026-11-30/scripts/
# e02_direct_readings.py.
CONTROL_SENTENCE = (
    "THE FIRST MAN WILL TAKE THE LETTER AND WRITE THE ANSWER AND THE "
    "QUESTION ABOUT THE WATER AND THE EARTH UNDER THE LIGHT AND THE "
    "MOUNTAIN AND THE RIVER AND THE SEA AND THE STORY"
)


def fail(msg: str) -> None:
    raise SystemExit(f"F06 FAIL: {msg}")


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
# e02_direct_readings.py (itself copied verbatim via
# experiments/076-.../d08_cosmic_combinations.py and
# experiments/075-.../c05_digitstream_positional.py from
# experiments/073-.../a09_controls.py; COMMON_WORDS / STRUCTURED_* /
# structured_score; A09.md section (d)).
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
# Extraction -- classes-only base set, then residue groups by ORIGINAL
# index. Positions are (original_index, letter) pairs in increasing
# original-index order throughout.
# ---------------------------------------------------------------------------


def residue_groups(base_positions: list) -> dict:
    """Split classes-only positions into G22 / G25 / G54 by original
    index residue. A position == 54 (mod 64) is also == 22 (mod 32)
    and therefore appears in both G22 and G54 (kept in both)."""
    return {
        "G22": [(i, c) for i, c in base_positions if i % 32 == 22],
        "G25": [(i, c) for i, c in base_positions if i % 32 == 25],
        "G54": [(i, c) for i, c in base_positions if i % 64 == 54],
    }


def letters(positions: list) -> str:
    return "".join(c for _, c in positions)


def build_streams(base_positions: list) -> tuple:
    """Return (groups, streams): streams maps each of the five stream
    names to its (index, letter) position list. combined_a keeps
    duplicates (reading, not a set); combined_b is the deduplicated
    union sorted by original index."""
    groups = residue_groups(base_positions)
    combined_a = groups["G22"] + groups["G25"] + groups["G54"]
    seen = {}
    for pos in combined_a:
        seen[pos[0]] = pos
    combined_b = [seen[i] for i in sorted(seen)]
    streams = {
        "G22": groups["G22"],
        "G25": groups["G25"],
        "G54": groups["G54"],
        "combined_a": combined_a,
        "combined_b": combined_b,
    }
    return groups, streams


def a1z26_digit_string(text: str) -> str:
    """A=1..Z=26 concatenated decimal digit string (ASCII)."""
    return "".join(str(ord(c) - ord("A") + 1) for c in text)


def boundary_digraphs(groups: dict) -> list:
    """Digraphs across consecutive groups in ordering (a): for each
    consecutive pair (G22, G25), (G25, G54) with both groups
    non-empty, last letter of the earlier group + first letter of
    the later group."""
    out = []
    for earlier, later in (("G22", "G25"), ("G25", "G54")):
        if groups[earlier] and groups[later]:
            out.append(groups[earlier][-1][1] + groups[later][0][1])
    return out


def pairwise_digraphs(text: str) -> list:
    """Consecutive non-overlapping digraphs of text (letters 0-1,
    2-3, ...); a trailing odd letter is dropped."""
    return [text[i:i + 2] for i in range(0, len(text) - 1, 2)]


def digraph_value_bytes(digraphs: list) -> bytes:
    """Flatten the digraphs' A1Z26 pair values (first letter's value,
    then second letter's value, per digraph) into a byte stream;
    each value 1..26 is exactly one byte."""
    values = []
    for d in digraphs:
        values.append(ord(d[0]) - ord("A") + 1)
        values.append(ord(d[1]) - ord("A") + 1)
    return bytes(values)


# ---------------------------------------------------------------------------
# Prize gate -- oracle_verified ONLY. Non-hit derived addresses are
# recorded as sha256 hashes only.
# ---------------------------------------------------------------------------


def oracle_reading(material: bytes, form: str, context: dict, hits: list) -> dict:
    reading = {
        "form": form,
        "material_sha256": sha256_hex(material),
        "material_length": len(material),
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
                    dict(
                        context,
                        material_form=form,
                        address=addresses[serialization],
                        serialization=serialization,
                    )
                )
    return reading


# ---------------------------------------------------------------------------
# Controls (exit 1 on failure)
# ---------------------------------------------------------------------------


def run_controls() -> dict:
    # Oracle self-check must pass.
    self_check = ORACLE.self_check()
    oracle_control = {
        "all_pass": bool(self_check["all_pass"]),
        "address_vectors_pass": [
            r["pass"] for r in self_check["address_vectors"]
        ],
        "pubkey_x_vectors_pass": [
            r["pass"] for r in self_check["pubkey_x_vectors"]
        ],
        "cross_checks_agree": [
            r["agree"] for r in self_check["cross_checks"]
        ],
    }
    if not oracle_control["all_pass"]:
        fail("oracle self_check failed")

    # Synthetic grid control (hand-computed in the module docstring):
    # 96 positions, letter at i = chr(A + i mod 26), selector 'C'
    # except planted B/D at 22, 54, 86, 25, 57, 89 and a decoy B
    # at 23 (residue 23 -- in the classes-only base set but in no
    # residue group).
    planted = {22: "B", 54: "D", 86: "B", 25: "D", 57: "B", 89: "D",
               23: "B"}
    synthetic_payload = "".join(
        chr(ord("A") + i % 26) for i in range(96)
    )
    synthetic_selector = "".join(planted.get(i, "C") for i in range(96))
    base = [
        (i, synthetic_payload[i])
        for i in range(96)
        if synthetic_selector[i] in ("B", "D")
    ]
    assert [i for i, _ in base] == [22, 23, 25, 54, 57, 86, 89], (
        "synthetic classes-only base mismatch"
    )
    groups, streams = build_streams(base)
    assert letters(groups["G22"]) == "WCI", "synthetic G22 mismatch"
    assert letters(groups["G25"]) == "ZFL", "synthetic G25 mismatch"
    assert letters(groups["G54"]) == "C", "synthetic G54 mismatch"
    assert letters(streams["combined_a"]) == "WCIZFLC", (
        "synthetic combined_a mismatch"
    )
    assert letters(streams["combined_b"]) == "WZCFIL", (
        "synthetic combined_b mismatch"
    )
    assert a1z26_digit_string(letters(groups["G22"])) == "2339", (
        "synthetic G22 A1Z26 mismatch"
    )
    boundary = boundary_digraphs(groups)
    assert boundary == ["IZ", "LC"], "synthetic boundary digraphs mismatch"
    assert list(digraph_value_bytes(boundary)) == [9, 26, 12, 3], (
        "synthetic boundary digraph values mismatch"
    )
    pairwise = pairwise_digraphs(letters(streams["combined_a"]))
    assert pairwise == ["WC", "IZ", "FL"], (
        "synthetic pairwise digraphs mismatch"
    )
    assert list(digraph_value_bytes(pairwise)) == [23, 3, 9, 26, 6, 12], (
        "synthetic pairwise digraph values mismatch"
    )
    grouped_indices = {
        i for name in GROUP_NAMES for i, _ in groups[name]
    }
    assert 23 not in grouped_indices, "synthetic decoy leaked into a group"
    synthetic_control = {
        "payload_length": 96,
        "payload_sha256": sha256_hex(synthetic_payload.encode("ascii")),
        "expected": {
            "base_positions": [22, 23, 25, 54, 57, 86, 89],
            "G22": "WCI",
            "G25": "ZFL",
            "G54": "C",
            "combined_a": "WCIZFLC",
            "combined_b": "WZCFIL",
            "G22_a1z26_digit_string": "2339",
            "boundary_digraphs": ["IZ", "LC"],
            "boundary_value_bytes": [9, 26, 12, 3],
            "pairwise_digraphs": ["WC", "IZ", "FL"],
            "pairwise_value_bytes": [23, 3, 9, 26, 6, 12],
            "decoy_index_excluded": 23,
        },
        "pass": True,  # the asserts above exit 1 before this point
    }

    # Planted gate sentence: the verbatim A09 gate code path must
    # pass at a length where a verdict is meaningful (141 scored
    # letters, gate vocabulary only; copied from 077 E02).
    control_score = structured_score(CONTROL_SENTENCE)
    gate_control = {
        "sentence_scored_length": control_score["scored_length"],
        "sentence_sha256": sha256_hex(CONTROL_SENTENCE.encode("ascii")),
        "structured_score": control_score,
        "pass": bool(control_score["passes_scoring_half_only"]),
    }
    if not gate_control["pass"]:
        fail("planted gate sentence control failed")

    return {
        "oracle_self_check": oracle_control,
        "synthetic_grid": synthetic_control,
        "planted_gate_sentence": gate_control,
        "all_pass": bool(
            oracle_control["all_pass"]
            and synthetic_control["pass"]
            and gate_control["pass"]
        ),
    }


# ---------------------------------------------------------------------------
# Main scan
# ---------------------------------------------------------------------------


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    payload = report_doc["payload"]
    selector = report_doc["selector"]
    if len(payload) != 256 or len(selector) != 256:
        fail(
            f"payload/selector lengths {len(payload)}/{len(selector)}"
            " != 256"
        )
    if payload.count("Z") != 1:
        fail(f"payload Z count {payload.count('Z')} != 1 (sole Z required)")
    z_index = payload.index("Z")

    object_indices = {
        "full256": list(range(256)),
        "after_Z": [i for i in range(256) if i > z_index],
    }
    if len(object_indices["after_Z"]) != 211:
        fail(f"after_Z size {len(object_indices['after_Z'])} != 211")

    controls = run_controls()

    hits: list = []
    object_reports = []
    streams_total = 0
    gate_evaluations = 0
    gate_passes_recorded = 0
    hashed_materials = 0
    digraph_forms_total = 0
    digraph_materials = 0
    address_checks_executed = 0

    for object_name in OBJECT_NAMES:
        base = [
            (i, payload[i])
            for i in object_indices[object_name]
            if selector[i] in ("B", "D")
        ]
        if len(base) != EXPECTED_BASE_LENGTHS[object_name]:
            fail(
                f"classes-only base length mismatch {object_name}: "
                f"{len(base)} != expected "
                f"{EXPECTED_BASE_LENGTHS[object_name]}"
            )
        groups, streams = build_streams(base)
        overlap_positions = sorted(
            {i for i, _ in groups["G22"]} & {i for i, _ in groups["G54"]}
        )

        stream_reports = []
        for stream_name in STREAM_NAMES:
            positions = streams[stream_name]
            text = letters(positions)
            raw = text.encode("ascii")
            digit_string = a1z26_digit_string(text)
            context = {"object": object_name, "stream": stream_name}

            score = structured_score(text)
            gate_evaluations += 1
            if score["passes_scoring_half_only"]:
                gate_passes_recorded += 1
            gate = {
                "structured_score": score,
                "gate_pass_scoring_half": bool(
                    score["passes_scoring_half_only"]
                ),
                "verdict_asserted": bool(
                    score["scored_length"] >= STRUCTURED_MIN_LENGTH
                ),
                "note": (
                    "Score recorded only. Per the 077 section-3 "
                    "precedent a gate verdict is asserted only where "
                    "the scored length is >= 128 chars; these streams "
                    "are far shorter, so no verdict is asserted."
                ),
            }

            readings = [
                oracle_reading(
                    hashlib.sha256(raw).digest(),
                    "sha256_stream_ascii",
                    context,
                    hits,
                ),
                oracle_reading(
                    hashlib.sha256(digit_string.encode("ascii")).digest(),
                    "sha256_a1z26_digit_string",
                    context,
                    hits,
                ),
            ]
            hashed_materials += len(readings)
            address_checks_executed += sum(r["checks"] for r in readings)

            stream_reports.append(
                {
                    "stream": stream_name,
                    "length": len(text),
                    "positions": [i for i, _ in positions],
                    "sha256_ascii": sha256_hex(raw),
                    "a1z26_digit_string_length": len(digit_string),
                    "a1z26_digit_string_sha256": sha256_hex(
                        digit_string.encode("ascii")
                    ),
                    "gate": gate,
                    "oracle_readings": readings,
                    "address_checks": sum(
                        r["checks"] for r in readings
                    ),
                }
            )
            streams_total += 1

        # Digraph forms (D1) and (D2), from ordering (a) only.
        combined_a_text = letters(streams["combined_a"])
        digraph_form_specs = (
            ("boundary_digraph_bytes", boundary_digraphs(groups)),
            ("pairwise_digraph_bytes", pairwise_digraphs(combined_a_text)),
        )
        digraph_reports = []
        for form_name, digraphs in digraph_form_specs:
            byte_stream = digraph_value_bytes(digraphs)
            context = {"object": object_name, "stream": form_name}
            reading = None
            if len(byte_stream) == 32:
                reading = oracle_reading(
                    byte_stream, form_name, context, hits
                )
                digraph_materials += 1
                address_checks_executed += reading["checks"]
            digraph_reports.append(
                {
                    "form": form_name,
                    "digraph_count": len(digraphs),
                    "digraphs_sha256": sha256_hex(
                        "".join(digraphs).encode("ascii")
                    ),
                    "byte_stream_length": len(byte_stream),
                    "byte_stream_sha256": sha256_hex(byte_stream),
                    "oracle_material_arose": bool(reading is not None),
                    "oracle_reading": reading,
                }
            )
            digraph_forms_total += 1

        object_reports.append(
            {
                "object": object_name,
                "size": len(object_indices[object_name]),
                "classes_only_base_length": len(base),
                "group_lengths": {
                    name: len(groups[name]) for name in GROUP_NAMES
                },
                "group_positions": {
                    name: [i for i, _ in groups[name]]
                    for name in GROUP_NAMES
                },
                "overlap_G22_and_G54_positions": overlap_positions,
                "combined_a_duplicate_positions_kept": (
                    len(streams["combined_a"]) - len(streams["combined_b"])
                ),
                "streams": stream_reports,
                "digraph_forms": digraph_reports,
            }
        )

    if streams_total != DECLARED_COUNTS["streams_total"]:
        fail(
            f"streams {streams_total} != declared "
            f"{DECLARED_COUNTS['streams_total']}"
        )
    if hashed_materials != DECLARED_COUNTS["oracle_hashed_materials"]:
        fail(
            f"hashed materials {hashed_materials} != declared "
            f"{DECLARED_COUNTS['oracle_hashed_materials']}"
        )
    if digraph_forms_total != DECLARED_COUNTS["digraph_forms"]:
        fail(
            f"digraph forms {digraph_forms_total} != declared "
            f"{DECLARED_COUNTS['digraph_forms']}"
        )

    oracle_materials = hashed_materials + digraph_materials
    executed_counts = {
        "objects": len(object_reports),
        "streams_total": streams_total,
        "gate_evaluations": gate_evaluations,
        "gate_passes_scoring_half_recorded": gate_passes_recorded,
        "oracle_hashed_materials": hashed_materials,
        "digraph_forms": digraph_forms_total,
        "digraph_oracle_materials": digraph_materials,
        "oracle_materials": oracle_materials,
        "oracle_address_checks": address_checks_executed,
        "hits": len(hits),
    }

    summary = (
        f"F06 residue-readings: objects=2 streams={streams_total}/10 "
        f"gate_evaluations={gate_evaluations}/10 "
        f"gate_passes_recorded={gate_passes_recorded} "
        f"hashed_materials={hashed_materials}/20 "
        f"digraph_forms={digraph_forms_total}/4 "
        f"digraph_materials={digraph_materials} "
        f"address_checks={address_checks_executed} hits={len(hits)} "
        f"controls_pass={controls['all_pass']}"
    )

    report = {
        "agent": "F06",
        "experiment": "078-parity-residues-2026-11-30",
        "script": (
            "experiments/078-parity-residues-2026-11-30/scripts/"
            "f06_residue_readings.py"
        ),
        "summary": summary,
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": executed_counts,
        "controls": controls,
        "hits": hits,
        "objects": object_reports,
        "targets": list(TARGETS),
        "construction": {
            "source": (
                "experiments/072-prime-bit-selector-2026-10-14/"
                "order_report.json payload + selector (256 each)"
            ),
            "payload_sha256": sha256_hex(payload.encode("ascii")),
            "z_index": z_index,
            "full256": "all 256 positions",
            "after_Z": (
                "211 positions with original index > index of the "
                "sole Z; original indices are never reset"
            ),
            "classes_only_base": (
                "positions of the object whose aligned selector "
                "symbol is B or D (full256 115, after_Z 95; asserted "
                "against the 077 E01/E02 census)"
            ),
            "groups": {
                "G22": "base positions with original index == 22 "
                       "(mod 32), increasing index order",
                "G25": "base positions with original index == 25 "
                       "(mod 32), increasing index order",
                "G54": "base positions with original index == 54 "
                       "(mod 64), increasing index order",
            },
            "overlap": (
                "every index == 54 (mod 64) is also == 22 (mod 32), "
                "so G54 is a subset of G22 by construction; G25 is "
                "disjoint from both"
            ),
            "streams": {
                "G22": "group letters alone, position order",
                "G25": "group letters alone, position order",
                "G54": "group letters alone, position order",
                "combined_a": (
                    "groups concatenated in numeric residue order "
                    "22, 25, 54, position order within each group; "
                    "a position in both G22 and G54 appears in both "
                    "groups -- duplicates KEPT (a reading, not a set)"
                ),
                "combined_b": (
                    "union of the three groups' positions sorted by "
                    "original index, duplicates removed"
                ),
            },
            "digraph_forms": {
                "boundary_digraph_bytes": (
                    "for each consecutive group pair (G22, G25) and "
                    "(G25, G54) with both groups non-empty: last "
                    "letter of the earlier group + first letter of "
                    "the later group; A1Z26 pair values flattened "
                    "(first value, then second, per digraph) into a "
                    "byte stream; oracle-checked only if exactly "
                    "32 bytes"
                ),
                "pairwise_digraph_bytes": (
                    "combined_a split into consecutive "
                    "non-overlapping digraphs (trailing odd letter "
                    "dropped), flattened to a byte stream exactly "
                    "as the boundary form; oracle-checked only if "
                    "exactly 32 bytes"
                ),
            },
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
            "materials": (
                "per stream: sha256(stream ASCII) and sha256(A1Z26 "
                "digit string); per object: the two digraph byte "
                "streams, only where a full 32-byte form arises"
            ),
        },
        "plaintext_gate_source": (
            "structured_score copied verbatim from "
            "experiments/077-restricted-decoder-2026-11-30/scripts/"
            "e02_direct_readings.py (itself copied verbatim via "
            "experiments/076-.../d08_cosmic_combinations.py and "
            "experiments/075-.../c05_digitstream_positional.py from "
            "experiments/073-.../a09_controls.py; A09.md section (d))"
        ),
        "limitations": (
            "All real streams are a dozen letters at most, far below "
            "the A09 gate's 128-char minimum, so gate scores are "
            "recorded only and no gate verdict is asserted (077 "
            "section-3 precedent). Digraph byte streams are 4 bytes "
            "(boundary) and at most 12 bytes (pairwise) at the "
            "recorded group sizes, so no 32-byte digraph material is "
            "expected to arise; the conditional is executed exactly "
            "as pre-registered. Constructions are exactly the five "
            "streams and two digraph forms specified; no fitted "
            "offsets, no residues beyond {22, 25} mod 32 / {54} "
            "mod 64, no other readings."
        ),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0 if controls["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
