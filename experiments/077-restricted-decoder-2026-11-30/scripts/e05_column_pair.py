"""E05 (Batch 005 / Experiment 077): column-pair interplay (columns 4 and 9).

Objects (from experiments/072-prime-bit-selector-2026-10-14/
order_report.json, "payload" = 256 letters; shared CI-verified context):

  full256 : all 256 positions; rows = original index // 16 (16 rows).
  after_Z : the 211 positions after the sole Z in the payload (original
            indices > index of Z); rows still by original index // 16,
            so the first/last rows are partial.

Column subsequences (per object, increasing original-index order):
  col4 = letters at original indices == 4 (mod 16) within the object
  col9 = letters at original indices == 9 (mod 16) within the object

Exactly four streams are built per object -- nothing else, no fitted
offsets:

  (1) interleaved       col4[0], col9[0], col4[1], col9[1], ... in
                        index order; if the columns differ in length,
                        the remainder of the longer column is appended.
  (2) block_9_then_4    the full col9 subsequence followed by the full
                        col4 subsequence.
  (3) digraph_string    for each row (original index // 16) containing
                        BOTH a col-4 and a col-9 position of the object,
                        the two letters as a digraph (col-4 letter then
                        col-9 letter), rows in order, concatenated.
  (4) digraph_a1z26     the digraphs of (3) as A1Z26 number pairs
                        (A=1 .. Z=26), concatenated in decimal with no
                        separators and no zero-padding.

Readings:
  * Plaintext gate on streams (1), (2), (3) as text: the structured-
    plaintext scorer copied VERBATIM from
    experiments/076-order-signal-2026-11-29/scripts/
    d08_cosmic_combinations.py (which copied it verbatim from
    experiments/075-.../c05_digitstream_positional.py, itself from
    experiments/073-.../a09_controls.py; coverage >= 0.65 over >= 128
    scored A-Z chars, no char > 25%). This records the scoring half
    only, exactly as in D08.
  * Oracle checks, ONLY via oracle_verified.py (074), imported by file
    path: sha256(ASCII) of streams (1), (2), (3), (4), plus the ASCII
    bytes of any stream that is exactly 32 bytes. For each material:
    valid_scalar flag via the oracle; if valid, both serializations
    are derived and compared against both targets
    1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe /
    17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa. Exact hits go in hits[];
    non-hit derived addresses are recorded as sha256 hashes only.

Declared counts (identical in agents/E05.md):
  objects                       = 2
  streams_per_object            = 4
  streams_total                 = 8   (2 objects x 4 streams)
  gate_checks                   = 6   (2 objects x streams (1),(2),(3))
  oracle_sha256_materials       = 8   (one sha256(ASCII) per stream)
  oracle_direct32_materials_max = 5   (full256 streams (1),(2),(3) are
                                       exactly 32 bytes by construction
                                       -- 16 + 16 letters -- plus
                                       stream (4) of either object only
                                       if its decimal ASCII length is
                                       exactly 32; after_Z streams
                                       (1),(2),(3) are 26 bytes --
                                       13 + 13 letters -- never 32)
  oracle_materials_max          = 13  (8 + 5)
  oracle_address_checks_max     = 52  (13 materials x 2 serializations
                                       x 2 targets; a material
                                       contributes checks only if it is
                                       a valid secp256k1 scalar per the
                                       oracle; executed counts are
                                       recorded separately)

Controls (exit 1 on any failure):
  * oracle self_check() must pass (all_pass).
  * Synthetic control, hand-computed: the known 32-letter string
        "ABCDEFGHIJKLMNOPQRSTUVWXYZABCDEF"
    laid into a 2-row grid of 16 columns (row 0 = indices 0..15,
    row 1 = indices 16..31). By hand:
        col4 = letters at indices 4 and 20  = 'E', 'U'  -> "EU"
        col9 = letters at indices 9 and 25  = 'J', 'Z'  -> "JZ"
        interleaved    = E, J, U, Z                     -> "EJUZ"
        block_9_then_4 = "JZ" + "EU"                    -> "JZEU"
        digraph_string = row 0 "EJ" + row 1 "UZ"        -> "EJUZ"
        digraph_a1z26  = E=5, J=10, U=21, Z=26          -> "5102126"
    The script asserts the interleave and digraph constructions
    reproduce "EJUZ" exactly (and also checks block and A1Z26 against
    the hand-computed values above).

Deterministic, stdlib only (numpy permitted but not needed). No local
EC implementation, no fallback derivation. Candidate material is
recorded as hashes/counts only. Run only in CI. Prints a one-line
summary; writes
experiments/077-restricted-decoder-2026-11-30/results/
e05_column_pair_report.json.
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
OUT = EXP_DIR / "results" / "e05_column_pair_report.json"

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

STREAM_NAMES = (
    "interleaved",
    "block_9_then_4",
    "digraph_string",
    "digraph_a1z26",
)
GATE_STREAMS = ("interleaved", "block_9_then_4", "digraph_string")

DECLARED_COUNTS = {
    "objects": 2,
    "streams_per_object": 4,
    "streams_total": 8,
    "gate_checks": 6,
    "oracle_sha256_materials": 8,
    "oracle_direct32_materials_max": 5,
    "oracle_materials_max": 13,
    "oracle_address_checks_max": 52,
}


def fail(msg: str) -> None:
    raise SystemExit(f"E05 FAIL: {msg}")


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
# Stream constructions -- exactly as specified, nothing else.
# positions: list of (original_index, letter), increasing index order.
# ---------------------------------------------------------------------------


def columns(positions: list) -> tuple:
    """(col4 letters, col9 letters), each in increasing index order."""
    col4 = [letter for idx, letter in positions if idx % 16 == 4]
    col9 = [letter for idx, letter in positions if idx % 16 == 9]
    return col4, col9


def interleave(col4: list, col9: list) -> str:
    """col4[0], col9[0], col4[1], col9[1], ...; if the lengths differ,
    the remainder of the longer column is appended (the pairwise loop
    below does exactly that)."""
    out = []
    for i in range(max(len(col4), len(col9))):
        if i < len(col4):
            out.append(col4[i])
        if i < len(col9):
            out.append(col9[i])
    return "".join(out)


def digraph_string(positions: list) -> str:
    """For each row (original index // 16) containing both a col-4 and
    a col-9 position, the two letters (col-4 then col-9) as a digraph;
    rows in order, concatenated."""
    rows: dict = {}
    for idx, letter in positions:
        col = idx % 16
        if col in (4, 9):
            rows.setdefault(idx // 16, {})[col] = letter
    out = []
    for row in sorted(rows):
        pair = rows[row]
        if 4 in pair and 9 in pair:
            out.append(pair[4] + pair[9])
    return "".join(out)


def a1z26_stream(digraphs: str) -> str:
    """The digraph letters as A1Z26 numbers (A=1 .. Z=26), concatenated
    in decimal, no separators, no zero-padding."""
    return "".join(str(ord(c) - ord("A") + 1) for c in digraphs)


def build_streams(positions: list) -> dict:
    col4, col9 = columns(positions)
    digraphs = digraph_string(positions)
    return {
        "interleaved": interleave(col4, col9),
        "block_9_then_4": "".join(col9) + "".join(col4),
        "digraph_string": digraphs,
        "digraph_a1z26": a1z26_stream(digraphs),
        "_col4_length": len(col4),
        "_col9_length": len(col9),
        "_digraph_count": len(digraphs) // 2,
    }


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

    # Synthetic control (hand-computed in the module docstring):
    # known 32-letter string "ABCDEFGHIJKLMNOPQRSTUVWXYZABCDEF" laid
    # into a 2-row grid of 16 columns (indices 0..31).
    #   col4 = indices 4, 20 -> "EU";  col9 = indices 9, 25 -> "JZ"
    #   interleaved    == "EJUZ"   (E, J, U, Z)
    #   block_9_then_4 == "JZEU"
    #   digraph_string == "EJUZ"   (row 0 "EJ" + row 1 "UZ")
    #   digraph_a1z26  == "5102126" (5, 10, 21, 26)
    synthetic = "ABCDEFGHIJKLMNOPQRSTUVWXYZABCDEF"
    assert len(synthetic) == 32
    positions = list(enumerate(synthetic))
    streams = build_streams(positions)
    col4, col9 = columns(positions)
    assert "".join(col4) == "EU", "synthetic col4 mismatch"
    assert "".join(col9) == "JZ", "synthetic col9 mismatch"
    assert streams["interleaved"] == "EJUZ", "synthetic interleave mismatch"
    assert streams["digraph_string"] == "EJUZ", "synthetic digraph mismatch"
    assert streams["block_9_then_4"] == "JZEU", "synthetic block mismatch"
    assert streams["digraph_a1z26"] == "5102126", "synthetic A1Z26 mismatch"
    synthetic_control = {
        "payload_length": len(synthetic),
        "payload_sha256": sha256_hex(synthetic.encode("ascii")),
        "expected": {
            "col4": "EU",
            "col9": "JZ",
            "interleaved": "EJUZ",
            "block_9_then_4": "JZEU",
            "digraph_string": "EJUZ",
            "digraph_a1z26": "5102126",
        },
        "interleave_reproduced": streams["interleaved"] == "EJUZ",
        "digraph_reproduced": streams["digraph_string"] == "EJUZ",
        "pass": True,  # the asserts above exit 1 before this point on failure
    }

    return {
        "oracle_self_check": oracle_control,
        "synthetic_grid": synthetic_control,
        "all_pass": bool(oracle_control["all_pass"] and synthetic_control["pass"]),
    }


# ---------------------------------------------------------------------------
# Main scan
# ---------------------------------------------------------------------------


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    payload = report_doc["payload"]
    if len(payload) != 256:
        fail(f"payload length {len(payload)} != 256")
    if payload.count("Z") != 1:
        fail(f"payload Z count {payload.count('Z')} != 1 (sole Z required)")
    z_index = payload.index("Z")

    objects = {
        "full256": [(i, c) for i, c in enumerate(payload)],
        "after_Z": [
            (i, c) for i, c in enumerate(payload) if i > z_index
        ],
    }
    if len(objects["after_Z"]) != 211:
        fail(f"after_Z size {len(objects['after_Z'])} != 211")

    controls = run_controls()

    hits: list = []
    object_reports = []
    streams_total = 0
    gate_checks = 0
    gate_passes = 0
    oracle_materials = 0
    address_checks_executed = 0

    for object_name in ("full256", "after_Z"):
        positions = objects[object_name]
        streams = build_streams(positions)
        stream_reports = []
        for stream_name in STREAM_NAMES:
            text = streams[stream_name]
            raw = text.encode("ascii")
            context = {"object": object_name, "stream": stream_name}

            gate = None
            if stream_name in GATE_STREAMS:
                score = structured_score(text)
                gate_checks += 1
                if score["passes_scoring_half_only"]:
                    gate_passes += 1
                gate = {
                    "structured_score": score,
                    "gate_pass_scoring_half": bool(
                        score["passes_scoring_half_only"]
                    ),
                }

            readings = []
            # sha256(ASCII) of every stream.
            readings.append(
                oracle_reading(
                    hashlib.sha256(raw).digest(),
                    "sha256_ascii",
                    context,
                    hits,
                )
            )
            # ASCII bytes of any stream exactly 32 bytes.
            if len(raw) == 32:
                readings.append(
                    oracle_reading(raw, "direct_ascii_32", context, hits)
                )
            oracle_materials += len(readings)
            address_checks_executed += sum(r["checks"] for r in readings)

            stream_reports.append(
                {
                    "stream": stream_name,
                    "length": len(text),
                    "sha256_ascii": sha256_hex(raw),
                    "gate": gate,
                    "oracle_readings": readings,
                    "address_checks": sum(r["checks"] for r in readings),
                }
            )
            streams_total += 1

        object_reports.append(
            {
                "object": object_name,
                "size": len(positions),
                "col4_length": streams["_col4_length"],
                "col9_length": streams["_col9_length"],
                "digraph_count": streams["_digraph_count"],
                "streams": stream_reports,
            }
        )

    executed_counts = {
        "objects": len(object_reports),
        "streams_total": streams_total,
        "gate_checks": gate_checks,
        "gate_passes_scoring_half": gate_passes,
        "oracle_materials": oracle_materials,
        "oracle_address_checks": address_checks_executed,
    }

    summary = (
        f"E05 column-pair: objects=2 streams={streams_total}/8 "
        f"gate_checks={gate_checks}/6 gate_passes={gate_passes} "
        f"oracle_materials={oracle_materials} "
        f"address_checks={address_checks_executed} hits={len(hits)} "
        f"controls_pass={controls['all_pass']}"
    )

    report = {
        "agent": "E05",
        "experiment": "077-restricted-decoder-2026-11-30",
        "script": (
            "experiments/077-restricted-decoder-2026-11-30/scripts/"
            "e05_column_pair.py"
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
                "order_report.json payload (256 letters)"
            ),
            "payload_sha256": sha256_hex(payload.encode("ascii")),
            "z_index": z_index,
            "full256": "all 256 positions; rows = original index // 16",
            "after_Z": (
                "211 positions with original index > index of the "
                "sole Z; rows by original index // 16 (first/last "
                "rows partial)"
            ),
            "col4": "letters at original indices == 4 (mod 16), "
                    "increasing index order",
            "col9": "letters at original indices == 9 (mod 16), "
                    "increasing index order",
            "streams": {
                "interleaved": "col4[0], col9[0], col4[1], col9[1], "
                               "...; remainder of the longer column "
                               "appended if lengths differ",
                "block_9_then_4": "full col9 subsequence followed by "
                                  "full col4 subsequence",
                "digraph_string": "per row containing both a col-4 "
                                  "and a col-9 position, the col-4 "
                                  "letter then the col-9 letter; "
                                  "rows in order, concatenated",
                "digraph_a1z26": "digraph letters as A1Z26 numbers "
                                 "concatenated in decimal, no "
                                 "separators, no zero-padding",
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
                "sha256(ASCII) of streams (1)-(4), plus ASCII bytes "
                "of any stream exactly 32 bytes"
            ),
        },
        "plaintext_gate_source": (
            "structured_score copied verbatim from "
            "experiments/076-order-signal-2026-11-29/scripts/"
            "d08_cosmic_combinations.py (itself copied verbatim from "
            "experiments/075-.../c05_digitstream_positional.py, from "
            "experiments/073-.../a09_controls.py; A09.md section (d)); "
            "scoring half only, as in D08"
        ),
        "limitations": (
            "Streams are at most 32 scored A-Z chars (26 for after_Z), "
            "below the gate's 128-char minimum, so the gate's scoring "
            "half cannot pass on these streams by construction; gate "
            "results are recorded, not asserted. Constructions are "
            "exactly the four specified streams; no fitted offsets, "
            "no other readings."
        ),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0 if controls["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
