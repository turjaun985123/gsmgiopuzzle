"""B03 — Verified-oracle recheck of the A02 + A03 families (Exp 074, Batch 002).

Protocol-mandated exception to the do-not-repeat list: this probe regenerates
EXACTLY the Batch 001 (Experiment 073) families below, with generation logic
copied byte-identically from the 073 scripts (no parameter redesign), and
re-checks every material ONLY with the verified oracle:

  A02 columnar (scripts/a02_columnar.py in 073):
    widths {7,14,16,91,103} x keys {LEAD,BTCSEED,SHAKMODEST} x 2 directions
    = 30 outputs -> 4 forms each = 120 materials -> 480 comparisons
    (both targets x both serializations), as declared in 073 REPORT.md and
    confirmed by CI run 46272963883 (materials 120, comparisons 480, hits 0).

  A03 routes (scripts/a03_routes.py in 073):
    22 paths (2 serpentine + 16 spiral + 4 diagonal on the 16x16 grid)
    -> 2 forms each = 44 materials -> 176 comparisons, deduplicated count
    28 unique materials by double-SHA256, exactly as A03's script reported
    and CI confirmed (44 generated / 28 unique / 176 comparisons / hits 0).

Oracle usage:
  Primary: experiments/074-oracle-recheck-2026-11-29/scripts/
  oracle_verified.py, imported via a __file__-relative sys.path entry
  (this script's own folder). Its API is discovered defensively
  (address_from_scalar / derive_address(es) / similar names, int-or-bytes
  scalar, with/without an explicit compressed flag) and is accepted only
  if it reproduces the k=1 positive control in BOTH serializations.
  Fallback: if the module is absent, exposes no recognisable API, errors,
  or fails the k=1 control, a local cryptography-based derivation
  (cryptography.hazmat SECP256K1, ec.derive_private_key) is used instead
  and the report records which source was used ("oracle_source").
  The stdlib EC derivation copied into the 073 probes is NOT used here
  for any candidate check -- that is the whole point of the recheck.

Positive control: scalar k=1 must derive compressed
1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH and uncompressed
1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm, via the chosen oracle.

On a hit, the report records ONLY the derivation form, the matched
address, and the serialization -- never any key material.

Regeneration fidelity: per-family SHA-256 hashes of the regenerated
material sets are recorded, plus a direct comparison against the 073
CI result JSONs where those reports allow it (A02: per-transposition
output_sha256 list; A03: per-material material_double_sha256 values).

Writes results/b03_recheck_report.json and prints a one-line summary.
NOT run locally by the author; CI runs it. No network access.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths (resolved from this script's location)
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent          # experiments/074-.../scripts
EXPERIMENT_DIR = SCRIPT_DIR.parent                    # experiments/074-...
REPO_ROOT = EXPERIMENT_DIR.parents[1]                 # repo root
ORDER_REPORT = (
    REPO_ROOT
    / "experiments"
    / "072-prime-bit-selector-2026-10-14"
    / "order_report.json"
)
RESULT_073_A02 = (
    REPO_ROOT
    / "experiments"
    / "073-positional-decoder-2026-11-29"
    / "results"
    / "a02_columnar_report.json"
)
RESULT_073_A03 = (
    REPO_ROOT
    / "experiments"
    / "073-positional-decoder-2026-11-29"
    / "results"
    / "a03_routes_report.json"
)
REPORT_OUT = EXPERIMENT_DIR / "results" / "b03_recheck_report.json"

TARGETS = [
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
]
CONTROL_ADDRESSES = {
    "compressed": "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH",
    "uncompressed": "1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm",
}

# secp256k1 group order (validity bound only -- no EC math is done locally
# except inside the `cryptography` library fallback below).
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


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


def is_valid_scalar(key: bytes) -> bool:
    return len(key) == 32 and 0 < int.from_bytes(key, "big") < N


# ---------------------------------------------------------------------------
# Verified oracle: import oracle_verified.py from THIS script's folder
# (__file__-relative sys.path), with a local cryptography fallback.
# ---------------------------------------------------------------------------
def _local_cryptography_addresses(material: bytes) -> dict[str, str]:
    """Fallback derivation using ONLY the `cryptography` library's
    SECP256K1 implementation (independent of the 073 stdlib EC code)."""
    from cryptography.hazmat.primitives.asymmetric import ec

    k = int.from_bytes(material, "big")
    priv = ec.derive_private_key(k, ec.SECP256K1())
    numbers = priv.public_key().public_numbers()
    x = numbers.x.to_bytes(32, "big")
    y = numbers.y.to_bytes(32, "big")
    compressed_pub = (b"\x02" if numbers.y % 2 == 0 else b"\x03") + x
    uncompressed_pub = b"\x04" + x + y
    return {
        "compressed": b58check(b"\x00" + hash160(compressed_pub)),
        "uncompressed": b58check(b"\x00" + hash160(uncompressed_pub)),
    }


def _normalise_pair(result, compressed: bool):
    """Extract one address (for the requested serialization) from the
    assorted shapes an oracle function might return, or return None."""
    if isinstance(result, str):
        return result
    if isinstance(result, dict):
        for key in (("compressed", "c") if compressed
                    else ("uncompressed", "u")):
            if isinstance(result.get(key), str):
                return result[key]
        return None
    if isinstance(result, (list, tuple)):
        # Convention tried: (compressed, uncompressed).
        idx = 0 if compressed else 1
        if len(result) > idx and isinstance(result[idx], str):
            return result[idx]
    return None


def _try_oracle_callable(fn):
    """Probe one callable from oracle_verified against the k=1 control.

    Returns a wrapper material_bytes -> {"compressed":..,"uncompressed":..}
    if some calling convention reproduces BOTH control addresses, else None.
    """
    key_one_bytes = (1).to_bytes(32, "big")
    conventions = []

    def conv_int_bool(k_bytes, compressed):
        return fn(int.from_bytes(k_bytes, "big"), compressed)

    def conv_bytes_bool(k_bytes, compressed):
        return fn(k_bytes, compressed)

    def conv_int_only(k_bytes, compressed):
        return _normalise_pair(fn(int.from_bytes(k_bytes, "big")), compressed)

    def conv_bytes_only(k_bytes, compressed):
        return _normalise_pair(fn(k_bytes), compressed)

    conventions = [conv_int_bool, conv_bytes_bool, conv_int_only, conv_bytes_only]
    for conv in conventions:
        try:
            got_c = conv(key_one_bytes, True)
            got_u = conv(key_one_bytes, False)
        except Exception:
            continue
        if (got_c == CONTROL_ADDRESSES["compressed"]
                and got_u == CONTROL_ADDRESSES["uncompressed"]):
            def wrapper(material: bytes, _conv=conv):
                return {
                    "compressed": _conv(material, True),
                    "uncompressed": _conv(material, False),
                }
            return wrapper
    return None


def load_verified_oracle():
    """Return (addresses_fn, oracle_source_description).

    addresses_fn(material_bytes) -> {"compressed": str, "uncompressed": str}
    """
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))
    try:
        import oracle_verified  # noqa: WPS433 (intentional local import)
    except Exception as exc:  # module absent / import error -> fallback
        return _local_cryptography_addresses, (
            "local_fallback_cryptography (oracle_verified import failed: "
            f"{type(exc).__name__})"
        )

    candidate_names = [
        "address_from_scalar",
        "derive_addresses",
        "derive_address",
        "addresses_from_scalar",
        "address_from_key",
        "derive_addresses_from_scalar",
        "privkey_bytes_to_address",
        "key_bytes_to_address",
        "derive",
    ]
    tried = []
    for name in candidate_names:
        fn = getattr(oracle_verified, name, None)
        if callable(fn):
            tried.append(name)
            wrapper = _try_oracle_callable(fn)
            if wrapper is not None:
                return wrapper, f"oracle_verified.{name}"
    # Last resort: any other callable mentioning "address".
    for name in dir(oracle_verified):
        if "address" in name.lower() and name not in tried:
            fn = getattr(oracle_verified, name)
            if callable(fn):
                wrapper = _try_oracle_callable(fn)
                if wrapper is not None:
                    return wrapper, f"oracle_verified.{name}"
    return _local_cryptography_addresses, (
        "local_fallback_cryptography (oracle_verified present but no "
        "recognised API passed the k=1 control)"
    )


# ===========================================================================
# A02 generation — copied from 073 scripts/a02_columnar.py (logic unchanged;
# only the derivation calls are replaced by the verified oracle below).
# ===========================================================================
A02_WIDTHS = [7, 14, 16, 91, 103]
A02_KEYS = ["LEAD", "BTCSEED", "SHAKMODEST"]
A02_DIRECTIONS = ["read-columns", "fill-columns"]


def a02_column_lengths(n: int, w: int) -> list[int]:
    """Column lengths for a row-wise-filled n-cell grid of width w.

    rows = ceil(n / w); the last row holds r = n - (rows-1)*w cells, so
    columns 0..r-1 have `rows` cells and the rest have `rows - 1`.
    """
    rows = (n + w - 1) // w
    r = n - (rows - 1) * w
    return [rows if j < r else rows - 1 for j in range(w)]


def a02_key_order(key: str, w: int) -> list[int]:
    """Reading order of columns: tile key cyclically to length w, sort
    column indices by (tiled letter, index)."""
    tiled = [key[i % len(key)] for i in range(w)]
    return sorted(range(w), key=lambda i: (tiled[i], i))


def a02_transpose_read_columns(text: str, w: int, order: list[int]) -> str:
    """D1: write row-wise, read columns top-to-bottom in key order."""
    n = len(text)
    lengths = a02_column_lengths(n, w)
    columns = []
    for j in range(w):
        columns.append("".join(text[row * w + j] for row in range(lengths[j])))
    return "".join(columns[j] for j in order)


def a02_transpose_fill_columns(text: str, w: int, order: list[int]) -> str:
    """D2 (inverse of D1): split text into columns in key order using the
    same column lengths, place them in the grid, read row-wise."""
    n = len(text)
    lengths = a02_column_lengths(n, w)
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


def a02_transpose(text: str, w: int, order: list[int], direction: str) -> str:
    if direction == "read-columns":
        return a02_transpose_read_columns(text, w, order)
    return a02_transpose_fill_columns(text, w, order)


def a02_candidate_materials(output: str) -> dict[str, bytes]:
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


# ===========================================================================
# A03 generation — copied from 073 scripts/a03_routes.py (logic unchanged;
# only the derivation calls are replaced by the verified oracle below).
# ===========================================================================
A03_SIDE = 16
A03_CELLS = A03_SIDE * A03_SIDE  # 256


def a03_cell_index(r: int, c: int) -> int:
    return A03_SIDE * r + c


def a03_path_row_serpentine() -> list[int]:
    order: list[int] = []
    for r in range(A03_SIDE):
        cols = range(A03_SIDE) if r % 2 == 0 else range(A03_SIDE - 1, -1, -1)
        order.extend(a03_cell_index(r, c) for c in cols)
    return order


def a03_path_col_serpentine() -> list[int]:
    order: list[int] = []
    for c in range(A03_SIDE):
        rows = range(A03_SIDE) if c % 2 == 0 else range(A03_SIDE - 1, -1, -1)
        order.extend(a03_cell_index(r, c) for r in rows)
    return order


# Corner start cells and initial headings (dr, dc), row increasing downward.
_A03_CORNERS = {"TL": (0, 0), "TR": (0, A03_SIDE - 1),
                "BR": (A03_SIDE - 1, A03_SIDE - 1), "BL": (A03_SIDE - 1, 0)}
_A03_HEADINGS = {
    # clockwise perimeter direction from each corner
    ("cw", "TL"): (0, 1), ("cw", "TR"): (1, 0),
    ("cw", "BR"): (0, -1), ("cw", "BL"): (-1, 0),
    # counterclockwise perimeter direction from each corner
    ("ccw", "TL"): (1, 0), ("ccw", "BL"): (0, 1),
    ("ccw", "BR"): (-1, 0), ("ccw", "TR"): (0, -1),
}


def a03_spiral_inward(rotation: str, corner: str) -> list[int]:
    r, c = _A03_CORNERS[corner]
    dr, dc = _A03_HEADINGS[(rotation, corner)]
    visited: set[tuple[int, int]] = set()
    order: list[int] = []
    for _ in range(A03_CELLS):
        order.append(a03_cell_index(r, c))
        visited.add((r, c))
        nr, nc = r + dr, c + dc
        if not (0 <= nr < A03_SIDE and 0 <= nc < A03_SIDE) or (nr, nc) in visited:
            # Turn once: right for clockwise, left for counterclockwise
            # (screen coordinates, row axis pointing down).
            if rotation == "cw":
                dr, dc = dc, -dr
            else:
                dr, dc = -dc, dr
            nr, nc = r + dr, c + dc
        r, c = nr, nc
    return order


def a03_spiral_paths() -> dict[str, list[int]]:
    paths: dict[str, list[int]] = {}
    for rotation in ("cw", "ccw"):
        for corner in ("TL", "TR", "BR", "BL"):
            inward = a03_spiral_inward(rotation, corner)
            paths[f"spiral_in_{rotation}_{corner}"] = inward
            # Outward = exact reverse traversal of the inward twin
            # (declared in A03.md; duplicates its reversed material).
            paths[f"spiral_out_{rotation}_{corner}"] = inward[::-1]
    return paths


def a03_diag_anti(descending: bool) -> list[int]:
    order: list[int] = []
    sums = range(2 * A03_SIDE - 2, -1, -1) if descending else range(2 * A03_SIDE - 1)
    for s in sums:
        cells = [(r, s - r) for r in range(A03_SIDE) if 0 <= s - r < A03_SIDE]
        if s % 2 == 1:
            cells.reverse()
        order.extend(a03_cell_index(r, c) for r, c in cells)
    return order


def a03_diag_main(descending: bool) -> list[int]:
    order: list[int] = []
    diffs = (range(A03_SIDE - 1, -A03_SIDE, -1) if descending
             else range(-(A03_SIDE - 1), A03_SIDE))
    for d in diffs:
        k = d + (A03_SIDE - 1)
        cells = [(r, r + d) for r in range(A03_SIDE) if 0 <= r + d < A03_SIDE]
        if k % 2 == 1:
            cells.reverse()
        order.extend(a03_cell_index(r, c) for r, c in cells)
    return order


def a03_all_paths() -> dict[str, list[int]]:
    paths: dict[str, list[int]] = {
        "row_serpentine": a03_path_row_serpentine(),
        "col_serpentine": a03_path_col_serpentine(),
    }
    paths.update(a03_spiral_paths())
    paths["diag_anti_down"] = a03_diag_anti(descending=False)
    paths["diag_anti_up"] = a03_diag_anti(descending=True)
    paths["diag_main_down"] = a03_diag_main(descending=False)
    paths["diag_main_up"] = a03_diag_main(descending=True)
    # Knight tours: omitted -- no primary-supported deterministic tour
    # exists; see 073 agents/A03.md.
    return paths


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ===========================================================================
# Recheck driver
# ===========================================================================
def check_material(addresses_fn, material: bytes, derivation: dict,
                   hits: list[dict], family: str) -> int:
    """Check one valid material against both targets x both serializations
    using ONLY the verified oracle. Returns the comparison count.
    On a hit records ONLY derivation form + address + serialization."""
    comparisons = 0
    addresses = addresses_fn(material)
    for serialization in ("compressed", "uncompressed"):
        address = addresses[serialization]
        for target in TARGETS:
            comparisons += 1
            if address == target:
                hits.append({
                    "family": family,
                    "derivation": derivation,
                    "address": address,
                    "serialization": serialization,
                })
    return comparisons


def recheck_a02(payload: str, addresses_fn) -> dict:
    hits: list[dict] = []
    records: list[dict] = []
    total_materials = 0
    total_valid = 0
    total_derivations = 0
    total_comparisons = 0
    set_hasher = hashlib.sha256()

    for w in A02_WIDTHS:
        for key in A02_KEYS:
            order = a02_key_order(key, w)
            for direction in A02_DIRECTIONS:
                output = a02_transpose(payload, w, order, direction)
                assert len(output) == 256
                assert sorted(output) == sorted(payload)  # permutation sanity
                forms = a02_candidate_materials(output)
                valid_here = 0
                for form_name, material in forms.items():
                    total_materials += 1
                    set_hasher.update(
                        f"{w}|{key}|{direction}|{form_name}|"
                        f"{hashlib.sha256(material).hexdigest()}\n".encode("ascii")
                    )
                    if not is_valid_scalar(material):
                        continue
                    valid_here += 1
                    total_valid += 1
                    total_derivations += 2  # both serializations
                    total_comparisons += check_material(
                        addresses_fn, material,
                        {"width": w, "key": key, "direction": direction,
                         "form": form_name},
                        hits, family="A02_columnar",
                    )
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

    # Fidelity vs the 073 CI report, where it allows comparison.
    fidelity = {"source_073_report_present": RESULT_073_A02.exists()}
    if RESULT_073_A02.exists():
        prev = json.loads(RESULT_073_A02.read_text(encoding="utf-8"))
        prev_outputs = [r["output_sha256"] for r in prev["transpositions_detail"]]
        cur_outputs = [r["output_sha256"] for r in records]
        fidelity.update({
            "declared_073_counts": prev["counts"],
            "output_sha256_list_matches_073": prev_outputs == cur_outputs,
            "candidate_materials_matches_073":
                total_materials == prev["counts"]["candidate_materials"],
            "target_comparisons_matches_073":
                total_comparisons == prev["counts"]["target_comparisons"],
        })

    return {
        "family": "A02_columnar",
        "declared": {"outputs": 30, "materials": 120, "comparisons": 480},
        "generated": {
            "outputs": len(records),
            "materials": total_materials,
            "valid_scalars": total_valid,
        },
        "checked": {
            "materials_checked": total_valid,
            "address_derivations": total_derivations,
            "target_comparisons": total_comparisons,
        },
        "material_set_sha256": set_hasher.hexdigest(),
        "material_set_hash_definition":
            "sha256 over lines 'width|key|direction|form|sha256(material)hex' "
            "in A02 generation order",
        "outputs_sha256": [r["output_sha256"] for r in records],
        "fidelity_vs_073": fidelity,
        "hits": hits,
        "hit_count": len(hits),
    }


def recheck_a03(payload: str, selector: str, addresses_fn) -> dict:
    assert len(payload) == A03_CELLS, f"payload length {len(payload)} != 256"
    assert len(selector) == A03_CELLS, f"selector length {len(selector)} != 256"
    assert set(selector) <= set("BCDE"), "selector alphabet outside B/C/D/E"

    hits: list[dict] = []
    material_ids: list[str] = []
    candidates = 0
    invalid_scalars = 0
    comparisons = 0
    derivations = 0
    set_hasher = hashlib.sha256()

    paths = a03_all_paths()
    for name, order in paths.items():
        assert sorted(order) == list(range(A03_CELLS)), f"{name} is not a permutation"
        output = "".join(payload[i] for i in order)
        assert len(output) == A03_CELLS
        for form, text in (("sha256_output", output),
                           ("sha256_reversed_output", output[::-1])):
            material = hashlib.sha256(text.encode("ascii")).digest()
            candidates += 1
            # Identifier only: double hash, so no candidate material is stored
            # (same convention as A03's script).
            material_id = sha256_hex(material)
            material_ids.append(material_id)
            set_hasher.update(f"{name}|{form}|{material_id}\n".encode("ascii"))
            value = int.from_bytes(material, "big")
            if 0 < value < N:
                derivations += 2  # both serializations
                comparisons += check_material(
                    addresses_fn, material,
                    {"path": name, "form": form},
                    hits, family="A03_routes",
                )
            else:
                invalid_scalars += 1

    fidelity = {"source_073_report_present": RESULT_073_A03.exists()}
    if RESULT_073_A03.exists():
        prev = json.loads(RESULT_073_A03.read_text(encoding="utf-8"))
        prev_ids: list[str] = []
        for rec in prev["paths"]:
            for form in ("sha256_output", "sha256_reversed_output"):
                prev_ids.append(rec["forms"][form]["material_double_sha256"])
        fidelity.update({
            "declared_073_counts": prev["counts"],
            "material_double_sha256_list_matches_073": prev_ids == material_ids,
            "unique_materials_matches_073":
                len(set(material_ids))
                == prev["counts"]["candidate_materials_unique_by_double_sha256"],
            "candidate_materials_matches_073":
                candidates == prev["counts"]["candidate_materials_generated"],
            "address_comparisons_matches_073":
                comparisons == prev["counts"]["address_comparisons"],
        })

    return {
        "family": "A03_routes",
        "declared": {"paths": 22, "materials": 44,
                     "unique_materials": 28, "comparisons": 176},
        "generated": {
            "paths": len(paths),
            "materials": candidates,
            "unique_materials_by_double_sha256": len(set(material_ids)),
            "invalid_scalars": invalid_scalars,
        },
        "checked": {
            "materials_checked": candidates - invalid_scalars,
            "address_derivations": derivations,
            "target_comparisons": comparisons,
        },
        "material_set_sha256": set_hasher.hexdigest(),
        "material_set_hash_definition":
            "sha256 over lines 'path|form|material_double_sha256' "
            "in A03 generation order",
        "material_double_sha256_list": material_ids,
        "fidelity_vs_073": fidelity,
        "hits": hits,
        "hit_count": len(hits),
    }


def main() -> int:
    with ORDER_REPORT.open("r", encoding="utf-8") as fh:
        order_data = json.load(fh)
    payload = order_data["payload"]
    selector = order_data["selector"]
    assert isinstance(payload, str) and len(payload) == 256, "payload must be 256 chars"
    assert isinstance(selector, str) and len(selector) == 256, "selector must be 256 chars"

    addresses_fn, oracle_source = load_verified_oracle()

    # Positive control k=1, both serializations, via the chosen oracle.
    control_derived = addresses_fn((1).to_bytes(32, "big"))
    control_pass = control_derived == CONTROL_ADDRESSES

    a02 = recheck_a02(payload, addresses_fn)
    a03 = recheck_a03(payload, selector, addresses_fn)

    total_hits = a02["hit_count"] + a03["hit_count"]
    report = {
        "agent": "B03",
        "experiment": "074-oracle-recheck-2026-11-29",
        "recheck_of": "073-positional-decoder-2026-11-29 (A02 + A03)",
        "probe": "verified-oracle recheck of A02 columnar + A03 routes families",
        "source": "experiments/072-prime-bit-selector-2026-10-14/order_report.json",
        "payload_sha256": hashlib.sha256(payload.encode("ascii")).hexdigest(),
        "oracle_source": oracle_source,
        "oracle_note":
            "Every candidate check used ONLY the verified oracle "
            "(oracle_verified.py imported from this script's folder, "
            "accepted only after passing the k=1 control; local "
            "cryptography-library fallback if unavailable/unrecognised). "
            "The 073 stdlib EC derivation was not used for any check.",
        "targets": TARGETS,
        "serializations": ["compressed", "uncompressed"],
        "positive_control": {
            "key": "1 (32-byte big-endian)",
            "expected": CONTROL_ADDRESSES,
            "derived": control_derived,
            "pass": control_pass,
        },
        "families": {"A02_columnar": a02, "A03_routes": a03},
        "totals": {
            "materials_generated": (a02["generated"]["materials"]
                                    + a03["generated"]["materials"]),
            "target_comparisons": (a02["checked"]["target_comparisons"]
                                   + a03["checked"]["target_comparisons"]),
            "hits": total_hits,
        },
        "hits": a02["hits"] + a03["hits"],
    }

    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    with REPORT_OUT.open("w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, sort_keys=True)
        fh.write("\n")

    print(
        "B03 recheck: oracle={o} control_pass={cp} "
        "A02 materials={a02m} comparisons={a02c} hits={a02h} | "
        "A03 materials={a03m} unique={a03u} comparisons={a03c} hits={a03h} | "
        "total_hits={th}".format(
            o=oracle_source,
            cp=control_pass,
            a02m=a02["generated"]["materials"],
            a02c=a02["checked"]["target_comparisons"],
            a02h=a02["hit_count"],
            a03m=a03["generated"]["materials"],
            a03u=a03["generated"]["unique_materials_by_double_sha256"],
            a03c=a03["checked"]["target_comparisons"],
            a03h=a03["hit_count"],
            th=total_hits,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
