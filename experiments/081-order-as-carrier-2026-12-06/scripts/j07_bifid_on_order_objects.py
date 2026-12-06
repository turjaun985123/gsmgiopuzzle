"""J07 (Batch 009 / Experiment 081): Bifid on the order objects.

The within-class sorting order of the two canonical objects (full256
and after_Z, D02 construction) is turned into two concrete texts per
object and read through the LEAD Bifid square:

  per object, per class c (aligned selector symbol in {B, C, D, E}):
    within-class letters L_1..L_m in object (payload) order, carrying
    within-class ordinals 0..m-1;
    order_c = ordinals sorted by (letter value, ordinal) -- the stable
    ascending sort, letter value = index in the sorted 23-letter
    payload alphabet;
    Lehmer[k] = #{unused ordinals < order_c[k]} (factorial number
    system digit of order_c);
    rank(ordinal j) = the k with order_c[k] = j (0-based).

  input texts per object (lengths = object size, 256 / 211):
    rank text   = rank stream in payload order, values mod 23 mapped
                  to payload-alphabet letters;
    lehmer text = Lehmer digits concatenated over classes B, C, D, E,
                  values mod 23 mapped to payload-alphabet letters.

  4 input texts x periods {5, 7, 9, full-length} x directions
  {encode, decode} = 32 Bifid outputs, each word-scored with the
  A09-pattern structured-plaintext gate (scoring half; all outputs are
  gate-grade, length >= 128). Gate passes are recorded in
  gate_passes[] with their full form description (including the output
  text, in this JSON only). This probe derives NO addresses and
  performs NO EC math: hits=[] by construction.

Alphabet note (recorded in agents/J07.md section 1b, asserted here):
the 23-letter payload alphabet lies entirely inside the 25-letter
Bifid alphabet, so every input-text letter exists in the LEAD square
and no text is expected to be skipped. If a letter were absent, the
affected text would be recorded in skipped_texts with the reason and
its Bifid runs skipped -- no substitution.

Controls (controls.all_pass; exit 1 on any failure):
  (a) construction verification: payload/selector rebuilt by D02's
      build_inputs equal order_report.json exactly; object sizes
      256 / 211; square construction matches D02's square(); per-class
      rank sets are permutations of 0..m-1; Lehmer digits within
      bounds; input-text lengths and square membership as above.
  (b) round-trip known-answer: known plaintext = first 100 chars of
      the real payload letters; for each period in (5, 7, 9, 100),
      encode-then-decode and decode-then-encode under the LEAD square
      must both be exact identities.
  (c) shuffled-input control: a within-class shuffled full256 payload
      (random.Random(20261206), classes shuffled in B, C, D, E order)
      -- its rank text through the same battery (8 outputs) must
      produce NO gate pass.

Copying (with attribution; no sibling probe script is imported):
  * square() / decode() / build_inputs(): copied from
    experiments/076-order-signal-2026-11-29/scripts/
    d02_order_statistics.py (build_inputs extended only to also
    return lead/key/square it already computes).
  * periodised bifid_encode / bifid_decode: copied from
    experiments/077-restricted-decoder-2026-11-30/scripts/
    e03_bifid_readings.py (itself from 073 a05_bifid2.py).
  * structured_score / COMMON_WORDS: copied verbatim from
    experiments/077-restricted-decoder-2026-11-30/scripts/
    e02_direct_readings.py (A09 pattern via 076 d08 / 075 c05 from
    073 a09_controls.py).

Standard library only. Deterministic. No Python keyword is used as a
dict kwarg (verdict fields are named "passed"). Run only in CI.
Prints exactly one summary line.

Output: experiments/081-order-as-carrier-2026-12-06/results/
        j07_bifid_on_order_objects_report.json
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/081-...
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
PRIMARY_PAGE = ROOT / "raw/web/live/salphaseion/response.bin"
OUT = EXP_DIR / "results" / "j07_bifid_on_order_objects_report.json"

CLASS_ORDER = ("B", "C", "D", "E")
OBJECT_NAMES = ("full256", "after_Z")
TEXT_KINDS = ("rank", "lehmer")
BASE_PERIODS = (5, 7, 9)
DIRECTIONS = ("encode", "decode")
SHUFFLE_SEED = 20261206

DECLARED_COUNTS = {
    "input_texts": 4,
    "periods": 4,
    "directions": 2,
    "bifid_outputs": 32,
    "gate_evaluations": 32,
    "objects": 2,
    "text_kinds": 2,
    "shuffled_control_outputs": 8,
    "roundtrip_periods": 4,
}


def fail(msg: str) -> None:
    raise SystemExit(f"J07 FAIL: {msg}")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# Input construction -- copied from
# experiments/076-order-signal-2026-11-29/scripts/d02_order_statistics.py
# (square / decode verbatim; build_inputs as in D02, extended only to
# also return the lead/key/square it already computes; D02 in turn
# re-expresses 070 probe.py inputs() stdlib-only, with square()/decode()
# copied verbatim from 069 bifid_audit.py).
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
    return dict(
        payload=payload, selector=selector, keep=keep,
        lead=lead, key=key, sq=sq,
    )


# ---------------------------------------------------------------------------
# Periodised Bifid -- copied from
# experiments/077-restricted-decoder-2026-11-30/scripts/
# e03_bifid_readings.py (bifid_decode / bifid_encode; period-blocked,
# the final partial block is its own block; itself copied from
# 073 a05_bifid2.py).
# ---------------------------------------------------------------------------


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
# Structured-plaintext scorer -- copied verbatim from
# experiments/077-restricted-decoder-2026-11-30/scripts/
# e02_direct_readings.py (which copied it verbatim from
# experiments/076-order-signal-2026-11-29/scripts/
# d08_cosmic_combinations.py, itself copied verbatim from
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
# Order objects -> rank / Lehmer texts (canonical definitions, J07.md 1a).
# letters / classes are the object's letters and aligned selector
# symbols, in object (payload) order.
# ---------------------------------------------------------------------------


def build_order_texts(letters: str, classes: str, alphabet: str) -> dict:
    value = {c: i for i, c in enumerate(alphabet)}
    n = len(letters)
    if len(classes) != n:
        fail("letters/classes length mismatch in build_order_texts")

    # Within-class ordinal of each position (payload order per class).
    ordinal_of = [0] * n
    counters = {c: 0 for c in CLASS_ORDER}
    for j, sym in enumerate(classes):
        ordinal_of[j] = counters[sym]
        counters[sym] += 1

    rank_stream = [0] * n
    lehmer_digits: list[int] = []
    class_details = {}
    ranks_ok = True
    lehmer_ok = True
    for sym in CLASS_ORDER:
        members = [j for j in range(n) if classes[j] == sym]
        m = len(members)
        class_values = [value[letters[j]] for j in members]
        # order_c: ordinals sorted by (letter value, ordinal) -- stable.
        order_c = sorted(range(m), key=lambda o: (class_values[o], o))
        rank_of_ordinal = [0] * m
        for k, o in enumerate(order_c):
            rank_of_ordinal[o] = k
        if sorted(rank_of_ordinal) != list(range(m)):
            ranks_ok = False
        # Lehmer digits of order_c: #{unused ordinals < order_c[k]}.
        unused = list(range(m))
        digits = []
        for k, o in enumerate(order_c):
            d = unused.index(o)
            if not (0 <= d <= m - 1 - k):
                lehmer_ok = False
            digits.append(d)
            unused.pop(d)
        lehmer_digits.extend(digits)
        for j in members:
            rank_stream[j] = rank_of_ordinal[ordinal_of[j]]
        class_details[sym] = {
            "size": m,
            "order_c_sha256": sha256_hex(
                json.dumps(order_c).encode("ascii")
            ),
            "lehmer_sha256": sha256_hex(
                json.dumps(digits).encode("ascii")
            ),
        }

    if len(lehmer_digits) != n:
        fail("Lehmer digit count != object size")
    rank_text = "".join(alphabet[r % 23] for r in rank_stream)
    lehmer_text = "".join(alphabet[d % 23] for d in lehmer_digits)
    return {
        "rank_text": rank_text,
        "lehmer_text": lehmer_text,
        "class_details": class_details,
        "ranks_are_permutations": bool(ranks_ok),
        "lehmer_digits_in_bounds": bool(lehmer_ok),
    }


def run_battery(text: str, sq: str) -> tuple:
    """Periods {5, 7, 9, full} x {encode, decode}, word-scored.

    Returns (records, gate_pass_records) where gate_pass_records carry
    the output text (CI JSON only); records carry hashes only.
    """
    records = []
    gate_pass_records = []
    periods = list(BASE_PERIODS) + [len(text)]
    for period in periods:
        for direction, fn in (
            ("encode", bifid_encode),
            ("decode", bifid_decode),
        ):
            output = fn(text, sq, period)
            if len(output) != len(text):
                fail("Bifid output length changed")
            score = structured_score(output)
            passed = bool(score["passes_scoring_half_only"])
            record = {
                "period": period,
                "period_label": "full" if period == len(text) else "fixed",
                "direction": direction,
                "output_length": len(output),
                "output_sha256": sha256_hex(output.encode("ascii")),
                "gate": {
                    "structured_score": score,
                    "gate_passed": passed,
                },
            }
            records.append(record)
            if passed:
                gate_pass_records.append(
                    {**record, "output_text": output}
                )
    return records, gate_pass_records


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    payload_report = report_doc["payload"]
    selector_report = report_doc["selector"]

    built = build_inputs()
    payload = built["payload"]
    selector = built["selector"]
    keep = built["keep"]
    sq = built["sq"]
    key = built["key"]

    alphabet = "".join(sorted(set(payload)))
    if len(alphabet) != 23:
        fail(f"payload alphabet size {len(alphabet)} != 23")

    # ---- Objects (D02 masks; original order/indices retained) --------
    object_positions = {
        "full256": list(range(256)),
        "after_Z": [j for j in range(256) if keep[j] >= 49],
    }
    if len(object_positions["after_Z"]) != 211:
        fail(
            f"after_Z size {len(object_positions['after_Z'])} != 211"
        )

    # ---- Input texts --------------------------------------------------
    input_texts = []
    order_details = {}
    for obj_name in OBJECT_NAMES:
        positions = object_positions[obj_name]
        letters = "".join(payload[j] for j in positions)
        classes = "".join(selector[j] for j in positions)
        built_texts = build_order_texts(letters, classes, alphabet)
        order_details[obj_name] = built_texts
        for kind in TEXT_KINDS:
            text = built_texts[f"{kind}_text"]
            absent = sorted(set(text) - set(sq))
            input_texts.append(
                {
                    "text_id": f"{obj_name}/{kind}",
                    "object": obj_name,
                    "kind": kind,
                    "length": len(text),
                    "sha256": sha256_hex(text.encode("ascii")),
                    "letters_absent_from_square": absent,
                    "_text": text,
                }
            )
    if len(input_texts) != DECLARED_COUNTS["input_texts"]:
        fail(f"input texts {len(input_texts)} != 4")

    skipped_texts = [
        {
            "text_id": t["text_id"],
            "reason": (
                "input-text letters absent from the LEAD Bifid square: "
                + "".join(t["letters_absent_from_square"])
            ),
            "letters_absent_from_square": t["letters_absent_from_square"],
        }
        for t in input_texts
        if t["letters_absent_from_square"]
    ]

    # ---- Control (a): construction verification -----------------------
    square_matches_d02 = bool(
        sq == square(key)
        and len(sq) == 25
        and sorted(sq) == sorted(BIFID_ALPHABET)
    )
    construction = {
        "payload_matches_order_report": bool(payload == payload_report),
        "selector_matches_order_report": bool(
            selector == selector_report
        ),
        "object_sizes": {
            name: len(pos) for name, pos in object_positions.items()
        },
        "square_matches_d02": square_matches_d02,
        "square_key": key,
        "square_rows": [sq[i : i + 5] for i in range(0, 25, 5)],
        "ranks_are_permutations": bool(
            all(
                d["ranks_are_permutations"] for d in order_details.values()
            )
        ),
        "lehmer_digits_in_bounds": bool(
            all(
                d["lehmer_digits_in_bounds"]
                for d in order_details.values()
            )
        ),
        "input_text_lengths": {
            t["text_id"]: t["length"] for t in input_texts
        },
        "all_input_letters_in_square": bool(not skipped_texts),
        "passed": bool(
            payload == payload_report
            and selector == selector_report
            and len(object_positions["full256"]) == 256
            and len(object_positions["after_Z"]) == 211
            and square_matches_d02
            and all(
                d["ranks_are_permutations"] for d in order_details.values()
            )
            and all(
                d["lehmer_digits_in_bounds"]
                for d in order_details.values()
            )
            and [t["length"] for t in input_texts] == [256, 256, 211, 211]
        ),
    }

    # ---- Control (b): round-trip known-answer -------------------------
    known = payload[:100]
    roundtrip_periods = list(BASE_PERIODS) + [len(known)]
    roundtrip_checks = []
    for period in roundtrip_periods:
        enc_then_dec = bifid_decode(
            bifid_encode(known, sq, period), sq, period
        )
        dec_then_enc = bifid_encode(
            bifid_decode(known, sq, period), sq, period
        )
        roundtrip_checks.append(
            {
                "period": period,
                "encode_then_decode_exact": bool(enc_then_dec == known),
                "decode_then_encode_exact": bool(dec_then_enc == known),
            }
        )
    roundtrip = {
        "known_plaintext_length": len(known),
        "known_plaintext_sha256": sha256_hex(known.encode("ascii")),
        "known_plaintext_source": (
            "first 100 chars of the real payload letters, derived "
            "in-script from the control-(a)-verified payload"
        ),
        "checks": roundtrip_checks,
        "passed": bool(
            all(
                c["encode_then_decode_exact"]
                and c["decode_then_encode_exact"]
                for c in roundtrip_checks
            )
        ),
    }

    # ---- Control (c): shuffled-input control --------------------------
    rng = random.Random(SHUFFLE_SEED)
    shuffled = list(payload)
    for sym in CLASS_ORDER:
        idxs = [j for j in range(256) if selector[j] == sym]
        bag = [payload[j] for j in idxs]
        rng.shuffle(bag)
        for j, ch in zip(idxs, bag):
            shuffled[j] = ch
    shuffled_payload = "".join(shuffled)
    shuffled_texts = build_order_texts(shuffled_payload, selector, alphabet)
    shuffled_records, shuffled_gate_passes = run_battery(
        shuffled_texts["rank_text"], sq
    )
    shuffled_control = {
        "construction": (
            "full256 letters permuted within each selector class only "
            "(selector fixed; classes shuffled in B, C, D, E order by "
            "random.Random(20261206)); rank text of the shuffled "
            "payload through the same Bifid battery"
        ),
        "seed": SHUFFLE_SEED,
        "shuffled_payload_sha256": sha256_hex(
            shuffled_payload.encode("ascii")
        ),
        "rank_text_sha256": sha256_hex(
            shuffled_texts["rank_text"].encode("ascii")
        ),
        "outputs": len(shuffled_records),
        "gate_passes": len(shuffled_gate_passes),
        "passed": bool(len(shuffled_gate_passes) == 0),
    }

    controls = {
        "construction_verification": construction,
        "roundtrip_known_answer": roundtrip,
        "shuffled_input_control": shuffled_control,
        "all_pass": bool(
            construction["passed"]
            and roundtrip["passed"]
            and shuffled_control["passed"]
        ),
    }

    # ---- Main battery ---------------------------------------------------
    records = []
    gate_passes = []
    for t in input_texts:
        if t["letters_absent_from_square"]:
            continue  # recorded in skipped_texts; no substitution
        text_records, text_gate_passes = run_battery(t["_text"], sq)
        for rec in text_records:
            records.append(
                {
                    "text_id": t["text_id"],
                    "object": t["object"],
                    "kind": t["kind"],
                    "input_length": t["length"],
                    "input_sha256": t["sha256"],
                    **rec,
                }
            )
        for rec in text_gate_passes:
            gate_passes.append(
                {
                    "text_id": t["text_id"],
                    "object": t["object"],
                    "kind": t["kind"],
                    "input_length": t["length"],
                    "input_sha256": t["sha256"],
                    **rec,
                }
            )

    executed_counts = {
        "input_texts": len(input_texts),
        "periods": len(BASE_PERIODS) + 1,
        "directions": len(DIRECTIONS),
        "bifid_outputs": len(records),
        "gate_evaluations": len(records),
        "objects": len(OBJECT_NAMES),
        "text_kinds": len(TEXT_KINDS),
        "shuffled_control_outputs": len(shuffled_records),
        "roundtrip_periods": len(roundtrip_checks),
        "gate_passes": len(gate_passes),
        "skipped_texts": len(skipped_texts),
    }

    summary = (
        f"J07 bifid-on-order-objects: texts={len(input_texts)}/4 "
        f"outputs={len(records)}/32 gate_passes={len(gate_passes)} "
        f"skipped={len(skipped_texts)} hits=0 "
        f"controls_pass={controls['all_pass']} -> "
        f"{OUT.relative_to(ROOT)}"
    )

    report = {
        "agent": "J07",
        "experiment": "081-order-as-carrier-2026-12-06",
        "script": (
            "experiments/081-order-as-carrier-2026-12-06/scripts/"
            "j07_bifid_on_order_objects.py"
        ),
        "summary": summary,
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": executed_counts,
        "controls": controls,
        "hits": [],
        "gate_passes": gate_passes,
        "skipped_texts": skipped_texts,
        "construction": {
            "payload_alphabet": alphabet,
            "payload_alphabet_size": len(alphabet),
            "bifid_alphabet": BIFID_ALPHABET,
            "alphabet_intersection": "".join(
                sorted(set(alphabet) & set(BIFID_ALPHABET))
            ),
            "payload_letters_absent_from_bifid_alphabet": "".join(
                sorted(set(alphabet) - set(BIFID_ALPHABET))
            ),
            "bifid_letters_absent_from_payload_alphabet": "".join(
                sorted(set(BIFID_ALPHABET) - set(alphabet))
            ),
            "objects": (
                "full256 = all 256 payload positions; after_Z = 211 "
                "positions with source_pair (keep) >= 49, original "
                "order/indices retained (D02 masks)"
            ),
            "order_objects": {
                name: {
                    "class_details": d["class_details"],
                    "ranks_are_permutations": d["ranks_are_permutations"],
                    "lehmer_digits_in_bounds": d[
                        "lehmer_digits_in_bounds"
                    ],
                }
                for name, d in order_details.items()
            },
            "payload_sha256": sha256_hex(payload.encode("ascii")),
            "selector_sha256": sha256_hex(selector.encode("ascii")),
        },
        "input_texts": [
            {k: v for k, v in t.items() if not k.startswith("_")}
            for t in input_texts
        ],
        "records": records,
        "bifid": {
            "square_name": "LEAD",
            "square_key": key,
            "square_rows": [sq[i : i + 5] for i in range(0, 25, 5)],
            "periods_base": list(BASE_PERIODS),
            "period_full": "input text length (256 / 211)",
            "directions": list(DIRECTIONS),
        },
        "limitations": (
            "Word gate is the A09 structured-plaintext scoring half "
            "only (coverage >= 0.65 over >= 128 scored chars, no char "
            "> 25%), as in E02/E03; a scoring-half pass is recorded in "
            "gate_passes and counts as a reading only with J09's "
            "planted-carrier control per the 081 acceptance gates. "
            "No addresses are derived and no EC math is performed in "
            "this probe."
        ),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0 if controls["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
