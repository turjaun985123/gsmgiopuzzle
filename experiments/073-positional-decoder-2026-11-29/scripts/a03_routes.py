"""A03 probe (Batch 001 / Experiment 073): route/path readings of even256.

Pre-registered in agents/A03.md. Loads payload/selector from experiment
072's order_report.json, reads the payload on a 16x16 grid (the only
primary-justified grid: 256 = 16^2 and 072 groups even256 as 16 rows of
16) along 22 deterministic paths (2 serpentine, 16 spiral, 4 diagonal
boustrophedon; knight tours omitted -- no primary-supported tour exists),
and for each path output tests exactly two candidate materials:
sha256(output ascii) and sha256(reversed output ascii).

Address derivation is a pure-Python, stdlib-only copy of
scripts/derive_address.py. Both prize targets are checked in both
serializations (compressed + uncompressed). A positive control
(private key 1) is verified before candidates are counted.

Writes results/a03_routes_report.json (hashes/counts only; no candidate
material or path output text is stored) and prints a one-line summary.
No network access.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

# ---------------------------------------------------------------------------
# Address derivation: copied from scripts/derive_address.py (pure Python,
# stdlib only). Do not "improve"; byte-equivalence with that file is the
# point -- it is the batch's settled derivation code.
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


def privkey_bytes_to_address(key: bytes, compressed: bool = True) -> str:
    k = int.from_bytes(key, "big")
    x, y = scalar_mult(k)
    if compressed:
        prefix = b"\x02" if y % 2 == 0 else b"\x03"
        pubkey = prefix + x.to_bytes(32, "big")
    else:
        pubkey = b"\x04" + x.to_bytes(32, "big") + y.to_bytes(32, "big")
    return b58check(b"\x00" + hash160(pubkey))


# ---------------------------------------------------------------------------
# Fixed batch constants (PROTOCOL.md / agents/A03.md)
# ---------------------------------------------------------------------------

TARGETS = (
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
)
CONTROL_KEY = (1).to_bytes(32, "big")
CONTROL_ADDRESSES = {
    "compressed": "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH",
    "uncompressed": "1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm",
}
SIDE = 16
CELLS = SIDE * SIDE  # 256


def cell_index(r: int, c: int) -> int:
    return SIDE * r + c


# ---------------------------------------------------------------------------
# Paths. Each returns a list of 256 payload indices (a permutation of
# range(256)); the probe asserts that invariant for every path.
# ---------------------------------------------------------------------------

def path_row_serpentine() -> list[int]:
    order: list[int] = []
    for r in range(SIDE):
        cols = range(SIDE) if r % 2 == 0 else range(SIDE - 1, -1, -1)
        order.extend(cell_index(r, c) for c in cols)
    return order


def path_col_serpentine() -> list[int]:
    order: list[int] = []
    for c in range(SIDE):
        rows = range(SIDE) if c % 2 == 0 else range(SIDE - 1, -1, -1)
        order.extend(cell_index(r, c) for r in rows)
    return order


# Corner start cells and initial headings (dr, dc), row increasing downward.
_CORNERS = {"TL": (0, 0), "TR": (0, SIDE - 1),
            "BR": (SIDE - 1, SIDE - 1), "BL": (SIDE - 1, 0)}
_HEADINGS = {
    # clockwise perimeter direction from each corner
    ("cw", "TL"): (0, 1), ("cw", "TR"): (1, 0),
    ("cw", "BR"): (0, -1), ("cw", "BL"): (-1, 0),
    # counterclockwise perimeter direction from each corner
    ("ccw", "TL"): (1, 0), ("ccw", "BL"): (0, 1),
    ("ccw", "BR"): (-1, 0), ("ccw", "TR"): (0, -1),
}


def _spiral_inward(rotation: str, corner: str) -> list[int]:
    r, c = _CORNERS[corner]
    dr, dc = _HEADINGS[(rotation, corner)]
    visited: set[tuple[int, int]] = set()
    order: list[int] = []
    for _ in range(CELLS):
        order.append(cell_index(r, c))
        visited.add((r, c))
        nr, nc = r + dr, c + dc
        if not (0 <= nr < SIDE and 0 <= nc < SIDE) or (nr, nc) in visited:
            # Turn once: right for clockwise, left for counterclockwise
            # (screen coordinates, row axis pointing down).
            if rotation == "cw":
                dr, dc = dc, -dr
            else:
                dr, dc = -dc, dr
            nr, nc = r + dr, c + dc
        r, c = nr, nc
    return order


def spiral_paths() -> dict[str, list[int]]:
    paths: dict[str, list[int]] = {}
    for rotation in ("cw", "ccw"):
        for corner in ("TL", "TR", "BR", "BL"):
            inward = _spiral_inward(rotation, corner)
            paths[f"spiral_in_{rotation}_{corner}"] = inward
            # Outward = exact reverse traversal of the inward twin
            # (declared in A03.md; duplicates its reversed material).
            paths[f"spiral_out_{rotation}_{corner}"] = inward[::-1]
    return paths


def _diag_anti(descending: bool) -> list[int]:
    order: list[int] = []
    sums = range(2 * SIDE - 2, -1, -1) if descending else range(2 * SIDE - 1)
    for s in sums:
        cells = [(r, s - r) for r in range(SIDE) if 0 <= s - r < SIDE]
        if s % 2 == 1:
            cells.reverse()
        order.extend(cell_index(r, c) for r, c in cells)
    return order


def _diag_main(descending: bool) -> list[int]:
    order: list[int] = []
    diffs = (range(SIDE - 1, -SIDE, -1) if descending
             else range(-(SIDE - 1), SIDE))
    for d in diffs:
        k = d + (SIDE - 1)
        cells = [(r, r + d) for r in range(SIDE) if 0 <= r + d < SIDE]
        if k % 2 == 1:
            cells.reverse()
        order.extend(cell_index(r, c) for r, c in cells)
    return order


def all_paths() -> dict[str, list[int]]:
    paths: dict[str, list[int]] = {
        "row_serpentine": path_row_serpentine(),
        "col_serpentine": path_col_serpentine(),
    }
    paths.update(spiral_paths())
    paths["diag_anti_down"] = _diag_anti(descending=False)
    paths["diag_anti_up"] = _diag_anti(descending=True)
    paths["diag_main_down"] = _diag_main(descending=False)
    paths["diag_main_up"] = _diag_main(descending=True)
    # Knight tours: omitted -- no primary-supported deterministic tour
    # exists; see agents/A03.md.
    return paths


# ---------------------------------------------------------------------------
# Probe
# ---------------------------------------------------------------------------

def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check_material(key: bytes) -> list[dict]:
    """Derive both serializations; return any exact target hits."""
    hits = []
    for compressed in (True, False):
        address = privkey_bytes_to_address(key, compressed=compressed)
        if address in TARGETS:
            hits.append({
                "target": address,
                "serialization": "compressed" if compressed else "uncompressed",
                # Recorded only on an exact prize hit (069 oracle convention).
                "key_hex": key.hex(),
            })
    return hits


def main() -> int:
    here = Path(__file__).resolve()
    experiment_dir = here.parents[1]
    source_path = (here.parents[2]
                   / "072-prime-bit-selector-2026-10-14" / "order_report.json")
    source = json.loads(source_path.read_text(encoding="utf-8"))
    payload: str = source["payload"]
    selector: str = source["selector"]

    # Paired-source integrity checks (selector is validated, not path-read).
    assert len(payload) == CELLS, f"payload length {len(payload)} != 256"
    assert len(selector) == CELLS, f"selector length {len(selector)} != 256"
    assert set(selector) <= set("BCDE"), "selector alphabet outside B/C/D/E"

    # Positive control: private key 1, both serializations.
    control = {
        style: privkey_bytes_to_address(CONTROL_KEY, compressed=(style == "compressed"))
        for style in ("compressed", "uncompressed")
    }
    control_pass = control == CONTROL_ADDRESSES

    paths = all_paths()
    path_records = []
    all_hits: list[dict] = []
    material_ids: list[str] = []
    candidates = 0
    invalid_scalars = 0
    comparisons = 0

    for name, order in paths.items():
        assert sorted(order) == list(range(CELLS)), f"{name} is not a permutation"
        output = "".join(payload[i] for i in order)
        assert len(output) == CELLS
        forms: dict[str, dict] = {}
        for form, text in (("sha256_output", output),
                           ("sha256_reversed_output", output[::-1])):
            material = hashlib.sha256(text.encode("ascii")).digest()
            candidates += 1
            # Identifier only: double hash, so no candidate material is stored.
            material_id = sha256_hex(material)
            material_ids.append(material_id)
            value = int.from_bytes(material, "big")
            valid = 0 < value < N
            hits: list[dict] = []
            if valid:
                comparisons += len(TARGETS) * 2
                hits = check_material(material)
                all_hits.extend({"path": name, "form": form, **hit}
                                for hit in hits)
            else:
                invalid_scalars += 1
            forms[form] = {
                "material_double_sha256": material_id,
                "valid_scalar": valid,
                "hits": hits,
            }
        path_records.append({
            "path": name,
            "output_length": len(output),
            "output_double_sha256": sha256_hex(
                hashlib.sha256(output.encode("ascii")).digest()),
            "order_first_16_indices": order[:16],
            "forms": forms,
        })

    report = {
        "experiment": "073-positional-decoder-2026-11-29",
        "agent": "A03",
        "probe": "scripts/a03_routes.py",
        "source": {
            "file": "experiments/072-prime-bit-selector-2026-10-14/order_report.json",
            "primary_sha256": source.get("primary_sha256"),
            "payload_length": len(payload),
            "payload_sha256": sha256_hex(payload.encode("ascii")),
            "selector_length": len(selector),
            "selector_sha256": sha256_hex(selector.encode("ascii")),
            "selector_path_read": False,
        },
        "grid": {"rows": SIDE, "cols": SIDE,
                 "justification": "256 = 16^2; 072 row_sizes are 16 x 16; "
                                  "no other grid size is primary-justified"},
        "targets": list(TARGETS),
        "serializations": ["compressed", "uncompressed"],
        "positive_control": {
            "key": "1 (32-byte big-endian)",
            "expected": CONTROL_ADDRESSES,
            "derived": control,
            "pass": control_pass,
        },
        "counts": {
            "paths": len(paths),
            "path_outputs": len(path_records),
            "materials_per_output": 2,
            "candidate_materials_generated": candidates,
            "candidate_materials_unique_by_double_sha256": len(set(material_ids)),
            "invalid_scalars": invalid_scalars,
            "address_comparisons": comparisons,
            "hits": len(all_hits),
        },
        "knight_tours": "omitted: no primary-supported deterministic tour "
                        "(see agents/A03.md)",
        "paths": path_records,
        "hits": all_hits,
    }

    out_path = experiment_dir / "results" / "a03_routes_report.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(
        "A03 routes: control_pass={cp} paths={p} candidates={c} "
        "unique={u} invalid={i} comparisons={n} hits={h}".format(
            cp=control_pass,
            p=len(paths),
            c=candidates,
            u=len(set(material_ids)),
            i=invalid_scalars,
            n=comparisons,
            h=len(all_hits),
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
