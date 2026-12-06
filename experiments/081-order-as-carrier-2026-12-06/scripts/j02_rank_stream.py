"""J02 (Batch 009 / Experiment 081): rank stream readings.

Pre-registration: experiments/081-order-as-carrier-2026-12-06/agents/
J02.md (binding; written before this script). This script implements
exactly the forms, counts and controls recorded there.

Canonical objects:
  payload = 256 letters (23-letter alphabet; value = index in sorted
  alphabet), aligned selector B/C/D/E per position, from D02's
  construction (076 d02_order_statistics.py build_inputs, copied below
  with attribution; verified against 072 order_report.json).
  full256 = all 256 positions. after_Z = the 211 positions with
  source_pair (keep index) >= 49, original order/indices retained,
  never reset.
  Per class c in {B,C,D,E}: within-class positions in object order;
  order_c = within-class indices sorted by (letter value, index)
  (stable ascending sort). RANK STREAM: payload-order stream; each
  position's value = the rank of its occurrence in its class's stable
  sorted order (0-based; the inverse permutation of order_c mapped back
  to payload positions). Length 256 / 211; values 0..(class size - 1).

Readings per object (2) x direction (forward, reversed) = 4 streams of
ranks; per object-direction 4 scored readings:
  1  values mod 23 -> payload alphabet letters (word score)
  2  values mod 26 -> letters 0=A..25=Z (word score)
  3a first differences (length n-1) mod 23 -> alphabet (word score)
  3b first differences (length n-1) mod 26 -> letters (word score)
Total scored streams = 2 x 2 x 4 = 16, all gate-grade (>= 128 chars).
  4  oracle: rank values as raw bytes (value mod 256 per position) as
     material, 4 materials total; derivation ONLY if the verified
     oracle's is_valid_scalar(material) is true (32-byte scalar), per
     the E02/E04 conditional discipline.

Word scoring: structured_score copied VERBATIM from
experiments/077-restricted-decoder-2026-11-30/scripts/
e02_direct_readings.py (which copied it verbatim from 076 d08, itself
from 075 c05, itself from 073 a09_controls.py; A09-pattern gate,
scoring half only: coverage >= 0.65 over >= 128 scored A-Z chars, no
char > 25%).

Address derivation ONLY via experiments/074-oracle-recheck-2026-11-29/
scripts/oracle_verified.py, imported by file path (importlib). Targets,
both compressed + uncompressed:
  1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe
  17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa
No local EC math, no fallback derivation.

Controls (exit 1 if controls.all_pass is false):
  * construction verification: payload/selector equality vs
    order_report.json; after_Z size == 211; rank stream is a per-class
    permutation of 0..m-1 for both objects (asserted in-script);
  * oracle self_check() must pass;
  * planted plaintext gate: the E02 control sentence (141 scored
    letters, gate vocabulary) must pass the scoring half;
  * planted rank control (J02.md section 5, including the recorded
    counting argument: a literal "BTCSEED"-repeated text at all 256
    positions is not a possible rank-mod-23 stream of any per-class
    permutation): synthetic integer letter values on the REAL selector,
    distinct per class, built by the pre-registered greedy
    residue + 23*k assignment (smallest available k, payload order;
    smallest unused rank as recorded fallback at saturated positions);
    synthetic letter value := assigned rank. Criteria: the rank
    machinery recovers the assigned rank stream EXACTLY; the recovered
    mod-23 text equals "BTCSEED" repeated at every non-saturated
    position; a within-class shuffle of the synthetic (seed 20261206)
    does NOT recover the assigned rank stream.

Deterministic (the only randomness is the seeded shuffle control).
Standard library only. Candidate material: hashes and counts only.
No network. Run only in CI. Prints exactly one summary line.
Writes results/j02_rank_stream_report.json.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/081-...
OUT = EXP_DIR / "results" / "j02_rank_stream_report.json"

ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
PRIMARY_PAGE = ROOT / "raw/web/live/salphaseion/response.bin"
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
CLASSES = ("B", "C", "D", "E")
SHUFFLE_SEED = 20261206
PLANTED_WORD = "BTCSEED"

DECLARED_COUNTS = {
    "objects": 2,
    "directions_per_object": 2,
    "object_directions": 4,
    "readings_per_object_direction": 4,
    "scored_streams": 16,
    "gate_evaluations": 16,
    "oracle_material_evaluations": 4,
}

# Planted English control sentence for the plaintext gate (141 scored
# letters; every word is in the gate's COMMON_WORDS vocabulary) --
# copied from experiments/077-restricted-decoder-2026-11-30/scripts/
# e02_direct_readings.py.
CONTROL_SENTENCE = (
    "THE FIRST MAN WILL TAKE THE LETTER AND WRITE THE ANSWER AND THE "
    "QUESTION ABOUT THE WATER AND THE EARTH UNDER THE LIGHT AND THE "
    "MOUNTAIN AND THE RIVER AND THE SEA AND THE STORY"
)


def fail(msg: str) -> None:
    raise SystemExit(f"J02 FAIL: {msg}")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# Verified oracle -- the ONLY permitted derivation path (import by path,
# E02 pattern).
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
# Input construction -- copied from
# experiments/076-order-signal-2026-11-29/scripts/d02_order_statistics.py
# (build_inputs; square/decode copied there verbatim from
# experiments/069-prime-balance-2026-10-13/bifid_audit.py, and the
# construction re-expresses experiments/070-binary-partitions-2026-10-13/
# probe.py inputs() with the standard library only).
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
    return dict(payload=payload, selector=selector, keep=keep)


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
# Rank machinery (canonical definitions, J02.md section 1).
# values / classes are parallel lists over an object's positions, in
# object order. Returns the rank stream in object (payload) order.
# ---------------------------------------------------------------------------


def compute_rank_stream(values: list, classes: list) -> list:
    if len(values) != len(classes):
        fail(f"rank machinery length mismatch {len(values)} vs {len(classes)}")
    ranks = [0] * len(values)
    for cls in CLASSES:
        members = [i for i, c in enumerate(classes) if c == cls]
        # order_c: within-class indices sorted by (letter value, index),
        # stable ascending sort (Python's sort is stable; the explicit
        # index key makes the tie-break exact).
        order_c = sorted(members, key=lambda i: (values[i], i))
        for rank_value, i in enumerate(order_c):
            ranks[i] = rank_value
    return ranks


def assert_per_class_permutation(values: list, classes: list,
                                 ranks: list, label: str) -> dict:
    """Assert ranks restricted to each class are exactly 0..m-1."""
    sizes = {}
    for cls in CLASSES:
        member_ranks = sorted(
            ranks[i] for i, c in enumerate(classes) if c == cls
        )
        sizes[cls] = len(member_ranks)
        if member_ranks != list(range(len(member_ranks))):
            fail(
                f"{label}: rank stream is not a per-class permutation "
                f"for class {cls}"
            )
    return sizes


# ---------------------------------------------------------------------------
# Objects (D02 construction): full256 and after_Z (source_pair >= 49).
# ---------------------------------------------------------------------------


def build_objects(built: dict, alphabet: str) -> dict:
    payload = built["payload"]
    selector = built["selector"]
    keep = built["keep"]
    all_values = [alphabet.index(c) for c in payload]
    objects = {}
    objects["full256"] = {
        "indices": list(range(256)),
        "values": all_values,
        "classes": list(selector),
    }
    after_indices = [i for i in range(256) if keep[i] >= 49]
    objects["after_Z"] = {
        "indices": after_indices,
        "values": [all_values[i] for i in after_indices],
        "classes": [selector[i] for i in after_indices],
    }
    return objects


# ---------------------------------------------------------------------------
# Readings 1, 2, 3a, 3b (scored) and 4 (oracle) for one rank stream in
# one direction.
# ---------------------------------------------------------------------------


def scored_reading(name: str, text: str) -> dict:
    score = structured_score(text)
    return {
        "reading": name,
        "length": len(text),
        "text_sha256": sha256_hex(text.encode("ascii")),
        "structured_score": score,
        "gate_pass_scoring_half": bool(score["passes_scoring_half_only"]),
    }


def run_readings(obj: str, direction: str, ranks: list, alphabet: str,
                 hits: list) -> tuple:
    stream = ranks if direction == "forward" else ranks[::-1]
    diffs = [stream[j + 1] - stream[j] for j in range(len(stream) - 1)]
    texts = {
        "mod23_alphabet": "".join(alphabet[v % 23] for v in stream),
        "mod26_letters": "".join(chr(ord("A") + v % 26) for v in stream),
        "diff_mod23_alphabet": "".join(alphabet[d % 23] for d in diffs),
        "diff_mod26_letters": "".join(
            chr(ord("A") + d % 26) for d in diffs
        ),
    }
    readings = [
        scored_reading(name, texts[name])
        for name in (
            "mod23_alphabet",
            "mod26_letters",
            "diff_mod23_alphabet",
            "diff_mod26_letters",
        )
    ]

    # Reading 4: oracle on the rank values as raw bytes.
    material = bytes(v % 256 for v in stream)
    oracle_reading = {
        "form": "rank_values_raw_bytes_mod256",
        "material_length": len(material),
        "material_sha256": sha256_hex(material),
        "valid_scalar": bool(ORACLE.is_valid_scalar(material)),
        "checks": 0,
        "addresses_sha256": None,
    }
    if oracle_reading["valid_scalar"]:
        addresses = ORACLE.addresses_from_material(material)
        oracle_reading["addresses_sha256"] = {
            serialization: sha256_hex(address.encode("ascii"))
            for serialization, address in addresses.items()
        }
        for serialization in ("compressed", "uncompressed"):
            oracle_reading["checks"] += len(TARGETS)
            if addresses[serialization] in TARGETS:
                hits.append(
                    {
                        "object": obj,
                        "direction": direction,
                        "material_form": "rank_values_raw_bytes_mod256",
                        "address": addresses[serialization],
                        "serialization": serialization,
                    }
                )
    return readings, oracle_reading


# ---------------------------------------------------------------------------
# Planted rank control (J02.md section 5; exact algorithm recorded
# there before this code was written).
# ---------------------------------------------------------------------------


def planted_target_text(alphabet: str) -> str:
    return "".join(PLANTED_WORD[i % len(PLANTED_WORD)] for i in range(256))


def build_planted(selector: str, alphabet: str) -> tuple:
    """Greedy residue + 23*k assignment; returns (assigned_ranks,
    saturated_positions). Synthetic letter value := assigned rank."""
    target = planted_target_text(alphabet)
    class_sizes = {
        cls: sum(1 for c in selector if c == cls) for cls in CLASSES
    }
    used = {cls: set() for cls in CLASSES}
    assigned = [0] * 256
    saturated = []
    for i in range(256):
        cls = selector[i]
        residue = alphabet.index(target[i])
        chosen = None
        k = 0
        while residue + 23 * k < class_sizes[cls]:
            candidate = residue + 23 * k
            if candidate not in used[cls]:
                chosen = candidate
                break
            k += 1
        if chosen is None:
            saturated.append(i)
            chosen = min(
                r for r in range(class_sizes[cls]) if r not in used[cls]
            )
        used[cls].add(chosen)
        assigned[i] = chosen
    return assigned, saturated


def run_planted_control(selector: str, alphabet: str) -> dict:
    target = planted_target_text(alphabet)
    assigned, saturated = build_planted(selector, alphabet)
    saturated_set = set(saturated)
    classes = list(selector)

    # Synthetic letter values are the assigned ranks (distinct per
    # class by construction); the machinery must recover them exactly.
    recovered = compute_rank_stream(list(assigned), classes)
    machinery_exact = bool(recovered == assigned)
    recovered_text = "".join(alphabet[v % 23] for v in recovered)
    word_recovered_nonsaturated = bool(
        all(
            recovered_text[i] == target[i]
            for i in range(256)
            if i not in saturated_set
        )
    )
    literal_word_exact = bool(recovered_text == target)

    # Shuffled synthetic: within-class shuffle, seed 20261206, one
    # random.Random stream, classes in B, C, D, E order.
    rng = random.Random(SHUFFLE_SEED)
    shuffled_values = list(assigned)
    for cls in CLASSES:
        members = [i for i, c in enumerate(selector) if c == cls]
        bag = [assigned[i] for i in members]
        rng.shuffle(bag)
        for i, v in zip(members, bag):
            shuffled_values[i] = v
    shuffled_ranks = compute_rank_stream(shuffled_values, classes)
    shuffled_text = "".join(alphabet[v % 23] for v in shuffled_ranks)
    shuffled_not_recovered = bool(
        shuffled_ranks != assigned and shuffled_text != target
    )

    control = {
        "construction": (
            "synthetic integer letter values on the REAL full256 "
            "selector, distinct per class; greedy residue + 23*k "
            "assignment in payload order (smallest available k; "
            "smallest unused rank as recorded fallback at saturated "
            "positions); synthetic letter value := assigned rank; "
            "full algorithm and the counting argument against a "
            "literal full-length recovery are pre-registered in "
            "agents/J02.md section 5"
        ),
        "planted_word": PLANTED_WORD,
        "target_text_length": len(target),
        "target_text_sha256": sha256_hex(target.encode("ascii")),
        "saturated_positions_count": len(saturated),
        "saturated_positions": saturated,
        "word_positions_carrying": 256 - len(saturated),
        "machinery_recovery_exact": machinery_exact,
        "word_recovered_at_nonsaturated_positions": (
            word_recovered_nonsaturated
        ),
        "literal_word_exact_all_positions": literal_word_exact,
        "shuffled_synthetic": {
            "seed": SHUFFLE_SEED,
            "method": (
                "within-class shuffle of the synthetic letter values, "
                "one random.Random(20261206) stream, classes in "
                "B, C, D, E order"
            ),
            "rank_stream_differs_from_assigned": bool(
                shuffled_ranks != assigned
            ),
            "text_differs_from_target": bool(shuffled_text != target),
            "not_recovered": shuffled_not_recovered,
        },
        "criterion": (
            "machinery recovers the assigned rank stream exactly AND "
            "the recovered mod-23 text equals the planted target at "
            "every non-saturated position AND the shuffled synthetic "
            "does not recover it"
        ),
        "passed": bool(
            machinery_exact
            and word_recovered_nonsaturated
            and shuffled_not_recovered
        ),
    }
    return control


# ---------------------------------------------------------------------------
# Controls
# ---------------------------------------------------------------------------


def run_controls(objects: dict, rank_streams: dict, selector: str,
                 alphabet: str, construction_ok: bool) -> dict:
    controls: dict = {}

    class_sizes = {}
    permutation_ok = True
    for obj in OBJECT_NAMES:
        sizes = assert_per_class_permutation(
            objects[obj]["values"],
            objects[obj]["classes"],
            rank_streams[obj],
            obj,
        )
        class_sizes[obj] = sizes
    controls["construction_verification"] = {
        "payload_selector_match_order_report": bool(construction_ok),
        "after_Z_size": len(objects["after_Z"]["indices"]),
        "after_Z_size_is_211": bool(
            len(objects["after_Z"]["indices"]) == 211
        ),
        "class_sizes": class_sizes,
        "rank_stream_per_class_permutation_both_objects": bool(
            permutation_ok
        ),
        "passed": bool(
            construction_ok
            and len(objects["after_Z"]["indices"]) == 211
            and permutation_ok
        ),
    }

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
        "passed": bool(self_check["all_pass"]),
    }

    control_score = structured_score(CONTROL_SENTENCE)
    controls["planted_plaintext_gate"] = {
        "sentence_scored_length": control_score["scored_length"],
        "sentence_sha256": sha256_hex(CONTROL_SENTENCE.encode("ascii")),
        "structured_score": control_score,
        "passed": bool(control_score["passes_scoring_half_only"]),
    }

    controls["planted_rank_control"] = run_planted_control(
        selector, alphabet
    )

    controls["all_pass"] = bool(
        controls["construction_verification"]["passed"]
        and controls["oracle_self_check"]["passed"]
        and controls["planted_plaintext_gate"]["passed"]
        and controls["planted_rank_control"]["passed"]
    )
    return controls


# ---------------------------------------------------------------------------
# Main scan
# ---------------------------------------------------------------------------


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    built = build_inputs()
    construction_ok = bool(
        built["payload"] == report_doc["payload"]
        and built["selector"] == report_doc["selector"]
    )
    if not construction_ok:
        fail("rebuilt payload/selector differ from order_report.json")

    payload = built["payload"]
    selector = built["selector"]
    alphabet = "".join(sorted(set(payload)))
    if len(alphabet) != 23:
        fail(f"alphabet size {len(alphabet)} != 23")

    objects = build_objects(built, alphabet)
    if len(objects["after_Z"]["indices"]) != 211:
        fail(
            f"after_Z size {len(objects['after_Z']['indices'])} != 211"
        )

    rank_streams = {
        obj: compute_rank_stream(objects[obj]["values"],
                                 objects[obj]["classes"])
        for obj in OBJECT_NAMES
    }

    controls = run_controls(
        objects, rank_streams, selector, alphabet, construction_ok
    )

    hits: list = []
    stream_reports = []
    gate_passes = 0
    scored = 0
    material_evaluations = 0
    valid_materials = 0
    address_checks = 0

    for obj in OBJECT_NAMES:
        for direction in DIRECTIONS:
            readings, oracle_reading = run_readings(
                obj, direction, rank_streams[obj], alphabet, hits
            )
            scored += len(readings)
            gate_passes += sum(
                1 for r in readings if r["gate_pass_scoring_half"]
            )
            material_evaluations += 1
            valid_materials += int(oracle_reading["valid_scalar"])
            address_checks += oracle_reading["checks"]
            stream_reports.append(
                {
                    "object": obj,
                    "direction": direction,
                    "rank_stream_length": len(rank_streams[obj]),
                    "rank_stream_sha256": sha256_hex(
                        bytes(v % 256 for v in rank_streams[obj])
                    ),
                    "readings": readings,
                    "oracle_reading": oracle_reading,
                }
            )

    if scored != DECLARED_COUNTS["scored_streams"]:
        fail(
            f"scored streams {scored} != declared "
            f"{DECLARED_COUNTS['scored_streams']}"
        )
    if material_evaluations != DECLARED_COUNTS[
        "oracle_material_evaluations"
    ]:
        fail(
            f"oracle material evaluations {material_evaluations} != "
            f"declared {DECLARED_COUNTS['oracle_material_evaluations']}"
        )

    executed_counts = {
        "objects": len(OBJECT_NAMES),
        "directions_per_object": len(DIRECTIONS),
        "object_directions": len(stream_reports),
        "readings_per_object_direction": (
            DECLARED_COUNTS["readings_per_object_direction"]
        ),
        "scored_streams": scored,
        "gate_evaluations": scored,
        "oracle_material_evaluations": material_evaluations,
        "gate_passes_scoring_half": gate_passes,
        "valid_scalar_materials": valid_materials,
        "address_target_comparisons": address_checks,
        "hits": len(hits),
    }

    summary = (
        f"J02 rank-stream: scored={scored}/"
        f"{DECLARED_COUNTS['scored_streams']} gate_passes={gate_passes} "
        f"oracle_materials={material_evaluations}/"
        f"{DECLARED_COUNTS['oracle_material_evaluations']} "
        f"valid={valid_materials} address_checks={address_checks} "
        f"hits={len(hits)} controls_pass={controls['all_pass']} "
        f"-> {OUT.relative_to(ROOT)}"
    )

    report = {
        "agent": "J02",
        "experiment": "081-order-as-carrier-2026-12-06",
        "script": (
            "experiments/081-order-as-carrier-2026-12-06/scripts/"
            "j02_rank_stream.py"
        ),
        "summary": summary,
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": executed_counts,
        "controls": controls,
        "hits": hits,
        "targets": list(TARGETS),
        "construction": {
            "source": (
                "payload/selector rebuilt in-script by build_inputs "
                "copied from 076 d02_order_statistics.py (square/decode "
                "from 069 bifid_audit.py; construction re-expresses "
                "070 probe.py inputs(), stdlib only) and verified for "
                "exact equality against experiments/"
                "072-prime-bit-selector-2026-10-14/order_report.json"
            ),
            "alphabet": alphabet,
            "alphabet_definition": (
                "sorted set of the 256 payload letters (23 letters); "
                "letter value = index in this alphabet"
            ),
            "objects": (
                "full256 = all 256 positions; after_Z = the 211 "
                "positions with source_pair (keep index) >= 49, "
                "original order/indices retained, never reset"
            ),
            "rank_stream": (
                "per class c in {B,C,D,E}: within-class positions in "
                "object order; order_c = within-class indices sorted "
                "by (letter value, index), stable ascending; each "
                "position's value = its rank (0-based) in order_c, "
                "mapped back to payload order"
            ),
            "class_sizes": controls["construction_verification"][
                "class_sizes"
            ],
        },
        "streams": stream_reports,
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
            "material": (
                "rank stream values as raw bytes (value mod 256 per "
                "position), one material per object per direction; "
                "derivation only if is_valid_scalar(material) (exactly "
                "32 bytes) -- these materials are 256/211 bytes, so "
                "no derivation is expected by construction"
            ),
            "max_address_target_comparisons_if_all_valid": 16,
        },
        "plaintext_gate_source": (
            "structured_score copied verbatim from "
            "experiments/077-restricted-decoder-2026-11-30/scripts/"
            "e02_direct_readings.py (itself copied verbatim from 076 "
            "d08_cosmic_combinations.py, itself from 075 "
            "c05_digitstream_positional.py, itself from 073 "
            "a09_controls.py; A09 plaintext gate, scoring half only)"
        ),
        "limitations": (
            "Word scoring is the A09 scoring half only; a reading "
            "counts only with an exact prize match or a "
            "control-verified sustained structured plaintext per the "
            "081 PROTOCOL acceptance gates (J09's planted-carrier "
            "recovery is the batch-level control gate for J01-J03 "
            "readings). The planted rank control is implemented "
            "exactly as pre-registered in agents/J02.md section 5, "
            "including the recorded counting argument: a literal "
            "BTCSEED-repeated text at all 256 positions is not a "
            "possible rank-mod-23 stream of any per-class permutation, "
            "so the control asserts exact machinery recovery plus "
            "exact word recovery at every non-saturated position, "
            "with the saturated count recorded in the report."
        ),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0 if controls["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
