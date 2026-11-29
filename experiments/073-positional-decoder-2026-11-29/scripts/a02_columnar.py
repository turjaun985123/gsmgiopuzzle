"""A02 — Columnar transposition probe on even256 (Experiment 073, Batch 001).

Deterministic, stdlib-only. NOT run locally by the author; CI runs it.

Declared candidate rules (see ../agents/A02.md — pre-registered, complete):

  Widths (primary numbers only):  W = {7, 14, 16, 91, 103}
  Keys (exactly these):           LEAD, BTCSEED, SHAKMODEST
  Key order for key K, width w:   tile K cyclically to length w,
                                  order = column indices sorted by
                                  (tiled_letter, index).
  Directions (both):
    D1 "read-columns": write payload row-wise into the width-w grid,
                       read columns top-to-bottom in key order.
    D2 "fill-columns": exact inverse of D1 — split payload into columns
                       in key order (same column lengths), read row-wise.
  Transpositions: 5 widths x 3 keys x 2 directions = 30 outputs of
  256 letters each. Outputs are NOT deduplicated.

  Candidate-material forms (ONLY these, per transposed output):
    F1 "sha256":                 SHA-256 digest of the output ASCII bytes.
    F2 "sha256-reversed-digest": F1 digest with its 32 bytes reversed.
    F3 "first32-ascii":          first 32 ASCII bytes of the output as a
                                 big-endian scalar, only if 0 < k < N.
    F4 "last32-ascii":           last 32 ASCII bytes, same condition.
  Total: 30 x 4 = 120 candidate materials; each is checked against BOTH
  targets with BOTH compressed and uncompressed derivations
  (480 target comparisons).

  Positive control: scalar 1 must derive compressed
  1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH and uncompressed
  1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm. Reported as control_pass.

The report JSON contains counts, the control result, per-transposition
SHA-256 hashes of outputs, and a hits list with only fact-of-match plus
derivation parameters. No candidate key material is written.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths (resolved from this script's location, relative to the repo root)
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent          # experiments/073-.../scripts
EXPERIMENT_DIR = SCRIPT_DIR.parent                    # experiments/073-...
REPO_ROOT = EXPERIMENT_DIR.parents[1]                 # repo root
ORDER_REPORT = (
    REPO_ROOT
    / "experiments"
    / "072-prime-bit-selector-2026-10-14"
    / "order_report.json"
)
REPORT_OUT = EXPERIMENT_DIR / "results" / "a02_columnar_report.json"

# ---------------------------------------------------------------------------
# Declared parameters
# ---------------------------------------------------------------------------
WIDTHS = [7, 14, 16, 91, 103]
KEYS = ["LEAD", "BTCSEED", "SHAKMODEST"]
DIRECTIONS = ["read-columns", "fill-columns"]

TARGETS = [
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
]

# ---------------------------------------------------------------------------
# Pure-Python secp256k1 address derivation, copied from
# scripts/derive_address.py (stdlib only; no coincurve / base58 imports).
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


def key_bytes_to_address(key: bytes, compressed: bool = True) -> str:
    k = int.from_bytes(key, "big")
    x, y = scalar_mult(k)
    if compressed:
        prefix = b"\x02" if y % 2 == 0 else b"\x03"
        pubkey = prefix + x.to_bytes(32, "big")
    else:
        pubkey = b"\x04" + x.to_bytes(32, "big") + y.to_bytes(32, "big")
    return b58check(b"\x00" + hash160(pubkey))


def is_valid_scalar(key: bytes) -> bool:
    return len(key) == 32 and 0 < int.from_bytes(key, "big") < N


# ---------------------------------------------------------------------------
# Columnar transposition (declared rules only)
# ---------------------------------------------------------------------------
def column_lengths(n: int, w: int) -> list[int]:
    """Column lengths for a row-wise-filled n-cell grid of width w.

    rows = ceil(n / w); the last row holds r = n - (rows-1)*w cells, so
    columns 0..r-1 have `rows` cells and the rest have `rows - 1`.
    """
    rows = (n + w - 1) // w
    r = n - (rows - 1) * w
    return [rows if j < r else rows - 1 for j in range(w)]


def key_order(key: str, w: int) -> list[int]:
    """Reading order of columns: tile key cyclically to length w, sort
    column indices by (tiled letter, index)."""
    tiled = [key[i % len(key)] for i in range(w)]
    return sorted(range(w), key=lambda i: (tiled[i], i))


def transpose_read_columns(text: str, w: int, order: list[int]) -> str:
    """D1: write row-wise, read columns top-to-bottom in key order."""
    n = len(text)
    lengths = column_lengths(n, w)
    columns = []
    for j in range(w):
        columns.append("".join(text[row * w + j] for row in range(lengths[j])))
    return "".join(columns[j] for j in order)


def transpose_fill_columns(text: str, w: int, order: list[int]) -> str:
    """D2 (inverse of D1): split text into columns in key order using the
    same column lengths, place them in the grid, read row-wise."""
    n = len(text)
    lengths = column_lengths(n, w)
    columns: list[str] = [""] * w
    pos = 0
    for j in order:
        columns[j] = text[pos:pos + lengths[j]]
        pos += lengths[j]
    assert pos == n
    rows = max(lengths)
    out = []
    for row in range(rows):
        for j in range(w):
            if row < lengths[j]:
                out.append(columns[j][row])
    return "".join(out)


def transpose(text: str, w: int, order: list[int], direction: str) -> str:
    if direction == "read-columns":
        return transpose_read_columns(text, w, order)
    return transpose_fill_columns(text, w, order)


# ---------------------------------------------------------------------------
# Candidate-material forms (ONLY the declared forms)
# ---------------------------------------------------------------------------
def candidate_materials(output: str) -> dict[str, bytes]:
    """Declared forms F1-F4 for one transposed 256-letter output."""
    data = output.encode("ascii")
    digest = hashlib.sha256(data).digest()
    forms: dict[str, bytes] = {
        "sha256": digest,                      # F1
        "sha256-reversed-digest": digest[::-1],  # F2
    }
    if len(data) >= 32:
        # F3 / F4: raw ASCII bytes, only when they form a valid scalar.
        first32 = data[:32]
        if is_valid_scalar(first32):
            forms["first32-ascii"] = first32
        last32 = data[-32:]
        if is_valid_scalar(last32):
            forms["last32-ascii"] = last32
    return forms


# ---------------------------------------------------------------------------
# Positive control
# ---------------------------------------------------------------------------
def run_control() -> bool:
    key_one = (1).to_bytes(32, "big")
    compressed = key_bytes_to_address(key_one, compressed=True)
    uncompressed = key_bytes_to_address(key_one, compressed=False)
    return (
        compressed == "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH"
        and uncompressed == "1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm"
    )


# ---------------------------------------------------------------------------
# Main probe
# ---------------------------------------------------------------------------
def main() -> int:
    with ORDER_REPORT.open("r", encoding="utf-8") as fh:
        order_data = json.load(fh)
    payload = order_data["payload"]
    selector = order_data["selector"]
    assert isinstance(payload, str) and len(payload) == 256, "payload must be 256 chars"
    assert isinstance(selector, str) and len(selector) == 256, "selector must be 256 chars"

    control_pass = run_control()

    hits: list[dict] = []
    records: list[dict] = []
    total_materials = 0
    total_valid_scalars = 0
    total_derivations = 0
    total_comparisons = 0

    for w in WIDTHS:
        for key in KEYS:
            order = key_order(key, w)
            for direction in DIRECTIONS:
                output = transpose(payload, w, order, direction)
                assert len(output) == 256
                assert sorted(output) == sorted(payload)  # permutation sanity
                forms = candidate_materials(output)
                valid_here = 0
                for form_name, material in forms.items():
                    total_materials += 1
                    if not is_valid_scalar(material):
                        continue
                    valid_here += 1
                    total_valid_scalars += 1
                    for compressed in (True, False):
                        address = key_bytes_to_address(material, compressed=compressed)
                        total_derivations += 1
                        for target in TARGETS:
                            total_comparisons += 1
                            if address == target:
                                hits.append({
                                    "match": True,
                                    "target": target,
                                    "serialization": (
                                        "compressed" if compressed else "uncompressed"
                                    ),
                                    "derivation": {
                                        "width": w,
                                        "key": key,
                                        "direction": direction,
                                        "form": form_name,
                                    },
                                })
                records.append({
                    "width": w,
                    "key": key,
                    "direction": direction,
                    "output_sha256": hashlib.sha256(
                        output.encode("ascii")
                    ).hexdigest(),
                    "materials": len(forms),
                    "valid_scalars": valid_here,
                })

    report = {
        "agent": "A02",
        "experiment": "073-positional-decoder-2026-11-29",
        "probe": "columnar transposition on even256",
        "source": "experiments/072-prime-bit-selector-2026-10-14/order_report.json",
        "payload_sha256": hashlib.sha256(payload.encode("ascii")).hexdigest(),
        "parameters": {
            "widths": WIDTHS,
            "keys": KEYS,
            "directions": DIRECTIONS,
            "forms": ["sha256", "sha256-reversed-digest",
                      "first32-ascii", "last32-ascii"],
            "targets": TARGETS,
            "serializations": ["compressed", "uncompressed"],
        },
        "counts": {
            "transpositions": len(records),
            "candidate_materials": total_materials,
            "valid_scalars": total_valid_scalars,
            "address_derivations": total_derivations,
            "target_comparisons": total_comparisons,
        },
        "control_pass": control_pass,
        "hits": hits,
        "transpositions_detail": records,
    }

    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    with REPORT_OUT.open("w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, sort_keys=True)
        fh.write("\n")

    print(
        "A02 columnar: transpositions={t} materials={m} valid_scalars={v} "
        "comparisons={c} control_pass={cp} hits={h}".format(
            t=len(records),
            m=total_materials,
            v=total_valid_scalars,
            c=total_comparisons,
            cp=control_pass,
            h=len(hits),
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
