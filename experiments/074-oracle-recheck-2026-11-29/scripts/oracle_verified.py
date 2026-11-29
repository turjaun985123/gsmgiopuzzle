"""Verified shared oracle for Batch 002 / Experiment 074 — CI only.

Primary derivation uses the ``cryptography`` library's SECP256K1
implementation (``ec.derive_private_key``) — an implementation independent
of the pure-Python stdlib EC code copied through the Batch 001 (073)
probes from ``scripts/derive_address.py``. That stdlib code is reproduced
here verbatim (copied from ``a10_oracle_audit.py``) ONLY as an in-module
cross-check, so callers can assert that the two implementations agree at
the public-key byte level before trusting any address either produces.

Why this module exists: in Batch 001, A10's oracle audit passed the k=1
vectors (both serializations) but failed its k=2 compressed *address*
vector (the expected and derived addresses are recorded in
``experiments/073-positional-decoder-2026-11-29/results/a10_oracle_audit_report.json``;
neither is reproduced here, so neither can be mistaken for a trusted
constant of this module). That failure cannot distinguish "expected
address was wrong" from "stdlib EC math is wrong for k>1" at the
address level, because an address also passes through hash160 +
Base58Check. This module therefore pins truth at the **public-key byte
level** against published generator multiples (2G / 3G x-coordinates,
below), which isolate the EC math.

Trusted embedded vectors (public constants, not puzzle candidates):

- k=1 -> compressed   ``1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH``
- k=1 -> uncompressed ``1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm``
- 2G pubkey x = ``c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5``
- 3G pubkey x = ``f9308a019258c31049344f85f89d5229b531c845836f99b08601f113bce036f9``

The disputed A10 k=2 *address* is deliberately NOT embedded as trusted.
The self-check derives k=2 with ``cryptography`` and compares the derived
public-key x-coordinate against the 2G x constant above; the derived k=2
address is reported by callers as data only, never asserted here.

Importing (sibling scripts in this folder): scripts are run from the
repo root as ``python experiments/074-*/scripts/bXX.py``, so a plain
``import oracle_verified`` works only if this script's directory is on
``sys.path``. Sibling scripts must add it from ``__file__``, never from
the current working directory, e.g.::

    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import oracle_verified

This module itself performs no file, network, or cwd-dependent work.

Candidate-secret hygiene: this module derives addresses from whatever
scalar/material a caller passes, but never prints or persists any of it.
Callers must keep candidate materials as hashes/counts only, per the
investigation program.
"""

from __future__ import annotations

import hashlib

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

# --- secp256k1 domain parameters (public constants) ---

P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
GX = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
GY = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"

CURVE = ec.SECP256K1()

# --- embedded known vectors (see module docstring for provenance) ---

K1_ADDRESS_COMPRESSED = "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH"
K1_ADDRESS_UNCOMPRESSED = "1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm"
X_2G = "c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5"
X_3G = "f9308a019258c31049344f85f89d5229b531c845836f99b08601f113bce036f9"

KNOWN_VECTORS = (
    # (key label, scalar, serialization compressed?, expected address)
    ("k=1", 1, True, K1_ADDRESS_COMPRESSED),
    ("k=1", 1, False, K1_ADDRESS_UNCOMPRESSED),
)

KNOWN_PUBKEY_X = (
    # (point label, scalar, expected pubkey x-coordinate hex)
    ("2G", 2, X_2G),
    ("3G", 3, X_3G),
)


# --- validation / shared encoding helpers (hashing is not EC math) ---


def _validate_scalar(scalar: int) -> int:
    if not isinstance(scalar, int) or isinstance(scalar, bool):
        raise TypeError("scalar must be an int")
    if not 0 < scalar < N:
        raise ValueError("scalar outside secp256k1 range (0 < k < N)")
    return scalar


def is_valid_scalar(material: bytes) -> bool:
    """True iff ``material`` is exactly 32 bytes encoding 0 < k < N.

    Matches the ``is_valid_scalar`` helper used by the 073 probes.
    """
    return len(material) == 32 and 0 < int.from_bytes(material, "big") < N


