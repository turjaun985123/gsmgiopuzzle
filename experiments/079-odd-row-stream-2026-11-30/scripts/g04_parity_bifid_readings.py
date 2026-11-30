"""G04 (Batch 007 / Experiment 079): Bifid readings of both parity
streams.

The parity streams are re-derived in this script from
experiments/072-prime-bit-selector-2026-10-14/order_report.json
("payload", 256 letters, and the aligned "selector", 256 symbols;
the selector is used only for a source-length check).

Constructions (row definition per the 077 extraction construction in
experiments/077-restricted-decoder-2026-11-30/scripts/
e01_extraction_census.py: row = original index // 16):

  full256_odd_rows   full256 positions with (original index // 16)
                     odd -- rows 1, 3, ..., 15 -- in original-index
                     order; 8 rows x 16 = 128 letters.
  full256_even_rows  full256 positions with (original index // 16)
                     even -- rows 0, 2, ..., 14 -- in original-index
                     order; 8 rows x 16 = 128 letters.
  after_Z_odd_rows   SECONDARY. after_Z = the 211 payload positions
                     after the sole Z (original indices 45..255).
                     Rows are counted WITHIN the after_Z object:
                     internal index j = original index - 45,
                     row = j // 16 (rows 0..12 of 16, row 13 of 3).
                     Odd internal rows 1, 3, 5, 7, 9, 11 (16 each)
                     plus row 13 (3) = 99 letters.
  after_Z_even_rows  even internal rows 0, 2, 4, 6, 8, 10, 12
                     = 7 x 16 = 112 letters.

Each stream is read through the established Bifid machinery of
077 E03 (experiments/077-restricted-decoder-2026-11-30/scripts/
e03_bifid_readings.py), copied below, which copied 073 A05
(experiments/073-positional-decoder-2026-11-29/scripts/a05_bifid2.py):
the LEAD square ONLY (first-occurrence key of LEAD91 = "DBIFHCEGA",
square = key + remaining letters of the 25-letter alphabet
ALPHABET25 = "ABCDEFGHIKLMNOPQRSTUVWXYZ", J omitted), period-blocked
decode/encode (blocks of `period`, the final partial block is its
own block), periods {7, 9, 91, full} ONLY, where "full" is the
stream length, and both directions {decode, encode}.

Declared counts (identical in agents/G04.md):
  streams            = 4   (full256 odd/even + after_Z odd/even)
  squares            = 1   (LEAD only)
  periods            = 4   per stream (7, 9, 91, full length)
  directions         = 2   (decode, encode)
  bifid_outputs      = 4 x 1 x 4 x 2 = 32
  gate_evaluations   = 32 (one plaintext-gate evaluation per
                       completed output; an output aborted for
                       outside-alphabet letters, if any, is recorded
                       with no evaluation -- see below)
  oracle materials   = per completed output: sha256(output ASCII)
                       always (32 materials expected), PLUS the
                       output's own ASCII bytes as a second material
                       iff the output is exactly 32 bytes long (no
                       stream here has length 32 -- 128/128/99/112 --
                       so 0 are expected). Each material that the
                       verified oracle judges a valid scalar
                       contributes 2 serializations x 2 targets = 4
                       address comparisons; the executed counts are
                       recorded separately in the report.

Gates per completed output:
  * plaintext gate = the repo's structured-plaintext scoring, copied
    verbatim from 077 E03 (which copied it verbatim from 076
    d08_cosmic_combinations.py, itself via 075
    c05_digitstream_positional.py from 073 a09_controls.py;
    coverage >= 0.65 over >= 128 scored A-Z chars, no char > 25%).
    The scoring half only is recorded, as in E03. Per the G04
    assignment, a gate VERDICT is asserted only for outputs with
    >= 128 scored chars: every record carries a per-output
    `gate_verdict_asserted` flag (True for the two full256 streams,
    128 chars; False for the after_Z streams, 99 and 112 chars,
    whose scores are recorded only).
  * prize gate = materials checked ONLY via oracle_verified.py
    (074), imported by file path (is_valid_scalar /
    addresses_from_material; no local EC implementation, no
    fallback). Targets, both serializations:
      1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe
      17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa
    Exact hits go in hits[]; for non-hits only the sha256 of each
    derived address is recorded.

Alphabet handling (E03 lesson, adapted per the G04 assignment): E03
followed A05 in aborting the whole run on any letter outside
ALPHABET25. This probe counts such letters per stream and, if a
stream has any, records every would-be output of that stream
explicitly with status "aborted_outside_alphabet" (no Bifid output,
no gate evaluation, no oracle material for that entry) and
continues with the other streams; it never crashes on this case and
never silently maps the letter. (The 072 payload alphabet is a
subset of ALPHABET25 -- no J -- so every count is expected to be 0
and all 32 outputs are expected to complete.)

Controls (exit 1 on failure):
  * oracle self_check: oracle_verified.self_check() must report
    all_pass True.
  * Bifid round-trip (A05/E03 pattern, planted gate-passing
    string): PLANTED = "SOMETHING" repeated 16 times (144 letters,
    all in ALPHABET25, passes the plaintext gate's scoring half).
    With the LEAD square at period 7, decode(encode(PLANTED)) ==
    PLANTED must hold exactly (and encode(decode(PLANTED)) ==
    PLANTED too).

Output: experiments/079-odd-row-stream-2026-11-30/results/
        g04_parity_bifid_readings_report.json (hashes/counts only)
Deterministic (no timestamps, no randomness). Standard library
only in this file (the verified oracle, imported by path, is the
sole derivation path, as in E03). Run only in CI. Prints a one-line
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
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
OUT = EXP_DIR / "results" / "g04_parity_bifid_readings_report.json"

ORACLE_PATH = (
    ROOT
    / "experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py"
)

TARGETS = (
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
)

ALPHABET25 = "ABCDEFGHIKLMNOPQRSTUVWXYZ"  # 25 letters, J omitted (A05)

BASE_PERIODS = (7, 9, 91)  # A05: len(BTCSEED), len(SHAKMODEST), LEAD/block91
DIRECTIONS = ("decode", "encode")

# Planted gate-passing English string for the round-trip control:
# a COMMON_WORDS word repeated to >= 128 chars, letters all in
# ALPHABET25 (no J), most frequent letter fraction 1/9 <= 0.25.
PLANTED = "SOMETHING" * 16  # 144 letters

DECLARED_COUNTS = {
    "streams": 4,
    "primary_streams": 2,
    "secondary_streams": 2,
    "squares": 1,
    "periods_per_stream": 4,
    "directions": 2,
    "bifid_outputs": 32,
    "gate_evaluations": 32,
    "oracle_materials_sha256": 32,
    "oracle_materials_direct": (
        "one additional material per completed output whose length "
        "is exactly 32 bytes (no stream here has length 32 -- "
        "128/128/99/112 -- so 0 are expected)"
    ),
    "address_checks_per_valid_material": 4,  # 2 serializations x 2 targets
}


def fail(msg: str) -> None:
    raise SystemExit(f"G04 FAIL: {msg}")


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
# e03_bifid_readings.py, which copied it verbatim from
# experiments/076-order-signal-2026-11-29/scripts/
# d08_cosmic_combinations.py (itself copied verbatim via
# experiments/075-digitstream-blobs-2026-11-29/scripts/
# c05_digitstream_positional.py from experiments/
# 073-positional-decoder-2026-11-29/scripts/a09_controls.py;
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
# Bifid -- copied from experiments/077-restricted-decoder-2026-11-30/
# scripts/e03_bifid_readings.py (first_occurrence_key / build_square /
# bifid_decode / bifid_encode; originally from experiments/
# 073-positional-decoder-2026-11-29/scripts/a05_bifid2.py; repo
# conventions from 069 bifid_audit.py and sal_final_search/
# sal_bifid.py: period-blocked processing, the final partial block
# is its own block).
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
# Parity streams -- construction declared in the module docstring.
# full256: row = original index // 16. after_Z: rows counted within
# the after_Z object (internal index // 16); original indices are
# also recorded per position for audit.
# ---------------------------------------------------------------------------


def build_streams(payload: str) -> tuple:
    z_positions = [i for i, c in enumerate(payload) if c == "Z"]
    if len(z_positions) != 1:
        fail(f"payload must contain exactly one Z, found {len(z_positions)}")
    z_index = z_positions[0]

    full_indices = list(range(len(payload)))
    after_z_original = list(range(z_index + 1, len(payload)))
    if len(after_z_original) != 211:
        fail(f"after_Z length {len(after_z_original)} != 211")

    # (stream name, tier, [(sort key index, original index), ...],
    #  row-of-position function label)
    definitions = []
    definitions.append(
        (
            "full256_odd_rows",
            "primary",
            [i for i in full_indices if (i // 16) % 2 == 1],
            "row = original index // 16; odd rows 1,3,...,15",
        )
    )
    definitions.append(
        (
            "full256_even_rows",
            "primary",
            [i for i in full_indices if (i // 16) % 2 == 0],
            "row = original index // 16; even rows 0,2,...,14",
        )
    )
    definitions.append(
        (
            "after_Z_odd_rows",
            "secondary",
            [
                orig
                for j, orig in enumerate(after_z_original)
                if (j // 16) % 2 == 1
            ],
            "row = internal index // 16 within after_Z; odd rows "
            "1,3,5,7,9,11 (16 each) + 13 (3)",
        )
    )
    definitions.append(
        (
            "after_Z_even_rows",
            "secondary",
            [
                orig
                for j, orig in enumerate(after_z_original)
                if (j // 16) % 2 == 0
            ],
            "row = internal index // 16 within after_Z; even rows "
            "0,2,4,6,8,10,12",
        )
    )

    expected_lengths = {
        "full256_odd_rows": 128,
        "full256_even_rows": 128,
        "after_Z_odd_rows": 99,
        "after_Z_even_rows": 112,
    }

    streams = []
    for name, tier, original_indices, construction in definitions:
        text = "".join(payload[i] for i in original_indices)
        if len(text) != expected_lengths[name]:
            fail(
                f"stream {name} length {len(text)} != "
                f"{expected_lengths[name]}"
            )
        outside = [c for c in text if c not in ALPHABET25]
        if name.startswith("after_Z"):
            internal_indices = [i - (z_index + 1) for i in original_indices]
        else:
            internal_indices = list(original_indices)
        streams.append(
            {
                "stream": name,
                "tier": tier,
                "construction": construction,
                "length": len(text),
                "sha256": sha256_hex(text.encode("ascii")),
                "original_indices": original_indices,
                "internal_indices": internal_indices,
                "outside_alphabet_count": len(outside),
                "outside_alphabet_letters": "".join(sorted(set(outside))),
                "_text": text,
            }
        )

    # Partition checks: the parity halves reassemble each object.
    full_all = sorted(
        streams[0]["original_indices"] + streams[1]["original_indices"]
    )
    if full_all != full_indices:
        fail("full256 parity streams do not partition full256")
    after_all = sorted(
        streams[2]["original_indices"] + streams[3]["original_indices"]
    )
    if after_all != after_z_original:
        fail("after_Z parity streams do not partition after_Z")
    return streams, z_index


# ---------------------------------------------------------------------------
# Prize gate -- oracle_verified ONLY. Per completed output:
# sha256(output ASCII) always; the output's ASCII bytes additionally
# iff exactly 32 bytes. Non-hit derived addresses are recorded as
# hashes only.
# ---------------------------------------------------------------------------


def oracle_readings(output: str, context: dict, hits: list) -> tuple:
    out_bytes = output.encode("ascii")
    materials = [("sha256_output", hashlib.sha256(out_bytes).digest())]
    if len(out_bytes) == 32:
        materials.append(("output_ascii_32", out_bytes))
    readings = []
    checks = 0
    for form, material in materials:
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
        checks += reading["checks"]
        readings.append(reading)
    return readings, checks


# ---------------------------------------------------------------------------
# Controls
# ---------------------------------------------------------------------------


def run_controls(square: str) -> dict:
    controls: dict = {}

    # Oracle self-check (074): every embedded vector must pass.
    self_check = ORACLE.self_check()
    controls["oracle_self_check"] = {
        "all_pass": bool(self_check.get("all_pass")),
        "detail": self_check,
    }

    # Bifid round-trip control (A05/E03 pattern): encode then decode
    # the planted gate-passing English string with the LEAD square
    # at period 7 and recover it exactly; the asserted inverse pair
    # (encode(decode(x)) == x) is checked alongside, and the planted
    # string itself must pass the plaintext gate's scoring half.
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
        controls["oracle_self_check"]["all_pass"]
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
    if not (len(payload) == len(selector) == 256):
        fail("072 objects must be 256+256")

    square = build_square("DBIFHCEGA")  # LEAD square only (A05/E03)
    if not (len(square) == 25 and sorted(square) == sorted(ALPHABET25)):
        fail("LEAD square is not a permutation of ALPHABET25")

    streams, z_index = build_streams(payload)
    if len(streams) != 4:
        fail(f"streams {len(streams)} != 4")

    controls = run_controls(square)

    records: list[dict] = []
    hits: list[dict] = []
    gate_passes = 0
    gate_evaluations = 0
    address_checks_executed = 0
    materials_executed = 0
    direct_materials_executed = 0
    completed_outputs = 0
    aborted_outputs = 0

    for stream in streams:
        text = stream["_text"]
        if not text:
            fail(f"empty stream {stream['stream']}")
        periods = list(BASE_PERIODS) + [len(text)]  # + full period (A05)
        aborted = stream["outside_alphabet_count"] > 0
        for period in periods:
            for direction, fn in (
                ("decode", bifid_decode),
                ("encode", bifid_encode),
            ):
                context = {
                    "stream": stream["stream"],
                    "tier": stream["tier"],
                    "square": "LEAD",
                    "period": period,
                    "period_label": (
                        "full" if period == len(text) else str(period)
                    ),
                    "direction": direction,
                }
                if aborted:
                    # E03 lesson, per G04 assignment: record the
                    # outside-alphabet case explicitly for every
                    # would-be output of this stream instead of
                    # crashing; no Bifid output, no gate evaluation,
                    # no oracle material for this entry.
                    aborted_outputs += 1
                    records.append(
                        {
                            **context,
                            "status": "aborted_outside_alphabet",
                            "input_length": len(text),
                            "input_sha256": stream["sha256"],
                            "outside_alphabet_count": stream[
                                "outside_alphabet_count"
                            ],
                            "outside_alphabet_letters": stream[
                                "outside_alphabet_letters"
                            ],
                            "output_length": None,
                            "output_sha256": None,
                            "gate": None,
                            "gate_verdict_asserted": False,
                            "oracle_readings": [],
                            "address_checks": 0,
                        }
                    )
                    continue
                output = fn(text, square, period)
                if len(output) != len(text):
                    fail("Bifid output length changed")
                completed_outputs += 1
                score = structured_score(output)
                gate_evaluations += 1
                # Per-output gate-verdict discipline (G04
                # assignment): a verdict is asserted only for
                # outputs with >= 128 scored chars; shorter outputs
                # carry recorded scores only.
                verdict_asserted = bool(
                    score["scored_length"] >= STRUCTURED_MIN_LENGTH
                )
                if score["passes_scoring_half_only"]:
                    gate_passes += 1
                readings, checks = oracle_readings(output, context, hits)
                address_checks_executed += checks
                materials_executed += len(readings)
                direct_materials_executed += sum(
                    1 for r in readings if r["form"] == "output_ascii_32"
                )
                records.append(
                    {
                        **context,
                        "status": "completed",
                        "input_length": len(text),
                        "input_sha256": stream["sha256"],
                        "output_length": len(output),
                        "output_sha256": sha256_hex(output.encode("ascii")),
                        "gate": {
                            "structured_score": score,
                            "gate_pass_scoring_half": bool(
                                score["passes_scoring_half_only"]
                            ),
                        },
                        "gate_verdict_asserted": verdict_asserted,
                        "gate_verdict_note": (
                            "verdict asserted (>= 128 scored chars)"
                            if verdict_asserted
                            else "score recorded only (< 128 scored "
                            "chars; no verdict asserted)"
                        ),
                        "oracle_readings": readings,
                        "address_checks": checks,
                    }
                )

    if len(records) != 32:
        fail(f"bifid outputs {len(records)} != 32")
    if completed_outputs + aborted_outputs != 32:
        fail("completed + aborted outputs != 32")

    executed_counts = {
        "streams": len(streams),
        "bifid_outputs": len(records),
        "bifid_outputs_completed": completed_outputs,
        "bifid_outputs_aborted_outside_alphabet": aborted_outputs,
        "gate_evaluations": gate_evaluations,
        "gate_passes_scoring_half": gate_passes,
        "oracle_materials": materials_executed,
        "oracle_materials_sha256": completed_outputs,
        "oracle_materials_direct_32": direct_materials_executed,
        "address_checks": address_checks_executed,
    }

    stream_records = [
        {k: v for k, v in s.items() if not k.startswith("_")}
        for s in streams
    ]

    summary_line = (
        "G04 parity-bifid: outputs={outs}/32 completed={comp} "
        "aborted={ab} gate_passes={gate} materials={mats} "
        "address_checks={checks} hits={hits} controls_pass={ctrl} "
        "-> {path}".format(
            outs=len(records),
            comp=completed_outputs,
            ab=aborted_outputs,
            gate=gate_passes,
            mats=materials_executed,
            checks=address_checks_executed,
            hits=len(hits),
            ctrl=controls["all_pass"],
            path=OUT.relative_to(ROOT),
        )
    )

    report = {
        "agent": "G04",
        "experiment": "079-odd-row-stream-2026-11-30",
        "script": (
            "experiments/079-odd-row-stream-2026-11-30/scripts/"
            "g04_parity_bifid_readings.py"
        ),
        "summary": summary_line,
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": executed_counts,
        "controls": controls,
        "hits": hits,
        "gate_passes": gate_passes,
        "source": {
            "order_report": (
                "experiments/072-prime-bit-selector-2026-10-14/"
                "order_report.json"
            ),
            "order_report_primary_sha256": report_doc.get("primary_sha256"),
            "payload_len": len(payload),
            "payload_sha256": sha256_hex(payload.encode("ascii")),
            "selector_len": len(selector),
            "selector_sha256": sha256_hex(selector.encode("ascii")),
            "sole_Z_original_index": z_index,
            "construction": (
                "full256 rows = original index // 16 (odd rows "
                "1,3,...,15 / even rows 0,2,...,14, original-index "
                "order); after_Z = original indices after the sole "
                "Z (211 positions) with rows counted within the "
                "after_Z object (internal index // 16; odd internal "
                "rows = 99 letters, even internal rows = 112 "
                "letters)"
            ),
        },
        "bifid": {
            "alphabet": ALPHABET25,
            "square_name": "LEAD",
            "square_key": first_occurrence_key("DBIFHCEGA"),
            "square_rows": [square[i : i + 5] for i in range(0, 25, 5)],
            "periods_base": list(BASE_PERIODS),
            "period_full": "stream length",
            "directions": list(DIRECTIONS),
            "machinery_source": (
                "copied from experiments/077-restricted-decoder-"
                "2026-11-30/scripts/e03_bifid_readings.py "
                "(build_square / bifid_decode / bifid_encode, "
                "period-blocked; originally 073 a05_bifid2.py)"
            ),
            "outside_alphabet_handling": (
                "per-stream counts recorded in streams[]; a stream "
                "with any letter outside ALPHABET25 has every "
                "would-be output recorded explicitly with status "
                "aborted_outside_alphabet (no output, gate, or "
                "oracle material for that entry) instead of "
                "crashing the run; letters are never silently mapped"
            ),
            "gate_verdict_discipline": (
                "gate verdict asserted only for outputs with "
                ">= 128 scored chars (per-output flag "
                "gate_verdict_asserted); after_Z stream outputs "
                "(99 / 112 chars) carry recorded scores only"
            ),
        },
        "streams": stream_records,
        "records": records,
        "targets": list(TARGETS),
        "oracle": {
            "module": (
                "experiments/074-oracle-recheck-2026-11-29/scripts/"
                "oracle_verified.py"
            ),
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
            "e03_bifid_readings.py (itself copied verbatim via 076 "
            "d08_cosmic_combinations.py and 075 "
            "c05_digitstream_positional.py from 073 "
            "a09_controls.py; A09.md section (d))"
        ),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")

    print(summary_line)
    # Exit 1 if any control failed (oracle self-check or Bifid
    # round-trip); otherwise record and exit 0.
    if not controls["all_pass"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
