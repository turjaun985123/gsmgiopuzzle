"""J08 (Batch 009 / Experiment 081): permutation applied.

Applies the within-class sorting permutation of an object -- gather
form, inverse (scatter) form, and the descending variant -- to
strings aligned with the object, and reads the outputs. All
definitions are pre-registered in agents/J08.md (binding), including
the honest dimensional restriction: the selector-string targets are
identity under any within-class permutation (every letter at a class
position IS the class symbol), and the self-permutation targets
(LEAD91, BTCSEED7+block91) are identity by construction (each
self-class holds copies of a single letter; all other characters are
fixed points). Both families are computed by the general formulas
anyway, with no shortcut, and recorded with identity flags.

Canonical definitions (agents/J08.md):
  payload = 256 letters (23-letter alphabet), aligned selector
  B/C/D/E, from D02's construction. full256 = all positions;
  after_Z = 211 positions with source_pair >= 49 (original
  order/indices).
  Per class c of an object: order_c = within-class indices sorted by
  (letter value, index) (ascending, stable); order_c_desc = indices
  sorted by (letter value DESC, index asc). Within-class index =
  ordinal of the position inside its class (class positions listed
  in object order); tie-break by index ascending gives the same order
  as tie-break by original index.
  GATHER: output_class_letter[k] = S_class_letter[order_c[k]].
  INVERSE: scatter -- output_class_letter[order_c[k]] =
  S_class_letter[k]. Descending application: gather by order_c_desc.
  SELF-PERMUTATION (strings without a payload selector): a
  character's class is its own letter if it is one of B/C/D/E,
  otherwise the character is a FIXED POINT (never moved); the
  sorting key is the string's own letters; gather/inverse/descending
  by the same formulas within each self-class.
  LEAD91 = compact[:91].upper() from the primary page;
  BTCSEED7+block91 = decoded[0:98] of the D02 Bifid decode (asserted
  to start with BTCSEED and len(decoded) == 570).

Applications (18 outputs):
  full256 {gather, inverse, descending} x {payload, selector} = 6
  after_Z {gather, inverse, descending} x {payload, selector} = 6
  self    {gather, inverse, descending} x {LEAD91, block91}    = 6

Word scoring: A09-pattern structured_score copied verbatim from
experiments/077-restricted-decoder-2026-11-30/scripts/
e02_direct_readings.py (coverage >= 0.65 over >= 128 scored A-Z
chars, no char > 25%; scoring half only). Gate-grade only for the
12 long outputs (256/211 chars); the 6 short outputs (91/98) are
recorded scores only.

Oracle checks: the 12 long outputs as byte materials (ascii bytes
of the output string) via experiments/074-oracle-recheck-2026-11-29/
scripts/oracle_verified.py ONLY (imported by file path; sys.path
built from __file__). E02 discipline: a material is passed to
addresses_from_material only if is_valid_scalar(material) (exactly
32 bytes, 0 < k < N); 256/211-byte materials are recorded with
valid_scalar=False and no derivation is attempted. Exact target
matches (both serializations x both targets
1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe /
17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa) go in hits[].

Controls (controls.all_pass; exit 1 on any failure):
  (a) construction verification (payload/selector equality vs
      order_report.json; decoded header/length asserts);
  (b) known-answer: gather then inverse on the real payload returns
      the payload EXACTLY, per object; descending gather then its
      own inverse-scatter returns the original, per object;
  (c) sortedness: full256 gather on the payload yields within-class
      ascending-sorted letters per class (asserted in-script);
  (d) self-permutation fixed-point fixture "BXCDEB" (hand-computed
      in agents/J08.md before coding): all three forms == "BXCDEB";
  plus oracle self_check() and the planted plaintext-gate control
  (E02 pattern).

Deterministic; standard library only (numpy permitted, not needed).
Candidate secrets: hashes/counts only -- no output string is
recorded. No network. Run only in CI.

Writes results/j08_permutation_applied_report.json and prints
exactly one summary line.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/081-...
OUT = EXP_DIR / "results" / "j08_permutation_applied_report.json"

ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
PRIMARY_PAGE = ROOT / "raw/web/live/salphaseion/response.bin"
ORACLE_DIR = (
    ROOT / "experiments/074-oracle-recheck-2026-11-29" / "scripts"
)

TARGETS = (
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
)

CLASSES = ("B", "C", "D", "E")
FORMS = ("gather", "inverse", "descending")

DECLARED_COUNTS = {
    "outputs": 18,
    "full256_outputs": 6,
    "after_z_outputs": 6,
    "self_outputs": 6,
    "word_score_evaluations": 18,
    "gate_grade_outputs": 12,
    "recorded_only_outputs": 6,
    "oracle_material_evaluations": 12,
    "targets": 2,
    "serializations": 2,
    "max_address_target_comparisons": 48,
}

# Planted English control sentence for the plaintext gate (141 scored
# letters; gate vocabulary only) -- copied verbatim from
# experiments/077-restricted-decoder-2026-11-30/scripts/
# e02_direct_readings.py.
CONTROL_SENTENCE = (
    "THE FIRST MAN WILL TAKE THE LETTER AND WRITE THE ANSWER AND THE "
    "QUESTION ABOUT THE WATER AND THE EARTH UNDER THE LIGHT AND THE "
    "MOUNTAIN AND THE RIVER AND THE SEA AND THE STORY"
)

# Self-permutation fixture, hand-computed in agents/J08.md BEFORE
# coding: all three self forms return the fixture unchanged; the X
# at position 1 is a fixed point.
FIXTURE = "BXCDEB"
FIXTURE_EXPECTED = "BXCDEB"


def fail(msg: str) -> None:
    raise SystemExit(f"J08 FAIL: {msg}")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# Verified oracle -- the ONLY permitted derivation path. Imported by
# file path: the oracle's directory is placed on sys.path from
# __file__ (never from the cwd) and the module is bound under the
# alias oracle_verified (module-alias pattern).
# ---------------------------------------------------------------------------

sys.path.insert(0, str(ORACLE_DIR))
import oracle_verified as ORACLE  # noqa: E402

for _name in ("is_valid_scalar", "addresses_from_material", "self_check"):
    if not callable(getattr(ORACLE, _name, None)):
        fail(f"oracle_verified lacks callable {_name}")


# ---------------------------------------------------------------------------
# Input construction -- copied from
# experiments/076-order-signal-2026-11-29/scripts/d02_order_statistics.py
# (build_inputs; square()/decode() copied verbatim there from
# experiments/069-prime-balance-2026-10-13/bifid_audit.py, and the
# construction is a stdlib re-expression of
# experiments/070-binary-partitions-2026-10-13/probe.py inputs()).
# J08's copy additionally returns the already-computed lead/decoded
# values from the same steps (needed for the self-permutation
# targets); no construction step is changed.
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
        payload=payload,
        selector=selector,
        keep=keep,
        lead91=lead,
        decoded=decoded,
    )


# ---------------------------------------------------------------------------
# Structured-plaintext scorer -- copied verbatim from
# experiments/077-restricted-decoder-2026-11-30/scripts/
# e02_direct_readings.py (which copied it verbatim from
# experiments/076-order-signal-2026-11-29/scripts/
# d08_cosmic_combinations.py, itself from 075 c05, itself from
# 073 a09_controls.py; COMMON_WORDS / STRUCTURED_* / structured_score;
# A09 plaintext gate, scoring half only).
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
# Permutation machinery (definitions in agents/J08.md).
#
# An orders structure maps each class c to a record with:
#   positions   -- the class positions in the string, in string order
#   order       -- within-class indices sorted by (letter value, index)
#                  ascending (stable), as class ordinals
#   order_desc  -- within-class indices sorted by (letter value DESC,
#                  index asc), as class ordinals
# The sorting "letter" is always the OBJECT's own letter at that
# position (payload letters for payload objects; the string's own
# letters for self-permutation), never the target string S's letters,
# unless the object and S coincide.
# ---------------------------------------------------------------------------


def build_orders(positions_by_class: dict, sort_letters: str,
                 value_of) -> dict:
    """Compute order / order_desc per class.

    positions_by_class[c] = positions of class c in string order;
    sort_letters = the string whose letters define the sort keys at
    those positions; value_of = letter -> sortable value.
    """
    orders = {}
    for c, positions in positions_by_class.items():
        ordinals = list(range(len(positions)))
        order = sorted(
            ordinals,
            key=lambda t: (value_of(sort_letters[positions[t]]), positions[t]),
        )
        order_desc = sorted(
            ordinals,
            key=lambda t: (-value_of(sort_letters[positions[t]]), positions[t]),
        )
        orders[c] = {
            "positions": positions,
            "order": order,
            "order_desc": order_desc,
        }
    return orders


def apply_gather(s: str, orders: dict, order_key: str) -> str:
    """output_class_letter[k] = S_class_letter[order[k]] per class."""
    out = list(s)
    for record in orders.values():
        positions = record["positions"]
        order = record[order_key]
        class_letters = [s[p] for p in positions]
        for k, pos in enumerate(positions):
            out[pos] = class_letters[order[k]]
    return "".join(out)


def apply_scatter(s: str, orders: dict, order_key: str) -> str:
    """output_class_letter[order[k]] = S_class_letter[k] per class
    (the inverse application of the gather by the same order)."""
    out = list(s)
    for record in orders.values():
        positions = record["positions"]
        order = record[order_key]
        class_letters = [s[p] for p in positions]
        new_letters = [None] * len(positions)
        for k in range(len(positions)):
            new_letters[order[k]] = class_letters[k]
        for k, pos in enumerate(positions):
            out[pos] = new_letters[k]
    return "".join(out)


def apply_form(s: str, orders: dict, form: str) -> str:
    if form == "gather":
        return apply_gather(s, orders, "order")
    if form == "inverse":
        return apply_scatter(s, orders, "order")
    if form == "descending":
        return apply_gather(s, orders, "order_desc")
    fail(f"unknown form {form!r}")


def object_orders(letters: str, selector: str, value_of) -> dict:
    """Orders for a payload object: classes from the aligned selector,
    sort keys from the object's payload letters."""
    positions_by_class = {
        c: [i for i, sym in enumerate(selector) if sym == c]
        for c in CLASSES
    }
    return build_orders(positions_by_class, letters, value_of)


