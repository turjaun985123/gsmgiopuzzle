"""B01 oracle cross-check — Batch 002 / Experiment 074, Priority 0. CI only.

Settles, at the public-key byte level, whether the Batch 001 shared stdlib
secp256k1 derivation or A10's embedded k=2 compressed known vector is wrong.

Implementations compared, per PROTOCOL.md Priority 0:

- Implementation X: the stdlib EC code as used in Batch 001 probes, copied
  verbatim (derivation logic) from
  ``experiments/073-positional-decoder-2026-11-29/scripts/a10_oracle_audit.py``
  (itself copied from ``scripts/derive_address.py``).
- Implementation Y: the ``cryptography`` library's SECP256K1
  (``ec.derive_private_key``) — an independent EC implementation. Y's
  addresses are produced by feeding Y's public-key bytes through the same
  stdlib hash160/Base58Check pipeline as X, so any X/Y address difference
  is attributable to the EC public key, not to the address encoding.
- Implementation Z: the repo ``scripts/derive_address.py``, imported and
  used at address level only (it exposes no public-key API).

Scalars tested (pre-registered in PROTOCOL.md): k = 1..10, k = 2**128 + 1,
and sha256("causality") interpreted as a big-endian integer scalar. The
causality scalar is a published puzzle constant (Phase 2 password hash),
not a candidate secret; the report carries its addresses and public keys
only, plus the scalar's own SHA-256 definition, which anyone can recompute.

Embedded known vectors (positive controls + pubkey constants):

- k=1 compressed address   1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH
- k=1 uncompressed address 1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm
- 2G public-key x coordinate
  c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5
- 3G public-key x coordinate
  f9308a019258c31049344f85f89d5229b531c845836f99b08601f113bce036f9

Additionally, A10's claimed k=2 compressed address
(1CUNEBjYrCn2y1SdiUMohaKUi4wpP326Lb) is recorded as a *claimed* vector and
checked against X, Y and Z, and the report records which tested scalar (if
any) actually derives that address — a diagnostic that identifies a
mislabelled vector without assuming the answer in advance.

Verdict rule (pre-registered): whichever implementation disagrees with the
independent library AND the known public-key constants is named defective
in the report's ``verdict`` field. If X, Y and Z all agree with each other
and with the public-key constants and the k=1 address vectors, but A10's
claimed k=2 address agrees with none of them, the verdict names the
embedded A10 k=2 vector — not any implementation — as defective.

Exit-code choice (stated here and in agents/B01.md): the script exits 0
when it runs to completion, whatever the verdict — the verdict is data,
not an exit failure — EXCEPT that an X/Y public-key disagreement exits 1
so CI flags a genuine inter-implementation divergence. A script error
(import failure, exception, out-of-range scalar) exits 2 and writes no
verdict. No network, no candidate materials, deterministic.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Implementation X — stdlib EC code, copied from Batch 001's
# a10_oracle_audit.py (derivation logic verbatim).
# ---------------------------------------------------------------------------

P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
GX = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
GY = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def inv(a: int, m: int) -> int:
    return pow(a, m - 2, m)


def pt_add(ax: int | None, ay: int | None, bx: int | None, by: int | None):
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


def x_pubkey(k: int, compressed: bool) -> bytes:
    """Implementation X public-key bytes for scalar k."""
    x, y = scalar_mult(k)
    if compressed:
        prefix = b"\x02" if y % 2 == 0 else b"\x03"
        return prefix + x.to_bytes(32, "big")
    return b"\x04" + x.to_bytes(32, "big") + y.to_bytes(32, "big")


def address_from_pubkey(pubkey: bytes) -> str:
    """Shared stdlib hash160/Base58Check pipeline (X's own pipeline)."""
    return b58check(b"\x00" + hash160(pubkey))


# ---------------------------------------------------------------------------
# Implementation Y — `cryptography` library SECP256K1.
# ---------------------------------------------------------------------------

def y_pubkey(k: int, compressed: bool) -> bytes:
    """Implementation Y public-key bytes for scalar k (SEC 1 encoding)."""
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

    private_key = ec.derive_private_key(k, ec.SECP256K1())
    fmt = PublicFormat.CompressedPoint if compressed else PublicFormat.UncompressedPoint
    return private_key.public_key().public_bytes(Encoding.X962, fmt)


# ---------------------------------------------------------------------------
# Implementation Z — repo scripts/derive_address.py, address level only.
# ---------------------------------------------------------------------------

def load_z_module(repo_root: Path):
    z_path = repo_root / "scripts" / "derive_address.py"
    spec = importlib.util.spec_from_file_location("derive_address_z", z_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load Implementation Z from {z_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------------------
# Known vectors / claimed vector.
# ---------------------------------------------------------------------------

K1_COMPRESSED_ADDRESS = "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH"
K1_UNCOMPRESSED_ADDRESS = "1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm"
G2_X_HEX = "c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5"
G3_X_HEX = "f9308a019258c31049344f85f89d5229b531c845836f99b08601f113bce036f9"
# A10's claimed (not pre-accepted) k=2 compressed address, Batch 001 result:
A10_CLAIMED_K2_COMPRESSED_ADDRESS = "1CUNEBjYrCn2y1SdiUMohaKUi4wpP326Lb"


def build_scalars() -> list[dict]:
    scalars = [{"label": f"k={k}", "k": k} for k in range(1, 11)]
    scalars.append({"label": "k=2^128+1", "k": 2**128 + 1})
    causality_digest = hashlib.sha256(b"causality").digest()
    scalars.append(
        {
            "label": 'sha256("causality")',
            "k": int.from_bytes(causality_digest, "big"),
            "definition": (
                "big-endian integer of sha256(b\"causality\"); "
                f"digest hex {causality_digest.hex()}"
            ),
        }
    )
    return scalars


def main() -> int:
    try:
        return run()
    except Exception as exc:  # script error: no verdict is written
        print(f"B01 oracle cross-check: SCRIPT ERROR: {type(exc).__name__}: {exc}")
        return 2


def run() -> int:
    script_path = Path(__file__).resolve()
    experiment_dir = script_path.parents[1]
    repo_root = script_path.parents[3]
    results_dir = experiment_dir / "results"

    z_module = load_z_module(repo_root)

    per_scalar = []
    for entry in build_scalars():
        k = entry["k"]
        if not 0 < k < N:
            raise ValueError(f"scalar out of range for label {entry['label']}")
        hexkey = f"{k:064x}"

        x_comp = x_pubkey(k, compressed=True)
        x_uncomp = x_pubkey(k, compressed=False)
        y_comp = y_pubkey(k, compressed=True)
        y_uncomp = y_pubkey(k, compressed=False)

        addr_x_comp = address_from_pubkey(x_comp)
        addr_x_uncomp = address_from_pubkey(x_uncomp)
        addr_y_comp = address_from_pubkey(y_comp)
        addr_y_uncomp = address_from_pubkey(y_uncomp)
        addr_z_comp = z_module.privkey_to_address(hexkey, compressed=True)
        addr_z_uncomp = z_module.privkey_to_address(hexkey, compressed=False)

        per_scalar.append(
            {
                "label": entry["label"],
                "definition": entry.get(
                    "definition", "small integer scalar" if k <= 10 else "2**128 + 1"
                ),
                "scalar_hex": hexkey,
                "pubkey_x_compressed_hex": x_comp.hex(),
                "pubkey_y_compressed_hex": y_comp.hex(),
                "pubkey_x_y_compressed_identical": x_comp == y_comp,
                "pubkey_x_uncompressed_hex": x_uncomp.hex(),
                "pubkey_y_uncompressed_hex": y_uncomp.hex(),
                "pubkey_x_y_uncompressed_identical": x_uncomp == y_uncomp,
                "pubkey_x_coordinate_hex": x_comp[1:].hex(),
                "address_x_compressed": addr_x_comp,
                "address_y_compressed": addr_y_comp,
                "address_z_compressed": addr_z_comp,
                "address_x_uncompressed": addr_x_uncomp,
                "address_y_uncompressed": addr_y_uncomp,
                "address_z_uncompressed": addr_z_uncomp,
                "all_addresses_agree_compressed": addr_x_comp == addr_y_comp == addr_z_comp,
                "all_addresses_agree_uncompressed": (
                    addr_x_uncomp == addr_y_uncomp == addr_z_uncomp
                ),
            }
        )

    by_label = {row["label"]: row for row in per_scalar}

    # --- Known-vector agreement (positive controls + pubkey constants) ---
    def x_coord(label: str, impl: str) -> str:
        # Compressed pubkey is prefix byte + 32-byte x coordinate, for both
        # X (constructed that way) and Y (SEC 1 CompressedPoint).
        return by_label[label][f"pubkey_{impl}_compressed_hex"][2:]

    known_vectors = [
        {
            "vector": "k=1 compressed address",
            "expected": K1_COMPRESSED_ADDRESS,
            "x": by_label["k=1"]["address_x_compressed"],
            "y": by_label["k=1"]["address_y_compressed"],
            "z": by_label["k=1"]["address_z_compressed"],
        },
        {
            "vector": "k=1 uncompressed address",
            "expected": K1_UNCOMPRESSED_ADDRESS,
            "x": by_label["k=1"]["address_x_uncompressed"],
            "y": by_label["k=1"]["address_y_uncompressed"],
            "z": by_label["k=1"]["address_z_uncompressed"],
        },
        {
            "vector": "2G pubkey x coordinate",
            "expected": G2_X_HEX,
            "x": x_coord("k=2", "x"),
            "y": x_coord("k=2", "y"),
            "z": None,  # Z exposes addresses only, no public keys
        },
        {
            "vector": "3G pubkey x coordinate",
            "expected": G3_X_HEX,
            "x": x_coord("k=3", "x"),
            "y": x_coord("k=3", "y"),
            "z": None,
        },
    ]
    for vec in known_vectors:
        vec["x_pass"] = vec["x"] == vec["expected"]
        vec["y_pass"] = vec["y"] == vec["expected"]
        vec["z_pass"] = None if vec["z"] is None else vec["z"] == vec["expected"]

    x_matches_constants = all(v["x_pass"] for v in known_vectors)
    y_matches_constants = all(v["y_pass"] for v in known_vectors)
    # Z is judged on the address vectors only (it exposes no pubkeys).
    z_matches_address_vectors = all(
        v["z_pass"] for v in known_vectors if v["z_pass"] is not None
    )

    # --- A10 claimed k=2 vector: diagnostic ---
    claimed_matches = [
        row["label"]
        for row in per_scalar
        if row["address_x_compressed"] == A10_CLAIMED_K2_COMPRESSED_ADDRESS
    ]
    a10_claimed = {
        "claimed_for": "k=2, compressed",
        "claimed_address": A10_CLAIMED_K2_COMPRESSED_ADDRESS,
        "x_k2_compressed_address": by_label["k=2"]["address_x_compressed"],
        "y_k2_compressed_address": by_label["k=2"]["address_y_compressed"],
        "z_k2_compressed_address": by_label["k=2"]["address_z_compressed"],
        "claimed_matches_x_y_z_at_k2": (
            by_label["k=2"]["address_x_compressed"]
            == by_label["k=2"]["address_y_compressed"]
            == by_label["k=2"]["address_z_compressed"]
            == A10_CLAIMED_K2_COMPRESSED_ADDRESS
        ),
        "claimed_address_actually_derived_by_tested_scalars": claimed_matches,
    }

    # --- Cross-implementation agreement ---
    xy_pubkey_disagree = any(
        not row["pubkey_x_y_compressed_identical"]
        or not row["pubkey_x_y_uncompressed_identical"]
        for row in per_scalar
    )
    z_address_disagree = any(
        not row["all_addresses_agree_compressed"]
        or not row["all_addresses_agree_uncompressed"]
        for row in per_scalar
    )

    # --- Verdict: name the defective implementation (or defective vector) ---
    if xy_pubkey_disagree:
        if not x_matches_constants and y_matches_constants:
            verdict = "X_stdlib_batch001_defective"
        elif x_matches_constants and not y_matches_constants:
            verdict = "Y_cryptography_defective"
        else:
            verdict = "unresolved_X_Y_disagreement_neither_matches_constants_uniquely"
    elif z_address_disagree:
        verdict = "Z_derive_address_py_defective_at_address_level"
    elif not a10_claimed["claimed_matches_x_y_z_at_k2"]:
        verdict = "embedded_A10_k2_compressed_known_vector_defective_no_implementation_defective"
    else:
        verdict = "none_all_implementations_and_vectors_agree"

    report = {
        "agent": "B01",
        "experiment": "074-oracle-recheck-2026-11-29",
        "assignment": "Priority-0 oracle cross-check (PROTOCOL.md)",
        "implementations": {
            "X": "stdlib EC copied from 073 scripts/a10_oracle_audit.py",
            "Y": "cryptography library SECP256K1 (ec.derive_private_key); "
            "addresses via the shared stdlib hash160/Base58Check pipeline",
            "Z": "repo scripts/derive_address.py, address level only",
        },
        "scalars_tested": [row["label"] for row in per_scalar],
        "per_scalar": per_scalar,
        "known_vectors": known_vectors,
        "positive_controls": {
            "k1_compressed_address_pass": known_vectors[0]["x_pass"]
            and known_vectors[0]["y_pass"]
            and known_vectors[0]["z_pass"],
            "k1_uncompressed_address_pass": known_vectors[1]["x_pass"]
            and known_vectors[1]["y_pass"]
            and known_vectors[1]["z_pass"],
        },
        "a10_claimed_k2_vector": a10_claimed,
        "agreement": {
            "x_y_pubkeys_identical_all_scalars": not xy_pubkey_disagree,
            "z_addresses_match_x_y_all_scalars": not z_address_disagree,
            "x_matches_known_vectors_and_pubkey_constants": x_matches_constants,
            "y_matches_known_vectors_and_pubkey_constants": y_matches_constants,
            "z_matches_known_address_vectors": z_matches_address_vectors,
        },
        "verdict": verdict,
        "exit_code_rule": (
            "0 on completion regardless of verdict, except 1 if X and Y "
            "public keys disagree; 2 on script error (no report written)"
        ),
    }

    results_dir.mkdir(parents=True, exist_ok=True)
    out_path = results_dir / "b01_oracle_crosscheck_report.json"
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(
        "B01 oracle cross-check: "
        f"scalars {len(per_scalar)}; X/Y pubkeys identical "
        f"{not xy_pubkey_disagree}; Z addresses agree {not z_address_disagree}; "
        f"verdict {verdict}; report {out_path.name}"
    )
    return 1 if xy_pubkey_disagree else 0


if __name__ == "__main__":
    sys.exit(main())
