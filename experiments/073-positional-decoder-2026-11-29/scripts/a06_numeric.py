"""A06 (Batch 001 / Experiment 073): numeric stream interpretation.

Loads payload (even256) and selector from the 072 order_report.json and
applies ONLY the pre-registered numeric rules declared in agents/A06.md:

  numeric maps:  A0Z25 (A=0..Z=25), A1Z26 (A=1..Z=26),
                 Bifid LEAD-square rank (0-based rank in
                 "DBIFHCEGAKLMNOPQRSTUVWXYZ", 25 symbols, J absent)
  transforms:    first differences (mod 26 for A0/A1, mod 25 for Bifid),
                 cumulative sums (same moduli),
                 payload-minus-selector and payload-plus-selector
                 (same map for both operands, same modulus),
                 prime-indexed extraction in ORIGINAL 0-based and
                 1-based indexing, original offsets kept (never reset).

Letter outputs use the canonical encoding of the map's modulus:
mod 26 -> chr(ord('A') + v) for v in 0..25; mod 25 -> SQUARE[v].
Difference/cumulative values are residues, so the A1 input map still
emits through the mod-26 canonical (A0-style) letter encoding.

Candidate materials: sha256(letter-stream ascii) is recorded per stream;
the material itself is the ascii bytes. For extractions, an additional
material is the raw bytes of the extracted letters' A0 values (0..25).
Each material yields candidate keys via sha256, double-sha256 and
sha256-of-reversed-material (stdlib analogue of the 069 oracle's
key_forms hash derivations; all streams here are >32 bytes, so no
raw-pad forms apply, and no stream parses as hex/WIF).

Address derivation is pure-python secp256k1 copied from
scripts/derive_address.py (stdlib only). Both targets are checked in
both serializations (compressed + uncompressed) for every key.
Positive control: key = 1 must derive
  compressed   1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH
  uncompressed 1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm

Writes results/a06_numeric_report.json next to this experiment and
prints a one-line summary. No network. Run only in CI.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve()
EXPERIMENT = HERE.parents[1]
REPO = HERE.parents[3]
ORDER_REPORT = REPO / "experiments" / "072-prime-bit-selector-2026-10-14" / "order_report.json"
REPORT_OUT = EXPERIMENT / "results" / "a06_numeric_report.json"

TARGETS = [
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
]
CONTROL_KEY = (1).to_bytes(32, "big")
CONTROL_ADDRESSES = {
    "compressed": "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH",
    "uncompressed": "1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm",
}

SQUARE = "DBIFHCEGAKLMNOPQRSTUVWXYZ"  # LEAD Bifid square rows concatenated

# ---------------------------------------------------------------------------
# Pure-python secp256k1 address derivation, copied from
# scripts/derive_address.py (stdlib only).
# ---------------------------------------------------------------------------
P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
GX = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
GY = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def inv(a: int, m: int) -> int:
    return pow(a, m - 2, m)


def pt_add(ax, ay, bx, by):
    if ax is None:
        return bx, by
    if bx is None:
        return ax, ay
    if ax == bx and ay == by:
        lam = (3 * ax * ax) * inv(2 * ay, P) % P
    else:
        lam = (by - ay) * inv(bx - ax, P) % P
    rx = (lam * lam - ax - bx) % P
    ry = (lam * (ax - rx) - ay) % P
    return rx, ry


def scalar_mult(k: int):
    rx, ry = None, None
    qx, qy = GX, GY
    while k:
        if k & 1:
            rx, ry = pt_add(rx, ry, qx, qy)
        qx, qy = pt_add(qx, qy, qx, qy)
        k >>= 1
    return rx, ry


def hash160(data: bytes) -> bytes:
    return hashlib.new("ripemd160", hashlib.sha256(data).digest()).digest()


def b58check(payload: bytes) -> str:
    raw = payload + hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    n = int.from_bytes(raw, "big")
    s = ""
    while n:
        s = ALPHABET[n % 58] + s
        n //= 58
    pad = len(payload) - len(payload.lstrip(b"\x00"))
    return "1" * pad + s


def key_to_addresses(key: bytes) -> dict[str, str]:
    """Both serializations for a 32-byte key; {} if not a valid scalar."""
    k = int.from_bytes(key, "big")
    if not 0 < k < N:
        return {}
    x, y = scalar_mult(k)
    out = {}
    prefix = b"\x02" if y % 2 == 0 else b"\x03"
    out["compressed"] = b58check(b"\x00" + hash160(prefix + x.to_bytes(32, "big")))
    pub = b"\x04" + x.to_bytes(32, "big") + y.to_bytes(32, "big")
    out["uncompressed"] = b58check(b"\x00" + hash160(pub))
    return out


# ---------------------------------------------------------------------------
# Numeric maps and stream construction (exact A06 declaration).
# ---------------------------------------------------------------------------
def map_a0(ch: str) -> int:
    return ord(ch) - ord("A")


def map_a1(ch: str) -> int:
    return ord(ch) - ord("A") + 1


def map_bifid(ch: str) -> int:
    return SQUARE.index(ch)


MAPS = {
    "a0": (map_a0, 26),
    "a1": (map_a1, 26),
    "bifid": (map_bifid, 25),
}


def encode(value: int, modulus: int) -> str:
    if modulus == 25:
        return SQUARE[value]
    return chr(ord("A") + value)


def is_prime(n: int) -> bool:
    if n < 2:
        return False
    d = 2
    while d * d <= n:
        if n % d == 0:
            return False
        d += 1 if d == 2 else 2
    return True


def build_streams(payload: str, selector: str) -> list[dict]:
    """Return letter streams: name, text, original_offsets (per position)."""
    streams = [
        {"name": "payload", "text": payload,
         "offsets": list(range(len(payload)))},
        {"name": "selector", "text": selector,
         "offsets": list(range(len(selector)))},
    ]
    pvals = {name: [fn(c) for c in payload] for name, (fn, _) in MAPS.items()}
    svals = {name: [fn(c) for c in selector] for name, (fn, _) in MAPS.items()}
    for name, (_, mod) in MAPS.items():
        pv, sv = pvals[name], svals[name]
        diff = [(pv[i + 1] - pv[i]) % mod for i in range(len(pv) - 1)]
        streams.append({
            "name": f"diff_{name}",
            "text": "".join(encode(v, mod) for v in diff),
            # diff position i is anchored at original offset i (pair i, i+1)
            "offsets": list(range(len(diff))),
        })
        total, cumsum = 0, []
        for v in pv:
            total = (total + v) % mod
            cumsum.append(total)
        streams.append({
            "name": f"cumsum_{name}",
            "text": "".join(encode(v, mod) for v in cumsum),
            "offsets": list(range(len(cumsum))),
        })
        minus = [(a - b) % mod for a, b in zip(pv, sv)]
        streams.append({
            "name": f"payload_minus_selector_{name}",
            "text": "".join(encode(v, mod) for v in minus),
            "offsets": list(range(len(minus))),
        })
        plus = [(a + b) % mod for a, b in zip(pv, sv)]
        streams.append({
            "name": f"payload_plus_selector_{name}",
            "text": "".join(encode(v, mod) for v in plus),
            "offsets": list(range(len(plus))),
        })
    return streams


def extractions(streams: list[dict]) -> list[dict]:
    """Prime-indexed extraction, both index bases, offsets preserved."""
    out = []
    for s in streams:
        text, offsets = s["text"], s["offsets"]
        for base in (0, 1):
            idx = [i for i in range(len(text)) if is_prime(i + base)]
            out.append({
                "name": f"prime{base}based_extract_of_{s['name']}",
                "text": "".join(text[i] for i in idx),
                "original_indices": [offsets[i] for i in idx],
                "source_stream": s["name"],
                "index_base": base,
            })
    return out


def candidate_keys(material: bytes) -> dict[str, bytes]:
    return {
        "sha256": hashlib.sha256(material).digest(),
        "double_sha256": hashlib.sha256(hashlib.sha256(material).digest()).digest(),
        "sha256_reversed_bytes": hashlib.sha256(material[::-1]).digest(),
    }


def main() -> int:
    order = json.loads(ORDER_REPORT.read_text())
    payload, selector = order["payload"], order["selector"]
    assert len(payload) == len(selector) == 256

    control = key_to_addresses(CONTROL_KEY)
    control_pass = control == CONTROL_ADDRESSES

    base_streams = build_streams(payload, selector)
    extract_streams = extractions(base_streams)

    records, hits = [], []
    keys_checked = 0
    addresses_derived = 0

    def check(stream_name: str, material_label: str, material: bytes) -> None:
        nonlocal keys_checked, addresses_derived
        for deriv, key in candidate_keys(material).items():
            keys_checked += 1
            for style, address in key_to_addresses(key).items():
                addresses_derived += 1
                if address in TARGETS:
                    hits.append({
                        "stream": stream_name, "material": material_label,
                        "derivation": deriv, "serialization": style,
                        "address": address, "key_hex": key.hex(),
                    })

    for s in base_streams:
        material = s["text"].encode("ascii")
        records.append({
            "stream": s["name"], "kind": "letter_stream",
            "length": len(s["text"]),
            "material_sha256": hashlib.sha256(material).hexdigest(),
        })
        check(s["name"], "letter_ascii", material)

    for s in extract_streams:
        material = s["text"].encode("ascii")
        raw = bytes(map_a0(c) for c in s["text"])
        records.append({
            "stream": s["name"], "kind": "prime_extraction",
            "source_stream": s["source_stream"],
            "index_base": s["index_base"],
            "length": len(s["text"]),
            "original_indices": s["original_indices"],
            "material_sha256": hashlib.sha256(material).hexdigest(),
            "raw_index_value_bytes_sha256": hashlib.sha256(raw).hexdigest(),
        })
        check(s["name"], "letter_ascii", material)
        check(s["name"], "raw_a0_value_bytes", raw)

    report = {
        "agent": "A06",
        "experiment": "073-positional-decoder-2026-11-29",
        "source_order_report_primary_sha256": order.get("primary_sha256"),
        "payload_length": len(payload),
        "selector_length": len(selector),
        "payload_sha256": hashlib.sha256(payload.encode("ascii")).hexdigest(),
        "selector_sha256": hashlib.sha256(selector.encode("ascii")).hexdigest(),
        "bifid_square": SQUARE,
        "targets": TARGETS,
        "positive_control": {
            "key": "1 (32-byte big-endian)",
            "derived": control,
            "expected": CONTROL_ADDRESSES,
            "pass": control_pass,
        },
        "counts": {
            "base_letter_streams": len(base_streams),
            "extraction_letter_streams": len(extract_streams),
            "total_letter_streams": len(base_streams) + len(extract_streams),
            "total_materials": len(base_streams) + 2 * len(extract_streams),
            "candidate_keys_checked": keys_checked,
            "addresses_derived": addresses_derived,
            "target_comparisons": addresses_derived * len(TARGETS),
        },
        "streams": records,
        "hits": hits,
    }
    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT_OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(
        "A06 numeric: streams={total} materials={mats} keys={keys} "
        "addresses={addr} control_pass={cp} hits={hits}".format(
            total=report["counts"]["total_letter_streams"],
            mats=report["counts"]["total_materials"],
            keys=keys_checked, addr=addresses_derived,
            cp=control_pass, hits=len(hits),
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
