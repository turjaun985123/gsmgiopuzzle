"""E03 (Batch 005 / Experiment 077): Bifid readings of the restricted
subsequences.

The restricted subsequences are re-derived in this script from
experiments/072-prime-bit-selector-2026-10-14/order_report.json
("payload", 256 letters, and the aligned "selector", 256 B/C/D/E
symbols), with the construction declared in the 077 shared context:

  objects:
    full256  = all 256 payload positions (original indices 0..255)
    after_Z  = the 211 payload positions after the sole Z in the
               payload (original indices are NOT reset; the Z is at
               original index 44, so after_Z keeps original indices
               45..255 and column labels stay index mod 16, exactly as
               in 072/076 where indices are never reset after a cut)

  restricted sets per object (7 per object, 14 subsequences total),
  each taken in original-index order:
    cols_only        original index mod 16 in {4, 9}
    classes_only     aligned selector symbol in {B, D}
    cols_and_classes both conditions
    col_4            original index mod 16 == 4
    col_9            original index mod 16 == 9
    class_B          aligned selector symbol == B
    class_D          aligned selector symbol == D

Each subsequence is read through the established Bifid machinery of
073 A05 (experiments/073-positional-decoder-2026-11-29/scripts/
a05_bifid2.py), copied below: the LEAD square ONLY (first-occurrence
key of LEAD91 = "DBIFHCEGA", square = key + remaining letters of the
25-letter alphabet ALPHABET25 = "ABCDEFGHIKLMNOPQRSTUVWXYZ", J
omitted), period-blocked decode/encode (blocks of `period`, the final
partial block is its own block), periods {7, 9, 91, full} ONLY, where
"full" is the subsequence length (A05's full-period convention), and
both directions {decode, encode}.

Declared counts (identical in agents/E03.md):
  subsequences       = 14  (2 objects x 7 restricted sets)
  squares            = 1   (LEAD only)
  periods            = 4   per subsequence (7, 9, 91, full length)
  directions         = 2   (decode, encode)
  bifid_outputs      = 14 x 1 x 4 x 2 = 112
  gate_evaluations   = 112 (one plaintext-gate evaluation per output)
  oracle materials   = per output: sha256(output ASCII) always (112
                       materials), PLUS the output's own ASCII bytes
                       as a second material iff the output is exactly
                       32 bytes long (a subsequence of length 32 --
                       e.g. cols_only/full256 has exactly 32 letters --
                       yields 1 square x 4 periods x 2 directions = 8
                       such outputs; any other 32-letter subsequence
                       likewise). Each material that the verified
                       oracle judges a valid scalar contributes
                       2 serializations x 2 targets = 4 address
                       comparisons; the executed counts are recorded
                       separately in the report.

Gates per output:
  * plaintext gate = the repo's structured-plaintext scoring, copied
    verbatim from
    experiments/076-order-signal-2026-11-29/scripts/
    d08_cosmic_combinations.py (which copied it verbatim from
    experiments/075-digitstream-blobs-2026-11-29/scripts/
    c05_digitstream_positional.py, itself copied verbatim from
    experiments/073-positional-decoder-2026-11-29/scripts/
    a09_controls.py; coverage >= 0.65 over >= 128 scored A-Z chars,
    no char > 25%). The scoring half only is recorded, as in D08/C05.
  * prize gate = materials checked ONLY via oracle_verified.py (074),
    imported by file path (is_valid_scalar / addresses_from_material;
    no local EC implementation, no fallback). Targets, both
    serializations:
      1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe
      17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa
    Exact hits go in hits[]; for non-hits only the sha256 of each
    derived address is recorded.

Alphabet handling (A05, followed exactly): A05 declares the payload /
selector alphabets subsets of ALPHABET25 and ABORTS the run if any
character lies outside the 25-letter Bifid alphabet, instead of
silently mapping it. This probe does the same per subsequence: it
counts, per subsequence, the letters outside ALPHABET25 and records
the counts in the report; if any count is non-zero the run aborts
(exit 1) before any Bifid reading, exactly as A05 asserts. (The 072
payload alphabet is a subset of ALPHABET25 -- no J -- so every count
is expected to be 0.)

Controls (exit 1 on failure):
  * oracle self_check: oracle_verified.self_check() must report
    all_pass True.
  * Bifid round-trip (A05 pattern, planted gate-passing string):
    PLANTED = "SOMETHING" repeated 16 times (144 letters, all in
    ALPHABET25, passes the plaintext gate's scoring half: the word is
    in COMMON_WORDS, so greedy coverage is 1.0 and its most frequent
    letter fraction is 1/9 <= 0.25). With the LEAD square at period 7,
    decode(encode(PLANTED)) == PLANTED must hold exactly (and, per
    A05's asserted pair, encode(decode(PLANTED)) == PLANTED too).

Output: experiments/077-restricted-decoder-2026-11-30/results/
        e03_bifid_readings_report.json  (hashes/counts only)
Deterministic (no timestamps, no randomness). Standard library only
in this file (the verified oracle, imported by path, is the sole
derivation path, as in D08). Run only in CI. Prints a one-line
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
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
OUT = EXP_DIR / "results" / "e03_bifid_readings_report.json"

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
    "objects": 2,
    "restricted_sets_per_object": 7,
    "subsequences": 14,
    "squares": 1,
    "periods_per_subsequence": 4,
    "directions": 2,
    "bifid_outputs": 112,
    "gate_evaluations": 112,
    "oracle_materials_sha256": 112,
    "oracle_materials_direct": (
        "one additional material per output whose length is exactly "
        "32 bytes (8 outputs per 32-letter subsequence)"
    ),
    "address_checks_per_valid_material": 4,  # 2 serializations x 2 targets
}


def fail(msg: str) -> None:
    raise SystemExit(f"E03 FAIL: {msg}")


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
# d08_cosmic_combinations.py, which copied it verbatim from
# experiments/075-digitstream-blobs-2026-11-29/scripts/
# c05_digitstream_positional.py (itself copied verbatim from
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
# Bifid -- copied from experiments/073-positional-decoder-2026-11-29/
# scripts/a05_bifid2.py (first_occurrence_key / build_square /
# bifid_decode / bifid_encode; repo conventions from 069 bifid_audit.py
# and sal_final_search/sal_bifid.py: period-blocked processing, the
# final partial block is its own block).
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
# Restricted subsequences -- construction declared in the module docstring.
# Original indices are never reset; columns are original index mod 16;
# classes are the aligned selector symbols at the same original indices.
# ---------------------------------------------------------------------------


def build_subsequences(payload: str, selector: str) -> tuple:
    z_positions = [i for i, c in enumerate(payload) if c == "Z"]
    if len(z_positions) != 1:
        fail(f"payload must contain exactly one Z, found {len(z_positions)}")
    z_index = z_positions[0]

    objects = {
        "full256": list(range(len(payload))),
        "after_Z": list(range(z_index + 1, len(payload))),
    }
    if len(objects["after_Z"]) != 211:
        fail(f"after_Z length {len(objects['after_Z'])} != 211")

    restrictions = (
        ("cols_only", lambda i: i % 16 in (4, 9)),
        ("classes_only", lambda i: selector[i] in ("B", "D")),
        (
            "cols_and_classes",
            lambda i: i % 16 in (4, 9) and selector[i] in ("B", "D"),
        ),
        ("col_4", lambda i: i % 16 == 4),
        ("col_9", lambda i: i % 16 == 9),
        ("class_B", lambda i: selector[i] == "B"),
        ("class_D", lambda i: selector[i] == "D"),
    )

    subsequences = []
    for object_name, indices in objects.items():
        for set_name, predicate in restrictions:
            kept = [i for i in indices if predicate(i)]
            text = "".join(payload[i] for i in kept)
            outside = [c for c in text if c not in ALPHABET25]
            subsequences.append(
                {
                    "object": object_name,
                    "restricted_set": set_name,
                    "length": len(text),
                    "sha256": sha256_hex(text.encode("ascii")),
                    "outside_alphabet_count": len(outside),
                    "outside_alphabet_letters": "".join(sorted(set(outside))),
                    "_text": text,
                }
            )
    return subsequences, z_index


# ---------------------------------------------------------------------------
# Prize gate -- oracle_verified ONLY. Per output: sha256(output ASCII)
# always; the output's ASCII bytes additionally iff exactly 32 bytes.
# Non-hit derived addresses are recorded as hashes only.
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

    # Bifid round-trip control (A05 pattern): encode then decode the
    # planted gate-passing English string with the LEAD square at
    # period 7 and recover it exactly; A05's asserted inverse pair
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

    square = build_square("DBIFHCEGA")  # LEAD square only (A05)
    if not (len(square) == 25 and sorted(square) == sorted(ALPHABET25)):
        fail("LEAD square is not a permutation of ALPHABET25")

    subsequences, z_index = build_subsequences(payload, selector)
    if len(subsequences) != 14:
        fail(f"subsequences {len(subsequences)} != 14")

    # A05 alphabet handling, exactly: any letter outside ALPHABET25
    # aborts the run instead of being silently mapped. The per-
    # subsequence counts are recorded above (and, on abort, reported
    # in this failure line); the expected case is all counts 0.
    bad = {
        f"{s['object']}/{s['restricted_set']}": s["outside_alphabet_count"]
        for s in subsequences
        if s["outside_alphabet_count"]
    }
    if bad:
        fail(f"letters outside Bifid alphabet per subsequence: {bad}")

    controls = run_controls(square)

    records: list[dict] = []
    hits: list[dict] = []
    gate_passes = 0
    address_checks_executed = 0
    materials_executed = 0
    direct_materials_executed = 0

    for sub in subsequences:
        text = sub["_text"]
        if not text:
            fail(f"empty subsequence {sub['object']}/{sub['restricted_set']}")
        periods = list(BASE_PERIODS) + [len(text)]  # + full period (A05)
        for period in periods:
            for direction, fn in (
                ("decode", bifid_decode),
                ("encode", bifid_encode),
            ):
                output = fn(text, square, period)
                if len(output) != len(text):
                    fail("Bifid output length changed")
                score = structured_score(output)
                if score["passes_scoring_half_only"]:
                    gate_passes += 1
                context = {
                    "object": sub["object"],
                    "restricted_set": sub["restricted_set"],
                    "square": "LEAD",
                    "period": period,
                    "direction": direction,
                }
                readings, checks = oracle_readings(output, context, hits)
                address_checks_executed += checks
                materials_executed += len(readings)
                direct_materials_executed += sum(
                    1 for r in readings if r["form"] == "output_ascii_32"
                )
                records.append(
                    {
                        **context,
                        "input_length": len(text),
                        "input_sha256": sub["sha256"],
                        "output_length": len(output),
                        "output_sha256": sha256_hex(output.encode("ascii")),
                        "gate": {
                            "structured_score": score,
                            "gate_pass_scoring_half": bool(
                                score["passes_scoring_half_only"]
                            ),
                        },
                        "oracle_readings": readings,
                        "address_checks": checks,
                    }
                )

    if len(records) != 112:
        fail(f"bifid outputs {len(records)} != 112")

    executed_counts = {
        "subsequences": len(subsequences),
        "bifid_outputs": len(records),
        "gate_evaluations": len(records),
        "gate_passes_scoring_half": gate_passes,
        "oracle_materials": materials_executed,
        "oracle_materials_sha256": len(records),
        "oracle_materials_direct_32": direct_materials_executed,
        "address_checks": address_checks_executed,
    }

    subsequence_records = [
        {k: v for k, v in s.items() if not k.startswith("_")}
        for s in subsequences
    ]

    report = {
        "agent": "E03",
        "experiment": "077-restricted-decoder-2026-11-30",
        "script": (
            "experiments/077-restricted-decoder-2026-11-30/scripts/"
            "e03_bifid_readings.py"
        ),
        "summary": {
            "assignment": (
                "Bifid readings of the 14 restricted subsequences "
                "(LEAD square only, periods 7/9/91/full, both directions)"
            ),
            "subsequences": len(subsequences),
            "bifid_outputs": len(records),
            "gate_passes_scoring_half": gate_passes,
            "oracle_materials": materials_executed,
            "address_checks_executed": address_checks_executed,
            "hits": len(hits),
            "controls_all_pass": controls["all_pass"],
        },
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": executed_counts,
        "controls": controls,
        "hits": hits,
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
                "full256 = original indices 0..255; after_Z = original "
                "indices after the sole Z (211 positions, indices not "
                "reset); cols = original index mod 16 in {4,9}; "
                "classes = aligned selector in {B,D}; restricted sets "
                "per object: cols_only, classes_only, cols_and_classes, "
                "col_4, col_9, class_B, class_D, taken in original-"
                "index order"
            ),
        },
        "bifid": {
            "alphabet": ALPHABET25,
            "square_name": "LEAD",
            "square_key": first_occurrence_key("DBIFHCEGA"),
            "square_rows": [square[i : i + 5] for i in range(0, 25, 5)],
            "periods_base": list(BASE_PERIODS),
            "period_full": "subsequence length",
            "directions": list(DIRECTIONS),
            "machinery_source": (
                "copied from experiments/073-positional-decoder-"
                "2026-11-29/scripts/a05_bifid2.py (build_square / "
                "bifid_decode / bifid_encode, period-blocked)"
            ),
            "outside_alphabet_handling": (
                "A05 handling exactly: counts per subsequence recorded "
                "in subsequences[]; any non-zero count aborts the run "
                "(exit 1) instead of silently mapping the letter"
            ),
        },
        "subsequences": subsequence_records,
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
            "experiments/076-order-signal-2026-11-29/scripts/"
            "d08_cosmic_combinations.py (itself copied verbatim via "
            "075 c05_digitstream_positional.py from 073 "
            "a09_controls.py; A09.md section (d))"
        ),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")

    print(
        "E03 bifid-readings: outputs={outs}/112 gate_passes={gate} "
        "materials={mats} address_checks={checks} hits={hits} "
        "controls_pass={ctrl} -> {path}".format(
            outs=len(records),
            gate=gate_passes,
            mats=materials_executed,
            checks=address_checks_executed,
            hits=len(hits),
            ctrl=controls["all_pass"],
            path=OUT.relative_to(ROOT),
        )
    )
    # Exit 1 if any control failed (oracle self-check or Bifid
    # round-trip); otherwise record and exit 0.
    if not controls["all_pass"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