def scalar_from_material(material: bytes) -> int:
    """Interpret candidate material bytes as a big-endian scalar.

    Raises ``ValueError`` unless the material is a valid 32-byte scalar,
    matching how the 073 probes gated materials before derivation.
    """
    if not is_valid_scalar(material):
        raise ValueError("material is not a valid 32-byte secp256k1 scalar")
    return int.from_bytes(material, "big")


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


def address_from_pubkey(pubkey: bytes) -> str:
    """P2PKH mainnet address for already-encoded public-key bytes."""
    return b58check(b"\x00" + hash160(pubkey))


# --- primary derivation: `cryptography` library SECP256K1 ---


def pubkey_bytes(scalar: int, compressed: bool = True) -> bytes:
    """Encoded public key for ``scalar`` via the `cryptography` library."""
    _validate_scalar(scalar)
    private_key = ec.derive_private_key(scalar, CURVE)
    fmt = (
        PublicFormat.CompressedPoint if compressed else PublicFormat.UncompressedPoint
    )
    return private_key.public_key().public_bytes(Encoding.X962, fmt)


def pubkey_x_hex(scalar: int) -> str:
    """Hex x-coordinate of ``scalar * G`` (serialization-independent)."""
    return pubkey_bytes(scalar, compressed=True)[1:].hex()


def address_from_scalar(scalar: int, compressed: bool = True) -> str:
    """P2PKH address for an integer scalar, via the primary derivation."""
    return address_from_pubkey(pubkey_bytes(scalar, compressed=compressed))


def address_from_material(material: bytes, compressed: bool = True) -> str:
    """P2PKH address for 32-byte candidate material (big-endian scalar).

    This is the verified-oracle counterpart of the 073 probes'
    ``key_bytes_to_address(key_bytes, compressed=...)``.
    """
    return address_from_scalar(scalar_from_material(material), compressed=compressed)


def addresses_from_material(material: bytes) -> dict[str, str]:
    """Both serializations for 32-byte candidate material."""
    return {
        "compressed": address_from_material(material, compressed=True),
        "uncompressed": address_from_material(material, compressed=False),
    }


# Compatibility aliases matching the names/signatures the 073 probes and
# ``scripts/derive_address.py`` used, so recheck scripts can swap the
# derivation source without restructuring their call sites.
def key_bytes_to_address(key: bytes, compressed: bool = True) -> str:
    return address_from_material(key, compressed=compressed)


def privkey_to_address(hexkey: str, compressed: bool = True) -> str:
    return address_from_material(bytes.fromhex(hexkey), compressed=compressed)


# --- stdlib cross-check: EC code copied from A10 / derive_address.py ---
#
# The functions below are the pure-Python implementation exactly as it
# appeared in experiments/073-.../scripts/a10_oracle_audit.py (itself
# copied from scripts/derive_address.py). They exist ONLY so callers can
# cross-check the primary derivation; nothing in the primary path above
# calls them.


def _stdlib_inv(a: int, m: int) -> int:
    return pow(a, m - 2, m)


def _stdlib_pt_add(ax, ay, bx, by):
    if ax is None:
        return bx, by
    if bx is None:
        return ax, ay
    if ax == bx and ay == by:
        lam = (3 * ax * ax) * _stdlib_inv(2 * ay, P) % P
    else:
        lam = (by - ay) * _stdlib_inv(bx - ax, P) % P
    rx = (lam * lam - ax - bx) % P
    ry = (lam * (ax - rx) - ay) % P
    return rx, ry


def _stdlib_scalar_mult(k: int):
    rx, ry = None, None
    qx, qy = GX, GY
    while k:
        if k & 1:
            rx, ry = _stdlib_pt_add(rx, ry, qx, qy)
        qx, qy = _stdlib_pt_add(qx, qy, qx, qy)
        k >>= 1
    return rx, ry


def pubkey_bytes_stdlib(scalar: int, compressed: bool = True) -> bytes:
    """Encoded public key for ``scalar`` via the copied stdlib EC code."""
    _validate_scalar(scalar)
    x, y = _stdlib_scalar_mult(scalar)
    if compressed:
        prefix = b"\x02" if y % 2 == 0 else b"\x03"
        return prefix + x.to_bytes(32, "big")
    return b"\x04" + x.to_bytes(32, "big") + y.to_bytes(32, "big")


