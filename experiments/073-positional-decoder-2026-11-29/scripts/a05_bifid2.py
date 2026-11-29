"""A05 (Batch 001 / Experiment 073): Bifid/Polybius re-application.

Second Bifid pass over the confirmed objects from experiment 072, using
ONLY periods and square keys drawn from primary data:

  squares (key -> Polybius square, repo convention):
    - LEAD       key = first-occurrence key of LEAD91 = "DBIFHCEGA"
    - BTCSEED    key = first-occurrence key of "BTCSEED" = "BTCSED"
    - SHAKMODEST key = first-occurrence key of "SHAKMODEST" = "SHAKMODET"
  periods: 7 (len "BTCSEED"), 9 (len "SHAKMODEST"), 91 (LEAD/block91),
           full input length
  directions: Bifid encode (encrypt) and Bifid decode (decrypt)
  inputs:
    - payload  = even256 payload string from 072 order_report.json
    - paired   = paired source rebuilt from the same report by
                 interleaving selector[i], payload[i] (selector at even
                 positions, payload at odd positions, exactly as the
                 rails sit in the confirmed full-period Bifid output).
                 Source offsets are NOT reset: no diagnostic cut from
                 072 is re-applied and the TAIL[49:285] + TAIL[334:570]
                 suffix-inverse spans are not re-derived or re-sliced
                 here; this probe consumes the 072 objects as stored.

Reused repo conventions (read, not reinvented):
  - experiments/069-prime-balance-2026-10-13/bifid_audit.py
    square(key) = key + remaining alphabet; whole-period decode/encode
    as a coordinate split (rows then columns).
  - experiments/sal_final_search/sal_bifid.py
    build_square / first_occurrence_key and period-blocked decode:
    the message is processed in blocks of `period`, the final partial
    block is its own block.
  - scripts/derive_address.py
    pure-python secp256k1 / hash160 / Base58Check address derivation
    (copied below; standard library only).

Alphabet declaration: the repo Bifid alphabet is the 25-letter
    ALPHABET25 = "ABCDEFGHIKLMNOPQRSTUVWXYZ"   (J omitted)
The 072 payload alphabet (from order_report letter counts) is
{T,S,E,D,M,K,A,H,V,X,P,R,Q,B,N,G,L,U,Z,F,W,Y,C} — a subset of
ALPHABET25; it contains no I and no O (removed by construction in 072)
and no J. The selector alphabet is {B,C,D,E}, also a subset. No letter
mapping/substitution is therefore needed or applied; any character
outside ALPHABET25 aborts the run instead of being silently mapped.

Candidate materials per variant output (hashes only are reported):
  - sha256(output.encode("ascii"))
  - sha256(output[::-1].encode("ascii"))
Each 32-byte material is used directly as a private-key scalar and
checked against BOTH prize targets in BOTH serializations
(compressed + uncompressed):
  1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe
  17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa

Positive controls:
  (a) private key 1 must derive
      compressed   1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH
      uncompressed 1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm
  (b) Bifid round-trip: for every (square, period, input),
      decode(encode(x)) == x and encode(decode(x)) == x is asserted
      and the pass/fail counts are recorded in the report.

Variant count: 3 squares x 4 periods x 2 directions x 2 inputs = 48
variants; 48 x 2 materials = 96 materials; 96 x 2 serializations = 192
derived addresses compared against the 2 targets.

Output: experiments/073-positional-decoder-2026-11-29/results/
        a05_bifid2_report.json  (hashes/counts only, no raw outputs)
Run only in CI. Prints a one-line summary.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # coordinator fix 2026-11-29: script lives in experiments/073-.../scripts/
ORDER_REPORT = ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
OUT_REPORT = (
    ROOT
    / "experiments/073-positional-decoder-2026-11-29/results/a05_bifid2_report.json"
)

ALPHABET25 = "ABCDEFGHIKLMNOPQRSTUVWXYZ"  # 25 letters, J omitted (repo convention)

TARGETS = [
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
]

# ---------------------------------------------------------------------------
# Address derivation — copied from scripts/derive_address.py (stdlib only).
# ---------------------------------------------------------------------------
P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
GX = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
GY = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
B58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def _inv(a: int, m: int) -> int:
    return pow(a, m - 2, m)


def _pt_add(ax, ay, bx, by):
    if ax is None:
        return bx, by
    if bx is None:
        return ax, ay
    if ax == bx and ay == by:
        lam = (3 * ax * ax) * _inv(2 * ay, P) % P
    else:
        lam = (by - ay) * _inv(bx - ax, P) % P
    rx = (lam * lam - ax - bx) % P
    ry = (lam * (ax - rx) - ay) % P
    return rx, ry


def _scalar_mult(k: int):
    rx, ry = None, None
    qx, qy = GX, GY
    while k:
        if k & 1:
            rx, ry = _pt_add(rx, ry, qx, qy)
        qx, qy = _pt_add(qx, qy, qx, qy)
        k >>= 1
    return rx, ry


def _hash160(data: bytes) -> bytes:
    return hashlib.new("ripemd160", hashlib.sha256(data).digest()).digest()


def _b58check(payload: bytes) -> str:
    raw = payload + hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    n = int.from_bytes(raw, "big")
    s = ""
    while n:
        s = B58_ALPHABET[n % 58] + s
        n //= 58
    pad = len(payload) - len(payload.lstrip(b"\x00"))
    return "1" * pad + s


def privkey_bytes_to_address(key: bytes, compressed: bool = True) -> str:
    k = int.from_bytes(key, "big")
    x, y = _scalar_mult(k)
    if compressed:
        prefix = b"\x02" if y % 2 == 0 else b"\x03"
        pubkey = prefix + x.to_bytes(32, "big")
    else:
        pubkey = b"\x04" + x.to_bytes(32, "big") + y.to_bytes(32, "big")
    return _b58check(b"\x00" + _hash160(pubkey))


# ---------------------------------------------------------------------------
# Bifid — repo conventions (069 bifid_audit.py + sal_final_search/sal_bifid.py)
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
def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    payload = report_doc["payload"]
    selector = report_doc["selector"]
    assert len(payload) == len(selector) == 256, "072 objects must be 256+256"

    # Alphabet gate: declare, never silently map (see module docstring).
    bad = (set(payload) | set(selector)) - set(ALPHABET25)
    assert not bad, f"characters outside 25-letter Bifid alphabet: {sorted(bad)}"

    # Paired source: selector at even positions, payload at odd positions.
    paired = "".join(s + p for s, p in zip(selector, payload))
    assert len(paired) == 512

    inputs = {"payload256": payload, "paired512": paired}

    squares = {
        "LEAD": build_square("DBIFHCEGA"),       # LEAD91 first-occurrence key
        "BTCSEED": build_square("BTCSEED"),
        "SHAKMODEST": build_square("SHAKMODEST"),
    }
    for name, sq in squares.items():
        assert len(sq) == 25 and sorted(sq) == sorted(ALPHABET25), name

    base_periods = [7, 9, 91]  # len(BTCSEED), len(SHAKMODEST), LEAD/block91

    # --- Positive control (a): private key 1, both serializations. ---
    one = (1).to_bytes(32, "big")
    control_a = {
        "compressed": privkey_bytes_to_address(one, compressed=True),
        "uncompressed": privkey_bytes_to_address(one, compressed=False),
    }
    assert control_a["compressed"] == "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH"
    assert control_a["uncompressed"] == "1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm"

    records = []
    hits = []
    roundtrip_pass = 0
    roundtrip_total = 0
    material_count = 0
    address_count = 0

    for input_name, text in inputs.items():
        periods = base_periods + [len(text)]  # + full-length period
        for square_name, sq in squares.items():
            for period in periods:
                # --- Positive control (b): Bifid round-trip, asserted. ---
                roundtrip_total += 1
                assert bifid_decode(bifid_encode(text, sq, period), sq, period) == text
                assert bifid_encode(bifid_decode(text, sq, period), sq, period) == text
                roundtrip_pass += 1

                for direction, fn in (
                    ("encrypt", bifid_encode),
                    ("decrypt", bifid_decode),
                ):
                    output = fn(text, sq, period)
                    assert len(output) == len(text)
                    materials = {
                        "sha256(output)": hashlib.sha256(
                            output.encode("ascii")
                        ).digest(),
                        "sha256(reversed-output)": hashlib.sha256(
                            output[::-1].encode("ascii")
                        ).digest(),
                    }
                    mat_records = []
                    for form, material in materials.items():
                        material_count += 1
                        valid = 0 < int.from_bytes(material, "big") < N
                        derived = {}
                        if valid:
                            for compressed in (True, False):
                                addr = privkey_bytes_to_address(
                                    material, compressed=compressed
                                )
                                address_count += 1
                                style = "compressed" if compressed else "uncompressed"
                                derived[style] = addr
                                if addr in TARGETS:
                                    hits.append(
                                        {
                                            "input": input_name,
                                            "square": square_name,
                                            "period": period,
                                            "direction": direction,
                                            "material_form": form,
                                            "material_sha256": sha256_hex(material),
                                            "serialization": style,
                                            "address": addr,
                                        }
                                    )
                        mat_records.append(
                            {
                                "form": form,
                                # Hash of the material only; no raw output stored.
                                "material_sha256": sha256_hex(material),
                                "valid_scalar": valid,
                                "derived_addresses": derived,
                                "hit": any(
                                    a in TARGETS for a in derived.values()
                                ),
                            }
                        )
                    records.append(
                        {
                            "input": input_name,
                            "input_len": len(text),
                            "square": square_name,
                            "square_key": first_occurrence_key(
                                {
                                    "LEAD": "DBIFHCEGA",
                                    "BTCSEED": "BTCSEED",
                                    "SHAKMODEST": "SHAKMODEST",
                                }[square_name]
                            ),
                            "period": period,
                            "direction": direction,
                            "output_len": len(output),
                            "output_sha256": sha256_hex(output.encode("ascii")),
                            "materials": mat_records,
                        }
                    )

    result = {
        "agent": "A05",
        "experiment": "073-positional-decoder-2026-11-29",
        "assignment": "Bifid/Polybius re-application: second Bifid pass, "
        "periods/keys from primary data only",
        "source": {
            "order_report": "experiments/072-prime-bit-selector-2026-10-14/order_report.json",
            "order_report_primary_sha256": report_doc.get("primary_sha256"),
            "payload_len": len(payload),
            "payload_sha256": sha256_hex(payload.encode("ascii")),
            "selector_len": len(selector),
            "selector_sha256": sha256_hex(selector.encode("ascii")),
            "paired_len": len(paired),
            "paired_sha256": sha256_hex(paired.encode("ascii")),
            "paired_construction": "interleave(selector[i], payload[i]); "
            "source offsets not reset; TAIL[49:285]+TAIL[334:570] spans "
            "consumed as stored in the 072 objects, not re-sliced",
        },
        "alphabet": {
            "bifid_alphabet": ALPHABET25,
            "omission": "J omitted (repo convention); payload additionally "
            "has I/O removed by construction in 072",
            "payload_alphabet": "".join(sorted(set(payload))),
            "selector_alphabet": "".join(sorted(set(selector))),
            "mapping_applied": "none — both alphabets are subsets of the "
            "25-letter Bifid alphabet",
        },
        "squares": {
            name: {
                "key": first_occurrence_key(
                    {
                        "LEAD": "DBIFHCEGA",
                        "BTCSEED": "BTCSEED",
                        "SHAKMODEST": "SHAKMODEST",
                    }[name]
                ),
                "rows": [sq[i : i + 5] for i in range(0, 25, 5)],
            }
            for name, sq in squares.items()
        },
        "parameters": {
            "periods_base": base_periods,
            "period_full": "input length (256 payload / 512 paired)",
            "directions": ["encrypt (encode)", "decrypt (decode)"],
            "inputs": ["payload256", "paired512"],
        },
        "controls": {
            "key1_addresses": control_a,
            "key1_pass": True,
            "bifid_roundtrip": {
                "asserted": "decode(encode(x))==x and encode(decode(x))==x "
                "for every (input, square, period)",
                "passed": roundtrip_pass,
                "total": roundtrip_total,
            },
        },
        "counts": {
            "variants": len(records),
            "materials": material_count,
            "addresses_derived": address_count,
            "targets": TARGETS,
            "serializations": ["compressed", "uncompressed"],
        },
        "hits": hits,
        "records": records,
        "status": "HIT" if hits else "NEGATIVE — no exact prize-address match",
    }
    OUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUT_REPORT.write_text(json.dumps(result, indent=2) + "\n")
    print(
        f"A05 bifid2: variants={len(records)} materials={material_count} "
        f"addresses={address_count} roundtrip={roundtrip_pass}/{roundtrip_total} "
        f"key1_control=PASS hits={len(hits)} status={result['status']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