def self_orders(s: str) -> dict:
    """Orders for the self-permutation rule: a character's class is
    its own letter if in B/C/D/E, otherwise it is a fixed point (it
    appears in no class and is never moved); sort keys are the
    string's own letters (ordinal value)."""
    positions_by_class = {
        c: [i for i, ch in enumerate(s) if ch == c] for c in CLASSES
    }
    return build_orders(positions_by_class, s, lambda ch: ord(ch))


# ---------------------------------------------------------------------------
# Oracle reading for one long output (E02 pattern): the output's
# ascii bytes as the byte material; derivation only if the oracle
# accepts it as a valid scalar.
# ---------------------------------------------------------------------------


def oracle_reading(output_text: str, output_id: str, hits: list) -> dict:
    material = output_text.encode("ascii")
    reading = {
        "material_form": "output_ascii_bytes",
        "material_length": len(material),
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
                        "output": output_id,
                        "material_form": "output_ascii_bytes",
                        "address": addresses[serialization],
                        "serialization": serialization,
                    }
                )
    return reading


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    expected_payload = report_doc["payload"]
    expected_selector = report_doc["selector"]

    built = build_inputs()
    payload = built["payload"]
    selector = built["selector"]
    keep = built["keep"]
    lead91 = built["lead91"]
    decoded = built["decoded"]
    block91 = decoded[0:98]

    alphabet = "".join(sorted(set(payload)))
    value_of = {ch: i for i, ch in enumerate(alphabet)}.__getitem__

    # Objects: full256 = all positions; after_Z = positions with
    # source_pair >= 49, original order/indices retained.
    object_indices = {
        "full256": list(range(256)),
        "after_Z": [i for i in range(256) if keep[i] >= 49],
    }
    objects = {}
    for name, indices in object_indices.items():
        obj_letters = "".join(payload[i] for i in indices)
        obj_selector = "".join(selector[i] for i in indices)
        objects[name] = {
            "indices": indices,
            "letters": obj_letters,
            "selector": obj_selector,
            "orders": object_orders(obj_letters, obj_selector, value_of),
        }

    self_targets = {
        "LEAD91": lead91,
        "BTCSEED7_plus_block91": block91,
    }
    self_orders_by_target = {
        name: self_orders(text) for name, text in self_targets.items()
    }

    # ---- Controls -----------------------------------------------------
    controls: dict = {}

    # (a) Construction verification.
    construction_passed = bool(
        payload == expected_payload
        and selector == expected_selector
        and decoded.startswith("BTCSEED")
        and len(decoded) == 570
        and len(lead91) == 91
        and len(block91) == 98
        and block91.startswith("BTCSEED")
        and len(objects["full256"]["letters"]) == 256
        and len(objects["after_Z"]["letters"]) == 211
        and len(alphabet) == 23
    )
    controls["construction_verification"] = {
        "payload_matches_order_report": bool(payload == expected_payload),
        "selector_matches_order_report": bool(selector == expected_selector),
        "decoded_starts_with_btcseed": bool(decoded.startswith("BTCSEED")),
        "decoded_length": len(decoded),
        "decoded_length_expected": 570,
        "lead91_length": len(lead91),
        "block91_length": len(block91),
        "block91_starts_with_btcseed": bool(block91.startswith("BTCSEED")),
        "full256_size": len(objects["full256"]["letters"]),
        "after_z_size": len(objects["after_Z"]["letters"]),
        "alphabet_size": len(alphabet),
        "passed": construction_passed,
    }

    # (b) Known-answer: gather then inverse returns the payload
    # EXACTLY, per object; descending then its own inverse-scatter
    # returns the original, per object.
    known_answer = {}
    known_answer_passed = True
    for name, obj in objects.items():
        gathered = apply_gather(obj["letters"], obj["orders"], "order")
        roundtrip = apply_scatter(gathered, obj["orders"], "order")
        desc = apply_gather(obj["letters"], obj["orders"], "order_desc")
        desc_roundtrip = apply_scatter(desc, obj["orders"], "order_desc")
        entry_passed = bool(
            roundtrip == obj["letters"] and desc_roundtrip == obj["letters"]
        )
        known_answer_passed = known_answer_passed and entry_passed
        known_answer[name] = {
            "gather_then_inverse_equals_payload": bool(
                roundtrip == obj["letters"]
            ),
            "descending_then_inverse_scatter_equals_payload": bool(
                desc_roundtrip == obj["letters"]
            ),
            "passed": entry_passed,
        }
    controls["known_answer_gather_inverse"] = {
        "per_object": known_answer,
        "passed": bool(known_answer_passed),
    }

    # (c) Sortedness: full256 gather on the payload yields within-class
    # ascending-sorted letters per class (asserted here in-script).
    full = objects["full256"]
    full_gathered = apply_gather(full["letters"], full["orders"], "order")
    sortedness = {}
    sortedness_passed = True
    for c in CLASSES:
        positions = full["orders"][c]["positions"]
        original_class = [full["letters"][p] for p in positions]
        gathered_class = [full_gathered[p] for p in positions]
        expected_sorted = sorted(original_class, key=value_of)
        class_passed = bool(gathered_class == expected_sorted)
        sortedness_passed = sortedness_passed and class_passed
        sortedness[c] = {
            "class_size": len(positions),
            "gathered_equals_ascending_sorted": class_passed,
            "passed": class_passed,
        }
    assert sortedness_passed, (
        "J08 control (c) failed: full256 gather of the payload is not "
        "within-class ascending-sorted"
    )
    controls["sortedness_full256_gather"] = {
        "per_class": sortedness,
        "passed": bool(sortedness_passed),
    }

    # (d) Self-permutation fixed-point fixture (hand-computed in
    # agents/J08.md before coding).
    fixture_orders = self_orders(FIXTURE)
    fixture_results = {
        form: apply_form(FIXTURE, fixture_orders, form) for form in FORMS
    }
    fixture_passed = bool(
        all(result == FIXTURE_EXPECTED for result in fixture_results.values())
        and fixture_results["gather"][1] == "X"
    )
    controls["self_permutation_fixture"] = {
        "fixture_length": len(FIXTURE),
        "fixture_sha256": sha256_hex(FIXTURE.encode("ascii")),
        "expected_sha256": sha256_hex(FIXTURE_EXPECTED.encode("ascii")),
        "all_forms_equal_expected": bool(
            all(
                result == FIXTURE_EXPECTED
                for result in fixture_results.values()
            )
        ),
        "fixed_point_position_1_holds_x": bool(
            fixture_results["gather"][1] == "X"
        ),
        "passed": fixture_passed,
    }

    # Oracle self-check (E02 pattern).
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

    # Planted plaintext-gate control (E02 pattern).
    control_score = structured_score(CONTROL_SENTENCE)
    controls["planted_plaintext_gate"] = {
        "sentence_scored_length": control_score["scored_length"],
        "sentence_sha256": sha256_hex(CONTROL_SENTENCE.encode("ascii")),
        "structured_score": control_score,
        "passed": bool(control_score["passes_scoring_half_only"]),
    }

    controls["all_pass"] = bool(
        controls["construction_verification"]["passed"]
        and controls["known_answer_gather_inverse"]["passed"]
        and controls["sortedness_full256_gather"]["passed"]
        and controls["self_permutation_fixture"]["passed"]
        and controls["oracle_self_check"]["passed"]
        and controls["planted_plaintext_gate"]["passed"]
    )

    # ---- Applications (18 outputs) ------------------------------------
    outputs: list = []
    hits: list = []
    gate_passes = 0
    material_evaluations = 0
    valid_materials = 0
    address_checks_executed = 0

    def record_output(output_id, family, obj_name, form, target_name,
                      target_text, output_text, gate_grade):
        nonlocal gate_passes, material_evaluations
        nonlocal valid_materials, address_checks_executed
        score = structured_score(output_text)
        if score["passes_scoring_half_only"]:
            gate_passes += 1
        entry = {
            "output": output_id,
            "family": family,
            "object": obj_name,
            "form": form,
            "target": target_name,
            "length": len(output_text),
            "output_sha256": sha256_hex(output_text.encode("ascii")),
            "is_identity_to_target": bool(output_text == target_text),
            "gate_grade": bool(gate_grade),
            "structured_score": score,
            "gate_pass_scoring_half": bool(
                score["passes_scoring_half_only"]
            ),
            "oracle_reading": None,
        }
        if gate_grade:
            reading = oracle_reading(output_text, output_id, hits)
            material_evaluations += 1
            valid_materials += int(reading["valid_scalar"])
            address_checks_executed += reading["checks"]
            entry["oracle_reading"] = reading
        outputs.append(entry)

    for obj_name in ("full256", "after_Z"):
        obj = objects[obj_name]
        for target_name, target_text in (
            ("payload_letters", obj["letters"]),
            ("selector_string", obj["selector"]),
        ):
            for form in FORMS:
                output_text = apply_form(target_text, obj["orders"], form)
                record_output(
                    f"{obj_name}|{form}|{target_name}",
                    "payload_object",
                    obj_name,
                    form,
                    target_name,
                    target_text,
                    output_text,
                    gate_grade=True,
                )

    for target_name, target_text in self_targets.items():
        orders = self_orders_by_target[target_name]
        for form in FORMS:
            output_text = apply_form(target_text, orders, form)
            record_output(
                f"self|{form}|{target_name}",
                "self_permutation",
                None,
                form,
                target_name,
                target_text,
                output_text,
                gate_grade=False,
            )

    if len(outputs) != DECLARED_COUNTS["outputs"]:
        fail(f"outputs {len(outputs)} != declared {DECLARED_COUNTS['outputs']}")
    if material_evaluations != DECLARED_COUNTS["oracle_material_evaluations"]:
        fail(
            f"oracle material evaluations {material_evaluations} != "
            f"declared {DECLARED_COUNTS['oracle_material_evaluations']}"
        )

    executed_counts = {
        "outputs": len(outputs),
        "full256_outputs": sum(
            1 for o in outputs if o["object"] == "full256"
        ),
        "after_z_outputs": sum(
            1 for o in outputs if o["object"] == "after_Z"
        ),
        "self_outputs": sum(
            1 for o in outputs if o["family"] == "self_permutation"
        ),
        "word_score_evaluations": len(outputs),
        "gate_grade_outputs": sum(1 for o in outputs if o["gate_grade"]),
        "recorded_only_outputs": sum(
            1 for o in outputs if not o["gate_grade"]
        ),
        "oracle_material_evaluations": material_evaluations,
        "targets": len(TARGETS),
        "serializations": 2,
        "valid_scalar_materials": valid_materials,
        "address_target_comparisons": address_checks_executed,
        "gate_passes_scoring_half": gate_passes,
        "identity_outputs": sum(
            1 for o in outputs if o["is_identity_to_target"]
        ),
        "hits": len(hits),
    }

    summary = (
        f"J08 permutation-applied: outputs={len(outputs)}/"
        f"{DECLARED_COUNTS['outputs']} gate_passes={gate_passes} "
        f"identity_outputs={executed_counts['identity_outputs']} "
        f"oracle_materials={material_evaluations}/"
        f"{DECLARED_COUNTS['oracle_material_evaluations']} "
        f"valid={valid_materials} "
        f"address_checks={address_checks_executed} hits={len(hits)} "
        f"controls_pass={controls['all_pass']} "
        f"-> {OUT.relative_to(ROOT)}"
    )

    report = {
        "agent": "J08",
        "experiment": "081-order-as-carrier-2026-12-06",
        "script": "experiments/081-order-as-carrier-2026-12-06/scripts/"
                  "j08_permutation_applied.py",
        "summary": summary,
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": executed_counts,
        "controls": controls,
        "hits": hits,
        "targets": list(TARGETS),
        "outputs": outputs,
        "definitions": {
            "order_c": "within-class indices sorted by (letter value, "
                       "index) ascending, stable; within-class index = "
                       "ordinal of the position inside its class (class "
                       "positions in object order, original indices "
                       "never reset); letter value = index in the "
                       "sorted 23-letter payload alphabet",
            "order_c_desc": "within-class indices sorted by (letter "
                            "value DESC, index asc)",
            "gather": "output_class_letter[k] = "
                      "S_class_letter[order_c[k]]",
            "inverse": "scatter: output_class_letter[order_c[k]] = "
                       "S_class_letter[k]",
            "descending": "gather by order_c_desc",
            "self_permutation": "a character's class is its own letter "
                                "if it is one of B/C/D/E, otherwise the "
                                "character is a fixed point (never "
                                "moved); sorting key is the string's "
                                "own letters; gather/inverse/descending "
                                "by the same formulas within each "
                                "self-class",
            "objects": "full256 = all 256 positions; after_Z = 211 "
                       "positions with source_pair >= 49 (original "
                       "order/indices)",
            "self_targets": "LEAD91 = compact[:91].upper() from the "
                            "primary page; BTCSEED7_plus_block91 = "
                            "decoded[0:98] of the D02 Bifid decode",
        },
        "construction": {
            "source": "payload/selector/keep/lead/decoded rebuilt "
                      "in-script from raw/web/live/salphaseion/"
                      "response.bin; build_inputs copied from "
                      "experiments/076-order-signal-2026-11-29/"
                      "scripts/d02_order_statistics.py (square/decode "
                      "from 069 bifid_audit.py; stdlib re-expression "
                      "of 070 probe.py inputs())",
            "verification": "rebuilt payload/selector checked for "
                            "exact string equality against "
                            "experiments/072-prime-bit-selector-"
                            "2026-10-14/order_report.json "
                            "(control (a))",
            "alphabet": alphabet,
            "object_sizes": {
                name: len(obj["letters"]) for name, obj in objects.items()
            },
            "class_sizes": {
                name: {
                    c: len(obj["orders"][c]["positions"]) for c in CLASSES
                }
                for name, obj in objects.items()
            },
        },
        "oracle": {
            "module": "experiments/074-oracle-recheck-2026-11-29/scripts/"
                      "oracle_verified.py",
            "import": "by file path (sys.path built from __file__); "
                      "module alias oracle_verified; no fallback, "
                      "no local EC",
            "functions_used": [
                "is_valid_scalar",
                "addresses_from_material",
                "self_check",
            ],
            "material": "ascii bytes of each long output string; "
                        "passed to addresses_from_material only if "
                        "is_valid_scalar (exactly 32 bytes, "
                        "0 < k < N) -- 256/211-byte materials cannot "
                        "be valid scalars and are recorded with "
                        "valid_scalar=False (E02/J01 discipline)",
        },
        "plaintext_gate_source": (
            "structured_score copied verbatim from "
            "experiments/077-restricted-decoder-2026-11-30/scripts/"
            "e02_direct_readings.py (itself from 076 d08, 075 c05, "
            "073 a09; A09 plaintext gate, scoring half only)"
        ),
        "limitations": (
            "Dimensional restriction (pre-registered in agents/J08.md): "
            "the selector-string outputs are identity by construction "
            "(every letter at a class position is the class symbol), "
            "and the self-permutation outputs are identity by "
            "construction (each self-class holds copies of a single "
            "letter and all other characters are fixed points); the "
            "self-permutation rule is NOT the payload permutation. "
            "The non-degenerate readings are the payload targets. "
            "Short outputs (91/98 chars) are below the gate's 128-char "
            "minimum: scores recorded only. The oracle materials are "
            "256/211 bytes and therefore never valid scalars; their "
            "evaluations record that fact and derive nothing."
        ),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0 if controls["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