def address_from_scalar_stdlib(scalar: int, compressed: bool = True) -> str:
    """P2PKH address via the copied stdlib EC code (cross-check only)."""
    return address_from_pubkey(pubkey_bytes_stdlib(scalar, compressed=compressed))


def cross_check_scalar(scalar: int) -> dict:
    """Compare primary vs stdlib pubkey bytes for one scalar.

    Returns a JSON-friendly dict; pubkey bytes are included because the
    scalars this is meant for in Batch 002 are public test scalars
    (k = 1..10, 2^128+1, sha256("causality")). Callers checking candidate
    materials must record only the ``agree`` booleans, never the bytes.
    """
    result = {"scalar": scalar, "agree": True}
    for label, compressed in (("compressed", True), ("uncompressed", False)):
        primary = pubkey_bytes(scalar, compressed=compressed)
        stdlib = pubkey_bytes_stdlib(scalar, compressed=compressed)
        result[f"pubkey_{label}_hex"] = primary.hex()
        result[f"pubkey_{label}_stdlib_hex"] = stdlib.hex()
        result[f"agree_{label}"] = primary == stdlib
        result["agree"] = result["agree"] and result[f"agree_{label}"]
    return result


def assert_agreement(scalar: int) -> None:
    """Raise ``AssertionError`` unless primary and stdlib agree exactly."""
    check = cross_check_scalar(scalar)
    if not check["agree"]:
        raise AssertionError(
            f"oracle disagreement at scalar {scalar}: "
            f"compressed agree={check['agree_compressed']}, "
            f"uncompressed agree={check['agree_uncompressed']}"
        )


# --- self-check against the embedded known vectors ---


def self_check() -> dict:
    """Run every embedded vector check and return a JSON-friendly dict.

    Checks: (1) k=1 addresses, both serializations, via the primary
    derivation; (2) 2G / 3G pubkey x-coordinates via the primary
    derivation — the k=2 check is this pubkey comparison, NOT the
    disputed A10 k=2 address; (3) primary-vs-stdlib pubkey agreement for
    k = 1, 2, 3. The derived k=2 address is included as data only.
    """
    address_results = []
    for label, scalar, compressed, expected in KNOWN_VECTORS:
        derived = address_from_scalar(scalar, compressed=compressed)
        address_results.append(
            {
                "key_label": label,
                "serialization": "compressed" if compressed else "uncompressed",
                "expected_address": expected,
                "derived_address": derived,
                "pass": derived == expected,
            }
        )

    pubkey_results = []
    for label, scalar, expected_x in KNOWN_PUBKEY_X:
        derived_x = pubkey_x_hex(scalar)
        pubkey_results.append(
            {
                "point_label": label,
                "expected_pubkey_x": expected_x,
                "derived_pubkey_x": derived_x,
                "pass": derived_x == expected_x,
            }
        )

    cross_results = []
    for scalar in (1, 2, 3):
        check = cross_check_scalar(scalar)
        cross_results.append(
            {
                "scalar": scalar,
                "agree_compressed": check["agree_compressed"],
                "agree_uncompressed": check["agree_uncompressed"],
                "agree": check["agree"],
            }
        )

    all_pass = (
        all(r["pass"] for r in address_results)
        and all(r["pass"] for r in pubkey_results)
        and all(r["agree"] for r in cross_results)
    )
    return {
        "oracle": "oracle_verified (primary: cryptography SECP256K1; "
        "cross-check: stdlib EC copied from A10)",
        "address_vectors": address_results,
        "pubkey_x_vectors": pubkey_results,
        "cross_checks": cross_results,
        "k2_derived_address_data_only": address_from_scalar(2, compressed=True),
        "k2_address_asserted": False,
        "all_pass": all_pass,
    }


if __name__ == "__main__":
    _result = self_check()
    print(f"oracle_verified self-check: all_pass={_result['all_pass']}")
    raise SystemExit(0 if _result["all_pass"] else 1)
