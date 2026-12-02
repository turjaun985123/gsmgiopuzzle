"""H06 (Batch 008 / Experiment 080): G07 cell readings re-run under
repaired controls, plus the new joint-interleave set S4.

This is a re-run of the G07 probe (experiments/079-odd-row-stream-
2026-11-30/scripts/g07_cell_readings.py) restricted to its three
standalone carrying cells, under this batch's repaired controls, so
Batch 007's G07 question receives a valid verdict. The G07 union
sets U1/U2/U3 are NOT re-run (out of scope). The probe machinery
(structured_score, match_type, A1Z26, oracle readings, controls) is
COPIED from G07 / E02 / E04 -- not imported -- following the repo's
copy-don't-import discipline for probes. The ONLY import-by-path is
the verified oracle.

Sets (position sets, read in original-index order; construction
matches F02/F03 and G07 exactly: original payload index never reset,
row = original index // 16, column = original index % 16, row
parity = row % 2, class = aligned selector symbol at the original
index; after_Z = positions after the sole Z; extraction re-derived
in this script from experiments/072-prime-bit-selector-2026-10-14/
order_report.json, the same source G07/E01/E02 use):

  S1  col 9 x odd rows, full256                       expected 8
  S2  selector class D x odd rows, after_Z            expected 25
  S3  selector class B x col 9 x odd rows, full256    expected 3
      (sub-evidence: recorded, never standalone-decisive, per the
      079 degenerate-unit rule as applied in G07)
  S4  joint interleave of S1 and S2                   expected 33

BINDING INTERLEAVE RULE for S4 (stated in agents/H06.md before this
script was written; kept): position-order merge of the two sets'
entries by original payload index. Each set contributes one entry
(original_index, letter) per member position; all 33 entries are
sorted by original index ascending and their letters emitted in that
order. Multiset merge, NOT a position union: a position belonging
to both sets emits its letter twice (once per membership); at a
shared index the S1 entry precedes the S2 entry (same payload
letter, so the tie-break affects only recorded provenance). S4
therefore always has exactly 33 letters and letter bag
Counter(S1) + Counter(S2). Implemented solely by interleave_entries
below, which the planted control also exercises.

Per set x direction (forward, reversed) = 4 sets x 2 = 8 streams:
  (1) direct reading, recorded as length + sha256 (no raw text in
      the report, following the G07/E02/E04 hashes-only pattern);
  (2) A1Z26 form: digit string (A=1..Z=26, concatenated decimal),
      recorded as length + sha256;
  (3) word/anagram scoring, E04 pattern: exact / anagram /
      subset-bag / none against the 9 primary words (BTCSEED,
      SHAKMODEST, THESEEDISPLANTED, CAUSALITY, PRIVATEKEY,
      TAKETHEPRIVATEKEY, YINYANG, MATRIXSUMLIST,
      LASTWORDSBEFOREARCHICHOICE), precedence exact > anagram >
      subset-bag > none; 8 x 9 = 72 word checks;
  (4) A09 gate score: structured_score copied VERBATIM from G07
      (which copied it verbatim from E02, from the 076 d08 / 075
      c05 / 073 a09 chain). RECORDED ONLY: every H06 set is < 128
      chars (largest S4 = 33), so gate_verdict_applicable is False
      for all 8 streams and no gate verdict is issued;
  (5) oracle checks via oracle_verified ONLY, on exactly these
      materials per stream:
        stream_ascii_32            the stream's ASCII bytes, ONLY
                                   if the stream is exactly 32
                                   bytes -- NO H06 stream qualifies
                                   (lengths 8 / 25 / 3 / 33), so
                                   raw-32 materials = 0;
        sha256_stream_ascii        sha256(stream ASCII);
        sha256_a1z26_digit_string  sha256 of the A1Z26 digit string.
      Declared oracle material evaluations: 8 x 2 + 0 = 16. Each
      valid scalar material yields both serializations x both
      prize targets = 4 comparisons (declared maximum 16 x 4 = 64;
      the executed count is recorded separately). Derived addresses
      are recorded as sha256 hashes only; exact target hits go in
      hits[] with the address, its serialization, and the
      set/material that produced it.

Prize targets:
  1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe
  17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa

Address derivation ONLY via experiments/074-oracle-recheck-
2026-11-29/scripts/oracle_verified.py, imported by file path
(importlib): addresses_from_material, is_valid_scalar, self_check.
This script contains NO local EC math and NO fallback derivation;
if the oracle cannot be imported it fails loudly. No fitted
offsets; no cells beyond the F02/F03-named ones and S4 as defined.

Controls (any failure exits 1, loudly):
  * oracle self_check() must pass (all_pass);
  * sha256 of a known 32-byte test material (embedded below,
    exactly 32 bytes) must be a valid scalar and derive both
    serializations without error;
  * extraction cross-check against the F02/F03 census reports,
    read in-script: the expected sizes are TAKEN FROM those
    reports (F02 cell full256/col9/odd = 8; F03 cells after_Z/
    D/odd = 25, full256/B/col9/odd = 3; degenerate cells after_Z/
    B/col9/odd = 2 and full256/B/col6/odd = 1 recorded and asserted
    <= 2) and asserted against the in-script extraction -- S1 must
    have exactly 8 letters, S2 exactly 25, S3 exactly 3; the
    subset relation S3 subset S1, the S4 length 33, and the S4
    letter-bag identity Counter(S4) == Counter(S1) + Counter(S2)
    are all asserted;
  * the A09 scoring half must pass on a planted English sentence
    (E02 control, 141 scored letters, gate vocabulary only);
  * the E04 word-match function must classify the planted pair
    LISTEN/SILENT as anagram, LISTEN/LISTEN as exact, and
    LISTEN/STONE as none;
  * NEW (this batch's repair theme) planted cell-set control:
    synthetic cell sets of the SAME sizes on the REAL extracted
    positions, carrying planted readable content (public test
    strings): syn S1 (8) = "TAKEKEYS" on the real S1 positions;
    syn S2 (25) = "THESEEDISPLANTED" + 9 x "X" on the real S2
    positions; syn S3 (3) = "KEY" on the real S3 positions; syn S4
    built ONLY by the production interleave_entries. The battery
    must recover the planted content: (1) syn S2 forward word
    scoring classifies THESEEDISPLANTED as subset-bag; (2) syn S4
    forward word scoring also classifies THESEEDISPLANTED as
    subset-bag; (3) syn S4 length == 33 and bag == Counter(syn S1)
    + Counter(syn S2); (4) A1Z26 of syn S3 == "11525"; (5) reversed
    syn S2 == reverse of the planted string (sha256-checked);
    (6) interleave tie-break unit check: S1 entries [(10,A),(30,C)]
    with S2 entries [(20,B),(30,D)] interleave to exactly "ABCD".

Deterministic (no timestamps, no randomness). Standard library
only (numpy is permitted but not needed). Candidate material:
hashes and counts only. No network. Run only in CI.

Writes results/h06_cell_readings_report.json and prints a one-line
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
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/080-...
OUT = EXP_DIR / "results" / "h06_cell_readings_report.json"

ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
F02_REPORT = (
    ROOT
    / "experiments/078-parity-residues-2026-11-30/results/"
      "f02_column_parity_census_report.json"
)
F03_REPORT = (
    ROOT
    / "experiments/078-parity-residues-2026-11-30/results/"
      "f03_class_parity_census_report.json"
)
ORACLE_PATH = (
    ROOT
    / "experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py"
)

TARGETS = (
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
)

WORDS = (
    "BTCSEED",
    "SHAKMODEST",
    "THESEEDISPLANTED",
    "CAUSALITY",
    "PRIVATEKEY",
    "TAKETHEPRIVATEKEY",
    "YINYANG",
    "MATRIXSUMLIST",
    "LASTWORDSBEFOREARCHICHOICE",
)

SET_NAMES = ("S1", "S2", "S3", "S4")
DIRECTIONS = ("forward", "reversed")

# Expected sizes. S1/S2/S3 are cross-checked in-script against the
# F02/F03 census reports (see extraction_cross_check); S4 follows
# from the binding interleave rule (8 + 25 = 33, multiset merge).
EXPECTED_SIZES = {
    "S1": 8,
    "S2": 25,
    "S3": 3,
    "S4": 33,
}

DECLARED_COUNTS = {
    "sets": 4,
    "directions_per_set": 2,
    "streams": 8,
    "gate_evaluations": 8,
    "gate_verdicts_applicable": 0,
    "words_per_stream": 9,
    "word_checks": 72,
    "hashed_materials_per_stream": 2,
    "raw32_material_streams": 0,
    "oracle_material_evaluations": 16,
    "serializations_per_valid_material": 2,
    "targets": 2,
    "max_address_target_comparisons": 64,
    "expected_sizes": EXPECTED_SIZES,
}

# Known 32-byte test material for the derivation positive control
# (public test string, not a puzzle candidate; same as E02/G07).
KNOWN_TEST_MATERIAL = b"E02-KNOWN-TEST-MATERIAL-00000001"
assert len(KNOWN_TEST_MATERIAL) == 32

# Planted English control sentence for the plaintext gate (141 scored
# letters; every word is in the gate's COMMON_WORDS vocabulary; E02).
CONTROL_SENTENCE = (
    "THE FIRST MAN WILL TAKE THE LETTER AND WRITE THE ANSWER AND THE "
    "QUESTION ABOUT THE WATER AND THE EARTH UNDER THE LIGHT AND THE "
    "MOUNTAIN AND THE RIVER AND THE SEA AND THE STORY"
)

# Planted cell-set control strings (public test strings, not puzzle
# candidates; construction binding per agents/H06.md). Sizes match
# the real sets exactly: 8 / 25 / 3.
PLANTED_S1 = "TAKEKEYS"
PLANTED_S2 = "THESEEDISPLANTED" + "X" * 9
PLANTED_S3 = "KEY"
assert len(PLANTED_S1) == EXPECTED_SIZES["S1"]
assert len(PLANTED_S2) == EXPECTED_SIZES["S2"]
assert len(PLANTED_S3) == EXPECTED_SIZES["S3"]


def fail(msg: str) -> None:
    raise SystemExit(f"H06 FAIL: {msg}")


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
# experiments/079-odd-row-stream-2026-11-30/scripts/
# g07_cell_readings.py (which copied it verbatim from
# experiments/077-restricted-decoder-2026-11-30/scripts/
# e02_direct_readings.py, itself from the 076 d08 / 075 c05 / 073
# a09 chain; COMMON_WORDS / STRUCTURED_* / structured_score;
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
# Word/anagram matching -- E04 pattern (match_type, precedence
# exact > anagram > subset-bag > none). Copied from G07/E04.
# ---------------------------------------------------------------------------


def match_type(text: str, word: str) -> str:
    """exact / anagram / subset-bag / none, in that precedence order.

    subset-bag: Counter(word) is a sub-multiset of Counter(text).
    """
    if text == word:
        return "exact"
    text_bag = Counter(text)
    word_bag = Counter(word)
    if text_bag == word_bag:
        return "anagram"
    if all(text_bag[ch] >= count for ch, count in word_bag.items()):
        return "subset-bag"
    return "none"


def a1z26_digit_string(text: str) -> str:
    """A=1..Z=26 concatenated decimal digit string (ASCII)."""
    return "".join(str(ord(c) - ord("A") + 1) for c in text)


# ---------------------------------------------------------------------------
# Binding interleave (agents/H06.md): position-order multiset merge
# of two entry lists by original payload index; S1 entries precede
# S2 entries at a shared index. Entries are (position, letter).
# ---------------------------------------------------------------------------


def interleave_entries(s1_entries: list, s2_entries: list) -> list:
    """Return merged entries [(position, source, letter), ...].

    Sorted by (position, source_rank) with source_rank S1=0, S2=1;
    every input entry appears exactly once in the output (multiset
    merge -- a shared position emits its letter twice).
    """
    tagged = [(pos, 0, "S1", ch) for pos, ch in s1_entries]
    tagged += [(pos, 1, "S2", ch) for pos, ch in s2_entries]
    tagged.sort(key=lambda e: (e[0], e[1]))
    return [(pos, source, ch) for pos, _rank, source, ch in tagged]


def entries_text(entries: list) -> str:
    return "".join(ch for _pos, ch in entries)


# ---------------------------------------------------------------------------
# Extraction -- re-derived independently from order_report.json.
# Original indices are never reset: row = original index // 16,
# column = original index % 16, parity = row % 2, class = aligned
# selector symbol at the original index (F02/F03 construction).
# ---------------------------------------------------------------------------


def extract(payload: str, selector: str) -> tuple[dict, dict]:
    """Return (sets, census).

    sets maps a name to {"positions": [...], "text": str,
    "entries": [(position, letter), ...]}; S4's positions list is
    its merged entry positions (with duplicates at shared indices).
    """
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

    def row_parity(i: int) -> int:
        return (i // 16) % 2

    def build(positions: list[int]) -> dict:
        positions = sorted(positions)
        entries = [(i, payload[i]) for i in positions]
        return {
            "positions": positions,
            "entries": entries,
            "text": entries_text(entries),
        }

    s1 = build(
        [
            i
            for i in object_positions["full256"]
            if i % 16 == 9 and row_parity(i) == 1
        ]
    )
    s2 = build(
        [
            i
            for i in object_positions["after_Z"]
            if selector[i] == "D" and row_parity(i) == 1
        ]
    )
    s3 = build(
        [
            i
            for i in object_positions["full256"]
            if selector[i] == "B" and i % 16 == 9 and row_parity(i) == 1
        ]
    )
    merged = interleave_entries(s1["entries"], s2["entries"])
    s4 = {
        "positions": [pos for pos, _src, _ch in merged],
        "entries": [(pos, ch) for pos, _src, ch in merged],
        "text": "".join(ch for _pos, _src, ch in merged),
        "merged_entries": [
            {"position": pos, "source": src} for pos, src, _ch in merged
        ],
    }
    sets = {"S1": s1, "S2": s2, "S3": s3, "S4": s4}

    overlap = sorted(set(s1["positions"]) & set(s2["positions"]))
    census = {
        "z_index": z_index,
        "s1_s2_overlap_positions": overlap,
        "s1_s2_overlap_count": len(overlap),
        "sets": {},
    }
    for name, entry in sets.items():
        census["sets"][name] = {
            "length": len(entry["text"]),
            "positions_count": len(entry["positions"]),
            "distinct_positions_count": len(set(entry["positions"])),
            "first_position": entry["positions"][0] if entry["positions"] else None,
            "last_position": entry["positions"][-1] if entry["positions"] else None,
            "sha256": sha256_hex(entry["text"].encode("ascii")),
        }
    return sets, census


# ---------------------------------------------------------------------------
# Census cross-check: expected cell sizes are read from the F02/F03
# reports themselves, then asserted against the extraction.
# ---------------------------------------------------------------------------


def census_expected_sizes() -> dict:
    if not F02_REPORT.is_file():
        fail(f"missing F02 census report: {F02_REPORT}")
    if not F03_REPORT.is_file():
        fail(f"missing F03 census report: {F03_REPORT}")
    f02 = json.loads(F02_REPORT.read_text())
    f03 = json.loads(F03_REPORT.read_text())

    def f02_cell(obj: str, column: int, parity: str) -> int:
        for cell in f02["cells"]:
            if (
                cell["object"] == obj
                and cell["column"] == column
                and cell["row_parity"] == parity
            ):
                return int(cell["positions_in_object"])
        fail(f"F02 census lacks cell {obj}/col{column}/{parity}")

    def f03_cell(family: str, obj: str, cls: str, parity: str,
                 column: int | None = None) -> int:
        for cell in f03["cells"]:
            if (
                cell["family"] == family
                and cell["object"] == obj
                and cell["selector_class"] == cls
                and cell["row_parity"] == parity
                and (column is None or cell.get("column") == column)
            ):
                return int(cell["positions_in_object"])
        fail(f"F03 census lacks cell {family}/{obj}/{cls}/{parity}/col{column}")

    return {
        "S1_from_F02_full256_col9_odd": f02_cell("full256", 9, "odd"),
        "S2_from_F03_after_Z_classD_odd": f03_cell(
            "A_class_x_parity", "after_Z", "D", "odd"
        ),
        "S3_from_F03_full256_classB_col9_odd": f03_cell(
            "B_column_x_class_x_parity", "full256", "B", "odd", column=9
        ),
        "degenerate_after_Z_classB_col9_odd": f03_cell(
            "B_column_x_class_x_parity", "after_Z", "B", "odd", column=9
        ),
        "degenerate_full256_classB_col6_odd": f03_cell(
            "B_column_x_class_x_parity", "full256", "B", "odd", column=6
        ),
    }


def extraction_cross_check(sets: dict) -> dict:
    expected = census_expected_sizes()
    checks: dict = {}

    checks["census_S1_matches_declared"] = bool(
        expected["S1_from_F02_full256_col9_odd"] == EXPECTED_SIZES["S1"]
    )
    checks["census_S2_matches_declared"] = bool(
        expected["S2_from_F03_after_Z_classD_odd"] == EXPECTED_SIZES["S2"]
    )
    checks["census_S3_matches_declared"] = bool(
        expected["S3_from_F03_full256_classB_col9_odd"] == EXPECTED_SIZES["S3"]
    )
    # The degenerate cells are recorded to document the rule, and
    # must be <= 2 positions (the premise of their exclusion).
    checks["degenerate_cells_are_at_most_2"] = bool(
        expected["degenerate_after_Z_classB_col9_odd"] <= 2
        and expected["degenerate_full256_classB_col6_odd"] <= 2
    )

    # The task-mandated assertions, stated explicitly: abort loudly
    # on mismatch -- a size mismatch invalidates the extraction, so
    # fail immediately, exactly as G07/E02 do.
    if len(sets["S1"]["text"]) != expected["S1_from_F02_full256_col9_odd"]:
        fail(
            f"S1 size {len(sets['S1']['text'])} != F02 census "
            f"{expected['S1_from_F02_full256_col9_odd']}"
        )
    if len(sets["S1"]["text"]) != 8:
        fail(f"S1 size {len(sets['S1']['text'])} != 8 (asserted)")
    if len(sets["S2"]["text"]) != expected["S2_from_F03_after_Z_classD_odd"]:
        fail(
            f"S2 size {len(sets['S2']['text'])} != F03 census "
            f"{expected['S2_from_F03_after_Z_classD_odd']}"
        )
    if len(sets["S2"]["text"]) != 25:
        fail(f"S2 size {len(sets['S2']['text'])} != 25 (asserted)")
    if len(sets["S3"]["text"]) != expected["S3_from_F03_full256_classB_col9_odd"]:
        fail(
            f"S3 size {len(sets['S3']['text'])} != F03 census "
            f"{expected['S3_from_F03_full256_classB_col9_odd']}"
        )
    if len(sets["S3"]["text"]) != 3:
        fail(f"S3 size {len(sets['S3']['text'])} != 3 (asserted)")
    if len(sets["S4"]["text"]) != EXPECTED_SIZES["S4"]:
        fail(f"S4 size {len(sets['S4']['text'])} != 33 (interleave rule)")

    for name in SET_NAMES:
        checks[f"size_{name}"] = bool(
            len(sets[name]["text"]) == EXPECTED_SIZES[name]
        )

    s1_pos = set(sets["S1"]["positions"])
    s3_pos = set(sets["S3"]["positions"])
    checks["S3_subset_of_S1"] = bool(s3_pos <= s1_pos)
    checks["S4_bag_equals_S1_plus_S2"] = bool(
        Counter(sets["S4"]["text"])
        == Counter(sets["S1"]["text"]) + Counter(sets["S2"]["text"])
    )
    checks["S4_entries_are_position_sorted"] = bool(
        sets["S4"]["positions"] == sorted(sets["S4"]["positions"])
    )
    if not all(checks.values()):
        fail(f"extraction cross-check failed: {checks}")

    return {
        "census_expected_sizes": expected,
        "checks": checks,
        "pass": bool(all(checks.values())),
    }


# ---------------------------------------------------------------------------
# Oracle readings -- oracle_verified ONLY. Per stream: the raw ASCII
# bytes if exactly 32 bytes (no H06 stream qualifies), sha256(stream
# ASCII), and sha256 of the A1Z26 digit string. Non-hit derived
# addresses are recorded as sha256 hashes only.
# ---------------------------------------------------------------------------


def oracle_readings(stream: str, set_name: str, direction: str,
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
                            "set": set_name,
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
# Planted cell-set control (NEW, Batch 008 repair theme; construction
# binding per agents/H06.md). Synthetic sets of the same sizes on the
# real extracted positions, carrying planted readable content; the
# battery must recover it through the production code paths.
# ---------------------------------------------------------------------------


def planted_cell_set_control(sets: dict) -> dict:
    syn_s1_entries = list(zip(sets["S1"]["positions"], PLANTED_S1))
    syn_s2_entries = list(zip(sets["S2"]["positions"], PLANTED_S2))
    syn_s3_entries = list(zip(sets["S3"]["positions"], PLANTED_S3))
    if not (
        len(syn_s1_entries) == EXPECTED_SIZES["S1"]
        and len(syn_s2_entries) == EXPECTED_SIZES["S2"]
        and len(syn_s3_entries) == EXPECTED_SIZES["S3"]
    ):
        fail("planted control entry sizes differ from the real set sizes")

    syn_s1 = entries_text(syn_s1_entries)
    syn_s2 = entries_text(syn_s2_entries)
    syn_s3 = entries_text(syn_s3_entries)
    syn_merged = interleave_entries(syn_s1_entries, syn_s2_entries)
    syn_s4 = "".join(ch for _pos, _src, ch in syn_merged)

    criteria: dict = {}
    # (1) The planted primary word is recovered from syn S2 by the
    #     production word-scoring function.
    criteria["syn_S2_recovers_planted_word_subset_bag"] = bool(
        match_type(syn_s2, "THESEEDISPLANTED") == "subset-bag"
    )
    # (2) The joint interleave preserves the planted bag: the word
    #     is recovered from syn S4 as well.
    criteria["syn_S4_recovers_planted_word_subset_bag"] = bool(
        match_type(syn_s4, "THESEEDISPLANTED") == "subset-bag"
    )
    # (3) Interleave size and bag identity.
    criteria["syn_S4_length_33_and_bag_identity"] = bool(
        len(syn_s4) == EXPECTED_SIZES["S4"]
        and Counter(syn_s4) == Counter(syn_s1) + Counter(syn_s2)
    )
    # (4) A1Z26 machinery recovers the known planted value for KEY.
    criteria["syn_S3_a1z26_equals_11525"] = bool(
        a1z26_digit_string(syn_s3) == "11525"
    )
    # (5) Reversed reading of syn S2 is the reverse of the planted
    #     string (hash comparison, as recorded).
    criteria["syn_S2_reversed_sha256_matches"] = bool(
        sha256_hex(syn_s2[::-1].encode("ascii"))
        == sha256_hex(PLANTED_S2[::-1].encode("ascii"))
    )
    # (6) Interleave tie-break / position-order unit check.
    unit = interleave_entries([(10, "A"), (30, "C")], [(20, "B"), (30, "D")])
    unit_text = "".join(ch for _pos, _src, ch in unit)
    unit_sources = [src for _pos, src, _ch in unit]
    criteria["interleave_unit_ABCD_with_S1_first_at_shared_index"] = bool(
        unit_text == "ABCD" and unit_sources == ["S1", "S2", "S1", "S2"]
    )

    return {
        "construction": (
            "synthetic sets of the same sizes (8/25/3) on the real "
            "extracted positions; syn S1 carries 'TAKEKEYS', syn S2 "
            "carries 'THESEEDISPLANTED' + 9 x 'X', syn S3 carries "
            "'KEY' (public test strings); syn S4 built only by the "
            "production interleave_entries"
        ),
        "synthetic_streams": {
            "S1": {
                "length": len(syn_s1),
                "sha256": sha256_hex(syn_s1.encode("ascii")),
            },
            "S2": {
                "length": len(syn_s2),
                "sha256": sha256_hex(syn_s2.encode("ascii")),
            },
            "S3": {
                "length": len(syn_s3),
                "sha256": sha256_hex(syn_s3.encode("ascii")),
                "a1z26_digit_string": a1z26_digit_string(syn_s3),
            },
            "S4": {
                "length": len(syn_s4),
                "sha256": sha256_hex(syn_s4.encode("ascii")),
            },
        },
        "planted_word_match_syn_S2": match_type(syn_s2, "THESEEDISPLANTED"),
        "planted_word_match_syn_S4": match_type(syn_s4, "THESEEDISPLANTED"),
        "criteria": criteria,
        "pass": bool(all(criteria.values())),
    }


# ---------------------------------------------------------------------------
# Controls
# ---------------------------------------------------------------------------


def run_controls(sets: dict) -> dict:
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

    # Extraction cross-check against the F02/F03 census counts
    # (asserts in-script; aborts loudly on mismatch -- see
    # extraction_cross_check).
    controls["extraction_cross_check"] = extraction_cross_check(sets)

    # The A09 scoring half must pass on the planted English control
    # sentence (validates the copied scorer; H06's own sets are all
    # below the 128-char gate minimum, so this is a scorer control,
    # not a set verdict).
    control_score = structured_score(CONTROL_SENTENCE)
    controls["planted_plaintext_gate"] = {
        "sentence_scored_length": control_score["scored_length"],
        "sentence_sha256": sha256_hex(CONTROL_SENTENCE.encode("ascii")),
        "structured_score": control_score,
        "pass": bool(control_score["passes_scoring_half_only"]),
    }

    # E04 word-match control.
    anagram_found = match_type("LISTEN", "SILENT")
    exact_found = match_type("LISTEN", "LISTEN")
    none_found = match_type("LISTEN", "STONE")
    controls["planted_word_match"] = {
        "pair": ["LISTEN", "SILENT"],
        "match_type_found": anagram_found,
        "companion_exact": exact_found,
        "companion_none": none_found,
        "pass": bool(
            anagram_found == "anagram"
            and exact_found == "exact"
            and none_found == "none"
        ),
    }

    # NEW: planted cell-set control (repair theme) -- synthetic sets
    # of the same sizes carrying planted readable content must be
    # recovered by the battery, through the production interleave.
    controls["planted_cell_set_recovery"] = planted_cell_set_control(sets)

    controls["all_pass"] = bool(
        controls["oracle_self_check"]["pass"]
        and controls["known_test_material_derivation"]["pass"]
        and controls["extraction_cross_check"]["pass"]
        and controls["planted_plaintext_gate"]["pass"]
        and controls["planted_word_match"]["pass"]
        and controls["planted_cell_set_recovery"]["pass"]
    )
    return controls


# ---------------------------------------------------------------------------
# Main scan
# ---------------------------------------------------------------------------

SET_METADATA = {
    "S1": {
        "definition": "column 9 x odd rows (row = original index // 16, "
                      "parity = row % 2), all selector classes",
        "object": "full256",
        "source_cell": "F02 signal cell (full256, column 9, odd): "
                       "8 positions, delta 30.96, p = 0.0002",
        "sub_evidence": False,
    },
    "S2": {
        "definition": "selector class D x odd rows",
        "object": "after_Z",
        "source_cell": "F03 signal cell (after_Z, class D, odd): "
                       "25 positions, delta 37.5",
        "sub_evidence": False,
    },
    "S3": {
        "definition": "selector class B x column 9 x odd rows",
        "object": "full256",
        "source_cell": "F03 signal cell (full256, class B, column 9, "
                       "odd): 3 positions",
        "sub_evidence": True,
    },
    "S4": {
        "definition": "joint interleave of S1 and S2: position-order "
                      "multiset merge of the two sets' entries by "
                      "original payload index (S1 entry before S2 "
                      "entry at a shared index; shared positions emit "
                      "their letter twice) -- binding rule in "
                      "agents/H06.md",
        "object": "mixed (S1 from full256, S2 from after_Z)",
        "source_cell": "NEW in Batch 008 (PROTOCOL H06 row); built "
                       "from the F02/F03 cells S1 and S2 only",
        "sub_evidence": False,
    },
}


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    payload = report_doc["payload"]
    selector = report_doc["selector"]

    sets, census = extract(payload, selector)

    controls = run_controls(sets)

    streams: list[dict] = []
    hits: list[dict] = []
    gate_passes = 0
    material_evaluations = 0
    valid_materials = 0
    address_checks_executed = 0
    word_checks_executed = 0
    match_counts: Counter = Counter()

    for set_name in SET_NAMES:
        entry = sets[set_name]
        meta = SET_METADATA[set_name]
        for direction in DIRECTIONS:
            stream = entry["text"] if direction == "forward" else entry["text"][::-1]
            score = structured_score(stream)
            if score["passes_scoring_half_only"]:
                gate_passes += 1

            word_results = []
            for word in WORDS:
                kind = match_type(stream, word)
                match_counts[kind] += 1
                word_checks_executed += 1
                word_results.append({"word": word, "match_type": kind})

            readings, evaluations, checks, digit_string = oracle_readings(
                stream, set_name, direction, hits
            )
            material_evaluations += evaluations
            valid_materials += sum(1 for r in readings if r["valid_scalar"])
            address_checks_executed += checks

            streams.append(
                {
                    "set": set_name,
                    "definition": meta["definition"],
                    "object": meta["object"],
                    "source_cell": meta["source_cell"],
                    "direction": direction,
                    "length": len(stream),
                    "sub_evidence": bool(meta["sub_evidence"]),
                    "evidence_note": (
                        "S3 standalone readings are recorded but flagged "
                        "sub-evidence; never standalone-decisive (079 "
                        "degenerate-unit rule, as in G07)."
                        if meta["sub_evidence"]
                        else None
                    ),
                    "stream_sha256": sha256_hex(stream.encode("ascii")),
                    "letter_bag": dict(sorted(Counter(stream).items())),
                    "a1z26_digit_string_length": len(digit_string),
                    "a1z26_digit_string_sha256": sha256_hex(
                        digit_string.encode("ascii")
                    ),
                    "gate": {
                        "structured_score": score,
                        "gate_pass_scoring_half": bool(
                            score["passes_scoring_half_only"]
                        ),
                        "gate_verdict_applicable": bool(
                            score["scored_length"] >= STRUCTURED_MIN_LENGTH
                        ),
                        "verdict_note": (
                            "Recorded score only: scored length "
                            f"{score['scored_length']} < "
                            f"{STRUCTURED_MIN_LENGTH}, so no A09 gate "
                            "verdict is issued for this stream (this "
                            "holds for every H06 set; the largest, S4, "
                            "has 33 letters)."
                        ),
                    },
                    "word_checks": word_results,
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
    if word_checks_executed != DECLARED_COUNTS["word_checks"]:
        fail(
            f"word checks {word_checks_executed} != declared "
            f"{DECLARED_COUNTS['word_checks']}"
        )

    executed_counts = {
        "sets": len(SET_NAMES),
        "set_sizes": {name: len(sets[name]["text"]) for name in SET_NAMES},
        "streams": len(streams),
        "gate_evaluations": len(streams),
        "gate_passes_scoring_half": gate_passes,
        "gate_verdicts_applicable": sum(
            1 for s in streams if s["gate"]["gate_verdict_applicable"]
        ),
        "word_checks": word_checks_executed,
        "word_match_counts": dict(sorted(match_counts.items())),
        "oracle_material_evaluations": material_evaluations,
        "valid_scalar_materials": valid_materials,
        "address_checks": address_checks_executed,
        "hits": len(hits),
    }

    summary = (
        f"H06 cell-readings (G07 re-run, repaired controls): sets=4 "
        f"sizes S1=8 S2=25 S3=3 S4=33 "
        f"streams={len(streams)}/{DECLARED_COUNTS['streams']} "
        f"word_checks={word_checks_executed} gate_passes={gate_passes} "
        f"gate_verdicts=0 (all sets < 128 chars, scores recorded only) "
        f"materials={material_evaluations}/"
        f"{DECLARED_COUNTS['oracle_material_evaluations']} "
        f"valid={valid_materials} address_checks={address_checks_executed} "
        f"hits={len(hits)} controls_pass={controls['all_pass']} "
        f"-> {OUT.relative_to(ROOT)}"
    )

    report = {
        "agent": "H06",
        "experiment": "080-controls-repair-2026-12-02",
        "script": "experiments/080-controls-repair-2026-12-02/scripts/"
                  "h06_cell_readings.py",
        "rerun_of": "G07 (experiments/079-odd-row-stream-2026-11-30/"
                    "scripts/g07_cell_readings.py), standalone cells "
                    "S1/S2/S3 only, plus the new joint interleave S4; "
                    "G07 unions U1/U2/U3 not re-run",
        "summary": summary,
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": executed_counts,
        "controls": controls,
        "hits": hits,
        "targets": list(TARGETS),
        "words": list(WORDS),
        "extraction": {
            "source": "experiments/072-prime-bit-selector-2026-10-14/"
                      "order_report.json (payload + selector)",
            "construction": (
                "re-derived independently in-script; original indices "
                "never reset (row = original index // 16, column = "
                "original index % 16, row parity = row % 2, class = "
                "aligned selector symbol); after_Z = positions after "
                "the sole Z; sets in original-index order: S1 col 9 x "
                "odd rows full256, S2 class D x odd rows after_Z, "
                "S3 class B x col 9 x odd rows full256; S4 = binding "
                "interleave of S1 and S2 (below)"
            ),
            "census": census,
            "s4_merged_entries": sets["S4"]["merged_entries"],
            "expected_sizes_asserted": EXPECTED_SIZES,
            "census_cross_check_sources": [
                "experiments/078-parity-residues-2026-11-30/results/"
                "f02_column_parity_census_report.json",
                "experiments/078-parity-residues-2026-11-30/results/"
                "f03_class_parity_census_report.json",
            ],
        },
        "interleave_rule": (
            "BINDING (agents/H06.md, stated before execution): "
            "position-order multiset merge of S1 and S2 entries by "
            "original payload index, ascending; a position in both "
            "sets emits its letter twice (once per membership); at a "
            "shared index the S1 entry precedes the S2 entry. S4 "
            "length is therefore exactly 8 + 25 = 33 and its letter "
            "bag is Counter(S1) + Counter(S2)."
        ),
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
            "experiments/079-odd-row-stream-2026-11-30/scripts/"
            "g07_cell_readings.py (itself copied verbatim from "
            "experiments/077-restricted-decoder-2026-11-30/scripts/"
            "e02_direct_readings.py, from 076 d08, from 075 c05, "
            "from 073 a09_controls.py; A09.md section (d))"
        ),
        "word_scoring_source": (
            "match_type / WORDS copied from G07 (E04 pattern: "
            "experiments/077-restricted-decoder-2026-11-30/scripts/"
            "e04_order_readings.py; exact > anagram > subset-bag > "
            "none over the 9 primary words)"
        ),
        "materials_per_stream": (
            "stream_ascii_32 only when the stream is exactly 32 bytes "
            "(0 of 8 streams: H06 lengths are 8 / 25 / 3 / 33); "
            "sha256_stream_ascii and sha256_a1z26_digit_string for "
            "every stream; 8 x 2 + 0 = 16 evaluations declared"
        ),
        "planted_cell_set_control": (
            "NEW in Batch 008: synthetic sets of the same sizes on "
            "the real positions carrying planted readable content "
            "(syn S1 'TAKEKEYS', syn S2 'THESEEDISPLANTED' + 9 x 'X', "
            "syn S3 'KEY'; syn S4 via the production interleave) must "
            "be recovered by the battery -- see "
            "controls.planted_cell_set_recovery for the six criteria "
            "and their outcomes"
        ),
        "degenerate_unit_rule": (
            "Units of <= 2 positions are not standalone evidence (079 "
            "PROTOCOL). The F03 after_Z cell B x odd col 9 (2 "
            "positions) and the F03 1-position B x odd col 6 cell are "
            "not H06 sets and appear in no set definition; their "
            "census sizes are recorded in the extraction cross-check "
            "only. S3 (3 positions, full256) streams are flagged "
            "sub_evidence: recorded, never standalone-decisive."
        ),
        "limitations": (
            "The A09 gate verdict requires >= 128 scored chars; no "
            "H06 set reaches it (largest is S4 at 33), so all gate "
            "entries are recorded scores only and no gate verdict is "
            "issued. Subset-bag is a bag containment check, not a "
            "contiguous reading. A reading counts only with an exact "
            "prize match or a control-verified sustained structured "
            "plaintext per the program acceptance gates."
        ),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    # Exit 1 if any positive control fails (inconclusive run).
    return 0 if controls["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
