"""A10 prize-gate oracle audit — CI only. Stdlib only, no network.

Re-derives P2PKH addresses with the pure-Python implementation copied from
``scripts/derive_address.py`` and checks them against public, independently
published secp256k1 test vectors (known keys 1 and 2 — not puzzle
candidates). Then scans every other batch script in this directory for
banned leak tokens and for the two prize target strings, character for
character. Writes ``results/a10_oracle_audit_report.json`` and prints a
one-line summary. No candidate key is ever printed or written: the report
carries labels, addresses (public vectors / targets), booleans and counts
only.

Note: the 069 ``offline_oracle.py`` CONTROLS entry labelled "causality"
(address 1Jqq37KkZEt4F3Dt6qXdtyiMEFBBdawbkJ) is intentionally NOT checked
here — that source never states the exact key material deriving it, so it
cannot serve as a pinned positive control until documented. See agents/A10.md.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

# --- secp256k1 / P2PKH derivation, copied from scripts/derive_address.py ---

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


def privkey_to_address(hexkey: str, compressed: bool = True) -> str:
    k = int.from_bytes(bytes.fromhex(hexkey), "big")
    x, y = scalar_mult(k)
    if compressed:
        prefix = b"\x02" if y % 2 == 0 else b"\x03"
        pubkey = prefix + x.to_bytes(32, "big")
    else:
        pubkey = b"\x04" + x.to_bytes(32, "big") + y.to_bytes(32, "big")
    return b58check(b"\x00" + hash160(pubkey))


# --- audit configuration ---

TARGETS = (
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
)

# Public test vectors: (key label, key hex, serialization, expected address).
# Keys 1 and 2 are published constants, not puzzle candidates.
VECTORS = (
    ("k=1", "0000000000000000000000000000000000000000000000000000000000000001",
     True, "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH"),
    ("k=1", "0000000000000000000000000000000000000000000000000000000000000001",
     False, "1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm"),
    ("k=2", "0000000000000000000000000000000000000000000000000000000000000002",
     True, "1CUNEBjYrCn2y1SdiUMohaKUi4wpP326Lb"),
)

BANNED_TOKENS = ("socket", "requests", "urllib", "subprocess", "os.system")


def main() -> int:
    experiment_dir = Path(__file__).resolve().parents[1]
    scripts_dir = Path(__file__).resolve().parent
    results_dir = experiment_dir / "results"

    vector_results = []
    for label, hexkey, compressed, expected in VECTORS:
        derived = privkey_to_address(hexkey, compressed=compressed)
        vector_results.append({
            "key_label": label,
            "serialization": "compressed" if compressed else "uncompressed",
            "expected_address": expected,
            "derived_address": derived,
            "pass": derived == expected,
        })
    vectors_passed = sum(1 for v in vector_results if v["pass"])

    # Scan sibling batch scripts. This file is excluded: its BANNED_TOKENS
    # literals would otherwise self-trigger the substring scan.
    script_results = []
    for path in sorted(scripts_dir.glob("*.py")):
        if path.resolve() == Path(__file__).resolve():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        script_results.append({
            "file": path.name,
            "banned_tokens_found": [t for t in BANNED_TOKENS if t in text],
            "targets_present": {t: (t in text) for t in TARGETS},
            "both_targets_present": all(t in text for t in TARGETS),
        })
    banned_files = sum(1 for s in script_results if s["banned_tokens_found"])
    target_complete = sum(1 for s in script_results if s["both_targets_present"])

    report = {
        "agent": "A10",
        "audit": "prize-gate oracle audit",
        "targets": list(TARGETS),
        "known_vectors": vector_results,
        "known_vectors_passed": vectors_passed,
        "known_vectors_total": len(vector_results),
        "causality_control": (
            "omitted: 069 offline_oracle CONTROLS labels address "
            "1Jqq37KkZEt4F3Dt6qXdtyiMEFBBdawbkJ as 'causality' but never "
            "states its exact key material; see agents/A10.md section 3"
        ),
        "dependency_risk": (
            "069 offline_oracle.py imports base58 and coincurve; neither is "
            "declared in pyproject.toml dependencies (cryptography is). "
            "This audit script is stdlib-only and unaffected."
        ),
        "script_scan": script_results,
        "scripts_scanned": len(script_results),
        "scripts_with_banned_tokens": banned_files,
        "scripts_with_both_targets": target_complete,
    }

    results_dir.mkdir(parents=True, exist_ok=True)
    out_path = results_dir / "a10_oracle_audit_report.json"
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(
        "A10 oracle audit: "
        f"vectors {vectors_passed}/{len(vector_results)} passed; "
        f"scripts scanned {len(script_results)}; "
        f"banned-token files {banned_files}; "
        f"both-targets scripts {target_complete}/{len(script_results)}; "
        f"report {out_path.name}"
    )
    return 0 if vectors_passed == len(vector_results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
