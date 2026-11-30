"""E06 (Batch 005 / Experiment 077): class-restricted payload readings.

For each of the two CI-verified objects of the shared context
(order_report.json, experiments/072-prime-bit-selector-2026-10-14):

  full256 : payload[0:256] with its aligned selector[0:256]
  after_Z : the 211 positions after the sole Z in the payload
            (payload index of Z = 44; payload[45:256] / selector[45:256],
            aligned indices NOT reset)

two streams are built from the aligned selector classes {B, D} (the
signal-carrying selector classes per 076 D04):

  (A) REMOVED  -- payload letters at {B,D}-selector positions only, in
      order (the classes-only stream). Length = count of {B,D} in the
      object's selector slice (full256: 115; after_Z: 95).
  (B) REPLACED -- a stream of the object's FULL length (256 / 211)
      where {B,D} positions keep their payload letter and non-{B,D}
      positions are replaced by their aligned SELECTOR letter (C or E).
      Marker justification: the replacement marker is the aligned
      selector symbol itself, because it is the only marker object the
      primary data provides at those positions; no other marker is
      invented.

Readings per stream (2 objects x 2 streams = 4 streams):
  * direct plaintext gate (A09 structured scoring, copied verbatim
    below via 076 D08 / 075 C05 from 073 a09_controls.py);
  * LEAD-square Bifid DECODE at periods {7, 9, 91, full} (073 A05
    machinery, copied below), with the plaintext gate applied to each
    output;
  * oracle check of sha256(ASCII) of the direct stream and of each
    Bifid output, plus the ASCII bytes themselves as a material if a
    stream/output is exactly 32 bytes (none of the declared lengths
    115 / 95 / 256 / 211 is 32, so that branch is declared but not
    expected to fire).

Address derivation ONLY via the verified oracle
(experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py,
imported by file path; addresses_from_material, is_valid_scalar,
self_check). Targets, both serializations:
  1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe
  17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa
Exact hits go in hits[]; for non-hits only the sha256 of each derived
address is recorded (hashes/counts only).

Declared counts:
  streams              = 4   (2 objects x 2 stream kinds)
  bifid_outputs        = 16  (4 streams x 4 periods {7, 9, 91, full})
  gate_evaluations     = 20  (4 direct + 16 Bifid outputs)
  oracle_readings      = 20  (one per gate evaluation)
  oracle_materials_max = 20  (one sha256 material per reading; the
                              conditional ASCII-bytes material adds at
                              most one more per exactly-32 reading --
                              none declared, all lengths != 32)
  address_checks_max   = 80  (20 materials x 2 serializations x
                              2 targets; a material contributes checks
                              only if the oracle judges it a valid
                              scalar; executed count recorded separately)

Controls (exit 1 on ANY failure):
  * oracle self_check() must report all_pass;
  * Bifid round-trip on a planted string (A05 pattern):
    decode(encode(x)) == x and encode(decode(x)) == x for the LEAD
    square at every declared period {7, 9, 91, full};
  * stream (B) length must equal the object length (256 / 211) --
    asserted for both objects.

Note on scope overlap: stream (A) is the classes-only subsequence,
which is also in the scope assigned to E02 (direct readings) and E03
(Bifid readings) by the 077 PROTOCOL. It is assigned to E06 as well by
the PROTOCOL and is run here anyway, as the removed-vs-replaced
contrast requires it.

Deterministic (no timestamps, no randomness). Standard library only
in this script (numpy permitted but not needed); NO scipy / base58 /
coincurve and NO local EC implementation -- derivation is the oracle's
alone. Writes results/e06_class_restricted_report.json and prints a
one-line summary. Run only in CI.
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
OUT = EXP_DIR / "results" / "e06_class_restricted_report.json"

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

SIGNAL_CLASSES = frozenset("BD")  # signal-carrying selector classes (076 D04)
BASE_PERIODS = (7, 9, 91)  # len(BTCSEED), len(SHAKMODEST), LEAD/block91 (073 A05)

DECLARED_COUNTS = {
    "objects": 2,
    "streams": 4,
    "bifid_outputs": 16,
    "gate_evaluations": 20,
    "oracle_readings": 20,
    "oracle_materials_max": 20,
    "address_checks_max": 80,
}

# Expected stream lengths, declared before results (from the primary
# data: {B,D} counts in the aligned selector are 115 over full256 and
# 95 over the after-Z slice; stream (B) is full-length by construction).
EXPECTED_LENGTHS = {
    ("full256", "removed"): 115,
    ("full256", "replaced"): 256,
    ("after_Z", "removed"): 95,
    ("after_Z", "replaced"): 211,
}


def fail(msg: str) -> None:
    raise SystemExit(f"E06 FAIL: {msg}")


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
# experiments/076-order-signal-2026-11-29/scripts/d08_cosmic_combinations.py,
# which copied it verbatim from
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
# Bifid machinery -- copied from
# experiments/073-positional-decoder-2026-11-29/scripts/a05_bifid2.py
# (repo conventions: 069 bifid_audit.py square() + sal_bifid.py
# period-blocked decode; final partial block is its own block).
# Only the LEAD square is used, per the E06 assignment.
# ---------------------------------------------------------------------------

ALPHABET25 = "ABCDEFGHIKLMNOPQRSTUVWXYZ"  # 25 letters, J omitted (repo convention)
LEAD_KEY = "DBIFHCEGA"  # first-occurrence key of LEAD91 (073 A05)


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


LEAD_SQUARE = build_square(LEAD_KEY)

# ---------------------------------------------------------------------------
# Oracle readings -- oracle_verified ONLY. Materials per reading:
# sha256(ASCII) always; the ASCII bytes themselves iff exactly 32 bytes.
# Non-hit derived addresses are recorded as hashes only.
# ---------------------------------------------------------------------------


def oracle_reading(text: str, context: dict, hits: list) -> tuple:
    data = text.encode("ascii")
    materials = [("sha256_ascii", hashlib.sha256(data).digest())]
    if len(data) == 32:
        materials.append(("ascii_bytes", data))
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
                        dict(
                            context,
                            material_form=form,
                            material_sha256=sha256_hex(material),
                            address=addresses[serialization],
                            serialization=serialization,
                        )
                    )
        checks += reading["checks"]
        readings.append(reading)
    return readings, checks


# ---------------------------------------------------------------------------
# Stream construction
# ---------------------------------------------------------------------------


def build_objects(payload: str, selector: str) -> dict:
    if len(payload) != 256 or len(selector) != 256:
        fail("order_report payload/selector must both be 256")
    if payload.count("Z") != 1:
        fail("payload must contain exactly one Z (the sole-Z cut)")
    z_index = payload.index("Z")
    return {
        "full256": (payload, selector),
        "after_Z": (payload[z_index + 1:], selector[z_index + 1:]),
    }


def build_streams(obj_payload: str, obj_selector: str) -> dict:
    if len(obj_payload) != len(obj_selector):
        fail("object payload/selector slices are not aligned")
    removed = "".join(
        p for p, s in zip(obj_payload, obj_selector) if s in SIGNAL_CLASSES
    )
    # (B) REPLACED: {B,D} positions keep the payload letter; non-{B,D}
    # positions are replaced by their aligned SELECTOR letter (C or E)
    # -- the aligned selector symbol itself is the marker, the only
    # marker object the primary data provides at those positions.
    replaced = "".join(
        p if s in SIGNAL_CLASSES else s
        for p, s in zip(obj_payload, obj_selector)
    )
    return {"removed": removed, "replaced": replaced}


# ---------------------------------------------------------------------------
# Controls (any failure -> exit 1)
# ---------------------------------------------------------------------------


def run_controls(objects: dict, streams: dict) -> dict:
    controls: dict = {}

    # Oracle self-check (074 verified oracle, embedded vectors).
    self_check = ORACLE.self_check()
    controls["oracle_self_check"] = {
        "all_pass": bool(self_check.get("all_pass")),
    }

    # Bifid round-trip on a planted string (A05 pattern), LEAD square,
    # every declared period incl. full planted length.
    planted = ("THESEEDISPLANTEDBITCOIN" * 5)[:100]
    if set(planted) - set(ALPHABET25):
        fail("planted control string leaves the 25-letter Bifid alphabet")
    periods = list(BASE_PERIODS) + [len(planted)]
    rt_pass = 0
    for period in periods:
        ok = (
            bifid_decode(bifid_encode(planted, LEAD_SQUARE, period),
                         LEAD_SQUARE, period) == planted
            and bifid_encode(bifid_decode(planted, LEAD_SQUARE, period),
                             LEAD_SQUARE, period) == planted
        )
        rt_pass += int(ok)
    controls["bifid_roundtrip_planted"] = {
        "planted_length": len(planted),
        "planted_sha256": sha256_hex(planted.encode("ascii")),
        "square": "LEAD",
        "periods": periods,
        "passed": rt_pass,
        "total": len(periods),
        "pass": rt_pass == len(periods),
    }

    # Stream (B) length must equal the object length (256 / 211).
    length_checks = {}
    for name, (obj_payload, _sel) in objects.items():
        got = len(streams[name]["replaced"])
        length_checks[name] = {
            "object_length": len(obj_payload),
            "replaced_length": got,
            "pass": got == len(obj_payload),
        }
    controls["replaced_length_equals_object"] = length_checks

    controls["all_pass"] = bool(
        controls["oracle_self_check"]["all_pass"]
        and controls["bifid_roundtrip_planted"]["pass"]
        and all(c["pass"] for c in length_checks.values())
    )
    return controls


# ---------------------------------------------------------------------------
# Main scan
# ---------------------------------------------------------------------------


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    payload = report_doc["payload"]
    selector = report_doc["selector"]

    objects = build_objects(payload, selector)
    streams = {
        name: build_streams(obj_payload, obj_selector)
        for name, (obj_payload, obj_selector) in objects.items()
    }

    # Alphabet gate: declare, never silently map (073 A05 discipline).
    for name, kinds in streams.items():
        for kind, stream in kinds.items():
            bad = set(stream) - set(ALPHABET25)
            if bad:
                fail(f"{name}/{kind}: characters outside Bifid alphabet "
                     f"{sorted(bad)}")
            expected = EXPECTED_LENGTHS[(name, kind)]
            if len(stream) != expected:
                fail(f"{name}/{kind}: length {len(stream)} != declared "
                     f"{expected}")

    controls = run_controls(objects, streams)
    if not controls["all_pass"]:
        fail(f"controls failed: {json.dumps(controls)[:400]}")

    hits: list = []
    stream_records = []
    gate_passes = 0
    gate_evaluations = 0
    bifid_outputs = 0
    materials_executed = 0
    address_checks_executed = 0

    for obj_name in ("full256", "after_Z"):
        obj_payload, obj_selector = objects[obj_name]
        for kind in ("removed", "replaced"):
            stream = streams[obj_name][kind]
            context = {"object": obj_name, "stream": kind}

            # Direct reading: plaintext gate + oracle check.
            direct_gate = structured_score(stream)
            gate_evaluations += 1
            gate_passes += int(direct_gate["passes_scoring_half_only"])
            direct_readings, checks = oracle_reading(
                stream, dict(context, reading="direct"), hits
            )
            materials_executed += len(direct_readings)
            address_checks_executed += checks

            # LEAD-square Bifid decode at periods {7, 9, 91, full}.
            bifid_records = []
            for period in list(BASE_PERIODS) + [len(stream)]:
                output = bifid_decode(stream, LEAD_SQUARE, period)
                if len(output) != len(stream):
                    fail("Bifid decode changed the stream length")
                bifid_outputs += 1
                gate = structured_score(output)
                gate_evaluations += 1
                gate_passes += int(gate["passes_scoring_half_only"])
                readings, checks = oracle_reading(
                    output,
                    dict(context, reading="bifid_decode", period=period),
                    hits,
                )
                materials_executed += len(readings)
                address_checks_executed += checks
                bifid_records.append(
                    {
                        "period": period,
                        "period_is_full": period == len(stream),
                        "output_length": len(output),
                        "output_sha256": sha256_hex(
                            output.encode("ascii")
                        ),
                        "gate": gate,
                        "oracle_readings": readings,
                        "address_checks": checks,
                    }
                )

            stream_records.append(
                {
                    "object": obj_name,
                    "object_length": len(obj_payload),
                    "stream": kind,
                    "stream_length": len(stream),
                    "stream_sha256": sha256_hex(stream.encode("ascii")),
                    "signal_class_positions": sum(
                        1 for s in obj_selector if s in SIGNAL_CLASSES
                    ),
                    "direct": {
                        "gate": direct_gate,
                        "oracle_readings": direct_readings,
                        "address_checks": sum(
                            r["checks"] for r in direct_readings
                        ),
                    },
                    "bifid_decode_lead": bifid_records,
                }
            )

    executed_counts = {
        "objects": len(objects),
        "streams": len(stream_records),
        "bifid_outputs": bifid_outputs,
        "gate_evaluations": gate_evaluations,
        "oracle_readings": gate_evaluations,
        "oracle_materials": materials_executed,
        "address_checks": address_checks_executed,
    }

    report = {
        "agent": "E06",
        "experiment": "077-restricted-decoder-2026-11-30",
        "script": "experiments/077-restricted-decoder-2026-11-30/scripts/"
                  "e06_class_restricted.py",
        "summary": {
            "assignment": "Class-restricted payload: {B,D}-selector "
                          "positions removed vs replaced by the aligned "
                          "selector marker; direct + LEAD Bifid readings",
            "streams": len(stream_records),
            "gate_evaluations": gate_evaluations,
            "gate_passes_scoring_half": gate_passes,
            "address_checks_executed": address_checks_executed,
            "hits": len(hits),
            "controls_all_pass": controls["all_pass"],
        },
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": executed_counts,
        "controls": controls,
        "hits": hits,
        "streams": stream_records,
        "targets": list(TARGETS),
        "construction": {
            "source": "experiments/072-prime-bit-selector-2026-10-14/"
                      "order_report.json (payload + aligned selector)",
            "objects": "full256 = all 256 positions; after_Z = the 211 "
                       "positions after the sole Z (payload index 44; "
                       "aligned slices payload[45:256]/selector[45:256])",
            "signal_classes": "selector symbols B and D (076 D04)",
            "stream_removed": "payload letters at {B,D}-selector "
                              "positions only, in order (classes-only "
                              "stream)",
            "stream_replaced": "full object length; {B,D} positions "
                               "keep their payload letter, non-{B,D} "
                               "positions are replaced by their aligned "
                               "selector letter (C or E)",
            "marker_justification": "The replacement marker is the "
                                    "aligned selector symbol itself: it "
                                    "is the only marker object the "
                                    "primary data provides at those "
                                    "positions; no other marker is "
                                    "invented.",
            "scope_overlap_note": "Stream (A) removed is the "
                                  "classes-only subsequence, also in "
                                  "the scope of E02 (direct readings) "
                                  "and E03 (Bifid readings); the 077 "
                                  "PROTOCOL assigns it to E06 as well "
                                  "and it is run here anyway.",
        },
        "bifid": {
            "square": "LEAD",
            "square_key": LEAD_KEY,
            "square_rows": [LEAD_SQUARE[i:i + 5] for i in range(0, 25, 5)],
            "direction": "decode only (per assignment)",
            "periods": "7, 9, 91, full stream length",
            "machinery_source": "experiments/073-positional-decoder-"
                                "2026-11-29/scripts/a05_bifid2.py",
        },
        "oracle": {
            "module": "experiments/074-oracle-recheck-2026-11-29/scripts/"
                      "oracle_verified.py",
            "import": "by file path (importlib); no fallback, no local EC",
            "functions_used": [
                "is_valid_scalar",
                "addresses_from_material",
                "self_check",
            ],
            "materials": "sha256(ASCII) of the direct stream and of "
                         "each Bifid output, plus the ASCII bytes "
                         "themselves iff exactly 32 bytes",
            "derived_addresses_recorded_as": "sha256 hashes only",
        },
        "plaintext_gate_source": (
            "structured_score copied verbatim from "
            "experiments/076-order-signal-2026-11-29/scripts/"
            "d08_cosmic_combinations.py (via 075 c05 from 073 "
            "a09_controls.py; coverage >= 0.65 over >= 128 scored A-Z "
            "chars, no char > 25%; scoring half only)"
        ),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")

    print(
        "E06 class-restricted: streams={streams}/{decl} gates={gates} "
        "gate_passes={passes} bifid={bifid} address_checks={checks} "
        "hits={hits} controls_pass={ctrl} -> {path}".format(
            streams=len(stream_records),
            decl=DECLARED_COUNTS["streams"],
            gates=gate_evaluations,
            passes=gate_passes,
            bifid=bifid_outputs,
            checks=address_checks_executed,
            hits=len(hits),
            ctrl=controls["all_pass"],
            path=OUT.relative_to(ROOT),
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
