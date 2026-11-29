"""B07 (Batch 002 / Experiment 074): prime-basics reinsertion I.

Placement/reinsertion of the prime basics {2,3,5,7} into the exact TAIL
source spans TAIL[49:285] + TAIL[334:570], ORIGINAL offsets preserved,
never reset. TAIL here is TAIL570 (the 570-char SalPhaseIon digit stream);
all offsets below are offsets inside TAIL570.

RULE REGISTRY -- every rule is pre-registered here as an explicit
enumerated list. There is NO parameter search beyond this list. Every
rule cites the primary text it comes from:

  Prime set {2,3,5,7}:
    derived/hints/ocr_2021-03-01_primes.txt:
      "just say which primes 2,3,5,7 we need use and will be fine"
      "there are too many combinations"
    derived/hints/ocr_2021-12-25.txt:
      "We've seen prime numbers being mentioned; well, that is
       definitely an aspect which is required to proceed."

  Reinsertion as the operation type, before the 23/16/7 selection:
    Architect / VIC stage plaintext (phase3.2 capture, quoted in
    discoveries.md #26/#27 context and experiments/069 REPORT.md):
      "reinserting the prime basics after which you will be required
       to select from over twentythree ciphers sixteen encryptions
       and or seven intertwined passwords to find the actual private
       key note that also bruteforcing might be required"
    experiments/069-prime-balance-2026-10-13/CONTINUE.md, Priority 1:
      "Work from the authenticated Architect wording around
       TAKETHEPRIVATEKEY, RETURNTOTHESOURCECODES, and
       REINSERTINGTHEPRIMEBASICS ... A new route must explain which
       source/code is returned to and what is reinserted."

  Prime basics as source-alphabet symbols {b,c,e,g}:
    experiments/071-endpoint-instructions-2026-10-14/REPORT.md:
      "The literal a..i=1..9 mapping identifies prime digits 2/3/5/7
       as source B/C/E/G."
    (071 used that mapping for a static 472-bit MASK -- closed. Here the
     same mapping only names the symbols being reinserted; no mask is
     built. Different operation, see agents/B07.md.)

  Exact spans and the removed 49 pairs:
    INVESTIGATION_PROGRAM.md section 3 / experiments/071 REPORT.md:
      "source472 = TAIL570[49:285] + TAIL570[334:570]"
      "Each span is 236 letters. All recovered symbols remain A..I."
    experiments/071-endpoint-instructions-2026-10-14/CONTINUE.md [A]:
      "A new test should first derive a placement/order rule for prime
       reinsertion from primary instructions or the removed49 source
       pairs."
    The retained 472 symbols are Bifid pairs 49..284; the REMOVED pairs
    are 0..48, i.e. source blocks TAIL[0:49] and TAIL[285:334]. A
    reinsertion, by the word's own meaning, puts removed items back at
    their original positions -- that is what R1 does, and the junction
    in R2 is exactly the removed gap.

HONEST SCOPE NOTE (also in agents/B07.md): the primary corpus fixes the
prime set, the reinsertion verb, the symbol mapping, and the spans. It
does NOT fix a placement algorithm (073 agents/A01.md census, C7/C10/N5).
The three rules below are the complete set this agent judges honestly
derivable from those fixed elements; no further rules were invented to
fill space. R3's positional reading is an interpretation (its Genesis-
object analogue was falsified in discoveries.md #66 / evidence CLM-035);
it is included once, on the object 071 [A] actually names, and labelled
as an interpretation in the report.

NOT REPEATED (do-not-repeat list, INVESTIGATION_PROGRAM.md section 3):
  - 072 prime bit-selection family (6,912 paths): primes here are never
    bit positions and no selector is involved.
  - 070 static bit-map census: no letter-to-bit map is used.
  - 071 literal/bridge/source families: no aligned arithmetic, no
    BTCSEED-prefixed forms, no 472-bit prime mask (see above).
  - Batch 001 A06 prime-indexed extraction set: A06 EXTRACTED symbols
    at ALL prime indices from even256 streams. Here symbols are
    INSERTED, only the four basics {2,3,5,7} are used (never the full
    prime-index set), and the object is the TAIL source spans, not
    even256.

MATERIAL -> SCALAR FORMS (stated explicitly; the forms the program
already uses, cf. 073 scripts/a06_numeric.py candidate_keys):
  Each rule output yields TWO materials:
    (a) letter_ascii : the output string as ASCII bytes (alphabet a-i)
    (b) digit_ascii  : the same string under the literal a=1..i=9
                       mapping, as an ASCII digit string
  Each material yields THREE candidate scalars:
    sha256(material), sha256(sha256(material)),
    sha256(material with bytes reversed)
  No material here is 32 bytes, so no raw-scalar form applies.

ORACLE: the verified shared oracle is imported from
scripts/oracle_verified.py in this experiment (B02) via a
__file__-relative sys.path entry, defensively: several plausible entry
points are tried, and the positive control (k=1, both serializations)
must pass through it before it is trusted. If the import or the control
fails, a local `cryptography`-library SECP256K1 derivation is used,
and failing that a pure-stdlib derivation copied in the pattern of
073 scripts/a06_numeric.py. The report records which oracle was used.

Targets: BOTH prize addresses x BOTH serializations for every scalar.
Positive control: k=1 ->
  compressed   1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH
  uncompressed 1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm

On a hit ONLY the derivation form + address + serialization (+ rule /
material labels) are recorded -- never key material.

Writes results/b07_prime_reinsertion_report.json and prints a one-line
summary. No network. Run only in CI.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
EXPERIMENT = HERE.parents[1]
REPO = HERE.parents[3]
SCRIPTS_DIR = HERE.parent
PRIMARY = REPO / "raw/web/live/salphaseion/response.bin"
REGIONS = REPO / "experiments/sal_final_search/sal_regions.json"
REPORT_OUT = EXPERIMENT / "results" / "b07_prime_reinsertion_report.json"

TARGETS = [
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
]
CONTROL_KEY = (1).to_bytes(32, "big")
CONTROL_ADDRESSES = {
    "compressed": "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH",
    "uncompressed": "1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm",
}
SECP256K1_N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

PRIME_BASICS = [2, 3, 5, 7]                      # hint order, as written
DIGIT_TO_LETTER = {1: "a", 2: "b", 3: "c", 4: "d", 5: "e",
                   6: "f", 7: "g", 8: "h", 9: "i"}   # literal a=1..i=9
LETTER_TO_DIGIT = {v: k for k, v in DIGIT_TO_LETTER.items()}
BASIC_LETTERS = [DIGIT_TO_LETTER[p] for p in PRIME_BASICS]  # b, c, e, g
BASIC_SET = set(BASIC_LETTERS)

# Exact source spans inside TAIL570 (071 REPORT / program section 3).
SPAN1 = (49, 285)
SPAN2 = (334, 570)
# Removed Bifid pairs 0..48 live in these two source blocks.
REMOVED1 = (0, 49)
REMOVED2 = (285, 334)


def fail(message: str) -> None:
    raise SystemExit(f"B07 FATAL: {message}")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# Oracle: verified shared module first (defensive), then local fallbacks.
# ---------------------------------------------------------------------------
def _adapt_verified_oracle(module) -> "callable | None":
    """Return key_bytes -> {serialization: address} using B02's module,
    trying the plausible entry points; None if none fits."""
    fn = getattr(module, "key_to_addresses", None)
    if callable(fn):
        def via_dict(key: bytes):
            out = fn(key)
            return {k: out[k] for k in ("compressed", "uncompressed")
                    if k in out}
        return via_dict
    fn = getattr(module, "privkey_to_address", None)
    if callable(fn):
        def via_single(key: bytes):
            return {
                "compressed": fn(key.hex(), compressed=True),
                "uncompressed": fn(key.hex(), compressed=False),
            }
        return via_single
    fn = getattr(module, "derive_address", None)
    if callable(fn):
        def via_derive(key: bytes):
            return {
                "compressed": fn(key, compressed=True),
                "uncompressed": fn(key, compressed=False),
            }
        return via_derive
    fn = getattr(module, "addresses_for_scalar", None)
    if callable(fn):
        def via_scalar(key: bytes):
            out = fn(int.from_bytes(key, "big"))
            return {k: out[k] for k in ("compressed", "uncompressed")
                    if k in out}
        return via_scalar
    return None


def _cryptography_oracle():
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import serialization

    alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"

    def b58check(payload: bytes) -> str:
        raw = payload + hashlib.sha256(
            hashlib.sha256(payload).digest()).digest()[:4]
        n = int.from_bytes(raw, "big")
        s = ""
        while n:
            s = alphabet[n % 58] + s
            n //= 58
        return "1" * (len(payload) - len(payload.lstrip(b"\x00"))) + s

    def hash160(data: bytes) -> bytes:
        return hashlib.new(
            "ripemd160", hashlib.sha256(data).digest()).digest()

    def derive(key: bytes):
        k = int.from_bytes(key, "big")
        if not 0 < k < SECP256K1_N:
            return {}
        priv = ec.derive_private_key(k, ec.SECP256K1())
        pub = priv.public_key()
        comp = pub.public_bytes(
            serialization.Encoding.X962,
            serialization.PublicFormat.CompressedPoint)
        uncomp = pub.public_bytes(
            serialization.Encoding.X962,
            serialization.PublicFormat.UncompressedPoint)
        return {
            "compressed": b58check(b"\x00" + hash160(comp)),
            "uncompressed": b58check(b"\x00" + hash160(uncomp)),
        }
    return derive


def _stdlib_oracle():
    """Pure-stdlib secp256k1, pattern copied from 073 a06_numeric.py."""
    p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
    gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
    gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
    alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"

    def inv(a, m):
        return pow(a, m - 2, m)

    def add(ax, ay, bx, by):
        if ax is None:
            return bx, by
        if bx is None:
            return ax, ay
        if ax == bx and ay == by:
            lam = (3 * ax * ax) * inv(2 * ay, p) % p
        else:
            lam = (by - ay) * inv(bx - ax, p) % p
        rx = (lam * lam - ax - bx) % p
        return rx, (lam * (ax - rx) - ay) % p

    def mult(k):
        rx, ry, qx, qy = None, None, gx, gy
        while k:
            if k & 1:
                rx, ry = add(rx, ry, qx, qy)
            qx, qy = add(qx, qy, qx, qy)
            k >>= 1
        return rx, ry

    def hash160(data: bytes) -> bytes:
        return hashlib.new(
            "ripemd160", hashlib.sha256(data).digest()).digest()

    def b58check(payload: bytes) -> str:
        raw = payload + hashlib.sha256(
            hashlib.sha256(payload).digest()).digest()[:4]
        n = int.from_bytes(raw, "big")
        s = ""
        while n:
            s = alphabet[n % 58] + s
            n //= 58
        return "1" * (len(payload) - len(payload.lstrip(b"\x00"))) + s

    def derive(key: bytes):
        k = int.from_bytes(key, "big")
        if not 0 < k < SECP256K1_N:
            return {}
        x, y = mult(k)
        prefix = b"\x02" if y % 2 == 0 else b"\x03"
        return {
            "compressed": b58check(
                b"\x00" + hash160(prefix + x.to_bytes(32, "big"))),
            "uncompressed": b58check(
                b"\x00" + hash160(
                    b"\x04" + x.to_bytes(32, "big") + y.to_bytes(32, "big"))),
        }
    return derive


def load_oracle():
    """Return (derive_fn, oracle_name). The verified oracle is used only
    if it imports AND passes the k=1 positive control."""
    notes = []
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    try:
        import oracle_verified  # B02's verified shared oracle
        adapted = _adapt_verified_oracle(oracle_verified)
        if adapted is None:
            notes.append("oracle_verified imported but no known entry "
                         "point; falling back")
        elif adapted(CONTROL_KEY) == CONTROL_ADDRESSES:
            return adapted, "oracle_verified (B02, control-verified)"
        else:
            notes.append("oracle_verified failed k=1 control; "
                         "falling back")
    except Exception as exc:  # defensive: any import problem -> fallback
        notes.append(f"oracle_verified unavailable ({type(exc).__name__})")
    for name, builder in (("cryptography SECP256K1 (local fallback)",
                           _cryptography_oracle),
                          ("stdlib secp256k1 (local fallback)",
                           _stdlib_oracle)):
        try:
            fn = builder()
        except Exception as exc:
            notes.append(f"{name} unavailable ({type(exc).__name__})")
            continue
        if fn(CONTROL_KEY) == CONTROL_ADDRESSES:
            return fn, name + "; import notes: " + "; ".join(notes)
        notes.append(f"{name} failed k=1 control")
    fail("no oracle passed the k=1 positive control: " + "; ".join(notes))


# ---------------------------------------------------------------------------
# Source: TAIL570 re-derived from the primary capture, registry-checked
# exactly as in 073 scripts/a07_digitstreams.py.
# ---------------------------------------------------------------------------
def load_tail570() -> str:
    if not PRIMARY.is_file():
        fail(f"missing primary capture: {PRIMARY}")
    if not REGIONS.is_file():
        fail(f"missing region map: {REGIONS}")
    html = PRIMARY.read_bytes().decode("utf-8", "replace")
    match = re.search(r"<textarea[^>]*>(.*?)</textarea>", html, re.S)
    if not match:
        fail("no <textarea> found in primary SalPhaseIon capture")
    compact = "".join(match.group(1).split())
    if len(compact) != 1075:
        fail(f"compact stream length {len(compact)} != 1075")
    tail = compact[195:765]
    registry = json.loads(REGIONS.read_text(encoding="utf-8"))
    regions = {r["region_id"]: r for r in registry["meta"]["regions"]}
    entry = regions.get("TAIL570")
    if entry is None:
        fail("TAIL570 absent from sal_regions.json")
    if entry.get("raw") != tail:
        fail("TAIL570: primary slice != sal_regions.json raw string")
    if entry.get("sha256") != sha256_hex(tail.encode("ascii")):
        fail("TAIL570: primary slice sha256 != registry sha256")
    if len(tail) != 570 or set(tail) - set("abcdefghi"):
        fail("TAIL570: length/alphabet check failed")
    return tail


# ---------------------------------------------------------------------------
# Pre-registered rules. Each returns (text, original_offsets) where
# offsets are TAIL570 offsets for retained/removed symbols and None for
# inserted symbols (which have no TAIL offset; their neighbours' offsets
# are preserved around them -- indices are never reset).
# ---------------------------------------------------------------------------
def retained(tail: str):
    text = tail[SPAN1[0]:SPAN1[1]] + tail[SPAN2[0]:SPAN2[1]]
    offsets = (list(range(*SPAN1)) + list(range(*SPAN2)))
    return text, offsets


def rule_r1(tail: str, blocks: str):
    """R1: reinsert the removed prime-basic symbols at original offsets.

    The removed blocks are scanned in offset order; every symbol in
    {b,c,e,g} (prime digits 2,3,5,7 under a=1..i=9) is put back at its
    original TAIL offset, merged in offset order with the retained 472.
    blocks: 'both' | 'first' | 'second' (enumerated, nothing else).
    """
    text, offsets = retained(tail)
    chosen = []
    if blocks in ("both", "first"):
        chosen.append(REMOVED1)
    if blocks in ("both", "second"):
        chosen.append(REMOVED2)
    merged = list(zip(offsets, text))
    for start, end in chosen:
        for off in range(start, end):
            if tail[off] in BASIC_SET:
                merged.append((off, tail[off]))
    merged.sort(key=lambda pair: pair[0])
    return "".join(ch for _, ch in merged), [off for off, _ in merged]


def rule_r2(tail: str, where: str):
    """R2: reinsert the prime-basic block 'bceg' (hint order 2,3,5,7)
    as one unit, at an enumerated boundary of the retained sequence:
    'junction' = the removed gap between span1 end (offset 284) and
    span2 start (offset 334); 'start' = before offset 49;
    'end' = after offset 569. Retained offsets are unchanged."""
    text, offsets = retained(tail)
    block = "".join(BASIC_LETTERS)
    if where == "junction":
        cut = SPAN1[1] - SPAN1[0]  # 236 retained symbols precede the gap
        return (text[:cut] + block + text[cut:],
                offsets[:cut] + [None] * 4 + offsets[cut:])
    if where == "start":
        return block + text, [None] * 4 + offsets
    if where == "end":
        return text + block, offsets + [None] * 4
    fail(f"R2: unregistered placement {where!r}")


def rule_r3(tail: str, base: int):
    """R3: insert each basic at its own numeric position in the joined
    retained sequence: b at position 2, c at 3, e at 5, g at 7.
    base=1: positions are 1-based (position p = before the p-th symbol,
    counting from 1). base=0: positions are 0-based indices.
    Insertions are applied in increasing position order; each insertion
    point is computed against the ORIGINAL retained sequence, so the
    four positions never shift each other. Interpretation -- see the
    scope note in the module docstring."""
    text, offsets = retained(tail)
    inserts = {}  # original retained index -> letters inserted before it
    for prime, letter in zip(PRIME_BASICS, BASIC_LETTERS):
        idx = prime - 1 if base == 1 else prime
        inserts.setdefault(idx, []).append(letter)
    out_text, out_offsets = [], []
    for i in range(len(text) + 1):
        for letter in inserts.get(i, []):
            out_text.append(letter)
            out_offsets.append(None)
        if i < len(text):
            out_text.append(text[i])
            out_offsets.append(offsets[i])
    return "".join(out_text), out_offsets


RULES = [
    {"id": "R1_both", "rule": "R1", "params": {"blocks": "both"},
     "fn": lambda tail: rule_r1(tail, "both")},
    {"id": "R1_first", "rule": "R1", "params": {"blocks": "first"},
     "fn": lambda tail: rule_r1(tail, "first")},
    {"id": "R1_second", "rule": "R1", "params": {"blocks": "second"},
     "fn": lambda tail: rule_r1(tail, "second")},
    {"id": "R2_junction", "rule": "R2", "params": {"where": "junction"},
     "fn": lambda tail: rule_r2(tail, "junction")},
    {"id": "R2_start", "rule": "R2", "params": {"where": "start"},
     "fn": lambda tail: rule_r2(tail, "start")},
    {"id": "R2_end", "rule": "R2", "params": {"where": "end"},
     "fn": lambda tail: rule_r2(tail, "end")},
    {"id": "R3_base1", "rule": "R3", "params": {"base": 1},
     "fn": lambda tail: rule_r3(tail, 1)},
    {"id": "R3_base0", "rule": "R3", "params": {"base": 0},
     "fn": lambda tail: rule_r3(tail, 0)},
]


def materials_for(text: str) -> dict[str, bytes]:
    return {
        "letter_ascii": text.encode("ascii"),
        "digit_ascii": "".join(
            str(LETTER_TO_DIGIT[ch]) for ch in text).encode("ascii"),
    }


def candidate_scalars(material: bytes) -> dict[str, bytes]:
    return {
        "sha256": hashlib.sha256(material).digest(),
        "double_sha256": hashlib.sha256(
            hashlib.sha256(material).digest()).digest(),
        "sha256_reversed_bytes": hashlib.sha256(material[::-1]).digest(),
    }


def main() -> int:
    derive, oracle_name = load_oracle()
    control = derive(CONTROL_KEY)
    control_pass = control == CONTROL_ADDRESSES
    if not control_pass:
        fail("positive control failed under the selected oracle")

    tail = load_tail570()
    base_text, base_offsets = retained(tail)
    if len(base_text) != 472 or base_offsets[0] != 49 \
            or base_offsets[-1] != 569:
        fail("retained source472 reconstruction failed")

    records, hits = [], []
    total_materials = 0
    total_scalars = 0
    for rule in RULES:
        text, offsets = rule["fn"](tail)
        if len(text) != len(offsets):
            fail(f"{rule['id']}: text/offset length mismatch")
        rule_materials = []
        for mat_label, material in materials_for(text).items():
            total_materials += 1
            mat_record = {
                "material": mat_label,
                "length": len(material),
                "material_sha256": sha256_hex(material),
                "scalars_checked": 0,
            }
            for form, scalar in candidate_scalars(material).items():
                total_scalars += 1
                mat_record["scalars_checked"] += 1
                for serialization, address in derive(scalar).items():
                    if address in TARGETS:
                        # ONLY form + address + serialization (+ labels).
                        hits.append({
                            "rule": rule["id"],
                            "material": mat_label,
                            "form": form,
                            "address": address,
                            "serialization": serialization,
                        })
            rule_materials.append(mat_record)
        records.append({
            "rule": rule["id"],
            "family": rule["rule"],
            "params": rule["params"],
            "output_length": len(text),
            "output_sha256": sha256_hex(text.encode("ascii")),
            "inserted_symbols": sum(1 for o in offsets if o is None),
            "reinserted_removed_symbols": sum(
                1 for o in offsets
                if o is not None and (o < SPAN1[0] or SPAN2[0] > o >= 285)),
            "materials": rule_materials,
            "material_count": len(rule_materials),
        })

    report = {
        "agent": "B07",
        "experiment": "074-oracle-recheck-2026-11-29",
        "assignment": "Prime-basics reinsertion I: placement of {2,3,5,7} "
                      "into TAIL[49:285]+TAIL[334:570], offsets preserved",
        "oracle_used": oracle_name,
        "targets": TARGETS,
        "serializations": ["compressed", "uncompressed"],
        "positive_control": {
            "key": "1 (32-byte big-endian)",
            "derived": control,
            "expected": CONTROL_ADDRESSES,
            "pass": control_pass,
        },
        "source": {
            "tail570_sha256": sha256_hex(tail.encode("ascii")),
            "spans": [list(SPAN1), list(SPAN2)],
            "removed_blocks": [list(REMOVED1), list(REMOVED2)],
            "retained_length": len(base_text),
            "prime_basics": PRIME_BASICS,
            "basic_letters_a1_to_i9": BASIC_LETTERS,
        },
        "scalar_forms": ["sha256", "double_sha256",
                         "sha256_reversed_bytes"],
        "material_forms": ["letter_ascii", "digit_ascii"],
        "counts": {
            "rules": len(RULES),
            "materials": total_materials,
            "scalars_checked": total_scalars,
            "addresses_derived": total_scalars * 2,
            "hits": len(hits),
        },
        "records": records,
        "hits": hits,
    }
    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT_OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(
        "B07 prime reinsertion: rules={r} materials={m} scalars={s} "
        "control_pass={cp} hits={h}".format(
            r=len(RULES), m=total_materials, s=total_scalars,
            cp=control_pass, h=len(hits))
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
