"""D08 (Batch 004 / Experiment 076): Cosmic combination probes.

Loads the 1327-byte Cosmic payload
(experiments/004-cosmic/cosmic_decrypted.bin; C03, Experiment 075:
sha256 4f7a1e4efe4bf6c5581e32505c019657cb7b030e90232d33f011aca6a5e9c081)
and combines ONLY its own halves at POSITION 0:

  first_half  = payload[0:663]    (663 bytes)
  second_half = payload[663:1327] (664 bytes)

NO external operand is used. The Chain-4 operand / plaintext could not
be anchored in primary bytes in this repo: the Chain-4 plaintext exists
only as records (discoveries.md, evidence.md CLM-009; bytes in an
ephemeral /tmp path, not in-repo), its 30-byte operand is cited only as
truncated hex, and the documented-only Chain-4 mystery blob is excluded
by the 076 PROTOCOL. Per the D08 assignment, only the payload's
half-split self-combinations are therefore tested, and that limitation
is stated explicitly in agents/D08.md and in the JSON report.

Declared design (identical in agents/D08.md):

  operands_declared   = 3   (cosmic_payload_full, first_half, second_half)
  ordered pairings    = 2   (first_half x second_half,
                             second_half x first_half -- both directions
                             because SUB is not symmetric)
  ops                 = 3   (add mod 256, sub mod 256, xor; position 0
                             only; unequal lengths truncate to the
                             shorter length, 663, no wrapping)
  combinations_tested = 2 x 3 = 6
  outputs_scored      = 6   (one structured-plaintext gate evaluation
                             per combination output)
  address_checks      = 72 declared maximum: per output (all outputs
                        are 663 bytes, >= 32) 3 materials
                        (sha256(output), first-32 bytes, last-32 bytes)
                        x 2 serializations x 2 targets = 12;
                        6 outputs x 12 = 72. A material contributes
                        checks only if it is a valid secp256k1 scalar
                        per the verified oracle; the executed count is
                        recorded separately.

Gates per output:
  * plaintext gate = the repo's structured-plaintext scoring, copied
    verbatim from
    experiments/075-digitstream-blobs-2026-11-29/scripts/
    c05_digitstream_positional.py (which copied it verbatim from
    experiments/073-positional-decoder-2026-11-29/scripts/
    a09_controls.py; coverage >= 0.65 over >= 128 scored A-Z chars,
    no char > 25%). This probe records the scoring half only.
  * prize gate = for every output of length >= 32, the materials
    sha256(output), output[:32] and output[-32:] are checked ONLY via
    oracle_verified.py (074), imported by file path
    (addresses_from_material; both serializations x both targets
    1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe /
    17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa). Exact hits go in hits[];
    for non-hits only the sha256 of each derived address is recorded.
    This probe contains NO local EC implementation and NO fallback
    derivation; if the oracle cannot be imported it fails loudly.

Positive control (C09 discipline): synthetic P and Q are constructed
in-script with P XOR Q equal to a known gate-passing plaintext (the
C09-style 256-char synthetic plaintext: the word ANOTHER repeated and
truncated to exactly 256 chars); this probe's own XOR combination
procedure must recover it exactly and the gate must pass. If the
positive control fails, the run is inconclusive and exits 1.
Otherwise the probe records and exits 0 (record, never assert).

Writes results/d08_cosmic_combinations_report.json and prints a
one-line summary. Deterministic (no timestamps, no randomness).
Candidate material: hashes/counts only. No network. Run only in CI.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/076-...
OUT = EXP_DIR / "results" / "d08_cosmic_combinations_report.json"

PAYLOAD_PATH = ROOT / "experiments/004-cosmic/cosmic_decrypted.bin"
PAYLOAD_CITATION = "experiments/004-cosmic/cosmic_decrypted.bin"
# Recorded by C03 (Experiment 075) from the same file; used only as a
# recorded cross-reference, never asserted.
PAYLOAD_SHA256_C03 = (
    "4f7a1e4efe4bf6c5581e32505c019657cb7b030e90232d33f011aca6a5e9c081"
)
PAYLOAD_LENGTH = 1327
FIRST_HALF = (0, 663)      # payload[0:663], 663 bytes
SECOND_HALF = (663, 1327)  # payload[663:1327], 664 bytes

ORACLE_PATH = (
    ROOT
    / "experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py"
)

TARGETS = (
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
)
CONTROL_ADDRESSES = {
    True: "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH",  # compressed
    False: "1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm",  # uncompressed
}

OP_NAMES = ("add", "sub", "xor")
# Ordered pairings (left, right); both directions because SUB differs.
PAIRINGS = (
    ("first_half", "second_half"),
    ("second_half", "first_half"),
)

DECLARED_COUNTS = {
    "operands_declared": 3,
    "combinations_tested": 6,
    "outputs_scored": 6,
    "address_checks": 72,
}


def fail(msg: str) -> None:
    raise SystemExit(f"D08 FAIL: {msg}")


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
    for name in ("is_valid_scalar", "addresses_from_material", "address_from_scalar"):
        if not callable(getattr(module, name, None)):
            fail(f"oracle_verified lacks callable {name}")
    return module


ORACLE = load_oracle()

# ---------------------------------------------------------------------------
# Structured-plaintext scorer -- copied verbatim from
# experiments/075-digitstream-blobs-2026-11-29/scripts/
# c05_digitstream_positional.py, which copied it verbatim from
# experiments/073-positional-decoder-2026-11-29/scripts/a09_controls.py
# (COMMON_WORDS / STRUCTURED_* / structured_score; A09.md section (d)).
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
# Combination operations -- position 0 only; unequal lengths truncate to
# the shorter length (recorded per combination); no wrapping.
# ---------------------------------------------------------------------------


def combine(left: bytes, right: bytes, op: str) -> bytes:
    n = min(len(left), len(right))
    a, b = left[:n], right[:n]
    if op == "xor":
        return bytes(x ^ y for x, y in zip(a, b))
    if op == "add":
        return bytes((x + y) % 256 for x, y in zip(a, b))
    if op == "sub":
        return bytes((x - y) % 256 for x, y in zip(a, b))
    fail(f"unknown op {op!r}")


# ---------------------------------------------------------------------------
# Prize gate -- oracle_verified ONLY. For each output of length >= 32,
# three materials: sha256(output), output[:32], output[-32:].
# Non-hit derived addresses are recorded as hashes only.
# ---------------------------------------------------------------------------


def oracle_readings(out: bytes, pairing: str, op: str, hits: list) -> tuple:
    readings = []
    checks = 0
    materials = (
        ("sha256_output", hashlib.sha256(out).digest()),
        ("first32", out[:32]),
        ("last32", out[-32:]),
    )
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
                            "pairing": pairing,
                            "op": op,
                            "material_form": form,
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


def run_controls() -> dict:
    controls: dict = {}

    # Oracle k=1 control, both serializations.
    derived = {
        compressed: ORACLE.address_from_scalar(1, compressed=compressed)
        for compressed in (True, False)
    }
    controls["oracle_k1"] = {
        "derived": {
            "compressed": derived[True],
            "uncompressed": derived[False],
        },
        "expected": {
            "compressed": CONTROL_ADDRESSES[True],
            "uncompressed": CONTROL_ADDRESSES[False],
        },
        "pass": derived == CONTROL_ADDRESSES,
    }

    # Positive control (C09-style): synthetic P and Q with
    # P XOR Q = known gate-passing plaintext (ANOTHER repeated,
    # truncated to exactly 256 chars, as in 075 C09). P is a fixed
    # deterministic formula stream; Q = P XOR plaintext. This probe's
    # own combine() XOR path must recover the plaintext exactly and
    # the recovered bytes must pass the structured-plaintext gate.
    plaintext = (b"ANOTHER" * 37)[:256]
    p_stream = bytes((i * 37 + 11) % 256 for i in range(len(plaintext)))
    q_stream = bytes(x ^ y for x, y in zip(p_stream, plaintext))
    recovered = combine(p_stream, q_stream, "xor")
    plaintext_score = structured_score(plaintext.decode("ascii"))
    recovered_score = structured_score(recovered.decode("latin-1"))
    controls["positive_xor_recovery"] = {
        "plaintext_length": len(plaintext),
        "plaintext_sha256": sha256_hex(plaintext),
        "p_sha256": sha256_hex(p_stream),
        "q_sha256": sha256_hex(q_stream),
        "recovered_sha256": sha256_hex(recovered),
        "recovered_exactly": recovered == plaintext,
        "plaintext_score": plaintext_score,
        "recovered_score": recovered_score,
        "pass": bool(
            recovered == plaintext
            and plaintext_score["passes_scoring_half_only"]
            and recovered_score["passes_scoring_half_only"]
        ),
    }

    controls["all_pass"] = bool(
        controls["oracle_k1"]["pass"]
        and controls["positive_xor_recovery"]["pass"]
    )
    return controls


# ---------------------------------------------------------------------------
# Main scan
# ---------------------------------------------------------------------------


def main() -> int:
    if not PAYLOAD_PATH.is_file():
        fail(f"missing Cosmic payload: {PAYLOAD_PATH}")
    payload = PAYLOAD_PATH.read_bytes()
    if len(payload) != PAYLOAD_LENGTH:
        fail(f"Cosmic payload length {len(payload)} != {PAYLOAD_LENGTH}")

    first = payload[FIRST_HALF[0]:FIRST_HALF[1]]
    second = payload[SECOND_HALF[0]:SECOND_HALF[1]]

    operands = [
        {
            "name": "cosmic_payload_full",
            "citation": f"{PAYLOAD_CITATION} offset 0 length 1327",
            "length": len(payload),
            "sha256": sha256_hex(payload),
        },
        {
            "name": "first_half",
            "citation": f"{PAYLOAD_CITATION} offset 0 length 663",
            "length": len(first),
            "sha256": sha256_hex(first),
        },
        {
            "name": "second_half",
            "citation": f"{PAYLOAD_CITATION} offset 663 length 664",
            "length": len(second),
            "sha256": sha256_hex(second),
        },
    ]
    operand_bytes = {"first_half": first, "second_half": second}

    controls = run_controls()

    combinations: list[dict] = []
    hits: list[dict] = []
    gate_passes = 0
    address_checks_executed = 0

    for left_name, right_name in PAIRINGS:
        left, right = operand_bytes[left_name], operand_bytes[right_name]
        pairing = f"{left_name}x{right_name}"
        for op in OP_NAMES:
            out = combine(left, right, op)
            score = structured_score(out.decode("latin-1"))
            if score["passes_scoring_half_only"]:
                gate_passes += 1
            readings, checks = [], 0
            if len(out) >= 32:
                readings, checks = oracle_readings(out, pairing, op, hits)
            address_checks_executed += checks
            combinations.append(
                {
                    "pairing": pairing,
                    "left_operand": left_name,
                    "right_operand": right_name,
                    "op": op,
                    "position": 0,
                    "length_rule": "truncate to min length, no wrapping",
                    "output_length": len(out),
                    "output_sha256": sha256_hex(out),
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

    executed_counts = {
        "operands_declared": len(operands),
        "combinations_tested": len(combinations),
        "outputs_scored": len(combinations),
        "address_checks": address_checks_executed,
    }

    report = {
        "agent": "D08",
        "experiment": "076-order-signal-2026-11-29",
        "script": "experiments/076-order-signal-2026-11-29/scripts/"
                  "d08_cosmic_combinations.py",
        "summary": {
            "assignment": "Cosmic combination probes: payload half-split "
                          "self-combinations only (add/sub/xor, position 0)",
            "external_operands_declared": 0,
            "external_operands_note": (
                "No external operand was anchored in primary bytes: the "
                "Chain-4 plaintext/operand exist in-repo only as records "
                "(discoveries.md; evidence.md CLM-009) with bytes in an "
                "ephemeral /tmp path and the operand cited only as "
                "truncated hex; the documented-only Chain-4 mystery blob "
                "has no bytes in-repo and is excluded by the 076 "
                "PROTOCOL. Only the payload's half-split self-"
                "combinations were tested."
            ),
            "payload_length": len(payload),
            "payload_sha256": sha256_hex(payload),
            "payload_sha256_matches_c03_record": (
                sha256_hex(payload) == PAYLOAD_SHA256_C03
            ),
            "combinations_tested": len(combinations),
            "gate_passes_scoring_half": gate_passes,
            "address_checks_executed": address_checks_executed,
            "hits": len(hits),
            "controls_all_pass": controls["all_pass"],
        },
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": executed_counts,
        "controls": controls,
        "hits": hits,
        "operands": operands,
        "combinations": combinations,
        "targets": list(TARGETS),
        "oracle": {
            "module": "experiments/074-oracle-recheck-2026-11-29/scripts/"
                      "oracle_verified.py",
            "import": "by file path (importlib); no fallback, no local EC",
            "functions_used": [
                "is_valid_scalar",
                "addresses_from_material",
                "address_from_scalar",
            ],
        },
        "plaintext_gate_source": (
            "structured_score copied verbatim from "
            "experiments/075-digitstream-blobs-2026-11-29/scripts/"
            "c05_digitstream_positional.py (itself copied verbatim from "
            "experiments/073-positional-decoder-2026-11-29/scripts/"
            "a09_controls.py; A09.md section (d))"
        ),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")

    print(
        "D08 cosmic-combinations: combos={combos}/{decl} gate_passes={gate} "
        "address_checks={checks} hits={hits} controls_pass={ctrl} -> {path}".format(
            combos=len(combinations),
            decl=DECLARED_COUNTS["combinations_tested"],
            gate=gate_passes,
            checks=address_checks_executed,
            hits=len(hits),
            ctrl=controls["all_pass"],
            path=OUT.relative_to(ROOT),
        )
    )
    # Exit 0 always (record, never assert) unless the positive control
    # fails -- then exit 1 (inconclusive signal, C09 discipline).
    if not controls["all_pass"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
