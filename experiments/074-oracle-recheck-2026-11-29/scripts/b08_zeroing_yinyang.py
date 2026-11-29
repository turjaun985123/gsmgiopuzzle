"""B08 (Batch 002 / Exp 074): "zeroed out" operations + yin-yang observable.

Prime-basics reinsertion II, per 073 CONTINUE branch [C] and 074 PROTOCOL.
Enumerates ONLY the zeroing operations the primary hints actually describe
(full quotes in agents/B08.md). No invented masks.

Primary basis (quotes in agents/B08.md):
  Q1 2021-03-01 hint: the primes in play are exactly {2, 3, 5, 7}.
  Q2 2021-12-25 hint: primes are "required to proceed" and "along the way,
     some characters need to be 'zeroed out'". The hint fixes NO criterion
     beyond the prime connection of Q1 and NO semantics (delete vs replace).
  Q5 creator poem 2020-01-14: "Yellow has a number and so does Blue."
  Q6 069 (independently verified computation on the canonical poster, NOT
     a creator quote): first-24-prime colour sums blue 484 / yellow 479,
     imbalance 5; the only two blue-only zeroings that balance are
     zero {5} (479 = 479, 23 active markers) and zero {2, 3} (479 = 479,
     22 active markers).

Enumerated zeroing criteria (the complete set; nothing else is tested):
  V        value criterion: zero every character whose value is a prime
           basic. A1Z26 value for the 25-letter texts; a=1..i=9 digit value
           for the A-I TAIL source spans. Both alphabets give the same
           letter set {B, C, E, G} (values 2, 3, 5, 7).
  P@0/P@1  position criterion, prime basics as positions: zero characters
           at positions {2, 3, 5, 7}, in 0-based offsets (P@0) and in
           1-based ordinals (P@1). Both bases are enumerated because no
           primary text fixes an index base (073 A01 census, C7/N5).
  B5@0/B5@1, B23@0/B23@1
           the two poster-balance zeroings of Q6 as position sets:
           zero position {5} alone; zero positions {2, 3}; each in both
           index bases.
Semantics (the two literal readings of "zeroed out", 073 A01 C8):
  delete     remove the zeroed characters from the stream;
  zero_char  replace each zeroed character with the character '0'.

Objects (justification in agents/B08.md):
  even256       072 payload (256 chars) from the 072 order report.
  tail_spans472 TAIL[49:285] + TAIL[334:570] (472 chars, A-I alphabet),
                extracted from the primary SalPhaseIon capture exactly as
                in 073 A07 (compact slice [195:765], registry-checked).
                Position criteria use the ORIGINAL TAIL offsets
                (49..284, 334..569; 1-based ordinal = offset + 1): offsets
                are never reset. No original offset lies in {2,3,5,7}
                under either base, so every position/balance criterion is
                VACUOUS on this object -- recorded as such, no material
                emitted (an identity stream is not a test).
  bifid570      full-period Bifid decode of TAIL570 with the LEAD square
                (069/A05 repo conventions), 570 chars, header BTCSEED
                asserted. Position criteria use its own index.

YIN-YANG OBSERVABLE (defined from primary text BEFORE any testing; see
agents/B08.md for the full pre-registration):
  A zeroed output stream S "reaches yin-yang" iff
    (i)   at least one character was zeroed in producing S;
    (ii)  len(S) is even and >= 2;
    (iii) splitting S into two equal halves H1, H2, the A1Z26 value sums
          are exactly equal: sum(H1) == sum(H2), where the replacement
          character '0' contributes value 0 and deleted characters are
          absent.
  Grounding: the only quantified balance in the primary-derived corpus is
  069's two-class prime-sum equality (yellow 479 = blue 479 after
  zeroing); the two halves are the stream's two complementary parts.
  Yin-yang here is a MEASUREMENT on zeroing outputs only. No half-split
  operation generates any material (that is exactly the excluded A08
  family); no interleave / swap / concat of halves is performed.

Materials: per distinct output stream, sha256(stream) and
sha256(reversed stream) as private-key scalars, checked with the verified
oracle (experiments/074-.../scripts/oracle_verified.py, imported via a
__file__-relative sys.path entry; if that module or a compatible entry
point is unavailable, a local fallback derivation -- `cryptography`
SECP256K1 if importable, else the pure-stdlib EC code of the A05 repo
convention -- is used and the backend is named in the report) against
BOTH targets x BOTH serializations:
  1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe
  17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa
Positive control: k = 1, both serializations, asserted before any scan.
On a hit the report records ONLY operation label + material form +
address + serialization -- never key material.

EXCLUSIONS (explicit; see agents/B08.md for the full list):
  - Batch 001 A08's 46 half-split operations (families A-E: half
    interleave/concat, odd/even interleave/concat, BC-vs-DE selector
    partition) -- not repeated in any form.
  - 070: raw static bit-map census (all 2^23 symbol-to-bit maps), raw
    256-bit predicates/scalars, coupled prime predicates, header
    literals, BTCSEED wallet / BIP32-BIP39 families.
  - 071: 96 base25/AES readings, 70 aligned bridge materials, 15
    source/prime-mask materials including the 472-bit prime mask.
    (B08 zeroes B/C/E/G characters IN the stream; it builds no bit-mask
    material -- a different operation from the 071 mask.)
  - 072: the 6,912 prime bit-selection paths (5,328 materials).
  - Matrix-sum zeroing readings already falsified (evidence.md CLM-021,
    CLM-022, CLM-023, CLM-036): prime zeroing followed by row/column
    matrix sums on Genesis / Bifid / even256-16x16 / LEAD-triangle
    layouts. B08 applies NO matrix layout and computes NO matrix sums
    (the yin-yang half-sum equality above is a balance observable on the
    stream itself, not a matrixsumlist reading).
  - CLM-024 / CLM-025 aligned selector batteries; the FULL_SUMMARY
    eight-digit-stream P2357/Pfull keep/zero mask extractions (B08 uses
    only the prime-basic set {2,3,5,7}, in-stream delete/'0'-replace
    semantics, on even256 / TAIL spans / Bifid text -- not digit-stream
    mask extraction).
  - Fitted offsets, extra masks, cipher catalogues, HD paths.

No network. Not run locally; verification is CI-only.
Output: experiments/074-oracle-recheck-2026-11-29/results/
        b08_zeroing_yinyang_report.json
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
EXP_DIR = Path(__file__).resolve().parents[1]
ROOT = Path(__file__).resolve().parents[3]
OUT = EXP_DIR / "results" / "b08_zeroing_yinyang_report.json"
PRIMARY = ROOT / "raw/web/live/salphaseion/response.bin"
REGIONS = ROOT / "experiments/sal_final_search/sal_regions.json"
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)

TARGETS = (
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
)
CONTROL_ADDRESSES = {
    True: "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH",   # k=1 compressed
    False: "1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm",  # k=1 uncompressed
}
SECP256K1_N = (
    0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
)
PRIME_BASICS = (2, 3, 5, 7)
PRIME_BASIC_LETTERS = frozenset("BCEG")  # A1Z26 / a1 values 2, 3, 5, 7

YINYANG_DEFINITION = (
    "S reaches yin-yang iff >=1 character was zeroed, len(S) is even "
    "and >= 2, and the A1Z26 sums of the two equal halves of S are "
    "exactly equal ('0' replacement chars contribute 0). Grounded in "
    "069's two-class prime-sum balance (yellow 479 = blue 479 after "
    "zeroing), the only quantified balance in the primary-derived "
    "corpus; pre-registered in agents/B08.md before testing."
)


def fail(message: str) -> None:
    raise SystemExit(f"B08 FATAL: {message}")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# Address derivation: verified oracle (preferred) + local fallback.
# ---------------------------------------------------------------------------
def _hash160(data: bytes) -> bytes:
    return hashlib.new("ripemd160", hashlib.sha256(data).digest()).digest()


_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def _b58check(payload: bytes) -> str:
    raw = payload + hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    n = int.from_bytes(raw, "big")
    s = ""
    while n:
        s = _B58[n % 58] + s
        n //= 58
    pad = len(payload) - len(payload.lstrip(b"\x00"))
    return "1" * pad + s


def _address_from_pubkey(pubkey: bytes) -> str:
    return _b58check(b"\x00" + _hash160(pubkey))


def local_fallback_address(key: bytes, compressed: bool) -> str:
    """Local derivation: `cryptography` SECP256K1 if importable, else the
    pure-stdlib EC code of the repo convention (073 A05)."""
    k = int.from_bytes(key, "big")
    try:
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives.serialization import Encoding
        from cryptography.hazmat.primitives.serialization import (
            PublicFormat,
        )

        pub = ec.derive_private_key(k, ec.SECP256K1()).public_key()
        fmt = (
            PublicFormat.CompressedPoint
            if compressed
            else PublicFormat.UncompressedPoint
        )
        return _address_from_pubkey(pub.public_bytes(Encoding.X962, fmt))
    except ImportError:
        pass
    p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
    gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
    gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

    def add(ax, ay, bx, by):
        if ax is None:
            return bx, by
        if bx is None:
            return ax, ay
        if ax == bx and ay == by:
            lam = (3 * ax * ax) * pow(2 * ay, p - 2, p) % p
        else:
            lam = (by - ay) * pow(bx - ax, p - 2, p) % p
        rx = (lam * lam - ax - bx) % p
        return rx, (lam * (ax - rx) - ay) % p

    rx = ry = None
    qx, qy = gx, gy
    kk = k
    while kk:
        if kk & 1:
            rx, ry = add(rx, ry, qx, qy)
        qx, qy = add(qx, qy, qx, qy)
        kk >>= 1
    if compressed:
        pubkey = (b"\x02" if ry % 2 == 0 else b"\x03") + rx.to_bytes(32, "big")
    else:
        pubkey = b"\x04" + rx.to_bytes(32, "big") + ry.to_bytes(32, "big")
    return _address_from_pubkey(pubkey)


def oracle_candidates():
    """Yield (backend_name, fn) pairs: verified oracle entry points first,
    then the local fallback. fn(key_bytes, compressed) -> address str."""
    sys.path.insert(0, str(SCRIPT_DIR))  # __file__-relative, per assignment
    module = None
    try:
        import oracle_verified as module  # noqa: F401
    except Exception:
        module = None
    if module is not None:
        hex_fn = getattr(module, "privkey_to_address", None)
        if callable(hex_fn):
            yield (
                "oracle_verified.privkey_to_address",
                lambda key, c: hex_fn(key.hex(), compressed=c),
            )
        bytes_fn = getattr(module, "privkey_bytes_to_address", None)
        if callable(bytes_fn):
            yield (
                "oracle_verified.privkey_bytes_to_address",
                lambda key, c: bytes_fn(key, compressed=c),
            )
        material_fn = getattr(module, "address_from_material", None)
        if callable(material_fn):
            yield (
                "oracle_verified.address_from_material",
                lambda key, c: material_fn(key, compressed=c),
            )
        scalar2_fn = getattr(module, "address_from_scalar", None)
        if callable(scalar2_fn):
            yield (
                "oracle_verified.address_from_scalar",
                lambda key, c: scalar2_fn(
                    int.from_bytes(key, "big"), compressed=c
                ),
            )
        derive_fn = getattr(module, "derive_address", None)
        if callable(derive_fn):
            yield (
                "oracle_verified.derive_address(bytes)",
                lambda key, c: derive_fn(key, c),
            )
            yield (
                "oracle_verified.derive_address(hex)",
                lambda key, c: derive_fn(key.hex(), c),
            )
        scalar_fn = getattr(module, "address_for_scalar", None)
        if callable(scalar_fn):
            yield (
                "oracle_verified.address_for_scalar",
                lambda key, c: scalar_fn(int.from_bytes(key, "big"), c),
            )
    yield ("local_fallback(cryptography-or-stdlib)", local_fallback_address)


def select_backend():
    """First backend whose k=1 derivations match BOTH known addresses."""
    one = (1).to_bytes(32, "big")
    for name, fn in oracle_candidates():
        try:
            if all(
                fn(one, compressed) == expected
                for compressed, expected in CONTROL_ADDRESSES.items()
            ):
                return name, fn
        except Exception:
            continue
    fail("no address backend reproduces the k=1 positive control")


# ---------------------------------------------------------------------------
# Primary objects.
# ---------------------------------------------------------------------------
def load_tail570() -> str:
    """TAIL570 from the primary capture, exactly as 073 A07 (registry-checked)."""
    if not PRIMARY.is_file():
        fail(f"missing primary capture: {PRIMARY}")
    html = PRIMARY.read_bytes().decode("utf-8", "replace")
    match = re.search(r"<textarea[^>]*>(.*?)</textarea>", html, re.S)
    if not match:
        fail("no <textarea> found in primary SalPhaseIon capture")
    compact = "".join(match.group(1).split())
    if len(compact) != 1075:
        fail(f"compact SalPhaseIon stream length {len(compact)} != 1075")
    tail = compact[195:765]
    if len(tail) != 570 or set(tail) - set("abcdefghi"):
        fail("TAIL570 slice [195:765] is not 570 chars over a-i")
    if REGIONS.is_file():
        registry = json.loads(REGIONS.read_text(encoding="utf-8"))
        regions = {r["region_id"]: r for r in registry["meta"]["regions"]}
        entry = regions.get("TAIL570")
        if entry is not None:
            if entry.get("raw") != tail:
                fail("TAIL570: primary slice != sal_regions.json raw string")
            if entry.get("sha256") != sha256_hex(tail.encode("ascii")):
                fail("TAIL570: primary slice sha256 != registry sha256")
    return tail.upper()


def load_even256() -> tuple[str, dict]:
    if not ORDER_REPORT.is_file():
        fail(f"missing 072 order report: {ORDER_REPORT}")
    report = json.loads(ORDER_REPORT.read_text(encoding="utf-8"))
    payload = report.get("payload")
    if not isinstance(payload, str) or len(payload) != 256:
        fail("072 order_report payload is not a 256-char string")
    return payload, report


_ALPHABET25 = "ABCDEFGHIKLMNOPQRSTUVWXYZ"  # J omitted (repo convention)


def bifid_decode_full(tail: str) -> str:
    """Full-period Bifid decode with the LEAD square (069 / 073 A05)."""
    key = "DBIFHCEGA"  # first-occurrence key of LEAD91
    square = key + "".join(c for c in _ALPHABET25 if c not in key)
    pos = {ch: divmod(i, 5) for i, ch in enumerate(square)}
    coords = [v for c in tail for v in pos[c]]
    n = len(tail)
    rows, cols = coords[:n], coords[n:]
    return "".join(square[5 * r + c] for r, c in zip(rows, cols))


def load_objects() -> dict[str, dict]:
    tail = load_tail570()
    even256, order_report = load_even256()
    bifid = bifid_decode_full(tail)
    if len(bifid) != 570 or not bifid.startswith("BTCSEED"):
        fail("Bifid decode of TAIL570 fails the BTCSEED header check")
    if bifid.count("Z") != 1:
        fail("Bifid decode of TAIL570 does not have the sole Z of 071")
    spans = tail[49:285] + tail[334:570]
    span_offsets = list(range(49, 285)) + list(range(334, 570))
    if len(spans) != 472 or len(span_offsets) != 472:
        fail("TAIL source spans are not 236 + 236 = 472 chars")
    return {
        "even256": {
            "text": even256,
            "positions": list(range(256)),
            "source": "experiments/072-prime-bit-selector-2026-10-14/"
                      "order_report.json payload",
            "primary_sha256_field": order_report.get("primary_sha256"),
        },
        "tail_spans472": {
            "text": spans,
            "positions": span_offsets,  # ORIGINAL TAIL offsets, never reset
            "source": "TAIL[49:285] + TAIL[334:570] from primary capture "
                      "raw/web/live/salphaseion/response.bin (compact "
                      "[195:765], registry-checked)",
            "primary_sha256_field": None,
        },
        "bifid570": {
            "text": bifid,
            "positions": list(range(570)),
            "source": "full-period Bifid decode of TAIL570, LEAD square "
                      "DBIFHCEGA (069/071 confirmed computation)",
            "primary_sha256_field": None,
        },
    }


# ---------------------------------------------------------------------------
# Enumerated zeroing criteria (complete set; see module docstring).
# Each predicate takes (position, char) and returns True if zeroed.
# `position` is the object's declared index: own index for even256 /
# bifid570; ORIGINAL TAIL offset for tail_spans472.
# ---------------------------------------------------------------------------
def _value(ch: str) -> int:
    return ord(ch) - 64  # A1Z26; for A-I source letters = a=1..i=9 digit value


CRITERIA = {
    "V_value_prime_basic": lambda pos, ch: ch in PRIME_BASIC_LETTERS,
    "P_pos_prime_basics_base0": lambda pos, ch: pos in PRIME_BASICS,
    "P_pos_prime_basics_base1": lambda pos, ch: (pos + 1) in PRIME_BASICS,
    "B5_balance_single5_base0": lambda pos, ch: pos == 5,
    "B5_balance_single5_base1": lambda pos, ch: (pos + 1) == 5,
    "B23_balance_pair23_base0": lambda pos, ch: pos in (2, 3),
    "B23_balance_pair23_base1": lambda pos, ch: (pos + 1) in (2, 3),
}
SEMANTICS = ("delete", "zero_char")


def apply_zeroing(text: str, positions: list[int], predicate, semantics: str):
    zeroed = [i for i, (p, ch) in enumerate(zip(positions, text)) if predicate(p, ch)]
    if semantics == "delete":
        drop = set(zeroed)
        out = "".join(ch for i, ch in enumerate(text) if i not in drop)
    else:  # zero_char
        chars = list(text)
        for i in zeroed:
            chars[i] = "0"
        out = "".join(chars)
    return out, len(zeroed)


def yinyang_reached(stream: str, zeroed_count: int) -> tuple[bool, list[int]]:
    """The pre-registered observable, encoded exactly as defined."""
    if zeroed_count < 1 or len(stream) < 2 or len(stream) % 2 != 0:
        return False, []
    half = len(stream) // 2
    sums = [
        sum(0 if ch == "0" else _value(ch) for ch in stream[:half]),
        sum(0 if ch == "0" else _value(ch) for ch in stream[half:]),
    ]
    return sums[0] == sums[1], sums


# ---------------------------------------------------------------------------
def main() -> int:
    backend_name, derive = select_backend()  # asserts k=1, both serializations

    objects = load_objects()
    operations = []
    streams: dict[str, dict] = {}  # stream sha256 -> record
    for obj_name, obj in objects.items():
        text, positions = obj["text"], obj["positions"]
        for crit_name, predicate in CRITERIA.items():
            for semantics in SEMANTICS:
                label = f"{obj_name}/{crit_name}/{semantics}"
                out, zeroed_count = apply_zeroing(
                    text, positions, predicate, semantics
                )
                record = {
                    "operation": label,
                    "object": obj_name,
                    "criterion": crit_name,
                    "semantics": semantics,
                    "input_length": len(text),
                    "zeroed_count": zeroed_count,
                    "vacuous": zeroed_count == 0,
                }
                if zeroed_count == 0:
                    # Identity stream: not a test. Recorded, no material.
                    record["output_length"] = len(text)
                    record["yinyang_reached"] = False
                    operations.append(record)
                    continue
                reached, half_sums = yinyang_reached(out, zeroed_count)
                digest = sha256_hex(out.encode("ascii"))
                record.update(
                    {
                        "output_length": len(out),
                        "output_sha256": digest,
                        "half_sums_a1z26": half_sums,
                        "yinyang_reached": reached,
                    }
                )
                operations.append(record)
                entry = streams.setdefault(
                    digest,
                    {
                        "stream_sha256": digest,
                        "length": len(out),
                        "operations": [],
                        "yinyang_reached": reached,
                        "stream": out,
                    },
                )
                entry["operations"].append(label)

    materials: dict[str, dict] = {}
    hits = []
    address_checks = 0
    for entry in streams.values():
        stream = entry["stream"]
        for form, text in (
            ("sha256(stream)", stream),
            ("sha256(reversed_stream)", stream[::-1]),
        ):
            key = hashlib.sha256(text.encode("ascii")).digest()
            mat = materials.setdefault(
                key.hex(),
                {"material_sha256": key.hex(), "form": form,
                 "stream_sha256": entry["stream_sha256"]},
            )
            if not 0 < int.from_bytes(key, "big") < SECP256K1_N:
                mat["valid_scalar"] = False
                continue
            mat["valid_scalar"] = True
            for compressed in (True, False):
                address = derive(key, compressed)
                address_checks += 1
                if address in TARGETS:
                    # On a hit: ONLY form + address + serialization
                    # (+ operation label). Never key material.
                    hits.append(
                        {
                            "operations": entry["operations"],
                            "form": form,
                            "address": address,
                            "serialization": (
                                "compressed" if compressed else "uncompressed"
                            ),
                        }
                    )

    yy_ops = [op for op in operations if op.get("yinyang_reached")]
    report = {
        "agent": "B08",
        "experiment": "074-oracle-recheck-2026-11-29",
        "assignment": "Prime-basics reinsertion II: enumerated 'zeroed out' "
                      "operations + pre-registered yin-yang observable",
        "targets": list(TARGETS),
        "serializations": ["compressed", "uncompressed"],
        "positive_control": {
            "key": "1",
            "compressed": CONTROL_ADDRESSES[True],
            "uncompressed": CONTROL_ADDRESSES[False],
            "backend": backend_name,
            "status": "PASS",
        },
        "oracle": {
            "preferred": "experiments/074-oracle-recheck-2026-11-29/"
                         "scripts/oracle_verified.py (imported via "
                         "__file__-relative sys.path)",
            "backend_used": backend_name,
            "fallback": "local cryptography SECP256K1 / pure-stdlib EC "
                        "derivation, used only if the verified oracle "
                        "module or a compatible entry point is absent; "
                        "selected backend is the first that reproduces "
                        "the k=1 control in both serializations",
        },
        "yinyang_definition": YINYANG_DEFINITION,
        "objects": {
            name: {
                "length": len(obj["text"]),
                "sha256": sha256_hex(obj["text"].encode("ascii")),
                "source": obj["source"],
                "primary_sha256_field": obj["primary_sha256_field"],
            }
            for name, obj in objects.items()
        },
        "criteria": sorted(CRITERIA),
        "semantics": list(SEMANTICS),
        "counts": {
            "enumerated_operations": len(operations),
            "vacuous_operations": sum(
                1 for op in operations if op["vacuous"]
            ),
            "nonvacuous_operations": sum(
                1 for op in operations if not op["vacuous"]
            ),
            "distinct_streams": len(streams),
            "distinct_materials": len(materials),
            "address_checks": address_checks,
            "yinyang_reached_operations": len(yy_ops),
            "hits": len(hits),
        },
        "operations": operations,
        "streams": [
            {k: v for k, v in e.items() if k != "stream"}
            for e in sorted(streams.values(), key=lambda e: e["stream_sha256"])
        ],
        "materials": sorted(
            materials.values(), key=lambda m: m["material_sha256"]
        ),
        "yinyang_reached": [
            {"operation": op["operation"], "half_sums_a1z26": op["half_sums_a1z26"]}
            for op in yy_ops
        ],
        "hits": hits,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"B08 zeroing/yinyang: {len(operations)} ops "
        f"({report['counts']['vacuous_operations']} vacuous), "
        f"{len(streams)} distinct streams, {len(materials)} materials, "
        f"{address_checks} address checks, "
        f"yinyang_reached={len(yy_ops)}, control PASS "
        f"({backend_name}), hits={len(hits)} "
        f"-> {OUT.relative_to(ROOT)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
